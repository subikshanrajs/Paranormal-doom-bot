import aiohttp
import asyncio
from datetime import datetime
from typing import Optional

BSCSCAN_BASE = "https://api.etherscan.io/v2/api"
BSC_CHAIN_ID = 56  # BNB Smart Chain

# Known risky contract patterns (method IDs / signatures)
KNOWN_HONEYPOT_SIGNALS = {
    "0xa9059cbb",  # transfer
    "0x23b872dd",  # transferFrom
}

class ChainScanner:
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def get_wallet_data(self, address: str) -> dict:
        async with aiohttp.ClientSession() as session:
            balance, txns, tokens = await asyncio.gather(
                self._get_balance(session, address),
                self._get_transactions(session, address),
                self._get_token_transfers(session, address),
                return_exceptions=True
            )

            # Gracefully handle partial failures
            if isinstance(balance, Exception): balance = 0.0
            if isinstance(txns, Exception): txns = []
            if isinstance(tokens, Exception): tokens = []

            wallet_age = self._calc_wallet_age(txns)
            risk_signals = self._detect_risk_signals(txns, tokens, balance)
            behavioral_pattern = self._classify_behavior(txns, tokens)

            return {
                "address": address,
                "balance_bnb": balance,
                "transactions": txns,
                "token_transfers": tokens,
                "wallet_age_days": wallet_age,
                "risk_signals": risk_signals,
                "behavioral_pattern": behavioral_pattern,
                "txn_count": len(txns),
                "unique_tokens": len(set(t.get("contractAddress", "") for t in tokens)),
            }

    async def _get_balance(self, session: aiohttp.ClientSession, address: str) -> float:
        params = {
            "chainid": BSC_CHAIN_ID, "module": "account", "action": "balance",
            "address": address, "tag": "latest",
            "apikey": self.api_key,
        }
        async with session.get(BSCSCAN_BASE, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
            data = await r.json()
            if data.get("status") == "1":
                return int(data["result"]) / 1e18
            return 0.0

    async def _get_transactions(self, session: aiohttp.ClientSession, address: str) -> list:
        params = {
            "chainid": BSC_CHAIN_ID, "module": "account", "action": "txlist",
            "address": address, "startblock": 0,
            "endblock": 99999999, "sort": "desc",
            "page": 1, "offset": 50,
            "apikey": self.api_key,
        }
        async with session.get(BSCSCAN_BASE, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
            data = await r.json()
            return data["result"] if data.get("status") == "1" else []

    async def _get_token_transfers(self, session: aiohttp.ClientSession, address: str) -> list:
        params = {
            "chainid": BSC_CHAIN_ID, "module": "account", "action": "tokentx",
            "address": address, "startblock": 0,
            "endblock": 99999999, "sort": "desc",
            "page": 1, "offset": 50,
            "apikey": self.api_key,
        }
        async with session.get(BSCSCAN_BASE, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
            data = await r.json()
            return data["result"] if data.get("status") == "1" else []

    def _calc_wallet_age(self, txns: list) -> float:
        if not txns:
            return 0.0
        oldest_ts = min(int(tx["timeStamp"]) for tx in txns)
        return (datetime.now().timestamp() - oldest_ts) / 86400

    def _detect_risk_signals(self, txns: list, tokens: list, balance: float) -> list:
        signals = []

        if not txns:
            return ["dormant soul — the ledger holds no memory of this address"]

        # Failed transactions
        failed = [tx for tx in txns if tx.get("isError") == "1"]
        if len(failed) >= 5:
            signals.append(f"{len(failed)} failed transactions — desperation bleeds into the chain")
        elif len(failed) >= 2:
            signals.append(f"{len(failed)} failed transactions — the chain has resisted this wallet")

        # Frantic activity (10 txns in under 1 hour)
        if len(txns) >= 10:
            ts_sorted = sorted([int(tx["timeStamp"]) for tx in txns[:10]], reverse=True)
            span = ts_sorted[0] - ts_sorted[-1]
            if span < 3600:
                signals.append("frantic burst of activity — something drove this wallet into a frenzy")

        # Token scattering
        unique_tokens = len(set(t.get("contractAddress", "") for t in tokens))
        if unique_tokens > 30:
            signals.append(f"touched {unique_tokens} tokens — scattered soul chasing phantoms")
        elif unique_tokens > 15:
            signals.append(f"{unique_tokens} different tokens — restless energy, searching for salvation")

        # Dust transactions (tiny values, typical of dust attacks)
        dust_txns = [tx for tx in txns if 0 < int(tx.get("value", 0)) < 1e14]
        if len(dust_txns) > 5:
            signals.append("dust has settled on this wallet — something has been tracking it")

        # Near-zero balance after activity
        if balance < 0.001 and len(txns) > 10:
            signals.append("bled nearly dry — the chain has taken almost everything")

        # Very new wallet
        age = self._calc_wallet_age(txns)
        if age < 7:
            signals.append("newly summoned — less than 7 days since first breath")
        elif age > 730:
            signals.append(f"ancient presence — {int(age)} days haunting the chain")

        # Very high outbound ratio
        outbound = [tx for tx in txns if tx.get("from", "").lower() == ""]
        # (simplified — just flag high volume)
        if len(txns) >= 40:
            signals.append(f"hyperactive — {len(txns)} transactions, restless beyond reason")

        return signals if signals else ["patterns are unclear — the chain whispers in a language older than code"]

    def _classify_behavior(self, txns: list, tokens: list) -> str:
        if not txns:
            return "ghost"
        age = self._calc_wallet_age(txns)
        if len(txns) > 40:
            return "degen"
        if age < 14 and len(txns) < 5:
            return "fresh_soul"
        if len(set(t.get("contractAddress", "") for t in tokens)) > 20:
            return "token_chaser"
        if len([tx for tx in txns if tx.get("isError") == "1"]) > 3:
            return "cursed"
        return "wanderer"