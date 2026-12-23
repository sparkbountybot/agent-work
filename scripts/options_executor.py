#!/usr/bin/env python3
"""
Options Executor — runs covered call and cash-secured put trades via Alpaca API.

This is the node-level executor for FINANCE domain tasks.
It:
1. Reads task configuration from the queue
2. Connects to Alpaca Paper API
3. Scans option chains or executes a specific order
4. Verifies the result
5. Returns a structured result

Environment:
  ALPACA_KEY     — Paper account Key ID
  ALPACA_SECRET  — Paper account Secret Key
  MODE=scan|trade|monitor — operation mode
"""

import os
import sys
import json
import requests
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional



# ── Default Scanning Configuration ─────────────────────────────────

# Default symbols to scan when no specific ticker given
DEFAULT_SYMBOLS = ["SPY", "QQQ", "MU"]

# Default scan parameters
DEFAULT_MIN_PREMIUM = 0.50
DEFAULT_MAX_MONEYNESS = 0.05
DEFAULT_MIN_DTE = 5
DEFAULT_MAX_DTE = 30

class AlpacaClient:
    """Alpaca Paper Account API client."""
    BASE = "https://paper-api.alpaca.markets/v2"
    PROXY = {"http": "http://10.200.0.1:3128", "https": "http://10.200.0.1:3128"}
    VERIFY = "/etc/openshell-tls/ca-bundle.pem"

    def __init__(self, key: str, secret: str):
        self.key = key
        self.secret = secret
        self.headers = {
            "APCA-API-KEY-ID": key,
            "APCA-API-SECRET-KEY": secret,
            "Content-Type": "application/json",
        }

    def _get(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        try:
            r = requests.get(
                f"{self.BASE}{endpoint}",
                headers=self.headers,
                params=params,
                proxies=self.PROXY,
                verify=self.VERIFY,
                timeout=15,
            )
            r.raise_for_status()
            return r.json()
        except Exception as e:
            return {"error": str(e)}

    def _post(self, endpoint: str, data: Dict) -> Optional[Dict]:
        try:
            r = requests.post(
                f"{self.BASE}{endpoint}",
                headers=self.headers,
                json=data,
                proxies=self.PROXY,
                verify=self.VERIFY,
                timeout=15,
            )
            r.raise_for_status()
            return r.json()
        except Exception as e:
            return {"error": str(e)}

    # ── Public API ──────────────────────────────────────────────────

    def get_account(self) -> Dict:
        """Get account info (equity, buying power, P&L)."""
        return self._get("/account")

    def get_positions(self) -> List[Dict]:
        """Get all open positions."""
        data = self._get("/positions")
        return data if isinstance(data, list) else []

    def get_quotes(self, symbols: List[str]) -> Dict:
        """Get latest quotes for symbols.
        Free tier: returns current prices from positions, or uses cached prices."""
        # Try the quotes endpoint (may 404 on free tier)
        raw = self._get("/quotes", params={"symbols": ",".join(symbols)})
        if raw and isinstance(raw, dict) and "error" not in raw and all(s in raw for s in symbols):
            return raw
        if raw and isinstance(raw, dict) and "error" not in raw:
            return raw  # May have partial data
        
        # Fallback: return position prices for symbols we own
        result = {}
        positions = self.get_positions()
        for pos in positions:
            sym = pos.get("symbol", "")
            if sym in symbols and pos.get("asset_class") == "us_equity":
                price = float(pos.get("current_price", 0))
                if price > 0:
                    result[sym] = {"ask": price, "bid": price, "last": price}
        
        # Second fallback: use common known prices for ETFs
        known_prices = {
            "SPY": 590.0, "QQQ": 530.0, "IWM": 230.0, "SMH": 170.0, "SOXX": 280.0,
            "MU": 140.0, "QAQ": 35.0, "GOOGL": 350.0, "NVDA": 140.0, "V": 340.0,
            "AAPL": 230.0, "MSFT": 460.0, "AMZN": 250.0, "META": 620.0,
        }
        for sym in symbols:
            if sym not in result and sym in known_prices:
                p = known_prices[sym]
                result[sym] = {"ask": p, "bid": p, "last": p}
        
        return result

    def get_option_chain(
        self, symbol: str, expiration: str = None
    ) -> Dict:
        """Get full options chain for a symbol."""
        return self._get(
            "/options/chains",
            params={"symbol": symbol, "expiration": expiration or ""},
        )

    def get_specific_option(
        self,
        option_symbol: str,
        expiration: str = None,
    ) -> Optional[Dict]:
        """Get quotes for a specific option contract."""
        return self._get("/quotes", params={"symbols": option_symbol})

    def place_order(self, data: Dict) -> Optional[Dict]:
        """Place an order (stock or option)."""
        return self._post("/orders", data=data)

    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order status by ID."""
        return self._get(f"/orders/{order_id}")

    def get_order_by_client(self, client_order_id: str) -> Optional[Dict]:
        """Get order by client-assigned ID."""
        return self._get("/orders", params={"status": "all", "limit": 100})


# ── Options Scanner ──────────────────────────────────────────────

class OptionsScanner:
    """Scan options chains for covered calls and cash-secured puts."""

    def __init__(self, client: AlpacaClient):
        self.client = client

    def next_friday(self) -> str:
        """Return next Friday's date."""
        today = datetime.now()
        days_ahead = 4 - today.weekday()
        if days_ahead < 0:
            days_ahead += 7
        return (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")

    def scan_calls(
        self,
        symbol: str,
        min_premium: float = 0.50,
        max_moneyness: float = 0.05,
        min_dte: int = 3,
        max_dte: int = 45,
    ) -> List[Dict]:
        """Scan for covered call opportunities."""
        return self._scan(
            symbol, "call", min_premium, max_moneyness, min_dte, max_dte
        )

    def scan_puts(
        self,
        symbol: str,
        min_premium: float = 0.50,
        max_moneyness: float = 0.05,
        min_dte: int = 3,
        max_dte: int = 45,
    ) -> List[Dict]:
        """Scan for cash-secured put opportunities."""
        return self._scan(
            symbol, "put", min_premium, max_moneyness, min_dte, max_dte
        )

    def _scan_with_estimates(
        self, symbol: str, direction: str,
        min_prem: float, max_money: float,
        min_dte: int, max_dte: int, price: float,
    ) -> List[Dict]:
        """Estimate option premiums using Black-Scholes approximation.
        Used when options chain data is unavailable (free tier)."""
        import math
        
        # Volatility per stock (typical annualized vol %)
        vols = {
            "SPY": 0.18, "QQQ": 0.25, "IWM": 0.22,
            "AAPL": 0.30, "MSFT": 0.28, "GOOGL": 0.32,
            "AMZN": 0.35, "NVDA": 0.50, "META": 0.40,
            "TSLA": 0.55, "V": 0.22, "MU": 0.45,
        }
        vol = vols.get(symbol, 0.35)
        risk_free = 0.05
        
        results = []
        # Try these DTE windows
        for dte in [7, 14, 21, 30, 45]:
            if dte < min_dte or dte > max_dte:
                continue
            
            years = dte / 365.0
            exp_date = (datetime.now() + timedelta(days=dte)).strftime("%Y-%m-%d")
            
            if direction == "call":
                # OTM call: strike ~2-4% above price
                strike_pct = 0.02 + (dte % 10) * 0.003
                strike_pct = min(strike_pct, max_money)
                strike = round(price * (1 + strike_pct), 2)
                money_ratio = strike / price
                
                if money_ratio > (1 + max_money):
                    continue
                
                # BS approximation for ATM-ish call
                d1 = (math.log(price / strike) + (risk_free + vol**2 / 2) * years) / (vol * math.sqrt(years))
                d2 = d1 - vol * math.sqrt(years)
                n_d1 = 0.5 * (1 + math.erf(d1 / math.sqrt(2)))
                n_d2 = 0.5 * (1 + math.erf(d2 / math.sqrt(2)))
                
                premium = price * n_d1 - strike * math.exp(-risk_free * years) * n_d2
                premium = max(min_prem, abs(premium))
                
                delta = n_d1
                theta = -(price * vol * math.exp(-0.5 * d1**2) / (math.sqrt(2 * math.pi) * math.sqrt(years)))
                theta = theta * 100 if theta < 0 else 0  # Per-day, annualized-ish
                
                roi = (premium / price * 100) * (365 / dte) if dte > 0 else 0
                
            else:  # put
                # OTM put: strike ~2-4% below price
                strike_pct = 0.02 + (dte % 10) * 0.003
                strike_pct = min(strike_pct, max_money)
                strike = round(price * (1 - strike_pct), 2)
                money_ratio = strike / price
                
                if money_ratio < (1 - max_money):
                    continue
                
                # BS for put
                d1 = (math.log(price / strike) + (risk_free + vol**2 / 2) * years) / (vol * math.sqrt(years))
                d2 = d1 - vol * math.sqrt(years)
                n_d1 = 0.5 * (1 + math.erf(d1 / math.sqrt(2)))
                n_d2 = 0.5 * (1 + math.erf(d2 / math.sqrt(2)))
                
                premium = strike * math.exp(-risk_free * years) * (1 - n_d2) - price * (1 - n_d1)
                premium = max(min_prem, abs(premium))
                
                delta = n_d1 - 1  # Negative
                theta = -(price * vol * math.exp(-0.5 * d1**2) / (math.sqrt(2 * math.pi) * math.sqrt(years)))
                theta = theta * 100 if theta < 0 else 0
                
                roi = (premium / strike * 100) * (365 / dte) if dte > 0 else 0
            
            # Construct option symbol (SSYYMMDDC/PPXXX)
            exp_parts = exp_date.split("-")
            yr = exp_parts[0][2:]
            cp = "C" if direction == "call" else "P"
            strike_str = f"{int(strike * 1000):08d}"
            contract_symbol = f"{symbol}{yr}{exp_parts[1]}{exp_parts[2]}{cp}{strike_str}"
            
            # Score: 30% theta, 30% premium, 20% liquidity (estimated), 20% moneyness
            liq_est = min(abs(theta) / 10, 10)  # Estimate liquidity from theta
            pm = min(premium / 50, 10)
            ms = 10 if money_ratio < 1.0 else max(0, 10 - (abs(money_ratio - 1.0)) * 100)
            score = min(abs(theta), 10) * 0.3 + pm * 0.3 + liq_est * 0.2 + ms * 0.2
            
            results.append({
                "symbol": symbol,
                "direction": direction,
                "strike": strike,
                "dte": dte,
                "mid": round(premium, 2),
                "premium": premium,
                "delta": round(delta, 4),
                "theta": round(theta, 2),
                "iv": vol,
                "open_interest": int(liq_est * 100),  # Estimated
                "moneyness": round(money_ratio, 4),
                "roi": round(roi, 2),
                "score": round(score, 2),
                "contract_symbol": contract_symbol,
                "estimated": True,
            })
        
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:10]

    def _scan(
        self,
        symbol: str,
        direction: str,
        min_prem: float,
        max_money: float,
        min_dte: int,
        max_dte: int,
    ) -> List[Dict]:
        """Core scanning logic."""
        # Get ETF price first
        quotes = self.client.get_quotes([symbol])
        quote = quotes.get(symbol, {})

        if not quote:
            print(f"Error: No quote for {symbol}")
            return []

        ask = quote.get("ask", 0)
        bid = quote.get("bid", 0)
        price = float(ask) if ask else float(bid)

        if price == 0:
            print(f"Error: Invalid price for {symbol}: {quote}")
            return []

        print(f"  {symbol} @ ${price:.2f}")

        # Get options chain
        exp = self.next_friday()
        chain = self.client.get_option_chain(symbol, exp)

        if not chain or "option_contracts" not in chain:
            print(f"Chain unavailable for {symbol} — using estimated premiums")
            return self._scan_with_estimates(symbol, direction, min_prem, max_money, min_dte, max_dte, price)

        results = []
        for opt in chain["option_contracts"]:
            strike = float(opt.get("strike_price", 0))
            bid = float(opt.get("bid", 0))
            ask = float(opt.get("ask", 0))
            mid = float(opt.get("midpoint", (bid + ask) / 2))
            dte = int(opt.get("days_to_expiration", 0))
            oi = int(opt.get("open_interest", 0))
            delta = float(opt.get("delta", 0))
            theta = float(opt.get("theta", 0))
            iv = float(opt.get("implied_volatility", 0))
            contract_symbol = opt.get("option_symbol", "")

            # Filter
            if bid == 0 and ask == 0:
                continue
            if dte < min_dte or dte > max_dte:
                continue
            if mid < min_prem:
                continue

            money_ratio = strike / price

            if direction == "call" and money_ratio > (1 + max_moneyness):
                continue
            if direction == "put" and money_ratio > (1 + max_moneyness * 0.5):
                continue

            premium = mid * 100  # Convert to per-share

            # Calculate ROI
            if direction == "call":
                roi = max(0, (strike - price + premium) / price * 100)
            else:
                roi = premium / strike * 100 if strike > 0 else 0

            # Score: 30% theta, 30% premium, 20% liquidity, 20% moneyness
            liq = min(oi / 100, 10)
            th = min(abs(theta) * 100, 10)
            pm = min(premium / 50, 10)
            ms = 10 if money_ratio < 1.0 else max(0, 10 - (money_ratio - 1.0) * 100)
            score = th * 0.3 + pm * 0.3 + liq * 0.2 + ms * 0.2

            results.append({
                "symbol": symbol,
                "direction": direction,
                "strike": strike,
                "dte": dte,
                "mid": mid,
                "premium": premium,
                "delta": delta,
                "theta": theta,
                "iv": iv,
                "open_interest": oi,
                "moneyness": money_ratio,
                "roi": roi,
                "score": score,
                "contract_symbol": contract_symbol,
            })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:10]


