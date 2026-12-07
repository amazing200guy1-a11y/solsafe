"""ctypes bridge to compiled C++17 consumer safety_score library with Python fallback."""

from __future__ import annotations

import ctypes
import os
import time
from pathlib import Path
from typing import Any

CPP_DIR = Path(__file__).resolve().parent.parent / "cpp_safety"
LIB_NAME = "safety_score.dll" if os.name == "nt" else "libsafety_score.so"
LIB_PATH = CPP_DIR / LIB_NAME

VERDICT_MAP = {0: "SAFE", 1: "CAUTION", 2: "RISKY"}


class SafetyInputC(ctypes.Structure):
    _fields_ = [
        ("reserve_usd", ctypes.c_double),
        ("volume_24h_usd", ctypes.c_double),
        ("buys_24h", ctypes.c_double),
        ("sells_24h", ctypes.c_double),
        ("top10_holder_pct", ctypes.c_double),
        ("trade_usd", ctypes.c_double),
        ("mintable", ctypes.c_int32),
        ("freezable", ctypes.c_int32),
    ]


class SafetyVerdictC(ctypes.Structure):
    _fields_ = [
        ("safety_score", ctypes.c_int32),
        ("verdict_code", ctypes.c_int32),
        ("exit_cost_pct", ctypes.c_double),
        ("sell_pressure_pct", ctypes.c_double),
        ("whale_risk", ctypes.c_int32),
    ]


def _load_lib():
    if LIB_PATH.exists():
        lib = ctypes.CDLL(str(LIB_PATH))
        lib.score_consumer_safety.argtypes = [
            ctypes.POINTER(SafetyInputC),
            ctypes.POINTER(SafetyVerdictC),
            ctypes.c_int32,
        ]
        lib.score_consumer_safety.restype = ctypes.c_double
        return lib
    return None


_CPP_LIB = _load_lib()


def _python_score(inp: dict[str, Any]) -> dict[str, Any]:
    reserve = max(0.0, float(inp.get("reserve_usd", 0.0)))
    trade = max(1.0, float(inp.get("trade_usd", 100.0)))
    buys = max(0.0, float(inp.get("buys_24h", 0.0)))
    sells = max(0.0, float(inp.get("sells_24h", 0.0)))
    top10 = max(0.0, min(100.0, float(inp.get("top10_holder_pct", 25.0))))
    mintable = 1 if inp.get("mintable") else 0
    freezable = 1 if inp.get("freezable") else 0

    half_depth = max(1.0, reserve * 0.5)
    slip_pct = (trade / (half_depth + trade)) * 100.0
    exit_cost = round(min(99.0, slip_pct * 2.0), 2)
    sell_pct = round((sells / (buys + sells) * 100.0) if (buys + sells) > 0 else 50.0, 1)

    score = 100
    if reserve < 10000.0:
        score -= 45
    elif reserve < 50000.0:
        score -= 18

    if exit_cost > 5.0:
        score -= 30
    elif exit_cost > 1.5:
        score -= 10

    whale = 1 if top10 > 50.0 else 0
    if top10 > 65.0:
        score -= 25
    elif top10 > 45.0:
        score -= 10

    if mintable:
        score -= 20
    if freezable:
        score -= 15
    if sell_pct > 70.0:
        score -= 10

    score = max(0, min(100, score))
    verdict = 0
    if score < 50 or reserve < 5000.0:
        verdict = 2
    elif score < 75 or mintable or whale:
        verdict = 1

    return {
        "safety_score": score,
        "verdict": VERDICT_MAP[verdict],
        "exit_cost_pct": exit_cost,
        "sell_pressure_pct": sell_pct,
        "whale_risk": bool(whale),
    }


def evaluate_consumer_safety(inp: dict[str, Any]) -> dict[str, Any]:
    """Score a token's consumer safety in C++17 (or Python fallback)."""
    if _CPP_LIB is not None:
        arr_in = (SafetyInputC * 1)(
            SafetyInputC(
                reserve_usd=float(inp.get("reserve_usd", 0.0)),
                volume_24h_usd=float(inp.get("volume_24h_usd", 0.0)),
                buys_24h=float(inp.get("buys_24h", 0.0)),
                sells_24h=float(inp.get("sells_24h", 0.0)),
                top10_holder_pct=float(inp.get("top10_holder_pct", 25.0)),
                trade_usd=float(inp.get("trade_usd", 100.0)),
                mintable=1 if inp.get("mintable") else 0,
                freezable=1 if inp.get("freezable") else 0,
            )
        )
        arr_out = (SafetyVerdictC * 1)()
        elapsed_us = float(_CPP_LIB.score_consumer_safety(arr_in, arr_out, 1))
        out = arr_out[0]
        res = {
            "safety_score": int(out.safety_score),
            "verdict": VERDICT_MAP.get(int(out.verdict_code), "CAUTION"),
            "exit_cost_pct": float(out.exit_cost_pct),
            "sell_pressure_pct": float(out.sell_pressure_pct),
            "whale_risk": bool(out.whale_risk),
            "engine": "cpp17_native",
            "elapsed_us": round(elapsed_us, 2),
        }
    else:
        t0 = time.perf_counter()
        res = _python_score(inp)
        elapsed_us = (time.perf_counter() - t0) * 1_000_000.0
        res["engine"] = "python_fallback"
        res["elapsed_us"] = round(elapsed_us, 2)
    return res
