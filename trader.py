#!/usr/bin/env python3
"""TailRisk Desk — position sizing, volatility dashboard & backtester
for Solana long-tail tokens, powered by the CoinGecko API.

Superteam Earn entry: Long Tail — Trading & Financial Markets with
CoinGecko Data. Standard library only, zero dependencies.

This is a risk-education tool, NOT financial advice. Backtests describe
the past; they do not predict future returns.
"""
import argparse, json, math, os, statistics, sys, urllib.request, urllib.error

API = "https://api.coingecko.com/api/v3"
SOLANA_WATCHLIST = ["solana", "bonk", "dogwifcoin", "jupiter-exchange-solana",
                    "raydium", "pyth-network"]

# ---------------------------------------------------------------- CoinGecko
def _get(path):
    req = urllib.request.Request(API + path,
                                 headers={"Accept": "application/json",
                                          "User-Agent": "tailrisk-desk/1.0"})
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    if key:  # optional Demo/Analyst key; keyless free tier also works
        req.add_header("x-cg-demo-api-key", key)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def fetch_markets(ids):
    q = ",".join(ids)
    return _get(f"/coins/markets?vs_currency=usd&ids={q}"
                "&price_change_percentage=24h,7d,30d")

def fetch_history(coin_id, days=90):
    """Daily close series from CoinGecko market_chart."""
    data = _get(f"/coins/{coin_id}/market_chart?vs_currency=usd"
                f"&days={days}&interval=daily")
    return [p[1] for p in data.get("prices", []) if p and p[1] > 0]

# ---------------------------------------------------------------- analytics
def daily_returns(prices):
    return [prices[i] / prices[i - 1] - 1 for i in range(1, len(prices))]

def realized_vol_annualized(prices):
    """Annualized stdev of daily log returns."""
    if len(prices) < 3:
        return 0.0
    lr = [math.log(prices[i] / prices[i - 1]) for i in range(1, len(prices))]
    return statistics.pstdev(lr) * math.sqrt(365)

def atr_proxy(prices, period=14):
    """Mean absolute daily move over the last `period` days (close-only ATR)."""
    moves = [abs(prices[i] - prices[i - 1]) for i in range(1, len(prices))]
    tail = moves[-period:] or moves
    return sum(tail) / len(tail) if tail else 0.0

def max_drawdown(prices):
    peak, worst = prices[0], 0.0
    for p in prices:
        peak = max(peak, p)
        worst = min(worst, p / peak - 1)
    return worst

def sma(values, period, i):
    if i + 1 < period:
        return None
    return sum(values[i + 1 - period:i + 1]) / period

def backtest_sma(prices, fast=10, slow=30, fee_bps=10.0, start=10_000.0):
    """Long/flat SMA-crossover backtest with per-trade fees.

    Signal at close i, position held from i to i+1 (no lookahead).
    Returns metrics dict incl. buy-and-hold comparison and equity curve.
    """
    if fast >= slow:
        raise ValueError("fast period must be < slow period")
    if len(prices) <= slow:
        raise ValueError(f"need > {slow} price points, got {len(prices)}")
    fee = fee_bps / 10_000
    equity, curve, in_pos, trades, wins = start, [start], False, 0, 0
    entry_equity = None
    daily = []
    for i in range(slow, len(prices)):
        f, s = sma(prices, fast, i), sma(prices, slow, i)
        want = f is not None and s is not None and f > s
        if want and not in_pos:
            equity *= (1 - fee); in_pos, trades = True, trades + 1
            entry_equity = equity
        elif not want and in_pos:
            equity *= (1 - fee); in_pos = False
            if entry_equity and equity > entry_equity:
                wins += 1
        if i + 1 < len(prices):
            r = prices[i + 1] / prices[i] - 1 if in_pos else 0.0
            daily.append(r)
            equity *= (1 + r)
            curve.append(equity)
    if in_pos:
        equity *= (1 - fee)
        if entry_equity and equity > entry_equity:
            wins += 1
    bh = start * prices[-1] / prices[slow]
    sharpe = 0.0
    if len(daily) > 2 and statistics.pstdev(daily) > 0:
        sharpe = statistics.mean(daily) / statistics.pstdev(daily) * math.sqrt(365)
    closed = trades
    return {
        "strategy": f"SMA {fast}/{slow} crossover, long/flat",
        "bars": len(prices) - slow, "trades": trades,
        "win_rate_pct": round(100 * wins / closed, 1) if closed else 0.0,
        "final_equity": round(equity, 2),
        "total_return_pct": round(100 * (equity / start - 1), 2),
        "buy_hold_return_pct": round(100 * (bh / start - 1), 2),
        "max_drawdown_pct": round(100 * max_drawdown(curve), 2),
        "sharpe_annualized": round(sharpe, 2),
        "fee_bps_per_trade": fee_bps,
        "equity_curve": [round(x, 2) for x in curve],
    }