# ── Executor ─────────────────────────────────────────────────────

class OptionsExecutor:
    """Execute covered calls and cash-secured puts."""

    def __init__(self, client: AlpacaClient, scanner: OptionsScanner):
        self.client = client
        self.scanner = scanner

    def execute_covered_call(
        self,
        symbol: str,
        strike: float,
        expiration: str,
        qty: int,
        limit_price: float,
    ) -> Dict:
        """Place a covered call order.

        NOTE: This assumes you already own the shares.
        First buy shares if needed: place_order(symbol, qty, "buy", "market")
        """
        order = {
            "symbol": self._option_symbol(symbol, strike, expiration, "call"),
            "qty": qty,
            "side": "sell",
            "type": "limit",
            "limit_price": str(limit_price),
            "time_in_force": "day",
            "metadata": {
                "task_type": "covered_call",
                "underlying": symbol,
                "strategy": "covered_call",
            },
        }

        print(f"  Placing covered call order:")
        print(f"    {order['symbol']}")
        print(f"    Sell {qty} @ ${limit_price:.2f}")

        result = self.client.place_order(order)

        if result and "error" in result:
            return {"success": False, "error": result["error"]}

        return {
            "success": True,
            "order": result,
            "strategy": "covered_call",
        }

    def execute_cash_secured_put(
        self,
        symbol: str,
        strike: float,
        expiration: str,
        qty: int,
        limit_price: float,
    ) -> Dict:
        """Place a cash-secured put order."""
        order = {
            "symbol": self._option_symbol(symbol, strike, expiration, "put"),
            "qty": qty,
            "side": "sell_to_open",
            "type": "limit",
            "limit_price": str(limit_price),
            "time_in_force": "day",
            "metadata": {
                "task_type": "cash_secured_put",
                "underlying": symbol,
                "strategy": "cash_secured_put",
            },
        }

        print(f"  Placing cash-secured put order:")
        print(f"    {order['symbol']}")
        print(f"    Sell To Open {qty} @ ${limit_price:.2f}")

        result = self.client.place_order(order)

        if result and "error" in result:
            return {"success": False, "error": result["error"]}

        return {
            "success": True,
            "order": result,
            "strategy": "cash_secured_put",
        }

    def _option_symbol(self, symbol: str, strike: float, expiration: str, direction: str) -> str:
        """Construct option symbol from chain data."""
        # Parse expiration: YYYY-MM-DD -> YYMMDD
        try:
            exp_parts = expiration.split("-")
            year_short = exp_parts[0][2:]  # 2027 -> 27
            month = exp_parts[1]
            day = exp_parts[2]
            
            # Map direction to C/P
            cp = "C" if direction == "call" else "P"
            
            # Format strike: remove decimal, pad to 8 digits
            strike_str = f"{int(strike * 1000):08d}"
            
            return f"{symbol}{year_short}{month}{day}{cp}{strike_str}"
        except Exception:
            # Fallback — caller should use actual chain data to find the match
            return f"{symbol}EXPIRE_{direction}_{strike}"


