import csv
from typing import List, Tuple

from web3 import Web3

from config import RPC_URL, START_BLOCK, END_BLOCK
from uniswap_v2_client import get_weth_price_usd_at_block


def get_block_range(w3: Web3, step: int = 100) -> Tuple[int, int, int]:
    latest = w3.eth.block_number

    start = START_BLOCK if START_BLOCK is not None else max(latest - 10_000, 1)
    end = END_BLOCK if END_BLOCK is not None else latest

    if start > end:
        raise ValueError("START_BLOCK cannot be greater than END_BLOCK")

    return start, end, step


def scan_prices_to_csv(output_path: str = "prices.csv", step: int = 100) -> None:
    w3 = Web3(Web3.HTTPProvider(RPC_URL))

    start, end, step = get_block_range(w3, step)
    print(f"Scanning prices from block {start} to {end} (step={step})")

    rows: List[Tuple[int, float]] = []

    for block in range(start, end + 1, step):
        try:
            price = get_weth_price_usd_at_block(block)
            rows.append((block, price))
            print(f"Block {block}: price = {price:.2f} USDC")
        except Exception as e:
            print(f"[WARN] Failed to fetch price at block {block}: {e}")

    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["block", "weth_price_usdc"])
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows to {output_path}")


if __name__ == "__main__":
    scan_prices_to_csv()
