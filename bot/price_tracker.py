"""Price tracking and change detection."""

import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class PricePoint:
    """A single price observation."""

    price: float
    timestamp: datetime


@dataclass
class PriceAlert:
    """An alert to be sent."""

    ticker: str
    asset_type: str  # 'crypto' or 'stock'
    current_price: float
    old_price: float
    change_pct: float
    direction: str  # 'up' or 'down'
    timestamp: datetime


class PriceTracker:
    """Tracks prices and detects significant changes."""

    def __init__(
        self,
        lookback_minutes: int = 60,
        check_interval_minutes: int = 5,
        threshold_pct: float = 3.0,
        cooldown_minutes: int = 30,
    ):
        self.lookback_minutes = lookback_minutes
        self.check_interval_minutes = check_interval_minutes
        self.threshold_pct = threshold_pct
        self.cooldown_minutes = cooldown_minutes

        # Price history: ticker -> deque of PricePoints
        # Keep enough points for lookback period
        max_points = (lookback_minutes // check_interval_minutes) + 2
        self._history: Dict[str, deque] = {}
        self._max_points = max_points

        # Last alert time per ticker (for cooldown)
        self._last_alert: Dict[str, datetime] = {}

        # Asset type mapping
        self._asset_types: Dict[str, str] = {}

    def set_asset_types(self, crypto_tickers: List[str], stock_tickers: List[str]):
        """Set asset type for each ticker."""
        for t in crypto_tickers:
            self._asset_types[t] = "crypto"
        for t in stock_tickers:
            self._asset_types[t] = "stock"

    def update_prices(self, prices: Dict[str, float]) -> List[PriceAlert]:
        """Update prices and return any triggered alerts.

        Args:
            prices: Dict of ticker -> current price

        Returns:
            List of PriceAlert objects for significant changes
        """
        now = datetime.now()
        alerts = []

        for ticker, price in prices.items():
            # Initialize history if needed
            if ticker not in self._history:
                self._history[ticker] = deque(maxlen=self._max_points)

            # Add current price
            self._history[ticker].append(PricePoint(price=price, timestamp=now))

            # Check for significant change
            alert = self._check_change(ticker, price, now)
            if alert:
                alerts.append(alert)

        return alerts

    def _check_change(
        self, ticker: str, current_price: float, now: datetime
    ) -> Optional[PriceAlert]:
        """Check if price changed significantly from lookback period."""
        history = self._history.get(ticker)
        if not history or len(history) < 2:
            return None

        # Find price from ~lookback_minutes ago
        lookback_time = now - timedelta(minutes=self.lookback_minutes)
        old_point = None

        for point in history:
            if point.timestamp <= lookback_time:
                old_point = point
            else:
                break

        # If no old point, use oldest available
        if old_point is None:
            old_point = history[0]
            # But only if it's at least half the lookback period old
            min_age = timedelta(minutes=self.lookback_minutes / 2)
            if now - old_point.timestamp < min_age:
                return None

        # Calculate change
        old_price = old_point.price
        if old_price == 0:
            return None

        change_pct = ((current_price - old_price) / old_price) * 100

        # Check threshold
        if abs(change_pct) < self.threshold_pct:
            return None

        # Check cooldown
        if ticker in self._last_alert:
            cooldown_end = self._last_alert[ticker] + timedelta(
                minutes=self.cooldown_minutes
            )
            if now < cooldown_end:
                logger.debug(f"{ticker}: Alert on cooldown until {cooldown_end}")
                return None

        # Create alert
        self._last_alert[ticker] = now
        direction = "up" if change_pct > 0 else "down"

        return PriceAlert(
            ticker=ticker,
            asset_type=self._asset_types.get(ticker, "unknown"),
            current_price=current_price,
            old_price=old_price,
            change_pct=change_pct,
            direction=direction,
            timestamp=now,
        )

    def get_status(self) -> Dict[str, dict]:
        """Get current status of all tracked assets."""
        status = {}
        for ticker, history in self._history.items():
            if history:
                latest = history[-1]
                oldest = history[0]
                change = 0
                if oldest.price > 0:
                    change = ((latest.price - oldest.price) / oldest.price) * 100
                status[ticker] = {
                    "price": latest.price,
                    "change_1h": round(change, 2),
                    "data_points": len(history),
                }
        return status
