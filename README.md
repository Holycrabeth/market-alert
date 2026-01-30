# Market Alert Bot

A Telegram bot that monitors cryptocurrency and stock prices, alerting you when significant price movements occur.

## Features

- **Real-time Monitoring**: Checks prices every 5 minutes
- **Dual Market Coverage**: Monitors both crypto (via Binance) and stocks (via Yahoo Finance)
- **Smart Alerts**: Notifies when any asset moves 3%+ within 1 hour
- **Cooldown System**: Prevents alert spam (30-min cooldown per asset)
- **Interactive Commands**: Fetch current prices on demand via Telegram

## Monitored Assets

| Type | Assets |
|------|--------|
| **Crypto** | BTC, ETH, SOL, XRP, DOGE |
| **Stocks** | AAPL, NVDA, TSLA, MSFT, GOOGL |

## Telegram Commands

| Command | Description |
|---------|-------------|
| `/fetch` | Get current prices for all monitored assets |
| `/status` | Same as /fetch |
| `/help` | Show available commands |

## Installation

### Prerequisites

- Python 3.11+
- A Telegram bot token (from [@BotFather](https://t.me/botfather))
- Your Telegram chat ID

### Setup

1. Clone the repository:
```bash
git clone https://github.com/holycrab/market-alert.git
cd market-alert
```

2. Create virtual environment and install dependencies:
```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env with your Telegram credentials
```

4. Run the bot:
```bash
./venv/bin/python -m bot.main
```

### Running as a Service (systemd)

```bash
sudo cp market-alert.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable market-alert
sudo systemctl start market-alert
```

## Configuration

Edit `.env` to customize:

```env
# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Alert Settings
PRICE_CHANGE_THRESHOLD=3.0    # Percent change to trigger alert
LOOKBACK_MINUTES=60           # Time window for change detection
CHECK_INTERVAL_MINUTES=5      # How often to check prices
ALERT_COOLDOWN_MINUTES=30     # Minimum time between repeat alerts

# Assets (comma-separated)
CRYPTO_TICKERS=BTC,ETH,SOL,XRP,DOGE
STOCK_TICKERS=AAPL,NVDA,TSLA,MSFT,GOOGL
```

## Project Structure

```
market-alert/
├── bot/
│   ├── __init__.py
│   ├── main.py           # Main entry point and monitoring loop
│   ├── config.py         # Configuration management
│   ├── data_source.py    # Price fetching (Binance + Yahoo Finance)
│   ├── price_tracker.py  # Change detection and alerting logic
│   └── notifier.py       # Telegram notifications and commands
├── logs/                 # Daily log files
├── .env                  # Configuration (not in git)
├── .env.example          # Example configuration
├── requirements.txt      # Python dependencies
├── market-alert.service  # systemd service file
└── README.md
```

## Data Sources

| Source | Coverage | Rate Limits |
|--------|----------|-------------|
| **Binance API** | Crypto prices | No authentication required |
| **Yahoo Finance** | Stock prices | ~1 request/second recommended |

## Logs

Logs are stored in the `logs/` directory with daily rotation:
```bash
# View live logs
sudo journalctl -u market-alert -f

# View log file
tail -f logs/alert_$(date +%Y%m%d).log
```

## License

MIT
