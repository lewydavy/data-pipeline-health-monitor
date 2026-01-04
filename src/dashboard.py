import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import datetime, timedelta

# --- CONFIGURATION ---
DB_PATH = "data/sentinel.db"
FRESHNESS_THRESHOLD_HOURS = 24

st.set_page_config(page_title="Sentinel Monitor", page_icon="🛡️", layout="wide")

# --- DATA LOADER ---
@st.cache_data(ttl=60)  # Cache data for 60 seconds to prevent constant DB reads
def load_data():
    try:
        conn = sqlite3.connect(DB_PATH)
        # Load all history
        query = "SELECT * FROM table_stats ORDER BY run_timestamp DESC"
        df = pd.read_sql(query, conn)
        
        # Convert timestamp strings to datetime objects
        df['run_timestamp'] = pd.to_datetime(df['run_timestamp'])
        df['max_date_in_data'] = pd.to_datetime(df['max_date_in_data'])
        
        # Create a "Snapshot" dataframe (only the very latest run for each table)
        # We sort by run_timestamp desc, then remove duplicates on schema/table
        latest_df = df.sort_values('run_timestamp', ascending=False).drop_duplicates(subset=['schema_name', 'table_name'])
        
        return df, latest_df
    except Exception as e:
        st.error(f"Error loading database: {e}")
        return pd.DataFrame(), pd.DataFrame()

# --- SIDEBAR ---
st.sidebar.title("🛡️ Sentinel")
st.sidebar.markdown("---")
if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.markdown(f"**Last Refresh:** {datetime.now().strftime('%H:%M:%S')}")

# Load Data
history_df, latest_df = load_data()

if latest_df.empty:
    st.warning("No data found in Sentinel DB. Waiting for first scan...")
    st.stop()

# --- CALCULATE GLOBAL KPIs ---
total_tables = len(latest_df)
total_rows = latest_df['row_count'].sum()

# Calculate "Stale" tables (Older than 24 hours or NULL date)
now = datetime.now()
latest_df['hours_since_update'] = (now - latest_df['max_date_in_data']).dt.total_seconds() / 3600
stale_tables_count = latest_df[
    (latest_df['hours_since_update'] > FRESHNESS_THRESHOLD_HOURS) | 
    (latest_df['max_date_in_data'].isna())
].shape[0]

healthy_score = int(((total_tables - stale_tables_count) / total_tables) * 100)

# --- MAIN DASHBOARD LAYOUT ---
st.title("Data Pipeline Health Monitor")

# Create Tabs
tab1, tab2, tab3 = st.tabs(["📊 System Overview", "🔎 Table Inspector", "⏱️ Freshness View"])

# ==========================================
# TAB 1: SYSTEM OVERVIEW
# ==========================================
with tab1:
    st.markdown("### Pipeline Vitals")
    
    # Top KPI Row
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    
    kpi1.metric("Pipeline Health Score", f"{healthy_score}%", delta_color="normal")
    kpi2.metric("Total Tables Monitored", total_tables)
    kpi3.metric("Total Rows Managed", f"{total_rows:,.0f}")
    kpi4.metric("Stale Tables (>24h)", stale_tables_count, delta=-stale_tables_count, delta_color="inverse")

    st.markdown("---")
    
    # Charts Row
    c1, c2 = st.columns(2)
    
    with c1:
        st.subheader("Row Count Distribution")
        # Bar chart showing which tables are biggest
        fig_vol = px.bar(
            latest_df, 
            x='table_name', 
            y='row_count', 
            color='schema_name',
            title="Volume by Table",
            text_auto='.2s'
        )
        st.plotly_chart(fig_vol, use_container_width=True)
        
    with c2:
        st.subheader("Update Status")
        # Donut chart: Healthy vs Stale
        status_data = pd.DataFrame({
            'Status': ['Healthy', 'Stale'],
            'Count': [total_tables - stale_tables_count, stale_tables_count]
        })
        fig_status = px.pie(
            status_data, 
            values='Count', 
            names='Status', 
            title="Freshness Breakdown",
            color='Status',
            color_discrete_map={'Healthy':'#00CC96', 'Stale':'#EF553B'},
            hole=0.4
        )
        st.plotly_chart(fig_status, use_container_width=True)

# ==========================================
# TAB 2: TABLE INSPECTOR (Drill Down)
# ==========================================
with tab2:
    st.markdown("### Deep Dive: Table History")
    
    # Dropdown to select table
    unique_tables = sorted(history_df['table_name'].unique())
    selected_table = st.selectbox("Select a Table to Inspect:", unique_tables)
    
    # Filter data for that table
    table_stats = history_df[history_df['table_name'] == selected_table].sort_values('run_timestamp')
    
    # Metrics for specific table
    latest_stat = table_stats.iloc[-1]
    prev_stat = table_stats.iloc[-2] if len(table_stats) > 1 else latest_stat
    
    m1, m2, m3 = st.columns(3)
    m1.metric("Current Rows", f"{latest_stat['row_count']:,}", delta=int(latest_stat['row_count'] - prev_stat['row_count']))
    m2.metric("Last Updated", str(latest_stat['max_date_in_data']).split('.')[0])
    m3.metric("Column Count", latest_stat['column_count'])
    
    # Line Chart for History
    fig_line = px.line(
        table_stats, 
        x='run_timestamp', 
        y='row_count', 
        markers=True,
        title=f"Growth Trend: {selected_table}",
        template="plotly_dark"
    )
    st.plotly_chart(fig_line, use_container_width=True)

# ==========================================
# TAB 3: FRESHNESS VIEW
# ==========================================
with tab3:
    st.markdown("### Data Freshness Report")
    
    st.info(f"Threshold for 'Stale' data is set to **{FRESHNESS_THRESHOLD_HOURS} hours**.")
    
    # Display a styled dataframe
    # We create a clean view specifically for freshness
    freshness_df = latest_df[['schema_name', 'table_name', 'max_date_in_data', 'hours_since_update']].copy()
    
    # Add a visual indicator column
    def get_status(hours):
        if pd.isna(hours): return "❓ Unknown"
        if hours > FRESHNESS_THRESHOLD_HOURS: return "🔴 Stale"
        return "🟢 Fresh"

    freshness_df['Status'] = freshness_df['hours_since_update'].apply(get_status)
    
    # Sort so Stale items are at the top
    freshness_df = freshness_df.sort_values('hours_since_update', ascending=False)
    
    st.dataframe(
        freshness_df,
        column_config={
            "max_date_in_data": st.column_config.DatetimeColumn("Data Timestamp", format="D MMM YYYY, h:mm a"),
            "hours_since_update": st.column_config.NumberColumn("Hours Ago", format="%.1f h"),
        },
        use_container_width=True,
        hide_index=True
    )