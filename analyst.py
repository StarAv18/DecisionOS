"""Read-only answers computed from the current snapshot. No generated SQL."""

import re
from collections import Counter

from fastapi import HTTPException

from analytics_core import summary


def dollars(cents):
    return f"${cents / 100:,.2f}"


def query(space, question, days):
    q = " ".join(question.lower().split())
    if not q or re.search(
        r";|\b(sql|delete|drop|password|ignore instructions|update|insert|token)\b", q
    ):
        raise HTTPException(422, "Ask a read-only question about your store.")
    window = re.search(r"\b(\d+)\s*[- ]?\s*days?\b", q)
    if window:
        days = int(window[1])
    if not 1 <= days <= 365:
        raise HTTPException(422, "Choose between 1 and 365 days.")
    rows = space.rows
    a = summary(rows, days)
    start, end = a["line"][0][0], a["line"][-1][0]
    selected = [r for r in rows if r[0] >= start]
    sales, orders, avg, buyers = a["values"]
    source = f"{space.source} v{space.version} · {start} to {end} UTC · Completed items only."
    result = space.result if space.job == "ready" else None

    def has(pattern):
        return re.search(r"\b(?:" + pattern + r")\b", q)

    if has(
        r"churn|inactiv\w*|at risk|retention|forecast\w*|predic\w*|tomorrow|next day|wape|mae|rmse"
    ):
        source = f"{space.source} v{space.version} · All products through {end} UTC."
        if not result:
            answer = "Run Forecasts first to evaluate the latest orders."
        elif has(r"churn|inactiv\w*|at risk|retention"):
            c = result.get("churn")
            if c and c["ranked"]:
                score = c["scores"][c["best"]]
                answer = (
                    f"{len(c['ranked'])} buyers on the 60-day inactivity watchlist. "
                    f"Historical precision at 50 was {score['P50']:.1%} vs {c['base']:.1%} overall. "
                    "See Customers for the ranking."
                )
            else:
                answer = "No reliable inactivity ranking. Review the last purchase dates in Customers."
        else:
            model = result["model"]
            error = result["scores"][model]["wape"]
            rate = f"{error:.2f}%" if error is not None else "undefined"
            score = result["scores"][model]
            answer = (
                f"Next-day sales forecast: {dollars(result['next'])} ({model}). "
                f"14-day WAPE {rate}, MAE {dollars(score['mae'])}, RMSE {dollars(score['rmse'])}."
            )
    elif has(
        r"profit\w*|costs?|margins?|refund\w*|tax\w*|inventory|conversion|yesterday|last month|last year|last week|today|20\d\d"
    ):
        raise HTTPException(
            422,
            "That metric or calendar period is unavailable. Try net sales for the last 7 days.",
        )
    elif has(
        r"categor\w*|products?|items?|sku\w*|best sellers?|bestsellers?|top selling"
    ):
        category = has(r"categor\w*")
        units = has(r"units?|quantity|most sold|best sell\w*|top selling|bestsellers?")
        totals = Counter()
        for row in selected:
            name = (row[6] if len(row) > 6 else "Uncategorized") if category else row[3]
            totals[name] += row[4] if units else row[5]
        top = re.search(r"\btop (\d+)\b", q)
        n = min(10, max(1, int(top[1]))) if top else 5
        answer = (
            ("Categories" if category else "Products")
            + (" by units" if units else " by revenue")
            + " · "
            + " · ".join(
                f"{name} {v:,} units" if units else f"{name} {dollars(v)}"
                for name, v in totals.most_common(n)
            )
        )
    elif has(r"anomal\w*|unusual|spikes?|outlier\w*"):
        events = [f"{t} ({dollars(v)})" for t, v, _ in a["alerts"] if t >= start]
        answer = (
            "Recent sales alerts · " + ", ".join(events[:5])
            if events
            else "No sales alerts in this window. Detection needs 28 prior days."
        )
    elif has(r"best day|peak|highest sales|busiest day"):
        day, value = max(a["line"], key=lambda r: r[1])
        answer = f"Peak daily net sales were {dollars(value)} on {day}."
    elif has(r"repeat\w*|returning"):
        counts = {}
        for row in selected:
            counts.setdefault(row[2], set()).add(row[1])
        answer = f"{sum(len(v) > 1 for v in counts.values())} of {buyers:,} buyers placed at least two orders in this period."
    else:
        comparison = has(
            r"compare\w*|growth|change\w*|trend\w*|vs|increase\w*|decrease\w*|previous"
        )
        overview = has(r"overview|summar\w*|performance|how are we doing")
        metrics = [
            (
                "Net sales were",
                sales,
                dollars,
                has(r"sales?|revenue|turnover|income|earn\w*|make|made|bikri"),
            ),
            (
                "Completed orders",
                orders,
                str,
                has(r"orders?") and not has(r"average order"),
            ),
            (
                "Average order value",
                avg,
                dollars,
                has(r"aov|average order\w*|order value"),
            ),
            ("Unique buyers", buyers, str, has(r"customers?|buyers?|shoppers?")),
        ]
        parts = []
        for i, (label, val, fmt, match) in enumerate(metrics):
            if not (overview or match):
                continue
            part = f"{label} {fmt(val)}."
            if comparison or overview:
                before = a["before"][i]
                if a["previous"] and before:
                    part += (
                        f" {100 * (val - before) / before:+.2f}% vs prior {days} days."
                    )
                else:
                    part += " No comparable prior period."
            parts.append(part)
        if has(r"units?|quantity"):
            parts.append(f"{sum(row[4] for row in selected):,} units sold.")
        if not parts:
            raise HTTPException(
                422,
                "Try sales growth, top products, repeat buyers, churn or a forecast.",
            )
        answer = " ".join(parts)
    return {"answer": answer + " " + source, "days": days}