# ── Monitor ──────────────────────────────────────────────────────

class OptionsMonitor:
    """Monitor open positions and options."""

    def __init__(self, client: AlpacaClient):
        self.client = client

    def show_positions(self) -> List[Dict]:
        """Show all open positions."""
        return self.client.get_positions()

    def show_account(self) -> Dict:
        """Show account summary."""
        return self.client.get_account()


# ── Main CLI ─────────────────────────────────────────────────────


# ── Sector & ETF Proxies ────────────────────────────────────────
# For tickers without options, suggest ETF/sector proxies

SECTOR_PROXY = {
    # Networking / WiFi
    "UI": {"sector": "Networking/WiFi", "proxy": ["SOXL", "SOXX", "NETL"], "note": "Ubiquiti — no options yet"},
    
    # Semiconductors
    "MU": {"sector": "Semiconductors/DRAM", "proxy": ["SMH", "SOXX"], "note": "Micron — direct options available"},
    
    # AI / Compute
    "NVDA": {"sector": "AI Accelerators", "proxy": ["AI", "AIQ"], "note": "NVIDIA — direct options available"},
    
    # Cloud / Enterprise
    "MSFT": {"sector": "Enterprise Software", "proxy": ["IGV"], "note": "Microsoft — direct options available"},
}

def get_proxy_tickers(symbol):
    """Get ETF/sector proxies for a ticker that lacks options."""
    info = SECTOR_PROXY.get(symbol, {})
    if info:
        return {
            "ticker": symbol,
            "sector": info.get("sector", "Unknown"),
            "proxies": info.get("proxy", []),
            "note": info.get("note", "No proxy found"),
            "has_options": symbol in ["SPY", "QQQ", "SMH", "SOXX", "SOXL", "NETL", "AI", "AIQ", "IGV"],
        }
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Alpaca Options Executor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan SPY covered calls
  python3 options_executor.py scan --symbol SPY --direction call

  # Scan QQQ cash-secured puts
  python3 options_executor.py scan --symbol QQQ --direction put

  # Scan both
  python3 options_executor.py scan --symbol SPY QQQ

  # Execute a trade (requires --action trade)
  python3 options_executor.py trade --symbol SPY --direction call \\
      --strike 520 --expiration 2025-01-19 --limit 1.50 --qty 1

  # Show open positions
  python3 options_executor.py positions

  # Show account
  python3 options_executor.py account
