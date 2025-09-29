import streamlit as st
import pandas as pd
import openpyxl
import plotly.express as px
from datetime import timedelta # Import timedelta

# --- Page Configuration ---
st.set_page_config(
    page_title="E-commerce Analytics Dashboard",
    page_icon="🛒",
    layout="wide"
)

# --- Data Cleaning Function ---
def clean_data(df):
    """Cleans the e-commerce data."""
    df.dropna(subset=['CustomerID'], inplace=True)
    df = df[~df['InvoiceNo'].astype(str).str.startswith('C')]
    df['CustomerID'] = df['CustomerID'].astype(int)
    df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])
    df['TotalPrice'] = df['Quantity'] * df['UnitPrice']
    return df

# --- Main App ---
st.title("🛒 E-commerce Sales & Customer Analytics Dashboard")

# --- Sidebar ---
st.sidebar.header("Dashboard Filters")
uploaded_file = st.sidebar.file_uploader(
    "Choose an Excel file",
    type="xlsx"
)

if uploaded_file is not None:
    try:
        df_raw = pd.read_excel(uploaded_file, engine='openpyxl')
        df_cleaned = clean_data(df_raw.copy())

        st.subheader("Dashboard Overview")

        # --- KPI Display ---
        total_revenue = df_cleaned['TotalPrice'].sum()
        total_orders = df_cleaned['InvoiceNo'].nunique()
        total_customers = df_cleaned['CustomerID'].nunique()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(label="Total Revenue", value=f"${total_revenue:,.2f}")
        with col2:
            st.metric(label="Total Orders", value=f"{total_orders:,}")
        with col3:
            st.metric(label="Total Unique Customers", value=f"{total_customers:,}")

        st.markdown("---")

        # --- VISUALIZATION SECTION ---
        # (This section is collapsed for brevity, but it's the same as the previous step)
        st.subheader("Monthly Revenue and Top Products")
        c1, c2 = st.columns(2)
        with c1:
            df_cleaned['InvoiceMonth'] = df_cleaned['InvoiceDate'].dt.to_period('M')
            monthly_revenue = df_cleaned.groupby('InvoiceMonth')['TotalPrice'].sum().reset_index()
            monthly_revenue['InvoiceMonth'] = monthly_revenue['InvoiceMonth'].astype(str)
            fig_monthly_revenue = px.line(monthly_revenue, x='InvoiceMonth', y='TotalPrice', title='Monthly Revenue Trend', markers=True)
            st.plotly_chart(fig_monthly_revenue, use_container_width=True)
        with c2:
            top_products = df_cleaned.groupby('Description')['Quantity'].sum().nlargest(10).reset_index()
            fig_top_products = px.bar(top_products, x='Quantity', y='Description', orientation='h', title='Top 10 Products by Quantity')
            fig_top_products.update_layout(yaxis={'categoryorder':'total ascending'})
            st.plotly_chart(fig_top_products, use_container_width=True)
        
        st.markdown("---")

        # --- RFM CUSTOMER SEGMENTATION ---
        st.subheader("Customer Segmentation (RFM Analysis)")

        # 1. Calculate RFM metrics
        snapshot_date = df_cleaned['InvoiceDate'].max() + timedelta(days=1)
        rfm_df = df_cleaned.groupby(['CustomerID']).agg({
            'InvoiceDate': lambda x: (snapshot_date - x.max()).days,
            'InvoiceNo': 'nunique',
            'TotalPrice': 'sum'
        })
        rfm_df.rename(columns={'InvoiceDate': 'Recency', 'InvoiceNo': 'Frequency', 'TotalPrice': 'MonetaryValue'}, inplace=True)

        # 2. Create RFM scores (1-4 scale)
        rfm_df['R_Score'] = pd.qcut(rfm_df['Recency'], 4, labels=[4, 3, 2, 1]) # Higher score = more recent
        rfm_df['F_Score'] = pd.qcut(rfm_df['Frequency'].rank(method='first'), 4, labels=[1, 2, 3, 4])
        rfm_df['M_Score'] = pd.qcut(rfm_df['MonetaryValue'], 4, labels=[1, 2, 3, 4])

        # 3. Combine scores and define segments
        rfm_df['RFM_Score'] = rfm_df['R_Score'].astype(str) + rfm_df['F_Score'].astype(str) + rfm_df['M_Score'].astype(str)
        
        # Simple segmentation based on scores
        segment_map = {
            r'[1-2][1-2]': 'Hibernating',
            r'[1-2][3-4]': 'At Risk',
            r'3[1-2]': 'Needs Attention',
            r'33': 'Loyal',
            r'[3-4]4': 'Champions',
            r'4[1-2]': 'New',
            r'43': 'Potential'
        }
        rfm_df['Segment'] = rfm_df['R_Score'].astype(str) + rfm_df['F_Score'].astype(str)
        rfm_df['Segment'] = rfm_df['Segment'].replace(segment_map, regex=True)

        # 4. Display the results
        segment_counts = rfm_df['Segment'].value_counts().reset_index()
        segment_counts.columns = ['Segment', 'Count']
        fig_segments = px.bar(segment_counts, x='Segment', y='Count', title='Customer Segments Distribution', color='Segment')
        st.plotly_chart(fig_segments, use_container_width=True)
        st.dataframe(rfm_df.head())


    except Exception as e:
        st.error(f"Error processing the file: {e}")

else:
    st.info("Please upload an Excel file using the sidebar to get started.")