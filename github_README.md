# MEV Research — Uniswap V2 온체인 분석

이더리움 메인넷 MEV(Maximal Extractable Value)를 온체인 데이터로 분석한 연구 프로젝트입니다.
가격 변동성 탐색에서 시작해 실제 샌드위치 공격 트랜잭션 분석까지, 두 단계로 구성되어 있습니다.

---

## 연구 흐름

```
01_pre_study                      02_sandwich_analysis
─────────────────────             ─────────────────────────────
Uniswap V2 가격 변동성 탐색   →   실제 샌드위치 공격 TX 해부
이동평균 기반 아비트라지 시뮬  →   Frontrun / Victim / Backrun 분석
단일 풀, 100블록 샘플링        →   블록 단위 TX 순서 + 수익 계산
"기회가 있어 보인다"           →   "봇이 실제로 이렇게 번다"
```

선행 연구에서 발견한 한계 — 단일 풀 분석, 실제 TX 순서 미반영 — 가
두 번째 연구의 출발점이 되었습니다.

---

## 프로젝트 구성

### 01. Pre-Study — 가격 변동성 분석

```
01_pre_study/
├── src/
│   ├── uniswap_v2_client.py    # getReserves 기반 가격 조회
│   ├── backtest.py             # 블록 구간 스캔 + CSV 저장
│   ├── arbitrage_calc.py       # 이동평균 기반 아비트라지 시뮬레이션
│   └── analyze_opportunities.py
├── prices.csv
├── prices_plot.png
└── README.md
```

**분석 내용**
- Uniswap V2 WETH/USDC 풀 온체인 가격 데이터 수집
- 이동평균 참조가격 기반 아비트라지 기회 시뮬레이션
- 윈도우 크기 / 거래비용 파라미터 감도 분석

**발견한 한계**
- 100블록 샘플링으로는 MEV 기회 포착 불가 (MEV는 블록 단위 이하에서 발생)
- 이동평균은 실제 cross-DEX 가격차이가 아님
- mempool / TX 순서 / 실제 봇 행동 미반영


---

### 02. Sandwich Analysis — 실제 공격 TX 해부

```
02_sandwich_analysis/
├── config.py                   # TX 해시, 블록 번호, RPC URL 설정
├── src/
│   ├── analyze_sandwich.py     # TX 구조 분석 (메인)
│   ├── calc_profit.py          # 봇 수익 / 피해자 손실 계산
│   └── visualize.py            # 가격 변화 + TX 타임라인 시각화
├── sandwich_analysis.png
└── README.md
```

**분석 대상**

| 역할 | TX Hash | Block | TX Index |
|------|---------|-------|----------|
| Frontrun | `0x699de260...` | 11,908,528 | 2 |
| Victim   | `0xd82a86f8...` | 11,908,528 | 62 |
| Backrun  | `0x62fedc4d...` | 11,908,530 | 56 |

**분석 결과**

```
Frontrun Gas Price : 3,355 gwei (피해자 대비 +526%)
TX Index 차이      : 2번 vs 62번 (60칸)
공격 소요 시간     : 약 24초 (2블록)
봇 순이익          : +14.07 WETH ($28,145)
가스 비용          : 0.2482 ETH ($496)
```


---

## 실행 방법

```bash
# 공통 환경 세팅
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 01 선행 연구
cd 01_pre_study
python src/backtest.py

# 02 샌드위치 분석
cd 02_sandwich_analysis
# config.py에 Infura/Alchemy RPC URL 입력 후
python src/analyze_sandwich.py
python src/calc_profit.py
python src/visualize.py
```

---

## 스택

- Language: Python 3.9+
- Library: web3.py, pandas, matplotlib
- Network: Ethereum Mainnet
- RPC: Infura / Alchemy

---

## 참고

- [Flashbots MEV-Explore](https://explore.flashbots.net)
- [EigenPhi Sandwich Dashboard](https://eigenphi.io/mev/ethereum/sandwich)
- [Flash Boys 2.0 Paper](https://arxiv.org/abs/1904.05234)
