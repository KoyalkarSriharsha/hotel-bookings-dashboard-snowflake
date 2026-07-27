"""
Hotel Bookings Interactive Dashboard — Streamlit in Snowflake
Reads from HOTEL_DB.PUBLIC gold tables:
  GOLD_BOOKING_CLEAN, GOLD_AGG_DAILY_BOOKING, GOLD_AGG_HOTEL_CITY_SALES
"""

import streamlit as st
import pandas as pd
import altair as alt
from snowflake.snowpark.context import get_active_session

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Hotel Bookings Dashboard",
    page_icon="🏨",
    layout="wide",
)

session = get_active_session()

# Change this if your gold tables live in a different schema
SCHEMA = "HOTEL_DB.PUBLIC"

# ---------------------------------------------------------------------------
# Data loading (cached so filters don't re-hit Snowflake every rerun)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=600)
def load_bookings():
    df = session.table(f"{SCHEMA}.GOLD_BOOKING_CLEAN").to_pandas()
    df["CHECK_IN_DATE"] = pd.to_datetime(df["CHECK_IN_DATE"])
    df["CHECK_OUT_DATE"] = pd.to_datetime(df["CHECK_OUT_DATE"])
    return df

@st.cache_data(ttl=600)
def load_daily_agg():
    df = session.table(f"{SCHEMA}.GOLD_AGG_DAILY_BOOKING").to_pandas()
    df["DATE"] = pd.to_datetime(df["DATE"])
    return df.sort_values("DATE")

@st.cache_data(ttl=600)
def load_city_agg():
    return session.table(f"{SCHEMA}.GOLD_AGG_HOTEL_CITY_SALES").to_pandas()

bookings = load_bookings()
daily_agg_full = load_daily_agg()
city_agg_full = load_city_agg()

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")

