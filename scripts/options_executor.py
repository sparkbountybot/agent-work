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
        """Get latest quotes for symbols."""
        return self._get("/quotes", params={"symbols": ",".join(symbols)})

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
            print(f"Error: No chain data for {symbol}")
            return []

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
        """Construct option symbol (left as exercise for the API caller).

        In production, this would query the chain and find the exact match.
        For now, returns a placeholder format.
        """
        # Format: SYMBOLMMDDOPTIONSTRIKE where MMDD is expiration,
        # O/P for call/put, I/V for ITM/OTM, then digits for strike
        return f"{symbol}placeholder_{direction}_{strike}_{expiration}"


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
                    min_prem=args.min_premium,
                    max_moneyness=args.max_moneyness,
                    min_dte=args.min_dte,
                    max_dte=args.max_dte,
                )
            else:
                results = scanner.scan_puts(
                    sym,
                    min_prem=args.min_premium,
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
                args.symbol[0] if len(args.symbol) == 1 else args.symbol[0],
                args.strike,
                args.expiration,
                args.qty,
                args.limit,
            )
        else:
            result = executor.execute_cash_secured_put(
                args.symbol[0] if len(args.symbol) == 1 else args.symbol[0],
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
