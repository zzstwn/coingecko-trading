import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from trader import (position_size, backtest_sma, realized_vol_annualized,
                    max_drawdown, atr_proxy, demo_series, risk_row)

def test_position_size_basic():
    r = position_size(10_000, 1.0, entry=100, stop=90)
    assert r["risk_usd"] == 100 and abs(r["quantity"] - 10) < 1e-9
    assert r["notional_usd"] == 1000 and r["warnings"] == []

def test_position_size_leverage_and_liquidity_warnings():
    r = position_size(1_000, 5.0, entry=100, stop=99, volume_24h=10_000)
    assert r["implied_leverage"] > 1
    assert any("leverage" in w for w in r["warnings"])
    assert any("24h volume" in w for w in r["warnings"])
    assert any("losses in a row" in w for w in r["warnings"])

def test_position_size_rejects_bad_inputs():
    for bad in [dict(account=0, risk_pct=1, entry=1, stop=0.5),
                dict(account=100, risk_pct=0, entry=1, stop=0.5),
                dict(account=100, risk_pct=1, entry=1, stop=1)]:
        try:
            position_size(**bad); assert False, bad
        except ValueError:
            pass

def test_backtest_uptrend_beats_flat_and_fees_hurt():
    prices = [100 * (1.01 ** i) for i in range(120)]
    free = backtest_sma(prices, 5, 20, fee_bps=0)
    costly = backtest_sma(prices, 5, 20, fee_bps=100)
    assert free["total_return_pct"] > 0 and free["trades"] >= 1
    assert costly["final_equity"] < free["final_equity"]
    assert free["max_drawdown_pct"] <= 0

def test_backtest_no_lookahead_on_crash():
    # Flat then instant -50%: strategy can lose at most the crash bar it holds.
    prices = [100.0] * 60 + [50.0] * 60
    r = backtest_sma(prices, 5, 20, fee_bps=0)
    assert r["total_return_pct"] >= -50.0
    assert r["buy_hold_return_pct"] == -50.0 or r["buy_hold_return_pct"] < -49

def test_vol_and_drawdown_and_atr():
    flat = [100.0] * 50
    assert realized_vol_annualized(flat) == 0.0
    assert max_drawdown([100, 120, 60, 90]) == -0.5
    assert abs(atr_proxy([100, 102, 101, 104], period=3) - (2 + 1 + 3) / 3) < 1e-9
    assert realized_vol_annualized(demo_series()) > 0.2

def test_risk_row_shape():
    market = {"id": "solana", "symbol": "sol", "current_price": 60.0,
              "price_change_percentage_24h": -4.9,
              "price_change_percentage_7d_in_currency": -15.0,
              "total_volume": 2.4e9, "market_cap": 3.4e10}
    row = risk_row(market, demo_series(start=60.0))
    assert row["symbol"] == "SOL" and row["max_notional_at_risk"] > 0
    assert row["suggested_stop_2atr"] < 60.0

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print(f"PASS {name}")
    print("all tests passed")
