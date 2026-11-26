<div align="center">

<img width="100%" alt="header" src="https://capsule-render.vercel.app/api?type=waving&height=210&text=Gamatiles%20Bot&fontAlign=50&fontAlignY=36&fontSize=56&desc=Auto%20Buy%20TILE%20Token%20on%20Gamatiles%20Sepolia%20Testnet&descAlign=50&descAlignY=58"/>

<img alt="typing" src="https://readme-typing-svg.demolab.com?font=Inter&size=18&duration=3000&pause=650&center=true&vCenter=true&width=900&lines=Multi-Wallet+%7C+Private+Key+Signing;Random+Buy+Amount+%7C+Random+Buy+Count;Slippage+Protection+%7C+Quote+Before+Buy;On-Chain+Confirmation+%7C+Proxy+Support"/>

<p>
  <img alt="python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white"/>
  <img alt="network" src="https://img.shields.io/badge/Network-Sepolia%20Testnet-111111"/>
  <img alt="multi-wallet" src="https://img.shields.io/badge/Multi--Wallet-Supported-111111"/>
  <img alt="proxy" src="https://img.shields.io/badge/Proxy-Supported-111111"/>
  <img alt="author" src="https://img.shields.io/badge/by-Yuurisandesu-111111"/>
</p>

<p>
  <b>Gamatiles Bot</b> is a multi-wallet on-chain automation client for the Gamatiles Sepolia Testnet.<br/>
  It reads private keys from <code>.env</code>, connects each wallet to the Sepolia RPC, quotes the TILE token price from the launchpad contract, and executes a randomised number of buy transactions per cycle with a randomised ETH amount and slippage protection, logging every on-chain confirmation, then sleeps until the next cycle.<br/>
  Built and distributed by <b>Yuurisandesu</b>.
</p>

</div>

---

## Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Bot](#running-the-bot)
- [Features](#features)
- [File Structure](#file-structure)
- [Disclaimer](#disclaimer)

---

## Requirements

- Python 3.12+
- pip
- Git

---

## Installation

### Install Python

**Windows:**

1. Download the installer from https://www.python.org/downloads/ and run it
2. On the first screen tick **Add python.exe to PATH**, then continue with the default options
3. Open Command Prompt and verify:

```cmd
python --version
```

**Linux (Ubuntu / Debian):**

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-pip
python3 --version
```

**macOS:**

```bash
brew install python
python3 --version
```

> If you do not have Homebrew, install it first from https://brew.sh

**Termux (Android):**

```bash
pkg update && pkg upgrade -y
pkg install python git -y
python --version
```

---

### Clone and Install

**Clone the repository:**

```bash
git clone https://github.com/Yuurisan-N1/Gamatiles-Bot.git
cd Gamatiles-Bot
```

**Install dependencies:**

```bash
pip install web3 python-dotenv yuurisan
```

---

## Configuration

### 1. Private Keys (.env)

Copy the example env file and fill in your wallet private keys:

```bash
cp .env.example .env
```

Add one key per numbered variable. Any number of wallets is supported:

```env
PRIVATEKEY_1=0xyourprivatekeyhere
PRIVATEKEY_2=0xanotherprivatekeyhere
```

Keep this file private and never share it. Each key must start with `0x`.

### 2. Proxy (proxy.txt)

Create `proxy.txt` and fill it with proxies, one per line (optional, leave empty to connect directly):

```
http://user:pass@host:port
socks5://user:pass@host:port
```

Proxies are paired to wallets by index in round-robin order. Proxy credentials are masked in the log.

### 3. Bot Settings (config.json)

```json
{
  "settings": {
    "sleep_seconds": 3600
  },
  "buy": {
    "min_amount_eth": 0.001,
    "max_amount_eth": 0.005,
    "min_buys": 1,
    "max_buys": 3
  }
}
```

| Key | Description |
|---|---|
| `sleep_seconds` | Seconds the bot waits between cycles |
| `min_amount_eth` | Minimum ETH amount per single buy transaction |
| `max_amount_eth` | Maximum ETH amount per single buy transaction |
| `min_buys` | Minimum number of buy transactions per wallet per cycle |
| `max_buys` | Maximum number of buy transactions per wallet per cycle |

---

## Running the Bot

**Linux / macOS:**

```bash
python3 bot.py
```

**Windows:**

```cmd
python bot.py
```

**Termux (Android):**

```bash
python bot.py
```

Press `Ctrl+C` once to stop the bot cleanly.

**Run in background with screen (Linux / macOS / Termux):**

```bash
screen -S gamatiles
python bot.py
```

Detach with `Ctrl+A` then `D`. Reattach anytime:

```bash
screen -r gamatiles
```

---

## Features

### Multi-Wallet
All private keys in `.env` are loaded at startup. Every wallet is processed in turn within each cycle. Each wallet uses its own proxy slot from `proxy.txt`.

### Balance Check
Before any transaction the wallet's Sepolia ETH balance is read and logged. A wallet with zero balance is skipped for that cycle.

### Quote Before Buy
Before each buy the bot calls `quoteBuy` on the launchpad contract to get the expected token output for the chosen ETH amount. A slippage tolerance of 15% is applied to the quoted output to set the minimum accepted tokens, protecting the transaction from price movement between the quote and the execution.

### Randomised Buy Amount and Count
The number of buy transactions per wallet per cycle is a random integer between `min_buys` and `max_buys`. The ETH amount for each buy is a random value between `min_amount_eth` and `max_amount_eth`. This spreads activity across different sizes and quantities each cycle.

### On-Chain Confirmation
Each buy transaction is signed locally with the private key, submitted to the Sepolia RPC, and waited on until the receipt confirms. A transaction that is confirmed on chain is logged in green with the ETH amount and the transaction hash. A reverted transaction is logged in red and the cycle stops for that wallet.

### Proxy Support
Proxies are loaded from `proxy.txt` and assigned to wallets by position in round-robin order. The proxy is used for both the RPC connection and any API requests. Running without proxies is fully supported.

### Auto Countdown
After all wallets complete a cycle the bot shows a live `HH:MM:SS` countdown until the next cycle starts.

---

## File Structure

```text
Gamatiles-Bot/
├── utils/
│   ├── __init__.py                      # Package marker
│   └── banner.py                        # Banner and terminal title via yuurisan
├── bot.py                               # Main bot: wallet loop, quote, buy, cycle
├── config.json                          # Sleep duration and buy range settings
├── .env.example                         # Private key template
├── requirements.txt                     # Python dependencies
├── proxy.txt                            # RPC connection proxy
├── LICENSE                              # License file
└── README.md                            # This file
```

---

## Disclaimer

This tool is built for educational and technical exploration purposes. Use it wisely and at your own responsibility.

---

<div align="center">
<img width="100%" alt="footer" src="https://capsule-render.vercel.app/api?type=waving&height=120&section=footer"/>
</div>