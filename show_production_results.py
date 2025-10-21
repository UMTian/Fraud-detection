#!/usr/bin/env python3
"""
Show Production Fraud Detection Results
Displays actual outputs from the production fraud detector
"""

import pandas as pd
from production_fraud_detector import ProductionFraudDetector

def show_production_results():
    """Show production fraud detection results"""
    print("🏭 PRODUCTION FRAUD DETECTION RESULTS")
    print("=" * 80)
    
    # Load real data
    df = pd.read_csv('mini_fraud_data.csv').head(10)
    print(f"📊 Input Data Shape: {df.shape}")
    
    # Run production fraud detection
    detector = ProductionFraudDetector()
    result = detector.detect_fraud_comprehensive(df, threshold=0.5)
    
    print(f"🚨 Output Shape: {result.shape}")
    print(f"📊 Output Columns: {list(result.columns)}")
    print("\n" + "=" * 80)
    
    # Show first 5 transactions with results
    print("FIRST 5 TRANSACTIONS - PRODUCTION RESULTS:")
    print("=" * 80)
    
    # Select key columns for display
    display_cols = ['Predicted_Prob', 'Predicted_Class', 'Overall_Risk_Score', 
                    'IP_Risk_Score', 'Device_Risk_Score', 'Geographic_Risk_Score',
                    'Risk_Level', 'Recommended_Action']
    
    available_cols = [col for col in display_cols if col in result.columns]
    print(result[available_cols].head().to_string())
    
    print("\n" + "=" * 80)
    
    # Risk level distribution
    if 'Risk_Level' in result.columns:
        print("RISK LEVEL DISTRIBUTION:")
        print("=" * 80)
        risk_distribution = result['Risk_Level'].value_counts()
        for level, count in risk_distribution.items():
            print(f"   {level}: {count}")
    
    # Recommended actions
    if 'Recommended_Action' in result.columns:
        print("\nRECOMMENDED ACTIONS:")
        print("=" * 80)
        action_distribution = result['Recommended_Action'].value_counts()
        for action, count in action_distribution.items():
            print(f"   {action}: {count}")
    
    print("\n" + "=" * 80)
    
    # Show risk scores breakdown
    risk_score_cols = [col for col in result.columns if 'Risk_Score' in col]
    if risk_score_cols:
        print("DETAILED RISK SCORES:")
        print("=" * 80)
        for col in risk_score_cols:
            avg_score = result[col].mean()
            max_score = result[col].max()
            min_score = result[col].min()
            print(f"\n{col}:")
            print(f"  📊 Average: {avg_score:.3f}")
            print(f"  📈 Maximum: {max_score:.3f}")
            print(f"  📉 Minimum: {min_score:.3f}")
    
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
    
    return result

if __name__ == "__main__":
    try:
        results = show_production_results()
        print("\n🎉 Production results displayed successfully!")
    except Exception as e:
        print(f"\n❌ Error showing production results: {e}")
        import traceback
        traceback.print_exc()
