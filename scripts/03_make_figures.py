"""
Step 3 (Paper #11): Generate 4 publication-grade 300-DPI figures for
Cross-Market Crypto Factor Allocation and Tail-Risk Budgeting.
"""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.facecolor": "white",
})


def main() -> None:
    df = pd.read_csv(PROC_DIR / "cross_market_backtest_panel.csv")
    df["dt"] = pd.to_datetime(df["date"])
    t1 = pd.read_csv(TAB_DIR / "table1_walkforward_performance.csv")
    t2 = pd.read_csv(TAB_DIR / "table2_subperiod_rwa_attribution.csv")
    t3 = pd.read_csv(TAB_DIR / "table3_stress_regime_audit.csv")
    t4 = pd.read_csv(TAB_DIR / "table4_execution_cost_sensitivity.csv")

    # ------------------------------------------------------------------
    # FIGURE 1: Walk-Forward Cumulative Wealth & Underwater Drawdown
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 6.8), sharex=True, gridspec_kw={"height_ratios": [1.35, 1.0]})
    series_cfg = [
        ("port_capstone_rwa_net_15bps", "Capstone ERC + Solana RWA (Net 15 bps)", "#0f766e", 2.2, "-"),
        ("port_capstone_zero_cash", "Capstone ERC (0% Idle Cash)", "#64748b", 1.5, "--"),
        ("bench_static_carry", "Unfiltered Static Carry + Trend", "#d97706", 1.5, ":"),
        ("bench_btc", "BTC Spot Buy & Hold", "#dc2626", 1.15, "-"),
    ]
    for col, lbl, clr, lw, ls in series_cfg:
        cum = 100.0 * (1.0 + df[col]).cumprod()
        dd = (cum / cum.cummax() - 1.0) * 100.0
        ax1.plot(df["dt"], cum, label=lbl, color=clr, linewidth=lw, linestyle=ls, alpha=0.92 if col != "bench_btc" else 0.55)
        ax2.plot(df["dt"], dd, label=lbl, color=clr, linewidth=lw, linestyle=ls, alpha=0.92 if col != "bench_btc" else 0.45)

    ax1.set_yscale("log")
    ax1.set_ylabel("Cumulative Wealth (Log, $100 Start)")
    ax1.set_title("A. Out-of-Sample Cumulative Growth ($100 Initial, July 2021–December 2026)", loc="left")
    ax1.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.9, fontsize=8.5)

    ax2.set_ylabel("Drawdown (%)")
    ax2.set_title("B. Underwater Drawdown Profile (-76.6% BTC vs. -3.36% Capstone Net 15 bps)", loc="left")
    ax2.axhline(-5.0, color="#0f766e", linestyle=":", linewidth=0.9, alpha=0.6)
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_cumulative_wealth_drawdown.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 2: Risk-Return Frontier & Sleeve Correlation Heatmap
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7), gridspec_kw={"width_ratios": [1.35, 1.0]})

    pts = [
        ("bench_btc", "BTC Spot", "#dc2626"),
        ("bench_crypto_ew", "Crypto EW", "#ef4444"),
        ("bench_crypto_60_40", "60/40 Crypto", "#f97316"),
        ("sleeve_trend_raw", "Trend (Raw)", "#a16207"),
        ("sleeve_trend_filtered", "Trend (Crowding)", "#ca8a04"),
        ("bench_static_carry", "Static Carry", "#7c3aed"),
        ("sleeve_vrp_static", "VRP (Static)", "#2563eb"),
        ("sleeve_vrp_filtered", "VRP (Filtered)", "#1d4ed8"),
        ("capstone_0", "Capstone (0% Cash)", "#475569"),
        ("capstone_rwa", "Capstone + RWA (Net 15bp)", "#0f766e"),
    ]
    # Map clean table1 rows
    t1_map = {}
    for _, row in t1.iterrows():
        s = row["strategy"]
        if "BTC Spot" in s: t1_map["bench_btc"] = row
        elif "Equal-Weight" in s: t1_map["bench_crypto_ew"] = row
        elif "60/40" in s: t1_map["bench_crypto_60_40"] = row
        elif "Raw Vol-Targeted" in s: t1_map["sleeve_trend_raw"] = row
        elif "Crowding-Gated" in s: t1_map["sleeve_trend_filtered"] = row
        elif "Static Carry + Raw" in s: t1_map["bench_static_carry"] = row
        elif "Sleeve 1a" in s: t1_map["sleeve_vrp_static"] = row
        elif "Sleeve 1b" in s: t1_map["sleeve_vrp_filtered"] = row
        elif "0% Idle Cash" in s: t1_map["capstone_0"] = row
        elif "Net 15 bps" in s: t1_map["capstone_rwa"] = row

    offset_map = {
        "capstone_rwa": (10.5, 7.65),
        "sleeve_vrp_filtered": (10.5, 6.45),
        "bench_static_carry": (10.5, 5.50),
        "capstone_0": (10.5, 4.45),
        "sleeve_vrp_static": (10.5, 3.30),
        "sleeve_trend_raw": (15.5, 8.65),
        "sleeve_trend_filtered": (15.5, 12.25),
        "bench_crypto_60_40": (41.0, 10.65),
        "bench_crypto_ew": (54.0, 8.75),
        "bench_btc": (43.5, 3.65),
    }
    for key, lbl, clr in pts:
        r = t1_map[key]
        sz = 200 if key == "capstone_rwa" else 85
        mk = "*" if key == "capstone_rwa" else "o"
        ax1.scatter(r["ann_vol_pct"], r["cagr_pct"], s=sz, color=clr, marker=mk, zorder=5, edgecolors="black", linewidths=0.5)
        tx, ty = offset_map[key]
        if r["ann_vol_pct"] < 8.0:
            ax1.annotate(
                f"{lbl} (ES={r['excess_sharpe']:.2f})",
                xy=(r["ann_vol_pct"], r["cagr_pct"]),
                xytext=(tx, ty),
                fontsize=7.3,
                va="center",
                arrowprops={"arrowstyle": "-", "color": "#94a3b8", "lw": 0.7, "shrinkA": 2, "shrinkB": 4},
            )
        else:
            ax1.annotate(f"{lbl}\n(ES={r['excess_sharpe']:.2f})", (tx, ty), fontsize=7.5)

    ax1.set_xlabel("Annualized Volatility (%)")
    ax1.set_ylabel("Compound Annual Growth Rate (%)")
    ax1.set_title("A. Walk-Forward Risk-Return & Excess Sharpe Frontier", loc="left")
    ax1.set_xlim(-2, 74)
    ax1.set_ylim(2, 14.5)

    corr_cols = ["ret_btc", "sleeve_vrp_filtered", "sleeve_basis_dynamic", "sleeve_trend_filtered", "rwa_sweep_daily"]
    corr_lbls = ["BTC\nSpot", "VRP\n(Filt.)", "Basis+\nJito", "Trend\n(Crowd)", "RWA\nSweep"]
    cmat = df[corr_cols].corr().to_numpy()
    im = ax2.imshow(cmat, cmap="RdYlGn", vmin=-0.5, vmax=1.0)
    ax2.set_xticks(range(len(corr_lbls)))
    ax2.set_xticklabels(corr_lbls, fontsize=8.5)
    ax2.set_yticks(range(len(corr_lbls)))
    ax2.set_yticklabels(corr_lbls, fontsize=8.5)
    ax2.grid(False)
    for i in range(len(corr_lbls)):
        for j in range(len(corr_lbls)):
            ax2.text(j, i, f"{cmat[i, j]:+.2f}", ha="center", va="center", fontsize=8.5, fontweight="bold",
                     color="white" if abs(cmat[i, j]) > 0.65 else "black")
    ax2.set_title("B. Cross-Sleeve Daily Return Correlation", loc="left")
    fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_sleeve_attribution_frontier.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 3: Institutional Solana RWA Era & Dynamic Exposure Stack
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 6.8), sharex=False, gridspec_kw={"height_ratios": [1.1, 1.0]})

    sub = df[df["date"] >= "2026-04-03"].copy()
    for col, lbl, clr, lw in [
        ("port_capstone_rwa_gross", "Capstone + Solana RWA Sweep (Gross: +8.32% CAGR)", "#0f766e", 2.2),
        ("port_capstone_rwa_net_15bps", "Capstone + Solana RWA (Net 15 bps: +7.51% CAGR)", "#14b8a6", 1.8),
        ("port_capstone_tbill", "Capstone + U.S. T-Bills Only (^IRX: +6.64% CAGR)", "#2563eb", 1.6),
        ("bench_btc", "BTC Spot Buy & Hold (-42.24% CAGR)", "#dc2626", 1.2),
    ]:
        wealth = 100.0 * (1.0 + sub[col]).cumprod() - 100.0
        ax1.plot(sub["dt"], wealth, label=lbl, color=clr, linewidth=lw)
    ax1.axhline(0.0, color="black", linewidth=0.8, alpha=0.5)
    ax1.set_ylabel("Cumulative Return (%)")
    ax1.set_title("A. Institutional RWA Bear-Market Resilience (April–December 2026, N = 263 Days)", loc="left")
    ax1.legend(loc="lower left", fontsize=8.2, frameon=True, facecolor="white")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

    # Bottom: Full-Sample RWA Sweep Yield Waterfall vs ^IRX + JitoSOL Staking
    ax2.plot(df["dt"], df["rwa_sweep_apy"], label="Point-in-Time Solana Cash/RWA Sweep APY (%)", color="#0f766e", linewidth=1.8)
    ax2.plot(df["dt"], df["tbill_3m_pct"], label="U.S. 3M T-Bill Benchmark (^IRX, %)", color="#2563eb", linewidth=1.3, linestyle="--")
    ax2.plot(df["dt"], df["jitosol_apy"], label="JitoSOL Validator + MEV Staking APY (%)", color="#d97706", linewidth=1.3, alpha=0.88)
    ax2.set_ylim(0, 18.0)
    ax2.set_ylabel("Annualized Yield (%)")
    ax2.set_title("B. Point-in-Time On-Chain Yield Waterfall (0–18% Axis; Zero Backfill Bias)", loc="left")
    ax2.legend(loc="upper left", fontsize=8.2, frameon=True, facecolor="white")
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_rwa_cash_sweep_regime.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 4: Stress Regime Tail Audit & Execution Friction Curve
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"width_ratios": [1.15, 1.0]})

    regimes = ["Severe Crash Days (BTC <= -5%)", "Altcoin Shock Days (SOL <= -8%)", "Macro Stress (VIX >= 25)", "Negative Funding Regime (SOL Fund < 0)"]
    reg_short = ["BTC <= -5%\n(N=70)", "SOL <= -8%\n(N=78)", "VIX >= 25\n(N=272)", "Neg Fund\n(N=600)"]
    x = np.arange(len(regimes))
    w = 0.26
    for idx, (st_lbl, clr) in enumerate([
        ("Static Unfiltered", "#d97706"),
        ("Static VRP", "#2563eb"),
        ("Capstone RWA (Net 15 bps)", "#0f766e"),
    ]):
        vals = [float(t3[(t3["stress_regime"] == rg) & (t3["strategy"] == st_lbl)]["mean_daily_bps"].iloc[0]) for rg in regimes]
        ax1.bar(x + (idx - 1) * w, vals, width=w, label=st_lbl, color=clr, edgecolor="black", linewidth=0.4)
    ax1.axhline(0.0, color="black", linewidth=0.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(reg_short, fontsize=8.5)
    ax1.set_ylabel("Mean Daily Strategy Return (bps)")
    ax1.set_title("A. Crisis & Funding Stress Return Audit (vs. -810 bps Crypto EW)", loc="left")
    ax1.legend(loc="lower right", fontsize=8.2, frameon=True, facecolor="white")

    for sched, clr, mk, lbl in [
        ("Daily Unbuffered ERC (Continuous)", "#dc2626", "s", "Daily ERC (525% TO)"),
        ("5% Weight Deadband + Bucketed Trend (Baseline)", "#0f766e", "o", "5% Deadband Baseline (491% TO)"),
        ("Weekly Discrete Rebalance (7d)", "#2563eb", "^", "Weekly 7d Discrete (294% TO)"),
    ]:
        sub_tc = t4[t4["rebalance_rule"] == sched].sort_values("fee_bps")
        ax2.plot(sub_tc["fee_bps"], sub_tc["cagr_pct"], marker=mk, color=clr, linewidth=1.9, label=lbl)
    ax2.set_xlabel("Assumed One-Way Execution Fee (bps)")
    ax2.set_ylabel("Net Portfolio CAGR (%)")
    ax2.set_title("B. Net CAGR vs. Rebalance Rule & Execution Friction", loc="left")
    ax2.set_xticks([0, 5, 15, 30])
    ax2.legend(loc="lower left", fontsize=8.2, frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_stress_audit_and_fee_drag.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 5: Margin-Encumbered Collateral Haircuts & 5-Way Causal Ablation
    # ------------------------------------------------------------------
    t8 = pd.read_csv(TAB_DIR / "table8_margin_haircuts_and_ablation.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.7))

    hc_vals = [0, 25, 40, 50]
    es_full = [t8[t8["variant"].str.contains(f"Full 2,000d: Margin Haircut {h}%")]["excess_sharpe"].iloc[0] for h in hc_vals]
    es_2026 = [t8[t8["variant"].str.contains(f"2026 RWA Era.*{h}%")]["excess_sharpe"].iloc[0] for h in hc_vals]
    xh = np.arange(len(hc_vals))
    wh = 0.34
    ax1.bar(xh - wh/2, es_full, width=wh, color="#0f766e", edgecolor="black", linewidth=0.4, label="Full 2,000-Day Sample (Net 15 bps)")
    ax1.bar(xh + wh/2, es_2026, width=wh, color="#2563eb", edgecolor="black", linewidth=0.4, label="2026 Institutional RWA Era (263d)")
    for i, (vf, v26) in enumerate(zip(es_full, es_2026)):
        ax1.text(i - wh/2, vf + 0.03, f"{vf:.2f}", ha="center", fontsize=8.3, fontweight="bold", color="#0f766e")
        ax1.text(i + wh/2, v26 + 0.03, f"{v26:.2f}", ha="center", fontsize=8.3, fontweight="bold", color="#1d4ed8")
    ax1.axhline(0.282, color="#dc2626", ls="--", lw=1.2, label="BTC Spot Buy & Hold ES (0.282)")
    ax1.set_xticks(xh)
    ax1.set_xticklabels([f"{h}% Locked\n(CEX @ 0%)" for h in hc_vals], fontsize=8.6)
    ax1.set_ylabel("Net Excess Sharpe vs. 3M T-Bills")
    ax1.set_ylim(0, 1.48)
    ax1.set_title("A. Excess Sharpe Under Idle Margin Haircuts (0% -> 50%)", loc="left")
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white")

    ab_rows = [
        ("Full Capstone (Net 15bp)", "Ablation Base: Full 4-Pillar Capstone"),
        ("Drop VRP Sleeve", "Drop Pillar 1: No VRP"),
        ("Drop Basis+JitoSOL", "Drop Pillar 2: No Basis/JitoSOL"),
        ("Drop RWA -> T-Bills", "Drop Pillar 4: Replace RWA Sweep with U.S. T-Bills"),
        ("Drop RWA -> 0% Cash", "Drop Pillar 4b: Replace RWA Sweep with 0% Idle"),
    ]
    ab_lbls = [a for a, _ in ab_rows]
    ab_es = [t8[t8["variant"].str.contains(pat, regex=False)]["excess_sharpe"].iloc[0] for _, pat in ab_rows]
    ab_cagr = [t8[t8["variant"].str.contains(pat, regex=False)]["cagr_pct"].iloc[0] for _, pat in ab_rows]
    ya = np.arange(len(ab_lbls))
    clrs_ab = ["#0f766e", "#64748b", "#d97706", "#2563eb", "#dc2626"]
    ax2.barh(ya, ab_es, color=clrs_ab, height=0.55, edgecolor="black", linewidth=0.4)
    for i, (esv, cg) in enumerate(zip(ab_es, ab_cagr)):
        ax2.text(esv + 0.025, i, f"ES {esv:.3f} ({cg:.2f}% CAGR)", va="center", fontsize=8.0, fontweight="bold")
    ax2.set_yticks(ya)
    ax2.set_yticklabels(ab_lbls, fontsize=8.5)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 1.55)
    ax2.set_xlabel("Net 15 bps Excess Sharpe (2,000 OOS Days)")
    ax2.set_title("B. Leave-One-Out Causal Pillar Attribution", loc="left")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig5_margin_haircuts_and_ablation.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated 5 figures cleanly in figures/.")


if __name__ == "__main__":
    main()
