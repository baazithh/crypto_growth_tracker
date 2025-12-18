import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime

# --- FUNCTIONS ---

@st.cache_data(ttl=3600)  # Caches the list for 1 hour
def get_top_100_coins():
    """Fetches the top 100 coins by market cap dynamically"""
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        'vs_currency': 'usd',
        'order': 'market_cap_desc',
        'per_page': 100,
        'page': 1,
        'sparkline': False
    }
    try:
        response = requests.get(url, params=params)
        data = response.json()
        # Returns a dictionary: { "Bitcoin": "bitcoin", "Ethereum": "ethereum", ... }
        return {coin['name']: coin['id'] for coin in data}, data
    except Exception as e:
        st.error(f"Error fetching coin list: {e}")
        return {'Bitcoin': 'bitcoin', 'Ethereum': 'ethereum'}, []

def fetch_historical_data(coin_id, days):
    """Fetch historical data for the selected coin"""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
    params = {'vs_currency': 'usd', 'days': days, 'interval': 'daily'}
    try:
        response = requests.get(url, params=params)
        data = response.json()
        prices = data['prices']
        df = pd.DataFrame(prices, columns=['timestamp', 'price'])
        df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as e:
        st.error("API Rate Limit hit. Please wait a minute.")
        return pd.DataFrame()

# --- APP SETUP ---
st.set_page_config(page_title="Crypto Growth Tracker Pro", layout="wide")

# Fetch Top 100
COIN_DICT, RAW_DATA = get_top_100_coins()

# --- SIDEBAR ---
st.sidebar.header("Navigation & Settings")
selected_name = st.sidebar.selectbox("Select Cryptocurrency", list(COIN_DICT.keys()))
time_frame = st.sidebar.select_slider("Select Time Frame (Days)", options=["7", "30", "90", "365"], value="30")

# --- MAIN DASHBOARD ---
st.title(f"🚀 {selected_name} Growth Analysis")

with st.spinner('Updating Market Data...'):
    hist_df = fetch_historical_data(COIN_DICT[selected_name], time_frame)

if not hist_df.empty:
    # Growth Stats
    start_price = hist_df['price'].iloc[0]
    end_price = hist_df['price'].iloc[-1]
    growth_pct = ((end_price - start_price) / start_price) * 100

    # Display Key Metrics
    m1, m2, m3 = st.columns(3)
    m1.metric("Current Price", f"${end_price:,.2f}")
    m2.metric(f"Growth ({time_frame} Days)", f"{growth_pct:.2f}%", delta=f"{growth_pct:.2f}%")
    m3.metric("Status", "Bullish" if growth_pct > 0 else "Bearish")

    # --- PLOTLY GRAPH ---
    fig = px.line(hist_df, x='date', y='price', 
                  title=f"{selected_name} Price Trend - Last {time_frame} Days",
                  labels={'price': 'Price (USD)', 'date': 'Date'})
    
    line_color = "green" if growth_pct >= 0 else "red"
    fig.update_traces(line_color=line_color, line_width=3)
    st.plotly_chart(fig, width='stretch')

# --- BOTTOM SECTION: TOP 5 GAINERS ---
st.markdown("---")
st.subheader("🔥 Top 5 Gainers (Last 24h)")
if RAW_DATA:
    market_df = pd.DataFrame(RAW_DATA)
    # Sort by 24h percentage change
    top_gainers = market_df.nlargest(5, 'price_change_percentage_24h')
    
    cols = st.columns(5)
    for i, (_, coin) in enumerate(top_gainers.iterrows()):
        cols[i].metric(
            label=coin['name'], 
            value=f"${coin['current_price']:,.2f}", 
            delta=f"{coin['price_change_percentage_24h']:.2f}%"
        )

st.info("💡 Note: This dashboard is now dynamic. It monitors the top 100 coins by market cap.")
# --- DOWNLOAD SECTION ---
if not hist_df.empty:
    csv = hist_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label=f"📥 Download {selected_name} Data as CSV",
        data=csv,
        file_name=f"{selected_name}_history.csv",
        mime='text/csv',
    )