"""CoinGecko Analyst API client for token security, liquidity & live fiat conversion."""

from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

COINGECKO_BASE = "https://pro-api.coingecko.com/api/v3"

FIAT_FALLBACK = {
    "usd": 1.0,
    "ngn": 1600.0,
    "eur": 0.92,
    "gbp": 0.79,
    "cad": 1.40,
}


def _headers() -> dict[str, str]:
    key = os.getenv("COINGECKO_API_KEY", "").strip()
    return {"x-cg-pro-api-key": key} if key else {}


async def fetch_fiat_rates() -> dict[str, float]:
    """Fetch live USD-to-fiat rates via CoinGecko /simple/price on usd-coin."""
    url = f"{COINGECKO_BASE}/simple/price"
    params = {"ids": "usd-coin", "vs_currencies": "usd,ngn,eur,gbp,cad"}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, headers=_headers(), params=params)
        if resp.status_code == 200:
            usdc = resp.json().get("usd-coin", {}) or {}
            return {
                cur: float(usdc.get(cur) or fallback)
                for cur, fallback in FIAT_FALLBACK.items()
            }
    except Exception:
        pass
    return dict(FIAT_FALLBACK)


async def fetch_token_consumer_profile(token_mint: str) -> dict[str, Any]:
    """Fetch token info (mint/freeze/holders) + top Solana pool + fiat rates."""
    mint = token_mint.strip()
    info_url = f"{COINGECKO_BASE}/onchain/networks/solana/tokens/{mint}/info"
    token_url = f"{COINGECKO_BASE}/onchain/networks/solana/tokens/{mint}"
    pools_url = f"{COINGECKO_BASE}/onchain/networks/solana/tokens/{mint}/pools"

    async with httpx.AsyncClient(timeout=12.0) as client:
        info_task = client.get(info_url, headers=_headers())
        tok_task = client.get(token_url, headers=_headers())
        pools_task = client.get(pools_url, headers=_headers())
        fiat_task = fetch_fiat_rates()
        info_resp, tok_resp, pools_resp, fiat_rates = await asyncio.gather(
            info_task, tok_task, pools_task, fiat_task
        )

    pools_resp.raise_for_status()
    raw_pools = pools_resp.json().get("data", []) or []
    best_pool = raw_pools[0] if raw_pools else {}
    p_attrs = best_pool.get("attributes", {}) or {}
    txns = (p_attrs.get("transactions", {}) or {}).get("h24", {}) or {}
    vol = p_attrs.get("volume_usd", {}) or {}

    tok_attrs = {}
    if tok_resp.status_code == 200:
        tok_attrs = tok_resp.json().get("data", {}).get("attributes", {}) or {}

    info_attrs = {}
    if info_resp.status_code == 200:
        info_attrs = info_resp.json().get("data", {}).get("attributes", {}) or {}

    holders = info_attrs.get("holders", {}) or {}
    dist = holders.get("distribution_percentage", {}) or {}
    top10_pct = float(dist.get("top_10") or 20.0)

    mint_auth = str(info_attrs.get("mint_authority") or "").lower()
    freeze_auth = str(info_attrs.get("freeze_authority") or "").lower()
    mintable = mint_auth not in ("", "none", "null", "no", "false")
    freezable = freeze_auth not in ("", "none", "null", "no", "false")

    price_usd = float(tok_attrs.get("price_usd") or p_attrs.get("base_token_price_usd") or 0.0)
    reserve_usd = sum(float((p.get("attributes", {}) or {}).get("reserve_in_usd") or 0.0) for p in raw_pools[:5])

    return {
        "token_mint": mint,
        "symbol": str(tok_attrs.get("symbol") or info_attrs.get("symbol") or "TOKEN").upper(),
        "name": str(tok_attrs.get("name") or info_attrs.get("name") or mint[:8]),
        "price_usd": price_usd,
        "reserve_usd": round(reserve_usd, 2),
        "volume_24h_usd": float(vol.get("h24") or 0.0),
        "buys_24h": int(txns.get("buys") or 0),
        "sells_24h": int(txns.get("sells") or 0),
        "top10_holder_pct": round(top10_pct, 1),
        "mintable": mintable,
        "freezable": freezable,
        "fiat_rates": fiat_rates,
    }
