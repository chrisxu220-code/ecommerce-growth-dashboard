#streamlit run src/dashboard.py
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# ==========================================
# 1. Page Config
# ==========================================
st.set_page_config(
    page_title="Growth Analytics Portfolio | User Segmentation & Acquisition",
    page_icon="🚀",
    layout="wide"
)

# ==========================================
# 2. Advanced Mock Data Generator
# ==========================================
@st.cache_data
def generate_data():
    np.random.seed(42)
    
    # Simulate 500 Unique Users with "Acquisition Attributes"
    user_ids = [f'U{i:03d}' for i in range(1, 501)]
    users = []
    
    for uid in user_ids:
        # Acquisition Source (Where did they come from?)
        source = np.random.choice(['Google Ads', 'TikTok Organic', 'Facebook Ads', 'Referral'], p=[0.4, 0.3, 0.2, 0.1])
        # Signup Date (for Cohort Analysis)
        signup_month = np.random.randint(1, 13)
        signup_date = datetime(2024, signup_month, np.random.randint(1, 28))
        users.append({'User_ID': uid, 'Acq_Source': source, 'Signup_Date': signup_date})
    
    users_df = pd.DataFrame(users)
    
    # Generate 2000 Orders linked to these users
    orders = []
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 12, 31)
    
    for _ in range(2000):
        # Pick a random user
        user = users_df.sample(1).iloc[0]
        
        # Order date must be after signup date
        days_since_signup = (end_date - user['Signup_Date']).days
        if days_since_signup < 0: continue
        
        offset = np.random.randint(0, days_since_signup + 1)
        order_date = user['Signup_Date'] + timedelta(days=offset)
        
        order_val = np.random.uniform(20, 150)
        # Add logic: Facebook users spend more, TikTok users spend less
        if user['Acq_Source'] == 'Facebook Ads': order_val *= 1.2
        if user['Acq_Source'] == 'TikTok Organic': order_val *= 0.8
        
        # Cost of Acquisition (CAC) logic - only applied to first order
        # We will simulate marketing spend separately for simplicity, 
        # but here we track Order Value
        
        orders.append({
            'Date': order_date,
            'User_ID': user['User_ID'],
            'Acq_Source': user['Acq_Source'],
            'Revenue': round(order_val, 2),
            'Profit': round(order_val * 0.4, 2) # 40% margin
        })
        
    df = pd.DataFrame(orders).sort_values('Date')
    
    # Merge signup date back in for Cohort Analysis
    df = df.merge(users_df[['User_ID', 'Signup_Date']], on='User_ID', how='left')
    return df

df = generate_data()

# ==========================================
# 3. Sidebar
# ==========================================
st.sidebar.title("Growth Metrics")
st.sidebar.info("Designed by [Your Name] for Portfolio Demo")
view_mode = st.sidebar.radio("Select Analysis Module:", ["Overview", "User Segmentation (RFM)", "Acquisition & Cohorts"])

# ==========================================
# 4. Main Logic
# ==========================================

if view_mode == "Overview":
    st.title("📊 Executive Overview")
    
    # Top Level Metrics
    total_rev = df['Revenue'].sum()
    total_users = df['User_ID'].nunique()
    aov = total_rev / len(df)
    
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Revenue (GMV)", f"${total_rev:,.0f}")
    c2.metric("Total Active Users", total_users)
    c3.metric("Average Order Value (AOV)", f"${aov:.2f}")
    
    # Daily Trend
    st.subheader("Revenue Trend")
    daily = df.groupby('Date')['Revenue'].sum().reset_index()
    fig = px.line(daily, x='Date', y='Revenue', title='Daily Sales Velocity')
    st.plotly_chart(fig, use_container_width=True)

