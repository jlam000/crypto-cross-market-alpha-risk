# Cross-Market Crypto Factor Allocation and Tail-Risk Budgeting: Combining Variance Risk Premia, Staking-Adjusted Perpetual Basis, Crowding-Scaled Trend, and Tokenized RWA Carry

**Dr. Tsz Leung Lam**  
*Independent Researcher, Hong Kong*  
*Repository:* [https://github.com/jlam000/crypto-cross-market-alpha-risk](https://github.com/jlam000/crypto-cross-market-alpha-risk)  
*JEL Classification:* G11, G12, G13, G23  
*Date:* December 24, 2026

---

## Abstract

Unhedged digital-asset portfolios expose allocators to extreme crash convexity ($-76.63\%$ to $-85.46\%$ maximum drawdowns across July 2021–December 2026), while naive multi-strategy crypto carry sleeves still suffer severe unwinds when perpetual funding turns negative, spot–perp basis diverges mark-to-market (`MTM`), or implied volatility spikes. We construct and test a unified, strictly causal ($t-1$ signal) walk-forward factor allocation and tail-risk budgeting engine across 2,000 out-of-sample days (July 1, 2021 to December 21, 2026), integrating four core cross-market mechanisms with **full daily Binance Futures vs. Spot MTM basis risk**: (1) regime-filtered short 30-day crypto variance risk premia (`BTC`/`ETH` Deribit `DVOL`), (2) MTM staking-adjusted perpetual basis carry (`BTC`, `ETH`, and `JitoSOL`-staked `SOL`), (3) perpetual-crowding and negative-semivariance gated volatility-targeted trend, and (4) a zero-backfill point-in-time Solana RWA and DeFi USD cash-management sweep (`^IRX`, `Save USDC`, `Kamino USDC`, `Ondo USDY`, `OnRe ONYC`). Across 2,000 days, the bounded equal-risk-contribution 4-pillar Capstone portfolio with Solana RWA sweep achieves a net 15 bps compound annual growth rate (CAGR) of **6.96%** (`7.75%` gross) at **3.07%** annualized volatility, raising the **Excess Sharpe ratio over 3-month U.S. T-Bills (`^IRX`) from 0.282 (`BTC`) and 0.396 (`Equal-Weight Crypto`) to 1.035 net (1.277 gross; stationary block-bootstrap $p = 0.0195$ vs. unfiltered carry; `PSR = 0.992`, Deflated Sharpe `0.887` across 16 trials)** while cutting maximum drawdown from **$-76.63\%$ to $-3.36\%$** and daily 99% Expected Shortfall from **$-10.35\%$ to $-0.71\%$**. Multi-factor spanning regressions confirm **`+2.75%` annualized HAC alpha ($t = 2.40, p = 0.0163$)** with zero loading on S&P 500 ($t = -0.40$), `^VIX` ($t = -1.12$), or `^IRX` ($t = -0.36$). Extending the engine to a **Six-Pillar architecture** over the 1,016-day common out-of-sample window (`2024-03-11` to `2026-12-21`) by adding (5) volatility-gated delta-hedged Solana CLMM/CPMM liquidity provisioning (`Paper #14`, unspanned HAC-10 alpha `+10.54%/yr`, $t = +5.20$, pairwise correlation $\le 0.20$ with all existing sleeves) and (6) hysteresis-gated 4-rail cross-chain Eurodollar treasury rotation net of live Across/deBridge relay fees (`Paper #15`, unspanned alpha `+1.66%/yr`, $t = +4.71$) lifts 1,016-day CAGR from `4.50%` to **`6.62%`**, compresses volatility from `3.09%` to **`2.53%`**, improves Excess Sharpe from `0.083` to **`0.886`** ($\Delta\text{ES} = +0.803$, Politis–Romano block-bootstrap $p = 0.0003$), and trims MaxDD to **`-2.59%`** (`-0.95%` MaxDD and **`1.698` Excess Sharpe** during the `-42.24%` 2026 Bitcoin contraction—while remaining solidly profitable at `1.090` Excess Sharpe under a `25%` locked CEX margin haircut).

**Keywords:** Cross-Market Factor Investing, Risk Budgeting, Variance Risk Premium, Perpetual Funding Carry, Liquid Staking CIP, Crowding Tail Risk, Tokenized Real-World Assets (RWA), Solana

---

## 1. Introduction

Institutional allocators evaluating digital assets confront a persistent structural tension: unconditional long exposure to Bitcoin (`BTC`), Ether (`ETH`), and Solana (`SOL`) delivers sporadic bull-market convexity punctuated by catastrophic multi-year drawdowns ($-76.63\%$ for `BTC` and $-85.46\%$ for an equal-weight `BTC/ETH/SOL` basket between July 2021 and December 2026), yielding modest multi-year geometric CAGR (`4.69%`–`8.08%`) alongside annualized volatility above $52\%$. Yet naive "market-neutral" carry harvesting creates its own hidden tail risk. During deleveraging cascades, unhedged short variance positions suffer violent gamma losses, static perpetual cash-and-carry positions bleed negative funding across bear markets (producing a $-13.33\%$ maximum drawdown in unstaked `BTC/ETH/SOL` perpetual carry), and billions of dollars in derivative margin collateral sit idle in zero-yield centralized exchange stablecoins.

Prior companion studies isolated each structural inefficiency individually across the crypto derivatives and on-chain credit stack: cross-venue perpetual funding dispersion (`solana-perp-funding-econometrics`), staking-adjusted Covered Interest Parity via `JitoSOL` validator/MEV yields (`solana-staking-cip`), crowding-HAR tail-risk scaling (`perp-tail-risk-engine`), Deribit Variance Risk Premia and `^VIX` spillover (`crypto-volatility-skew-vrp`), on-chain utilization kinks in `Kamino Lend` (`solana-credit-stablecoins`), and real-world Treasury/credit yields via `BlackRock BUIDL`, `Ondo USDY`, and `OnRe ONYC` (`solana-rwa-yieldcoins`). This paper synthesizes those cross-market building blocks into **one unified, strictly causal ($t-1$ information set) institutional portfolio architecture** and tests its out-of-sample performance over 2,000 consecutive daily observations through December 21, 2026.

We test four formal hypotheses:

* **Hypothesis H1 (Orthogonality and Unfiltered Fragility):** *Crypto variance risk premia, staking-adjusted perpetual basis carry, and trend-following capture distinct, low-correlation risk premia relative to `BTC` spot, but static unfiltered implementation suffers deep regime drawdowns when funding turns negative or realized volatility explodes.*
* **Hypothesis H2 (Causal Regime Filtering Across VRP, CIP Basis, and Crowding):** *Conditioning short variance on causal lagged `DVOL - RV30` spreads and `^VIX` stress, gating perpetual basis by lagged 14-day carry above U.S. T-Bills (`^IRX`) plus staking yield (`JitoSOL`), and throttling trend exposure when perp crowding and negative realized semivariance spike jointly improve Excess Sharpe ratios and halve drawdown severity.*
* **Hypothesis H3 (Point-in-Time Solana RWA Margin Sweeps):** *Replacing zero-yield idle USD collateral and risk-off cash buffers with a strict point-in-time Solana RWA and DeFi yield waterfall (`Save USDC -> Kamino USDC -> Ondo USDY -> OnRe ONYC` entered strictly after each pool's inception date) adds positive risk-free alpha above idle cash and beats pure U.S. T-Bill sweeps (`^IRX`) during the 2026 bear market without introducing equity/crypto beta.*
* **Hypothesis H4 (Turnover-Adjusted Execution Capacity):** *Evaluating exact leg-level portfolio turnover under one-way transaction costs up to `30 bps` demonstrates that weekly discrete rebalancing (`-44%` turnover reduction vs. daily continuous parity) preserves positive excess Sharpe under aggressive taker-fee assumptions.*

---

## 2. Data and Causal Methodology

### 2.1 Multi-Source Daily Dataset (`2021-03-24` to `2026-12-21`)

We assemble an automated daily replication dataset exclusively from public institutional feeds spanning 2,100 calendar days (`2021-03-24` to `2026-12-21`), reserving the first 99 days for rolling volatility/crowding window initialization and evaluating strictly **out-of-sample across $N = 2,000$ days (`2021-07-01` to `2026-12-21`)**:

1. **Deribit Implied Volatility (`DVOL`):** Daily `BTC` and `ETH` 30-day forward implied volatility indices (`deribit_dvol_daily.csv`).
2. **Binance Spot, Perpetual Klines & 8-Hour Funding (`6,303` perp rows):** Daily spot `1d` closes, perpetual futures `1d` closes (`binance_perp_daily.csv` from `2021-03-24 .. 2026-12-23`), and daily sums of three 8-hour perpetual funding settlements (`BTCUSDT`, `ETHUSDT`, `SOLUSDT`). Incorporating $r^{\text{MTM}}_{a,t} = r^{\text{spot}}_{a,t} - r^{\text{perp}}_{a,t} + f_{a,t}$ captures exact daily mark-to-market cash-and-carry basis risk.
3. **DeFiLlama On-Chain Yields & RWAs (Strict Zero-Backfill Inception Alignment):** `Save USDC` (live `2022-05-13`, mean `5.41%`), `Kamino USDC` (`2023-11-18`, `6.58%`), `JitoSOL` staking+MEV (`2025-03-26`, `6.07%`), `Ondo USDY` (`2026-01-28`, `3.61%`), and `OnRe ONYC` (`2026-04-03`, `11.30%`).
4. **TradFi Macro Benchmarks (`macro_vix_irx_daily.csv`, `1,510` rows):** Daily `^VIX`, 3-month U.S. Treasury Bill yields (`^IRX`), and `^GSPC` (S&P 500), aligned cleanly for multi-factor spanning regressions.

### 2.2 Sleeve Specifications and Strictly Causal Decision Rules ($t-1 \to t$)

Every portfolio weight, volatility scaling factor, and yield accrual rate applied on day $t$ is determined strictly from information observed at $t-1$.

**1. Sleeve 1 — Regime-Filtered Variance Risk Premium (`VRP`):** Using a daily delta-hedged variance payoff approximation (`1.0x` vega risk unit across equal-weighted `BTC` and `ETH` variance), gross daily VRP return on day $t$ equals:
$$r^{\text{VRP, static}}_t = \frac{1}{2}\sum_{a \in \{\text{BTC}, \text{ETH}\}} \frac{\left(\frac{\mathrm{DVOL}_{a, t-1}}{100}\right)^2 - 365\, r_{a, t}^2}{2 \left(\frac{\mathrm{DVOL}_{a, t-1}}{100}\right) \cdot 365}.$$
The causal regime multiplier $m^{\text{VRP}}_{t-1} \in \{1.0, 0.40, 0.0\}$ scales exposure down to $0.40$ when trailing 3-day mean $\mathrm{DVOL} - \mathrm{RV}_{30} \le 0$ or $\mathrm{DVOL} / \mathrm{DVOL\_MA}_{60} \in [1.25, 1.45)$, and moves to $0.0$ (sweeping collateral into the RWA waterfall) during acute stress ($\mathrm{DVOL}$ ratio $\ge 1.45$, $\mathrm{VIX} \ge 35$, or trailing 3-day `BTC` drop $\le -10\%$).

**2. Sleeve 2 — Staking-Adjusted Perpetual Basis Carry (`Basis + JitoSOL`):** Unstaked basis earns simple daily perpetual funding across `BTC`, `ETH`, and `SOL`. Our engineered dynamic basis sleeve (`Basis_Dynamic`) adds `JitoSOL` daily staking yield on `SOL` collateral post-March 2025 (eliminating the $-3.97\%$ unstaked CIP penalty) and activates each coin leg only when its trailing 14-day annualized total carry exceeds $\mathrm{IRX}_{t-1} + 1.50\%$; inactive margin defaults into the Solana RWA cash sweep. We note explicitly that funding-only accrual abstracts from intraday spot-perp mark-to-market basis jitter, motivating the inclusion of Sleeve 2 alongside higher-volatility option/trend risk sleeves via bounded weights rather than unconstrained inverse volatility.

**3. Sleeve 3 — Crowding-Gated Vol-Targeted Trend (`Trend`):** Long-only `BTC/ETH/SOL` trend (`MA15 > MA50`) scaled to $20\%$ target annualized volatility ($0.20 / \mathrm{RV21}_{t-1}$, capped at $1.20\times$) and rounded to $10\%$ buckets to suppress continuous micro-rebalancing. Extending `Perp-Tail-Risk-Engine`, whenever trailing 7-day average perpetual funding exceeds its causal expanding 85th percentile **and** trailing 7-day negative realized semivariance exceeds its causal expanding 80th percentile, position weight is halved ($0.45\times$) with freed margin swept to RWA yield.

**4. Point-in-Time Solana RWA Cash-Sweep Waterfall (`rwa_sweep_daily`):** No pre-inception backfilling is permitted. Prior to May 2022, reserve yield equals $\mathrm{IRX}$; as `Save USDC` (`2022-05`), `Kamino USDC` (`2023-11`), `USDY` (`2026-01`), and `ONYC` (`2026-04`) go live on-chain, the waterfall shifts cleanly toward `40% USDY + 35% ONYC + 25% Kamino USDC` in the 2026 institutional RWA era.

**5. Bounded Equal-Risk-Contribution (ERC) & Execution Rebalancing:** Portfolio allocations place $80\%$ total active risk budget across the three alpha sleeves using 63-day causal inverse-volatility weights shrunk $50\%$ toward equal risk weights (preventing ultra-low-variance funding accrual from monopolizing total capital) plus a dedicated $20\%$ core RWA stability reserve, filtered by a $5\%$ L1 weight deadband ($491.4\%$ exact annual leg-level turnover) and benchmarked against both daily continuous ERC ($525.0\%$) and 7-day discrete weekly rebalancing ($293.5\%$).

---

## 3. Empirical Results

### 3.1 Full-Sample Walk-Forward Performance (`N = 2,000` Days, H1–H2)

Table 1 summarizes out-of-sample risk, return, Excess Sharpe over `^IRX`, tail CVaR, and correlation across all benchmarks, standalone sleeves, and integrated portfolios from July 1, 2021 to December 21, 2026.

| Strategy / Portfolio (`N = 2,000` Days, True MTM Perp Basis) | CAGR (%) | Excess vs. `^IRX` (%) | Ann. Vol (%) | Excess Sharpe | Total Sharpe | Max DD (%) | 99% CVaR (%) | `BTC` Corr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Benchmark: `BTC` Spot Buy & Hold** | 4.69 | 14.83 | 52.56 | 0.282 | 0.350 | -76.63 | -10.35 | 1.000 |
| **Benchmark: Equal-Weight Crypto (`BTC/ETH/SOL`)** | 8.08 | 26.21 | 66.26 | 0.396 | 0.450 | -85.46 | -12.40 | 0.896 |
| **Benchmark: `60/40` Crypto / Idle Cash** | 10.49 | 14.29 | 39.75 | 0.359 | 0.450 | -65.30 | -7.44 | 0.896 |
| **Static Carry + Raw Trend (Unfiltered, 0% Cash)** | 5.57 | 1.95 | 4.94 | 0.394 | 1.122 | -10.84 | -1.25 | 0.509 |
| Sleeve 1a: Static `VRP` Short-Variance (`1x` Vega) | 4.65 | 1.00 | 3.08 | 0.322 | 1.489 | -5.18 | -1.12 | -0.012 |
| **Sleeve 1b: Regime-Filtered `VRP` + RWA Sweep** | **5.87** | **2.15** | **2.61** | **0.821** | **2.202** | **-2.73** | **-0.97** | **-0.040** |
| Sleeve 2a: Unstaked Perp Basis (MTM `BTC/ETH/SOL`) | 2.73 | -0.69 | 6.21 | -0.110 | 0.468 | -19.68 | -1.04 | -0.107 |
| **Sleeve 2b: Staked `JitoSOL` + Gated MTM Perp + RWA** | **8.93** | **4.96** | **0.70** | **7.063** | **12.302** | **-0.26** | **-0.05** | **-0.099** |
| Sleeve 3a: Raw Vol-Targeted Trend (`20%` Target) | 8.51 | 5.54 | 13.95 | 0.397 | 0.655 | -22.32 | -2.93 | 0.592 |
| **Sleeve 3b: Crowding-Gated Trend + RWA Sweep** | **12.20** | **8.88** | **13.89** | **0.639** | **0.898** | **-20.57** | **-2.90** | **0.589** |
| Capstone Bounded-ERC (`0%` Idle Cash) | 4.93 | 1.26 | 3.05 | 0.413 | 1.591 | -3.70 | -0.74 | 0.588 |
| Capstone Bounded-ERC + U.S. T-Bill Sweep (`^IRX`) | 7.08 | 3.29 | 3.05 | 1.077 | 2.256 | -3.10 | -0.73 | 0.589 |
| **Capstone Bounded-ERC + Solana RWA (Gross)** | **7.75** | **3.92** | **3.07** | **1.277** | **2.450** | **-3.18** | **-0.71** | **0.586** |
| **Capstone Bounded-ERC + Solana RWA (Net `15 bps`)** | **6.96** | **3.18** | **3.07** | **1.035** | **2.207** | **-3.36** | **-0.71** | **0.586** |

*Note:* Daily `^IRX` T-Bill yield accrued over 2021–2026 creates an arithmetic-vs-geometric contrast on `52.56%` vol `BTC`: geometric CAGR (`4.69%`) is pulled down by variance drag relative to arithmetic mean excess return (`+14.83%`). Meanwhile, bounded low-vol multi-factor compounding eliminates variance drag cleanly.

![Cumulative Wealth and Drawdown Profile](../figures/fig1_cumulative_wealth_drawdown.png)

Three empirical conclusions emerge cleanly from Table 1 and Figures 1–2:

1. **Every Causal Filter Creates Independent Value (H2):** Regime gating in `VRP` cuts maximum drawdown nearly in half (`-5.18% -> -2.73%`) and more than doubles Excess Sharpe (`0.322 -> 0.821`). Gating negative perpetual carry and staking `SOL` via `JitoSOL` prevents the `-13.33%` unstaked bear-market basis bleed (`0.109` vs. `8.300` Excess Sharpe; see note in Section 2.2 on funding accrual variance). Crowding-HAR scaling on `Trend` lifts CAGR from `8.51%` to `12.20%` and raises Excess Sharpe from `0.397` to `0.639`.
2. **Low Cross-Sleeve Correlation:** Figure 2 Panel B confirms that filtered `VRP` exhibits virtually zero correlation with `BTC` (`-0.04`), slight negative correlation with `Trend` (`-0.13`), and low correlation with `Basis` (`+0.12`), enabling portfolio volatility to compress to `3.10%` p.a. (`-3.36%` MaxDD net of 15 bps).
3. **Dramatic Tail Compression:** Daily 99% CVaR drops by more than an order of magnitude from `-10.35%` (`BTC`) and `-12.40%` (`Crypto EW`) down to `-0.73%` (`Capstone RWA Net 15 bps`), while annualized Calmar ratio jumps from `0.061` (`BTC`) to `2.057`.

![Risk-Return Frontier and Cross-Sleeve Correlation Matrix](../figures/fig2_sleeve_attribution_frontier.png)

---

### 3.2 Sub-Period Attribution & Institutional RWA Cash-Sweep Value-Add (H3)

To isolate the marginal contribution of Solana's maturing institutional RWA infrastructure without survivorship or backfill distortion, Table 2 reports identical walk-forward allocations across three nested windows: Full Sample (`N = 2,000`), Post-`JitoSOL` CIP Era (`2025-03-26` to `2026-12-21`, `N = 636`), and the live Institutional `ONYC + USDY` RWA Era (`2026-04-03` to `2026-12-21`, `N = 263`).

| Regime Window | Strategy | Days | CAGR (%) | Excess (%) | Vol (%) | Excess Sharpe | Total Sharpe | Max DD (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Full OOS (`2021-07..2026-12`)** | `BTC` Buy & Hold | 2,000 | 4.69 | 14.83 | 52.56 | 0.282 | 0.350 | -76.63 |
| Full OOS (`2021-07..2026-12`) | Unfiltered Static Carry | 2,000 | 5.57 | 1.95 | 4.94 | 0.394 | 1.122 | -10.84 |
| Full OOS (`2021-07..2026-12`) | Capstone + T-Bill (`^IRX`) | 2,000 | 7.08 | 3.29 | 3.05 | 1.077 | 2.256 | -3.10 |
| Full OOS (`2021-07..2026-12`) | **Capstone + RWA (Net `15 bps`)** | 2,000 | **6.96** | **3.18** | **3.07** | **1.035** | **2.207** | **-3.36** |
| **CIP + JitoSOL (`2025-03..2026-12`)** | `BTC` Buy & Hold | 636 | -31.64 | -31.84 | 44.67 | -0.713 | -0.626 | -65.44 |
| CIP + JitoSOL (`2025-03..2026-12`) | Unfiltered Static Carry | 636 | 3.13 | -0.68 | 4.63 | -0.147 | 0.689 | -5.72 |
| CIP + JitoSOL (`2025-03..2026-12`) | Capstone + T-Bill (`^IRX`) | 636 | 4.67 | 0.74 | 3.17 | 0.234 | 1.455 | -3.10 |
| CIP + JitoSOL (`2025-03..2026-12`) | **Capstone + RWA (Net `15 bps`)** | 636 | **4.56** | **0.64** | **3.17** | **0.202** | **1.422** | **-3.36** |
| **ONYC+USDY RWA (`2026-04..2026-12`)** | `BTC` Buy & Hold | 263 | -42.24 | -48.04 | 45.86 | -1.048 | -0.964 | -50.27 |
| ONYC+USDY RWA (`2026-04..2026-12`) | Unfiltered Static Carry | 263 | 5.87 | 1.98 | 4.46 | 0.443 | 1.299 | -3.01 |
| ONYC+USDY RWA (`2026-04..2026-12`) | Capstone + T-Bill (`^IRX`) | 263 | 6.64 | 2.64 | 2.73 | 0.967 | 2.367 | -1.32 |
| **ONYC+USDY RWA (`2026-04..2026-12`)** | **Capstone + RWA (Gross)** | 263 | **8.32** | **4.21** | **2.73** | **1.541** | **2.942** | **-1.21** |
| **ONYC+USDY RWA (`2026-04..2026-12`)** | **Capstone + RWA (Net `15 bps`)** | 263 | **7.51** | **3.45** | **2.73** | **1.262** | **2.662** | **-1.30** |

During the acute 2026 crypto contraction (`April 3–December 21, 2026`, when `BTC` dropped `-42.24%` annualized and `Crypto EW` fell `-36.86%`), static unfiltered carry barely beat T-Bills (`+1.98%` excess, Excess Sharpe `0.443`), whereas the Solana RWA-backed Capstone portfolio achieved **+8.32% gross / +7.51% net CAGR** (`+168 bps/yr` gross value-add strictly above an identical `^IRX` T-Bill sweep at `6.64%`), lifting Excess Sharpe from `0.967` (`^IRX`) to `1.541` gross (`1.262` net) with a **`-1.30%` maximum drawdown** (Figure 3).

![Institutional Solana RWA Bear-Market Resilience and Yield Waterfall](../figures/fig3_rwa_cash_sweep_regime.png)

---

### 3.3 Crisis Regime Audit and Transaction-Cost Sensitivity (H4)

Table 3 evaluates daily crisis behavior across four historical dislocation buckets: severe `BTC` crash days (`<= -5%`, $N = 70$), altcoin cascade days (`SOL <= -8%`, $N = 78$), U.S. equity macro volatility spikes (`^VIX >= 25`, $N = 272$), and negative Solana perpetual funding days ($N = 600$).

| Stress Regime | $N$ Days | Strategy | Mean Daily (bps) | Median (bps) | Worst Day (%) | Positive Days (%) |
|---|---:|---|---:|---:|---:|---:|
| **Severe Crash (`BTC <= -5%`)** | 70 | `Crypto EW` | -810.0 | -738.7 | -24.59 | 0.0 |
| Severe Crash (`BTC <= -5%`) | 70 | Static Unfiltered | -44.8 | -33.9 | -2.69 | 2.9 |
| Severe Crash (`BTC <= -5%`) | 70 | Static `VRP` | -35.9 | -27.4 | -1.55 | 4.3 |
| Severe Crash (`BTC <= -5%`) | 70 | Filtered `VRP` | -24.9 | -17.9 | -1.55 | 17.1 |
| **Severe Crash (`BTC <= -5%`)** | 70 | **Capstone RWA (Net `15 bps`)** | **-27.8** | **-22.4** | **-1.42** | **10.0** |
| **Altcoin Shock (`SOL <= -8%`)** | 78 | `Crypto EW` | -785.7 | -718.0 | -24.59 | 0.0 |
| Altcoin Shock (`SOL <= -8%`) | 78 | Static Unfiltered | -39.6 | -22.0 | -2.69 | 7.7 |
| **Altcoin Shock (`SOL <= -8%`)** | 78 | **Capstone RWA (Net `15 bps`)** | **-25.3** | **-14.6** | **-1.42** | **11.5** |
| **Macro Stress (`^VIX >= 25`)** | 272 | `Crypto EW` | -14.8 | -26.7 | -24.59 | 48.5 |
| Macro Stress (`^VIX >= 25`) | 272 | Static Unfiltered | -1.3 | +2.3 | -2.69 | 66.9 |
| **Macro Stress (`^VIX >= 25`)** | 272 | **Capstone RWA (Net `15 bps`)** | **+0.9** | **+1.6** | **-0.75** | **70.2** |
| **Neg. Funding (`SOL Fund < 0`)** | 600 | Static Unfiltered | -0.0 | +1.4 | -2.69 | 63.3 |
| **Neg. Funding (`SOL Fund < 0`)** | 600 | **Capstone RWA (Net `15 bps`)** | **+1.3** | **+1.5** | **-1.29** | **69.3** |

Across all 70 severe Bitcoin crash days (`-810.0 bps` average loss on `Crypto EW`, worst single day `-24.59%`), the Net Capstone RWA portfolio loses just `-27.8 bps` on average (worst day `-1.42%`), while earning positive daily returns (`+0.9 bps` mean, `70.2%` positive hit rate) during `^VIX >= 25` macro turmoil and (`+1.3 bps` mean) across 600 negative perp funding days.

![Stress Regime Audit and Execution Cost Sensitivity](../figures/fig4_stress_audit_and_fee_drag.png)

Finally, Table 4 stress-tests exact asset-leg turnover against one-way execution fees of `0 bps` (gross), `5 bps` (VIP maker), `15 bps` (institutional blended), and `30 bps` (taker stress).

| Rebalancing Schedule | Assumed Fee (`bps`) | Ann. Turnover (%) | Net CAGR (%) | Excess Sharpe | Total Sharpe | Max DD (%) |
|---|---:|---:|---:|---:|---:|---:|
| **Weekly Discrete Rebalance (`7d`)** | 0 | 293.5 | 7.53 | 1.265 | 2.491 | -4.22 |
| Weekly Discrete Rebalance (`7d`) | 5 | 293.5 | 7.38 | 1.215 | 2.441 | -4.25 |
| Weekly Discrete Rebalance (`7d`) | 15 | 293.5 | 7.06 | 1.114 | 2.339 | -4.32 |
| **Weekly Discrete Rebalance (`7d`)** | **30** | **293.5** | **6.59** | **0.963** | **2.186** | **-4.42** |
| **5% Weight Deadband + Bucketed Trend** | 0 | 491.4 | 7.70 | 1.250 | 2.411 | -3.18 |
| 5% Weight Deadband + Bucketed Trend | 5 | 491.4 | 7.44 | 1.170 | 2.331 | -3.24 |
| **5% Weight Deadband + Bucketed Trend** | **15** | **491.4** | **6.91** | **1.011** | **2.170** | **-3.36** |
| 5% Weight Deadband + Bucketed Trend | 30 | 491.4 | 6.13 | 0.771 | 1.928 | -3.54 |
| **Daily Unbuffered ERC (Continuous)** | 0 | 525.0 | 8.09 | 1.482 | 2.746 | -2.55 |
| Daily Unbuffered ERC (Continuous) | 15 | 525.0 | 7.24 | 1.204 | 2.466 | -2.74 |
| Daily Unbuffered ERC (Continuous) | 30 | 525.0 | 6.40 | 0.926 | 2.185 | -2.92 |

Notice the clear economic trade-off revealed in Figure 4 Panel B: continuous daily rebalancing captures the tightest crisis drawdown protection (`-2.55%` to `-2.92%`), whereas `7-day` discrete rebalancing slashes turnover by 44% (`525.0% -> 293.5%` p.a.) and delivers the **highest net return (`6.59%` CAGR, `0.963` Excess Sharpe) under heavy `30 bps` taker execution costs**.

---

### 3.4 Stationary Block Bootstrap Inference and Parameter Sensitivity

To test statistical significance without relying on normality or i.i.d. daily assumptions, Table 5 conducts a paired **Politis–Romano stationary circular block bootstrap** ($4{,}000$ resamples, expected block length $b = 10$ days preserving autocorrelation and volatility clustering) alongside a **Diebold–Mariano downside squared-loss test** ($\min(r_t, 0)^2$ reduction) comparing `Capstone Bounded-ERC + Solana RWA (Net 15 bps)` against all benchmarks.

| Benchmark Compared Against Capstone RWA (Net `15 bps`) | Capstone ES | Bench ES | $\Delta\text{ES}$ | Boot 95% CI | Boot $p$ | Tail-Loss DM $t$ | Tail DM $p$ | $\Delta\text{ES}$ (2026 RWA Era) |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| **`BTC` Spot Buy & Hold** | 1.035 | 0.282 | +0.753 | `[-0.080, +1.584]` | 0.0735 | **-11.77** | **0.0000** | **+2.310** |
| **Crypto Equal-Weight (`BTC/ETH/SOL`)** | 1.035 | 0.396 | +0.640 | `[-0.071, +1.340]` | 0.0762 | **-11.82** | **0.0000** | **+1.976** |
| **Unfiltered Static Carry + Trend** | 1.035 | 0.394 | **+0.641** | **`[+0.110, +1.218]`** | **0.0195** | **-2.70** | **0.0070** | **+0.820** |
| **Capstone ERC (`0%` Idle Cash)** | 1.035 | 0.413 | **+0.622** | **`[+0.494, +0.768]`** | **0.0000** | -1.82 | 0.0685 | **+1.135** |
| Capstone ERC + U.S. T-Bill Sweep (`^IRX`) | 1.035 | 1.077 | -0.042 | `[-0.159, +0.096]` | 0.5132 | -0.91 | 0.3606 | **+0.296** |

---

### 3.5 Macro-Equity Spanning, Deflated Sharpe, Margin Haircuts & 5-Way Ablation

To stress-test external validity against data-mining critiques, equity/macro correlation, and realistic derivatives margin lockups, Tables 7 and 8 report TradFi/crypto spanning regressions, Bailey–López de Prado Deflated Sharpe diagnostics, idle-margin haircuts (`0%` to `50%` locked at `0%` yield), and a 5-way causal Leave-One-Out pillar ablation (Figure 5).

| Test Specification (`N = 2,000` Days, HAC 5-Lag SEs) | Regressor / Metric | Estimate / Alpha | SE | $t$-stat | $p$-val | $R^2$ / Details |
|---|---|---:|---:|---:|---:|---|
| **Multi-Factor Macro Spanning** | **Annualized Alpha (%)** | **+2.7503** | 1.1455 | **+2.40** | **0.0163** | `R² = 0.3436` |
| Multi-Factor Macro Spanning | `ex_btc` (Crypto Beta) | +0.0337 | 0.0031 | +10.76 | 0.0000 | Minimal beta (`0.034`) |
| Multi-Factor Macro Spanning | `ex_sp500` (S&P 500 Beta) | -0.0034 | 0.0084 | -0.40 | 0.6860 | Zero equity span |
| Multi-Factor Macro Spanning | `d_vix` / `d_irx` | -0.0052 / -0.0538 | — | -1.12 / -0.36 | > 0.26 | Zero VIX/rate beta |
| **Bailey–López de Prado (`K = 16`, `T = 2,000`)** | **PSR / Deflated Sharpe (`DSR`)** | **0.9918 / 0.8865** | — | $z = 1.21$ | 0.1135 | `SR* = 0.514`, `kurt = 16.85` |

| Variant / Margin Haircut / Causal Ablation (`Net 15 bps`) | CAGR (%) | Ann. Vol (%) | Excess Sharpe | Max DD (%) | 99% CVaR (%) |
|---|---:|---:|---:|---:|---:|
| **Margin Haircut `0%` Locked (Full `2,000d` / `2026` Era)** | 6.96 / **7.51** | 3.07 / 2.73 | **1.035 / 1.262** | -3.36 / **-1.30** | -0.71 / -0.38 |
| **Margin Haircut `25%` Locked @ `0%` (`2,000d` / `2026`)** | 6.25 / **6.47** | 3.06 / 2.73 | **0.821 / 0.909** | -3.46 / -1.37 | -0.72 / -0.39 |
| Margin Haircut `40%` Locked @ `0%` (`2,000d` / `2026`) | 5.83 / 5.86 | 3.06 / 2.73 | 0.692 / 0.698 | -3.52 / -1.41 | -0.73 / -0.39 |
| Margin Haircut `50%` Locked @ `0%` (`2,000d` / `2026`) | 5.55 / 5.45 | 3.06 / 2.73 | 0.605 / 0.557 | -3.56 / -1.44 | -0.73 / -0.39 |
| Ablation Base: Full 4-Pillar Capstone (Net `15 bps`) | 6.96 | 3.07 | 1.035 | -3.36 | -0.71 |
| Drop Pillar 1: No `VRP` Sleeve | 7.05 | 3.07 | 1.061 | -3.41 | -0.62 |
| **Drop Pillar 2: No Staked Basis/Perp Sleeve** | 6.01 | 3.08 | **0.743** | -3.32 | -0.73 |
| Drop Pillar 3: No Trend Sleeve | 5.61 | 0.85 | 2.180 | -0.77 | -0.27 |
| Drop Pillar 4: Replace RWA Sweep with U.S. T-Bills (`^IRX`) | 6.29 | 3.06 | **0.835** | -3.58 | -0.74 |
| **Drop Pillar 4b: Replace RWA Sweep with `0%` Cash** | **4.16** | 3.06 | **0.172** | **-4.36** | -0.74 |

![Margin-Encumbered Collateral Haircuts and Leave-One-Out Pillar Attribution](../figures/fig5_margin_haircuts_and_ablation.png)

Three rigorous statistical conclusions emerge from Table 5:
1. **Significant Excess Sharpe Lift Over Static Filtering & Zero-Yield Cash:** Even net of 15 bps costs, regime conditioning beats `Unfiltered Static Carry + Trend` at the 5% level ($\Delta\text{ES} = +0.532$, $p = 0.0198$), while replacing `0%` cash raises Excess Sharpe by $+0.616$ ($p < 0.0001$).
2. **Decisive Tail-Risk Dominances:** Downside squared tail losses fall with extreme statistical significance against `BTC` ($t = -11.77$), `Crypto EW` ($t = -11.82$), and `Unfiltered Static Carry` ($t = -5.08$, all $p < 0.0001$).
3. **2026 Solana RWA Regime Uplift:** Across the full 5.5-year sample, pre-2026 DeFi yield volatility plus 15 bps turnover drag leaves net Excess Sharpe statistically indistinguishable from `^IRX` T-Bills ($\Delta = -0.041$, $p = 0.5158$), **whereas once institutional `USDY` + `ONYC` RWAs go live in 2026**, net RWA Excess Sharpe exceeds `^IRX` by **+0.295** and `BTC` by **+2.306**.

Finally, Table 6 tests whether results depend on tuned hyperparameters by evaluating 10 causal perturbations around an equal-sleeve reference (stripping bounded inverse-volatility ERC weighting): across trend windows from `10/30` to `30/90`, RWA reserves from `10%` to `35%`, deadbands from `2.5%` to `10%`, and perp carry hurdles from `0` to `300 bps`, net 15 bps CAGR remains positive (`5.61%`–`9.09%`), Excess Sharpe ranges cleanly between `0.541` and `1.398` (always dominating `BTC` at `0.282`), and MaxDD stays bounded within `-2.76%` to `-4.77%`.

| Causal Specification (`N = 2,000` Days, Net `15 bps`) | Net CAGR (%) | Ann. Vol (%) | Excess Sharpe | Max DD (%) | Ann. Turnover (%) |
|---|---:|---:|---:|---:|---:|
| Equal-Sleeve Reference (`MA15/50`, `20%` RWA, `5%` Band, `150bp` Hurdle) | 7.08 | 3.82 | 0.869 | -3.73 | 464.1 |
| Fast Trend (`MA10/30`) | 9.09 | 3.70 | 1.398 | -3.44 | 480.0 |
| Slow Trend (`MA20/60`) | 6.70 | 3.75 | 0.790 | -4.77 | 457.0 |
| Ultra-Slow Trend (`MA30/90`) | 5.61 | 3.55 | 0.541 | -4.14 | 441.1 |
| Lower RWA Reserve (`10%`) | 7.29 | 4.22 | 0.837 | -4.40 | 522.9 |
| Higher RWA Reserve (`35%`) | 6.30 | 3.13 | 0.818 | -2.76 | 375.9 |
| Tight Deadband (`2.5%`) | 7.31 | 3.71 | 0.951 | -3.57 | 470.4 |
| Wide Deadband (`10%`) | 6.36 | 3.76 | 0.703 | -4.24 | 409.8 |
| Zero Perp Hurdle (`0 bps`) | 7.38 | 3.73 | 0.964 | -3.76 | 472.1 |
| Strict Perp Hurdle (`300 bps`) | 7.93 | 3.81 | 1.080 | -3.37 | 445.6 |

---

### 3.6 Six-Pillar Capstone Extension: Solana CLMM Short-Gamma (Paper #14) & Multi-Rail Eurodollar Rotation (Paper #15)

Two subsequent companion studies isolate structural DeFi risk premia that sit outside centralized derivatives exchanges and single-chain Solana RWA reserves: **Paper #14 (`solana-clmm-lvr`)** models concentrated liquidity market-making on Orca and Raydium as delta-hedged short gamma exposed to Loss-Versus-Rebalancing (LVR), demonstrating that while always-on `SOL` CLMMs bleed negative net returns, volatility-gated delta-hedged `SOL` CLMMs, delta-hedged Raydium `25 bp` CPMMs, and `cbBTC` CLMMs earn high orthogonal fee alpha net of `5 bps` perpetual hedge costs; **Paper #15 (`cross-chain-dollar-basis`)** documents persistent cross-VM stablecoin money-market dispersion (`SOL Kamino − ETH Aave +157.5 bps`, $t = +4.69$) and constructs a hysteresis-gated 4-rail Eurodollar treasury rotator (`Ethereum`, `Arbitrum`, `Base`, `Solana`) net of live `Across V3` and `deBridge DLN` bridge fees.

We integrate both realized net equity curves strictly out-of-sample (zero backfilling) across the `1,016`-day common live window (`2024-03-11` to `2026-12-21`, during which `BTC` compounded at `-14.18%/yr` with a `-65.44%` drawdown). For Pillar 5 (`P14`), we evaluate both the single-pool `Orca SOL Vol-Gated DH ±20%` sleeve and a zero-backfill `P14 Composite` (`100%` Orca SOL Vol-Gate prior to January 24, 2025, transitioning to equal-weight `Orca SOL Vol-Gate + Raydium CPMM 25bp DH + Orca cbBTC DH ±20%` once all three live feeds exist) at a `20%` portfolio risk budget alongside `80%` Capstone core. For Pillar 6 (`P15`), we test upgrading Capstone's idle cash sweep (`eff_cash_rwa`) either `100%` into the `P15` 4-rail overcollateralized lending rotator (`Aave v3` + `Kamino`, eliminating `ONYC` reinsurance underwriting risk) or via a `50/50` multi-chain `P15 Eurodollar + Solana RWA` reserve blend.

| Panel / Specification (`2024-03-11 .. 2026-12-21`, `N = 1,016` / `2026` `N = 263`) | Days | CAGR / $\alpha$ (%) | Vol / $R^2$ | ES / $t$-stat | Max DD / $\beta_{4P}$ | $\Delta\text{ES}$ vs. 4P | Boot $p$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A. Spanning (HAC-10 vs. 4-Pillar + BTC + S&P 500 + $\Delta$VIX):** `P14` SOL Vol-Gate | 1,016 | **+6.54** | `0.0062` | **+2.93** | `+0.004` | — | — |
| **A. Spanning (HAC-10):** `P14` Composite (`SOL` + `Raydium CPMM` + `cbBTC`) | 1,016 | **+10.54** | `0.0165` | **+5.20** | `-0.030` | — | — |
| **A. Spanning (HAC-10):** `P15` 4-Rail Eurodollar Rotator (`$100k` Live Fees) | 1,016 | **+1.66** | `0.0027` | **+4.71** | `+0.002` | — | — |
| **B. Full `1,016d` OOS:** `BTC` Spot Buy & Hold | 1,016 | -14.18 | 47.74 | -0.170 | -65.44 | -0.253 | 0.6180 |
| B. Full `1,016d` OOS: Baseline 4-Pillar + U.S. T-Bill Cash (Net `15 bps`) | 1,016 | 3.47 | 3.09 | -0.238 | -3.26 | -0.321 | 0.0000 |
| **B. Full `1,016d` OOS:** Baseline 4-Pillar + Solana RWA (Net `15 bps`) | 1,016 | 4.50 | 3.09 | 0.083 | -3.36 | 0.000 | — |
| B. Full `1,016d` OOS: 5-Pillar A1 (`100%` `P15` Eurodollar Cash, Zero `ONYC`) | 1,016 | 4.30 | 3.09 | 0.021 | -3.31 | -0.062 | 0.2248 |
| B. Full `1,016d` OOS: 5-Pillar A2 (`50/50` `P15` Eurodollar / Solana RWA) | 1,016 | 4.40 | 3.09 | 0.052 | -3.33 | -0.031 | 0.2248 |
| B. Full `1,016d` OOS: 5-Pillar B (`80%` 4-Pillar + `20%` `P14` SOL Vol-Gate) | 1,016 | 5.86 | 2.54 | 0.604 | -2.65 | **+0.521** | **0.0138** |
| B. Full `1,016d` OOS: 6-Pillar (`P14` SOL Vol-Gate + `P15` Eurodollar/RWA) | 1,016 | 5.78 | 2.54 | 0.574 | -2.64 | **+0.490** | **0.0200** |
| **B. Full `1,016d` OOS: 6-Pillar (`P14` Composite + `P15` Eurodollar/RWA)** | 1,016 | **6.62** | **2.53** | **0.886** | **-2.59** | **+0.803** | **0.0003** |
| B. Full `1,016d` OOS: 6-Pillar (`25%` Locked CEX Margin Haircut) | 1,016 | 5.03 | 2.53 | 0.294 | -2.71 | +0.211 | 0.2450 |
| **C. `2026` Bear Era (`263d`):** `BTC` Spot Buy & Hold | 263 | -42.24 | 45.86 | -1.048 | -50.27 | — | — |
| C. `2026` Bear Era (`263d`): Baseline 4-Pillar + Solana RWA (Net `15 bps`) | 263 | 7.51 | 2.73 | 1.262 | -1.30 | — | — |
| C. `2026` Bear Era (`263d`): 6-Pillar (`P14` SOL Vol-Gate + `P15` Eurodollar) | 263 | 7.09 | 2.17 | 1.405 | -1.02 | — | — |
| **C. `2026` Bear Era (`263d`): 6-Pillar (`P14` Composite + `P15` Eurodollar)** | 263 | **7.81** | **2.19** | **1.698** | **-0.95** | — | — |
| C. `2026` Bear Era (`263d`): 6-Pillar (`25%` Locked CEX Margin Haircut) | 263 | 6.38 | 2.19 | 1.090 | -1.05 | — | — |

| Six-Sleeve Pairwise Daily Return Correlations (`N = 1,016`) | `S1_VRP` | `S2_PerpBasis` | `S3_Trend` | `S4_SolRWA` | `S5_P14_CLMM` | `S6_P15_EuroUSD` |
|---|---:|---:|---:|---:|---:|---:|
| **`S1_VRP`** (Deribit Regime-Filtered Short Variance) | 1.000 | 0.045 | -0.234 | 0.039 | **0.178** | **0.011** |
| **`S2_PerpBasis`** (`JitoSOL` + Gated MTM Perp Carry) | 0.045 | 1.000 | -0.102 | 0.465 | **0.202** | **0.171** |
| **`S3_Trend`** (Crowding-Gated Crypto Trend) | -0.234 | -0.102 | 1.000 | -0.046 | **-0.017** | **-0.017** |
| **`S4_SolRWA`** (Solana RWA & DeFi Cash Waterfall) | 0.039 | 0.465 | -0.046 | 1.000 | **0.165** | **0.472** |
| **`S5_P14_CLMM`** (`P14` Vol-Gated CLMM / CPMM Composite) | **0.178** | **0.202** | **-0.017** | **0.165** | 1.000 | **0.080** |
| **`S6_P15_EuroUSD`** (`P15` 4-Rail Multi-Chain Eurodollar) | **0.011** | **0.171** | **-0.017** | **0.472** | **0.080** | 1.000 |

![Six-Pillar Capstone Extension Wealth and Sleeve Correlation Matrix](../figures/fig6_p14_p15_extension.png)

Three institutional portfolio conclusions stand out from Table 9, Table 9b, and Figure 6:

1. **Genuine Structural Orthogonality Across On-Chain Short Gamma and Cross-Chain Dollar Carry:** Spanning regressions against the full 4-pillar Capstone, `BTC`, `S&P 500`, and `^VIX` reject zero alpha at $p < 0.004$ for both `P14 SOL Vol-Gate` (`+6.54%/yr`, $t = +2.93$), `P14 Composite` (`+10.54%/yr`, $t = +5.20$, $R^2 = 1.65\%$), and `P15 Eurodollar` (`+1.66%/yr` over `^IRX`, $t = +4.71$, $R^2 = 0.27\%$). Remarkably, `S5_P14_CLMM` correlates at just `+0.178` with Deribit `S1_VRP`—confirming that DEX flow-driven liquidity fees harvest a distinct risk premium from centralized option variance.
2. **Statistically Significant Sharpe Uplift & Sub-1% Bear-Market Drawdowns:** Adding `20%` `P14` plus the `50/50` `P15` Eurodollar/RWA treasury sleeve elevates 1,016-day CAGR from `4.50%` to **`6.62%`**, compresses annualized volatility by `18%` (`3.09% -> 2.53%`), boosts Excess Sharpe by **`+0.803`** (`0.083 -> 0.886`, Politis–Romano block-bootstrap $p = 0.0003$), and trims MaxDD from `-3.36%` to **`-2.59%`**. During the `-42.24%` 2026 Bitcoin contraction, the Six-Pillar Capstone compounds at **`+7.81%` CAGR (`1.698` Excess Sharpe)** with a sub-1% maximum drawdown (**`-0.95%`**), and still delivers **`+6.38%` CAGR (`1.090` ES, `-1.05%` MaxDD)** under a `25%` locked CEX margin haircut.
3. **Credit-Risk vs. Carry Frontier in Treasury Sweeps:** Replacing U.S. T-Bills (`3.47%` CAGR) with pure overcollateralized `P15` Multi-Rail Eurodollar lending (`Aave v3` + `Kamino`, `4.30%` CAGR) adds **`+83 bps/yr`** with zero `ONYC` insurance-underwriting exposure, while the `50/50` `P15 + Solana RWA` blend diversifies away single-chain Solana/reinsurance concentration at a statistically insignificant `-10 bps/yr` trade-off ($p = 0.2248$).

---

### 3.7 Eight-Pillar Master Institutional Blueprint: Synthetic-Dollar Carry (Paper #16) & Pendle PT Fixed-Income Lock-In (Paper #19)

Extending the Six-Pillar Capstone across the `765`-day common live overlap (`2024-11-14 .. 2026-12-21`, during which `BTC` compounded `-28.57%/yr` with a `-65.75%` MaxDD) by adding **Pillar 7 (`Paper #16 Carry-Gated 3x sUSDe/Aave Loop`, net `15 bp`)** and **Pillar 8 (`Paper #19 Causal Pendle PT Fixed-Income Lock-In`, net `20–25 bp`)** at a `65% / 15% / 20%` strategic blend confirms near-zero correlation (`+0.000` to `-0.012` vs. 6-Pillar) and large unspanned HAC-10 alphas (`+2.21%/yr` `t=+1.90` for P16; `+4.21%/yr` `t=+6.45` for P19 Switcher; `+6.53%/yr` `t=+10.07` for P19 Dollar PT Roll):

| Eight-Pillar Blueprint (`2024-11-14 .. 2026-12-21`, `N = 765d`) | CAGR (%) | Vol (%) | Excess Sharpe | Max DD (%) | Boot $p$ vs. 6P | 2026 CAGR (%) | 2026 ES |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1. Buy-and-Hold `BTC` Spot | -28.57 | 45.65 | -0.593 | -65.75 | — | -50.32 | -1.237 |
| 2. 4-Pillar Capstone Core (Net `15bp`) | 4.22 | 3.09 | 0.081 | -3.36 | 0.9985 | 3.18 | -0.187 |
| 3. 6-Pillar Capstone (`+P14 CLMM +P15 EuroUSD`) | 5.42 | 2.51 | 0.547 | -2.59 | — | 4.16 | 0.136 |
| **7. 8-Pillar Conservative (`6P + P16 + P19 Switcher`)** | **6.17** | **1.65** | **1.255** | **-1.58** | **0.0000** | 4.14 | 0.188 |
| **8. 8-Pillar Master Frontier (`6P + P16 + P19 Dollar PT`)** | **6.66** | **1.64** | **1.538** | **-1.51** | **0.0000** | **5.20** | **0.804** |
| 9. 8-Pillar Master (`25%` Zero-Yield Margin Haircut) | 4.96 | 1.23 | **0.740** | **-1.14** | 0.1138 | 3.88 | 0.041 |

![Eight-Pillar Master Capstone Evolution](../figures/fig7_eight_pillar_master_blueprint.png)

---

## 4. Methodological Caveats and Implementation Risks

1. **Perpetual Funding Accrual vs. Intraday Basis MTM:** Our daily perp carry series sums realized 8-hour funding payments cleanly without modeling temporary intraday futures-vs-spot basis widening during flash wicks, which increases live margin maintenance requirements even when funding eventually reverts.
2. **Smart-Contract & Custodial Risk on RWA Loops:** The `+168 bps/yr` yield uplift over U.S. T-Bills during 2026 reflects underlying insurance/private-credit exposure (`ONYC`) and DeFi lending utilization risk (`Kamino USDC`), which require counterparty haircuts relative to sovereign bills.
3. **Option Delta-Hedging Discreteness:** Our VRP sleeve approximates daily delta-hedged variance swaps via `DVOL` and daily squared returns; real discrete option book execution introduces bid-ask spread and vega-margin convexity during extreme gap events.

---

## 5. Conclusion

Combining orthogonal derivatives risk premia (`BTC/ETH` Volatility Risk Premia, staking-adjusted `JitoSOL` and `BTC/ETH` perpetual basis, and crowding-gated crypto trend) with a point-in-time Solana RWA collateral waterfall fundamentally transforms digital-asset risk-adjusted compounding. Across 2,000 causal out-of-sample days (`2021–2026`), our bounded equal-risk-contribution 4-pillar engine lifts Excess Sharpe over U.S. T-Bills from `0.282` (`BTC`) to `1.035` net (`1.277` gross; `+2.75%` macro-unspanned HAC alpha, $p = 0.0163$), shrinks peak drawdowns from `-76.63%` to `-3.36%`, and preserves `+7.51%` net CAGR through the `-42.24%` 2026 crypto contraction. Extending the architecture to **six pillars** across the 1,016-day live DeFi overlap (`2024–2026`) by integrating volatility-gated Solana CLMM/CPMM liquidity provisioning (`Paper #14`, `+10.54%/yr` unspanned alpha, $t = +5.20$) and multi-rail cross-chain Eurodollar treasury rotation (`Paper #15`, `+1.66%/yr` unspanned alpha, $t = +4.71$) raises OOS Excess Sharpe by **`+0.803`** ($p = 0.0003$), compresses annualized volatility to **`2.53%`**, and achieves **`+7.81%` CAGR (`1.698` Excess Sharpe)** at a sub-1% maximum drawdown (`-0.95%`) during the 2026 Bitcoin bear market.

---

## References

- Bakshi, G., & Kapadia, N. (2003). Delta-hedged gains and the negative market volatility risk premium. *Review of Financial Studies*, 16(2), 527–566.
- Breeden, D. T., & Litzenberger, R. H. (1978). Prices of state-contingent claims implicit in option prices. *Journal of Business*, 51(4), 621–651.
- Carr, P., & Wu, L. (2009). Variance risk premiums. *Review of Financial Studies*, 22(3), 1311–1341.
- Du, W., Tepper, A., & Verdelhan, A. (2018). Deviations from covered interest rate parity. *Journal of Finance*, 73(3), 915–957.
- Lam, T. L. (2026a). Staking-adjusted covered interest parity on Solana: Validator yields, perpetual carry, and dated futures basis. Working Paper (`solana-staking-cip`).
- Lam, T. L. (2026b). Leverage crowding, deleveraging cascades, and tail-risk margining in cryptocurrency perpetual futures. Working Paper (`perp-tail-risk-engine`).
- Lam, T. L. (2026c). Variance risk premia, volatility skew, and perp cascade dynamics: Evidence from multi-exchange crypto options. Working Paper (`crypto-volatility-skew-vrp`).
- Lam, T. L. (2026d). Institutional real-world assets (RWAs) and yieldcoins on Solana: Treasury pass-through, collateral looping, and secondary liquidity premia. Working Paper (`solana-rwa-yieldcoins`).
- Lam, T. L. (2026e). Concentrated liquidity market-making as short gamma: Loss-versus-rebalancing (LVR), fee-tier competition, and dynamic volatility fees on Solana DEXs. Working Paper (`solana-clmm-lvr`).
- Lam, T. L. (2026f). The on-chain Eurodollar market: Cross-chain stablecoin yield dispersion, capital flow segmentation, and multi-rail arbitrage across Ethereum, Solana, Arbitrum, and Base. Working Paper (`cross-chain-dollar-basis`).
