# Crypto Prediction Market Edge Finder (MVP)

A Python system to identify positive expected value (EV) opportunities on **Polymarket** crypto prediction markets (e.g., "Will BTC hit $100k?", "Will ETH be above $3k?").

It compares the **Market Probability** (implied by the "Yes" share price) with a **Model Probability** derived from a Monte Carlo simulation using historical volatility.

## Features

-   **Market Scanning**: Automatically fetches active crypto price prediction markets from Polymarket.
-   **Data Collection**: Retrieves real-time price and historical volatility data from CoinGecko.
-   **Volatility Modeling**: Calculates annualized historical volatility (HV) to gauge market sentiment.
-   **Monte Carlo Simulation**: Simulates thousands of price paths (Geometric Brownian Motion) to estimate the fair probability of:
    -   **Touch/Barrier Options**: "Will [Asset] hit [Price] by [Date]?"
    -   **European/Binary Options**: "Will [Asset] be above [Price] on [Date]?"
-   **Edge Detection**: Outputs a CSV file ranking opportunities by "Edge" (Model Prob - Market Prob).

## Installation on macOS

Follow these steps to set up the project on macOS.

### 1. Clone the Repository
Open your Terminal and run:

```bash
git clone https://github.com/your-username/crypto-prediction-edge-finder.git
cd crypto-prediction-edge-finder
```

### 2. Set Up a Virtual Environment
It's recommended to use a virtual environment to manage dependencies.

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
Install the required Python packages:

```bash
pip install -r requirements.txt
```

## Usage

Run the main script to scan for opportunities:

```bash
python3 src/main.py
```

### Output
The script will print a table of potential opportunities to the console and save a detailed report to `opportunities.csv`.

**Columns:**
-   **Question**: The Polymarket contract question.
-   **Type**: `touch` (Barrier) or `above` (European).
-   **Target**: The strike price.
-   **Days**: Time to expiration.
-   **Cur Price**: Current asset price (CoinGecko).
-   **Vol**: Annualized historical volatility.
-   **Market Prob**: Implied probability from the "Yes" share price.
-   **Model Prob**: Estimated probability from the simulation.
-   **Edge**: The difference (`Model Prob - Market Prob`). A positive edge suggests the market might be underpricing the event.

## Disclaimer
This software is for educational and research purposes only. Do not use it as financial advice. Crypto markets are highly volatile and prediction markets carry significant risk.
