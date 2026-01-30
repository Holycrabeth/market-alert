"""Configuration management."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)


@dataclass
class Config:
    """Bot configuration."""

    # Telegram
    telegram_token: str
    telegram_chat_id: str

    # Alert settings
    price_change_threshold: float = 3.0  # percent
    lookback_minutes: int = 60
    check_interval_minutes: int = 5
    alert_cooldown_minutes: int = 30

    # Assets
    crypto_tickers: List[str] = field(default_factory=list)
    stock_tickers: List[str] = field(default_factory=list)


def load_config() -> Config:
    """Load configuration from environment."""
    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not telegram_token or not telegram_chat_id:
        raise ValueError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID required")

    crypto_str = os.getenv("CRYPTO_TICKERS", "BTC,ETH,SOL,XRP,DOGE")
    stock_str = os.getenv("STOCK_TICKERS", "AAPL,NVDA,TSLA,MSFT,GOOGL")

    return Config(
        telegram_token=telegram_token,
        telegram_chat_id=telegram_chat_id,
        price_change_threshold=float(os.getenv("PRICE_CHANGE_THRESHOLD", "3.0")),
        lookback_minutes=int(os.getenv("LOOKBACK_MINUTES", "60")),
        check_interval_minutes=int(os.getenv("CHECK_INTERVAL_MINUTES", "5")),
        alert_cooldown_minutes=int(os.getenv("ALERT_COOLDOWN_MINUTES", "30")),
        crypto_tickers=[t.strip() for t in crypto_str.split(",") if t.strip()],
        stock_tickers=[t.strip() for t in stock_str.split(",") if t.strip()],
    )