def position_size(account, risk_pct, entry, stop, volume_24h=None):
    """Fixed-fractional position sizing.

    qty = (account * risk%) / |entry - stop|. Flags implied leverage and
    exit-liquidity risk (notional as % of 24h volume) — the two ways
    long-tail Solana trades actually blow up.
    """
    if account <= 0 or entry <= 0:
        raise ValueError("account and entry must be positive")
    if not (0 < risk_pct <= 100):
        raise ValueError("risk_pct must be in (0, 100]")
    risk_per_unit = abs(entry - stop)
    if risk_per_unit == 0:
        raise ValueError("stop must differ from entry")
    risk_usd = account * risk_pct / 100
    qty = risk_usd / risk_per_unit
    notional = qty * entry
    out = {
        "account_usd": account, "risk_pct": risk_pct,
        "risk_usd": round(risk_usd, 2), "entry": entry, "stop": stop,
        "stop_distance_pct": round(100 * risk_per_unit / entry, 2),
        "quantity": qty, "notional_usd": round(notional, 2),
        "notional_pct_of_account": round(100 * notional / account, 1),
        "implied_leverage": round(notional / account, 2),
        "warnings": [],
    }
    if notional > account:
        out["warnings"].append(
            f"notional is {notional/account:.1f}x the account — this size "
            "needs leverage/margin or a wider stop")
    if risk_pct > 2:
        out["warnings"].append(
            f"risking {risk_pct}% per trade: 10 losses in a row = "
            f"-{100*(1-(1-risk_pct/100)**10):.0f}% of account")
    if volume_24h:
        share = 100 * notional / volume_24h
        out["notional_pct_of_24h_volume"] = round(share, 3)
        if share > 1:
            out["warnings"].append(
                f"position is {share:.1f}% of 24h volume — exiting at the "
                "stop will move the price (slippage risk)")
    return out

def risk_row(market, prices, account=10_000.0, risk_pct=1.0):
    """One dashboard row: vol, drawdown, liquidity, ATR-stop size."""
    price = market["current_price"]
    vol = realized_vol_annualized(prices)
    atr = atr_proxy(prices)
    stop = max(price - 2 * atr, price * 0.01)
    size = position_size(account, risk_pct, price, stop,
                         market.get("total_volume"))
    return {
        "id": market["id"], "symbol": market["symbol"].upper(),
        "price": price,
        "change_24h_pct": round(market.get("price_change_percentage_24h") or 0, 2),
        "change_7d_pct": round(market.get("price_change_percentage_7d_in_currency") or 0, 2),
        "vol_annualized_pct": round(100 * vol, 1),
        "max_drawdown_90d_pct": round(100 * max_drawdown(prices), 1) if prices else None,
        "atr_14d": atr, "atr_pct_of_price": round(100 * atr / price, 2) if price else None,
        "volume_mcap_pct": round(100 * (market.get("total_volume") or 0) /
                                 market["market_cap"], 2) if market.get("market_cap") else None,
        "suggested_stop_2atr": stop,
        "max_notional_at_risk": size["notional_usd"],
        "warnings": size["warnings"],
    }

