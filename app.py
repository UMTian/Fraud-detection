import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
from sklearn.metrics import confusion_matrix, classification_report
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import json
from datetime import datetime
import time

# Import our enhanced fraud detector
try:
    from enhanced_fraud_detector import EnhancedFraudDetector
    ENHANCED_AVAILABLE = True
except ImportError:
    ENHANCED_AVAILABLE = False
    st.warning("⚠️ Enhanced fraud detector not available. Using basic fraud detection only.")

# Import production fraud detector if available
try:
    from production_fraud_detector import ProductionFraudDetector
    PRODUCTION_AVAILABLE = True
except ImportError:
    PRODUCTION_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="🚨 Advanced Fraud Detection System",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #ff4b4b;
        text-align: center;
        margin-bottom: 2rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    .fraud-alert {
        background-color: #ffebee;
        border-left: 5px solid #f44336;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    .success-box {
        background-color: #e8f5e8;
        border-left: 5px solid #4caf50;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    .info-box {
        background-color: #e3f2fd;
        border-left: 5px solid #2196f3;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        border: 1px solid #dee2e6;
        text-align: center;
    }
    .fraud-type-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def load_detector():
    """Load the appropriate fraud detector based on availability"""
    if PRODUCTION_AVAILABLE:
        try:
            detector = ProductionFraudDetector()
            st.success("🚀 Production fraud detector loaded successfully!")
            return detector, "production"
        except Exception as e:
            st.error(f"Failed to load production detector: {e}")
    
    if ENHANCED_AVAILABLE:
        try:
            detector = EnhancedFraudDetector()
            st.success("🔍 Enhanced fraud detector loaded successfully!")
            return detector, "enhanced"
        except Exception as e:
            st.error(f"Failed to load enhanced detector: {e}")
    
    # Fallback to basic detector
    try:
        from fraud_detector import FraudDetector
        detector = FraudDetector()
        st.warning("⚠️ Basic fraud detector loaded (limited capabilities)")
        return detector, "basic"
    except Exception as e:
        st.error(f"Failed to load any fraud detector: {e}")
        return None, None

