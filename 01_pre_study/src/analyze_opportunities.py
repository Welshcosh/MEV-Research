import argparse
import csv
from typing import List, Tuple

from arbitrage_calc import describe_arb, ArbOpportunity


def load_prices(path: str = "prices.csv") -> List[Tuple[int, float]]:
    rows: List[Tuple[int, float]] = []
    with open(path, "r") as f:
        reader = csv.DictReader(f)
        for r in reader:
            block = int(r["block"])
            price = float(r["weth_price_usdc"])
            rows.append((block, price))
    return rows


def analyze_from_prices(
    window: int = 10,
    fee_rate_round_trip: float = 0.006,
    path: str = "prices.csv",
) -> None:
    prices = load_prices(path)
    if len(prices) <= window:
        print("Not enough data to analyze.")
        return

    opportunities: List[ArbOpportunity] = []

    for i in range(window, len(prices)):
        block, p_uni = prices[i]
        window_slice = prices[i - window : i]
        ref_price = sum(p for _, p in window_slice) / len(window_slice)

        opp = describe_arb(
            block=block,
            uni_price=p_uni,
            ref_price=ref_price,
            fee_rate_round_trip=fee_rate_round_trip,
        )
        opportunities.append(opp)

    total = len(opportunities)
    if total == 0:
        print("No opportunities computed.")
        return

    positive_raw = [o for o in opportunities if o.raw_edge_pct > 0]
    positive_net = [o for o in opportunities if o.net_edge_pct > 0]

    print("--- Analysis ---")
    print(f"window = {window}, fee_rate_round_trip = {fee_rate_round_trip}")
    print(f"Total evaluated blocks: {total}")
    print(f"Raw arbitrage edge > 0: {len(positive_raw)} blocks ({len(positive_raw) / total * 100:.2f}%)")
    print(f"Net edge after costs > 0: {len(positive_net)} blocks ({len(positive_net) / total * 100:.2f}%)")

    if positive_net:
        max_net = max(positive_net, key=lambda o: o.net_edge_pct)
        print(
            f"Best net opportunity: block {max_net.block}, "
            f"uni={max_net.uni_price:.2f}, ref={max_net.ref_price:.2f}, "
            f"raw={max_net.raw_edge_pct:.2f}%, net={max_net.net_edge_pct:.2f}%"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze simple MEV arbitrage opportunities from price data.")
    parser.add_argument("--window", type=int, default=10, help="Moving average window size for reference price (default: 10)")
    parser.add_argument(
        "--fee",
        type=float,
        default=0.006,
        help="Round-trip trading cost as a fraction (default: 0.006 ≈ 0.6%)",
    )
    parser.add_argument("--path", type=str, default="prices.csv", help="Path to prices CSV file")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    analyze_from_prices(window=args.window, fee_rate_round_trip=args.fee, path=args.path)
