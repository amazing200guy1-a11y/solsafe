"""SolSafe FastAPI Backend: Plain-English Consumer Token Safety & Local-Currency Solana Pay."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.coingecko_client import fetch_fiat_rates, fetch_token_consumer_profile
from backend.safety_bridge import evaluate_consumer_safety

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_HTML = ROOT_DIR / "frontend" / "index.html"

app = FastAPI(
    title="SolSafe API",
    description="Plain-English Solana Token Safety Check & Local-Currency Solana Pay Companion",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
async def serve_home() -> FileResponse:
    return FileResponse(FRONTEND_HTML)


@app.get("/api/health")
async def health() -> dict[str, object]:
    return {
        "status": "ok",
        "service": "solsafe",
        "track": "Consumer Apps",
        "data_provider": "CoinGecko Analyst API",
    }


@app.get("/api/fiat-rates")
async def fiat_rates() -> dict[str, object]:
    rates = await fetch_fiat_rates()
    return {"base": "USD", "rates": rates}


@app.get("/api/check")
async def check_token(
    token_mint: str = Query(..., min_length=32),
    fiat_amount: float = Query(50.0, gt=0, le=10_000_000),
    fiat_currency: str = Query("USD", pattern="^(USD|NGN|EUR|GBP|CAD)$"),
) -> dict[str, object]:
    try:
        profile = await fetch_token_consumer_profile(token_mint)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"CoinGecko lookup failed: {exc}") from exc

    if profile["price_usd"] <= 0:
        raise HTTPException(status_code=404, detail="No active Solana pricing found for this token.")

    rates = profile["fiat_rates"]
    fx = float(rates.get(fiat_currency.lower(), 1.0))
    usd_equivalent = fiat_amount / max(1e-6, fx)
    token_amount = usd_equivalent / profile["price_usd"]

    scored = evaluate_consumer_safety(
        {
            **profile,
            "trade_usd": usd_equivalent,
        }
    )

    cashout_answer = (
        f"Yes — smooth exit (~{scored['exit_cost_pct']}% cost for ${usd_equivalent:,.2f})"
        if scored["exit_cost_pct"] <= 1.5
        else f"Caution — higher exit cost (~{scored['exit_cost_pct']}%)"
    )
    whale_answer = (
        f"Healthy — top 10 wallets hold {profile['top10_holder_pct']}%"
        if not scored["whale_risk"]
        else f"Concentrated — top 10 wallets hold {profile['top10_holder_pct']}%"
    )
    if profile["mintable"] or profile["freezable"]:
        authority_answer = "Caution — creator still holds mint or freeze authority"
    else:
        authority_answer = "Safe — mint and freeze authorities are disabled"

    solana_pay_uri = (
        f"solana:{profile['token_mint']}?amount={token_amount:.6f}"
        f"&label={quote('SolSafe Consumer Check')}"
    )

    return {
        "token": {
            "mint": profile["token_mint"],
            "symbol": profile["symbol"],
            "name": profile["name"],
            "price_usd": profile["price_usd"],
            "reserve_usd": profile["reserve_usd"],
        },
        "safety_score": scored["safety_score"],
        "verdict": scored["verdict"],
        "engine": scored["engine"],
        "elapsed_us": scored["elapsed_us"],
        "plain_answers": [
            {"question": "Can I cash out easily?", "answer": cashout_answer},
            {"question": "Do whales control too much?", "answer": whale_answer},
            {"question": "Can creators print or freeze tokens?", "answer": authority_answer},
        ],
        "payment": {
            "fiat_amount": fiat_amount,
            "fiat_currency": fiat_currency,
            "usd_equivalent": round(usd_equivalent, 2),
            "token_amount": round(token_amount, 6),
            "solana_pay_uri": solana_pay_uri,
        },
    }
