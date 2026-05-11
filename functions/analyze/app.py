import json
import logging
from datetime import datetime

logger = logging.getLogger()
logger.setLevel(logging.INFO)

WEIGHTS = {
    "technical": 0.30,
    "fundamental": 0.30,
    "sentiment": 0.20,
    "insider": 0.20,
}


def calc_composite(item):
    tech = item.get("technical_score", 50)
    fund = item.get("fundamental_score", 50)
    sent = item.get("sentiment_score", 50)
    ins = item.get("insider_score", 50)

    composite = round(
        tech * WEIGHTS["technical"]
        + fund * WEIGHTS["fundamental"]
        + sent * WEIGHTS["sentiment"]
        + ins * WEIGHTS["insider"],
        1,
    )

    if composite >= 70:
        signal = "BUY"
    elif composite <= 35:
        signal = "SELL"
    else:
        signal = "HOLD"

    return composite, signal


def check_value_opportunity(item):
    drop = item.get("drop_from_high", 0)
    pe = item.get("pe")
    sector_pe = item.get("sector_pe_avg", 20)
    rev_growth = item.get("revenue_growth")
    current_ratio = item.get("current_ratio")

    conditions = []

    if drop and drop < -15:
        conditions.append(f"Down {abs(drop):.0f}% from 52w high")

    if pe and sector_pe and pe < sector_pe:
        conditions.append(f"P/E {pe} < sector avg {sector_pe}")

    if rev_growth and rev_growth > 0:
        conditions.append(f"Revenue growing +{rev_growth*100:.0f}%")

    if current_ratio and current_ratio > 1.5:
        conditions.append(f"Strong balance (CR {current_ratio})")

    is_opportunity = len(conditions) >= 3 and item.get("fundamental_score", 50) >= 50

    return is_opportunity, conditions


def build_reasons(item):
    all_reasons = []
    all_reasons.extend(item.get("technical_reasons", []))
    all_reasons.extend(item.get("fundamental_reasons", []))
    all_reasons.extend(item.get("sentiment_reasons", []))
    all_reasons.extend(item.get("insider_reasons", []))
    return all_reasons[:6]


def handler(event, context):
    scores = event.get("scores", [])
    date = datetime.utcnow().strftime("%Y-%m-%d")
    results = []

    for item in scores:
        if "error" in item:
            results.append({"ticker": item.get("ticker", "unknown"), "error": item["error"]})
            continue

        composite, signal = calc_composite(item)
        is_value, value_reasons = check_value_opportunity(item)
        reasons = build_reasons(item)

        results.append({
            "ticker": item.get("ticker"),
            "composite_score": composite,
            "signal": signal,
            "value_opportunity": is_value,
            "value_reasons": value_reasons,
            "reasons": reasons,
            "technical_score": item.get("technical_score"),
            "fundamental_score": item.get("fundamental_score"),
            "sentiment_score": item.get("sentiment_score"),
            "insider_score": item.get("insider_score"),
            "price": item.get("price"),
            "change_pct": item.get("change_pct"),
            "sector": item.get("sector"),
            "market_cap": item.get("market_cap"),
            "pe": item.get("pe"),
            "sector_pe_avg": item.get("sector_pe_avg"),
            "revenue_growth": item.get("revenue_growth"),
            "current_ratio": item.get("current_ratio"),
            "drop_from_high": item.get("drop_from_high"),
            "date": date,
        })

    return {"signals": results, "count": len(results), "date": date}
