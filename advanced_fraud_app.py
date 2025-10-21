import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time
import os

# Import fraud detectors
try:
    from enhanced_fraud_detector import EnhancedFraudDetector
    ENHANCED_AVAILABLE = True
except ImportError:
    ENHANCED_AVAILABLE = False

try:
    from production_fraud_detector import ProductionFraudDetector
    PRODUCTION_AVAILABLE = True
except ImportError:
    PRODUCTION_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="🚨 Advanced Fraud Detection System",
    page_icon="🚨",
    layout="wide"
)

# Custom CSS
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
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        border: 1px solid #dee2e6;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def load_detector():
    """Load the best available fraud detector"""
    if PRODUCTION_AVAILABLE:
        try:
            detector = ProductionFraudDetector()
            return detector, "Production"
        except Exception as e:
            st.error(f"Production detector failed: {e}")
    
    if ENHANCED_AVAILABLE:
        try:
            detector = EnhancedFraudDetector()
            return detector, "Enhanced"
        except Exception as e:
            st.error(f"Enhanced detector failed: {e}")
    
    # Fallback to basic
    try:
        from fraud_detector import FraudDetector
        detector = FraudDetector()
        return detector, "Basic"
    except Exception as e:
        st.error(f"Basic detector failed: {e}")
        return None, None

