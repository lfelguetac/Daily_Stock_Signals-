import boto3
import json
import os
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sns = boto3.client("sns")
SNS_TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]


def format_email(signals, date):
    buys = [s for s in signals if s.get("signal") == "BUY" and not s.get("value_opportunity")]
    sells = [s for s in signals if s.get("signal") == "SELL"]
    holds = [s for s in signals if s.get("signal") == "HOLD"]
    value_opps = [s for s in signals if s.get("value_opportunity")]

    buys.sort(key=lambda x: x.get("composite_score", 0), reverse=True)
    sells.sort(key=lambda x: x.get("composite_score", 0))
    value_opps.sort(key=lambda x: x.get("composite_score", 0), reverse=True)

    lines = [f"Daily Stock Signals - {date}", "=" * 40, ""]

    if value_opps:
        lines.append("VALUE OPPORTUNITIES:")
        for s in value_opps:
            ticker = s.get("ticker", "?")
            score = s.get("composite_score", 0)
            price = s.get("price", 0)
            reasons = "; ".join(s.get("value_reasons", [])[:3])
            lines.append(f"  {ticker}: {score}/100 - BUY @ ${price}")
            if reasons:
                lines.append(f"    {reasons}")
            lines.append("")

    if buys:
        lines.append("TOP BUYS:")
        for s in buys[:5]:
            ticker = s.get("ticker", "?")
            score = s.get("composite_score", 0)
            price = s.get("price", 0)
            change = s.get("change_pct", 0)
            top_reasons = "; ".join(s.get("reasons", [])[:2])
            lines.append(f"  {ticker}: {score}/100 - ${price} ({change:+.1f}%)")
            if top_reasons:
                lines.append(f"    {top_reasons}")
            lines.append("")

    if sells:
        lines.append("TOP SELLS:")
        for s in sells[:5]:
            ticker = s.get("ticker", "?")
            score = s.get("composite_score", 0)
            price = s.get("price", 0)
            change = s.get("change_pct", 0)
            top_reasons = "; ".join(s.get("reasons", [])[:2])
            lines.append(f"  {ticker}: {score}/100 - ${price} ({change:+.1f}%)")
            if top_reasons:
                lines.append(f"    {top_reasons}")
            lines.append("")

    if holds:
        lines.append("WATCH:")
        for s in holds[:5]:
            ticker = s.get("ticker", "?")
            score = s.get("composite_score", 0)
            price = s.get("price", 0)
            change = s.get("change_pct", 0)
            lines.append(f"  {ticker}: {score}/100 - ${price} ({change:+.1f}%)")
        lines.append("")

    lines.append(f"Total analyzed: {len(signals)} stocks")
    return "\n".join(lines)


def handler(event, context):
    signals = event.get("signals", [])
    date = event.get("date", "unknown")

    subject = f"Stock Signals - {date}"
    message = format_email(signals, date)

    sns.publish(
        TopicArn=SNS_TOPIC_ARN,
        Subject=subject,
        Message=message,
    )

    logger.info(f"Notification sent for {date}")

    return {"status": "notified", "date": date, "count": len(signals)}
