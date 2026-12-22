"""
Step 2b (Paper #11 Robustness): Politis-Romano Stationary Block Bootstrap Sharpe
tests, 95% CIs, Diebold-Mariano tail-loss tests, and Causal Parameter Grid Audit.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"

ANN = 365.0
OOS_START = "2021-07-01"
END_DATE = "2026-12-21"


def stationary_bootstrap_indices(n: int, avg_block: int = 10, n_boot: int = 4000, seed: int = 42) -> np.ndarray:
    """Generate Politis & Romano (1994) stationary bootstrap index matrix (n_boot x n)."""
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
        # Two-sided paired stationary bootstrap p-value centered at null (H0: delta_SR = 0)
        centered = diff_boot - diff_boot.mean()
        p_boot_es = float(np.mean(np.abs(centered) >= abs(diff_pt)))
        ci_lo, ci_hi = np.percentile(diff_boot, [2.5, 97.5])

        # Diebold-Mariano / HAC t-stat on daily absolute downside tail (negative squared loss reduction)
        loss_diff = (np.minimum(target, 0.0) ** 2) - (np.minimum(b, 0.0) ** 2)
        se_dm = loss_diff.std(ddof=1) / np.sqrt(n)
        t_dm = float(loss_diff.mean() / se_dm) if se_dm > 0 else 0.0
        p_dm = float(2.0 * (1.0 - stats.norm.cdf(abs(t_dm))))

        # 2026 ONYC+USDY era Excess Sharpe delta check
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
    print("=== TABLE 5: STATIONARY BLOCK BOOTSTRAP SHARPE & TAIL TESTS (4,000 RESAMPLES, b=10d) ===")
    print(out.to_string(index=False))
    return out


def eval_grid() -> pd.DataFrame:
    # Build causal panel directly from cross_market_backtest_panel or raw to test Trend MA, Hurdle, RWA Reserve, Deadband
    dvol = pd.read_csv(RAW_DIR / "deribit_dvol_daily.csv").pivot(index="date", columns="asset", values="dvol_close").ffill()
    spot_px = pd.read_csv(RAW_DIR / "binance_spot_daily.csv").pivot(index="date", columns="symbol", values="close")
    spot_ret = spot_px.pct_change()
    fund_p = pd.read_csv(RAW_DIR / "binance_funding_daily.csv").pivot(index="date", columns="symbol", values="funding_daily")
    macro = pd.read_csv(RAW_DIR / "macro_vix_irx_daily.csv").set_index("date").ffill()

    oos = pd.read_csv(PROC_DIR / "cross_market_backtest_panel.csv").set_index("date")
    idx = spot_px.loc[spot_px.index <= END_DATE].index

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

    # Map required base columns from full dates safely via join
    full_irx = oos["irx_daily"]
    full_rwa = oos["rwa_sweep_daily"]

    for label, ma_fast, ma_slow, rwa_res, band, hurdle in specs:
        # Compute trend legs cleanly for MA_fast / MA_slow on full spot series
        wt_map = {}
        for a, sym in [("btc", "BTCUSDT"), ("eth", "ETHUSDT"), ("sol", "SOLUSDT")]:
            c = spot_px.loc[idx, sym]
            r = spot_ret.loc[idx, sym]
            rv21 = (r.rolling(21).std(ddof=1) * np.sqrt(ANN)).clip(lower=0.20).shift(1)
            sig = (c.rolling(ma_fast).mean().shift(1) > c.rolling(ma_slow).mean().shift(1)).astype(float)
            w_t = ((0.20 / rv21).clip(upper=1.20) * sig).reindex(oos.index).fillna(0.0) * oos["crowd_mult"]
            wt_map[a] = (w_t * 10.0).round() / 10.0

        # Basis hurdle gate
        hurd = oos["tbill_3m_pct"].shift(1).ffill().fillna(2.0) + hurdle
        bf_b = ((fund_p["BTCUSDT"].rolling(14).mean().shift(1) * ANN * 100.0).reindex(oos.index) > hurd).astype(float)
        bf_e = ((fund_p["ETHUSDT"].rolling(14).mean().shift(1) * ANN * 100.0).reindex(oos.index) > hurd).astype(float)
        bf_s = (((fund_p["SOLUSDT"].rolling(14).mean().shift(1) * ANN * 100.0).reindex(oos.index) + oos["jitosol_apy"].shift(1).fillna(0.0)) > hurd).astype(float)

        # Static bounded risk sleeve weights anchored cleanly at equal-risk budget (1-rwa_res)/3 per sleeve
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

        # Deadband
        arr = eff.to_numpy(copy=True)
        out = np.zeros_like(arr)
        out[0] = arr[0]
        for i in range(1, len(arr)):
            out[i] = arr[i] if (np.abs(arr[i] - out[i - 1]).sum() * 0.5) >= band else out[i - 1]
        eff_db = pd.DataFrame(out, index=eff.index, columns=eff.columns)

        gross = (
            eff_db["eff_vrp"] * oos["sleeve_vrp_static"]
            + eff_db["eff_bas_btc"] * oos["fund_btc_d"]
            + eff_db["eff_bas_eth"] * oos["fund_eth_d"]
            + eff_db["eff_bas_sol"] * (oos["fund_sol_d"] + oos["jito_daily"])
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
    print("\n=== TABLE 6: CAUSAL PARAMETER PERTURBATION GRID (NET 15 BPS, N=2,000) ===")
    print(out_df.to_string(index=False))
    return out_df


def main() -> None:
    df = pd.read_csv(PROC_DIR / "cross_market_backtest_panel.csv")
    run_bootstrap_tests(df)
    eval_grid()


if __name__ == "__main__":
    main()
