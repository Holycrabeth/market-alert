"""Telegram notifications with command handling."""

import logging
from typing import List, Callable, Optional
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.error import TelegramError

from .price_tracker import PriceAlert

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Sends alerts and handles commands via Telegram."""

    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = chat_id
        self.bot = Bot(token=token)
        self._app: Optional[Application] = None
        self._fetch_callback: Optional[Callable] = None

    def set_fetch_callback(self, callback: Callable):
        """Set callback for /fetch command."""
        self._fetch_callback = callback

    async def start_command_handler(self):
        """Start the Telegram command handler."""
        self._app = Application.builder().token(self.token).build()

        # Add command handlers
        self._app.add_handler(CommandHandler("fetch", self._handle_fetch))
        self._app.add_handler(CommandHandler("status", self._handle_fetch))
        self._app.add_handler(CommandHandler("start", self._handle_start))
        self._app.add_handler(CommandHandler("help", self._handle_help))

        # Start polling in background
        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling(drop_pending_updates=True)
        logger.info("Telegram command handler started")

    async def stop_command_handler(self):
        """Stop the Telegram command handler."""
        if self._app:
            try:
                await self._app.updater.stop()
                await self._app.stop()
                await self._app.shutdown()
            except Exception as e:
                logger.error(f"Error stopping Telegram app: {e}")

    async def _handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        await update.message.reply_text(
            "\U0001F4C8 <b>Market Alert Bot</b>\n\n"
            "Commands:\n"
            "/fetch - Get current prices\n"
            "/status - Same as /fetch\n"
            "/help - Show this message\n\n"
            "I'll alert you when any asset moves 3%+ in 1 hour.",
            parse_mode="HTML",
        )

    async def _handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        await self._handle_start(update, context)

    async def _handle_fetch(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /fetch command."""
        if self._fetch_callback:
            await update.message.reply_text("\U0001F504 Fetching prices...")
            try:
                prices, status = await self._fetch_callback()
                message = self._format_prices(prices, status)
                await update.message.reply_text(message, parse_mode="HTML")
            except Exception as e:
                logger.error(f"Fetch error: {e}")
                await update.message.reply_text(f"Error fetching prices: {e}")
        else:
            await update.message.reply_text("Fetch not available yet.")

    def _format_prices(self, prices: dict, status: dict) -> str:
        """Format prices for display."""
        lines = ["\U0001F4CA <b>Current Prices</b>\n"]

        # Crypto section
        crypto_tickers = ["BTC", "ETH", "SOL", "XRP", "DOGE"]
        lines.append("\n<b>\U0001F4B0 Crypto</b>")
        for ticker in crypto_tickers:
            if ticker in prices:
                price = prices[ticker]
                change = status.get(ticker, {}).get("change_1h", 0)
                emoji = "\U0001F7E2" if change >= 0 else "\U0001F534"
                if price >= 1000:
                    price_str = f"${price:,.0f}"
                elif price >= 1:
                    price_str = f"${price:,.2f}"
                else:
                    price_str = f"${price:.4f}"
                change_str = f"({change:+.2f}%)" if change != 0 else ""
                lines.append(f"  {emoji} {ticker}: {price_str} {change_str}")

        # Stocks section
        stock_tickers = ["AAPL", "NVDA", "TSLA", "MSFT", "GOOGL"]
        lines.append("\n<b>\U0001F3E2 Stocks</b>")
        for ticker in stock_tickers:
            if ticker in prices:
                price = prices[ticker]
                change = status.get(ticker, {}).get("change_1h", 0)
                emoji = "\U0001F7E2" if change >= 0 else "\U0001F534"
                price_str = f"${price:,.2f}"
                change_str = f"({change:+.2f}%)" if change != 0 else ""
                lines.append(f"  {emoji} {ticker}: {price_str} {change_str}")

        return "\n".join(lines)

    async def send_alert(self, alert: PriceAlert) -> bool:
        """Send a price alert."""
        emoji = "\U0001F4C8" if alert.direction == "up" else "\U0001F4C9"
        asset_emoji = "\U0001F4B0" if alert.asset_type == "crypto" else "\U0001F3E2"

        if alert.current_price >= 1000:
            price_fmt = f"${alert.current_price:,.0f}"
            old_price_fmt = f"${alert.old_price:,.0f}"
        elif alert.current_price >= 1:
            price_fmt = f"${alert.current_price:,.2f}"
            old_price_fmt = f"${alert.old_price:,.2f}"
        else:
            price_fmt = f"${alert.current_price:.4f}"
            old_price_fmt = f"${alert.old_price:.4f}"

        message = (
            f"{emoji} <b>{alert.ticker}</b> {asset_emoji}\n\n"
            f"Price: <b>{price_fmt}</b>\n"
            f"Change: <b>{alert.change_pct:+.2f}%</b> in 1h\n"
            f"From: {old_price_fmt}\n\n"
            f"<i>{alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</i>"
        )

        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode="HTML",
            )
            logger.info(f"Alert sent: {alert.ticker} {alert.change_pct:+.2f}%")
            return True
        except TelegramError as e:
            logger.error(f"Failed to send alert: {e}")
            return False

    async def send_alerts(self, alerts: List[PriceAlert]) -> int:
        """Send multiple alerts."""
        import asyncio
        sent = 0
        for alert in alerts:
            if await self.send_alert(alert):
                sent += 1
            await asyncio.sleep(0.5)
        return sent

    async def send_startup_message(self, crypto: List[str], stocks: List[str]) -> bool:
        """Send startup notification."""
        message = (
            "\U0001F514 <b>Market Alert Bot Started</b>\n\n"
            f"Monitoring:\n"
            f"\U0001F4B0 Crypto: {', '.join(crypto)}\n"
            f"\U0001F3E2 Stocks: {', '.join(stocks)}\n\n"
            f"Alert threshold: 3% in 1 hour\n"
            f"Check interval: 5 minutes\n\n"
            f"Commands: /fetch /help"
        )

        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode="HTML",
            )
            return True
        except TelegramError as e:
            logger.error(f"Failed to send startup message: {e}")
            return False
