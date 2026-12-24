"""
Step 2c (Capstone Paper #11 Six-Pillar Extension):
Integrates Paper #14 (Solana CLMM Short-Gamma / Vol-Gated Delta-Hedged CLMM & Delta-Hedged Raydium CPMM / cbBTC CLMM)
and Paper #15 (The On-Chain Eurodollar Market: Hysteresis-Gated 4-Rail Multi-Chain Treasury Rotation, net of live Across+deBridge fees)
into the causal Capstone cross-market factor allocation framework.

Generates:
  - data/processed/capstone_6pillar_panel.csv
  - data/tables/table9_p14_p15_capstone_extension.csv
  - data/tables/table9b_six_sleeve_correlations.csv
  - figures/fig6_p14_p15_extension.png (and paper/arxiv/figures/fig6_p14_p15_extension.png)
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
FIG_DIR = ROOT / "figures"
ARXIV_FIG_DIR = ROOT / "paper" / "arxiv" / "figures"
ARXIV_FIG_DIR.mkdir(parents=True, exist_ok=True)

ANN = 365.0


def stationary_bootstrap_indices(n: int, avg_block: int = 10, n_boot: int = 4000, seed: int = 2026) -> np.ndarray:
    rng = np.random.default_rng(seed)
    p_stop = 1.0 / avg_block
    idx = np.empty((n_boot, n), dtype=np.int32)
    cur = rng.integers(0, n, size=n_boot)
    idx[:, 0] = cur
    for t in range(1, n):
        jump = rng.random(n_boot) < p_stop
        new_starts = rng.integers(0, n, size=n_boot)
        cur = np.where(jump, new_starts, (cur + 1) % n)
        idx[:, t] = cur
    return idx


def calc_dsr(rets_ex: np.ndarray, k_trials: int = 22) -> tuple[float, float]:
    n = len(rets_ex)
    sr_daily = float(rets_ex.mean() / rets_ex.std(ddof=1)) if rets_ex.std(ddof=1) > 0 else 0.0
    sr_ann = sr_daily * math.sqrt(ANN)
    skew = float(stats.skew(rets_ex))
    kurt = float(stats.kurtosis(rets_ex, fisher=False))  # non-excess kurtosis
    # Bailey & Lopez de Prado (2014) expected max SR across K trials
    emc = 0.5772156649
    sr0_daily = (
        math.sqrt(1.0 / n) * ((1.0 - emc) * stats.norm.ppf(1.0 - 1.0 / k_trials) + emc * stats.norm.ppf(1.0 - 1.0 / (k_trials * math.e)))
        if k_trials > 1
        else 0.0
    )
    denom = math.sqrt(max((1.0 - skew * sr_daily + ((kurt - 1.0) / 4.0) * (sr_daily ** 2)) / max(n - 1, 1), 1e-12))
    psr = float(stats.norm.cdf(sr_daily / denom))
    dsr = float(stats.norm.cdf((sr_daily - sr0_daily) / denom))
    return psr, dsr


def port_stats(r: pd.Series, rf: pd.Series) -> dict:
    r = r.dropna()
    rf_a = rf.reindex(r.index).ffill().bfill()
    ex = r - rf_a
    n = len(r)
    eq = (1.0 + r).cumprod()
    cagr = (eq.iloc[-1] ** (ANN / n) - 1.0) * 100.0
    vol = float(r.std(ddof=1) * math.sqrt(ANN) * 100.0)
    es = float((ex.mean() / ex.std(ddof=1)) * math.sqrt(ANN)) if ex.std(ddof=1) > 0 else 0.0
    tot_sr = float((r.mean() / r.std(ddof=1)) * math.sqrt(ANN)) if r.std(ddof=1) > 0 else 0.0
    dd = (eq / eq.cummax() - 1.0).min() * 100.0
    q01 = np.quantile(r, 0.01)
    cvar99 = float(r[r <= q01].mean() * 100.0)
    psr, dsr = calc_dsr(ex.to_numpy(), k_trials=22)
    return {
        "n_days": n,
        "cagr_pct": round(cagr, 2),
        "ann_vol_pct": round(vol, 2),
        "excess_sharpe": round(es, 3),
        "total_sharpe": round(tot_sr, 3),
        "max_dd_pct": round(float(dd), 2),
        "cvar99_pct": round(cvar99, 2),
        "psr": round(psr, 4),
        "dsr_k22": round(dsr, 4),
    }


def main() -> None:
    base = pd.read_csv(PROC_DIR / "cross_market_backtest_panel.csv").sort_values("date").reset_index(drop=True)
    base["d_vix"] = base["vix_close"].diff().fillna(0.0)
    base["ret_sp500"] = base["ret_sp500"].fillna(0.0)
    p14 = pd.read_csv(RAW_DIR / "p14_clmm_daily_curves.csv")
    p15 = pd.read_csv(RAW_DIR / "p15_eurodollar_daily_curves.csv")

    # Compute exact realized daily returns from Paper #14 & Paper #15 equity curves
    p14_r = pd.DataFrame({"date": p14["date"]})
    p14_r["ret_p14_sol_volgate"] = p14["Orca CLMM Delta-Hedged ±20% + Vol-Gate"].pct_change()
    p14_r["ret_p14_ray_cpmm_dh"] = p14["Raydium CPMM 25bp Delta-Hedged (x*y=k, 2025-26)"].pct_change()
    p14_r["ret_p14_cbbtc_dh20"] = p14["Orca cbBTC CLMM Delta-Hedged ±20% (5bp)"].pct_change()

    p15_r = pd.DataFrame({"date": p15["date"]})
    p15_r["ret_p15_eurodollar_100k"] = p15["4-Rail Hysteresis Rotator ($100k Across+deBridge)"].pct_change()
    p15_r["ret_p15_eurodollar_1m"] = p15["4-Rail Hysteresis Rotator ($1M Whale Ticket)"].pct_change()
    p15_r["ret_p15_evm_across"] = p15["EVM-Only Hysteresis Rotator ($100k Across)"].pct_change()

    # Merge on exact common OOS 6-pillar window (2024-03-11 .. 2026-12-21, N ~ 1,016 days)
    df = base.merge(p14_r, on="date", how="inner").merge(p15_r, on="date", how="inner")

    df = df.dropna(subset=["ret_p14_sol_volgate", "ret_p15_eurodollar_100k", "port_capstone_rwa_net_15bps"]).sort_values("date").reset_index(drop=True).copy()
    rf = df["irx_daily"]

    # Build zero-backfill P14 composite sleeve:
    # - 2024-03 .. 2025-01-23: 100% Orca SOL Vol-Gated DH +-20% (live since Nov 2023)
    # - 2025-01-24 onward: Equal-weight blend of live Paper #14 strategies (Orca SOL Vol-Gate, Raydium CPMM 25bp DH, Orca cbBTC DH +-20%)
    has_tri = df["ret_p14_ray_cpmm_dh"].notna() & df["ret_p14_cbbtc_dh20"].notna()
    ret_p14_composite = np.where(
        has_tri,
        (df["ret_p14_sol_volgate"] + df["ret_p14_ray_cpmm_dh"] + df["ret_p14_cbbtc_dh20"]) / 3.0,
        df["ret_p14_sol_volgate"],
    )

    # 1. Construct 5-Pillar and 6-Pillar Causal Portfolios using Capstone's exact idle-cash fraction `eff_cash_rwa`
    if "eff_cash_rwa" in df.columns:
        w_cash = df["eff_cash_rwa"].clip(0.0, 1.0)
    else:
        denom = df["rwa_sweep_daily"].replace(0, np.nan)
        w_cash = ((df["port_capstone_rwa_gross"] - df["port_capstone_zero_cash"]) / denom).clip(0.0, 1.0).ffill().bfill().fillna(0.55)

    # Exact 15 bps transaction-cost series already applied to Capstone 4-Pillar
    fee_15bp = df["port_capstone_rwa_gross"] - df["port_capstone_rwa_net_15bps"]
    port_4p_tbill_net15 = df["port_capstone_tbill"] - fee_15bp
    port_5p_p15_eurodollar_only = df["port_capstone_rwa_net_15bps"] + w_cash * (df["ret_p15_eurodollar_100k"] - df["rwa_sweep_daily"])
    port_5p_p15_rwa_blend = df["port_capstone_rwa_net_15bps"] + w_cash * (0.5 * (df["ret_p15_eurodollar_100k"] + df["rwa_sweep_daily"]) - df["rwa_sweep_daily"])
    port_5p_p14_sol_clmm = 0.80 * df["port_capstone_rwa_net_15bps"] + 0.20 * df["ret_p14_sol_volgate"]
    port_6p_integrated_sol = 0.80 * port_5p_p15_rwa_blend + 0.20 * df["ret_p14_sol_volgate"]
    port_6p_integrated_comp = 0.80 * port_5p_p15_rwa_blend + 0.20 * ret_p14_composite
    cash_drag_25 = 0.25 * (0.5 * (df["ret_p15_eurodollar_100k"] + df["rwa_sweep_daily"]))
    port_6p_haircut25 = port_6p_integrated_comp - cash_drag_25

    new_cols = pd.DataFrame(
        {
            "ret_p14_composite": ret_p14_composite,
            "implied_cash_weight": w_cash,
            "port_4p_tbill_net_15bps": port_4p_tbill_net15,
            "port_5p_p15_eurodollar_only": port_5p_p15_eurodollar_only,
            "port_5p_p15_rwa_blend": port_5p_p15_rwa_blend,
            "port_5p_p14_sol_clmm": port_5p_p14_sol_clmm,
            "port_6p_integrated_sol": port_6p_integrated_sol,
            "port_6p_integrated_comp": port_6p_integrated_comp,
            "port_6p_haircut25": port_6p_haircut25,
        },
        index=df.index,
    )
    df = pd.concat([df, new_cols], axis=1)
    df.to_csv(PROC_DIR / "capstone_6pillar_panel.csv", index=False)

    # 2. Spanning Regressions (HAC-10): Do Paper #14 & Paper #15 deliver unspanned alpha over 4-Pillar Capstone + BTC + S&P500 + VIX?
    span_rows = []
    X_span = pd.DataFrame(
        {
            "ex_cap4": df["port_capstone_rwa_net_15bps"] - rf,
            "ex_btc": df["ret_btc"] - rf,
            "ex_sp500": df["ret_sp500"] - rf,
            "d_vix": df["d_vix"],
        }
    )
    for lbl, col in [
        ("Spanning: P14 Orca SOL Vol-Gated CLMM vs 4-Pillar+Macro", "ret_p14_sol_volgate"),
        ("Spanning: P14 Composite (SOL+CPMM+cbBTC) vs 4-Pillar+Macro", "ret_p14_composite"),
        ("Spanning: P15 4-Rail Eurodollar ($100k) vs 4-Pillar+Macro", "ret_p15_eurodollar_100k"),
    ]:
        y_ex = df[col] - rf
        m = sm.OLS(y_ex, sm.add_constant(X_span)).fit(cov_type="HAC", cov_kwds={"maxlags": 10})
        alpha_ann = float(m.params["const"] * ANN * 100.0)
        t_a = float(m.tvalues["const"])
        p_a = float(m.pvalues["const"])
        span_rows.append(
            {
                "section": "A_Spanning_vs_4Pillar",
                "variant": lbl,
                "n_days": len(df),
                "cagr_pct": round(alpha_ann, 2),  # annualized unspanned alpha (%)
                "ann_vol_pct": round(float(m.rsquared), 4),  # R2
                "excess_sharpe": round(t_a, 2),  # HAC t-stat on alpha
                "total_sharpe": round(p_a, 5),  # p-val on alpha
                "max_dd_pct": round(float(m.params["ex_cap4"]), 3),  # beta on 4-pillar
                "cvar99_pct": round(float(m.params["ex_btc"]), 4),  # beta on BTC
                "psr": np.nan,
                "dsr_k22": np.nan,
                "boot_delta_es_vs_4p": np.nan,
                "boot_p_vs_4p": np.nan,
            }
        )

    # 3. Portfolio Comparison + Politis-Romano Block Bootstrap vs 4-Pillar Baseline (Full 1,016d & 2026 Era)
    idx_boot = stationary_bootstrap_indices(len(df), avg_block=10, n_boot=4000, seed=2026)
    base_ex = (df["port_capstone_rwa_net_15bps"] - rf).to_numpy()
    base_es_pt = float((base_ex.mean() / base_ex.std(ddof=1)) * math.sqrt(ANN))
    b_mu = base_ex[idx_boot].mean(axis=1)
    b_sd = base_ex[idx_boot].std(axis=1, ddof=1)
    base_es_boot = np.where(b_sd > 0, (b_mu / b_sd) * math.sqrt(ANN), 0.0)

    comp_specs = [
        ("B_Full_1016d", "BTC Spot Buy & Hold (2024-03..2026-12)", df["ret_btc"]),
        ("B_Full_1016d", "Baseline 4-Pillar Capstone + T-Bill Cash (Net 15bp)", df["port_4p_tbill_net_15bps"]),
        ("B_Full_1016d", "Baseline 4-Pillar Capstone + Solana RWA (Net 15bp)", df["port_capstone_rwa_net_15bps"]),
        ("B_Full_1016d", "5-Pillar A1: Capstone + P15 Eurodollar Cash (100%)", df["port_5p_p15_eurodollar_only"]),
        ("B_Full_1016d", "5-Pillar A2: Capstone + P15 Eurodollar/RWA 50/50", df["port_5p_p15_rwa_blend"]),
        ("B_Full_1016d", "5-Pillar B: Capstone + 20% P14 Vol-Gated SOL CLMM", df["port_5p_p14_sol_clmm"]),
        ("B_Full_1016d", "6-Pillar Capstone (P14 SOL Vol-Gate + P15 Eurodollar)", df["port_6p_integrated_sol"]),
        ("B_Full_1016d", "6-Pillar Capstone (P14 Composite + P15 Eurodollar)", df["port_6p_integrated_comp"]),
        ("B_Full_1016d", "6-Pillar Capstone (25% Locked CEX Margin Haircut)", df["port_6p_haircut25"]),
    ]
    rows = list(span_rows)
    for sec, lbl, ser in comp_specs:
        st = port_stats(ser, rf)
        t_ex = (ser - rf).to_numpy()
        t_es_pt = float((t_ex.mean() / t_ex.std(ddof=1)) * math.sqrt(ANN)) if t_ex.std(ddof=1) > 0 else 0.0
        t_mu = t_ex[idx_boot].mean(axis=1)
        t_sd = t_ex[idx_boot].std(axis=1, ddof=1)
        t_boot = np.where(t_sd > 0, (t_mu / t_sd) * math.sqrt(ANN), 0.0)
        diff_pt = t_es_pt - base_es_pt
        diff_b = t_boot - base_es_boot
        if abs(diff_pt) < 1e-9:
            p_b = np.nan
            diff_pt = 0.0
        else:
            p_b = round(float(np.mean(np.abs(diff_b - diff_b.mean()) >= abs(diff_pt))), 4)
        rows.append(
            {
                "section": sec,
                "variant": lbl,
                **st,
                "boot_delta_es_vs_4p": round(diff_pt, 3),
                "boot_p_vs_4p": p_b,
            }
        )

    # Panel C: 2026 Bear-Market Stress Era (2026-04-03 .. 2026-12-21, N = 263d)
    sub26 = df[df["date"] >= "2026-04-03"].copy()
    rf26 = sub26["irx_daily"]
    for lbl, col in [
        ("2026 Era: BTC Spot Buy & Hold", "ret_btc"),
        ("2026 Era: Baseline 4-Pillar Capstone + RWA (Net 15bp)", "port_capstone_rwa_net_15bps"),
        ("2026 Era: 5-Pillar + P15 Eurodollar/RWA Blend", "port_5p_p15_rwa_blend"),
        ("2026 Era: 6-Pillar Capstone (P14 SOL + P15 Eurodollar)", "port_6p_integrated_sol"),
        ("2026 Era: 6-Pillar Capstone (P14 Composite + P15)", "port_6p_integrated_comp"),
        ("2026 Era: 6-Pillar Capstone (25% Margin Haircut)", "port_6p_haircut25"),
    ]:
        st26 = port_stats(sub26[col], rf26)
        rows.append(
            {
                "section": "C_2026_Bear_Era",
                "variant": lbl,
                **st26,
                "boot_delta_es_vs_4p": np.nan,
                "boot_p_vs_4p": np.nan,
            }
        )

    t9 = pd.DataFrame(rows)
    t9.to_csv(TAB_DIR / "table9_p14_p15_capstone_extension.csv", index=False)

    # 4. Six-Sleeve Pairwise Correlation Matrix
    corr_cols = {
        "S1_VRP": "sleeve_vrp_filtered",
        "S2_PerpBasis": "sleeve_basis_dynamic",
        "S3_Trend": "sleeve_trend_filtered",
        "S4_SolRWA": "rwa_sweep_daily",
        "S5_P14_CLMM": "ret_p14_composite",
        "S6_P15_EuroUSD": "ret_p15_eurodollar_100k",
    }
    corr_df = df[list(corr_cols.values())].rename(columns={v: k for k, v in corr_cols.items()}).corr().round(3)
    corr_df.to_csv(TAB_DIR / "table9b_six_sleeve_correlations.csv")

    # 5. Generate Figure 6 (300 DPI)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "grid.alpha": 0.25,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.8))
    dts = pd.to_datetime(df["date"])

    for col, lbl, color, ls, lw in [
        ("port_4p_tbill_net_15bps", "4-Pillar + T-Bill Cash (Net 15bp)", "#94A3B8", ":", 1.5),
        ("port_capstone_rwa_net_15bps", "4-Pillar + Solana RWA (Net 15bp)", "#475569", "--", 1.8),
        ("port_5p_p15_rwa_blend", "5-Pillar (+P15 Multi-Rail Eurodollar)", "#008080", "-.", 1.8),
        ("port_6p_integrated_sol", "6-Pillar (+P14 SOL Vol-Gate +P15)", "#6D28D9", "-", 2.0),
        ("port_6p_integrated_comp", "6-Pillar (+P14 Composite +P15)", "#1B365D", "-", 2.4),
        ("port_6p_haircut25", "6-Pillar (25% Locked Margin Haircut)", "#D97706", ":", 1.8),
    ]:
        eq = (1.0 + df[col]).cumprod()
        ax1.plot(dts, eq, color=color, ls=ls, lw=lw, label=lbl)
    ax1.axhline(1.0, color="black", lw=0.8, alpha=0.5)
    ax1.set_title("A. Six-Pillar Capstone Wealth ($1 Start, 2024–2026 OOS)")
    ax1.set_ylabel("Cumulative Portfolio Value ($)")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax1.tick_params(axis="x", rotation=25)
    ax1.legend(loc="upper left", fontsize=7.8)

    # Panel B: 6-Sleeve Pairwise Correlation Heatmap
    im = ax2.imshow(corr_df.values, cmap="coolwarm", vmin=-0.5, vmax=1.0)
    lbls = list(corr_df.columns)
    ax2.set_xticks(range(len(lbls)))
    ax2.set_yticks(range(len(lbls)))
    ax2.set_xticklabels(lbls, rotation=30, ha="right", fontsize=8.3)
    ax2.set_yticklabels(lbls, fontsize=8.3)
    ax2.grid(False)
    for i in range(len(lbls)):
        for j in range(len(lbls)):
            v = corr_df.values[i, j]
            ax2.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8.2,
                     color="white" if abs(v) > 0.55 else "black", fontweight="bold" if i == j else "normal")
    fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04, label="Daily Return Correlation")
    ax2.set_title("B. Six-Pillar Cross-Market Sleeve Correlation Matrix")

    fig.tight_layout()
    for d in (FIG_DIR, ARXIV_FIG_DIR):
        fig.savefig(d / "fig6_p14_p15_extension.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print("=== TABLE 9: SIX-PILLAR CAPSTONE EXTENSION (PAPERS #14 & #15) ===")
    print(t9[["section", "variant", "n_days", "cagr_pct", "ann_vol_pct", "excess_sharpe", "max_dd_pct", "dsr_k22", "boot_delta_es_vs_4p", "boot_p_vs_4p"]].to_string(index=False))
    print("\n=== TABLE 9B: SIX-SLEEVE CORRELATION MATRIX ===")
    print(corr_df.to_string())
    print("\nCAPSTONE_6PILLAR_COMPLETE")


if __name__ == "__main__":
    main()
