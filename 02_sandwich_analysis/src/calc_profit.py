import json
import os
import sys
from typing import Optional

from web3 import Web3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import RPC_URL, FRONTRUN_TX, VICTIM_TX, BACKRUN_TX, ETH_PRICE_USD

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
  {"constant":true,"inputs":[],"name":"token1","outputs":[{"name":"","type":"address"}],"type":"function"}
]"""
)

ERC20_ABI = json.loads(
    """[
  {"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},
  {"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"}
]"""
)


def extract_swap(tx_hash: str) -> Optional[dict]:
    receipt = w3.eth.get_transaction_receipt(tx_hash)
    tx = w3.eth.get_transaction(tx_hash)

    for log in receipt["logs"]:
        if log["topics"] and log["topics"][0].hex() == SWAP_TOPIC:
            pair_addr = log["address"]
            pair = w3.eth.contract(address=pair_addr, abi=PAIR_ABI)
            decoded = pair.events.Swap().process_log(log)["args"]

            tok0_addr = pair.functions.token0().call()
            tok1_addr = pair.functions.token1().call()

            tok0 = w3.eth.contract(address=tok0_addr, abi=ERC20_ABI)
            tok1 = w3.eth.contract(address=tok1_addr, abi=ERC20_ABI)

            try:
                sym0, dec0 = (
                    tok0.functions.symbol().call(),
                    tok0.functions.decimals().call(),
                )
            except Exception:
                sym0, dec0 = "TK0", 18
            try:
                sym1, dec1 = (
                    tok1.functions.symbol().call(),
                    tok1.functions.decimals().call(),
                )
            except Exception:
                sym1, dec1 = "TK1", 18

            gas_cost_eth = tx["gasPrice"] * receipt["gasUsed"] / 1e18

            return {
                "tx_hash": tx_hash,
                "pair": pair_addr,
                "token0": sym0,
                "dec0": dec0,
                "addr0": tok0_addr,
                "token1": sym1,
                "dec1": dec1,
                "addr1": tok1_addr,
                "amount0In": decoded["amount0In"] / (10**dec0),
                "amount1In": decoded["amount1In"] / (10**dec1),
                "amount0Out": decoded["amount0Out"] / (10**dec0),
                "amount1Out": decoded["amount1Out"] / (10**dec1),
                "gas_price_gwei": round(tx["gasPrice"] / 1e9, 2),
                "gas_used": receipt["gasUsed"],
                "gas_cost_eth": round(gas_cost_eth, 6),
            }
    return None


def calc_sandwich_profit() -> None:
    print("\nSandwich attack profit calculation\n")

    print("Parsing frontrun tx...")
    front = extract_swap(FRONTRUN_TX)
    print("Parsing victim tx...")
    victim = extract_swap(VICTIM_TX)
    print("Parsing backrun tx...")
    back = extract_swap(BACKRUN_TX)

    if not all([front, victim, back]):
        print("Swap event parsing failed; check config and ABI.")
        return

    if front["amount0In"] > 0:
        f_spent_sym = front["token0"]
        f_spent = front["amount0In"]
        f_recv_sym = front["token1"]
        f_recv = front["amount1Out"]
        b_recv_sym = back["token0"]
        b_recv = back["amount0Out"]
    else:
        f_spent_sym = front["token1"]
        f_spent = front["amount1In"]
        f_recv_sym = front["token0"]
        f_recv = front["amount0Out"]
        b_recv_sym = back["token1"]
        b_recv = back["amount1Out"]

    total_gas_eth = front["gas_cost_eth"] + back["gas_cost_eth"]
    total_gas_usd = total_gas_eth * ETH_PRICE_USD

    gross_profit = b_recv - f_spent
    is_eth_base = f_spent_sym in ("WETH", "ETH")

    if is_eth_base:
        gross_profit_usd = gross_profit * ETH_PRICE_USD
        net_profit_eth = gross_profit - total_gas_eth
        net_profit_usd = net_profit_eth * ETH_PRICE_USD
    else:
        gross_profit_usd = None
        net_profit_eth = None
        net_profit_usd = None

    if victim["amount0In"] > 0:
        v_spent = victim["amount0In"]
        v_recv = victim["amount1Out"]
        v_sym_in = victim["token0"]
        v_sym_out = victim["token1"]
    else:
        v_spent = victim["amount1In"]
        v_recv = victim["amount0Out"]
        v_sym_in = victim["token1"]
        v_sym_out = victim["token0"]

    print(f"\n{'-' * 55}")
    print(f"  Frontrun : {f_spent:.4f} {f_spent_sym}  →  {f_recv:.4f} {f_recv_sym}")
    print(
        f"              gas: {front['gas_price_gwei']} gwei  |  cost: "
        f"{front['gas_cost_eth']} ETH"
    )
    print(f"\n  Victim   : {v_spent:.4f} {v_sym_in}  →  {v_recv:.4f} {v_sym_out}")
    print("              (executed at a worse price due to the attack)")
    print(f"\n  Backrun  : {f_recv:.4f} {f_recv_sym} sell  →  {b_recv:.4f} {b_recv_sym}")
    print(
        f"              gas: {back['gas_price_gwei']} gwei  |  cost: "
        f"{back['gas_cost_eth']} ETH"
    )
    print(f"\n{'-' * 55}")
    print("  Profit summary")
    print(f"{'-' * 55}")
    print(f"  Notional in : {f_spent:.4f} {f_spent_sym}")
    print(f"  Notional out: {b_recv:.4f} {b_recv_sym}")
    print(f"  Gross PnL   : {gross_profit:+.4f} {b_recv_sym}")

    if is_eth_base:
        print(f"  Gas cost    : {total_gas_eth:.6f} ETH  (≈ ${total_gas_usd:.2f})")
        print(
            f"  Net PnL     : {net_profit_eth:+.6f} ETH  (≈ ${net_profit_usd:.2f})"
        )
    else:
        print(f"  Gas cost    : {total_gas_eth:.6f} ETH")

    print(f"{'-' * 55}\n")


if __name__ == "__main__":
    calc_sandwich_profit()
