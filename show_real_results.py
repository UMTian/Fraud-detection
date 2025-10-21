#!/usr/bin/env python3
"""
Show Real Fraud Detection Results
Displays actual outputs from the fraud detection system
"""

import pandas as pd
from enhanced_fraud_detector import EnhancedFraudDetector

def show_real_results():
    """Show real fraud detection results"""
    print("🔍 REAL FRAUD DETECTION RESULTS")
    print("=" * 80)
    
    # Load real data
    df = pd.read_csv('mini_fraud_data.csv').head(20)
    print(f"📊 Input Data Shape: {df.shape}")
    print(f"📋 Sample Input Data:")
    print(df.head().to_string())
    print("\n" + "=" * 80)
    
    # Run fraud detection
    detector = EnhancedFraudDetector()
    result = detector.predict_enhanced(df, threshold=0.5)
    
    print(f"🚨 Output Shape: {result.shape}")
    print(f"📊 Output Columns: {list(result.columns)}")
    print("\n" + "=" * 80)
    
    # Show first 5 transactions with results
    print("FIRST 5 TRANSACTIONS - REAL RESULTS:")
    print("=" * 80)
    print(result.head().to_string())
    
    print("\n" + "=" * 80)
    
    # Risk score distribution
    print("RISK SCORE DISTRIBUTION:")
    print("=" * 80)
    high_risk = (result['Combined_Risk_Score'] > 0.8).sum()
    medium_risk = ((result['Combined_Risk_Score'] > 0.5) & (result['Combined_Risk_Score'] <= 0.8)).sum()
    low_risk = ((result['Combined_Risk_Score'] > 0.3) & (result['Combined_Risk_Score'] <= 0.5)).sum()
    safe = (result['Combined_Risk_Score'] <= 0.3).sum()
    
    print(f"🚨 High Risk (>0.8): {high_risk}")
    print(f"⚠️ Medium Risk (0.5-0.8): {medium_risk}")
    print(f"📊 Low Risk (0.3-0.5): {low_risk}")
    print(f"✅ Safe (≤0.3): {safe}")
    
    print(f"\n📈 Average Risk Score: {result['Combined_Risk_Score'].mean():.3f}")
    print(f"🎯 Fraud Rate: {(result['Predicted_Class'] == 1).mean():.1%}")
    
    print("\n" + "=" * 80)
    
    # Show detailed fraud type scores
    print("DETAILED FRAUD TYPE SCORES:")
    print("=" * 80)
    fraud_columns = [col for col in result.columns if 'Score' in col and col != 'Predicted_Prob']
    
    for col in fraud_columns:
        high_count = (result[col] > 0.7).sum()
        medium_count = ((result[col] > 0.5) & (result[col] <= 0.7)).sum()
        low_count = ((result[col] > 0.3) & (result[col] <= 0.5)).sum()
        safe_count = (result[col] <= 0.3).sum()
        
        print(f"\n{col}:")
        print(f"  🚨 High (>0.7): {high_count}")
        print(f"  ⚠️ Medium (0.5-0.7): {medium_count}")
        print(f"  📊 Low (0.3-0.5): {low_count}")
        print(f"  ✅ Safe (≤0.3): {safe_count}")
        print(f"  📈 Average: {result[col].mean():.3f}")
    
    print("\n" + "=" * 80)
    
    # Show actual vs predicted
    if 'Actual' in result.columns:
        print("ACTUAL VS PREDICTED COMPARISON:")
        print("=" * 80)
        correct = (result['Predicted_Class'] == result['Actual']).sum()
        total = len(result)
        accuracy = correct / total * 100
        
        print(f"✅ Correct Predictions: {correct}/{total}")
        print(f"📊 Accuracy: {accuracy:.1f}%")
        print(f"🚨 False Positives: {(result['Predicted_Class'] == 1) & (result['Actual'] == 0).sum()}")
        print(f"❌ False Negatives: {(result['Predicted_Class'] == 0) & (result['Actual'] == 1).sum()}")
    
    print("\n" + "=" * 80)
    
    # Show sample of high-risk transactions
    high_risk_tx = result[result['Combined_Risk_Score'] > 0.5]
    if len(high_risk_tx) > 0:
        print("HIGH-RISK TRANSACTIONS:")
        print("=" * 80)
        print(high_risk_tx[['Predicted_Prob', 'Combined_Risk_Score', 'Carding_Score', 'ATO_Score', 'ML_Score']].to_string())
    
    return result

if __name__ == "__main__":
    try:
        results = show_real_results()
        print("\n🎉 Real results displayed successfully!")
    except Exception as e:
        print(f"\n❌ Error showing results: {e}")
        import traceback
        traceback.print_exc()
