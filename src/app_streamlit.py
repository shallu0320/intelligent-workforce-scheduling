# FILE: src/app_streamlit.py
# Corporate Blue Theme Analytics Suite:
# Workforce Scheduling Dashboard + Sales Dashboard (Workforce-Style)
# Option B — Extra Insights Dashboard Layout

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

import streamlit as st
import pandas as pd
import numpy as np
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Import Workforce Logic
from src.data_pipeline import save_to_sqlite
from src.forecast import generate_forecast_for_date
from src.scoring import compute_efficiency_scores
from src.optimizer import build_schedule
from src.report_generator import save_schedule_pdf

DB_PATH = Path(__file__).resolve().parents[1] / "data.db"


# ----------------------------------------------------------
# PAGE CONFIG
# ----------------------------------------------------------
st.set_page_config(page_title="Analytics Suite — Workforce + Sales", layout="wide")


# ----------------------------------------------------------
# GLOBAL CSS (Corporate Blue Theme)
# ----------------------------------------------------------
st.markdown("""
<style>
html, body, .block-container {
    background: linear-gradient(180deg, #f7fbff 0%, #ffffff 100%) !important;
    color: #0b2545 !important;
    font-family: 'Inter', sans-serif;
}

/* SIDEBAR */
section[data-testid="stSidebar"] {
    background-color: #0b4d8c !important;
    color: white !important;
}

section[data-testid="stSidebar"] * {
    color: white !important;
}

/* KPI Cards */
.kpi-card {
    background: linear-gradient(180deg, #ffffff, #f1f6fb);
    border-radius: 12px;
    padding: 18px;
    text-align:center;
    box-shadow: 0 6px 16px rgba(11,37,69,0.08);
}
.kpi-label { color:#2d5f9a; font-size:14px; font-weight:600; }
.kpi-value { color:#0b2545; font-size:22px; font-weight:700; }

/* Panel */
.panel {
    background:#ffffff;
    padding:16px;
    border-radius:12px;
    box-shadow:0px 4px 12px rgba(0,0,0,0.06);
}

/* Section Header */
.section-header {
    font-size:24px;
    font-weight:700;
    color:#0b4d8c;
    margin-top:18px;
    margin-bottom:10px;
}

/* Table */
.dataframe tbody tr:hover td {
    background-color:#eef6ff !important;
}

/* Buttons */
.stButton > button {
    background-color:#0b5fb0 !important;
    color:white !important;
    border-radius:8px;
}
.stButton > button:hover {
    background-color:#094a88 !important;
}
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------
# HEADER
# ----------------------------------------------------------
st.markdown("<h2 style='text-align:center; color:#0b4d8c;'>📊 Corporate Analytics Suite</h2>", unsafe_allow_html=True)
st.write("")


# ----------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------
st.sidebar.title("Dashboards")
dashboard_choice = st.sidebar.radio("Choose View", ["Workforce Scheduling", "Sales Dashboard"])

st.sidebar.markdown("---")

if st.sidebar.button("Load Workforce Sample Data"):
    save_to_sqlite()
    st.sidebar.success("Sample data loaded into DB!")


# ----------------------------------------------------------
# UTILITY FUNCTIONS
# ----------------------------------------------------------
def load_requests():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM requests", conn, parse_dates=["datetime"])
    conn.close()
    return df

def load_employees():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM employees", conn)
    conn.close()
    return df

def synthetic_sales(days=30):
    rng = pd.date_range(end=datetime.today(), periods=days, freq="D")
    rows = []
    categories = ["Grocery", "Dairy", "Snacks", "Frozen", "Beverages"]
    for date in rng:
        for hr in range(7, 23):
            for cat in categories:
                amt = np.random.randint(20, 150)
                rows.append({
                    "datetime": datetime(date.year, date.month, date.day, hr),
                    "category": cat,
                    "sales": amt,
                    "tier": np.random.choice(["Tier 1", "Tier 2", "Tier 3"], p=[0.5, 0.3, 0.2])
                })
    return pd.DataFrame(rows)


# ----------------------------------------------------------
# WORKFORCE DASHBOARD
# ----------------------------------------------------------
if dashboard_choice == "Workforce Scheduling":

    st.sidebar.header("Forecast Options")
    sel_date = st.sidebar.date_input("Forecast Date", datetime.today())
    capacity = st.sidebar.number_input("Requests/Employee/Hour", min_value=1, value=1)

    req_df = load_requests()
    emp_df = load_employees()

    # KPI ROW
    st.markdown("<div class='section-header'>Workforce Summary</div>", unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)

    k1.markdown(f"<div class='kpi-card'><div class='kpi-label'>Total Requests</div><div class='kpi-value'>{req_df.requests.sum()}</div></div>", unsafe_allow_html=True)
    k2.markdown(f"<div class='kpi-card'><div class='kpi-label'>Employees</div><div class='kpi-value'>{len(emp_df)}</div></div>", unsafe_allow_html=True)
    k3.markdown(f"<div class='kpi-card'><div class='kpi-label'>Avg Efficiency</div><div class='kpi-value'>{emp_df.efficiency_score.mean():.2f}</div></div>", unsafe_allow_html=True)
    k4.markdown(f"<div class='kpi-card'><div class='kpi-label'>Peak Requests</div><div class='kpi-value'>{req_df.requests.max()}</div></div>", unsafe_allow_html=True)

    # FORECAST
    if st.button("Generate Forecast"):
        fc = generate_forecast_for_date(sel_date.isoformat(), req_df)
        st.session_state["forecast"] = fc
        st.success("Forecast generated!")

    if "forecast" in st.session_state:
        fc = st.session_state["forecast"]

        # LINE CHART
        st.markdown("<div class='section-header'>Hourly Forecast</div>", unsafe_allow_html=True)
        line = px.line(fc, x="datetime", y="expected_requests", markers=True, template="plotly_white")
        st.plotly_chart(line, use_container_width=True)

        # HEATMAP
        fc["hour"] = fc.datetime.dt.hour
        heat = px.density_heatmap(fc, x="hour", y="expected_requests", color_continuous_scale="Blues")
        st.markdown("<div class='section-header'>Demand Heatmap</div>", unsafe_allow_html=True)
        st.plotly_chart(heat, use_container_width=True)

        # OPTIMIZATION
        if st.button("Run Optimization"):
            scored = compute_efficiency_scores(emp_df)
            assign, status = build_schedule(fc, scored, capacity)
            st.session_state["assignments"] = assign
            st.success("Optimization Complete!")

    # SHOW SCHEDULE
    if "assignments" in st.session_state:
        rows = [{"Time": t.strftime("%H:%M"), "Employees": ", ".join(v)}
                for t, v in st.session_state["assignments"].items()]
        sched_df = pd.DataFrame(rows)

        st.markdown("<div class='section-header'>Optimized Schedule</div>", unsafe_allow_html=True)
        st.dataframe(sched_df)

        save_schedule_pdf("workforce_schedule.pdf", st.session_state["assignments"])
        st.download_button("Download PDF", open("workforce_schedule.pdf","rb"), "workforce_schedule.pdf")


# ----------------------------------------------------------
# SALES DASHBOARD  (Workforce-Style UI + UPDATED CSV UPLOAD)
# ----------------------------------------------------------
else:

    st.sidebar.header("Sales Data Options")
    upload_mode = st.sidebar.checkbox("Upload Sales CSV")

    if upload_mode:
        file = st.sidebar.file_uploader("Upload CSV", type=["csv"])

        if file:
            uploaded_df = pd.read_csv(file)

            # Auto-detect datetime column
            datetime_cols = [c for c in uploaded_df.columns if "date" in c.lower() or "time" in c.lower()]

            if len(datetime_cols) == 0:
                st.error("❌ No datetime column found. CSV must include date or time column.")
                st.stop()

            dt_col = datetime_cols[0]
            uploaded_df[dt_col] = pd.to_datetime(uploaded_df[dt_col])
            uploaded_df = uploaded_df.rename(columns={dt_col: "datetime"})

            # Fix missing columns
            if "category" not in uploaded_df.columns:
                uploaded_df["category"] = "General"

            if "sales" not in uploaded_df.columns:
                st.error("❌ Your CSV must contain a 'sales' column.")
                st.stop()

            if "tier" not in uploaded_df.columns:
                uploaded_df["tier"] = "Tier 1"

            sales_df = uploaded_df
        else:
            sales_df = synthetic_sales()

    else:
        sales_df = synthetic_sales()


    # ----------------------------------------------------------
    # KPI ROW
    # ----------------------------------------------------------
    st.markdown("<div class='section-header'>Sales KPI Overview</div>", unsafe_allow_html=True)

    s1, s2, s3, s4 = st.columns(4)

    total_sales = sales_df.sales.sum()
    avg_hour_sales = sales_df.groupby(sales_df.datetime.dt.hour).sales.sum().mean()
    active_hours = sales_df.datetime.dt.hour.nunique()
    peak_hr = sales_df.groupby(sales_df.datetime.dt.hour).sales.sum().idxmax()

    s1.markdown(f"<div class='kpi-card'><div class='kpi-label'>Total Sales</div><div class='kpi-value'>{total_sales}</div></div>", unsafe_allow_html=True)
    s2.markdown(f"<div class='kpi-card'><div class='kpi-label'>Avg Hourly Sales</div><div class='kpi-value'>{avg_hour_sales:.2f}</div></div>", unsafe_allow_html=True)
    s3.markdown(f"<div class='kpi-card'><div class='kpi-label'>Active Hours</div><div class='kpi-value'>{active_hours}</div></div>", unsafe_allow_html=True)
    s4.markdown(f"<div class='kpi-card'><div class='kpi-label'>Peak Hour</div><div class='kpi-value'>{peak_hr}:00</div></div>", unsafe_allow_html=True)


    # ----------------------------------------------------------
    # LINE CHART — DAILY TREND
    # ----------------------------------------------------------
    st.markdown("<div class='section-header'>Daily Sales Trend</div>", unsafe_allow_html=True)

    daily = sales_df.resample("D", on="datetime").sales.sum().reset_index()
    st.plotly_chart(px.line(daily, x="datetime", y="sales", markers=True, template="plotly_white"),
                    use_container_width=True)


    # ----------------------------------------------------------
    # HEATMAP — CATEGORY vs HOUR
    # ----------------------------------------------------------
    sales_df["hour"] = sales_df.datetime.dt.hour

    heat_df = sales_df.pivot_table(
        index="category",
        columns="hour",
        values="sales",
        aggfunc="sum"
    ).fillna(0)

    fig_heat = go.Figure(
        data=go.Heatmap(
            z=heat_df.values,
            x=heat_df.columns,
            y=heat_df.index,
            colorscale='Blues'
        )
    )
    fig_heat.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))

    st.markdown("<div class='section-header'>Category vs Hour Heatmap</div>", unsafe_allow_html=True)
    st.plotly_chart(fig_heat, use_container_width=True)


    # ----------------------------------------------------------
    # DONUT — CATEGORY SHARE
    # ----------------------------------------------------------
    st.markdown("<div class='section-header'>Category Share</div>", unsafe_allow_html=True)
    cat_sum = sales_df.groupby("category").sales.sum().reset_index()
    donut = px.pie(cat_sum, values="sales", names="category", hole=0.55, template="plotly_white")
    st.plotly_chart(donut, use_container_width=True)


    # ----------------------------------------------------------
    # BAR CHART — TOP CATEGORIES
    # ----------------------------------------------------------
    st.markdown("<div class='section-header'>Top Categories</div>", unsafe_allow_html=True)
    top_bar = px.bar(cat_sum.sort_values("sales"), x="sales", y="category",
                     orientation="h", template="plotly_white")
    st.plotly_chart(top_bar, use_container_width=True)


    # ----------------------------------------------------------
    # FUNNEL — OUTLET TIER
    # ----------------------------------------------------------
    st.markdown("<div class='section-header'>Outlet Tier Performance</div>", unsafe_allow_html=True)
    tier_sum = sales_df.groupby("tier").sales.sum().reset_index()
    funnel = px.bar(tier_sum.sort_values("sales"), x="sales", y="tier",
                    orientation="h", template="plotly_white")
    st.plotly_chart(funnel, use_container_width=True)


    # ----------------------------------------------------------
    # SUMMARY TABLE
    # ----------------------------------------------------------
    st.markdown("<div class='section-header'>Summary Table</div>", unsafe_allow_html=True)
    summary = sales_df.groupby("category").agg(
        total_sales=("sales", "sum"),
        avg_sales=("sales", "mean"),
        records=("sales", "count")
    ).reset_index()

    st.dataframe(summary)


    # EXPORTS
    st.download_button("📥 Download Summary CSV",
                       summary.to_csv(index=False),
                       "sales_summary.csv")

