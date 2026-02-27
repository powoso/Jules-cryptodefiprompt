import requests
import pandas as pd
from typing import Optional, Dict

class CoinGeckoClient:
    BASE_URL = "https://api.coingecko.com/api/v3"

    def __init__(self):
        self.session = requests.Session()

    def get_current_price(self, asset_id: str) -> Optional[float]:
        """
        Fetches the current price of a cryptocurrency in USD.
        """
        try:
            url = f"{self.BASE_URL}/simple/price"
            params = {
                "ids": asset_id,
                "vs_currencies": "usd"
            }
            response = self.session.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get(asset_id, {}).get("usd")
        except Exception as e:
            print(f"Error fetching current price for {asset_id}: {e}")
            return None

    def fetch_price_history(self, asset_id: str, days: int = 365) -> pd.DataFrame:
        """
        Fetches daily historical price data for a cryptocurrency.
        Returns a DataFrame with 'date' and 'price' columns.
        """
        try:
            url = f"{self.BASE_URL}/coins/{asset_id}/market_chart"
            params = {
                "vs_currency": "usd",
                "days": days,
                "interval": "daily"
            }
            response = self.session.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            prices = data.get("prices", [])
            if not prices:
                return pd.DataFrame()

            df = pd.DataFrame(prices, columns=["timestamp", "price"])
            df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('date', inplace=True)
            return df[['price']]

        except Exception as e:
            print(f"Error fetching price history for {asset_id}: {e}")
            return pd.DataFrame()

if __name__ == "__main__":
    client = CoinGeckoClient()

    # Test current price
    btc_price = client.get_current_price("bitcoin")
    print(f"Current BTC Price: ${btc_price}")

    # Test history
    history = client.fetch_price_history("bitcoin", days=30)
    print("\nLast 5 days history:")
    print(history.tail())
