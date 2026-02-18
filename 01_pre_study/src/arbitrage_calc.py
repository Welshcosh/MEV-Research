from dataclasses import dataclass


@dataclass
class ArbOpportunity:
    block: int
    uni_price: float
    ref_price: float
    raw_edge_pct: float
    net_edge_pct: float


def compute_simple_arb_return(
    p_uni: float,
    p_ref: float,
    fee_rate_round_trip: float = 0.006,
) -> tuple[float, float]:
    if p_uni <= 0 or p_ref <= 0:
        raise ValueError("Prices must be positive.")

    raw_edge = (p_ref - p_uni) / p_uni
    net_edge = raw_edge - fee_rate_round_trip

    return raw_edge * 100.0, net_edge * 100.0


def describe_arb(
    block: int,
    uni_price: float,
    ref_price: float,
    fee_rate_round_trip: float = 0.006,
) -> ArbOpportunity:
    raw_pct, net_pct = compute_simple_arb_return(uni_price, ref_price, fee_rate_round_trip)
    return ArbOpportunity(
        block=block,
        uni_price=uni_price,
        ref_price=ref_price,
        raw_edge_pct=raw_pct,
        net_edge_pct=net_pct,
    )
