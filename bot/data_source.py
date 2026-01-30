"""Price data fetching from free APIs."""

import logging
import time
from typing import Dict, Optional
import requests

logger = logging.getLogger(__name__)


class DataSource:
    """Fetches prices from Binance (crypto) and Yahoo Finance (stocks)."""

    BINANCE_API = "https://api.binance.com/api/v3/ticker/price"
    YAHOO_API = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def get_crypto_prices(self, tickers: list) -> Dict[str, float]:
        """Fetch crypto prices from Binance.

        Args:
            tickers: List of crypto symbols (e.g., ['BTC', 'ETH'])

        Returns:
            Dict of ticker -> price in USD
        """
        prices = {}
        for ticker in tickers:
            price = self._get_binance_price(ticker)
            if price:
                prices[ticker] = price
        return prices

    def _get_binance_price(self, ticker: str) -> Optional[float]:
        """Get single crypto price from Binance."""
        symbol = f"{ticker}USDT"
        try:
            resp = self._session.get(
                self.BINANCE_API,
                params={"symbol": symbol},
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json()
                return float(data["price"])
            else:
                logger.warning(f"Binance API error for {symbol}: {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"Failed to fetch {symbol}: {e}")
            return None

    def get_stock_prices(self, tickers: list) -> Dict[str, float]:
        """Fetch stock prices from Yahoo Finance.

        Args:
            tickers: List of stock symbols (e.g., ['AAPL', 'NVDA'])

        Returns:
            Dict of ticker -> price in USD
        """
        prices = {}
        for i, ticker in enumerate(tickers):
            # Add delay between requests to avoid rate limiting
            if i > 0:
                time.sleep(1.0)
            price = self._get_yahoo_price(ticker)
            if price:
                prices[ticker] = price
        return prices

    def _get_yahoo_price(self, ticker: str) -> Optional[float]:
        """Get single stock price from Yahoo Finance chart API."""
        url = self.YAHOO_API.format(symbol=ticker)
        try:
            resp = self._session.get(
                url,
                params={
                    "interval": "1m",
                    "range": "1d",
                },
                timeout=10,
            )

            if resp.status_code == 429:
                logger.warning(f"Yahoo rate limited for {ticker}, retrying...")
                time.sleep(2)
                resp = self._session.get(
                    url,
                    params={"interval": "1m", "range": "1d"},
                    timeout=10,
                )

            if resp.status_code != 200:
                logger.warning(f"Yahoo API error for {ticker}: {resp.status_code}")
                return None

            data = resp.json()
            result = data.get("chart", {}).get("result", [])
            if result:
                meta = result[0].get("meta", {})
                price = meta.get("regularMarketPrice")
                if price:
                    return float(price)

            logger.warning(f"No price data for {ticker}")
            return None

        except Exception as e:
            logger.error(f"Failed to fetch {ticker}: {e}")
            return None

    def get_all_prices(
        self, crypto_tickers: list, stock_tickers: list
    ) -> Dict[str, float]:
        """Fetch all prices.

        Returns:
            Dict with keys like 'BTC', 'ETH', 'AAPL', etc.
        """
        prices = {}

        # Crypto first (Binance is fast and doesn't rate limit)
        crypto_prices = self.get_crypto_prices(crypto_tickers)
        prices.update(crypto_prices)

        # Then stocks (slower due to rate limit prevention)
        stock_prices = self.get_stock_prices(stock_tickers)
        prices.update(stock_prices)

        return prices
