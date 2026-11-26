import asyncio
import json
import os
import random
import signal
import sys
import time

import requests
from dotenv import load_dotenv
from web3 import Web3

from utils.banner import show_banner

MY_PROJECT = "Gamatiles Bot"

RPC_URL = "https://sepolia-rpc.giwa.io"
TILE_ADDRESS = Web3.to_checksum_address("0x431da48ca09a1c890637614010e7d0b6efc0b45a")
LAUNCHPAD_ADDRESS = Web3.to_checksum_address("0x7abbc4bb4fb7aa2cea082697e87b828a691141cb")
SLIPPAGE_BPS = 1500
BUY_WAIT_MIN = 3
BUY_WAIT_MAX = 10

LAUNCHPAD_ABI = [
    {
        "name": "quoteBuy",
        "type": "function",
        "stateMutability": "view",
        "inputs": [
            {"name": "tile", "type": "address"},
            {"name": "ethIn", "type": "uint256"}
        ],
        "outputs": [
            {"name": "tokensOut", "type": "uint256"},
            {"name": "fee", "type": "uint256"}
        ]
    },
    {
        "name": "buy",
        "type": "function",
        "stateMutability": "payable",
        "inputs": [
            {"name": "tile", "type": "address"},
            {"name": "minTokensOut", "type": "uint256"}
        ],
        "outputs": []
    }
]

RESET = "\033[0m"
BOLD = "\033[1m"
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"


def log_green(msg):
    print(f"{GREEN}{BOLD}{msg}{RESET}", flush=True)


def log_yellow(msg):
    print(f"{YELLOW}{BOLD}{msg}{RESET}", flush=True)


def log_red(msg):
    print(f"{RED}{BOLD}{msg}{RESET}", flush=True)


def clean_text(value, fallback):
    text = str(value)
    for symbol in "[]|#!@$%^&*()-":
        text = text.replace(symbol, " ")
    text = " ".join(text.split())
    return text if text else fallback


def short_error(value, fallback):
    text = clean_text(value, fallback)
    for symbol in "{}'\"":
        text = text.replace(symbol, " ")
    words = text.split()
    return " ".join(words[:8])


def mask_proxy(proxy_url):
    try:
        value = proxy_url.split("://")[-1]
        after_at = value.split("@")[-1]
        host_part = after_at.split(":")[0]
        port_part = after_at.split(":")[1] if ":" in after_at else ""
        octets = host_part.split(".")
        if len(octets) == 4:
            masked_host = f"{octets[0]}*****{octets[3]}"
        elif len(host_part) > 4:
            masked_host = f"{host_part[:2]}*****{host_part[-2:]}"
        else:
            masked_host = "***"
        suffix = f":{port_part}" if port_part else ""
        return f"http://user:pass@{masked_host}{suffix}"
    except Exception:
        return "http://user:pass@***:***"


def format_duration(seconds):
    left = int(max(seconds, 0))
    days, rest = divmod(left, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, seconds = divmod(rest, 60)
    if days > 0:
        return f"{days:02d}:{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def plural(count, word):
    return word if int(count) == 1 else word + "s"


def load_proxies():
    if not os.path.exists("proxy.txt"):
        return []
    with open("proxy.txt", "r", encoding="utf-8") as handle:
        lines = [line.strip() for line in handle if line.strip()]
    return lines


def load_private_keys():
    load_dotenv(".env")
    keys = []
    index = 1
    while True:
        value = os.getenv(f"PRIVATEKEY_{index}")
        if value is None:
            break
        value = value.strip()
        if value:
            keys.append(value)
        index += 1
    return keys


def make_web3(proxy_url):
    if proxy_url:
        session = requests.Session()
        session.proxies = {"http": proxy_url, "https": proxy_url}
        return Web3(Web3.HTTPProvider(RPC_URL, session=session))
    return Web3(Web3.HTTPProvider(RPC_URL))


def quote_buy(contract, amount_wei):
    tokens_out, fee = contract.functions.quoteBuy(TILE_ADDRESS, amount_wei).call()
    return tokens_out, fee


def send_buy(w3, account, amount_wei, min_tokens_out):
    contract = w3.eth.contract(address=LAUNCHPAD_ADDRESS, abi=LAUNCHPAD_ABI)
    sender = account.address
    nonce = w3.eth.get_transaction_count(sender)
    gas_price = w3.eth.gas_price
    gas_limit = w3.eth.estimate_gas({
        "from": sender,
        "to": LAUNCHPAD_ADDRESS,
        "value": amount_wei,
        "data": contract.encode_abi("buy", [TILE_ADDRESS, min_tokens_out]),
        "nonce": nonce
    }) + 60000
    tx = {
        "from": sender,
        "to": LAUNCHPAD_ADDRESS,
        "value": amount_wei,
        "data": contract.encode_abi("buy", [TILE_ADDRESS, min_tokens_out]),
        "nonce": nonce,
        "gas": gas_limit,
        "gasPrice": gas_price,
        "chainId": w3.eth.chain_id
    }
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)
    return tx_hash.hex(), receipt.status


