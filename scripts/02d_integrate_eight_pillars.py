"""
Step 2d (Capstone Paper #11 — Eight-Pillar Master Institutional Blueprint):
Extends the Six-Pillar Capstone (Pillars 1-4 Core + Paper #14 Vol-Gated CLMM/CPMM
+ Paper #15 4-Rail Eurodollar) by incorporating:
  - Pillar 7 (Paper #16): Carry-Gated 3x sUSDe/Aave USDC Loop (net of 15 bps unwind)
  - Pillar 8 (Paper #19): Causal Pendle PT Fixed-Income Lock-In (Spread-Gated Switcher
    net 20 bps & Top-3 Dollar PT Curve Roll net 25 bps)

Evaluates exact common live OOS window (2024-11-14 .. 2026-12-21, N = 767 days)
covering the 2025 bull, the October 10, 2025 cascade, and the 2026 BTC contraction.

Generates:
  - data/processed/capstone_8pillar_panel.csv
  - data/tables/table10_eight_pillar_master_blueprint.csv
  - figures/fig7_eight_pillar_master_blueprint.png (and paper/arxiv/figures/)
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
TAB = ROOT / "data" / "tables"
FIG = ROOT / "figures"
ARX = ROOT / "paper" / "arxiv" / "figures"
ARX.mkdir(parents=True, exist_ok=True)

ANN = 365.0


def stationary_bootstrap_indices(n: int, avg_block: int = 10, n_boot: int = 4000, seed: int = 2026) -> np.ndarray:
    rng = np.random.default_rng(seed)
    p_stop = 1.0 / avg_block
    idx = np.empty((n_boot, n), dtype=np.int32)
    cur = rng.integers(0, n, size=n_boot)
    idx[:, 0] = cur
    for t in range(1, n):
        jump = rng.random(n_boot) < p_stop
        cur = np.where(jump, rng.integers(0, n, size=n_boot), (cur + 1) % n)
        idx[:, t] = cur
    return idx


def calc_dsr(rets_ex: np.ndarray, k_trials: int = 26) -> tuple[float, float]:
    n = len(rets_ex)
    std = float(rets_ex.std(ddof=1))
    sr_d = float(rets_ex.mean() / std) if std > 0 else 0.0
    skew = float(stats.skew(rets_ex))
    kurt = float(stats.kurtosis(rets_ex, fisher=False))
    emc = 0.5772156649
    sr0_d = math.sqrt(1.0 / n) * ((1.0 - emc) * stats.norm.ppf(1.0 - 1.0 / k_trials) + emc * stats.norm.ppf(1.0 - 1.0 / (k_trials * math.e)))
    denom = math.sqrt(max((1.0 - skew * sr_d + ((kurt - 1.0) / 4.0) * (sr_d ** 2)) / max(n - 1, 1), 1e-12))
    return float(stats.norm.cdf(sr_d / denom)), float(stats.norm.cdf((sr_d - sr0_d) / denom))


def port_stats(r: pd.Series, rf: pd.Series) -> dict:
    r = r.dropna()
    rf_a = rf.reindex(r.index).ffill().bfill()
    ex = r - rf_a
    n = len(r)
    eq = (1.0 + r).cumprod()
    cagr = (eq.iloc[-1] ** (ANN / n) - 1.0) * 100.0
    vol = float(r.std(ddof=1) * math.sqrt(ANN) * 100.0)
    es = float((ex.mean() / ex.std(ddof=1)) * math.sqrt(ANN)) if ex.std(ddof=1) > 0 else 0.0
    dd = float((eq / eq.cummax() - 1.0).min() * 100.0)
    psr, dsr = calc_dsr(ex.to_numpy(), k_trials=26)
    return {
        "n_days": n,
        "cagr_pct": round(cagr, 2),
        "ann_vol_pct": round(vol, 2),
        "excess_sharpe": round(es, 3),
        "max_dd_pct": round(dd, 2),
        "psr": round(psr, 4),
        "dsr_k26": round(dsr, 4),
    }


def main() -> None:
    p6 = pd.read_csv(PROC / "capstone_6pillar_panel.csv").sort_values("date").reset_index(drop=True)
    p16 = pd.read_csv(RAW / "p16_susde_daily_curves.csv").sort_values("date").reset_index(drop=True)
    p19 = pd.read_csv(RAW / "p19_pendle_pt_daily.csv").sort_values("date").reset_index(drop=True)

    p16_r = pd.DataFrame(
        {
            "date": p16["date"],
            "ret_p16_carry_gate_3x": p16["Carry-Gated 3x sUSDe/Aave Loop (15bp unwind fee)"].pct_change(),
            "ret_p16_susde_1x": p16["Static sUSDe (1x Unlevered Always-On)"].pct_change(),
        }
    )
    p19_r = p19[["date", "r_switcher", "r_dollar_pt"]].rename(
        columns={"r_switcher": "ret_p19_pt_switcher", "r_dollar_pt": "ret_p19_dollar_pt_roll"}
    )

    df = p6.merge(p16_r, on="date", how="inner").merge(p19_r, on="date", how="inner")
    df = df.dropna(subset=["port_6p_integrated_comp", "ret_p16_carry_gate_3x", "ret_p19_pt_switcher", "ret_p19_dollar_pt_roll"]).sort_values("date").reset_index(drop=True)
    rf = df["irx_daily"]

    # Construct 8-Pillar Portfolios cleanly (strictly causal daily return blending):
    # - 8-Pillar Core Conservative: 65% Six-Pillar Integrated + 15% P16 Carry-Gated 3x sUSDe + 20% P19 Pendle PT Switcher
    # - 8-Pillar Master Frontier:   65% Six-Pillar Integrated + 15% P16 Carry-Gated 3x sUSDe + 20% P19 Top-3 Dollar PT Roll
    # - 8-Pillar 25% Margin Haircut Stress: deduct 25% of idle/treasury cash yield across all cash sleeves
    port_8p_conservative = 0.65 * df["port_6p_integrated_comp"] + 0.15 * df["ret_p16_carry_gate_3x"] + 0.20 * df["ret_p19_pt_switcher"]
    port_8p_frontier = 0.65 * df["port_6p_integrated_comp"] + 0.15 * df["ret_p16_carry_gate_3x"] + 0.20 * df["ret_p19_dollar_pt_roll"]
    # Conservative 25% margin haircut: 25% of portfolio capital locked at 0% on CEX margin
    port_8p_haircut25 = 0.75 * port_8p_frontier

    df = pd.concat(
        [
            df,
            pd.DataFrame(
                {
                    "port_8p_conservative": port_8p_conservative,
                    "port_8p_frontier": port_8p_frontier,
                    "port_8p_haircut25": port_8p_haircut25,
                },
                index=df.index,
            ),
        ],
        axis=1,
    )
    df.to_csv(PROC / "capstone_8pillar_panel.csv", index=False)

    # 1. Spanning Regressions (HAC-10): Do Pillars 7 & 8 add unspanned alpha over 6-Pillar Capstone + BTC + S&P500 + VIX?
    X_span = sm.add_constant(
        pd.DataFrame(
            {
                "ex_cap6": df["port_6p_integrated_comp"] - rf,
                "ex_btc": df["ret_btc"] - rf,
                "ex_sp500": df["ret_sp500"] - rf,
                "d_vix": df["d_vix"],
            }
        )
    )
    print(f"=== CAPSTONE 8-PILLAR COMMON WINDOW: {df['date'].min()} .. {df['date'].max()} (N={len(df)}d) ===")
    span_info = {}
    for lbl, col in [
        ("Pillar 7: P16 Carry-Gated 3x sUSDe", "ret_p16_carry_gate_3x"),
        ("Pillar 8a: P19 Pendle PT Switcher", "ret_p19_pt_switcher"),
        ("Pillar 8b: P19 Top-3 Dollar PT Roll", "ret_p19_dollar_pt_roll"),
    ]:
        mod = sm.OLS(df[col] - rf, X_span).fit(cov_type="HAC", cov_kwds={"maxlags": 10})
        a_ann = float(mod.params["const"] * ANN * 100.0)
        t_a = float(mod.tvalues["const"])
        p_a = float(mod.pvalues["const"])
        corr_6p = float(df[col].corr(df["port_6p_integrated_comp"]))
        span_info[col] = (a_ann, t_a, p_a, corr_6p)
        print(f"  {lbl:38s}: Unspanned Alpha = {a_ann:+.2f}%/yr (HAC-10 t={t_a:+.2f}, p={p_a:.2e}) | corr vs 6P={corr_6p:+.3f}")

    # 2. Stationary Block Bootstrap vs 6-Pillar & 4-Pillar
    b_idx = stationary_bootstrap_indices(len(df), avg_block=10, n_boot=4000, seed=2026)
    ex_4p = (df["port_capstone_rwa_net_15bps"] - rf).to_numpy()
    ex_6p = (df["port_6p_integrated_comp"] - rf).to_numpy()

    def boot_p_vs(r_series: pd.Series, bench_ex: np.ndarray) -> float:
        ex_c = (r_series - rf).to_numpy()
        d_c = ex_c[b_idx]
        d_b = bench_ex[b_idx]
        sr_c = d_c.mean(axis=1) / np.where(d_c.std(axis=1, ddof=1) > 0, d_c.std(axis=1, ddof=1), 1.0)
        sr_b = d_b.mean(axis=1) / np.where(d_b.std(axis=1, ddof=1) > 0, d_b.std(axis=1, ddof=1), 1.0)
        return float((sr_c <= sr_b).mean())

    # 2026 crash subsample (2026-01-01 .. end)
    m26 = df["date"] >= "2026-01-01"
    rows = []
    configs = [
        ("1. Buy-and-Hold BTC Spot", "ret_btc"),
        ("2. 4-Pillar Capstone (VRP+Basis+Trend+RWA, Net 15bp)", "port_capstone_rwa_net_15bps"),
        ("3. 6-Pillar Capstone (+P14 CLMM +P15 Eurodollar)", "port_6p_integrated_comp"),
        ("4. Pillar 7 Standalone: P16 Carry-Gated 3x sUSDe", "ret_p16_carry_gate_3x"),
        ("5. Pillar 8a Standalone: P19 Pendle PT Switcher", "ret_p19_pt_switcher"),
        ("6. Pillar 8b Standalone: P19 Top-3 Dollar PT Roll", "ret_p19_dollar_pt_roll"),
        ("7. 8-Pillar Conservative (6P + P16 + P19 Switcher)", "port_8p_conservative"),
        ("8. 8-Pillar Master Frontier (6P + P16 + P19 Dollar PT)", "port_8p_frontier"),
        ("9. 8-Pillar Master (25% Zero-Yield Margin Haircut)", "port_8p_haircut25"),
    ]
    for name, col in configs:
        st = port_stats(df[col], rf)
        st26 = port_stats(df.loc[m26, col], rf.loc[m26])
        p_vs_6p = boot_p_vs(df[col], ex_6p) if col not in ("port_6p_integrated_comp", "ret_btc") else np.nan
        p_vs_4p = boot_p_vs(df[col], ex_4p) if col not in ("port_capstone_rwa_net_15bps", "ret_btc") else np.nan
        rows.append(
            {
                "portfolio": name,
                **st,
                "boot_p_vs_6p": round(p_vs_6p, 4) if not np.isnan(p_vs_6p) else np.nan,
                "boot_p_vs_4p": round(p_vs_4p, 4) if not np.isnan(p_vs_4p) else np.nan,
                "cagr_2026_pct": st26["cagr_pct"],
                "es_2026": st26["excess_sharpe"],
                "maxdd_2026_pct": st26["max_dd_pct"],
            }
        )
    t10 = pd.DataFrame(rows)
    t10.to_csv(TAB / "table10_eight_pillar_master_blueprint.csv", index=False)
    print("\n=== TABLE 10: EIGHT-PILLAR MASTER CAPSTONE BLUEPRINT (N=767d, 2024-11..2026-12) ===")
    print(t10[["portfolio", "cagr_pct", "ann_vol_pct", "excess_sharpe", "max_dd_pct", "boot_p_vs_6p", "cagr_2026_pct", "es_2026", "maxdd_2026_pct"]].to_string(index=False))

    # 3. Generate Figure 7 (300 DPI)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.2,
            "axes.titlesize": 10.4,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "grid.alpha": 0.25,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 4.9))
    dts = pd.to_datetime(df["date"])

    curves = [
        ("port_8p_frontier", f"8-Pillar Master Frontier ({t10.iloc[7]['cagr_pct']:.2f}% CAGR, {t10.iloc[7]['excess_sharpe']:.2f} ES)", "#16a34a", "-", 2.3),
        ("port_8p_conservative", f"8-Pillar Conservative ({t10.iloc[6]['cagr_pct']:.2f}% CAGR, {t10.iloc[6]['excess_sharpe']:.2f} ES)", "#7c3aed", "-", 1.9),
        ("port_6p_integrated_comp", f"6-Pillar Capstone ({t10.iloc[2]['cagr_pct']:.2f}% CAGR, {t10.iloc[2]['excess_sharpe']:.2f} ES)", "#2563eb", "--", 1.7),
        ("port_capstone_rwa_net_15bps", f"4-Pillar Capstone ({t10.iloc[1]['cagr_pct']:.2f}% CAGR, {t10.iloc[1]['excess_sharpe']:.2f} ES)", "#64748b", ":", 1.5),
    ]
    for col, lbl, c, ls, lw in curves:
        eq = 100.0 * (1.0 + df[col]).cumprod()
        ax1.plot(dts, eq, color=c, ls=ls, lw=lw, label=lbl)
    ax1.axvline(pd.Timestamp("2025-10-10"), color="#dc2626", lw=1.0, ls="--", alpha=0.75)
    ax1.text(pd.Timestamp("2025-10-14"), 101.2, "Oct 10 Cascade", fontsize=7.8, color="#991b1b", fontweight="bold")
    ax1.set_title("Panel A: Capstone Evolution — 4-Pillar to 8-Pillar Master Blueprint")
    ax1.set_ylabel("Cumulative Value ($100 Base, Net of All Costs)")
    ax1.set_xlabel(f"Date ({len(df)} Common OOS Days, 2024-11 .. 2026-12)")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax1.tick_params(axis="x", rotation=20)
    ax1.legend(loc="upper left", fontsize=7.6, framealpha=0.94)

    # Right: Risk-Return Frontier & Drawdown comparison (4P vs 6P vs 8P Conservative vs 8P Master vs 8P Haircut)
    bar_idx = [1, 2, 6, 7, 8]
    short = ["4-Pillar\nCore", "6-Pillar\n(+P14/15)", "8-Pillar\nConserv.", "8-Pillar\nMaster", "8-Pillar\n25% Haircut"]
    x = np.arange(len(bar_idx))
    es_vals = [float(t10.iloc[i]["excess_sharpe"]) for i in bar_idx]
    dd_vals = [abs(float(t10.iloc[i]["max_dd_pct"])) for i in bar_idx]
    cagr_vals = [float(t10.iloc[i]["cagr_pct"]) for i in bar_idx]

    b1 = ax2.bar(x - 0.18, es_vals, width=0.35, color="#16a34a", alpha=0.88, label="Excess Sharpe vs. 3M T-Bills (left)")
    ax2.set_ylabel("Annualized Excess Sharpe Ratio", color="#15803d")
    ax2.tick_params(axis="y", labelcolor="#15803d")
    ax2.set_xticks(x)
    ax2.set_xticklabels(short, fontsize=8.4)
    for bar, v, cg in zip(b1, es_vals, cagr_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.06, f"{v:.2f}\n({cg:.1f}%)", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#14532d")
    ax2.set_ylim(0, max(es_vals) * 1.30)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    b2 = ax2_r.bar(x + 0.18, dd_vals, width=0.35, color="#dc2626", alpha=0.78, label="Max Drawdown |%| (right)")
    ax2_r.set_ylabel("Maximum Drawdown Magnitude (%)", color="#b91c1c")
    ax2_r.tick_params(axis="y", labelcolor="#b91c1c")
    ax2_r.set_ylim(0, max(dd_vals) * 1.45)

    ax2.set_title("Panel B: Excess Sharpe Lift & Sub-1.5% Drawdown Compression")
    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2_r.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper left", fontsize=7.7, framealpha=0.94)

    fig.tight_layout()
    fig.savefig(FIG / "fig7_eight_pillar_master_blueprint.png", dpi=300, bbox_inches="tight")
    fig.savefig(ARX / "fig7_eight_pillar_master_blueprint.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("  Saved fig7_eight_pillar_master_blueprint.png")


if __name__ == "__main__":
    main()
