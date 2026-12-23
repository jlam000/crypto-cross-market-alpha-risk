"""
Step 2 (Paper #11): Build aligned cross-market panel and run causal walk-forward
factor allocation, risk budgeting, stress tests, and exact leg-level fee sensitivity backtests.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
PROC_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)

OOS_START = "2021-07-01"       # 99-day causal warmup after 2021-03-24 -> 2,000 OOS days
END_DATE = "2026-12-21"        # Last complete UTC closed day
RWA_ERA_START = "2025-03-26"   # JitoSOL + Solana CIP era (636 days)
INST_RWA_START = "2026-04-03"  # Institutional ONYC + USDY + Kamino + JitoSOL era (263 days)


def compute_metrics(
    ret: pd.Series,
    rf: pd.Series,
    name: str,
    turnover: pd.Series | None = None,
    btc_ret: pd.Series | None = None,
) -> dict:
    r = ret.dropna()
    rf_al = rf.reindex(r.index).fillna(0.0)
    ex = r - rf_al
    n = len(r)
    ann_factor = 365.0

    cum = (1.0 + r).cumprod()
    cagr = (cum.iloc[-1] ** (ann_factor / n) - 1.0) * 100.0 if n > 0 and cum.iloc[-1] > 0 else np.nan
    ann_mean = r.mean() * ann_factor * 100.0
    ex_ann_mean = ex.mean() * ann_factor * 100.0
    ann_vol = r.std(ddof=1) * np.sqrt(ann_factor) * 100.0
    ex_vol = ex.std(ddof=1) * np.sqrt(ann_factor) * 100.0

    sharpe_total = (r.mean() / r.std(ddof=1)) * np.sqrt(ann_factor) if r.std(ddof=1) > 0 else np.nan
    sharpe_excess = (ex.mean() / ex.std(ddof=1)) * np.sqrt(ann_factor) if ex.std(ddof=1) > 0 else np.nan

    down = ex[ex < 0]
    down_dev = np.sqrt((down ** 2).mean()) * np.sqrt(ann_factor) if len(down) > 0 else np.nan
    sortino_excess = (ex.mean() * ann_factor) / down_dev if down_dev and down_dev > 0 else np.nan

    peak = cum.cummax()
    dd = (cum / peak) - 1.0
    max_dd = dd.min() * 100.0
    calmar = cagr / abs(max_dd) if max_dd < 0 else np.nan

    q01 = r.quantile(0.01)
    cvar99 = r[r <= q01].mean() * 100.0 if (r <= q01).any() else q01 * 100.0

    corr_btc = r.corr(btc_ret.reindex(r.index)) if btc_ret is not None else np.nan
    crash_days = btc_ret.reindex(r.index) <= -0.05 if btc_ret is not None else pd.Series(False, index=r.index)
    crash_mean_bps = r[crash_days].mean() * 10000.0 if crash_days.any() else np.nan

    ann_to = turnover.reindex(r.index).fillna(0.0).mean() * ann_factor * 100.0 if turnover is not None else 0.0
    return {
        "strategy": name,
        "n_days": n,
        "cagr_pct": round(float(cagr), 2),
        "excess_ann_pct": round(float(ex_ann_mean), 2),
        "ann_vol_pct": round(float(ann_vol), 2),
        "excess_sharpe": round(float(sharpe_excess), 3),
        "total_sharpe": round(float(sharpe_total), 3),
        "excess_sortino": round(float(sortino_excess), 3) if pd.notna(sortino_excess) else np.nan,
        "calmar": round(float(calmar), 3) if pd.notna(calmar) else np.nan,
        "max_dd_pct": round(float(max_dd), 2),
        "cvar99_daily_pct": round(float(cvar99), 2),
        "btc_corr": round(float(corr_btc), 3) if pd.notna(corr_btc) else np.nan,
        "btc_crash_mean_bps": round(float(crash_mean_bps), 1) if pd.notna(crash_mean_bps) else np.nan,
        "ann_turnover_pct": round(float(ann_to), 1),
    }


def apply_deadband(weights_df: pd.DataFrame, band: float = 0.05) -> pd.DataFrame:
    """Apply L1 portfolio weight deadband so minor daily drift does not trigger trades."""
    arr = weights_df.to_numpy(copy=True)
    out = np.zeros_like(arr)
    out[0] = arr[0]
    for i in range(1, len(arr)):
        diff = np.abs(arr[i] - out[i - 1]).sum() * 0.5
        out[i] = arr[i] if diff >= band else out[i - 1]
    return pd.DataFrame(out, index=weights_df.index, columns=weights_df.columns)


def apply_weekly_rebalance(weights_df: pd.DataFrame, step: int = 7) -> pd.DataFrame:
    """Hold weights constant for `step`-day trading intervals (causal at interval boundaries)."""
    arr = weights_df.to_numpy(copy=True)
    out = np.zeros_like(arr)
    for i in range(len(arr)):
        out[i] = arr[i] if (i % step == 0) else out[i - 1]
    return pd.DataFrame(out, index=weights_df.index, columns=weights_df.columns)


def build_panel() -> pd.DataFrame:
    dvol = pd.read_csv(RAW_DIR / "deribit_dvol_daily.csv")
    spot = pd.read_csv(RAW_DIR / "binance_spot_daily.csv")
    perp = pd.read_csv(RAW_DIR / "binance_perp_daily.csv")
    fund = pd.read_csv(RAW_DIR / "binance_funding_daily.csv")
    dl = pd.read_csv(RAW_DIR / "defillama_yields_daily.csv")
    macro = pd.read_csv(RAW_DIR / "macro_vix_irx_daily.csv")

    spot_px = spot.pivot(index="date", columns="symbol", values="close").rename(
        columns={"BTCUSDT": "btc_close", "ETHUSDT": "eth_close", "SOLUSDT": "sol_close"}
    )
    spot_ret = spot_px.pct_change().rename(
        columns={"btc_close": "ret_btc", "eth_close": "ret_eth", "sol_close": "ret_sol"}
    )
    perp_px = perp.pivot(index="date", columns="symbol", values="perp_close").rename(
        columns={"BTCUSDT": "btc_perp", "ETHUSDT": "eth_perp", "SOLUSDT": "sol_perp"}
    )
    perp_ret = perp_px.pct_change().rename(
        columns={"btc_perp": "pret_btc", "eth_perp": "pret_eth", "sol_perp": "pret_sol"}
    )
    dvol_p = dvol.pivot(index="date", columns="asset", values="dvol_close").rename(
        columns={"BTC": "dvol_btc", "ETH": "dvol_eth"}
    )
    fund_p = fund.pivot(index="date", columns="symbol", values="funding_daily").rename(
        columns={"BTCUSDT": "fund_btc_d", "ETHUSDT": "fund_eth_d", "SOLUSDT": "fund_sol_d"}
    )
    dl_p = dl.pivot(index="date", columns="pool_name", values="apy").rename(
        columns={
            "jitosol": "jitosol_apy",
            "kamino_usdc": "kamino_usdc_apy",
            "save_usdc": "save_usdc_apy",
            "usdy": "usdy_apy",
            "onyc": "onyc_apy",
        }
    )
    macro_p = macro.set_index("date")[["vix_close", "tbill_3m_pct", "sp500_close"]]

    df = spot_px.join(spot_ret).join(perp_px).join(perp_ret).join(dvol_p).join(fund_p).join(dl_p).join(macro_p).sort_index()
    df = df.loc[df.index <= END_DATE].copy()
    # Mark equity trading days & causal equity returns for spanning analysis
    sp_only = macro_p["sp500_close"].dropna()
    sp_ret = np.log(sp_only / sp_only.shift(1))
    df["ret_sp500"] = sp_ret.reindex(df.index).fillna(0.0)
    df["is_eq_day"] = macro_p["sp500_close"].notna().reindex(df.index).fillna(False).astype(float)

    # Causal forward-fill only (no future fill / backfill)
    for col in ["vix_close", "tbill_3m_pct", "sp500_close", "dvol_btc", "dvol_eth", "jitosol_apy", "kamino_usdc_apy", "save_usdc_apy", "usdy_apy", "onyc_apy"]:
        df[col] = df[col].ffill()

    # Exact daily spot-vs-perp MTM spread return for long spot + short perp
    for a in ["btc", "eth", "sol"]:
        df[f"mtm_basis_{a}"] = (df[f"ret_{a}"] - df[f"pret_{a}"]).fillna(0.0)

    for a in ["btc", "eth", "sol"]:
        r = df[f"ret_{a}"]
        c = df[f"{a}_close"]
        df[f"rv21_{a}"] = r.rolling(21).std(ddof=1) * np.sqrt(365.0) * 100.0
        df[f"rv30_{a}"] = r.rolling(30).std(ddof=1) * np.sqrt(365.0) * 100.0
        df[f"ma15_{a}"] = c.rolling(15).mean()
        df[f"ma50_{a}"] = c.rolling(50).mean()
        df[f"ret3d_{a}"] = c / c.shift(3) - 1.0
        df[f"rsv_neg7_{a}"] = np.sqrt((np.minimum(r, 0.0) ** 2).rolling(7).mean()) * np.sqrt(365.0) * 100.0

    df["dvol_btc_ma60"] = df["dvol_btc"].rolling(60).mean()
    df["dvol_btc_ratio"] = df["dvol_btc"] / df["dvol_btc_ma60"]
    df["trailing_vrp_btc"] = df["dvol_btc"] - df["rv30_btc"]

    df["irx_daily"] = (df["tbill_3m_pct"].shift(1).fillna(0.0) / 100.0) / 365.0
    df["jito_daily"] = (df["jitosol_apy"].shift(1).fillna(0.0) / 100.0) / 365.0

    # Point-in-time Solana RWA + DeFi Cash Sweep APY (no look-ahead / no backfill before inception)
    rwa_apy_series = []
    for _, row in df.iterrows():
        tbill = row["tbill_3m_pct"] if pd.notna(row["tbill_3m_pct"]) else 0.0
        save_u, kam_u, usdy_u, onyc_u = row["save_usdc_apy"], row["kamino_usdc_apy"], row["usdy_apy"], row["onyc_apy"]
        if pd.notna(usdy_u) and pd.notna(onyc_u) and pd.notna(kam_u):
            apy_val = 0.40 * usdy_u + 0.35 * onyc_u + 0.25 * kam_u
        elif pd.notna(usdy_u) and pd.notna(kam_u):
            apy_val = 0.50 * usdy_u + 0.50 * kam_u
        elif pd.notna(kam_u) and pd.notna(save_u):
            apy_val = 0.40 * tbill + 0.35 * kam_u + 0.25 * save_u
        elif pd.notna(save_u):
            apy_val = 0.50 * tbill + 0.50 * save_u
        else:
            apy_val = tbill
        rwa_apy_series.append(apy_val)
    df["rwa_sweep_apy"] = rwa_apy_series
    df["rwa_sweep_daily"] = (df["rwa_sweep_apy"].shift(1).fillna(0.0) / 100.0) / 365.0

    # ------------------------------------------------------------------
    # 1. SLEEVE 1: CRYPTO VRP (1.0x Vega Variance Risk Unit -> ~3.1% Ann Vol)
    # ------------------------------------------------------------------
    vega_scale = 1.00
    iv_btc = df["dvol_btc"].shift(1) / 100.0
    iv_eth = df["dvol_eth"].shift(1) / 100.0
    raw_vrp_btc = vega_scale * ((iv_btc ** 2) - (df["ret_btc"] ** 2) * 365.0) / (2.0 * iv_btc * 365.0)
    raw_vrp_eth = vega_scale * ((iv_eth ** 2) - (df["ret_eth"] ** 2) * 365.0) / (2.0 * iv_eth * 365.0)
    df["sleeve_vrp_static"] = 0.5 * raw_vrp_btc + 0.5 * raw_vrp_eth

    # Causal 3-regime VRP Gate with 3-day median hysteresis on ratio to reduce chatter
    vrp_mult = pd.Series(1.0, index=df.index)
    t_vrp = df["trailing_vrp_btc"].rolling(3).mean().shift(1)
    d_rat = df["dvol_btc_ratio"].rolling(3).mean().shift(1)
    vix_l = df["vix_close"].shift(1)
    crash3 = df["ret3d_btc"].shift(1)
    vrp_mult[(t_vrp <= 0.0) | ((d_rat >= 1.25) & (d_rat < 1.45))] = 0.40
    vrp_mult[(d_rat >= 1.45) | (vix_l >= 35.0) | (crash3 <= -0.10)] = 0.0
    df["vrp_mult"] = vrp_mult
    df["sleeve_vrp_filtered"] = df["vrp_mult"] * df["sleeve_vrp_static"] + (1.0 - df["vrp_mult"]) * df["rwa_sweep_daily"]

    # ------------------------------------------------------------------
    # 2. SLEEVE 2: PERP BASIS & STAKING-ADJUSTED SOL CARRY (TRUE DAILY MTM BASIS!)
    # Combines daily 8h perp funding + exact daily Binance Futures vs Spot mark-to-market basis moves
    # ------------------------------------------------------------------
    df["sleeve_basis_unstaked"] = (
        (df["fund_btc_d"] + df["mtm_basis_btc"])
        + (df["fund_eth_d"] + df["mtm_basis_eth"])
        + (df["fund_sol_d"] + df["mtm_basis_sol"])
    ) / 3.0

    # Causal 14-day smoothed gating vs dynamic T-Bill + 150 bps execution hurdle
    hurdle_ann = df["tbill_3m_pct"].shift(1).fillna(2.0) + 1.50
    btc_f14 = df["fund_btc_d"].rolling(14).mean().shift(1) * 365.0 * 100.0
    eth_f14 = df["fund_eth_d"].rolling(14).mean().shift(1) * 365.0 * 100.0
    sol_f14 = df["fund_sol_d"].rolling(14).mean().shift(1) * 365.0 * 100.0 + df["jitosol_apy"].shift(1).fillna(0.0)

    w_bf_btc = (btc_f14 > hurdle_ann).astype(float)
    w_bf_eth = (eth_f14 > hurdle_ann).astype(float)
    w_bf_sol = (sol_f14 > hurdle_ann).astype(float)

    leg_btc = w_bf_btc * (df["fund_btc_d"] + df["mtm_basis_btc"]) + (1.0 - w_bf_btc) * df["rwa_sweep_daily"]
    leg_eth = w_bf_eth * (df["fund_eth_d"] + df["mtm_basis_eth"]) + (1.0 - w_bf_eth) * df["rwa_sweep_daily"]
    leg_sol = w_bf_sol * (df["fund_sol_d"] + df["jito_daily"] + df["mtm_basis_sol"]) + (1.0 - w_bf_sol) * df["rwa_sweep_daily"]
    df["w_bf_btc"], df["w_bf_eth"], df["w_bf_sol"] = w_bf_btc, w_bf_eth, w_bf_sol
    df["basis_active_frac"] = (w_bf_btc + w_bf_eth + w_bf_sol) / 3.0
    df["sleeve_basis_dynamic"] = (leg_btc + leg_eth + leg_sol) / 3.0

    # ------------------------------------------------------------------
    # 3. SLEEVE 3: CROWDING-SCALED VOL-TARGETED TREND (20% Target Asset Vol)
    # ------------------------------------------------------------------
    fund_sum_7d = (df["fund_btc_d"] + df["fund_eth_d"] + df["fund_sol_d"]).rolling(7).mean() / 3.0
    fund_q85 = fund_sum_7d.expanding(min_periods=90).quantile(0.85).shift(1)
    rsv_sum = (df["rsv_neg7_btc"] + df["rsv_neg7_sol"]) / 2.0
    rsv_q80 = rsv_sum.expanding(min_periods=90).quantile(0.80).shift(1)
    crowded_alert = ((fund_sum_7d.shift(1) > fund_q85) & (rsv_sum.shift(1) > rsv_q80)).astype(float)
    df["crowd_mult"] = np.where(crowded_alert == 1.0, 0.45, 1.00)

    trend_raw_legs, trend_filt_legs = [], []
    w_trend_cols = {}
    for a in ["btc", "eth", "sol"]:
        sig = (df[f"ma15_{a}"].shift(1) > df[f"ma50_{a}"].shift(1)).astype(float)
        vol_t = (df[f"rv21_{a}"].shift(1) / 100.0).clip(lower=0.20)
        vt_w = (0.20 / vol_t).clip(upper=1.20) * sig
        trend_raw_legs.append(vt_w * df[f"ret_{a}"])
        w_f = vt_w * df["crowd_mult"]
        w_trend_cols[f"wt_{a}"] = w_f
        idle_w = (1.0 - w_f).clip(lower=0.0)
        trend_filt_legs.append(w_f * df[f"ret_{a}"] + idle_w * df["rwa_sweep_daily"])
    for k, v in w_trend_cols.items():
        df[k] = v
    df["sleeve_trend_raw"] = sum(trend_raw_legs) / 3.0
    df["sleeve_trend_filtered"] = sum(trend_filt_legs) / 3.0

    # Pure Benchmarks
    df["bench_btc"] = df["ret_btc"]
    df["bench_crypto_ew"] = (df["ret_btc"] + df["ret_eth"] + df["ret_sol"]) / 3.0
    df["bench_crypto_60_40"] = 0.60 * df["bench_crypto_ew"]
    df["bench_static_carry"] = (df["sleeve_vrp_static"] + df["sleeve_basis_unstaked"] + df["sleeve_trend_raw"]) / 3.0

    # ------------------------------------------------------------------
    # 4. INTEGRATED CAPSTONE RISK-BUDGETED PORTFOLIO (2021-07-01 -> 2026-12-21)
    # ------------------------------------------------------------------
    oos = df.loc[df.index >= OOS_START].copy()

    # Institutional Bounded ERC across 3 Active Alpha Sleeves + Dedicated 20% Core RWA Reserve:
    # Causal 63-day rolling inverse volatility bounded inside [15%, 45%] of the 80% risk sleeve budget
    # so Basis carry cannot swallow 90% of capital merely due to low accrual variance.
    s_cols = ["sleeve_vrp_filtered", "sleeve_basis_dynamic", "sleeve_trend_filtered"]
    vols = pd.DataFrame({c: oos[c].rolling(63, min_periods=21).std(ddof=1).shift(1).clip(lower=0.0025) for c in s_cols}, index=oos.index)
    inv_v = 1.0 / vols
    raw_alloc = inv_v.div(inv_v.sum(axis=1), axis=0)
    # Shrink 50% toward equal risk sleeve budget (1/3 each) * 0.80 active allocation + 0.20 RWA Reserve
    bounded_alloc = (0.50 * raw_alloc + 0.50 * (1.0 / 3.0)) * 0.80
    bounded_alloc["rwa_reserve"] = 0.20
    bounded_alloc = bounded_alloc.fillna({"sleeve_vrp_filtered": 0.27, "sleeve_basis_dynamic": 0.27, "sleeve_trend_filtered": 0.26, "rwa_reserve": 0.20})

    # Compare 3 rebalancing schedules: Daily, 5% L1 Deadband, Weekly (7d)
    w_daily = bounded_alloc.copy()
    w_dead = apply_deadband(bounded_alloc, band=0.05)
    w_week = apply_weekly_rebalance(bounded_alloc, step=7)

    # Also deadband/weekly the underlying active signals so turnover reduction is genuine across every leg!
    def build_effective_legs(port_w: pd.DataFrame, smooth_signals: bool = False) -> pd.DataFrame:
        vrp_m = oos["vrp_mult"]
        bf_b, bf_e, bf_s = oos["w_bf_btc"], oos["w_bf_eth"], oos["w_bf_sol"]
        wt_b, wt_e, wt_s = oos["wt_btc"], oos["wt_eth"], oos["wt_sol"]
        if smooth_signals:
            # Round trend leg weights to 10% discrete buckets to avoid tiny daily vol-targeting micro-trades!
            wt_b = (wt_b * 10.0).round() / 10.0
            wt_e = (wt_e * 10.0).round() / 10.0
            wt_s = (wt_s * 10.0).round() / 10.0
        eff = pd.DataFrame({
            "eff_vrp": port_w["sleeve_vrp_filtered"] * vrp_m,
            "eff_bas_btc": port_w["sleeve_basis_dynamic"] * bf_b / 3.0,
            "eff_bas_eth": port_w["sleeve_basis_dynamic"] * bf_e / 3.0,
            "eff_bas_sol": port_w["sleeve_basis_dynamic"] * bf_s / 3.0,
            "eff_tr_btc": port_w["sleeve_trend_filtered"] * wt_b / 3.0,
            "eff_tr_eth": port_w["sleeve_trend_filtered"] * wt_e / 3.0,
            "eff_tr_sol": port_w["sleeve_trend_filtered"] * wt_s / 3.0,
        }, index=oos.index)
        eff["eff_cash_rwa"] = (1.0 - eff.sum(axis=1)).clip(lower=0.0)
        return eff

    def eval_port_from_eff(eff: pd.DataFrame, cash_ret: pd.Series) -> tuple[pd.Series, pd.Series]:
        port_ret = (
            eff["eff_vrp"] * oos["sleeve_vrp_static"]
            + eff["eff_bas_btc"] * (oos["fund_btc_d"] + oos["mtm_basis_btc"])
            + eff["eff_bas_eth"] * (oos["fund_eth_d"] + oos["mtm_basis_eth"])
            + eff["eff_bas_sol"] * (oos["fund_sol_d"] + oos["jito_daily"] + oos["mtm_basis_sol"])
            + eff["eff_tr_btc"] * oos["ret_btc"]
            + eff["eff_tr_eth"] * oos["ret_eth"]
            + eff["eff_tr_sol"] * oos["ret_sol"]
            + eff["eff_cash_rwa"] * cash_ret
        )
        traded_cols = [c for c in eff.columns if c != "eff_cash_rwa"]
        to = eff[traded_cols].diff().abs().sum(axis=1).fillna(0.0) * 0.5
        return port_ret, to

    eff_dead = apply_deadband(build_effective_legs(w_dead, smooth_signals=True), band=0.05)
    eff_week = apply_weekly_rebalance(build_effective_legs(w_week, smooth_signals=True), step=7)
    eff_daily = build_effective_legs(w_daily, smooth_signals=False)

    oos["port_capstone_zero_cash"], oos["to_deadband"] = eval_port_from_eff(eff_dead, pd.Series(0.0, index=oos.index))
    oos["port_capstone_tbill"], _ = eval_port_from_eff(eff_dead, oos["irx_daily"])
    oos["port_capstone_rwa_gross"], _ = eval_port_from_eff(eff_dead, oos["rwa_sweep_daily"])
    oos["port_capstone_rwa_net_15bps"] = oos["port_capstone_rwa_gross"] - oos["to_deadband"] * (15.0 / 10000.0)

    oos["port_weekly_rwa_gross"], oos["to_weekly"] = eval_port_from_eff(eff_week, oos["rwa_sweep_daily"])
    oos["port_daily_rwa_gross"], oos["to_daily"] = eval_port_from_eff(eff_daily, oos["rwa_sweep_daily"])

    for c in eff_dead.columns:
        oos[c] = eff_dead[c]

    oos.to_csv(PROC_DIR / "cross_market_backtest_panel.csv")

    # ------------------------------------------------------------------
    # EXPORT ANALYTICAL TABLES (T1-T4)
    # ------------------------------------------------------------------
    rf_zero = pd.Series(0.0, index=oos.index)
    rf_irx = oos["irx_daily"]

    t1_specs = [
        ("bench_btc", "Benchmark: BTC Spot Buy & Hold", None),
        ("bench_crypto_ew", "Benchmark: Equal-Weight Crypto (BTC/ETH/SOL)", None),
        ("bench_crypto_60_40", "Benchmark: 60/40 Crypto / Idle Cash", None),
        ("bench_static_carry", "Static Carry + Raw Trend (Unfiltered, 0% Cash)", None),
        ("sleeve_vrp_static", "Sleeve 1a: Static VRP Short-Variance (1x Vega)", None),
        ("sleeve_vrp_filtered", "Sleeve 1b: Regime-Filtered VRP + RWA Sweep", None),
        ("sleeve_basis_unstaked", "Sleeve 2a: Unstaked Perp Basis (BTC/ETH/SOL)", None),
        ("sleeve_basis_dynamic", "Sleeve 2b: Staked JitoSOL + Gated Perp + RWA", None),
        ("sleeve_trend_raw", "Sleeve 3a: Raw Vol-Targeted Trend (20% Vol Target)", None),
        ("sleeve_trend_filtered", "Sleeve 3b: Crowding-Gated Trend + RWA Sweep", None),
        ("port_capstone_zero_cash", "Capstone Bounded-ERC (0% Idle Cash)", oos["to_deadband"]),
        ("port_capstone_tbill", "Capstone Bounded-ERC + U.S. T-Bill Sweep (^IRX)", oos["to_deadband"]),
        ("port_capstone_rwa_gross", "Capstone Bounded-ERC + Solana RWA Sweep (Gross)", oos["to_deadband"]),
        ("port_capstone_rwa_net_15bps", "Capstone Bounded-ERC + Solana RWA (Net 15 bps)", oos["to_deadband"]),
    ]
    t1 = pd.DataFrame([compute_metrics(oos[c], rf_irx, lbl, to, oos["bench_btc"]) for c, lbl, to in t1_specs])
    t1.to_csv(TAB_DIR / "table1_walkforward_performance.csv", index=False)

    sub_rows = []
    for sub_name, dt_min in [
        ("Full Walk-Forward (2021-07..2026-12)", OOS_START),
        ("Solana CIP + JitoSOL Era (2025-03..2026-12)", RWA_ERA_START),
        ("Institutional ONYC+USDY RWA Era (2026-04..2026-12)", INST_RWA_START),
    ]:
        sub = oos.loc[oos.index >= dt_min]
        for col, lbl in [
            ("bench_btc", "BTC Buy & Hold"),
            ("bench_crypto_ew", "Crypto EW (BTC/ETH/SOL)"),
            ("bench_static_carry", "Unfiltered Static Carry"),
            ("port_capstone_tbill", "Capstone + T-Bill Sweep"),
            ("port_capstone_rwa_gross", "Capstone + Solana RWA (Gross)"),
            ("port_capstone_rwa_net_15bps", "Capstone + Solana RWA (Net 15 bps)"),
        ]:
            m = compute_metrics(sub[col], sub["irx_daily"], lbl, sub["to_deadband"] if "capstone" in col else None, sub["bench_btc"])
            m["regime"] = sub_name
            sub_rows.append(m)
    t2 = pd.DataFrame(sub_rows)
    t2.to_csv(TAB_DIR / "table2_subperiod_rwa_attribution.csv", index=False)

    stress_rows = []
    masks = {
        "All Days": pd.Series(True, index=oos.index),
        "Severe Crash Days (BTC <= -5%)": oos["bench_btc"] <= -0.05,
        "Altcoin Shock Days (SOL <= -8%)": oos["ret_sol"] <= -0.08,
        "Macro Stress (VIX >= 25)": oos["vix_close"].shift(1) >= 25.0,
        "Negative Funding Regime (SOL Fund < 0)": oos["fund_sol_d"].shift(1) < 0.0,
    }
    for rname, msk in masks.items():
        sub = oos.loc[msk.fillna(False)]
        for col, lbl in [
            ("bench_crypto_ew", "Crypto EW"),
            ("bench_static_carry", "Static Unfiltered"),
            ("sleeve_vrp_static", "Static VRP"),
            ("sleeve_vrp_filtered", "Filtered VRP"),
            ("port_capstone_rwa_net_15bps", "Capstone RWA (Net 15 bps)"),
        ]:
            s_ret = sub[col]
            stress_rows.append({
                "stress_regime": rname,
                "n_days": len(sub),
                "strategy": lbl,
                "mean_daily_bps": round(float(s_ret.mean() * 10000.0), 1),
                "median_daily_bps": round(float(s_ret.median() * 10000.0), 1),
                "worst_day_pct": round(float(s_ret.min() * 100.0), 2),
                "hit_rate_pos_pct": round(float((s_ret > 0).mean() * 100.0), 1),
            })
    t3 = pd.DataFrame(stress_rows)
    t3.to_csv(TAB_DIR / "table3_stress_regime_audit.csv", index=False)

    tc_rows = []
    for sched_lbl, g_col, to_col in [
        ("Weekly Discrete Rebalance (7d)", "port_weekly_rwa_gross", "to_weekly"),
        ("5% Weight Deadband + Bucketed Trend (Baseline)", "port_capstone_rwa_gross", "to_deadband"),
        ("Daily Unbuffered ERC (Continuous)", "port_daily_rwa_gross", "to_daily"),
    ]:
        for bps in [0, 5, 15, 30]:
            net_s = oos[g_col] - oos[to_col] * (bps / 10000.0)
            m = compute_metrics(net_s, rf_irx, f"{sched_lbl} @ {bps} bps", oos[to_col], oos["bench_btc"])
            m["fee_bps"] = bps
            m["rebalance_rule"] = sched_lbl
            tc_rows.append(m)
    t4 = pd.DataFrame(tc_rows)
    t4.to_csv(TAB_DIR / "table4_execution_cost_sensitivity.csv", index=False)

    print("=== TABLE 1: WALK-FORWARD PERFORMANCE (2021-07-01 -> 2026-12-21, N=2,000) ===")
    print(t1[["strategy", "cagr_pct", "excess_ann_pct", "ann_vol_pct", "excess_sharpe", "total_sharpe", "max_dd_pct", "cvar99_daily_pct", "btc_corr"]].to_string(index=False))
    print("\n=== TABLE 2: INSTITUTIONAL RWA & CIP SUB-PERIODS ===")
    print(t2[["regime", "strategy", "n_days", "cagr_pct", "excess_ann_pct", "ann_vol_pct", "excess_sharpe", "total_sharpe", "max_dd_pct"]].to_string(index=False))
    print("\n=== TABLE 3: STRESS REGIMES ===")
    print(t3[t3["stress_regime"] != "All Days"].to_string(index=False))
    print("\n=== TABLE 4: EXACT LEG-LEVEL TURNOVER & EXECUTION COST SENSITIVITY ===")
    print(t4[["rebalance_rule", "fee_bps", "cagr_pct", "excess_sharpe", "total_sharpe", "max_dd_pct", "ann_turnover_pct"]].to_string(index=False))


if __name__ == "__main__":
    build_panel()
