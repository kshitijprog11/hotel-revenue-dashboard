import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# --- 1. CONFIGURATION ---
st.set_page_config(
    page_title="Revenue Manager Pro",
    page_icon="🏨",
    layout="wide"
)

# --- 2. DATA GENERATION FUNCTION ---
def generate_mock_data(days=30):
    """
    Generates dummy data for the last 30 days.
    """
    data = []
    end_date = datetime.today().date()
    start_date = end_date - timedelta(days=days-1)

    current_date = start_date
    while current_date <= end_date:
        total_rooms = 50
        rooms_sold = random.randint(20, 50)

        # Simulate a varying daily rate (ADR) between $100 and $200 to calculate revenue
        daily_adr = random.uniform(100, 200)
        total_revenue = rooms_sold * daily_adr

        competitor_rate = random.uniform(80, 120)

        record = {
            "Date": current_date,
            "Day_of_Week": current_date.strftime("%A"),
            "Total_Rooms": total_rooms,
            "Rooms_Sold": rooms_sold,
            "Total_Revenue": round(total_revenue, 2),
            "Competitor_Rate": round(competitor_rate, 2)
        }
        data.append(record)
        current_date += timedelta(days=1)

    return pd.DataFrame(data)

# --- 3. METRICS CALCULATION ---
def calculate_metrics(df):
    """
    Adds calculated metrics to the dataframe.
    """
    # Create a copy to avoid SettingWithCopy warnings if modifying a slice later
    df = df.copy()

    # Occupancy % = (Rooms_Sold / Total_Rooms) * 100
    df["Occupancy_%"] = (df["Rooms_Sold"] / df["Total_Rooms"]) * 100

    # ADR = Total_Revenue / Rooms_Sold
    # Handle division by zero just in case (though rooms_sold is 20-50)
    df["ADR"] = df.apply(
        lambda x: x["Total_Revenue"] / x["Rooms_Sold"] if x["Rooms_Sold"] > 0 else 0,
        axis=1
    )

    # RevPAR = Total_Revenue / Total_Rooms
    df["RevPAR"] = df["Total_Revenue"] / df["Total_Rooms"]

    # Rounding for display
    df["Occupancy_%"] = df["Occupancy_%"].round(1)
    df["ADR"] = df["ADR"].round(2)
    df["RevPAR"] = df["RevPAR"].round(2)

    return df

# --- MAIN APP ---

# Header
st.title("Revenue Manager Pro - Dashboard")
st.markdown("### 🏨 Hotel Revenue Management System")
st.markdown("---")

# Generate and Process Data

# Sidebar - Data Input
st.sidebar.header("Data Input")
uploaded_file = st.sidebar.file_uploader("Upload your hotel data (CSV)", type=["csv"])

# Template Download Button
@st.cache_data
def convert_df(df):
    return df.to_csv(index=False).encode('utf-8')

template_data = pd.DataFrame(columns=["Date", "Total_Rooms", "Rooms_Sold", "Total_Revenue", "Competitor_Rate"])
csv = convert_df(template_data)

st.sidebar.download_button(
    label="Download CSV Template",
    data=csv,
    file_name='hotel_data_template.csv',
    mime='text/csv',
)

if uploaded_file is not None:
    try:
        raw_data = pd.read_csv(uploaded_file)
        # Required columns validation
        required_columns = ["Date", "Total_Rooms", "Rooms_Sold", "Total_Revenue", "Competitor_Rate"]
        if all(col in raw_data.columns for col in required_columns):
            raw_data['Date'] = pd.to_datetime(raw_data['Date'])
            df = calculate_metrics(raw_data)
            st.sidebar.success("✅ Data successfully loaded!")
        else:
            st.sidebar.error(f"Missing columns. Required: {', '.join(required_columns)}")
            if 'data' not in st.session_state:
                raw_data = generate_mock_data()
                st.session_state['data'] = calculate_metrics(raw_data)
            df = st.session_state['data']
    except Exception as e:
        st.sidebar.error(f"Error loading data: {e}")
        if 'data' not in st.session_state:
            raw_data = generate_mock_data()
            st.session_state['data'] = calculate_metrics(raw_data)
        df = st.session_state['data']
else:
    if 'data' not in st.session_state:
        raw_data = generate_mock_data()
        st.session_state['data'] = calculate_metrics(raw_data)
    df = st.session_state['data']

# Get the latest day's data for KPIs and Recommendation
latest_data = df.iloc[-1]
latest_date_str = latest_data["Date"].strftime("%B %d, %Y")

# --- 4. DASHBOARD LAYOUT ---

# TOP ROW: KPIs
st.subheader(f"Key Performance Indicators ({latest_date_str})")
kpi1, kpi2, kpi3 = st.columns(3)

with kpi1:
    st.metric(
        label="Occupancy %",
        value=f"{latest_data['Occupancy_%']}%",
        delta=f"{latest_data['Rooms_Sold']} Rooms Sold"
    )

with kpi2:
    st.metric(
        label="ADR (Average Daily Rate)",
        value=f"${latest_data['ADR']:.2f}",
        delta=f"Comp Rate: ${latest_data['Competitor_Rate']:.2f}"
    )

with kpi3:
    st.metric(
        label="RevPAR",
        value=f"${latest_data['RevPAR']:.2f}",
        help="Revenue Per Available Room"
    )

st.markdown("---")

# MIDDLE ROW: Charts
st.subheader("Trends & Competition Analysis")
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.markdown("##### Occupancy Trend (Last 30 Days)")
    # Line chart expects the index to be the x-axis for simple usage, or specify x/y
    chart_data_occ = df.set_index("Date")[["Occupancy_%"]]
    st.line_chart(chart_data_occ, color="#29b5e8")

with chart_col2:
    st.markdown("##### ADR vs Competitor Rate")
    # Bar chart comparing My ADR vs Competitor Rate
    chart_data_adr = df.set_index("Date")[["ADR", "Competitor_Rate"]]
    st.bar_chart(chart_data_adr)

st.markdown("---")

# RECOMMENDATION ENGINE (Sidebar)
st.sidebar.title("🤖 Recommendation Engine")
st.sidebar.markdown(f"**Analysis for: {latest_date_str}**")

current_occupancy = latest_data["Occupancy_%"]
st.sidebar.metric(label="Current Occupancy", value=f"{current_occupancy}%")

st.sidebar.subheader("Action:")

if current_occupancy > 85:
    st.sidebar.success("🚀 **RAISE RATES**")
    st.sidebar.markdown("Demand is high! You have limited inventory left. Capitalize on yield.")
elif current_occupancy < 50:
    st.sidebar.error("🔻 **LOWER RATES**")
    st.sidebar.markdown("Demand is low. Stimulate bookings by offering a more competitive rate.")
else:
    st.sidebar.info("✅ **HOLD RATE**")
    st.sidebar.markdown("Demand is stable. Maintain current strategy.")

st.sidebar.markdown("---")
if uploaded_file is None:
    st.sidebar.info("💡 Tip: Refresh the page to generate new mock data.")

# BOTTOM ROW: Data Table
st.subheader("Raw Data View")
with st.expander("View Detailed Data Records", expanded=True):
    # Formatting for better display
    display_df = df.copy()
    display_df["Date"] = pd.to_datetime(display_df["Date"]).dt.date
    st.dataframe(display_df.style.format({
        "Total_Revenue": "${:.2f}",
        "Competitor_Rate": "${:.2f}",
        "Occupancy_%": "{:.1f}%",
        "ADR": "${:.2f}",
        "RevPAR": "${:.2f}"
    }), use_container_width=True)