elif view_mode == "User Segmentation (RFM)":
    st.title("👥 RFM User Segmentation")
    st.markdown("""
    **Methodology:**
    * **Recency:** Days since last purchase
    * **Frequency:** Total number of orders
    * **Monetary:** Total lifetime spend
    """)
    
    # Calculate RFM
    snapshot_date = df['Date'].max() + timedelta(days=1)
    rfm = df.groupby('User_ID').agg({
        'Date': lambda x: (snapshot_date - x.max()).days, # Recency
        'User_ID': 'count', # Frequency
        'Revenue': 'sum'    # Monetary
    }).rename(columns={'Date': 'Recency', 'User_ID': 'Frequency', 'Revenue': 'Monetary'})
    
    # Simple Segmentation Logic
    def segment_user(row):
        if row['Recency'] < 30 and row['Monetary'] > 500:
            return '🏆 Champions'
        elif row['Recency'] < 60 and row['Frequency'] > 3:
            return '💜 Loyalists'
        elif row['Recency'] > 90 and row['Monetary'] > 200:
            return '💤 At Risk'
        elif row['Recency'] > 120:
            return '😴 Hibernating'
        else:
            return '🌱 Potential'
            
    rfm['Segment'] = rfm.apply(segment_user, axis=1)
    
    # Visuals
    c1, c2 = st.columns([2, 1])
    
    with c1:
        st.subheader("Customer Value Matrix")
        fig = px.scatter(rfm, x='Recency', y='Monetary', color='Segment', 
                         size='Frequency', hover_name=rfm.index,
                         color_discrete_sequence=px.colors.qualitative.Bold,
                         title="Recency vs Monetary (Size = Frequency)")
        st.plotly_chart(fig, use_container_width=True)
        
    with c2:
        st.subheader("Segment Distribution")
        seg_counts = rfm['Segment'].value_counts()
        fig_pie = px.pie(values=seg_counts, names=seg_counts.index, hole=0.4)
        st.plotly_chart(fig_pie, use_container_width=True)
        
    st.dataframe(rfm.sort_values('Monetary', ascending=False).head(10), use_container_width=True)

elif view_mode == "Acquisition & Cohorts":
    st.title("⚓ Acquisition & Retention")
    
    # 1. Acquisition Channel Performance
    st.subheader("Channel Performance")
    channel_perf = df.groupby('Acq_Source').agg({
        'Revenue': 'sum',
        'User_ID': 'nunique',
        'Profit': 'sum'
    }).reset_index()
    channel_perf['LTV_per_User'] = channel_perf['Revenue'] / channel_perf['User_ID']
    
    c1, c2 = st.columns(2)
    with c1:
        fig_bar = px.bar(channel_perf, x='Acq_Source', y='Revenue', color='Acq_Source', title="Total Revenue by Source")
        st.plotly_chart(fig_bar, use_container_width=True)
    with c2:
        fig_bar2 = px.bar(channel_perf, x='Acq_Source', y='LTV_per_User', title="Customer Lifetime Value (LTV) by Source")
        st.plotly_chart(fig_bar2, use_container_width=True)
        
    # 2. Cohort Analysis
    st.markdown("---")
    st.subheader("🔥 Monthly Retention Heatmap (Cohort Analysis)")
    
    # Create Cohort Month and Order Month
    df['CohortMonth'] = df['Signup_Date'].dt.to_period('M')
    df['OrderMonth'] = df['Date'].dt.to_period('M')
    
    cohort_data = df.groupby(['CohortMonth', 'OrderMonth']).agg(n_customers=('User_ID', 'nunique')).reset_index()
    cohort_data['Period'] = (cohort_data.OrderMonth - cohort_data.CohortMonth).apply(lambda x: x.n)
    
    cohort_pivot = cohort_data.pivot_table(index='CohortMonth', columns='Period', values='n_customers')
    cohort_size = cohort_pivot.iloc[:, 0]
    retention = cohort_pivot.divide(cohort_size, axis=0)
    
    # Plotly Heatmap
    fig_heat = go.Figure(data=go.Heatmap(
        z=retention.values,
        x=retention.columns,
        y=retention.index.astype(str),
        colorscale='Blues',
        text=np.round(retention.values * 100, 1),
        texttemplate="%{text}%"
    ))
    fig_heat.update_layout(title="User Retention Rate by Cohort Month", xaxis_title="Months Since Signup", yaxis_title="Cohort Month")
    st.plotly_chart(fig_heat, use_container_width=True)
