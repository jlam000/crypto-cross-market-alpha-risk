"""
Step 1 (Paper #11): Fetch unified cross-market daily dataset through December 2026.

Sources (100% public APIs, reproducible):
  1. Deribit DVOL Daily (BTC, ETH: 2021-03 .. 2026-12)
  2. Binance Spot 1d Klines (BTCUSDT, ETHUSDT, SOLUSDT: 2021-03 .. 2026-12)
  3. Binance Perp 8h Funding Rates paginated (BTCUSDT, ETHUSDT, SOLUSDT: 2021-03 .. 2026-12)
  4. DeFiLlama Yield Charts (JitoSOL, Kamino USDC, Save USDC, Ondo USDY, OnRe ONYC)
  5. Yahoo Finance Daily Macro Benchmarks (^VIX, ^IRX)
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

SESS = requests.Session()
SESS.headers.update({"User-Agent": "CryptoCrossMarketResearch/1.0", "Accept": "application/json"})

START_DATE = "2021-03-24"
START_MS = int(pd.Timestamp(START_DATE, tz="UTC").timestamp() * 1000)
END_MS = int(datetime.now(timezone.utc).timestamp() * 1000)

DEFILLAMA_POOLS = {
    "jitosol": "0e7d0722-9054-4907-8593-567b353c0900",
    "kamino_usdc": "d2141a59-c199-4be7-8d4b-c8223954836b",
    "save_usdc": "dde4c16c-504d-470b-9404-006287ce0906",
    "usdy": "00b83068-9f87-4411-b5d7-5d2ff48c40c4",
    "onyc": "7083d6a5-e3cb-4eeb-8204-f1b735e4ecbb",
}


def fetch_dvol(ccy: str) -> pd.DataFrame:
    rows = []
    cur_end = END_MS
    for _ in range(35):
        r = SESS.get(
            "https://www.deribit.com/api/v2/public/get_volatility_index_data",
            params={"currency": ccy, "start_timestamp": START_MS, "end_timestamp": cur_end, "resolution": "1D"},
            timeout=20,
        )
        r.raise_for_status()
        res = r.json().get("result", {})
        data = res.get("data", [])
        if not data:
            break
        rows.extend(data)
        cont = res.get("continuation")
        if not cont or cont >= cur_end or data[0][0] <= START_MS:
            break
        cur_end = int(cont) - 1
        time.sleep(0.06)

    df = pd.DataFrame(rows, columns=["ts_ms", "dvol_open", "dvol_high", "dvol_low", "dvol_close"])
    df = df.drop_duplicates(subset=["ts_ms"]).sort_values("ts_ms").reset_index(drop=True)
    df["date"] = pd.to_datetime(df["ts_ms"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    df["asset"] = ccy
    return df[["date", "asset", "dvol_open", "dvol_high", "dvol_low", "dvol_close"]]


def fetch_binance_spot(symbol: str) -> pd.DataFrame:
    rows = []
    cur_start = START_MS
    for _ in range(15):
        r = SESS.get(
            "https://api.binance.com/api/v3/klines",
            params={"symbol": symbol, "interval": "1d", "startTime": cur_start, "endTime": END_MS, "limit": 1000},
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        if not data:
            break
        rows.extend(data)
        last_open = int(data[-1][0])
        if len(data) < 1000 or last_open >= END_MS:
            break
        cur_start = last_open + 86_400_000
        time.sleep(0.06)

    cols = [
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_vol", "trades", "tb_base", "tb_quote", "ignore",
    ]
    df = pd.DataFrame(rows, columns=cols)
    for c in ["open", "high", "low", "close", "volume", "quote_vol"]:
        df[c] = df[c].astype(float)
    df["date"] = pd.to_datetime(df["open_time"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    df["symbol"] = symbol
    return df.drop_duplicates(subset=["date"]).sort_values("date")[["date", "symbol", "open", "high", "low", "close", "volume", "quote_vol"]]


def fetch_binance_perp(symbol: str) -> pd.DataFrame:
    """Fetch Binance USD-M Futures 1d klines (2021-03 .. 2026-12) for true MTM basis MTM P&L."""
    rows = []
    cur_start = START_MS
    for _ in range(15):
        r = SESS.get(
            "https://fapi.binance.com/fapi/v1/klines",
            params={"symbol": symbol, "interval": "1d", "startTime": cur_start, "endTime": END_MS, "limit": 1000},
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        if not data:
            break
        rows.extend(data)
        last_open = int(data[-1][0])
        if len(data) < 1000 or last_open >= END_MS:
            break
        cur_start = last_open + 86_400_000
        time.sleep(0.06)
    cols = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_vol", "trades", "tb_base", "tb_quote", "ignore"]
    df = pd.DataFrame(rows, columns=cols)
    df["perp_close"] = df["close"].astype(float)
    df["date"] = pd.to_datetime(df["open_time"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    df["symbol"] = symbol
    return df.drop_duplicates(subset=["date"]).sort_values("date")[["date", "symbol", "perp_close"]]


def fetch_binance_funding(symbol: str) -> pd.DataFrame:
    rows = []
    cur_start = START_MS
    for _ in range(20):
        r = SESS.get(
            "https://fapi.binance.com/fapi/v1/fundingRate",
            params={"symbol": symbol, "startTime": cur_start, "endTime": END_MS, "limit": 1000},
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        if not data:
            break
        rows.extend(data)
        last_ts = int(data[-1]["fundingTime"])
        if len(data) < 1000 or last_ts >= END_MS:
            break
        cur_start = last_ts + 1
        time.sleep(0.06)

    df = pd.DataFrame(rows)
    df["fundingRate"] = df["fundingRate"].astype(float)
    df["timestamp_utc"] = pd.to_datetime(df["fundingTime"], unit="ms", utc=True)
    df["date"] = df["timestamp_utc"].dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset=["fundingTime"]).sort_values("fundingTime")
    daily = df.groupby("date", as_index=False).agg(
        funding_daily=("fundingRate", "sum"),
        funding_n=("fundingRate", "count"),
    )
    daily["funding_ann_pct"] = daily["funding_daily"] * 365.0 * 100.0
    daily["symbol"] = symbol
    return daily


def fetch_defillama_pool(name: str, pid: str) -> pd.DataFrame:
    r = SESS.get(f"https://yields.llama.fi/chart/{pid}", timeout=25)
    r.raise_for_status()
    data = r.json().get("data", [])
    df = pd.DataFrame(data)
    df["date"] = pd.to_datetime(df["timestamp"], utc=True).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset=["date"], keep="last").sort_values("date")
    df["pool_name"] = name
    cols = [c for c in ["date", "pool_name", "tvlUsd", "apy", "apyBase", "apyReward", "apyBase7d"] if c in df.columns]
    return df[cols]


def fetch_yahoo_series(ticker: str, col_name: str) -> pd.DataFrame:
    r = SESS.get(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
        params={"range": "6y", "interval": "1d"},
        timeout=20,
    )
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    ts = res["timestamp"]
    closes = res["indicators"]["quote"][0]["close"]
    df = pd.DataFrame({
        "date": pd.to_datetime(ts, unit="s", utc=True).strftime("%Y-%m-%d"),
        col_name: closes,
    }).dropna()
    return df.drop_duplicates(subset=["date"], keep="last").sort_values("date")


def main() -> None:
    dvol_all = pd.concat([fetch_dvol(c) for c in ["BTC", "ETH"]], ignore_index=True)
    dvol_all.to_csv(RAW_DIR / "deribit_dvol_daily.csv", index=False)
    print(f"[OK] deribit_dvol_daily.csv: {len(dvol_all)} rows ({dvol_all['date'].min()} -> {dvol_all['date'].max()})")

    spot_all = pd.concat([fetch_binance_spot(s) for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]], ignore_index=True)
    spot_all.to_csv(RAW_DIR / "binance_spot_daily.csv", index=False)
    print(f"[OK] binance_spot_daily.csv: {len(spot_all)} rows ({spot_all['date'].min()} -> {spot_all['date'].max()})")

    perp_all = pd.concat([fetch_binance_perp(s) for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]], ignore_index=True)
    perp_all.to_csv(RAW_DIR / "binance_perp_daily.csv", index=False)
    print(f"[OK] binance_perp_daily.csv: {len(perp_all)} rows ({perp_all['date'].min()} -> {perp_all['date'].max()})")

    fund_all = pd.concat([fetch_binance_funding(s) for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]], ignore_index=True)
    fund_all.to_csv(RAW_DIR / "binance_funding_daily.csv", index=False)
    print(f"[OK] binance_funding_daily.csv: {len(fund_all)} rows ({fund_all['date'].min()} -> {fund_all['date'].max()})")

    dl_all = pd.concat([fetch_defillama_pool(k, v) for k, v in DEFILLAMA_POOLS.items()], ignore_index=True)
    dl_all.to_csv(RAW_DIR / "defillama_yields_daily.csv", index=False)
    print(f"[OK] defillama_yields_daily.csv: {len(dl_all)} rows ({dl_all['date'].min()} -> {dl_all['date'].max()})")

    vix = fetch_yahoo_series("^VIX", "vix_close")
    irx = fetch_yahoo_series("^IRX", "tbill_3m_pct")
    gspc = fetch_yahoo_series("^GSPC", "sp500_close")
    macro = vix.merge(irx, on="date", how="outer").merge(gspc, on="date", how="outer").sort_values("date")
    macro.to_csv(RAW_DIR / "macro_vix_irx_daily.csv", index=False)
    print(f"[OK] macro_vix_irx_daily.csv: {len(macro)} rows ({macro['date'].min()} -> {macro['date'].max()})")


if __name__ == "__main__":
    main()
