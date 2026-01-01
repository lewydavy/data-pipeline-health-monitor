import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

# Config
DB_PATH = "data/sentinel.db"

st.set_page_config(page_title="Sentinel Observability", layout="wide")
st.title("🛡️ Sentinel Data Health Dashboard")

if st.button('🔄 Refresh Data'):
    st.rerun()

# 1. Connect to SQLite
try:
    conn = sqlite3.connect(DB_PATH)
except Exception as e:
    st.error(f"Could not connect to database at {DB_PATH}. Is the path correct?")
    st.stop()

# 2. Load Data
query = "SELECT * FROM table_stats ORDER BY run_timestamp DESC"
df = pd.read_sql(query, conn)

if df.empty:
    st.warning("No data found. Run a scan first!")
    st.stop()

# Convert timestamp to datetime
df['run_timestamp'] = pd.to_datetime(df['run_timestamp'])

# 3. Sidebar Filters
st.sidebar.header("Filters")
selected_table = st.sidebar.selectbox("Select Table", df['table_name'].unique())

# Filter data
table_df = df[df['table_name'] == selected_table].sort_values("run_timestamp")

# 4. KPI Metrics (Latest Run)
latest_run = table_df.iloc[-1]
prev_run = table_df.iloc[-2] if len(table_df) > 1 else latest_run

c1, c2, c3 = st.columns(3)
c1.metric("Current Row Count", f"{latest_run['row_count']:,}", 
          delta=int(latest_run['row_count'] - prev_run['row_count']))
c2.metric("Last Updated", str(latest_run['max_date_in_data']))
c3.metric("Columns", latest_run['column_count'])

# 5. Charts
st.subheader(f"History: {selected_table}")

# Row Count Trend
fig_rows = px.line(table_df, x='run_timestamp', y='row_count', 
                   title="Row Count Over Time", markers=True)
st.plotly_chart(fig_rows, use_container_width=True)

# Data Table
with st.expander("View Raw Logs"):
    st.dataframe(table_df.sort_values("run_timestamp", ascending=False))