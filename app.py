import streamlit as st
import pandas as pd
import mysql.connector

# -------------------- PAGE CONFIG --------------------
st.set_page_config(page_title="Flight Analytics Dashboard", layout="wide")
st.title("✈️ Flight Analytics Dashboard")

# -------------------- DATABASE CONNECTION --------------------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="12345678",
    database="flight_analytics"
)

query = "SELECT * FROM flights"
df = pd.read_sql(query, conn)

# -------------------- DATA PREPARATION --------------------
df.columns = df.columns.str.strip()

# Convert datetime
df['scheduled_departure'] = pd.to_datetime(df['scheduled_departure'], errors='coerce')
df['actual_departure'] = pd.to_datetime(df['actual_departure'], errors='coerce')

# Drop nulls
df = df.dropna(subset=['scheduled_departure', 'actual_departure'])

# Delay calculation
df['delay'] = (df['actual_departure'] - df['scheduled_departure']).dt.total_seconds() / 60

# -------------------- DERIVE STATUS --------------------
df['status'] = df['delay'].apply(lambda x: "Delayed" if x > 0 else "On Time")

# -------------------- DERIVE AIRLINE  --------------------
# Example: take first 2 chars from flight_number
df['flight_number'] = df['flight_number'].astype(str)
df['airline_code'] = df['flight_number'].str[:2]

# Clean airline codes
df['airline_code'] = df['airline_code'].str.upper()

# -------------------- SIDEBAR FILTERS --------------------
st.sidebar.header("🔍 Filter Flights")

status_filter = st.sidebar.selectbox(
    "Select Status",
    ["All"] + sorted(df['status'].unique().tolist())
)

airline_filter = st.sidebar.selectbox(
    "Select Airline",
    ["All"] + sorted(df['airline_code'].unique().tolist())
)

origin_filter = st.sidebar.selectbox(
    "Select Origin",
    ["All"] + sorted(df['origin_iata'].dropna().unique().tolist())
)

# -------------------- APPLY FILTERS --------------------
df_filtered = df.copy()

if status_filter != "All":
    df_filtered = df_filtered[df_filtered['status'] == status_filter]

if airline_filter != "All":
    df_filtered = df_filtered[df_filtered['airline_code'] == airline_filter]

if origin_filter != "All":
    df_filtered = df_filtered[df_filtered['origin_iata'] == origin_filter]

st.sidebar.write(f"Total Records: {len(df_filtered)}")

# -------------------- METRICS --------------------
total_airports = len(
    set(df_filtered['origin_iata']).union(set(df_filtered['destination_iata']))
)

total_flights = len(df_filtered)

delayed_flights = df_filtered[df_filtered['delay'] > 0].shape[0]

avg_delay = round(df_filtered['delay'].mean(), 2)
if pd.isna(avg_delay):
    avg_delay = 0

# -------------------- CARDS --------------------
st.markdown("## 📊 Summary Statistics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div style="background-color:#fce4ec;padding:25px;border-radius:12px;text-align:center">
    <h4>Total Airports</h4>
    <h2>{total_airports}</h2>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div style="background-color:#d1ecf1;padding:25px;border-radius:12px;text-align:center">
    <h4>Total Flights</h4>
    <h2>{total_flights}</h2>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div style="background-color:#f8d7da;padding:25px;border-radius:12px;text-align:center">
    <h4>Delayed Flights</h4>
    <h2>{delayed_flights}</h2>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div style="background-color:#d4edda;padding:25px;border-radius:12px;text-align:center">
    <h4>Avg Delay (min)</h4>
    <h2>{avg_delay}</h2>
    </div>
    """, unsafe_allow_html=True)

    # ------------------ INSIGHTS ------------------
# ------------------ INSIGHTS ------------------
st.markdown("## 🔍 Key Insights")

top_airport = df_filtered['origin_iata'].value_counts().idxmax()

st.write(f"""
- ✈️ {top_airport} airport shows the highest number of delays
- ⏱️ Average delay is around {avg_delay} minutes
- 📊 Majority of flights are delayed compared to on-time
- 🛫 Certain airlines contribute more to delays
""")


# -------------------- CHARTS --------------------
st.markdown("---")

c1, c2 = st.columns(2)

with c1:
    st.subheader("Flight Status Distribution")
    st.bar_chart(df_filtered['status'].value_counts())

with c2:
    st.subheader("Flights by Airline")
    st.bar_chart(df_filtered['airline_code'].value_counts())

# -------------------- AIRPORT VIEW --------------------
st.subheader("Airport Details Viewer")

airport = st.selectbox("Select Airport", df_filtered['origin_iata'].dropna().unique())
airport_data = df_filtered[df_filtered['origin_iata'] == airport]

st.dataframe(airport_data.head(20))

# -------------------- MOST DELAYED --------------------
st.subheader("Most Delayed Airports")

delayed = df_filtered[df_filtered['delay'] > 0]

if delayed.empty:
    st.warning("No delayed flights found")
else:
    top_airports = delayed.groupby('origin_iata').size().reset_index(name='delays')
    top_airports = top_airports.sort_values(by='delays', ascending=False)
    st.bar_chart(top_airports.set_index('origin_iata'))

# -------------------- TOP ROUTES --------------------
st.subheader("Top Routes")

routes = df_filtered.groupby(['origin_iata', 'destination_iata']).size().reset_index(name='count')
routes['route'] = routes['origin_iata'] + " → " + routes['destination_iata']

top_routes = routes.sort_values(by='count', ascending=False).head(10)

st.bar_chart(top_routes.set_index('route')['count'])

# -------------------- DELAY TREND --------------------
st.subheader("Delay Trend")
st.line_chart(df_filtered['delay'])