# ---------------------------------------------------------------- demo data
def demo_series(seed=7, n=180, start=100.0, drift=0.001, vol=0.035):
    """Deterministic synthetic series so the tool demos offline / rate-limited.
    Always labelled DEMO DATA in output; never mixed with live numbers."""
    import random
    rng, prices, p = random.Random(seed), [], start
    for i in range(n):
        regime = 0.004 if 40 < i < 100 else (-0.003 if i >= 130 else drift)
        p *= math.exp(rng.gauss(regime, vol))
        prices.append(round(p, 4))
    return prices

# ---------------------------------------------------------------- rendering
def sparkline(values, width=48):
    if len(values) < 2:
        return ""
    step = max(1, len(values) // width)
    pts = values[::step][-width:]
    lo, hi = min(pts), max(pts)
    blocks = "▁▂▃▄▅▆▇█"
    return "".join(blocks[0 if hi == lo else
                          min(7, int(8 * (v - lo) / (hi - lo)))] for v in pts)

def fmt_price(p):
    if p >= 1: return f"${p:,.2f}"
    if p >= 0.01: return f"${p:,.4f}"
    return f"${p:,.8f}".rstrip("0")

FOOTER = ("Data by CoinGecko (https://www.coingecko.com). "
          "Not financial advice — risk education only; backtests do not "
          "predict future returns.")

def cmd_dashboard(args):
    ids = args.ids or SOLANA_WATCHLIST
    markets = fetch_markets(ids)
    by_id = {m["id"]: m for m in markets}
    rows = []
    for cid in ids:
        if cid not in by_id:
            print(f"  ! {cid}: not found on CoinGecko", file=sys.stderr); continue
        rows.append(risk_row(by_id[cid], fetch_history(cid, args.days),
                             args.account, args.risk))
    if args.json:
        print(json.dumps(rows, indent=2)); return
    print(f"\nTAILRISK DESK — Solana risk dashboard "
          f"(account ${args.account:,.0f}, risk {args.risk}%/trade, "
          f"stop = entry - 2xATR14)\n")
    print(f"{'TOKEN':<8}{'PRICE':>12}{'24H%':>8}{'7D%':>8}{'VOL(ann)%':>11}"
          f"{'MAXDD%':>8}{'ATR%':>7}{'VOL/MCAP%':>11}{'MAX NOTIONAL':>14}")
    for r in rows:
        print(f"{r['symbol']:<8}{fmt_price(r['price']):>12}"
              f"{r['change_24h_pct']:>8.1f}{r['change_7d_pct']:>8.1f}"
              f"{r['vol_annualized_pct']:>11.0f}{r['max_drawdown_90d_pct']:>8.1f}"
              f"{r['atr_pct_of_price']:>7.2f}{r['volume_mcap_pct']:>11.2f}"
              f"${r['max_notional_at_risk']:>13,.0f}")
    print("\nReading it: higher annualized vol / ATR% => smaller notional for "
          "the same dollar risk.\nLow VOL/MCAP% => thin exit liquidity; "
          "MAXDD% is the worst peak-to-trough in the window.")
    print("\n" + FOOTER)

def cmd_size(args):
    entry, stop, vol24 = args.entry, args.stop, None
    if args.coin:
        m = fetch_markets([args.coin])[0]
        entry = entry or m["current_price"]
        vol24 = m.get("total_volume")
        if stop is None:
            atr = atr_proxy(fetch_history(args.coin, 90))
            stop = entry - args.atr_mult * atr
            print(f"{m['symbol'].upper()} live {fmt_price(entry)} | "
                  f"ATR14 {fmt_price(atr)} | stop = entry - "
                  f"{args.atr_mult}xATR = {fmt_price(stop)}")
    if entry is None or stop is None:
        sys.exit("size needs --coin (live entry + ATR stop) or --entry and --stop")
    out = position_size(args.account, args.risk, entry, stop, vol24)
    if args.json:
        print(json.dumps(out, indent=2)); return
    print(f"\nPOSITION SIZE — risk {out['risk_pct']}% of "
          f"${out['account_usd']:,.0f} = ${out['risk_usd']:,.2f}")
    print(f"  entry {fmt_price(entry)}  stop {fmt_price(stop)}  "
          f"({out['stop_distance_pct']}% away)")
    print(f"  quantity        {out['quantity']:,.4f}")
    print(f"  notional        ${out['notional_usd']:,.2f} "
          f"({out['notional_pct_of_account']}% of account, "
          f"{out['implied_leverage']}x implied leverage)")
    if "notional_pct_of_24h_volume" in out:
        print(f"  vs 24h volume   {out['notional_pct_of_24h_volume']}% of "
              "daily volume")
    for w in out["warnings"]:
        print(f"  ⚠ {w}")
    print("\n" + FOOTER)

def cmd_backtest(args):
    if args.demo:
        prices, label = demo_series(), "DEMO DATA (synthetic, seeded)"
    else:
        prices = fetch_history(args.coin, args.days)
        label = f"{args.coin} — CoinGecko daily closes, {args.days}d"
    res = backtest_sma(prices, args.fast, args.slow, args.fee)
    if args.json:
        print(json.dumps({k: v for k, v in res.items()}, indent=2)); return
    print(f"\nBACKTEST — {label}")
    print(f"  {res['strategy']} | fee {res['fee_bps_per_trade']}bps/trade | "
          f"{res['bars']} bars")
    print(f"  price sparkline  {sparkline(prices)}")
    print(f"  equity sparkline {sparkline(res['equity_curve'])}")
    print(f"  strategy return  {res['total_return_pct']:+.2f}%  "
          f"(final ${res['final_equity']:,.2f} from $10,000)")
    print(f"  buy & hold       {res['buy_hold_return_pct']:+.2f}%")
    print(f"  max drawdown     {res['max_drawdown_pct']:.2f}%")
    print(f"  Sharpe (ann.)    {res['sharpe_annualized']}")
    print(f"  trades {res['trades']} | win rate {res['win_rate_pct']}%")
    print("\n  Past performance does not predict future returns; fees, "
          "slippage and\n  liquidity on long-tail tokens make live results "
          "worse than backtests.")
    print("\n" + FOOTER)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dashboard", help="volatility/liquidity risk table")
    d.add_argument("ids", nargs="*", help="CoinGecko IDs (default: Solana watchlist)")
    d.add_argument("--account", type=float, default=10_000)
    d.add_argument("--risk", type=float, default=1.0, help="%% risked per trade")
    d.add_argument("--days", type=int, default=90)
    d.add_argument("--json", action="store_true")
    d.set_defaults(fn=cmd_dashboard)
    s = sub.add_parser("size", help="position-sizing calculator")
    s.add_argument("--coin", help="CoinGecko ID for live entry + ATR stop")
    s.add_argument("--account", type=float, default=10_000)
    s.add_argument("--risk", type=float, default=1.0)
    s.add_argument("--entry", type=float)
    s.add_argument("--stop", type=float)
    s.add_argument("--atr-mult", type=float, default=2.0)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_size)
    b = sub.add_parser("backtest", help="SMA-crossover backtester")
    b.add_argument("coin", nargs="?", default="solana")
    b.add_argument("--days", type=int, default=365)
    b.add_argument("--fast", type=int, default=10)
    b.add_argument("--slow", type=int, default=30)
    b.add_argument("--fee", type=float, default=10.0, help="fee bps per trade")
    b.add_argument("--demo", action="store_true", help="synthetic offline data")
    b.add_argument("--json", action="store_true")
    b.set_defaults(fn=cmd_backtest)
    args = p.parse_args(argv)
    try:
        args.fn(args)
    except urllib.error.HTTPError as e:
        sys.exit(f"CoinGecko API error {e.code} ({e.reason}). Free tier is "
                 "rate-limited — wait a minute, set COINGECKO_API_KEY, or "
                 "try: python3 trader.py backtest --demo")
    except (ValueError, IndexError) as e:
        sys.exit(f"error: {e}")

if __name__ == "__main__":
    main()
