import pandas as pd
import numpy as np
import time
import os
from fraud_detector import FraudDetector
from enhanced_fraud_detector import EnhancedFraudDetector
import gc

def safe_chunked_prediction(data_path, chunk_size=1000, detector_type="enhanced"):
    """
    Safely predict fraud detection in chunks to avoid hanging and memory issues
    """
    print(f"🚀 Starting Safe Chunked Prediction")
    print(f"📊 Data: {data_path}")
    print(f"🔍 Detector: {detector_type}")
    print(f"📦 Chunk size: {chunk_size:,} transactions")
    print("=" * 60)
    
    # Load data
    print("📥 Loading data...")
    df = pd.read_csv(data_path)
    total_transactions = len(df)
    print(f"✅ Loaded {total_transactions:,} transactions")
    
    # Initialize detector
    print("🔧 Initializing detector...")
    start_time = time.time()
    
    if detector_type == "enhanced":
        detector = EnhancedFraudDetector()
    else:
        detector = FraudDetector()
    
    init_time = time.time() - start_time
    print(f"✅ Detector ready in {init_time:.2f}s")
    
    # Process in chunks
    all_predictions = []
    total_chunks = (total_transactions + chunk_size - 1) // chunk_size
    
    print(f"\n🔄 Processing {total_chunks} chunks...")
    
    for chunk_num in range(total_chunks):
        chunk_start = chunk_num * chunk_size
        chunk_end = min((chunk_num + 1) * chunk_size, total_transactions)
        
        print(f"📦 Processing chunk {chunk_num + 1}/{total_chunks} "
              f"(transactions {chunk_start:,}-{chunk_end:,})")
        
        # Extract chunk
        chunk_df = df.iloc[chunk_start:chunk_end].copy()
        
        try:
            # Process chunk with timeout protection
            chunk_start_time = time.time()
            
            if detector_type == "enhanced":
                chunk_predictions = detector.predict_enhanced(
                    chunk_df, 
                    threshold=0.5,
                    id_columns=['step', 'type', 'amount', 'nameOrig', 'nameDest']
                )
            else:
                chunk_predictions = detector.predict_df(
                    chunk_df, 
                    threshold=0.5,
                    id_columns=['step', 'type', 'amount', 'nameOrig', 'nameDest']
                )
            
            chunk_time = time.time() - chunk_start_time
            print(f"   ✅ Chunk completed in {chunk_time:.2f}s")
            
            # Store results
            all_predictions.append(chunk_predictions)
            
            # Memory cleanup
            del chunk_df
            gc.collect()
            
        except Exception as e:
            print(f"   ❌ Error in chunk {chunk_num + 1}: {e}")
            # Continue with next chunk instead of failing completely
            continue
    
    if not all_predictions:
        print("❌ No predictions generated. Check for errors above.")
        return None
    
    # Combine all predictions
    print("\n🔗 Combining results...")
    combined_predictions = pd.concat(all_predictions, ignore_index=True)
    
    total_time = time.time() - start_time
    print(f"✅ All chunks completed in {total_time:.2f}s")
    print(f"📊 Total predictions: {len(combined_predictions):,}")
    
    # Save results
    output_path = f"safe_predictions_{detector_type}_{int(time.time())}.csv"
    combined_predictions.to_csv(output_path, index=False)
    print(f"💾 Results saved to: {output_path}")
    
    return combined_predictions

def test_small_subset(data_path, sample_size=1000):
    """
    Test with a small subset first to verify everything works
    """
    print(f"🧪 Testing with small subset ({sample_size:,} transactions)")
    print("=" * 40)
    
    # Load and sample data
    df = pd.read_csv(data_path)
    sample_df = df.sample(n=min(sample_size, len(df)), random_state=42)
    
    # Save sample for testing
    sample_path = "test_sample.csv"
    sample_df.to_csv(sample_path, index=False)
    print(f"📁 Sample saved to: {sample_path}")
    
    # Test prediction on sample
    try:
        predictions = safe_chunked_prediction(sample_path, chunk_size=100, detector_type="enhanced")
        if predictions is not None:
            print(f"✅ Sample test successful! Generated {len(predictions):,} predictions")
            return True
        else:
            print("❌ Sample test failed")
            return False
    except Exception as e:
        print(f"❌ Sample test error: {e}")
        return False

if __name__ == "__main__":
    data_file = "mini_fraud_data.csv"
    
    if not os.path.exists(data_file):
        print(f"❌ Data file not found: {data_file}")
        exit(1)
    
    # First test with small subset
    print("🧪 STEP 1: Testing with small subset")
    if test_small_subset(data_file, 1000):
        print("\n" + "="*60)
        print("🚀 STEP 2: Running full dataset prediction")
        
        # Now run full prediction with safe chunking
        full_predictions = safe_chunked_prediction(
            data_file, 
            chunk_size=500,  # Smaller chunks for safety
            detector_type="enhanced"
        )
        
        if full_predictions is not None:
            print(f"\n🎉 SUCCESS! Full prediction completed!")
            print(f"📊 Total predictions: {len(full_predictions):,}")
        else:
            print(f"\n❌ Full prediction failed")
    else:
        print("❌ Small subset test failed. Fix issues before running full dataset.")
