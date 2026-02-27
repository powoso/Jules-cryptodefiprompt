import numpy as np
import pandas as pd

def calculate_historical_volatility(price_series: pd.Series, window: int = 30) -> float:
    """
    Calculates annualized historical volatility from daily prices.
    Assumes 365 trading days for crypto.
    """
    if len(price_series) < 2:
        return 0.0

    # Calculate daily log returns
    log_returns = np.log(price_series / price_series.shift(1))

    # Calculate standard deviation over the window
    # If window is larger than data, use all data
    if len(log_returns) < window:
        vol = log_returns.std()
    else:
        vol = log_returns.tail(window).std()

    # Annualize (Crypto trades 365 days)
    annualized_vol = vol * np.sqrt(365)

    return annualized_vol

if __name__ == "__main__":
    # Test with dummy data
    prices = [100, 101, 102, 101, 100, 99, 98, 99, 100, 102]
    series = pd.Series(prices)
    vol = calculate_historical_volatility(series, window=10)
    print(f"Calculated Vol: {vol:.4f}")

    # Test with constant prices (should be 0)
    const_prices = [100] * 10
    const_series = pd.Series(const_prices)
    const_vol = calculate_historical_volatility(const_series)
    print(f"Constant Vol: {const_vol:.4f}")
