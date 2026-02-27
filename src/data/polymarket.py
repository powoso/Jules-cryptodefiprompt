import requests
import re
import json
from typing import List, Dict, Optional

class PolymarketClient:
    BASE_URL = "https://gamma-api.polymarket.com/markets"

    def __init__(self):
        self.session = requests.Session()

    def fetch_active_crypto_markets(self, limit: int = 50) -> List[Dict]:
        """
        Fetches active markets and filters for crypto-related ones.
        """
        # The API seems sensitive to parameters. 'order' param might be invalid or different.
        # Let's remove 'order' for now and see if we can just fetch and filter.
        # It's better to fetch more and filter locally.

        all_markets = []
        offset = 0

        # Fetching a few pages
        for _ in range(3): # Fetch up to 150 markets
            try:
                # Removed 'order' parameter as it caused 422
                params = {
                    "limit": limit,
                    "offset": offset,
                    "active": "true",
                    "closed": "false"
                }
                response = self.session.get(self.BASE_URL, params=params)
                response.raise_for_status()
                data = response.json()

                if not data:
                    break

                all_markets.extend(data)
                offset += limit
            except Exception as e:
                print(f"Error fetching markets: {e}")
                break

        # Filter for Crypto
        crypto_markets = []
        for market in all_markets:
            if self._is_crypto_market(market):
                parsed = self._parse_market(market)
                if parsed:
                    crypto_markets.append(parsed)

        return crypto_markets

    def _is_crypto_market(self, market: Dict) -> bool:
        # Check 'category' field first
        category = market.get('category', '').lower()
        if 'crypto' in category:
            return True

        # Check tags
        tags = [t.lower() for t in market.get('tags', [])] if market.get('tags') else []

        # Check question/description
        question = market.get('question', '').lower()
        description = market.get('description', '').lower()

        keywords = ['crypto', 'bitcoin', 'btc', 'ethereum', 'eth', 'solana', 'sol', 'price', 'etf']

        if any(k in tags for k in keywords):
            return True
        if any(k in question for k in keywords):
            return True
        return False

    def _parse_market(self, market: Dict) -> Optional[Dict]:
        """
        Parses market details to extract structured data for modeling.
        """
        question = market.get('question', '')
        end_date_iso = market.get('endDate')

        asset = None
        target_price = None
        market_type = None # 'touch' or 'above'

        lower_q = question.lower()

        if 'bitcoin' in lower_q or 'btc' in lower_q:
            asset = 'bitcoin'
        elif 'ethereum' in lower_q or 'eth' in lower_q:
            asset = 'ethereum'
        elif 'solana' in lower_q or 'sol' in lower_q:
            asset = 'solana'

        if not asset:
            return None

        # Extract Price
        # Matches $100,000, $10k, 100k, 0.50, etc.
        # Adjusted regex to capture numbers with potential $ prefix and k/m/b suffix

        # Find all dollar amounts with optional suffix
        # Added 'b'/'B' for billions
        dollar_amounts = re.findall(r'\$(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*([kKmMbB]?)', question)

        if dollar_amounts:
            # Usually the target price is the main dollar amount mentioned.
            # If multiple, it's tricky, but often the last one or the one that isn't the current price?
            # For "Will BTC hit $100k by...", there is one.
            amount_str, suffix = dollar_amounts[0]
            amount = float(amount_str.replace(',', ''))
            multiplier = 1
            s = suffix.lower()
            if s == 'k': multiplier = 1000
            elif s == 'm': multiplier = 1000000
            elif s == 'b': multiplier = 1000000000
            target_price = amount * multiplier
        else:
             # Look for number followed by 'k' or 'm' or 'b' without $?
             # "Bitcoin 100k?"
             num_suffix = re.findall(r'(\d+(?:\.\d+)?)\s*([kKmMbB])', question)
             if num_suffix:
                 amount_str, suffix = num_suffix[0]
                 amount = float(amount_str)
                 multiplier = 1
                 s = suffix.lower()
                 if s == 'k': multiplier = 1000
                 elif s == 'm': multiplier = 1000000
                 elif s == 'b': multiplier = 1000000000
                 target_price = amount * multiplier

        if target_price is None:
            return None

        # Determine type
        if 'hit' in lower_q or 'touch' in lower_q or 'reach' in lower_q:
            market_type = 'touch'
        elif 'above' in lower_q or '>' in lower_q or 'exceed' in lower_q:
            market_type = 'above'
        else:
            # If ambiguous but has a price target, it's safer to skip or assume 'above' if it's a date-based expiry?
            # Default to None to be strict.
            return None

        # Parse Outcome Prices
        outcomes = market.get('outcomes', [])
        outcome_prices = market.get('outcomePrices', [])

        if isinstance(outcomes, str):
            try:
                outcomes = json.loads(outcomes)
            except:
                outcomes = []
        if isinstance(outcome_prices, str):
            try:
                outcome_prices = json.loads(outcome_prices)
            except:
                outcome_prices = []

        yes_price = 0.0
        if outcomes and outcome_prices and len(outcomes) == len(outcome_prices):
            for i, out in enumerate(outcomes):
                if str(out).lower() == 'yes':
                    try:
                        yes_price = float(outcome_prices[i])
                    except:
                        yes_price = 0.0

        return {
            'id': market.get('id'),
            'question': question,
            'asset': asset,
            'target_price': target_price,
            'deadline': end_date_iso,
            'type': market_type,
            'yes_price': yes_price,
            'volume': market.get('volume', market.get('volume_24h', 0)) # handle variations
        }

if __name__ == "__main__":
    client = PolymarketClient()
    markets = client.fetch_active_crypto_markets(limit=50)
    print(f"Found {len(markets)} crypto markets with parsed details.")
    for m in markets[:10]: # Print first 10
        print(f"Q: {m['question']}")
        print(f"   Asset: {m['asset']}, Target: ${m['target_price']}, Type: {m['type']}, YES: {m['yes_price']}")
