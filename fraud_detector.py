import os
import json
from dataclasses import dataclass
from typing import List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from tensorflow import keras


DEFAULT_MODEL_DIR = os.path.join(
    os.path.dirname(__file__),
    "Fraud_Detection_Models-20250819T134818Z-1-001",
    "Fraud_Detection_Models",
)


@dataclass
class ModelArtifacts:
    model_path: str
    scaler_path: str


class FraudDetector:
    """Lightweight inference wrapper for the mini fraud model."""

    def __init__(self, model_dir: Optional[str] = None):
        self.model_dir = model_dir or DEFAULT_MODEL_DIR
        self.artifacts = self._resolve_artifacts(self.model_dir)
        self.model = keras.models.load_model(self.artifacts.model_path)
        self.scaler: MinMaxScaler = joblib.load(self.artifacts.scaler_path)

        # Cache training-time columns to align features at inference
        self.expected_columns: Optional[List[str]] = None
        self._load_expected_columns_if_available()

    def _resolve_artifacts(self, model_dir: str) -> ModelArtifacts:
        model_path = os.path.join(model_dir, "fraud_detection_model_mini.keras")
        scaler_path = os.path.join(model_dir, "fraud_detection_scaler_mini.pkl")
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f"Model not found at: {model_path}")
        if not os.path.isfile(scaler_path):
            raise FileNotFoundError(f"Scaler not found at: {scaler_path}")
        return ModelArtifacts(model_path=model_path, scaler_path=scaler_path)

    def _load_expected_columns_if_available(self) -> None:
        # Optional: if a columns manifest exists, use it
        columns_manifest = os.path.join(self.model_dir, "training_columns.json")
        if os.path.isfile(columns_manifest):
            with open(columns_manifest, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if isinstance(payload, dict) and "columns" in payload:
                self.expected_columns = list(payload["columns"])  # type: ignore
        else:
            # Fallback to a conservative default that mirrors the Colab training script
            # Numeric engineered features + one-hot dummies for transaction type (drop_first=True with CASH_IN baseline)
            self.expected_columns = [
                "step",
                "amount",
                "balance_diff_org",
                "balance_diff_dest",
                "type_CASH_OUT",
                "type_DEBIT",
                "type_PAYMENT",
                "type_TRANSFER",
            ]

    def _preprocess(self, df_raw: pd.DataFrame, align_to_expected: bool = True) -> Tuple[pd.DataFrame, List[str]]:
        df = df_raw.copy()

        # 1) Drop high-cardinality columns if present
        drop_cols = [c for c in ["nameDest", "nameOrig", "isFlaggedFraud"] if c in df.columns]
        if drop_cols:
            df = df.drop(columns=drop_cols)

        # 2) Create engineered features if the required columns exist
        if {"newbalanceOrig", "oldbalanceOrg"}.issubset(df.columns):
            df["balance_diff_org"] = df["newbalanceOrig"] - df["oldbalanceOrg"]
        if {"newbalanceDest", "oldbalanceDest"}.issubset(df.columns):
            df["balance_diff_dest"] = df["newbalanceDest"] - df["oldbalanceDest"]

        # 3) Drop original balance columns if present
        drop_after = [c for c in ["oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"] if c in df.columns]
        if drop_after:
            df = df.drop(columns=drop_after)

        # 4) Quantile capping for key numeric features (to mirror training)
        numeric_to_cap = [c for c in ["amount", "balance_diff_org", "balance_diff_dest"] if c in df.columns]
        for col in numeric_to_cap:
            lower = df[col].quantile(0.10)
            upper = df[col].quantile(0.90)
            df[col] = np.where(df[col] < lower, lower, df[col])
            df[col] = np.where(df[col] > upper, upper, df[col])

        # 5) One-hot encode transaction type if present
        if "type" in df.columns:
            df = pd.get_dummies(df, columns=["type"], drop_first=True)

        # 6) Separate label if present
        label_col = "isFraud"
        y: Optional[pd.Series] = None
        if label_col in df.columns:
            y = df[label_col].copy()
            df = df.drop(columns=[label_col])

        # 7) Align columns with training if we know them
        feature_cols = list(df.columns)
        if align_to_expected and self.expected_columns is not None:
            for col in self.expected_columns:
                if col not in df.columns:
                    df[col] = 0
            df = df[self.expected_columns]
            feature_cols = self.expected_columns

        # 8) Scale selected numeric columns (used during training)
        scale_cols = [c for c in ["amount", "balance_diff_org", "balance_diff_dest"] if c in df.columns]
        if scale_cols:
            df.loc[:, scale_cols] = self.scaler.transform(df.loc[:, scale_cols])

        return df, feature_cols

    def predict_df(self, df: pd.DataFrame, threshold: float = 0.5, id_columns: Optional[List[str]] = None) -> pd.DataFrame:
        X, feature_cols = self._preprocess(df, align_to_expected=True)
        proba = self.model.predict(X, verbose=0).flatten()
        pred = (proba >= threshold).astype(int)
        result = pd.DataFrame({
            "Predicted_Prob": proba,
            "Predicted_Class": pred,
        }, index=df.index)
        # Optional passthrough of identifier/context columns
        if id_columns:
            for col in id_columns:
                if col in df.columns and col not in result.columns:
                    result[col] = df[col].values
        if "isFraud" in df.columns:
            result["Actual"] = df["isFraud"].values
            result["Correct"] = (result["Predicted_Class"].values == result["Actual"].values).astype(int)
        return result

    def predict_csv(self, input_csv: str, output_csv: Optional[str] = None, threshold: float = 0.5, id_columns: Optional[List[str]] = None) -> str:
        data = pd.read_csv(input_csv)
        result = self.predict_df(data, threshold=threshold, id_columns=id_columns)
        output_csv = output_csv or self._default_output_path(input_csv)
        result.to_csv(output_csv, index=False)
        return output_csv

    def _default_output_path(self, input_csv: str) -> str:
        base, ext = os.path.splitext(input_csv)
        return f"{base}_predictions.csv"


