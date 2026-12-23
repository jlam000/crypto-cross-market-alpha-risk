"""Invariant and backtest reproducibility tests for Paper #11."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_backtest_panel_integrity():
    df = pd.read_csv(ROOT / "data" / "processed" / "cross_market_backtest_panel.csv")
    assert len(df) == 2000
    assert df["date"].min() == "2021-07-01"
    assert df["date"].max() == "2026-12-21"
    for col in [
        "ret_btc", "sleeve_vrp_filtered", "sleeve_basis_dynamic",
        "sleeve_trend_filtered", "port_capstone_rwa_gross", "port_capstone_rwa_net_15bps",
        "to_deadband", "rwa_sweep_apy",
    ]:
        assert col in df.columns
        assert df[col].notna().all()


def test_tables_and_monotonic_dominance():
    t1 = pd.read_csv(ROOT / "data" / "tables" / "table1_walkforward_performance.csv")
    t2 = pd.read_csv(ROOT / "data" / "tables" / "table2_subperiod_rwa_attribution.csv")
    t3 = pd.read_csv(ROOT / "data" / "tables" / "table3_stress_regime_audit.csv")
    t4 = pd.read_csv(ROOT / "data" / "tables" / "table4_execution_cost_sensitivity.csv")
    t5 = pd.read_csv(ROOT / "data" / "tables" / "table5_bootstrap_inference.csv")
    t6 = pd.read_csv(ROOT / "data" / "tables" / "table6_parameter_sensitivity.csv")
    t7 = pd.read_csv(ROOT / "data" / "tables" / "table7_factor_spanning_dsr.csv")
    t8 = pd.read_csv(ROOT / "data" / "tables" / "table8_margin_haircuts_and_ablation.csv")

    assert len(t1) >= 14
    assert len(t2) == 18
    assert len(t3) == 25
    assert len(t4) == 12
    assert len(t5) == 5
    assert len(t6) == 10
    assert len(t7) >= 6
    assert len(t8) >= 12
    assert (t6["excess_sharpe"] > 0.50).all()
    assert (t6["max_dd_pct"] > -5.5).all()

    span_alpha = t7[(t7["test"].str.contains("Multi-Factor")) & (t7["variable"] == "Alpha (Ann. %)")].iloc[0]
    assert span_alpha["coef"] > 2.0 and span_alpha["p_hac5"] < 0.05
    hc25 = t8[t8["variant"].str.contains("Full 2,000d: Margin Haircut 25%")].iloc[0]
    assert hc25["excess_sharpe"] > 0.70

    cap_net = t1[t1["strategy"].str.contains("Net 15 bps")].iloc[0]
    btc = t1[t1["strategy"].str.contains("BTC Spot")].iloc[0]
    assert cap_net["excess_sharpe"] > btc["excess_sharpe"] * 3.0
    assert abs(cap_net["max_dd_pct"]) < abs(btc["max_dd_pct"]) * 0.10

    # Weekly rebalance must have strictly lower turnover than daily ERC
    wk = t4[(t4["rebalance_rule"].str.contains("Weekly")) & (t4["fee_bps"] == 0)].iloc[0]
    dl = t4[(t4["rebalance_rule"].str.contains("Daily")) & (t4["fee_bps"] == 0)].iloc[0]
    assert wk["ann_turnover_pct"] < dl["ann_turnover_pct"] * 0.65


def test_deliverables_present():
    for fname in [
        "fig1_cumulative_wealth_drawdown.png",
        "fig2_sleeve_attribution_frontier.png",
        "fig3_rwa_cash_sweep_regime.png",
        "fig4_stress_audit_and_fee_drag.png",
        "fig5_margin_haircuts_and_ablation.png",
    ]:
        p = ROOT / "figures" / fname
        assert p.exists() and p.stat().st_size > 40_000
    assert (ROOT / "paper" / "PAPER.md").exists()
    assert (ROOT / "paper" / "PAPER.pdf").exists()
