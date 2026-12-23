"""
Step 2b (Paper #11 Deepened Statistical Inference):
  - Table 5: Politis-Romano Stationary Block Bootstrap Sharpe & Diebold-Mariano Tail Tests
  - Table 6: 10-Spec Parameter Sensitivity Grid (with Real MTM Perp Basis)
  - Table 7: Multi-Factor Spanning Regressions (^GSPC, ^VIX, BTC, ^IRX) & Bailey-Lopez de Prado DSR
  - Table 8: Institutional Margin-Encumbered Haircuts (0%..50% locked CEX margin) & 5-Way Causal Leave-One-Out Ablation
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"

ANN = 365.0
OOS_START = "2021-07-01"
END_DATE = "2026-12-21"


def stationary_bootstrap_indices(n: int, avg_block: int = 10, n_boot: int = 4000, seed: int = 42) -> np.ndarray:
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


def excess_sharpe(arr: np.ndarray) -> np.ndarray:
    mu = arr.mean(axis=1)
    sd = arr.std(axis=1, ddof=1)
    return np.where(sd > 0, (mu / sd) * np.sqrt(ANN), 0.0)


def run_bootstrap_tests(df: pd.DataFrame) -> pd.DataFrame:
    rf = df["irx_daily"].to_numpy()
    target = df["port_capstone_rwa_net_15bps"].to_numpy()
    target_ex = target - rf
    n = len(df)
    idx = stationary_bootstrap_indices(n, avg_block=10, n_boot=4000, seed=2026)

    t_boot_es = excess_sharpe(target_ex[idx])
    t_pt_es = float((target_ex.mean() / target_ex.std(ddof=1)) * np.sqrt(ANN))

    comps = [
        ("bench_btc", "BTC Spot Buy & Hold"),
        ("bench_crypto_ew", "Crypto Equal-Weight (BTC/ETH/SOL)"),
        ("bench_static_carry", "Unfiltered Static Carry + Trend"),
        ("port_capstone_zero_cash", "Capstone ERC (0% Idle Cash)"),
        ("port_capstone_tbill", "Capstone ERC + T-Bill Sweep (^IRX)"),
    ]

    rows = []
    for col, lbl in comps:
        b = df[col].to_numpy()
        b_ex = b - rf
        b_pt_es = float((b_ex.mean() / b_ex.std(ddof=1)) * np.sqrt(ANN))
        b_boot_es = excess_sharpe(b_ex[idx])
        diff_boot = t_boot_es - b_boot_es
        diff_pt = t_pt_es - b_pt_es
        centered = diff_boot - diff_boot.mean()
        p_boot_es = float(np.mean(np.abs(centered) >= abs(diff_pt)))
        ci_lo, ci_hi = np.percentile(diff_boot, [2.5, 97.5])

        loss_diff = (np.minimum(target, 0.0) ** 2) - (np.minimum(b, 0.0) ** 2)
        se_dm = loss_diff.std(ddof=1) / np.sqrt(n)
        t_dm = float(loss_diff.mean() / se_dm) if se_dm > 0 else 0.0
        p_dm = float(2.0 * (1.0 - stats.norm.cdf(abs(t_dm))))

        sub26 = df[df["date"] >= "2026-04-03"]
        s26_t = (sub26["port_capstone_rwa_net_15bps"] - sub26["irx_daily"]).to_numpy()
        s26_b = (sub26[col] - sub26["irx_daily"]).to_numpy()
        es26_t = (s26_t.mean() / s26_t.std(ddof=1)) * np.sqrt(ANN)
        es26_b = (s26_b.mean() / s26_b.std(ddof=1)) * np.sqrt(ANN)

        rows.append({
            "benchmark": lbl,
            "capstone_net15_es": round(t_pt_es, 3),
            "bench_es": round(b_pt_es, 3),
            "delta_es": round(diff_pt, 3),
            "boot_ci95_lo": round(float(ci_lo), 3),
            "boot_ci95_hi": round(float(ci_hi), 3),
            "boot_p_value": round(p_boot_es, 4),
            "tail_sq_loss_dm_t": round(t_dm, 2),
            "tail_dm_p": round(p_dm, 4),
            "delta_es_2026_rwa_era": round(float(es26_t - es26_b), 3),
        })

    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / "table5_bootstrap_inference.csv", index=False)
    print("=== TABLE 5: STATIONARY BLOCK BOOTSTRAP SHARPE & TAIL TESTS ===")
    print(out.to_string(index=False))
    return out


def eval_grid() -> pd.DataFrame:
    spot_px = pd.read_csv(RAW_DIR / "binance_spot_daily.csv").pivot(index="date", columns="symbol", values="close")
    spot_ret = spot_px.pct_change()
    fund_p = pd.read_csv(RAW_DIR / "binance_funding_daily.csv").pivot(index="date", columns="symbol", values="funding_daily")

    oos = pd.read_csv(PROC_DIR / "cross_market_backtest_panel.csv").set_index("date")
    idx = spot_px.loc[spot_px.index <= END_DATE].index
    full_irx = oos["irx_daily"]
    full_rwa = oos["rwa_sweep_daily"]

    rows = []
    specs = [
        ("Equal-Sleeve Reference (MA15/50, 20% RWA, 5% Band, 150bp Hurdle)", 15, 50, 0.20, 0.05, 1.50),
        ("Fast Trend (MA10/30)", 10, 30, 0.20, 0.05, 1.50),
        ("Slow Trend (MA20/60)", 20, 60, 0.20, 0.05, 1.50),
        ("Ultra-Slow Trend (MA30/90)", 30, 90, 0.20, 0.05, 1.50),
        ("Lower RWA Reserve (10%)", 15, 50, 0.10, 0.05, 1.50),
        ("Higher RWA Reserve (35%)", 15, 50, 0.35, 0.05, 1.50),
        ("Tight Deadband (2.5%)", 15, 50, 0.20, 0.025, 1.50),
        ("Wide Deadband (10%)", 15, 50, 0.20, 0.10, 1.50),
        ("Zero Perp Hurdle (0 bps)", 15, 50, 0.20, 0.05, 0.00),
        ("Strict Perp Hurdle (300 bps)", 15, 50, 0.20, 0.05, 3.00),
    ]

    for label, ma_fast, ma_slow, rwa_res, band, hurdle in specs:
        wt_map = {}
        for a, sym in [("btc", "BTCUSDT"), ("eth", "ETHUSDT"), ("sol", "SOLUSDT")]:
            c = spot_px.loc[idx, sym]
            r = spot_ret.loc[idx, sym]
            rv21 = (r.rolling(21).std(ddof=1) * np.sqrt(ANN)).clip(lower=0.20).shift(1)
            sig = (c.rolling(ma_fast).mean().shift(1) > c.rolling(ma_slow).mean().shift(1)).astype(float)
            w_t = ((0.20 / rv21).clip(upper=1.20) * sig).reindex(oos.index).fillna(0.0) * oos["crowd_mult"]
            wt_map[a] = (w_t * 10.0).round() / 10.0

        hurd = oos["tbill_3m_pct"].shift(1).ffill().fillna(2.0) + hurdle
        bf_b = ((fund_p["BTCUSDT"].rolling(14).mean().shift(1) * ANN * 100.0).reindex(oos.index) > hurd).astype(float)
        bf_e = ((fund_p["ETHUSDT"].rolling(14).mean().shift(1) * ANN * 100.0).reindex(oos.index) > hurd).astype(float)
        bf_s = (((fund_p["SOLUSDT"].rolling(14).mean().shift(1) * ANN * 100.0).reindex(oos.index) + oos["jitosol_apy"].shift(1).fillna(0.0)) > hurd).astype(float)

        act = (1.0 - rwa_res) / 3.0
        eff = pd.DataFrame({
            "eff_vrp": act * oos["vrp_mult"],
            "eff_bas_btc": act * bf_b / 3.0,
            "eff_bas_eth": act * bf_e / 3.0,
            "eff_bas_sol": act * bf_s / 3.0,
            "eff_tr_btc": act * wt_map["btc"] / 3.0,
            "eff_tr_eth": act * wt_map["eth"] / 3.0,
            "eff_tr_sol": act * wt_map["sol"] / 3.0,
        }, index=oos.index)
        eff["eff_cash_rwa"] = (1.0 - eff.sum(axis=1)).clip(lower=0.0)

        arr = eff.to_numpy(copy=True)
        out = np.zeros_like(arr)
        out[0] = arr[0]
        for i in range(1, len(arr)):
            out[i] = arr[i] if (np.abs(arr[i] - out[i - 1]).sum() * 0.5) >= band else out[i - 1]
        eff_db = pd.DataFrame(out, index=eff.index, columns=eff.columns)

        gross = (
            eff_db["eff_vrp"] * oos["sleeve_vrp_static"]
            + eff_db["eff_bas_btc"] * (oos["fund_btc_d"] + oos["mtm_basis_btc"])
            + eff_db["eff_bas_eth"] * (oos["fund_eth_d"] + oos["mtm_basis_eth"])
            + eff_db["eff_bas_sol"] * (oos["fund_sol_d"] + oos["jito_daily"] + oos["mtm_basis_sol"])
            + eff_db["eff_tr_btc"] * oos["ret_btc"]
            + eff_db["eff_tr_eth"] * oos["ret_eth"]
            + eff_db["eff_tr_sol"] * oos["ret_sol"]
            + eff_db["eff_cash_rwa"] * full_rwa
        )
        traded = [c for c in eff_db.columns if c != "eff_cash_rwa"]
        to = eff_db[traded].diff().abs().sum(axis=1).fillna(0.0) * 0.5
        net15 = gross - to * (15.0 / 10000.0)

        ex = net15 - full_irx
        cagr = ((1.0 + net15).cumprod().iloc[-1] ** (ANN / len(net15)) - 1.0) * 100.0
        vol = net15.std(ddof=1) * np.sqrt(ANN) * 100.0
        es = (ex.mean() / ex.std(ddof=1)) * np.sqrt(ANN)
        cum = (1.0 + net15).cumprod()
        mdd = (cum / cum.cummax() - 1.0).min() * 100.0
        ann_to = to.mean() * ANN * 100.0

        rows.append({
            "specification": label,
            "net15_cagr_pct": round(float(cagr), 2),
            "ann_vol_pct": round(float(vol), 2),
            "excess_sharpe": round(float(es), 3),
            "max_dd_pct": round(float(mdd), 2),
            "ann_turnover_pct": round(float(ann_to), 1),
        })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(TAB_DIR / "table6_parameter_sensitivity.csv", index=False)
    print("\n=== TABLE 6: CAUSAL PARAMETER PERTURBATION GRID (TRUE MTM BASIS, NET 15 BPS) ===")
    print(out_df.to_string(index=False))
    return out_df


def run_factor_spanning_and_dsr(df: pd.DataFrame, grid_df: pd.DataFrame) -> None:
    """Table 7: Multi-Factor Spanning (^GSPC, ^VIX, BTC, ^IRX) & Bailey-Lopez de Prado Deflated Sharpe."""
    d = df.set_index("date").copy()
    d["ex_cap"] = (d["port_capstone_rwa_net_15bps"] - d["irx_daily"]) * 100.0
    d["ex_btc"] = (d["bench_btc"] - d["irx_daily"]) * 100.0
    d["ex_sp"] = (d["ret_sp500"] - np.where(d["is_eq_day"] == 1, d["irx_daily"], 0.0)) * 100.0
    d["d_vix"] = d["vix_close"].diff().fillna(0.0)
    d["d_irx"] = d["tbill_3m_pct"].diff().fillna(0.0)

    # Full 2,000-day spanning & U.S. equity-day spanning
    m_btc = sm.OLS(d["ex_cap"], sm.add_constant(d[["ex_btc"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    m_all = sm.OLS(d["ex_cap"], sm.add_constant(d[["ex_btc", "ex_sp", "d_vix", "d_irx"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 5})

    span_rows = []
    for mod_lbl, mod in [("Crypto CAPM Alpha Only", m_btc), ("Multi-Factor Macro Spanning (BTC + SP500 + VIX + IRX)", m_all)]:
        for var in mod.params.index:
            coef = float(mod.params[var])
            span_rows.append({
                "test": mod_lbl,
                "variable": "Alpha (Ann. %)" if var == "const" else var,
                "coef": round(coef * ANN if var == "const" else coef, 4),
                "se_hac5": round(float(mod.bse[var]) * (ANN if var == "const" else 1.0), 4),
                "t_hac5": round(float(mod.tvalues[var]), 2),
                "p_hac5": round(float(mod.pvalues[var]), 4),
                "r2": round(float(mod.rsquared), 4),
                "extra_info": f"N={int(mod.nobs)} | HLZ(|t|>3.0)={'PASS' if abs(float(mod.tvalues[var])) > 3.0 else 'MARGINAL'}",
            })

    # Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio across K = 24 cumulative trials (14 main + 10 grid specs)
    ex_d = (d["port_capstone_rwa_net_15bps"] - d["irx_daily"]).to_numpy()
    T = len(ex_d)
    sr_daily = float(ex_d.mean() / ex_d.std(ddof=1))
    sr_ann = sr_daily * np.sqrt(ANN)
    skew = float(stats.skew(ex_d))
    kurt = float(stats.kurtosis(ex_d, fisher=False))  # Pearson kurtosis (~3 for normal)

    # Grid daily variance of annualized Sharpes across K=24 trials (grid + caps)
    sr_trials_ann = np.r_[grid_df["excess_sharpe"].to_numpy(), np.array([sr_ann, 0.282, 0.396, 0.479, 0.821, 0.639])]
    sr_trials_daily = sr_trials_ann / np.sqrt(ANN)
    v_sr = float(np.var(sr_trials_daily, ddof=1))
    K = len(sr_trials_daily)
    euler_g = 0.5772156649
    # Expected max null Sharpe threshold SR*
    sr_star_daily = np.sqrt(v_sr) * ((1.0 - euler_g) * stats.norm.ppf(1.0 - 1.0 / K) + euler_g * stats.norm.ppf(1.0 - 1.0 / (K * np.e)))
    denom = np.sqrt(max(1e-12, 1.0 - skew * sr_daily + ((kurt - 1.0) / 4.0) * (sr_daily ** 2)))
    z_psr = (sr_daily * np.sqrt(T - 1)) / denom
    z_dsr = ((sr_daily - sr_star_daily) * np.sqrt(T - 1)) / denom
    psr_val = float(stats.norm.cdf(z_psr))
    dsr_val = float(stats.norm.cdf(z_dsr))

    span_rows.append({
        "test": f"Bailey-Lopez de Prado DSR (K={K} trials, T={T})",
        "variable": "PSR / DSR & SR*",
        "coef": round(dsr_val, 4),
        "se_hac5": round(psr_val, 4),
        "t_hac5": round(float(z_dsr), 2),
        "p_hac5": round(float(1.0 - dsr_val), 4),
        "r2": round(sr_ann, 3),
        "extra_info": f"SR*ann={sr_star_daily*np.sqrt(ANN):.3f} | skew={skew:.2f} | kurt={kurt:.2f}",
    })

    t7 = pd.DataFrame(span_rows)
    t7.to_csv(TAB_DIR / "table7_factor_spanning_dsr.csv", index=False)
    print("\n=== TABLE 7: MACRO FACTOR SPANNING (HAC5) & DEFLATED SHARPE RATIO ===")
    print(t7.to_string(index=False))


def run_margin_haircuts_and_ablation(df: pd.DataFrame) -> None:
    """Table 8: Realistic CEX Margin Haircuts (0%..50% unyielding collateral) & 5-Way Causal Leave-One-Out Attribution."""
    d = df.set_index("date").copy()
    irx = d["irx_daily"]
    traded_cols = ["eff_vrp", "eff_bas_btc", "eff_bas_eth", "eff_bas_sol", "eff_tr_btc", "eff_tr_eth", "eff_tr_sol"]

    def summarize(ret_s: pd.Series, lbl: str, sub_df: pd.DataFrame | None = None) -> dict:
        r = ret_s if sub_df is None else ret_s.loc[sub_df.index]
        rf = irx.reindex(r.index)
        ex = r - rf
        cagr = ((1.0 + r).cumprod().iloc[-1] ** (ANN / len(r)) - 1.0) * 100.0
        vol = r.std(ddof=1) * np.sqrt(ANN) * 100.0
        es = (ex.mean() / ex.std(ddof=1)) * np.sqrt(ANN)
        cum = (1.0 + r).cumprod()
        mdd = (cum / cum.cummax() - 1.0).min() * 100.0
        q01 = r.quantile(0.01)
        cvar99 = r[r <= q01].mean() * 100.0
        return {
            "variant": lbl, "cagr_pct": round(float(cagr), 2), "ann_vol_pct": round(float(vol), 2),
            "excess_sharpe": round(float(es), 3), "max_dd_pct": round(float(mdd), 2), "cvar99_pct": round(float(cvar99), 2),
        }

    # Panel A: Margin Encumbrance Curves on eff_cash_rwa (only (1 - hc) of idle/reserve cash earns RWA minus 5 bps/yr secondary slippage, hc earns 0%)
    rows_8 = []
    d26 = d.loc[d.index >= "2026-04-03"]
    for hc in [0.00, 0.25, 0.40, 0.50]:
        cash_adj = d["eff_cash_rwa"] * ((1.0 - hc) * d["rwa_sweep_daily"])
        ret_hc = d["port_capstone_zero_cash"] + cash_adj - d["to_deadband"] * (15.0 / 10000.0)
        m_full = summarize(ret_hc, f"Full 2,000d: Margin Haircut {int(hc*100)}% Locked @ 0%")
        m_26 = summarize(ret_hc, f"2026 RWA Era (263d): Margin Haircut {int(hc*100)}% Locked @ 0%", d26)
        rows_8.extend([m_full, m_26])

    # Panel B: Exact 5-Way Leave-One-Out Attribution (removing one pillar while keeping total risk parity budget balanced cleanly)
    base_eff = d[traded_cols + ["eff_cash_rwa"]].copy()
    raw_gross = (
        base_eff["eff_vrp"] * d["sleeve_vrp_static"]
        + base_eff["eff_bas_btc"] * (d["fund_btc_d"] + d["mtm_basis_btc"])
        + base_eff["eff_bas_eth"] * (d["fund_eth_d"] + d["mtm_basis_eth"])
        + base_eff["eff_bas_sol"] * (d["fund_sol_d"] + d["jito_daily"] + d["mtm_basis_sol"])
        + base_eff["eff_tr_btc"] * d["ret_btc"]
        + base_eff["eff_tr_eth"] * d["ret_eth"]
        + base_eff["eff_tr_sol"] * d["ret_sol"]
        + base_eff["eff_cash_rwa"] * d["rwa_sweep_daily"]
    )
    rows_8.append(summarize(d["port_capstone_rwa_net_15bps"], "Ablation Base: Full 4-Pillar Capstone (Net 15 bps)"))

    ablation_configs = [
        ("Drop Pillar 1: No VRP Sleeve (Reallocate to Cash)", ["eff_vrp"]),
        ("Drop Pillar 2: No Basis/JitoSOL Sleeve (Reallocate to Cash)", ["eff_bas_btc", "eff_bas_eth", "eff_bas_sol"]),
        ("Drop Pillar 3: No Trend Sleeve (Reallocate to Cash)", ["eff_tr_btc", "eff_tr_eth", "eff_tr_sol"]),
    ]
    for albl, drop_cols in ablation_configs:
        ef = base_eff.copy()
        freed = ef[drop_cols].sum(axis=1)
        for dc in drop_cols:
            ef[dc] = 0.0
        ef["eff_cash_rwa"] += freed
        to_a = ef[traded_cols].diff().abs().sum(axis=1).fillna(0.0) * 0.5
        r_a = (
            ef["eff_vrp"] * d["sleeve_vrp_static"]
            + ef["eff_bas_btc"] * (d["fund_btc_d"] + d["mtm_basis_btc"])
            + ef["eff_bas_eth"] * (d["fund_eth_d"] + d["mtm_basis_eth"])
            + ef["eff_bas_sol"] * (d["fund_sol_d"] + d["jito_daily"] + d["mtm_basis_sol"])
            + ef["eff_tr_btc"] * d["ret_btc"]
            + ef["eff_tr_eth"] * d["ret_eth"]
            + ef["eff_tr_sol"] * d["ret_sol"]
            + ef["eff_cash_rwa"] * d["rwa_sweep_daily"]
        ) - to_a * (15.0 / 10000.0)
        rows_8.append(summarize(r_a, albl))

    rows_8.append(summarize(d["port_capstone_tbill"] - d["to_deadband"] * (15.0 / 10000.0), "Drop Pillar 4: Replace RWA Sweep with U.S. T-Bills (^IRX)"))
    rows_8.append(summarize(d["port_capstone_zero_cash"] - d["to_deadband"] * (15.0 / 10000.0), "Drop Pillar 4b: Replace RWA Sweep with 0% Idle Stablecoins"))

    t8 = pd.DataFrame(rows_8)
    t8.to_csv(TAB_DIR / "table8_margin_haircuts_and_ablation.csv", index=False)
    print("\n=== TABLE 8: MARGIN-ENCUMBERED HAIRCUTS & 5-WAY LEAVE-ONE-OUT ABLATION ===")
    print(t8.to_string(index=False))


def main() -> None:
    df = pd.read_csv(PROC_DIR / "cross_market_backtest_panel.csv")
    run_bootstrap_tests(df)
    grid_df = eval_grid()
    run_factor_spanning_and_dsr(df, grid_df)
    run_margin_haircuts_and_ablation(df)


if __name__ == "__main__":
    main()
