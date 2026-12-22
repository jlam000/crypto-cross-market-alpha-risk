# Cross-Market Crypto Factor Allocation and Tail-Risk Budgeting

**Paper #11** · Capstone synthesis study by **Dr. Tsz Leung Lam** (*Independent Researcher, Hong Kong*)  
Full working paper: [`paper/PAPER.md`](paper/PAPER.md) · Typeset PDF: [`paper/PAPER.pdf`](paper/PAPER.pdf) · arXiv source: [`paper/arxiv/arxiv_submission.tar.gz`](paper/arxiv/arxiv_submission.tar.gz)

## Overview
Evaluates a strictly causal (`t - 1` signal), 2,000-day out-of-sample cross-market portfolio engine (`2021-07-01` to `2026-12-21`) synthesizing four independent sleeves across Crypto Options (`Deribit DVOL`), Perpetuals (`BTC`/`ETH`/`SOL` Spot + 8h Funding), Solana Liquid Staking (`JitoSOL`), and a zero-backfill Solana RWA & DeFi Cash-Sweep Waterfall (`^IRX`, `Save USDC`, `Kamino USDC`, `Ondo USDY`, `OnRe ONYC`):

- **Headline OOS Performance (`N = 2,000` Days):** `6.91%` Net CAGR (`15 bps` fee drag) / `7.70%` Gross at **`3.10%` annualized volatility**, delivering **`1.011` Excess Sharpe over `^IRX`** (`2.170` Total Sharpe) vs. `0.282` for `BTC` Buy & Hold and `0.396` for Equal-Weight `BTC/ETH/SOL`.
- **Tail-Risk & Drawdown Compression:** Shrinks Max Drawdown from **`-76.63%` (`BTC`) / `-85.46%` (`Crypto EW`) to `-3.36%`**, and reduces Daily 99% Expected Shortfall (`CVaR`) from `-10.35%` to **`-0.73%`**.
- **2026 Bear-Market & Solana RWA Attribution (`263` Days):** While `BTC` fell `-42.24%` annualized (`-50.27%` MaxDD), Capstone + Solana RWA earned **`+7.50%` Net CAGR (`+8.32%` Gross, Excess Sharpe `1.259`)** at `-1.30%` MaxDD, beating an identical U.S. T-Bill sweep (`6.64%`).
- **Execution Friction Audit:** Weekly `7d` discrete rebalancing cuts exact leg-level turnover by `44%` (`525.0% -> 293.5%` p.a.), preserving `6.59%` net CAGR even at `30 bps` taker stress.

## Reproducibility
```bash
pip install -r requirements.txt
python scripts/01_fetch_all_data.py
python run_all.py
pytest -v
```
