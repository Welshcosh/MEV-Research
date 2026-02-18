# MEV Sandwich Attack Analyzer

Ethereum mainnet block **#11,908,528** sandwich attack case study using on-chain data.

## Target transactions

| Role      | TX Hash           | Block     | TX Index |
|-----------|-------------------|-----------|----------|
| Frontrun  | `0x699de260...`   | 11,908,528| 2        |
| Victim    | `0xd82a86f8...`   | 11,908,528| 62       |
| Backrun   | `0x62fedc4d...`   | 11,908,530| —        |

Pair: **ETH / FARM** (Uniswap v2)

---

## How to run

```bash
# 1. Setup
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate

# 2. Install deps
pip install -r requirements.txt

# 3. Edit config.py with your RPC URL (Infura or Alchemy)
# RPC_URL = "https://mainnet.infura.io/v3/YOUR_API_KEY"

# 4. Basic tx structure analysis
python src/analyze_sandwich.py

# 5. Profit calculation
python src/calc_profit.py

# 6. Visualization (archive node required)
python src/visualize.py
```

---

## Layout

```
sandwich_analyzer/
├── config.py               # TX hashes, block numbers, RPC URL
├── requirements.txt
└── src/
    ├── analyze_sandwich.py # TX structure analysis
    ├── calc_profit.py      # attacker PnL / victim impact
    └── visualize.py        # price change visualization
```

---

## Notes

- `getReserves()` historical calls require an **archive node**
  (Infura/Alchemy free tier only supports recent blocks).
- Profit numbers are approximate and depend on the ETH price
  configured in `config.py`.
