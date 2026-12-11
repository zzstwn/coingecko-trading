# TailRisk Desk — Position Sizing, Volatility Dashboard & Backtester for Solana Tokens

Superteam Earn entry: **Long Tail: Trading & Financial Markets with CoinGecko Data**
(built during the hackathon build window, December 2026).

Retail traders on Solana's long tail rarely die from a bad idea — they die
from **bad sizing**: a 5%-risk trade on a 110%-volatility token, a stop
inside the noise, a position bigger than the exit liquidity. TailRisk Desk
is a risk-first trading tool that turns CoinGecko market + historical data
into three answers before you trade:

1. **How big can I go?** — fixed-fractional position sizing with ATR-based
   stops, implied-leverage and exit-liquidity warnings.
2. **How violent is this token?** — a Solana risk dashboard: annualized
   realized volatility, 90-day max drawdown, ATR%, volume/market-cap
   liquidity, and the max notional your risk budget allows per token.
3. **Would this rule have survived?** — a no-lookahead SMA-crossover
   backtester (fees included) vs buy-and-hold, with Sharpe, drawdown,
   win rate and equity sparkline.

![Risk dashboard](screenshots/01-risk-dashboard.png)
![Position sizing](screenshots/02-position-sizing.png)
![Backtest](screenshots/03-backtest.png)

## Setup

Requirements: Python 3.10+ (standard library only, zero dependencies).

```bash
git clone https://github.com/zzstwn/coingecko-trading.git
cd coingecko-trading

# Optional: CoinGecko Demo/Analyst key for higher rate limits.
# Everything also works keyless on the free public API.
cp .env.example .env        # fill in COINGECKO_API_KEY, then export it:
export COINGECKO_API_KEY=<your key>   # never commit a real key
```

## Run

```bash
# 1) Risk dashboard for the default Solana watchlist (SOL BONK WIF JUP RAY PYTH)
python3 trader.py dashboard
python3 trader.py dashboard solana bonk --account 5000 --risk 0.5

# 2) Position sizing — live entry + ATR stop from CoinGecko history
python3 trader.py size --coin solana --account 10000 --risk 1
#    …or fully manual:
python3 trader.py size --account 10000 --risk 1 --entry 57.91 --stop 53.16

# 3) Backtest SMA 10/30 on 365 days of CoinGecko daily closes
python3 trader.py backtest solana --days 365 --fast 10 --slow 30 --fee 10
python3 trader.py backtest bonk --json     # machine-readable for bots
python3 trader.py backtest --demo          # offline synthetic data (labelled)
```

Coin IDs are CoinGecko IDs (e.g. `solana`, `bonk`, `dogwifcoin`,
`jupiter-exchange-solana`, `raydium`, `pyth-network`).

## How it works

- **Sizing**: `qty = (account × risk%) / |entry − stop|`. Warnings fire when
  notional implies leverage, when risk/trade > 2% (with the 10-loss streak
  math), and when the position exceeds 1% of 24h volume (your stop exit
  would move the price).
- **Volatility**: annualized stdev of daily log returns; **ATR14** as mean
  absolute daily move (close-only proxy); default stop = entry − 2×ATR so
  the stop sits outside normal noise.
- **Backtester**: signal at close *i*, position held *i → i+1* (no
  lookahead), per-trade fee in bps, long/flat. Reports total return vs
  buy-and-hold, max drawdown, annualized Sharpe, trades and win rate.

## How CoinGecko API is used

CoinGecko data is the core of the product — every number above is derived
from it:

- `GET /api/v3/coins/markets?vs_currency=usd&ids=...&price_change_percentage=24h,7d,30d`
  — live price, market cap, 24h volume and % changes. Drives the dashboard
  table, the liquidity (volume/mcap) check, and the live entry price +
  exit-liquidity warning in the sizing calculator.
- `GET /api/v3/coins/{id}/market_chart?vs_currency=usd&days=...&interval=daily`
  — historical daily prices. This series powers realized volatility, ATR,
  max drawdown, and the entire backtester (365-day runs included).
- Auth: optional `x-cg-demo-api-key` header from `COINGECKO_API_KEY`
  (see `.env.example`); keyless free-tier access works without it.

## How Solana is used

The tool is built for Solana-ecosystem trading: the default watchlist is
SOL, BONK, WIF, JUP, RAY and PYTH, and any Solana token listed on CoinGecko
works by ID. It targets the failure modes specific to Solana's long tail —
100%+ annualized volatility, −50%+ drawdowns inside 90 days, and thin
volume/mcap exits — and converts them into a concrete max position size
per token for a given account and risk budget. `--json` output is designed
to plug into Solana trading/alert bots. Roadmap: Jupiter quote-based
slippage estimation for the exit check, Solana RPC holder-concentration
flags, per-wallet portfolio heat (sum of open risk).

## Demo (live, 2026-12-11)

See `DEMO.txt` and `screenshots/`. Highlights from the live run:

- Dashboard: SOL $57.91, 70% annualized vol, −53.7% 90d max drawdown →
  max notional **$1,220** at 1% risk on $10k. JUP (109% vol) → only $913;
  RAY 119% vol, PYTH −59.5% max drawdown.
- Sizing: SOL entry $57.91, ATR14 $2.37, stop $53.16 → 21.05 SOL,
  $1,219 notional (0.12× leverage) to risk exactly $100.
- Backtest SOL 365d SMA 10/30: **+0.36%** strategy vs **−57.36%**
  buy-and-hold (6 trades, −36.4% max drawdown). BONK: −43.14% vs −82.21%.
  The point isn't alpha — it's that a rules-based exit avoided most of a
  long-tail collapse. Past performance does not predict future returns.

## Tests

```bash
python3 tests/test_trader.py   # 7 tests, no pytest needed
```

Sizing math + warnings, backtest fee/no-lookahead behavior, volatility /
drawdown / ATR fixtures, dashboard row shape.

## Attribution

Market and historical price data by [CoinGecko](https://www.coingecko.com).
Data is attributed in the CLI output footer and in this README.

**Not financial advice.** TailRisk Desk is a risk-education and
position-sizing calculator. Backtests describe the past, ignore slippage
beyond the configured fee, and do not predict future returns. Trading
long-tail tokens can lose your entire position.