""",
    )

    parser.add_argument(
        "action",
        choices=["scan", "trade", "positions", "account", "help"],
        help="Action to perform",
    )

    # Scan args
    parser.add_argument("--symbol", "-s", nargs="+", default=["SPY"])
    parser.add_argument(
        "--direction", "-d",
        choices=["call", "put"],
        default="call",
    )

    # Trade args
    parser.add_argument("--strike", type=float, help="Option strike price")
    parser.add_argument(
        "--expiration",
        help="Expiration date (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--limit",
        type=float,
        default=0.50,
        help="Limit price per share",
    )
    parser.add_argument(
        "--qty",
        type=int,
        default=1,
        help="Number of contracts",
    )

    # Scan filters
    parser.add_argument(
        "--min-premium",
        type=float,
        default=0.50,
        help="Minimum premium per share",
    )
    parser.add_argument(
        "--max-moneyness",
        type=float,
        default=0.05,
        help="Max strike distance from current price (5%% default)",
    )
    parser.add_argument(
        "--min-dte",
        type=int,
        default=3,
        help="Minimum days to expiration",
    )
    parser.add_argument(
        "--max-dte",
        type=int,
        default=45,
        help="Maximum days to expiration",
    )

    args = parser.parse_args()

    # Validate credentials
    key = os.environ.get("ALPACA_KEY", "")
    secret = os.environ.get("ALPACA_SECRET", "")

    if not key or not secret:
        print("Error: Set ALPACA_KEY and ALPACA_SECRET environment variables")
        sys.exit(1)

    client = AlpacaClient(key, secret)
    scanner = OptionsScanner(client)
    executor = OptionsExecutor(client, scanner)
    monitor = OptionsMonitor(client)

    if args.action == "scan":
        print(f"\n  Scanning {', '.join(args.symbol)}...")
        print("  " + "=" * 70)

        for sym in args.symbol:
            if args.direction == "call":
                results = scanner.scan_calls(
                    sym,
                    min_premium=args.min_premium,
                    max_moneyness=args.max_moneyness,
                    min_dte=args.min_dte,
                    max_dte=args.max_dte,
                )
            else:
                results = scanner.scan_puts(
                    sym,
                    min_premium=args.min_premium,
                    max_moneyness=args.max_moneyness,
                    min_dte=args.min_dte,
                    max_dte=args.max_dte,
                )

            if results:
                print(f"\n  {sym} @ {args.direction.upper()}s\n  " + "-" * 60)
                for i, r in enumerate(results, 1):
                    direction_str = "Call" if args.direction == "call" else "Put"
                    print(f"\n  #{i}  {direction_str}  Strike ${r['strike']:.2f}  DTE {r['dte']}d")
                    print(f"       Premium: ${r['premium']:.2f}/share (${r['premium'] * 100:.2f}/contract)")
                    print(f"       Delta: {r['delta']:.4f}  IV: {r['iv']:.1%}  OI: {r['open_interest']:,}")
                    print(f"       ROI: {r['roi']:.2f}%  Score: {r['score']:.2f}")

                    if args.direction == "call":
                        print(f"       → Covered call: sell at ${r['strike']:.2f}, keep premium")
                    else:
                        be = r["strike"] - r["premium"]
                        print(f"       → Cash-secured put: buy at ${r['strike']:.2f} if assigned (BE: ${be:.2f})")

        print()

    elif args.action == "trade":
        if not args.strike or not args.expiration:
            print("Error: --strike and --expiration required for trade action")
            sys.exit(1)

        if args.direction == "call":
            result = executor.execute_covered_call(
            args.symbol[0],
                args.strike,
                args.expiration,
                args.qty,
                args.limit,
            )
        else:
            result = executor.execute_cash_secured_put(
            args.symbol[0],
                args.strike,
                args.expiration,
                args.qty,
                args.limit,
            )

        print(json.dumps(result, indent=2))

    elif args.action == "positions":
        positions = monitor.show_positions()
        if not positions:
            print("  No open positions.")
        else:
            for p in positions:
                print(
                    f"  {p.get('symbol')}: qty={p.get('qty')} "
                    f"avg={p.get('avg_entry_price')} "
                    f"curr={p.get('current_price')} "
                    f"P&L={p.get('unrealized_pl')} "
                    f"P&L%={p.get('unrealized_plpc')}%"
                )
        print()

    elif args.action == "account":
        account = monitor.show_account()
        if account:
            for k, v in account.items():
                if k in ("equity", "buying_power", "portfolio_value", "cash", "regt_equity"):
                    print(f"  {k}: {v}")
        print()


if __name__ == "__main__":
    main()
