# Cross-Market Crypto Factor Allocation and Tail-Risk Budgeting

**Paper #11** · Capstone synthesis study by **Dr. Tsz Leung Lam** (*Independent Researcher, Hong Kong*)  
Full working paper: [`paper/PAPER.md`](paper/PAPER.md) · Typeset PDF: [`paper/PAPER.pdf`](paper/PAPER.pdf) · arXiv source: [`paper/arxiv/arxiv_submission.tar.gz`](paper/arxiv/arxiv_submission.tar.gz)

## Overview
Evaluates a strictly causal (`t - 1` signal), 2,000-day out-of-sample cross-market portfolio engine (`2021-07-01` to `2026-12-21`) synthesizing four independent sleeves with **full daily Binance Futures vs. Spot mark-to-market (`MTM`) basis accounting**, **multi-factor macro spanning**, **Deflated Sharpe inference**, **CEX margin haircuts (`0%–50%`)**, and **5-way causal ablation** across Crypto Options (`Deribit DVOL`), Perpetuals (`BTC`/`ETH`/`SOL` Spot, Futures & 8h Funding), Solana Liquid Staking (`JitoSOL`), and a zero-backfill Solana RWA & DeFi Cash-Sweep Waterfall (`^IRX`, `Save USDC`, `Kamino USDC`, `Ondo USDY`, `OnRe ONYC`):

- **Headline OOS Performance (`N = 2,000` Days, Full MTM Basis):** `6.96%` Net CAGR (`15 bps` fee drag) / `7.75%` Gross at **`3.07%` annualized volatility**, delivering **`1.035` Excess Sharpe over `^IRX`** (`2.207` Total Sharpe; block-bootstrap *p* = `0.0195` vs. unfiltered carry; `PSR = 0.992`, `DSR = 0.887` across `K = 16` trials) vs. `0.282` for `BTC` Buy & Hold and `0.396` for Equal-Weight `BTC/ETH/SOL`.
- **Macro Factor Spanning & Margin Haircuts:** Yields **`+2.75%` annualized HAC alpha (*t* = `2.40`, *p* = `0.0163`)** with zero loading on `S&P 500` (*t* = `-0.40`), `^VIX` (*t* = `-1.12`), or `^IRX` (*t* = `-0.36`), and sustains **`0.692–0.821` Excess Sharpe** even when `25%–40%` of capital is locked in `0%`-yield CEX margin haircuts.
- **Tail-Risk & 5-Way Ablation:** Shrinks Max Drawdown from **`-76.63%` (`BTC`) to `-3.36%`** (Daily 99% CVaR `-10.35% -> -0.71%`). Replacing Solana RWAs with `0%` cash collapses Excess Sharpe `1.035 -> 0.172` (`-3.36% -> -4.36%` MaxDD); dropping staked perp basis cuts ES to `0.743`.
- **2026 Bear-Market & Solana RWA Attribution (`263` Days):** While `BTC` fell `-42.24%` annualized (`-50.27%` MaxDD), Capstone + Solana RWA earned **`+7.51%` Net CAGR (`+8.32%` Gross, Excess Sharpe `1.262`)** at `-1.30%` MaxDD, beating an identical U.S. T-Bill sweep (`6.64%`).
- **Six-Pillar Extension (`Papers #14 & #15`, `N = 1,016` Common OOS Days `2024-03..2026-12`):** Integrating volatility-gated delta-hedged Solana CLMM/CPMM liquidity provisioning (`Paper #14`: `+10.54%/yr` unspanned HAC-10 alpha, *t* = `+5.20`, max pairwise corr `0.20` with original pillars) and hysteresis-gated 4-rail cross-chain Eurodollar treasury rotation net of live Across/deBridge fees (`Paper #15`: `+1.66%/yr` unspanned alpha, *t* = `+4.71`) lifts 1,016-day CAGR from `4.50%` to **`6.62%`**, compresses vol `3.09% -> 2.53%`, raises Excess Sharpe `0.083 -> 0.886` (**`ΔES = +0.803`, block-bootstrap *p* = `0.0003`**), and achieves **`+7.81%` CAGR (`1.698` ES, `-0.95%` sub-1% MaxDD)** during the `-42.24%` 2026 Bitcoin bear market (`+6.38%` / `1.090` ES even under a `25%` locked CEX margin haircut).

## Reproducibility
```bash
pip install -r requirements.txt
python scripts/01_fetch_all_data.py
python run_all.py
pytest -v
```
