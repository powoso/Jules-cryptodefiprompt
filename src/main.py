import pandas as pd
from datetime import datetime, timezone
import numpy as np
import time

from data.polymarket import PolymarketClient
from data.coingecko import CoinGeckoClient
from features.volatility import calculate_historical_volatility
from models.simulation import monte_carlo_simulation

def calculate_edge_for_market(market: dict, current_price: float, vol: float) -> dict:
    """
    Runs simulation and calculates edge for a single market.
    """
    target_price = market['target_price']
    deadline_iso = market['deadline']
    market_type = market['type']
    yes_price = market['yes_price']

    # Parse Deadline
    try:
        # Handling potentially missing timezone or different formats
        # ISO format usually handles 'Z' if python >= 3.7
        deadline = datetime.fromisoformat(deadline_iso.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        days_to_expiry = (deadline - now).total_seconds() / (24 * 3600)

        if days_to_expiry <= 0:
            return None
    except Exception as e:
        return None

    # Run Simulation
    # Assume 0 drift for neutral pricing
    model_prob = monte_carlo_simulation(
        current_price=current_price,
        target_price=target_price,
        days_to_expiry=days_to_expiry,
        volatility=vol,
        drift=0.0,
        num_simulations=10000,
        mode=market_type
    )

    edge = model_prob - yes_price

    return {
        'Question': market['question'],
        'Asset': market['asset'],
        'Type': market_type,
        'Target': target_price,
        'Expiry': deadline.strftime('%Y-%m-%d'),
        'Days': round(days_to_expiry, 1),
        'Cur Price': current_price,
        'Vol': round(vol, 3),
        'Market Prob': yes_price,
        'Model Prob': round(model_prob, 3),
        'Edge': round(edge, 3)
    }

def main():
    print("Starting Crypto Prediction Market Edge Finder...")

    # Initialize Clients
    pm_client = PolymarketClient()
    cg_client = CoinGeckoClient()

    # 1. Fetch Active Markets
    print("Fetching active crypto markets from Polymarket...")
    markets = pm_client.fetch_active_crypto_markets(limit=100)
    print(f"Found {len(markets)} candidate markets.")

    if not markets:
        print("No markets found.")
        return

    # Group markets by asset to batch fetch price/vol
    markets_by_asset = {}
    for m in markets:
        asset = m['asset']
        if asset not in markets_by_asset:
            markets_by_asset[asset] = []
        markets_by_asset[asset].append(m)

    results = []
    # Increase delay significantly to handle rate limits
    # Or mock data if real-time fails repeatedly

    assets_list = list(markets_by_asset.keys())

    for i, asset in enumerate(assets_list):
        print(f"Processing {len(markets_by_asset[asset])} markets for {asset}...")

        # Exponential backoff or just longer delay
        # CoinGecko free tier is strict (~10-30 req/min depending on IP reputation)
        time.sleep(10)

        # Fetch Asset Data
        current_price = cg_client.get_current_price(asset)

        # Retry logic
        retries = 3
        while current_price is None and retries > 0:
            print(f"  Retrying price fetch for {asset} in 15s...")
            time.sleep(15)
            current_price = cg_client.get_current_price(asset)
            retries -= 1

        if not current_price:
            print(f"Could not get price for {asset}. Skipping.")
            continue

        time.sleep(10)
        history = cg_client.fetch_price_history(asset, days=90)

        retries = 3
        while history.empty and retries > 0:
             print(f"  Retrying history fetch for {asset} in 15s...")
             time.sleep(15)
             history = cg_client.fetch_price_history(asset, days=90)
             retries -= 1

        if history.empty:
            print(f"Could not get history for {asset}. Skipping.")
            continue

        vol = calculate_historical_volatility(history['price'], window=30)
        print(f"  {asset}: Price=${current_price}, Vol={vol:.2%}")

        for market in markets_by_asset[asset]:
            res = calculate_edge_for_market(market, current_price, vol)
            if res:
                results.append(res)

    # Create DataFrame and Sort
    if results:
        df = pd.DataFrame(results)
        # Sort by absolute Edge to find biggest discrepancies
        df.sort_values(by='Edge', ascending=False, inplace=True)

        print("\n=== Market Opportunities ===")
        # Adjust display options
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', 1000)
        pd.set_option('display.max_colwidth', 50)

        # Select and reorder columns
        cols = ['Question', 'Type', 'Target', 'Days', 'Cur Price', 'Vol', 'Market Prob', 'Model Prob', 'Edge']
        # Filter for only relevant columns available in df
        available_cols = [c for c in cols if c in df.columns]

        print(df[available_cols].to_string(index=False))

        # Save to CSV
        df.to_csv('opportunities.csv', index=False)
        print("\nSaved full results to opportunities.csv")
    else:
        print("No valid opportunities analyzed.")

if __name__ == "__main__":
    main()
