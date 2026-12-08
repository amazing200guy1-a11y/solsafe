# SolSafe

> **Before you buy or pay on Solana — plain-English token safety & local-currency Solana Pay in one simple screen.**

- **Live Deployment:** https://solsafe-oi9b.onrender.com
- **Source Code:** https://github.com/amazing200guy1-a11y/solsafe
- **Hackathon Track:** `Consumer Apps` (Long Tail Solana Hackathon — CoinGecko API + Superteam)

### 10-Second Summary (Plain English + Verified Math)
- **The Everyday Problem:** Beginners get sent Solana token links every day and only want two answers: *"Is this token safe?"* and *"How much is $50 or ₦50,000 in this token?"* Existing tools dump intimidating developer jargon.
- **How SolSafe Fixes It:** **SolSafe** hides a **compiled C++17 safety kernel** behind **one beginner-friendly screen** showing a `SAFE` / `CAUTION` / `RISKY` safety gauge (`0–100`), **3 plain-English Yes/No answers**, live **local-currency conversion (`USD`, `NGN`, `EUR`, `GBP`, `CAD`)**, and a **scannable Solana Pay QR code**.

## Try It in Two Minutes

| Step | What to do | What you should see |
| :--- | :--- | :--- |
| **1** | Open https://solsafe-oi9b.onrender.com | Clean single-screen safety checker + live `USD / NGN / EUR / GBP / CAD` fiat ticker |
| **2** | Check a token & enter a local budget (e.g. `₦50,000 NGN` or `$50 USD`) | `0–100` Safety Gauge (`SAFE` / `CAUTION` / `RISKY`) + 3 plain-English Yes/No checks |
| **3** | Inspect **Solana Pay QR** | Live scannable `solana:` URI sized dynamically to your local-currency budget |

## What Is Verified vs. Current Boundary

| What is live and verified | Where the boundary is |
| :--- | :--- |
| Live CoinGecko token security metadata (mint/freeze authority, top-10 concentration, pool depth) & live fiat rates | SolSafe is **read-only & non-custodial** — it scores risk and builds the `solana:` QR URI, leaving actual swap/payment signing to Phantom/Solflare |
| Compiled **C++17 (`g++ -O3`)** consumer safety score (`score_consumer_safety`) | Checks rely on live CoinGecko pool/info endpoints; newly created tokens without CoinGecko indexing cannot be scored |
| Local verification suite: `python -m pytest` (**3 passed**) & live `/api/health` (**200 OK**) | Fiat FX and pool depth checks require active CoinGecko API connectivity |

---

## System Architecture

```mermaid
flowchart LR
    A["User Enters Token + Local Budget\n($50 USD / ₦50,000 NGN)"] --> B["CoinGecko Analyst API\n(Security Info + Pools + Fiat Rates)"]
    B --> C["C++17 Safety Scoring Kernel\n(g++ -O3 score_consumer_safety)"]
    C --> D["Plain-English Verdict Gauge\n(SAFE / CAUTION / RISKY + 3 Q&As)"]
    B --> E["Local Currency -> Solana Pay QR\n(Phantom / Solflare Ready)"]
```

---

## Mathematical Verification Under the Hood (`cpp_safety/safety_score.cpp`)

1. **Consumer Exitability Cost** *(round-trip slippage for the user's fiat-equivalent trade size $Q$)*:
   $$\text{Exit Cost \%} = \min\!\left(99,\; 2 \times \frac{Q}{\max(1,\; 0.5 R) + Q} \times 100\right)$$
2. **24h Sell-Flow Pressure**:
   $$\text{Sell Pressure \%} = \frac{\text{Sells}_{24\text{h}}}{\text{Buys}_{24\text{h}} + \text{Sells}_{24\text{h}}} \times 100\%$$
3. **Deterministic Consumer Safety Score ($0 \to 100$)**:
   $$\text{Score} = \text{clamp}\!\left(100 - P_{\text{depth}} - P_{\text{exit}} - P_{\text{whale}} - P_{\text{mint/freeze}} - P_{\text{sell}},\; 0,\; 100\right)$$

---

## How Coingecko API is used

- `GET /onchain/networks/solana/tokens/{mint}/info` — reads mint authority, freeze authority, and top-10 holder concentration.
- `GET /onchain/networks/solana/tokens/{mint}/pools` — verifies real Solana pool liquidity and 24h buy/sell pressure.
- `GET /simple/price?ids=usd-coin&vs_currencies=usd,ngn,eur,gbp,cad` — powers the live fiat ticker and currency conversion.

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
