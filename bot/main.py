"""Market Alert Bot - Main entry point."""

import asyncio
import logging
import signal
import sys
from datetime import datetime
from pathlib import Path

from .config import load_config
from .data_source import DataSource
from .price_tracker import PriceTracker
from .notifier import TelegramNotifier

# Setup logging
log_dir = Path(__file__).parent.parent / "logs"
log_dir.mkdir(exist_ok=True)
log_file = log_dir / f"alert_{datetime.now().strftime('%Y%m%d')}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


class MarketAlertBot:
    """Main bot class."""

    def __init__(self):
        self.config = load_config()
        self.data_source = DataSource()
        self.tracker = PriceTracker(
            lookback_minutes=self.config.lookback_minutes,
            check_interval_minutes=self.config.check_interval_minutes,
            threshold_pct=self.config.price_change_threshold,
            cooldown_minutes=self.config.alert_cooldown_minutes,
        )
        self.tracker.set_asset_types(
            self.config.crypto_tickers,
            self.config.stock_tickers,
        )
        self.notifier = TelegramNotifier(
            token=self.config.telegram_token,
            chat_id=self.config.telegram_chat_id,
        )
        self._running = False
        self._last_prices = {}

    async def start(self):
        """Start the bot."""
        logger.info("=" * 50)
        logger.info("Market Alert Bot starting")
        logger.info(f"Crypto: {self.config.crypto_tickers}")
        logger.info(f"Stocks: {self.config.stock_tickers}")
        logger.info(f"Threshold: {self.config.price_change_threshold}%")
        logger.info(f"Lookback: {self.config.lookback_minutes} min")
        logger.info(f"Check interval: {self.config.check_interval_minutes} min")
        logger.info("=" * 50)

        # Set up fetch callback for /fetch command
        self.notifier.set_fetch_callback(self._fetch_prices_for_command)

        # Start Telegram command handler
        await self.notifier.start_command_handler()

        # Send startup message
        await self.notifier.send_startup_message(
            self.config.crypto_tickers,
            self.config.stock_tickers,
        )

        self._running = True
        await self._run_loop()

    async def stop(self):
        """Stop the bot."""
        logger.info("Stopping bot...")
        self._running = False
        await self.notifier.stop_command_handler()

    async def _fetch_prices_for_command(self):
        """Fetch prices for /fetch command."""
        prices = self.data_source.get_all_prices(
            self.config.crypto_tickers,
            self.config.stock_tickers,
        )
        self._last_prices = prices

        # Update tracker to get accurate 1h change
        self.tracker.update_prices(prices)
        status = self.tracker.get_status()

        return prices, status

    async def _run_loop(self):
        """Main monitoring loop."""
        interval_seconds = self.config.check_interval_minutes * 60

        while self._running:
            try:
                await self._check_prices()
            except Exception as e:
                logger.error(f"Error in price check: {e}", exc_info=True)

            # Wait for next check
            await asyncio.sleep(interval_seconds)

    async def _check_prices(self):
        """Fetch prices and check for alerts."""
        logger.info("Fetching prices...")

        # Fetch all prices
        prices = self.data_source.get_all_prices(
            self.config.crypto_tickers,
            self.config.stock_tickers,
        )

        if not prices:
            logger.warning("No prices fetched")
            return

        self._last_prices = prices

        # Log current prices
        for ticker, price in prices.items():
            logger.debug(f"{ticker}: ${price:,.2f}")

        # Update tracker and get alerts
        alerts = self.tracker.update_prices(prices)

        if alerts:
            logger.info(f"Triggered {len(alerts)} alert(s)")
            await self.notifier.send_alerts(alerts)
        else:
            logger.info(f"No alerts - {len(prices)} assets checked")

        # Log status
        status = self.tracker.get_status()
        for ticker, data in status.items():
            change = data.get("change_1h", 0)
            if abs(change) >= 1:  # Log notable changes
                logger.info(f"{ticker}: ${data['price']:,.2f} ({change:+.2f}%)")


async def main():
    """Entry point."""
    bot = MarketAlertBot()

    # Handle shutdown signals
    loop = asyncio.get_event_loop()

    def shutdown_handler():
        asyncio.create_task(bot.stop())

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, shutdown_handler)

    try:
        await bot.start()
    except KeyboardInterrupt:
        await bot.stop()


if __name__ == "__main__":
    asyncio.run(main())
