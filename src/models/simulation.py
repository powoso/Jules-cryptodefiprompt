import numpy as np

def monte_carlo_simulation(current_price: float, target_price: float, days_to_expiry: float,
                         volatility: float, drift: float = 0.0, num_simulations: int = 10000,
                         mode: str = 'touch') -> float:
    """
    Runs a Monte Carlo simulation for price paths.

    Args:
        current_price: Asset price at start.
        target_price: Strike/Barrier price.
        days_to_expiry: Days remaining.
        volatility: Annualized volatility.
        drift: Annualized drift (default 0 for neutral).
        num_simulations: Number of paths.
        mode: 'touch' (Barrier) or 'above' (European).

    Returns:
        Probability (0.0 - 1.0)
    """
    if days_to_expiry <= 0:
        if mode == 'touch':
            return 1.0 if current_price >= target_price else 0.0 # Assuming target is above
        elif mode == 'above':
            return 1.0 if current_price > target_price else 0.0

    # Use hourly steps for better resolution on short-dated contracts
    # Or just use N steps for the duration

    steps = int(days_to_expiry * 24) # Hourly steps
    if steps < 1: steps = 1 # Minimum 1 step

    dt = (days_to_expiry / 365) / steps # Time step in years

    # Pre-allocate path array
    # price_paths = [simulations, steps + 1]

    # Calculate step parameters
    drift_step = (drift - 0.5 * volatility**2) * dt
    vol_step = volatility * np.sqrt(dt)

    # Generate random shocks
    Z = np.random.normal(0, 1, (num_simulations, steps))

    # Generate returns: exp(drift + vol*Z)
    step_returns = np.exp(drift_step + vol_step * Z)

    # Calculate cumulative product of returns
    cum_returns = np.cumprod(step_returns, axis=1)

    # Multiply by initial price to get path
    # We add the initial price as the first column
    price_paths = np.hstack([np.full((num_simulations, 1), current_price), current_price * cum_returns])

    if mode == 'touch':
        # Check if any point in the path exceeds target (assuming target > current)
        if target_price > current_price:
            hits = np.any(price_paths >= target_price, axis=1)
            return np.mean(hits)
        elif target_price < current_price:
            # Target below current (e.g., "Will BTC drop below X?")
            hits = np.any(price_paths <= target_price, axis=1)
            return np.mean(hits)
        else:
            return 1.0 # Already at target

    elif mode == 'above':
        final_prices = price_paths[:, -1]
        return np.mean(final_prices > target_price)

    return 0.0

if __name__ == "__main__":
    # Verification with standard case
    # Black-Scholes roughly for European call probability
    # S=100, K=100, T=1, vol=0.2, r=0 -> N(d2) approx 0.46

    S0 = 100
    K = 100
    T_days = 365
    sigma = 0.2

    prob_above = monte_carlo_simulation(S0, K, T_days, sigma, mode='above')
    print(f"S0={S0}, K={K}, T={T_days}, Vol={sigma}")
    print(f"Prob Above (should be close to 0.46): {prob_above:.4f}")

    # Test Touch
    # Touch prob is usually ~2x European prob for ATM options over short time,
    # but for deep OTM or long time it varies.
    prob_touch = monte_carlo_simulation(S0, K*1.1, T_days, sigma, mode='touch')
    print(f"Prob Touch K=110: {prob_touch:.4f}")