async def countdown(seconds):
    left = int(max(seconds, 0))
    if left < 1:
        return
    try:
        while left > 0:
            print(f"\r{YELLOW}{BOLD}Next cycle starts in {format_duration(left)}{RESET}", end="", flush=True)
            await asyncio.sleep(1)
            left -= 1
    finally:
        print(f"\r{' ' * 70}\r", end="", flush=True)


def run_account(private_key, proxy_url, index):
    try:
        w3 = make_web3(proxy_url)
        account = w3.eth.account.from_key(private_key)
    except Exception:
        log_red(f"Wallet {index} carries an invalid private key format")
        return 0
    if proxy_url:
        log_yellow(f"Using proxy {mask_proxy(proxy_url)}")
    address = account.address
    try:
        balance = w3.eth.get_balance(address)
    except Exception as error:
        log_red(f"Wallet {index} rpc failed with {short_error(error, 'the node refused the request')}")
        return 0
    log_green(f"Wallet {index} {address} holds {Web3.from_wei(balance, 'ether'):.6f} ETH")
    if balance == 0:
        log_yellow(f"Wallet {index} has empty balance so it is skipped")
        return 0
    with open("config.json", "r", encoding="utf-8") as handle:
        config = json.load(handle)
    buy_settings = config["buy"]
    min_amount = Web3.to_wei(buy_settings["min_amount_eth"], "ether")
    max_amount = Web3.to_wei(buy_settings["max_amount_eth"], "ether")
    buy_count = random.randint(int(buy_settings["min_buys"]), int(buy_settings["max_buys"]))
    contract = w3.eth.contract(address=LAUNCHPAD_ADDRESS, abi=LAUNCHPAD_ABI)
    success = 0
    for order in range(1, buy_count + 1):
        amount_wei = random.randint(min_amount, max_amount)
        amount_eth = Web3.from_wei(amount_wei, "ether")
        if amount_wei > balance:
            log_yellow(f"Wallet {index} stops early because balance is spent")
            break
        try:
            tokens_out, fee = quote_buy(contract, amount_wei)
        except Exception as error:
            log_red(f"Wallet {index} quote failed with {short_error(error, 'the curve rejected the request')}")
            break
        min_tokens_out = tokens_out * (10000 - SLIPPAGE_BPS) // 10000
        try:
            tx_hash, status = send_buy(w3, account, amount_wei, min_tokens_out)
        except Exception as error:
            log_red(f"Wallet {index} buy {order} failed with {short_error(error, 'the transaction was rejected')}")
            break
        if status == 1:
            balance -= amount_wei
            success += 1
            log_green(f"Wallet {index} buy {order} of {buy_count} sent {amount_eth:.6f} ETH confirmed on chain")
        else:
            log_red(f"Wallet {index} buy {order} of {buy_count} sent {amount_eth:.6f} ETH reverted on chain")
            break
        if order < buy_count:
            time.sleep(random.randint(BUY_WAIT_MIN, BUY_WAIT_MAX))
    return success


def signal_handler(sig, frame):
    print(f"\r\033[K", end="", flush=True)
    log_red("Script stopped by user")
    sys.exit(0)


async def main():
    sys.stdout.reconfigure(line_buffering=True)
    signal.signal(signal.SIGINT, signal_handler)
    show_banner(MY_PROJECT)
    private_keys = load_private_keys()
    if not private_keys:
        log_red("File .env is empty and holds no PRIVATEKEY string")
        return
    log_yellow(f"Loaded {len(private_keys)} {plural(len(private_keys), 'wallet')} ready to process")
    proxies = load_proxies()
    accounts = [
        (key, proxies[i % len(proxies)] if proxies else None)
        for i, key in enumerate(private_keys)
    ]
    with open("config.json", "r", encoding="utf-8") as handle:
        config = json.load(handle)
    sleep_seconds = int(config["settings"]["sleep_seconds"])
    cycle = 0
    while True:
        cycle += 1
        log_yellow(f"Starting automation cycle number {cycle}")
        total = 0
        for i, (key, proxy_url) in enumerate(accounts, 1):
            if i > 1:
                print(flush=True)
            try:
                total += run_account(key, proxy_url, i)
            except Exception as error:
                log_red(f"Wallet {i} run failed with {short_error(error, 'an unexpected error occurred')}")
        log_green(f"Cycle finished with {total} {plural(total, 'buy')} confirmed across every wallet")
        await countdown(sleep_seconds)
        show_banner(MY_PROJECT)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\r\033[K", end="", flush=True)
        log_red("Script stopped by user")
