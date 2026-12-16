"""Workspace-local analytics. All money stays in integer USD cents."""

from collections import defaultdict
from datetime import date, timedelta


def analyze(rows, start=None, end=None, category=None, product=None, grain="day"):
    first, last = (date.fromisoformat(r[0]) for r in (rows[0], rows[-1]))
    end = end or last
    start = start or max(first, end - timedelta(days=min(end.toordinal() - 1, 29)))
    if not first <= start <= end <= last:
        raise ValueError("Choose a date range inside the dataset.")
    width = (end - start).days + 1
    comparable = (start - first).days >= width
    previous = 0
    orders = set()
    products = defaultdict(lambda: [0, 0])
    categories = defaultdict(int)
    options = set()

    def bucket(day):
        if grain == "week":
            day = max(start, day - timedelta(days=day.weekday()))
        if grain == "month":
            day = max(start, day.replace(day=1))
        return day.isoformat()

    timeline = {bucket(start + timedelta(days=i)): [0, set(), 0] for i in range(width)}
    for day, order, _, sku, qty, cents, *tag in rows:
        group = tag[0] if tag else "Uncategorized"
        options.add(group)
        if (category is not None and group != category) or (
            product is not None and sku != product
        ):
            continue
        day = date.fromisoformat(day)
        if day < start:
            if comparable and (start - day).days <= width:
                previous += cents
            continue
        if day > end:
            continue
        orders.add(order)
        point = timeline[bucket(day)]
        point[0] += cents
        point[1].add(order)
        point[2] += qty
        products[(sku, group)][0] += qty
        products[(sku, group)][1] += cents
        categories[group] += cents
    total = sum(categories.values())
    return {
        "first": first,
        "last": last,
        "start": start,
        "end": end,
        "revenue": total,
        "orders": len(orders),
        "units": sum(v[2] for v in timeline.values()),
        "aov": round(total / len(orders)) if orders else None,
        "growth": round(100 * (total - previous) / previous, 2) if previous else None,
        "categories": sorted(options),
        "distribution": sorted(categories.items(), key=lambda item: -item[1]),
        "products": sorted(
            [[p, c, *v] for (p, c), v in products.items()],
            key=lambda r: (-r[2], -r[3], r[0]),
        ),
        "trend": [[d, v, len(o), q] for d, (v, o, q) in timeline.items()],
    }
