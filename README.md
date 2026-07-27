# Hotel Bookings Data Pipeline & Dashboard (Snowflake)

An end-to-end data engineering + analytics project built on Snowflake: raw hotel booking data is ingested, cleaned through a Bronze → Silver → Gold pipeline, and served through an interactive Streamlit-in-Snowflake dashboard.

## 📌 Overview

This project simulates a real-world hotel bookings analytics platform:

- **Ingestion**: Raw CSV booking data loaded into Snowflake via a stage and file format.
- **Transformation**: A medallion architecture (Bronze → Silver → Gold) cleans, validates, and standardizes the data using SQL.
- **Serving**: Gold-layer tables power KPIs and charts in a native Streamlit-in-Snowflake dashboard with interactive filters.

## 🏗️ Architecture

<img width="2100" height="1500" alt="Project_Architecture_Diagram" src="https://github.com/user-attachments/assets/7fe245fa-52b7-43c1-b62c-84e90ebf8cce" />


**High level flow:**
```
Raw CSV → Snowflake Stage → BRONZE_HOTEL_BOOKING (raw, typed as strings)
        → SILVER_HOTEL_BOOKINGS (cleaned, validated, typed)
        → GOLD_BOOKING_CLEAN / GOLD_AGG_DAILY_BOOKING / GOLD_AGG_HOTEL_CITY_SALES
        → Streamlit in Snowflake dashboard
```

## 🧱 Tech Stack

| Layer | Tool |
|---|---|
| Data Warehouse | Snowflake |
| Ingestion | Snowflake Stages + File Formats + `COPY INTO` |
| Transformation | SQL (Snowflake Worksheets) |
| Dashboard | Streamlit in Snowflake (Python, Snowpark, Altair) |
| Version Control | Git / GitHub |

## 📂 Repository Structure

```
.
├── README.md                           # This file
├── BRD                                 # Business Requirements Document
├── ARCHITECTURE.png                    # Architecture diagram & explanation
├── data/
│   └── hotel_bookings_raw.csv          # Sample raw source data
├── output/
│   └── hotel_dashboard-snowflake.pdf   # streamlit dashboard output
├── sql/
│   ├── Processing.sql                  # Bronze → Silver → Gold pipeline
│   └── Dashboard.sql                   # Reference queries used by the dashboard
└── streamlit/
    └── streamlit_app.py                # Streamlit in Snowflake dashboard app
```

## 🗄️ Data Pipeline (`sql/Processing.sql`)

1. **Bronze layer** — raw data loaded as-is (all `STRING` columns) from CSV via `COPY INTO`, preserving source fidelity and letting bad rows be inspected before cleaning.
2. **Silver layer** — cleaning & validation:
   - Trims/standardizes city and customer names (`INITCAP`, `TRIM`)
   - Validates and lowercases emails; invalid emails set to `NULL`
   - Parses dates safely with `TRY_TO_DATE`; drops rows where check-out precedes check-in or dates fail to parse
   - Normalizes `total_amount` to a positive `FLOAT` (`ABS`, `TRY_TO_NUMBER`)
   - Fixes known typos in `booking_status` (e.g. `confirmeeed`, `confirmd` → `Confirmed`)
3. **Gold layer** — analytics-ready tables:
   - `GOLD_BOOKING_CLEAN` — one row per clean booking
   - `GOLD_AGG_DAILY_BOOKING` — daily booking count & revenue
   - `GOLD_AGG_HOTEL_CITY_SALES` — revenue by city

## 📊 Dashboard (`streamlit/streamlit_app.py`)

Interactive Streamlit-in-Snowflake app with:

- **KPIs**: Total Bookings, Total Revenue, Total Guests, Avg Booking Value
- **Trend charts**: Revenue by Month, Bookings by Month
- **Breakdown charts**: Top 5 Cities by Revenue, Bookings by Status, Bookings by Room Type
- **Sidebar filters**: date range, hotel city, room type, booking status — all filters cascade into every chart and KPI
- **Raw data explorer**: expandable table of the filtered bookings

## 🚀 Setup / Deployment

1. Create the database, stage, file format, and tables using `sql/Processing.sql` in a Snowflake worksheet.
2. Load `data/hotel_bookings_raw.csv` into the stage and run the `COPY INTO` step.
3. Create a Streamlit app object in Snowsight (**Projects → Streamlit → + Streamlit App**), pointing it at a warehouse.
4. Paste the contents of `streamlit/streamlit_app.py` into the app editor and run it.

Full step-by-step instructions are in the project chat history / setup notes.

## 📈 Sample KPIs Tracked

- Average Booking Value
- Total Guests
- Total Bookings
- Total Revenue
- Revenue & Bookings trend by month
- Top cities by revenue
- Booking status distribution (Confirmed, Cancelled, No-Show, etc.)
- Room type popularity (Standard, Deluxe, Suite)

## 🔮 Possible Extensions

- Hotel-level drill-down page
- Customer segmentation (repeat bookings, top spenders)
- Automated ingestion via Snowflake Tasks + Streams
- Data quality dashboard summarizing rows dropped at each layer

## 📄 License

This project is for portfolio purposes.

## 👤 Author

**Koyalkar Sri Harsha**  
MBA – Business Analytics  
Business Analyst | Data Analytics | Data Engineering

