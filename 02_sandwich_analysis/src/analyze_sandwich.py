import json

from web3 import Web3

from config import (
    RPC_URL,
    TARGET_BLOCK,
    FRONTRUN_TX,
    VICTIM_TX,
    BACKRUN_TX,
    BACKRUN_BLOCK,
)

w3 = Web3(Web3.HTTPProvider(RPC_URL))
assert w3.is_connected(), "RPC connection failed — check RPC_URL in config.py"
print(f"Connected | latest block: {w3.eth.block_number:,}")

PAIR_ABI = json.loads(
    """[
  {
    "anonymous": false,
    "inputs": [
      {"indexed": true,  "name": "sender",     "type": "address"},
      {"indexed": false, "name": "amount0In",  "type": "uint256"},
      {"indexed": false, "name": "amount1In",  "type": "uint256"},
      {"indexed": false, "name": "amount0Out", "type": "uint256"},
      {"indexed": false, "name": "amount1Out", "type": "uint256"},
      {"indexed": true,  "name": "to",         "type": "address"}
    ],
    "name": "Swap",
    "type": "event"
  },
  {
    "constant": true,
    "inputs": [],
    "name": "token0",
    "outputs": [{"name": "", "type": "address"}],
    "type": "function"
  },
  {
    "constant": true,
    "inputs": [],
    "name": "token1",
    "outputs": [{"name": "", "type": "address"}],
    "type": "function"
  },
  {
    "constant": true,
    "inputs": [],
    "name": "getReserves",
    "outputs": [
      {"name": "_reserve0", "type": "uint112"},
      {"name": "_reserve1", "type": "uint112"},
      {"name": "_blockTimestampLast", "type": "uint32"}
    ],
    "type": "function"
  }
]"""
)

ERC20_ABI = json.loads(
    """[
  {"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},
  {"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"}
]"""
)

SWAP_TOPIC = w3.keccak(
    text="Swap(address,uint256,uint256,uint256,uint256,address)"
).hex()


def get_tx_info(tx_hash: str) -> dict:
    tx = w3.eth.get_transaction(tx_hash)
    receipt = w3.eth.get_transaction_receipt(tx_hash)
    return {
        "hash": tx_hash,
        "block": tx["blockNumber"],
        "tx_index": tx["transactionIndex"],
        "from": tx["from"],
        "to": tx["to"],
        "gas_price": tx["gasPrice"],
        "gas_price_gwei": round(tx["gasPrice"] / 1e9, 2),
        "gas_used": receipt["gasUsed"],
        "gas_cost_eth": round(tx["gasPrice"] * receipt["gasUsed"] / 1e18, 6),
        "status": receipt["status"],
        "logs": receipt["logs"],
    }


def parse_swap_logs(logs: list) -> list:
    swaps: list[dict] = []
    for log in logs:
        if log["topics"] and log["topics"][0].hex() == SWAP_TOPIC:
            pair_addr = log["address"]
            try:
                pair = w3.eth.contract(address=pair_addr, abi=PAIR_ABI)
                decoded = pair.events.Swap().process_log(log)["args"]

                tok0_addr = pair.functions.token0().call()
                tok1_addr = pair.functions.token1().call()

                tok0 = w3.eth.contract(address=tok0_addr, abi=ERC20_ABI)
                tok1 = w3.eth.contract(address=tok1_addr, abi=ERC20_ABI)

                try:
                    sym0 = tok0.functions.symbol().call()
                    dec0 = tok0.functions.decimals().call()
                except Exception:
                    sym0, dec0 = "???", 18

                try:
                    sym1 = tok1.functions.symbol().call()
                    dec1 = tok1.functions.decimals().call()
                except Exception:
                    sym1, dec1 = "???", 18

                swaps.append(
                    {
                        "pair": pair_addr,
                        "token0": sym0,
                        "token1": sym1,
                        "amount0In": decoded["amount0In"] / (10**dec0),
                        "amount1In": decoded["amount1In"] / (10**dec1),
                        "amount0Out": decoded["amount0Out"] / (10**dec0),
                        "amount1Out": decoded["amount1Out"] / (10**dec1),
                    }
                )
            except Exception as e:
                swaps.append({"pair": pair_addr, "parse_error": str(e)})
    return swaps