def main():
    # Header
    st.markdown('<h1 class="main-header">🚨 Advanced Fraud Detection System</h1>', unsafe_allow_html=True)
    
    # Load detector
    detector, detector_type = load_detector()
    if detector is None:
        st.error("❌ No fraud detector available!")
        return
    
    st.success(f"✅ {detector_type} fraud detector loaded successfully!")
    
    # Sidebar
    st.sidebar.title("⚙️ Configuration")
    
    threshold = st.sidebar.slider(
        "🎯 Fraud Threshold",
        min_value=0.1,
        max_value=0.9,
        value=0.5,
        step=0.05
    )
    
    enable_realtime = st.sidebar.checkbox("📡 Real-Time Monitoring", value=False)
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Data Input", 
        "🔍 Fraud Detection", 
        "📈 Results & Analytics",
        "🚨 Real-Time Monitor"
    ])
    
    # Tab 1: Data Input
    with tab1:
        st.header("📊 Data Input")
        
        input_method = st.radio(
            "Choose input method:",
            ["📁 Upload CSV", "📝 Paste Data", "🎲 Sample Data"]
        )
        
        df = None
        
        if input_method == "📁 Upload CSV":
            uploaded_file = st.file_uploader("Choose CSV file", type=['csv'])
            if uploaded_file:
                try:
                    df = pd.read_csv(uploaded_file)
                    st.success(f"✅ Loaded {len(df):,} transactions!")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
        
        elif input_method == "📝 Paste Data":
            pasted_data = st.text_area("Paste CSV data:", height=200)
            if pasted_data:
                try:
                    from io import StringIO
                    df = pd.read_csv(StringIO(pasted_data))
                    st.success(f"✅ Parsed {len(df):,} transactions!")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
        
        elif input_method == "🎲 Sample Data":
            if st.button("🎲 Generate Sample Data"):
                df = generate_sample_data(1000)
                st.success(f"✅ Generated {len(df):,} sample transactions!")
        
        # Display data preview
        if df is not None:
            st.subheader("📋 Data Preview")
            st.dataframe(df.head(10))
            
            # Data stats
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Transactions", f"{len(df):,}")
            with col2:
                st.metric("Unique Users", f"{df['nameOrig'].nunique():,}")
            with col3:
                st.metric("Amount Range", f"${df['amount'].min():.2f} - ${df['amount'].max():,.2f}")
            with col4:
                st.metric("Time Range", f"{df['step'].min()} - {df['step'].max()} min")
            
            st.session_state['data'] = df
            st.session_state['data_loaded'] = True
    
    # Tab 2: Fraud Detection
    with tab2:
        st.header("🔍 Fraud Detection")
        
        if not st.session_state.get('data_loaded', False):
            st.warning("⚠️ Please load data first!")
            return
        
        df = st.session_state['data']
        
        # Detection options
        col1, col2 = st.columns(2)
        
        with col1:
            fraud_types = st.multiselect(
                "🚨 Detect Fraud Types:",
                ["Credit Card Fraud", "Account Takeover", "Money Laundering", "Identity Theft"],
                default=["Credit Card Fraud", "Account Takeover"]
            )
            
            enable_risk_scoring = st.checkbox("📊 Risk Scoring", value=True)
        
        with col2:
            save_results = st.checkbox("💾 Save Results", value=True)
            
            if st.button("🚀 Run Detection", type="primary"):
                with st.spinner("🔍 Running fraud detection..."):
                    try:
                        start_time = time.time()
                        
                        if detector_type == "Production":
                            predictions = detector.detect_fraud_comprehensive(df, threshold=threshold)
                        elif detector_type == "Enhanced":
                            predictions = detector.predict_enhanced(df, threshold=threshold)
                        else:
                            predictions = detector.predict_df(df, threshold=threshold)
                        
                        processing_time = time.time() - start_time
                        
                        st.session_state['predictions'] = predictions
                        st.session_state['processing_time'] = processing_time
                        
                        st.success(f"✅ Detection completed in {processing_time:.2f}s!")
                        
                        # Quick summary
                        if 'Carding_Score' in predictions.columns:
                            high_carding = (predictions['Carding_Score'] > 0.7).sum()
                            st.info(f"🚨 High carding risk: {high_carding:,} transactions")
                        
                        if 'Overall_Risk_Score' in predictions.columns:
                            high_risk = (predictions['Overall_Risk_Score'] > 0.8).sum()
                            st.info(f"⚠️ High overall risk: {high_risk:,} transactions")
                        
                        # Save results
                        if save_results:
                            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                            filename = f"fraud_results_{timestamp}.csv"
                            predictions.to_csv(filename, index=False)
                            st.success(f"💾 Results saved to: {filename}")
                    
                    except Exception as e:
                        st.error(f"❌ Error: {e}")
    
    # Tab 3: Results & Analytics
    with tab3:
        st.header("📈 Results & Analytics")
        
        if 'predictions' not in st.session_state:
            st.warning("⚠️ Please run fraud detection first!")
            return
        
        predictions = st.session_state['predictions']
        
        # KPIs
        st.subheader("📊 Key Performance Indicators")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_tx = len(predictions)
            st.metric("Total Transactions", f"{total_tx:,}")
        
        with col2:
            if 'Predicted_Class' in predictions.columns:
                fraud_count = (predictions['Predicted_Class'] == 1).sum()
                fraud_rate = (fraud_count / total_tx) * 100
                st.metric("Fraud Rate", f"{fraud_rate:.2f}%")
            else:
                st.metric("Fraud Rate", "N/A")
        
        with col3:
            if 'Carding_Score' in predictions.columns:
                high_carding = (predictions['Carding_Score'] > 0.7).sum()
                carding_rate = (high_carding / total_tx) * 100
                st.metric("High Carding Risk", f"{carding_rate:.2f}%")
            else:
                st.metric("Carding Risk", "N/A")
        
        with col4:
            if 'Overall_Risk_Score' in predictions.columns:
                high_risk = (predictions['Overall_Risk_Score'] > 0.8).sum()
                risk_rate = (high_risk / total_tx) * 100
                st.metric("High Risk", f"{risk_rate:.2f}%")
            else:
                st.metric("Risk Level", "N/A")
        
        # Fraud Type Analysis
        if detector_type in ["Enhanced", "Production"]:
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
                    if 'Overall_Risk_Score' in predictions.columns:
                        fig = px.histogram(
                            predictions,
                            x='Overall_Risk_Score',
                            nbins=20,
                            title="Overall Risk Score Distribution"
                        )
                        st.plotly_chart(fig, use_container_width=True)
        
        # Transaction Details
        st.subheader("📋 Transaction Details")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        
        with col1:
            risk_filter = st.selectbox(
                "Filter by Risk:",
                ["All", "High Risk", "Medium Risk", "Low Risk", "Safe"]
            )
        
        with col2:
            if 'Carding_Score' in predictions.columns:
                carding_filter = st.selectbox(
                    "Filter by Carding:",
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
        
        if risk_filter != "All" and 'Overall_Risk_Score' in filtered_predictions.columns:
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
        
        # Display results
        st.info(f"📊 Showing {len(filtered_predictions):,} filtered transactions")
        st.dataframe(filtered_predictions.head(20))
        
        # Download results
        if len(filtered_predictions) > 0:
            csv = filtered_predictions.to_csv(index=False)
            st.download_button(
                label="📥 Download Filtered Results",
                data=csv,
                file_name=f"filtered_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    
    # Tab 4: Real-Time Monitor
    with tab4:
        st.header("🚨 Real-Time Monitor")
        
        if not enable_realtime:
            st.info("📡 Enable real-time monitoring in the sidebar to use this feature.")
            return
        
        st.subheader("⚡ Live Fraud Detection")
        
        # Single transaction input
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📝 Single Transaction")
            
            tx_amount = st.number_input("Amount ($)", min_value=0.01, value=100.00, step=0.01)
            tx_type = st.selectbox("Type", ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT"])
            tx_step = st.number_input("Time (min)", min_value=0, value=100, step=1)
            
            if st.button("🔍 Check Transaction"):
                # Create transaction data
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
                    if detector_type == "Production":
                        result = detector.detect_fraud_comprehensive(single_tx, threshold=threshold)
                    elif detector_type == "Enhanced":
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
                    
                    # Show scores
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
                            st.error("🚫 RECOMMENDED: BLOCK TRANSACTION")
                        elif action == 'REVIEW':
                            st.warning("⚠️ RECOMMENDED: MANUAL REVIEW")
                        elif action == 'MONITOR':
                            st.info("👁️ RECOMMENDED: MONITOR")
                        else:
                            st.success("✅ RECOMMENDED: APPROVE")
                
                except Exception as e:
                    st.error(f"❌ Error: {e}")
        
        with col2:
            st.subheader("📊 Batch Processing")
            
            batch_size = st.number_input("Batch Size", min_value=1, max_value=100, value=10)
            
            if st.button("🔍 Process Batch"):
                batch_data = generate_sample_data(batch_size)
                
                try:
                    with st.spinner("🔍 Processing batch..."):
                        if detector_type == "Production":
                            batch_results = detector.detect_fraud_comprehensive(batch_data, threshold=threshold)
                        elif detector_type == "Enhanced":
                            batch_results = detector.predict_enhanced(batch_data, threshold=threshold)
                        else:
                            batch_results = detector.predict_df(batch_data, threshold=threshold)
                    
                    st.success(f"✅ Batch completed! Processed {len(batch_results):,} transactions.")
                    
                    # Summary
                    if 'Predicted_Class' in batch_results.columns:
                        fraud_count = (batch_results['Predicted_Class'] == 1).sum()
                        fraud_rate = (fraud_count / len(batch_results)) * 100
                        st.metric("Batch Fraud Rate", f"{fraud_rate:.1f}%")
                    
                    if 'Overall_Risk_Score' in batch_results.columns:
                        avg_risk = batch_results['Overall_Risk_Score'].mean()
                        st.metric("Average Risk Score", f"{avg_risk:.3f}")
                    
                    # High-risk transactions
                    if 'Overall_Risk_Score' in batch_results.columns:
                        high_risk = batch_results[batch_results['Overall_Risk_Score'] > 0.7]
                        if len(high_risk) > 0:
                            st.warning(f"⚠️ {len(high_risk):,} high-risk transactions detected")
                            st.dataframe(high_risk[['amount', 'type', 'Overall_Risk_Score']].head(5))
                
                except Exception as e:
                    st.error(f"❌ Error: {e}")

def generate_sample_data(num_transactions):
    """Generate sample transaction data"""
    np.random.seed(42)
    
    step = np.random.randint(0, 1000, num_transactions)
    amount = np.random.exponential(100, num_transactions)
    amount = np.clip(amount, 0.01, 10000)
    
    types = np.random.choice(['PAYMENT', 'TRANSFER', 'CASH_OUT', 'DEBIT'], 
                           num_transactions, p=[0.4, 0.3, 0.2, 0.1])
    
    user_ids = [f"USER_{i:06d}" for i in range(num_transactions)]
    dest_ids = [f"DEST_{i:06d}" for i in range(num_transactions)]
    
    old_balance_org = np.random.exponential(1000, num_transactions)
    new_balance_org = old_balance_org - amount
    old_balance_dest = np.random.exponential(100, num_transactions)
    new_balance_dest = old_balance_dest + amount
    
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

if __name__ == "__main__":
    main()
