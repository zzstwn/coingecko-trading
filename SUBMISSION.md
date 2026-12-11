# Superteam submission — Long Tail: Trading & Financial Markets with CoinGecko Data

Deadline: 15 Dec 2026 23:59 UTC. Do NOT submit the LongTail Sentinel
(AI Agents track) project here — this is a different project.

## Project title
TailRisk Desk — Position Sizing, Volatility Dashboard & Backtester for Solana Tokens

## One-liner / short description
Risk-first trading tool for Solana long-tail tokens: CoinGecko-powered
volatility/liquidity dashboard, ATR-based position-sizing calculator with
leverage and exit-liquidity warnings, and a no-lookahead SMA backtester
vs buy-and-hold.

## Full description (copy-paste)
Retail traders on Solana's long tail rarely die from a bad idea — they die
from bad sizing: a 5%-risk trade on a 110%-volatility token, a stop inside
the noise, a position bigger than the exit liquidity.

TailRisk Desk turns CoinGecko market + historical data into three answers
before you trade:

1. How violent is this token? A Solana risk dashboard (SOL, BONK, WIF, JUP,
   RAY, PYTH by default, any CoinGecko-listed Solana token by ID) showing
   annualized realized volatility, 90-day max drawdown, ATR%, volume/market-cap
   liquidity, and the maximum notional your risk budget allows per token.
   Live example (2026-12-11): SOL $57.91 at 70% annualized vol → max $1,220
   notional at 1% risk on a $10,000 account; JUP at 109% vol → only $913.

2. How big can I go? A fixed-fractional position-sizing calculator with
   live entry price and ATR-based stops (entry − 2×ATR14), exact dollar
   risk, implied-leverage detection, a >2%-risk streak warning, and an
   exit-liquidity warning when the position exceeds 1% of 24h volume.

3. Would this rule have survived? A no-lookahead SMA-crossover backtester
   on CoinGecko daily closes with per-trade fees, reporting return vs
   buy-and-hold, max drawdown, annualized Sharpe, trades and win rate.
   Live 365-day SOL run: +0.36% strategy vs −57.36% buy-and-hold; BONK:
   −43.14% vs −82.21%. The point is not alpha — a rules-based exit avoided
   most of a long-tail collapse. Past performance does not predict future
   returns.

Python standard library only, zero dependencies, works keyless on
CoinGecko's free API (optional COINGECKO_API_KEY for higher limits),
--json output for trading/alert bots, 7 unit tests included.

Not financial advice — risk education only.

## How CoinGecko API is used (copy-paste)
CoinGecko data is the core of the product — every number is derived from it:
- GET /api/v3/coins/markets (price, market cap, 24h volume, 24h/7d/30d %
  changes) drives the dashboard, the volume/mcap liquidity check, and the
  live entry price + exit-liquidity warning in the sizing calculator.
- GET /api/v3/coins/{id}/market_chart (daily historical prices) powers
  realized volatility, ATR, max drawdown, and the entire backtester.
- Optional x-cg-demo-api-key header from COINGECKO_API_KEY (.env.example);
  keyless free-tier access works without it. No real key is in the repo.

## How Solana is used (copy-paste)
Built for Solana-ecosystem trading: default watchlist SOL, BONK, WIF, JUP,
RAY, PYTH; any Solana token listed on CoinGecko works by ID. It targets
Solana long-tail failure modes — 100%+ annualized volatility, −50%+
drawdowns inside 90 days, thin volume/mcap exits — and converts them into
a concrete maximum position size per token. --json output plugs into
Solana trading/alert bots. Roadmap: Jupiter quote-based exit slippage,
Solana RPC holder-concentration flags, portfolio heat.

## Links
- GitHub repo: https://github.com/zzstwn/coingecko-trading
- Demo video: <upload tailrisk-desk-demo.mp4 to YouTube/Loom, paste link>
- Screenshots: in repo under screenshots/ (also upload if the form allows)

## Checklist (user)
1. Upload demo video (≤3 min) to YouTube (unlisted ok) or Loom.
2. Open listing, submit with fields above before 15 Dec 2026 23:59 UTC.
3. If win: KYC/payment form may be required; payout USDC to Solana wallet.
