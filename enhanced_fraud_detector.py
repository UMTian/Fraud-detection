import os
import json
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict, Any
from sklearn.preprocessing import MinMaxScaler
from tensorflow import keras
import joblib


@dataclass
class FraudType:
    """Enumeration of fraud types we can detect"""
    GENERAL_FRAUD = "general_fraud"
    CARDING = "carding"
    ACCOUNT_TAKEOVER = "account_takeover"
    MONEY_LAUNDERING = "money_laundering"
    PHISHING = "phishing"


class EnhancedFraudDetector:
    """
    Enhanced fraud detection system that includes:
    - General fraud detection (existing model)
    - Carding detection (new)
    - Account takeover detection
    - Money laundering patterns
    - Phishing indicators
    """
    
    def __init__(self, model_dir: Optional[str] = None):
        self.model_dir = model_dir or os.path.join(
            os.path.dirname(__file__),
            "Fraud_Detection_Models-20250819T134818Z-1-001",
            "Fraud_Detection_Models",
        )
        
        # Load existing fraud detection model
        self.fraud_model = self._load_fraud_model()
        self.fraud_scaler = self._load_fraud_scaler()
        
        # Carding detection parameters
        self.carding_thresholds = {
            'max_transactions_per_card': 5,  # Max transactions per card in time window
            'time_window_hours': 24,         # Time window for carding detection
            'min_amount': 1.0,               # Minimum amount for carding
            'max_amount': 10000.0,           # Maximum amount for carding
            'velocity_threshold': 50,        # Transactions per hour threshold (increased from 10)
            'rapid_progression_threshold': 2, # Minutes between transactions (decreased from 5)
            'small_amount_threshold': 5.0,   # Maximum amount for small amount testing
        }
        
        # Load expected columns for fraud model
        self.expected_columns = self._load_expected_columns()
    
    def _load_fraud_model(self) -> keras.Model:
        """Load the existing fraud detection model"""
        model_path = os.path.join(self.model_dir, "fraud_detection_model_mini.keras")
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f"Fraud model not found at: {model_path}")
        return keras.models.load_model(model_path)
    
    def _load_fraud_scaler(self) -> MinMaxScaler:
        """Load the existing fraud detection scaler"""
        scaler_path = os.path.join(self.model_dir, "fraud_detection_scaler_mini.pkl")
        if not os.path.isfile(scaler_path):
            raise FileNotFoundError(f"Fraud scaler not found at: {scaler_path}")
        return joblib.load(scaler_path)
    
    def _load_expected_columns(self) -> List[str]:
        """Load expected columns for fraud model"""
        columns_manifest = os.path.join(self.model_dir, "training_columns.json")
        if os.path.isfile(columns_manifest):
            with open(columns_manifest, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if isinstance(payload, dict) and "columns" in payload:
                return list(payload["columns"])
        
        # Fallback to default columns
        return [
            "step", "amount", "balance_diff_org", "balance_diff_dest",
            "type_CASH_OUT", "type_DEBIT", "type_PAYMENT", "type_TRANSFER"
        ]
    
    def detect_carding(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect carding patterns in transaction data.
        Carding indicators:
        - Multiple small transactions in short time
        - Testing different amounts
        - Geographic anomalies
        - Velocity patterns
        """
        df_copy = df.copy()
        
        # Initialize carding scores
        df_copy['carding_score'] = 0.0
        df_copy['carding_indicators'] = ''
        
        # Check if we have required columns for carding detection
        required_cols = ['step', 'amount']
        if not all(col in df_copy.columns for col in required_cols):
            return df_copy
        
        # Analyze dataset characteristics to adapt thresholds
        total_transactions = len(df_copy)
        time_range = df_copy['step'].max() - df_copy['step'].min()
        
        # Adaptive thresholds based on data characteristics
        if time_range > 0:
            # Calculate transactions per minute
            tx_per_minute = total_transactions / time_range
            # Adjust velocity threshold based on data density
            adaptive_velocity_threshold = max(50, tx_per_minute * 2)
        else:
            adaptive_velocity_threshold = 100
        
        # 1. Velocity-based detection (transactions per time unit)
        if 'step' in df_copy.columns:
            df_copy['hour'] = df_copy['step'] // 60  # Assuming step is in minutes
            hourly_counts = df_copy.groupby('hour').size()
            df_copy['hourly_velocity'] = df_copy['hour'].map(hourly_counts)
            
            # High velocity indicator (only flag extremely high velocity)
            high_velocity_mask = df_copy['hourly_velocity'] > adaptive_velocity_threshold
            df_copy.loc[high_velocity_mask, 'carding_score'] += 0.3
            df_copy.loc[high_velocity_mask, 'carding_indicators'] += 'high_velocity;'
        
        # 2. Amount pattern detection
        if 'amount' in df_copy.columns:
            # Small amount testing (common in carding) - only very small amounts
            very_small_amount_mask = (df_copy['amount'] >= 0.01) & (df_copy['amount'] <= 2.0)
            df_copy.loc[very_small_amount_mask, 'carding_score'] += 0.2
            df_copy.loc[very_small_amount_mask, 'carding_indicators'] += 'very_small_amount;'
            
            # Amount variation testing - look for systematic patterns
            if len(df_copy) > 1:
                # Check for common carding test amounts
                test_amounts = [0.01, 0.10, 0.50, 1.00, 2.00, 5.00]
                for test_amount in test_amounts:
                    exact_match = abs(df_copy['amount'] - test_amount) < 0.01
                    if exact_match.sum() > 0:
                        df_copy.loc[exact_match, 'carding_score'] += 0.15
                        df_copy.loc[exact_match, 'carding_indicators'] += f'test_amount_{test_amount};'
        
        # 3. Time pattern detection - only flag extremely rapid progression
        if 'step' in df_copy.columns and len(df_copy) > 1:
            df_copy['time_diff'] = df_copy['step'].diff()
            # Only flag transactions happening within 1 minute (very suspicious)
            extremely_rapid = df_copy['time_diff'] < 1
            df_copy.loc[extremely_rapid, 'carding_score'] += 0.25
            df_copy.loc[extremely_rapid, 'carding_indicators'] += 'extremely_rapid;'
        
        # 4. Transaction type patterns - reduced scoring
        if 'type' in df_copy.columns:
            # Carding often involves specific transaction types, but reduce scoring
            carding_types = ['PAYMENT', 'DEBIT']  # Removed TRANSFER as it's common
            for tx_type in carding_types:
                if tx_type in df_copy['type'].values:
                    mask = df_copy['type'] == tx_type
                    df_copy.loc[mask, 'carding_score'] += 0.05  # Reduced from 0.1
                    df_copy.loc[mask, 'carding_indicators'] += f'{tx_type.lower()}_type;'
        
        # 5. Balance pattern anomalies - only flag very unusual patterns
        if 'balance_diff_org' in df_copy.columns:
            # Look for transactions that don't affect balance at all (very suspicious)
            no_balance_change = abs(df_copy['balance_diff_org']) < 0.001  # Reduced threshold
            df_copy.loc[no_balance_change, 'carding_score'] += 0.1
            df_copy.loc[no_balance_change, 'carding_indicators'] += 'no_balance_change;'
        
        # 6. Sequential pattern detection
        if 'step' in df_copy.columns and len(df_copy) > 1:
            # Look for transactions from same originator in rapid succession
            if 'nameOrig' in df_copy.columns:
                # Group by originator and check for rapid successive transactions
                for name in df_copy['nameOrig'].unique():
                    user_txs = df_copy[df_copy['nameOrig'] == name].sort_values('step')
                    if len(user_txs) > 1:
                        user_time_diffs = user_txs['step'].diff()
                        rapid_user_txs = user_time_diffs < 2  # Less than 2 minutes
                        if rapid_user_txs.sum() > 0:
                            rapid_indices = user_txs[rapid_user_txs].index
                            df_copy.loc[rapid_indices, 'carding_score'] += 0.2
                            df_copy.loc[rapid_indices, 'carding_indicators'] += 'rapid_user_sequence;'
        
        # Normalize carding score to 0-1 range
        df_copy['carding_score'] = np.clip(df_copy['carding_score'], 0.0, 1.0)
        
        # Clean up temporary columns
        cleanup_cols = ['hour', 'hourly_velocity', 'time_diff']
        for col in cleanup_cols:
            if col in df_copy.columns:
                df_copy = df_copy.drop(columns=[col])
        
        return df_copy
    
    def detect_account_takeover(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect potential account takeover patterns:
        - Unusual login patterns
        - Geographic anomalies
        - Behavioral changes
        """
        df_copy = df.copy()
        df_copy['ato_score'] = 0.0
        df_copy['ato_indicators'] = ''
        
        # This would require additional data like login locations, device info
        # For now, we'll use transaction patterns as proxies
        
        if 'amount' in df_copy.columns:
            # Large amount changes from normal patterns
            amount_mean = df_copy['amount'].mean()
            amount_std = df_copy['amount'].std()
            if amount_std > 0:
                unusual_amount = abs(df_copy['amount'] - amount_mean) > 2 * amount_std
                df_copy.loc[unusual_amount, 'ato_score'] += 0.3
                df_copy.loc[unusual_amount, 'ato_indicators'] += 'unusual_amount;'
        
        df_copy['ato_score'] = np.clip(df_copy['ato_score'], 0.0, 1.0)
        return df_copy
    
    def detect_money_laundering(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect potential money laundering patterns:
        - Structuring (breaking large amounts into smaller ones)
        - Layering (multiple transfers)
        - Integration (converting back to legitimate funds)
        """
        df_copy = df.copy()
        df_copy['ml_score'] = 0.0
        df_copy['ml_indicators'] = ''
        
        if 'amount' in df_copy.columns and len(df_copy) > 1:
            # Structuring detection: multiple transactions just under reporting thresholds
            structuring_threshold = 10000  # Common reporting threshold
            near_threshold = (df_copy['amount'] >= structuring_threshold * 0.8) & \
                           (df_copy['amount'] < structuring_threshold)
            
            if near_threshold.sum() > 1:
                df_copy.loc[near_threshold, 'ml_score'] += 0.4
                df_copy.loc[near_threshold, 'ml_indicators'] += 'structuring;'
            
            # Layering detection: rapid transfers
            if 'step' in df_copy.columns:
                time_diffs = df_copy['step'].diff()
                rapid_transfers = time_diffs < 10  # Less than 10 minutes
                df_copy.loc[rapid_transfers, 'ml_score'] += 0.3
                df_copy.loc[rapid_transfers, 'ml_indicators'] += 'rapid_transfers;'
        
        df_copy['ml_score'] = np.clip(df_copy['ml_score'], 0.0, 1.0)
        return df_copy
    
    def _preprocess_for_fraud(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
        """Preprocess data for the existing fraud detection model"""
        df_copy = df.copy()
        
        # Drop high-cardinality columns if present
        drop_cols = [c for c in ["nameDest", "nameOrig", "isFlaggedFraud"] if c in df_copy.columns]
        if drop_cols:
            df_copy = df_copy.drop(columns=drop_cols)
        
        # Create engineered features
        if {"newbalanceOrig", "oldbalanceOrg"}.issubset(df_copy.columns):
            df_copy["balance_diff_org"] = df_copy["newbalanceOrig"] - df_copy["oldbalanceOrg"]
        if {"newbalanceDest", "oldbalanceDest"}.issubset(df_copy.columns):
            df_copy["balance_diff_dest"] = df_copy["newbalanceDest"] - df_copy["oldbalanceDest"]
        
        # Drop original balance columns
        drop_after = [c for c in ["oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"] 
                     if c in df_copy.columns]
        if drop_after:
            df_copy = df_copy.drop(columns=drop_after)
        
        # Quantile capping
        numeric_to_cap = [c for c in ["amount", "balance_diff_org", "balance_diff_dest"] 
                         if c in df_copy.columns]
        for col in numeric_to_cap:
            lower = df_copy[col].quantile(0.10)
            upper = df_copy[col].quantile(0.90)
            df_copy[col] = np.where(df_copy[col] < lower, lower, df_copy[col])
            df_copy[col] = np.where(df_copy[col] > upper, upper, df_copy[col])
        
        # One-hot encode transaction type
        if "type" in df_copy.columns:
            df_copy = pd.get_dummies(df_copy, columns=["type"], drop_first=True)
        
        # Separate label if present
        label_col = "isFraud"
        y = None
        if label_col in df_copy.columns:
            y = df_copy[label_col].copy()
            df_copy = df_copy.drop(columns=[label_col])
        
        # Align columns with training
        feature_cols = list(df_copy.columns)
        if self.expected_columns is not None:
            for col in self.expected_columns:
                if col not in df_copy.columns:
                    df_copy[col] = 0
            df_copy = df_copy[self.expected_columns]
            feature_cols = self.expected_columns
        
        # Scale numeric columns
        scale_cols = [c for c in ["amount", "balance_diff_org", "balance_diff_dest"] 
                     if c in df_copy.columns]
        if scale_cols:
            df_copy.loc[:, scale_cols] = self.fraud_scaler.transform(df_copy.loc[:, scale_cols])
        
        return df_copy, feature_cols
    
    def predict_enhanced(self, df: pd.DataFrame, threshold: float = 0.5, 
                        id_columns: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Enhanced prediction that includes multiple fraud types
        """
        # 1. Run existing fraud detection
        X_fraud, feature_cols = self._preprocess_for_fraud(df)
        fraud_proba = self.fraud_model.predict(X_fraud, verbose=0).flatten()
        fraud_pred = (fraud_proba >= threshold).astype(int)
        
        # 2. Run carding detection
        df_with_carding = self.detect_carding(df)
        
        # 3. Run account takeover detection
        df_with_ato = self.detect_account_takeover(df_with_carding)
        
        # 4. Run money laundering detection
        df_with_ml = self.detect_money_laundering(df_with_ato)
        
        # 5. Combine all results
        result = pd.DataFrame({
            "Predicted_Prob": fraud_proba,
            "Predicted_Class": fraud_pred,
            "Carding_Score": df_with_ml['carding_score'],
            "Carding_Indicators": df_with_ml['carding_indicators'],
            "ATO_Score": df_with_ml['ato_score'],
            "ATO_Indicators": df_with_ml['ato_indicators'],
            "ML_Score": df_with_ml['ml_score'],
            "ML_Indicators": df_with_ml['ml_indicators'],
        }, index=df.index)
        
        # Add combined risk score
        result['Combined_Risk_Score'] = (
            result['Predicted_Prob'] * 0.4 +
            result['Carding_Score'] * 0.3 +
            result['ATO_Score'] * 0.2 +
            result['ML_Score'] * 0.1
        )
        
        # Add ID columns if requested
        if id_columns:
            for col in id_columns:
                if col in df.columns and col not in result.columns:
                    result[col] = df[col].values
        
        # Add actual labels if present
        if "isFraud" in df.columns:
            result["Actual"] = df["isFraud"].values
            result["Correct"] = (result["Predicted_Class"].values == result["Actual"].values).astype(int)
        
        return result
    
    def get_fraud_summary(self, predictions: pd.DataFrame) -> Dict[str, Any]:
        """Generate comprehensive fraud analysis summary"""
        summary = {
            "total_transactions": len(predictions),
            "general_fraud_rate": float((predictions['Predicted_Class'] == 1).mean()),
            "carding_suspicious_rate": float((predictions['Carding_Score'] > 0.5).mean()),
            "ato_suspicious_rate": float((predictions['ATO_Score'] > 0.5).mean()),
            "ml_suspicious_rate": float((predictions['ML_Score'] > 0.5).mean()),
            "high_risk_rate": float((predictions['Combined_Risk_Score'] > 0.7).mean()),
            "fraud_types": {}
        }
        
        # Analyze fraud types
        if 'type' in predictions.columns:
            for fraud_type in predictions['type'].unique():
                type_mask = predictions['type'] == fraud_type
                summary["fraud_types"][fraud_type] = {
                    "count": int(type_mask.sum()),
                    "fraud_rate": float(predictions.loc[type_mask, 'Predicted_Class'].mean()),
                    "carding_rate": float(predictions.loc[type_mask, 'Carding_Score'].mean()),
                    "avg_risk_score": float(predictions.loc[type_mask, 'Combined_Risk_Score'].mean())
                }
        
        return summary