min_date, max_date = bookings["CHECK_IN_DATE"].min(), bookings["CHECK_IN_DATE"].max()
date_range = st.sidebar.date_input(
    "Check-in date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

cities = sorted(bookings["HOTEL_CITY"].dropna().unique().tolist())
selected_cities = st.sidebar.multiselect("Hotel city", options=cities, default=[])

room_types = sorted(bookings["ROOM_TYPE"].dropna().unique().tolist())
selected_rooms = st.sidebar.multiselect("Room type", options=room_types, default=[])

statuses = sorted(bookings["BOOKING_STATUS"].dropna().unique().tolist())
selected_status = st.sidebar.multiselect("Booking status", options=statuses, default=[])

# ---------------------------------------------------------------------------
# Apply filters
# ---------------------------------------------------------------------------
filtered = bookings.copy()

if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    filtered = filtered[
        (filtered["CHECK_IN_DATE"] >= start) & (filtered["CHECK_IN_DATE"] <= end)
    ]

if selected_cities:
    filtered = filtered[filtered["HOTEL_CITY"].isin(selected_cities)]

if selected_rooms:
    filtered = filtered[filtered["ROOM_TYPE"].isin(selected_rooms)]

if selected_status:
    filtered = filtered[filtered["BOOKING_STATUS"].isin(selected_status)]

# Recompute monthly/city aggregates from the filtered bookings so filters
# actually flow through to every chart on the page.
monthly_agg = (
    filtered.groupby(filtered["CHECK_IN_DATE"].dt.to_period("M"))
    .agg(total_booking=("BOOKING_ID", "count"), total_revenue=("TOTAL_AMOUNT", "sum"))
    .reset_index()
    .rename(columns={"CHECK_IN_DATE": "MONTH"})
)
monthly_agg["MONTH"] = monthly_agg["MONTH"].dt.to_timestamp()
city_agg = (
    filtered.groupby("HOTEL_CITY")["TOTAL_AMOUNT"]
    .sum()
    .reset_index()
    .rename(columns={"TOTAL_AMOUNT": "TOTAL_REVENUE"})
    .sort_values("TOTAL_REVENUE", ascending=False)
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("🏨 Hotel Bookings Dashboard")
st.caption("Data source: HOTEL_DB gold layer (Snowflake) — built with Streamlit in Snowflake")

if filtered.empty:
    st.warning("No bookings match the current filters.")
    st.stop()

# ---------------------------------------------------------------------------
# KPI row
# ---------------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)

total_bookings = len(filtered)
total_revenue = filtered["TOTAL_AMOUNT"].sum()
total_guests = filtered["NUM_GUESTS"].sum()
avg_booking_value = filtered["TOTAL_AMOUNT"].mean()

col1.metric("Total Bookings", f"{total_bookings:,}")
col2.metric("Total Revenue", f"${total_revenue:,.0f}")
col3.metric("Total Guests", f"{total_guests:,}")
col4.metric("Avg Booking Value", f"${avg_booking_value:,.2f}")

st.divider()

# ---------------------------------------------------------------------------
# Line charts: Revenue & Bookings over time
# ---------------------------------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("Revenue by Month")
    revenue_chart = (
        alt.Chart(monthly_agg)
        .mark_line(point=True, color="#1f77b4")
        .encode(
            x=alt.X("MONTH:T", title="Check-in Month", axis=alt.Axis(format="%b %Y")),
            y=alt.Y("total_revenue:Q", title="Revenue"),
            tooltip=[alt.Tooltip("MONTH:T", title="Month", format="%b %Y"), "total_revenue:Q"],
        )
        .properties(height=350)
    )
    st.altair_chart(revenue_chart, use_container_width=True)

with right:
    st.subheader("Bookings by Month")
    bookings_chart = (
        alt.Chart(monthly_agg)
        .mark_line(point=True, color="#ff7f0e")
        .encode(
            x=alt.X("MONTH:T", title="Check-in Month", axis=alt.Axis(format="%b %Y")),
            y=alt.Y("total_booking:Q", title="Number of Bookings"),
            tooltip=[alt.Tooltip("MONTH:T", title="Month", format="%b %Y"), "total_booking:Q"],
        )
        .properties(height=350)
    )
    st.altair_chart(bookings_chart, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Bar charts: Top cities, status breakdown, room type breakdown
# ---------------------------------------------------------------------------
left2, right2 = st.columns(2)

with left2:
    st.subheader("Top 5 Cities by Revenue")
    top_cities = city_agg.head(5)
    city_chart = (
        alt.Chart(top_cities)
        .mark_bar(color="#2ca02c")
        .encode(
            x=alt.X("TOTAL_REVENUE:Q", title="Revenue"),
            y=alt.Y("HOTEL_CITY:N", sort="-x", title="City"),
            tooltip=["HOTEL_CITY", "TOTAL_REVENUE"],
        )
        .properties(height=350)
    )
    st.altair_chart(city_chart, use_container_width=True)

with right2:
    st.subheader("Bookings by Status")
    status_counts = filtered["BOOKING_STATUS"].value_counts().reset_index()
    status_counts.columns = ["BOOKING_STATUS", "TOTAL"]
    status_chart = (
        alt.Chart(status_counts)
        .mark_bar(color="#d62728")
        .encode(
            x=alt.X("TOTAL:Q", title="Bookings"),
            y=alt.Y("BOOKING_STATUS:N", sort="-x", title="Status"),
            tooltip=["BOOKING_STATUS", "TOTAL"],
        )
        .properties(height=350)
    )
    st.altair_chart(status_chart, use_container_width=True)

st.subheader("Bookings by Room Type")
room_counts = filtered["ROOM_TYPE"].value_counts().reset_index()
room_counts.columns = ["ROOM_TYPE", "TOTAL_BOOKINGS"]
room_chart = (
    alt.Chart(room_counts)
    .mark_bar(color="#9467bd")
    .encode(
        x=alt.X("ROOM_TYPE:N", sort="-y", title="Room Type"),
        y=alt.Y("TOTAL_BOOKINGS:Q", title="Bookings"),
        tooltip=["ROOM_TYPE", "TOTAL_BOOKINGS"],
    )
    .properties(height=350)
)
st.altair_chart(room_chart, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Raw data explorer
# ---------------------------------------------------------------------------
with st.expander("🔍 View filtered raw bookings"):
    st.dataframe(
        filtered[
            [
                "BOOKING_ID", "HOTEL_ID", "HOTEL_CITY", "CUSTOMER_NAME",
                "CHECK_IN_DATE", "CHECK_OUT_DATE", "ROOM_TYPE", "NUM_GUESTS",
                "TOTAL_AMOUNT", "CURRENCY", "BOOKING_STATUS",
            ]
        ],
        use_container_width=True,
    )