def print_tx_summary(label: str, info: dict) -> None:
    print(f"\n{'=' * 60}")
    print(f"  {label}")
    print(f"{'=' * 60}")
    print(f"  Hash       : {info['hash']}")
    print(f"  Block      : {info['block']:,}  |  TX Index : {info['tx_index']}")
    print(f"  From       : {info['from']}")
    print(f"  Gas Price  : {info['gas_price_gwei']} gwei")
    print(f"  Gas Used   : {info['gas_used']:,}")
    print(f"  Gas Cost   : {info['gas_cost_eth']} ETH")
    print(f"  Status     : {'Success' if info['status'] == 1 else 'Failed'}")

    swaps = parse_swap_logs(info["logs"])
    if swaps:
        print(f"\n  Swap events ({len(swaps)}):")
        for s in swaps:
            if "parse_error" in s:
                print(f"    parse error: {s['parse_error'][:60]}")
            else:
                if s["amount0In"] > 0:
                    print(
                        f"    {s['amount0In']:.4f} {s['token0']}  →  "
                        f"{s['amount1Out']:.4f} {s['token1']}"
                    )
                else:
                    print(
                        f"    {s['amount1In']:.4f} {s['token1']}  →  "
                        f"{s['amount0Out']:.4f} {s['token0']}"
                    )
    else:
        print("  No Swap events")


def main() -> None:
    print("\nSandwich attack analysis")
    print(f"  target block (front/victim): {TARGET_BLOCK:,}")
    print(f"  backrun block: {BACKRUN_BLOCK:,}\n")

    print("Fetching tx data...")
    front = get_tx_info(FRONTRUN_TX)
    victim = get_tx_info(VICTIM_TX)
    back = get_tx_info(BACKRUN_TX)

    print_tx_summary("FRONTRUN", front)
    print_tx_summary("VICTIM", victim)
    print_tx_summary("BACKRUN", back)

    print(f"\n{'=' * 60}")
    print("  Attack ordering")
    print(f"{'=' * 60}")
    print(
        f"  Block {front['block']:,} | Index {front['tx_index']:>3}  ← Frontrun "
        f"(gas: {front['gas_price_gwei']} gwei)"
    )
    print(
        f"  Block {victim['block']:,} | Index {victim['tx_index']:>3}  ← Victim   "
        f"(gas: {victim['gas_price_gwei']} gwei)"
    )
    print(
        f"  Block {back['block']:,} | Index {back['tx_index']:>3}  ← Backrun  "
        f"(gas: {back['gas_price_gwei']} gwei)"
    )

    gas_premium = front["gas_price_gwei"] - victim["gas_price_gwei"]
    print(f"\n  gas premium (front vs victim): +{gas_premium:.1f} gwei")
    print(
        f"  attacker total gas cost (approx): "
        f"{front['gas_cost_eth'] + back['gas_cost_eth']:.6f} ETH"
    )

    block_gap = back["block"] - front["block"]
    if block_gap > 0:
        print(f"\n  backrun is {block_gap} blocks later (not same block)")
    else:
        print("\n  frontrun/backrun executed in same block")

    print(f"\n{'=' * 60}")
    print("  Common pools used by front & victim")
    print(f"{'=' * 60}")

    front_pairs = {s["pair"] for s in parse_swap_logs(front["logs"]) if "pair" in s}
    victim_pairs = {s["pair"] for s in parse_swap_logs(victim["logs"]) if "pair" in s}
    common_pairs = front_pairs & victim_pairs

    if common_pairs:
        for p in common_pairs:
            print(f"  shared pair: {p}")
    else:
        print("  no shared pair — double-check input data")

    print(f"\n{'=' * 60}")
    print("  Done")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    main()