def main():
    # Header
    st.markdown('<h1 class="main-header">🚨 Advanced Fraud Detection System</h1>', unsafe_allow_html=True)
    
    # Load detector
    detector, detector_type = load_detector()
    if detector is None:
        st.error("❌ No fraud detector available. Please check your installation.")
        return
    
    # Sidebar configuration
    st.sidebar.title("⚙️ Configuration")
    
    # Model directory selection
    model_dir = st.sidebar.selectbox(
        "📁 Model Directory",
        ["Fraud_Detection_Models-20250819T134818Z-1-001/Fraud_Detection_Models"],
        help="Select the directory containing your fraud detection models"
    )
    
    # Threshold configuration
    threshold = st.sidebar.slider(
        "🎯 Fraud Detection Threshold",
        min_value=0.1,
        max_value=0.9,
        value=0.5,
        step=0.05,
        help="Transactions with probability above this threshold are flagged as fraud"
    )
    
    # ID columns for tracking
    id_columns = st.sidebar.multiselect(
        "🆔 ID Columns",
        ["step", "type", "amount", "nameOrig", "nameDest"],
        default=["step", "type", "amount"],
        help="Select columns to include in results for transaction identification"
    )
    
    # Fraud detection mode
    detection_mode = st.sidebar.selectbox(
        "🔍 Detection Mode",
        ["Basic ML Model", "Enhanced Detection", "Production Ready"],
        index=1 if detector_type in ["enhanced", "production"] else 0,
        help="Select the level of fraud detection sophistication"
    )
    
    # Real-time monitoring toggle
    enable_monitoring = st.sidebar.checkbox(
        "📡 Enable Real-Time Monitoring",
        value=False,
        help="Enable real-time fraud detection and alerts"
    )
    
    # Main content area
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Data Input", 
        "🔍 Fraud Detection", 
        "📈 Results & Analytics",
        "🚨 Real-Time Monitor",
        "📋 Fraud Summary"
    ])
    
    # Tab 1: Data Input
    with tab1:
        st.header("📊 Data Input")
        
        input_method = st.radio(
            "Choose input method:",
            ["📁 Upload CSV File", "📝 Paste Data", "🎲 Generate Sample Data"]
        )
        
        df = None
        
        if input_method == "📁 Upload CSV File":
            uploaded_file = st.file_uploader(
                "Choose a CSV file",
                type=['csv'],
                help="Upload your transaction data in CSV format"
            )
            
            if uploaded_file is not None:
                try:
                    df = pd.read_csv(uploaded_file)
                    st.success(f"✅ File uploaded successfully! Loaded {len(df):,} transactions.")
                except Exception as e:
                    st.error(f"❌ Error reading file: {e}")
        
        elif input_method == "📝 Paste Data":
            st.info("📋 Paste your transaction data below (CSV format with headers)")
            pasted_data = st.text_area(
                "Paste CSV data here:",
                height=200,
                help="Paste your transaction data in CSV format. First row should contain column headers."
            )
            
            if pasted_data:
                try:
                    from io import StringIO
                    df = pd.read_csv(StringIO(pasted_data))
                    st.success(f"✅ Data parsed successfully! Loaded {len(df):,} transactions.")
                except Exception as e:
                    st.error(f"❌ Error parsing data: {e}")
        
        elif input_method == "🎲 Generate Sample Data":
            st.info("🎲 Generate sample transaction data for testing")
            
            num_transactions = st.slider("Number of transactions:", 100, 10000, 1000)
            
            if st.button("🎲 Generate Sample Data"):
                df = generate_sample_data(num_transactions)
                st.success(f"✅ Generated {len(df):,} sample transactions!")
        
        # Display data preview
        if df is not None:
            st.subheader("📋 Data Preview")
            st.dataframe(df.head(10))
            
            # Data statistics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Transactions", f"{len(df):,}")
            with col2:
                st.metric("Unique Users", f"{df['nameOrig'].nunique():,}")
            with col3:
                st.metric("Amount Range", f"${df['amount'].min():.2f} - ${df['amount'].max():,.2f}")
            with col4:
                st.metric("Time Range", f"{df['step'].min()} - {df['step'].max()} minutes")
            
            # Store data in session state
            st.session_state['transaction_data'] = df
            st.session_state['data_loaded'] = True
    
    # Tab 2: Fraud Detection
    with tab2:
        st.header("🔍 Fraud Detection")
        
        if not st.session_state.get('data_loaded', False):
            st.warning("⚠️ Please load data in the Data Input tab first.")
            return
        
        df = st.session_state['transaction_data']
        
        # Detection options
        st.subheader("🎯 Detection Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Fraud detection type
            fraud_types = st.multiselect(
                "🚨 Fraud Types to Detect:",
                ["Credit Card Fraud", "Account Takeover", "Money Laundering", "Identity Theft"],
                default=["Credit Card Fraud", "Account Takeover"],
                help="Select which types of fraud to detect"
            )
            
            # Risk scoring
            enable_risk_scoring = st.checkbox(
                "📊 Enable Risk Scoring",
                value=True,
                help="Calculate detailed risk scores for each transaction"
            )
        
        with col2:
            # Real-time processing
            enable_realtime = st.checkbox(
                "⚡ Real-Time Processing",
                value=False,
                help="Process transactions in real-time (may be slower for large datasets)"
            )
            
            # Save results
            save_results = st.checkbox(
                "💾 Save Results",
                value=True,
                help="Save detection results to CSV file"
            )
        
        # Run detection
        if st.button("🚀 Run Fraud Detection", type="primary"):
            with st.spinner("🔍 Running fraud detection..."):
                try:
                    start_time = time.time()
                    
                    if detector_type == "production":
                        # Production fraud detection
                        predictions = detector.detect_fraud_comprehensive(
                            df, 
                            threshold=threshold,
                            id_columns=id_columns
                        )
                        detection_type = "Production"
                        
                    elif detector_type == "enhanced":
                        # Enhanced fraud detection
                        predictions = detector.predict_enhanced(
                            df, 
                            threshold=threshold,
                            id_columns=id_columns
                        )
                        detection_type = "Enhanced"
                        
                    else:
                        # Basic fraud detection
                        predictions = detector.predict_df(
                            df, 
                            threshold=threshold,
                            id_columns=id_columns
                        )
                        detection_type = "Basic"
                    
                    end_time = time.time()
                    processing_time = end_time - start_time
                    
                    # Store results in session state
                    st.session_state['predictions'] = predictions
                    st.session_state['detection_type'] = detection_type
                    st.session_state['processing_time'] = processing_time
                    
                    # Success message
                    st.success(f"✅ {detection_type} fraud detection completed in {processing_time:.2f} seconds!")
                    
                    # Show quick summary
                    if 'Carding_Score' in predictions.columns:
                        high_carding = (predictions['Carding_Score'] > 0.7).sum()
                        st.info(f"🚨 High carding risk detected: {high_carding:,} transactions")
                    
                    if 'Overall_Risk_Score' in predictions.columns:
                        high_risk = (predictions['Overall_Risk_Score'] > 0.8).sum()
                        st.info(f"⚠️ High overall risk: {high_risk:,} transactions")
                    
                    # Save results if requested
                    if save_results:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"fraud_detection_results_{timestamp}.csv"
                        predictions.to_csv(filename, index=False)
                        st.success(f"💾 Results saved to: {filename}")
                
                except Exception as e:
                    st.error(f"❌ Error during fraud detection: {e}")
                    import traceback
                    st.code(traceback.format_exc())
    
    # Tab 3: Results & Analytics
    with tab3:
        st.header("📈 Results & Analytics")
        
        if 'predictions' not in st.session_state:
            st.warning("⚠️ Please run fraud detection first.")
            return
        
        predictions = st.session_state['predictions']
        detection_type = st.session_state.get('detection_type', 'Unknown')
        
        st.info(f"🔍 Showing results from {detection_type} fraud detection")
        
        # Key Performance Indicators
        st.subheader("📊 Key Performance Indicators")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_tx = len(predictions)
            st.metric("Total Transactions", f"{total_tx:,}")
        
        with col2:
            if 'Predicted_Class' in predictions.columns:
                fraud_count = (predictions['Predicted_Class'] == 1).sum()
                fraud_rate = (fraud_count / total_tx) * 100
                st.metric("Fraud Rate", f"{fraud_rate:.2f}%", f"{fraud_count:,} transactions")
            else:
                st.metric("Fraud Rate", "N/A")
        
        with col3:
            if 'Carding_Score' in predictions.columns:
                high_carding = (predictions['Carding_Score'] > 0.7).sum()
                carding_rate = (high_carding / total_tx) * 100
                st.metric("High Carding Risk", f"{carding_rate:.2f}%", f"{high_carding:,} transactions")
            else:
                st.metric("Carding Risk", "N/A")
        
        with col4:
            if 'Overall_Risk_Score' in predictions.columns:
                high_risk = (predictions['Overall_Risk_Score'] > 0.8).sum()
                risk_rate = (high_risk / total_tx) * 100
                st.metric("High Risk", f"{risk_rate:.2f}%", f"{high_risk:,} transactions")
            else:
                st.metric("Risk Level", "N/A")
        
        # Fraud Type Analysis
        if detection_type in ["Enhanced", "Production"]:
            st.subheader("🚨 Fraud Type Analysis")
            
            fraud_types_cols = [col for col in predictions.columns if 'Score' in col and col != 'Predicted_Prob']
            
            if fraud_types_cols:
                col1, col2 = st.columns(2)
                
                with col1:
                    # Fraud type distribution
                    fraud_type_data = []
                    for col in fraud_types_cols:
                        high_risk_count = (predictions[col] > 0.7).sum()
                        fraud_type_data.append({
                            'Fraud Type': col.replace('_Score', ''),
                            'High Risk Count': high_risk_count,
                            'Percentage': (high_risk_count / total_tx) * 100
                        })
                    
                    fraud_type_df = pd.DataFrame(fraud_type_data)
                    
                    fig = px.bar(
                        fraud_type_df,
                        x='Fraud Type',
                        y='High Risk Count',
                        title="High Risk Transactions by Fraud Type",
                        color='Percentage',
                        color_continuous_scale='Reds'
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    # Risk score distribution
                    fig = px.histogram(
                        predictions,
                        x='Overall_Risk_Score' if 'Overall_Risk_Score' in predictions.columns else fraud_types_cols[0],
                        nbins=20,
                        title="Risk Score Distribution",
                        labels={'value': 'Risk Score', 'count': 'Number of Transactions'}
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        # Transaction Details
        st.subheader("📋 Transaction Details")
        
        # Filter options
        col1, col2, col3 = st.columns(3)
        
        with col1:
            risk_filter = st.selectbox(
                "Filter by Risk Level:",
                ["All", "High Risk", "Medium Risk", "Low Risk", "Safe"]
            )
        
        with col2:
            if 'Carding_Score' in predictions.columns:
                carding_filter = st.selectbox(
                    "Filter by Carding Risk:",
                    ["All", "High (>0.7)", "Medium (0.5-0.7)", "Low (<0.5)"]
                )
            else:
                carding_filter = "All"
        
        with col3:
            sort_by = st.selectbox(
                "Sort by:",
                ["Risk Score", "Amount", "Time", "Carding Score"] if 'Carding_Score' in predictions.columns else ["Risk Score", "Amount", "Time"]
            )
        
        # Apply filters
        filtered_predictions = predictions.copy()
        
        if risk_filter != "All":
            if 'Overall_Risk_Score' in filtered_predictions.columns:
                if risk_filter == "High Risk":
                    filtered_predictions = filtered_predictions[filtered_predictions['Overall_Risk_Score'] > 0.8]
                elif risk_filter == "Medium Risk":
                    filtered_predictions = filtered_predictions[(filtered_predictions['Overall_Risk_Score'] > 0.5) & (filtered_predictions['Overall_Risk_Score'] <= 0.8)]
                elif risk_filter == "Low Risk":
                    filtered_predictions = filtered_predictions[(filtered_predictions['Overall_Risk_Score'] > 0.3) & (filtered_predictions['Overall_Risk_Score'] <= 0.5)]
                elif risk_filter == "Safe":
                    filtered_predictions = filtered_predictions[filtered_predictions['Overall_Risk_Score'] <= 0.3]
        
        if carding_filter != "All" and 'Carding_Score' in filtered_predictions.columns:
            if carding_filter == "High (>0.7)":
                filtered_predictions = filtered_predictions[filtered_predictions['Carding_Score'] > 0.7]
            elif carding_filter == "Medium (0.5-0.7)":
                filtered_predictions = filtered_predictions[(filtered_predictions['Carding_Score'] > 0.5) & (filtered_predictions['Carding_Score'] <= 0.7)]
            elif carding_filter == "Low (<0.5)":
                filtered_predictions = filtered_predictions[filtered_predictions['Carding_Score'] < 0.5]
        
        # Sort data
        if sort_by == "Risk Score" and 'Overall_Risk_Score' in filtered_predictions.columns:
            filtered_predictions = filtered_predictions.sort_values('Overall_Risk_Score', ascending=False)
        elif sort_by == "Amount":
            filtered_predictions = filtered_predictions.sort_values('amount', ascending=False)
        elif sort_by == "Time":
            filtered_predictions = filtered_predictions.sort_values('step', ascending=False)
        elif sort_by == "Carding Score" and 'Carding_Score' in filtered_predictions.columns:
            filtered_predictions = filtered_predictions.sort_values('Carding_Score', ascending=False)
        
        # Display filtered results
        st.info(f"📊 Showing {len(filtered_predictions):,} filtered transactions")
        st.dataframe(filtered_predictions.head(20))
        
        # Download filtered results
        if len(filtered_predictions) > 0:
            csv = filtered_predictions.to_csv(index=False)
            st.download_button(
                label="📥 Download Filtered Results",
                data=csv,
                file_name=f"filtered_fraud_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    
    # Tab 4: Real-Time Monitor
    with tab4:
        st.header("🚨 Real-Time Monitor")
        
        if not enable_monitoring:
            st.info("📡 Enable real-time monitoring in the sidebar to use this feature.")
            return
        
        st.subheader("⚡ Live Fraud Detection")
        
        # Real-time transaction input
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📝 Single Transaction")
            
            # Single transaction input
            tx_amount = st.number_input("Amount ($)", min_value=0.01, value=100.00, step=0.01)
            tx_type = st.selectbox("Transaction Type", ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT"])
            tx_step = st.number_input("Time Step (minutes)", min_value=0, value=100, step=1)
            
            if st.button("🔍 Check Transaction"):
                # Create single transaction data
                single_tx = pd.DataFrame({
                    'step': [tx_step],
                    'amount': [tx_amount],
                    'type': [tx_type],
                    'nameOrig': ['TEST_USER'],
                    'nameDest': ['TEST_DEST'],
                    'oldbalanceOrg': [1000.0],
                    'newbalanceOrg': [1000.0 - tx_amount],
                    'oldbalanceDest': [0.0],
                    'newbalanceDest': [tx_amount]
                })
                
                # Run detection
                try:
                    if detector_type == "production":
                        result = detector.detect_fraud_comprehensive(single_tx, threshold=threshold)
                    elif detector_type == "enhanced":
                        result = detector.predict_enhanced(single_tx, threshold=threshold)
                    else:
                        result = detector.predict_df(single_tx, threshold=threshold)
                    
                    # Display result
                    st.subheader("🔍 Detection Result")
                    
                    if 'Predicted_Class' in result.columns:
                        is_fraud = result['Predicted_Class'].iloc[0] == 1
                        fraud_prob = result['Predicted_Prob'].iloc[0]
                        
                        if is_fraud:
                            st.error(f"🚨 FRAUD DETECTED! Probability: {fraud_prob:.1%}")
                        else:
                            st.success(f"✅ Transaction appears legitimate. Risk: {fraud_prob:.1%}")
                    
                    # Show detailed scores
                    if 'Overall_Risk_Score' in result.columns:
                        risk_score = result['Overall_Risk_Score'].iloc[0]
                        st.metric("Overall Risk Score", f"{risk_score:.3f}")
                    
                    if 'Carding_Score' in result.columns:
                        carding_score = result['Carding_Score'].iloc[0]
                        st.metric("Carding Risk Score", f"{carding_score:.3f}")
                    
                    # Show indicators
                    if 'Risk_Indicators' in result.columns:
                        indicators = result['Risk_Indicators'].iloc[0]
                        if indicators:
                            st.info(f"🚨 Risk Indicators: {indicators}")
                    
                    # Recommended action
                    if 'Recommended_Action' in result.columns:
                        action = result['Recommended_Action'].iloc[0]
                        if action == 'BLOCK':
                            st.error("🚫 RECOMMENDED ACTION: BLOCK TRANSACTION")
                        elif action == 'REVIEW':
                            st.warning("⚠️ RECOMMENDED ACTION: MANUAL REVIEW")
                        elif action == 'MONITOR':
                            st.info("👁️ RECOMMENDED ACTION: MONITOR")
                        else:
                            st.success("✅ RECOMMENDED ACTION: APPROVE")
                
                except Exception as e:
                    st.error(f"❌ Error during detection: {e}")
        
        with col2:
            st.subheader("📊 Batch Processing")
            
            # Batch transaction input
            batch_size = st.number_input("Number of transactions", min_value=1, max_value=100, value=10)
            
            if st.button("🔍 Process Batch"):
                # Generate sample batch data
                batch_data = generate_sample_data(batch_size)
                
                # Run batch detection
                try:
                    with st.spinner("🔍 Processing batch..."):
                        if detector_type == "production":
                            batch_results = detector.detect_fraud_comprehensive(batch_data, threshold=threshold)
                        elif detector_type == "enhanced":
                            batch_results = detector.predict_enhanced(batch_data, threshold=threshold)
                        else:
                            batch_results = detector.predict_df(batch_data, threshold=threshold)
                    
                    # Show batch results summary
                    st.success(f"✅ Batch processing completed! Processed {len(batch_results):,} transactions.")
                    
                    # Summary metrics
                    if 'Predicted_Class' in batch_results.columns:
                        fraud_count = (batch_results['Predicted_Class'] == 1).sum()
                        fraud_rate = (fraud_count / len(batch_results)) * 100
                        st.metric("Batch Fraud Rate", f"{fraud_rate:.1f}%")
                    
                    if 'Overall_Risk_Score' in batch_results.columns:
                        avg_risk = batch_results['Overall_Risk_Score'].mean()
                        st.metric("Average Risk Score", f"{avg_risk:.3f}")
                    
                    # Show high-risk transactions
                    if 'Overall_Risk_Score' in batch_results.columns:
                        high_risk = batch_results[batch_results['Overall_Risk_Score'] > 0.7]
                        if len(high_risk) > 0:
                            st.warning(f"⚠️ {len(high_risk):,} high-risk transactions detected")
                            st.dataframe(high_risk[['amount', 'type', 'Overall_Risk_Score']].head(5))
                
                except Exception as e:
                    st.error(f"❌ Error during batch processing: {e}")
    
    # Tab 5: Fraud Summary
    with tab5:
        st.header("📋 Fraud Summary")
        
        if 'predictions' not in st.session_state:
            st.warning("⚠️ Please run fraud detection first.")
            return
        
        predictions = st.session_state['predictions']
        detection_type = st.session_state.get('detection_type', 'Unknown')
        
        # Overall summary
        st.subheader("📊 Overall Summary")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Basic statistics
            total_tx = len(predictions)
            st.metric("Total Transactions", f"{total_tx:,}")
            
            if 'Predicted_Class' in predictions.columns:
                fraud_count = (predictions['Predicted_Class'] == 1).sum()
                fraud_rate = (fraud_count / total_tx) * 100
                st.metric("Fraud Rate", f"{fraud_rate:.2f}%")
            
            if 'processing_time' in st.session_state:
                st.metric("Processing Time", f"{st.session_state['processing_time']:.2f}s")
        
        with col2:
            # Risk distribution
            if 'Overall_Risk_Score' in predictions.columns:
                high_risk = (predictions['Overall_Risk_Score'] > 0.8).sum()
                medium_risk = ((predictions['Overall_Risk_Score'] > 0.5) & (predictions['Overall_Risk_Score'] <= 0.8)).sum()
                low_risk = ((predictions['Overall_Risk_Score'] > 0.3) & (predictions['Overall_Risk_Score'] <= 0.5)).sum()
                safe = (predictions['Overall_Risk_Score'] <= 0.3).sum()
                
                st.metric("High Risk", f"{high_risk:,}")
                st.metric("Medium Risk", f"{medium_risk:,}")
                st.metric("Low Risk", f"{low_risk:,}")
                st.metric("Safe", f"{safe:,}")
        
        # Fraud type breakdown
        if detection_type in ["Enhanced", "Production"]:
            st.subheader("🚨 Fraud Type Breakdown")
            
            fraud_types_data = []
            
            # Carding analysis
            if 'Carding_Score' in predictions.columns:
                high_carding = (predictions['Carding_Score'] > 0.7).sum()
                medium_carding = ((predictions['Carding_Score'] > 0.5) & (predictions['Carding_Score'] <= 0.7)).sum()
                low_carding = (predictions['Carding_Score'] <= 0.5).sum()
                
                fraud_types_data.append({
                    'Fraud Type': 'Carding',
                    'High Risk': high_carding,
                    'Medium Risk': medium_carding,
                    'Low Risk': low_carding
                })
            
            # ATO analysis
            if 'ATO_Score' in predictions.columns:
                high_ato = (predictions['ATO_Score'] > 0.7).sum()
                medium_ato = ((predictions['ATO_Score'] > 0.5) & (predictions['ATO_Score'] <= 0.7)).sum()
                low_ato = (predictions['ATO_Score'] <= 0.5).sum()
                
                fraud_types_data.append({
                    'Fraud Type': 'Account Takeover',
                    'High Risk': high_ato,
                    'Medium Risk': medium_ato,
                    'Low Risk': low_ato
                })
            
            # Money laundering analysis
            if 'ML_Score' in predictions.columns:
                high_ml = (predictions['ML_Score'] > 0.7).sum()
                medium_ml = ((predictions['ML_Score'] > 0.5) & (predictions['ML_Score'] <= 0.7)).sum()
                low_ml = (predictions['ML_Score'] <= 0.5).sum()
                
                fraud_types_data.append({
                    'Fraud Type': 'Money Laundering',
                    'High Risk': high_ml,
                    'Medium Risk': medium_ml,
                    'Low Risk': low_ml
                })
            
            if fraud_types_data:
                fraud_types_df = pd.DataFrame(fraud_types_data)
                st.dataframe(fraud_types_df, use_container_width=True)
                
                # Visualization
                fig = px.bar(
                    fraud_types_df,
                    x='Fraud Type',
                    y=['High Risk', 'Medium Risk', 'Low Risk'],
                    title="Risk Distribution by Fraud Type",
                    barmode='stack'
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Top risk indicators
        if 'Risk_Indicators' in predictions.columns:
            st.subheader("🔍 Top Risk Indicators")
            
            all_indicators = []
            for indicators in predictions['Risk_Indicators']:
                if indicators:
                    all_indicators.extend(indicators.split(';'))
            
            if all_indicators:
                from collections import Counter
                indicator_counts = Counter(all_indicators)
                
                # Top 10 indicators
                top_indicators = indicator_counts.most_common(10)
                
                indicator_data = []
                for indicator, count in top_indicators:
                    if indicator:
                        percentage = (count / total_tx) * 100
                        indicator_data.append({
                            'Indicator': indicator,
                            'Count': count,
                            'Percentage': percentage
                        })
                
                indicator_df = pd.DataFrame(indicator_data)
                st.dataframe(indicator_df, use_container_width=True)
                
                # Visualization
                fig = px.bar(
                    indicator_df,
                    x='Indicator',
                    y='Count',
                    title="Top Risk Indicators",
                    color='Percentage',
                    color_continuous_scale='Reds'
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Recommendations
        st.subheader("💡 Recommendations")
        
        recommendations = []
        
        # Generate recommendations based on results
        if 'Predicted_Class' in predictions.columns:
            fraud_rate = (predictions['Predicted_Class'] == 1).mean()
            if fraud_rate > 0.1:
                recommendations.append("🚨 High fraud rate detected. Consider tightening fraud rules and increasing manual review.")
            elif fraud_rate > 0.05:
                recommendations.append("⚠️ Moderate fraud rate detected. Review current fraud detection thresholds.")
            else:
                recommendations.append("✅ Low fraud rate. Current fraud detection appears effective.")
        
        if 'Carding_Score' in predictions.columns:
            high_carding_rate = (predictions['Carding_Score'] > 0.7).mean()
            if high_carding_rate > 0.05:
                recommendations.append("🚨 High carding risk detected. Implement stricter velocity limits and amount testing detection.")
            elif high_carding_rate > 0.02:
                recommendations.append("⚠️ Moderate carding risk. Review carding detection rules.")
        
        if 'Overall_Risk_Score' in predictions.columns:
            high_risk_rate = (predictions['Overall_Risk_Score'] > 0.8).mean()
            if high_risk_rate > 0.05:
                recommendations.append("🚨 High overall risk rate. Consider implementing additional fraud prevention measures.")
        
        if not recommendations:
            recommendations.append("✅ No specific recommendations at this time. Continue monitoring fraud patterns.")
        
        for i, rec in enumerate(recommendations, 1):
            st.info(f"{i}. {rec}")
        
        # Export summary
        if st.button("📥 Export Summary Report"):
            # Generate summary report
            summary_report = generate_summary_report(predictions, detection_type)
            
            # Download report
            st.download_button(
                label="📥 Download Summary Report",
                data=summary_report,
                file_name=f"fraud_summary_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )

def generate_sample_data(num_transactions):
    """Generate sample transaction data for testing"""
    np.random.seed(42)
    
    # Generate realistic transaction data
    step = np.random.randint(0, 1000, num_transactions)
    amount = np.random.exponential(100, num_transactions)  # Exponential distribution for amounts
    amount = np.clip(amount, 0.01, 10000)  # Clip to reasonable range
    
    # Transaction types with realistic distribution
    types = np.random.choice(['PAYMENT', 'TRANSFER', 'CASH_OUT', 'DEBIT'], 
                           num_transactions, p=[0.4, 0.3, 0.2, 0.1])
    
    # Generate user names
    user_ids = [f"USER_{i:06d}" for i in range(num_transactions)]
    dest_ids = [f"DEST_{i:06d}" for i in range(num_transactions)]
    
    # Generate balances
    old_balance_org = np.random.exponential(1000, num_transactions)
    new_balance_org = old_balance_org - amount
    old_balance_dest = np.random.exponential(100, num_transactions)
    new_balance_dest = old_balance_dest + amount
    
    # Create DataFrame
    df = pd.DataFrame({
        'step': step,
        'amount': amount,
        'type': types,
        'nameOrig': user_ids,
        'nameDest': dest_ids,
        'oldbalanceOrg': old_balance_org,
        'newbalanceOrg': new_balance_org,
        'oldbalanceDest': old_balance_dest,
        'newbalanceDest': new_balance_dest
    })
    
    return df

def generate_summary_report(predictions, detection_type):
    """Generate a comprehensive summary report"""
    report = []
    report.append("=" * 60)
    report.append("FRAUD DETECTION SUMMARY REPORT")
    report.append("=" * 60)
    report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append(f"Detection Type: {detection_type}")
    report.append(f"Total Transactions: {len(predictions):,}")
    report.append("")
    
    # Basic fraud detection results
    if 'Predicted_Class' in predictions.columns:
        fraud_count = (predictions['Predicted_Class'] == 1).sum()
        fraud_rate = (fraud_count / len(predictions)) * 100
        report.append(f"Fraud Detection Results:")
        report.append(f"  - Fraudulent Transactions: {fraud_count:,}")
        report.append(f"  - Fraud Rate: {fraud_rate:.2f}%")
        report.append(f"  - Legitimate Transactions: {len(predictions) - fraud_count:,}")
        report.append("")
    
    # Risk score analysis
    if 'Overall_Risk_Score' in predictions.columns:
        high_risk = (predictions['Overall_Risk_Score'] > 0.8).sum()
        medium_risk = ((predictions['Overall_Risk_Score'] > 0.5) & (predictions['Overall_Risk_Score'] <= 0.8)).sum()
        low_risk = ((predictions['Overall_Risk_Score'] > 0.3) & (predictions['Overall_Risk_Score'] <= 0.5)).sum()
        safe = (predictions['Overall_Risk_Score'] <= 0.3).sum()
        
        report.append("Risk Score Distribution:")
        report.append(f"  - High Risk (>0.8): {high_risk:,} transactions")
        report.append(f"  - Medium Risk (0.5-0.8): {medium_risk:,} transactions")
        report.append(f"  - Low Risk (0.3-0.5): {low_risk:,} transactions")
        report.append(f"  - Safe (≤0.3): {safe:,} transactions")
        report.append("")
    
    # Fraud type analysis
    if detection_type in ["Enhanced", "Production"]:
        report.append("Fraud Type Analysis:")
        
        if 'Carding_Score' in predictions.columns:
            high_carding = (predictions['Carding_Score'] > 0.7).sum()
            report.append(f"  - High Carding Risk: {high_carding:,} transactions")
        
        if 'ATO_Score' in predictions.columns:
            high_ato = (predictions['ATO_Score'] > 0.7).sum()
            report.append(f"  - High ATO Risk: {high_ato:,} transactions")
        
        if 'ML_Score' in predictions.columns:
            high_ml = (predictions['ML_Score'] > 0.7).sum()
            report.append(f"  - High Money Laundering Risk: {high_ml:,} transactions")
        
        report.append("")
    
    # Top risk indicators
    if 'Risk_Indicators' in predictions.columns:
        all_indicators = []
        for indicators in predictions['Risk_Indicators']:
            if indicators:
                all_indicators.extend(indicators.split(';'))
        
        if all_indicators:
            from collections import Counter
            indicator_counts = Counter(all_indicators)
            top_indicators = indicator_counts.most_common(10)
            
            report.append("Top Risk Indicators:")
            for indicator, count in top_indicators:
                if indicator:
                    percentage = (count / len(predictions)) * 100
                    report.append(f"  - {indicator}: {count:,} transactions ({percentage:.1f}%)")
            report.append("")
    
    # Recommendations
    report.append("Recommendations:")
    if 'Predicted_Class' in predictions.columns:
        fraud_rate = (predictions['Predicted_Class'] == 1).mean()
        if fraud_rate > 0.1:
            report.append("  - High fraud rate detected. Consider tightening fraud rules.")
        elif fraud_rate > 0.05:
            report.append("  - Moderate fraud rate. Review current thresholds.")
        else:
            report.append("  - Low fraud rate. Current detection appears effective.")
    
    if 'Carding_Score' in predictions.columns:
        high_carding_rate = (predictions['Carding_Score'] > 0.7).mean()
        if high_carding_rate > 0.05:
            report.append("  - High carding risk. Implement stricter velocity limits.")
    
    report.append("")
    report.append("=" * 60)
    
    return "\n".join(report)

if __name__ == "__main__":
    main()


