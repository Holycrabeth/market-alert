# Market Alert Bot - Development Guide

## Quick Reference

| Item | Value |
|------|-------|
| **Service** | `market-alert.service` |
| **Telegram Bot** | @Market_abrupt_change_boy_bot |
| **Data Sources** | Binance (crypto), Yahoo Finance (stocks) |
| **Check Interval** | 5 minutes |
| **Alert Threshold** | 3% in 1 hour |

## Commands

```bash
# Service management
sudo systemctl start market-alert
sudo systemctl stop market-alert
sudo systemctl restart market-alert
sudo systemctl status market-alert

# View logs
sudo journalctl -u market-alert -f
tail -f logs/alert_$(date +%Y%m%d).log
```

## Key Files

| File | Purpose |
|------|---------|
| `bot/main.py` | Entry point, monitoring loop |
| `bot/config.py` | Loads settings from .env |
| `bot/data_source.py` | Fetches prices from APIs |
| `bot/price_tracker.py` | Detects price changes, manages alerts |
| `bot/notifier.py` | Telegram notifications + /fetch command |
| `.env` | Configuration (not in git) |

## Configuration

Edit `.env` then restart:
```bash
sudo systemctl restart market-alert
```

### Add/Remove Tickers

```env
CRYPTO_TICKERS=BTC,ETH,SOL,XRP,DOGE
STOCK_TICKERS=AAPL,NVDA,TSLA,MSFT,GOOGL
```

### Adjust Sensitivity

```env
PRICE_CHANGE_THRESHOLD=3.0   # Lower = more alerts
CHECK_INTERVAL_MINUTES=5     # Lower = faster detection
ALERT_COOLDOWN_MINUTES=30    # Lower = more repeat alerts
```

## Architecture

```
User sends /fetch
       ↓
TelegramNotifier._handle_fetch()
       ↓
MarketAlertBot._fetch_prices_for_command()
       ↓
DataSource.get_all_prices()
  ├── Binance API (crypto)
  └── Yahoo Finance (stocks)
       ↓
PriceTracker.update_prices() → returns alerts if threshold exceeded
       ↓
Format and send response
```

## Known Issues & Watchouts

1. **Yahoo Finance Rate Limits**: The bot adds 1-second delays between stock requests. If you add many stocks, fetching will be slow.

2. **Stock Market Hours**: Stock prices only update during market hours (9:30 AM - 4:00 PM ET). Outside hours, you'll see the last closing price.

3. **Crypto Never Sleeps**: Crypto prices update 24/7, so you may get alerts at any time.

4. **First Hour**: After restart, the bot needs ~1 hour to build price history before it can detect 1-hour changes accurately.

## Adding New Features

### Add a new Telegram command

1. Edit `bot/notifier.py`
2. Add handler in `start_command_handler()`:
   ```python
   self._app.add_handler(CommandHandler("mycommand", self._handle_mycommand))
   ```
3. Implement the handler method

### Add a new data source

1. Edit `bot/data_source.py`
2. Add a new fetch method (e.g., `get_forex_prices()`)
3. Update `get_all_prices()` to include it
4. Update `bot/config.py` to add new ticker list

## Credentials

- **Telegram Bot Token**: In `.env` as `TELEGRAM_BOT_TOKEN`
- **Chat ID**: In `.env` as `TELEGRAM_CHAT_ID`
- No API keys needed for price data (Binance and Yahoo are public)

---

*Last updated: 2026-01-30*
