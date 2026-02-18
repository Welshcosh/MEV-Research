import json
import os
import platform
import sys
from typing import Optional, Tuple

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from web3 import Web3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import (
    RPC_URL,
    TARGET_BLOCK,
    BACKRUN_BLOCK,
    FRONTRUN_TX,
    VICTIM_TX,
    BACKRUN_TX,
)


def set_default_font() -> None:
    system = platform.system()
    if system == "Darwin":
        plt.rcParams["font.family"] = "AppleGothic"
    elif system == "Windows":
        plt.rcParams["font.family"] = "Malgun Gothic"
    else:
        plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False


set_default_font()

w3 = Web3(Web3.HTTPProvider(RPC_URL))
SWAP_TOPIC = w3.keccak(
    text="Swap(address,uint256,uint256,uint256,uint256,address)"
).hex()

PAIR_ABI = json.loads(
    """[
  {"anonymous":false,"inputs":[
    {"indexed":true,"name":"sender","type":"address"},
    {"indexed":false,"name":"amount0In","type":"uint256"},
    {"indexed":false,"name":"amount1In","type":"uint256"},
    {"indexed":false,"name":"amount0Out","type":"uint256"},
    {"indexed":false,"name":"amount1Out","type":"uint256"},
    {"indexed":true,"name":"to","type":"address"}
  ],"name":"Swap","type":"event"},
  {"constant":true,"inputs":[],"name":"token0","outputs":[{"name":"","type":"address"}],"type":"function"},
  {"constant":true,"inputs":[],"name":"token1","outputs":[{"name":"","type":"address"}],"type":"function"},
  {"constant":true,"inputs":[],"name":"getReserves","outputs":[
    {"name":"_reserve0","type":"uint112"},
    {"name":"_reserve1","type":"uint112"},
    {"name":"_blockTimestampLast","type":"uint32"}
  ],"type":"function"}
]"""
)


def get_pool_price_before_after(
    tx_hash: str,
) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    """Return pool price before/after a tx based on reserves (best effort)."""

    receipt = w3.eth.get_transaction_receipt(tx_hash)
    block_n = receipt["blockNumber"]
    _tx_idx = w3.eth.get_transaction(tx_hash)["transactionIndex"]

    for log in receipt["logs"]:
        if log["topics"] and log["topics"][0].hex() == SWAP_TOPIC:
            pair_addr = log["address"]
            pair = w3.eth.contract(address=pair_addr, abi=PAIR_ABI)
            try:
                r_before = pair.functions.getReserves().call(
                    block_identifier=block_n - 1
                )
                r_after = pair.functions.getReserves().call(
                    block_identifier=block_n
                )
                price_before = r_before[0] / r_before[1] if r_before[1] > 0 else None
                price_after = r_after[0] / r_after[1] if r_after[1] > 0 else None
                return price_before, price_after, pair_addr
            except Exception:
                return None, None, pair_addr
    return None, None, None


def make_price_chart(front_info, victim_info, back_info) -> None:
    labels = [
        "Before\nFrontrun",
        "After Frontrun\n(Victim fills here)",
        "After\nBackrun",
    ]
    prices = [front_info[0], front_info[1], back_info[1]]
    colors = ["#4CAF50", "#F44336", "#2196F3"]

    prices_clean = [p if p else 0 for p in prices]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle(
        "Sandwich Attack — Block #11,908,528\n(ETH/FARM pair)",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )

    ax1 = axes[0]
    bars = ax1.bar(labels, prices_clean, color=colors, alpha=0.85, edgecolor="black", linewidth=0.8)
    ax1.set_title("Pool price change (reserve0 / reserve1)", fontsize=11)
    ax1.set_ylabel("Price ratio")
    for bar, val in zip(bars, prices_clean):
        if val > 0:
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() * 1.01,
                f"{val:.4f}",
                ha="center",
                va="bottom",
                fontsize=9,
            )
    if max(prices_clean) > 0:
        ax1.set_ylim(0, max(prices_clean) * 1.15)

    ax2 = axes[1]
    ax2.set_xlim(-0.5, 2.5)
    ax2.set_ylim(0, 4)
    ax2.axis("off")
    ax2.set_title("Transaction order in block", fontsize=11)

    events = [
        (
            0.5,
            3.2,
            "FRONTRUN (attacker)",
            "Block #11,908,528\nTX Index: 2\nGas: 3,355 gwei\n220 ETH -> FARM",
            "#FFCCCC",
        ),
        (
            0.5,
            2.0,
            "VICTIM",
            "Block #11,908,528\nTX Index: 62\nGas: lower gwei\n153 ETH -> FARM",
            "#FFF3CC",
        ),
        (
            0.5,
            0.8,
            "BACKRUN (attacker)",
            "Block #11,908,530\nTX Index: -\nGas: lower gwei\nFARM -> ETH (profit)",
            "#CCFFCC",
        ),
    ]

    for x, y, title, detail, color in events:
        ax2.add_patch(
            mpatches.FancyBboxPatch(
                (x - 0.45, y - 0.45),
                1.9,
                0.8,
                boxstyle="round,pad=0.05",
                facecolor=color,
                edgecolor="gray",
                linewidth=1,
            )
        )
        ax2.text(x - 0.3, y + 0.2, title, fontsize=9, fontweight="bold")
        ax2.text(
            x - 0.3,
            y - 0.3,
            detail,
            fontsize=7.5,
            family="monospace",
            verticalalignment="top",
        )

    for ya, yb in [(3.2, 2.05), (2.0, 0.85)]:
        ax2.annotate(
            "",
            xy=(1.0, yb + 0.45),
            xytext=(1.0, ya - 0.45),
            arrowprops=dict(arrowstyle="->", color="gray", lw=1.5),
        )

    plt.tight_layout()
    out_path = os.path.join(os.path.dirname(__file__), "..", "sandwich_analysis.png")
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"Saved: {out_path}")
    plt.show()


def main() -> None:
    print("Fetching pool price data (archive node required)...")
    try:
        front_info = get_pool_price_before_after(FRONTRUN_TX)
        victim_info = get_pool_price_before_after(VICTIM_TX)
        back_info = get_pool_price_before_after(BACKRUN_TX)
        print("Price data fetch succeeded")
        make_price_chart(front_info, victim_info, back_info)
    except Exception as e:
        print(f"Archive node not available: {e}")
        print("Falling back to timeline-only visualization\n")
        make_price_chart((None, None, None), (None, None, None), (None, None, None))


if __name__ == "__main__":
    main()
