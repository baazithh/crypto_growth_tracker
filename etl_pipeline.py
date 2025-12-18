import requests
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import time

# --- CONFIGURATION ---
# Format: postgresql://username:password@localhost:5432/database_name
# Since you are using DBeaver with the default 'postgres' database:
# Maaby@1312 becomes Maaby%401312
DB_URL = "postgresql://postgres:Maaby%401312@localhost:5432/postgres"
def extract():
    """Fetch live data from CoinGecko API."""
    print(f"[{datetime.now()}] Extracting data from CoinGecko...")
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 10,
        "page": 1,
        "sparkline": False
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json()

def transform(raw_data):
    """Clean and structure the data for the database."""
    print("Transforming data...")
    df = pd.DataFrame(raw_data)
    
    # Select specific columns to match our SQL table
    df = df[['id', 'symbol', 'name', 'current_price', 'market_cap', 'total_volume']]
    
    # Rename columns to match the SQL table schema exactly
    df.columns = ['coin_id', 'symbol', 'name', 'price_usd', 'market_cap_usd', 'volume_24h_usd']
    
    # Add a timestamp so we know when the record was captured
    df['timestamp'] = datetime.now()
    return df

def load(df):
    """Load the cleaned data into PostgreSQL."""
    print("Loading data into DBeaver/PostgreSQL...")
    engine = create_engine(DB_URL)
    # 'append' adds new rows to the table without deleting old data
    df.to_sql('crypto_prices', engine, if_exists='append', index=False)
    print(f"Success! {len(df)} rows added to 'crypto_prices' table.")

def run_pipeline():
    """Execute the full ETL process."""
    try:
        data = extract()
        clean_df = transform(data)
        load(clean_df)
    except Exception as e:
        print(f"Pipeline failed: {e}")

if __name__ == "__main__":
    # Run once immediately
    run_pipeline()
    
    # Optional: Keep it running every 2 minutes for real-time tracking
    print("\nStarting automation... (Press Ctrl+C to stop)")
    while True:
        time.sleep(120) # Wait 2 minutes
        run_pipeline()
def transform(raw_data):
    print("Transforming data and calculating changes...")
    df = pd.DataFrame(raw_data)
    df = df[['id', 'symbol', 'name', 'current_price', 'market_cap', 'total_volume']]
    df.columns = ['coin_id', 'symbol', 'name', 'price_usd', 'market_cap_usd', 'volume_24h_usd']
    
    # Connect to DB to get the last known prices for comparison
    engine = create_engine(DB_URL)
    try:
        # Get the most recent price for each coin
        last_prices_query = """
            SELECT DISTINCT ON (name) name, price_usd as old_price 
            FROM crypto_prices 
            ORDER BY name, timestamp DESC
        """
        last_prices_df = pd.read_sql(last_prices_query, engine)
        
        # Merge old prices with new data to calculate change
        df = df.merge(last_prices_df, on='name', how='left')
        df['price_change_2m'] = df['price_usd'] - df['old_price']
        df['price_change_2m'] = df['price_change_2m'].fillna(0) # 0 if first run
        df = df.drop(columns=['old_price'])
    except:
        df['price_change_2m'] = 0 # If table is empty
        
    df['timestamp'] = datetime.now()
    return df