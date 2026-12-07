# SolSafe

> **Before you buy or pay on Solana — plain-English token safety & local-currency Solana Pay in one simple screen.**

- **Hackathon Track:** `Consumer Apps` (Long Tail Solana Hackathon — CoinGecko API + Superteam)

### 10-Second Judge Summary
- **The Problem:** Beginners want to know two simple things before buying or paying with a Solana token: *"Is this token safe?"* and *"How much is ₦50,000 or $50 in this token?"* Existing tools dump intimidating charts and DeFi jargon.
- **The Solution:** **SolSafe** hides a **compiled C++17 safety engine** (`score_consumer_safety`) behind **one clean screen** that gives a `SAFE` / `CAUTION` / `RISKY` verdict, **3 plain-English Yes/No answers**, live **local-currency conversion (`USD`, `NGN`, `EUR`, `GBP`, `CAD`)**, and a **scannable Solana Pay QR code**.

---

## How Coingecko API is used

- `GET /onchain/networks/solana/tokens/{mint}/info` — reads mint authority, freeze authority, and top-10 holder concentration.
- `GET /onchain/networks/solana/tokens/{mint}/pools` — verifies real Solana pool liquidity and 24h buy/sell pressure.
- `GET /simple/price?ids=usd-coin&vs_currencies=usd,ngn,eur,gbp,cad` — provides live fiat conversion rates.

## How Solana is used

- Connects **Phantom / Solflare** in the browser and generates a live, scannable **`solana:` Solana Pay QR code** sized to the user's local-currency budget.

---

## Screenshots

### 1. Consumer Safety Verdict & Local-Currency Solana Pay QR
![SolSafe Consumer Safety and Solana Pay](assets/screen1-jup-usd.png)

---

## Setup (`.env.example`)

```bash
cp .env.example .env   # add COINGECKO_API_KEY
pip install -r requirements.txt
pytest -v
uvicorn backend.main:app --reload
```

> *Built originally during the Long Tail Solana Hackathon (`Consumer Apps` track). Data powered by CoinGecko API.*
