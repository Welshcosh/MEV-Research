# MEV Uniswap v2 Research

이 프로젝트는 **Ethereum 메인넷의 Uniswap v2 풀 온체인 데이터를 이용해 아비트라지형 MEV 시뮬레이션 리서치**입니다.  

---

## 1. Overview

- 목표:
  - Uniswap v2 풀의 온체인 데이터를 직접 조회
  - 단일 페어 기준 단순 아비트라지 기회를 정의하고 시뮬레이션
  - 거래 비용(가스비, 수수료 등)을 고려했을 때 실제로 의미 있는 기회가 얼마나 남는지 관찰

- 범위:
  - Ethereum mainnet
  - Uniswap v2 (필요 시 v3 확장 예정)
  - 단순 아비트라지형 MEV에 한정

---

## 2. Background

- MEV(Miner/Maximal Extractable Value) 개념 간단 설명
- DEX 아비트라지형 MEV의 특징
- Uniswap v2의 가격 결정 방식(reserves 기반 등)

---

## 3. Implementation

- 언어/스택: Python, web3.py, (pandas, matplotlib 등)
- 데이터 소스: Ethereum RPC(Infura/Alchemy 등) + Uniswap v2 풀
- 주요 모듈(예시):
  - `uniswap_v2_client.py` – 풀 주소, reserves 조회, 가격 계산
  - `arbitrage_calc.py` – 가격 차이 → 이론상 수익/실수익 계산
  - `backtest.py` – 특정 구간에 대한 아비트라지 기회 스캔

---

## 4. Experiments

- 분석 대상:
  - 토큰 페어 예시: WETH/USDC
  - 블록/시간 구간: (예: 최근 N개 블록 또는 특정 기간)
- 실험 내용:
  - 각 블록에서 가격 계산
  - 가상의 외부 가격 또는 다른 DEX 가격과의 차이로 아비트라지 정의
  - 거래 비용을 반영한 실제 수익성 평가

---

## 5. Results

- 자세한 실험 설정과 수치 결과는 [`report/mev_uniswap_v2_arbitrage.md`](report/mev_uniswap_v2_arbitrage.md)
- Uniswap v2 WETH/USDC 온체인 가격 데이터를 기반으로, 이동평균 기준 가격 + 단순 비용 모델을 사용함
  - 아비트라지 기회 빈도
  - 이론상 수익률 vs 거래비용 반영 후 순수익률
  - window/fee 파라미터에 대한 감도 분석
- 샘플링된 블록 범위에서, 단순 모델 기준으로 **raw 양수 차익 기회는 전체의 약 54–64%**,
  거래 비용(왕복 0.6–1.0%)을 반영한 **net 양수 수익 기회는 약 18–43%** 수준으로 관측
- 가격 시각화 예시는 프로젝트 루트의 `prices_plot.png` 이미지에 포함

---

## 6. Limitations

- 한계:
  - 메모리풀/실제 실행 속도, 슬리피지 세밀한 모델링 미포함
  - Flashbots, 번들 브로드캐스트 등 실전 MEV 인프라 미구현

---

## 7. How to Run

```bash
# 1. 환경 세팅
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. 패키지 설치
pip install -r requirements.txt

# 3. 설정 파일(config.py)에서 RPC URL 등 수정 후
python src/backtest.py