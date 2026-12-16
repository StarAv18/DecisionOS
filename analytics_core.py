import csv, io, math, random, statistics as stats
from collections import Counter
from datetime import date, datetime, timedelta, UTC
from decimal import Decimal

FIELDS = "order_id customer_id ordered_at currency status product_id quantity unit_price_minor discount_minor".split()


def sample(*, repeat_buyers=True):
    r = random.Random(42)
    rows = []
    for i in range(180):
        d = str(date(2026, 1, 1) + timedelta(days=i))
        n = int(
            (24 + i / 7 + 9 * math.sin(i * 0.9) + r.randint(-8, 8))
            * {155: 2, 170: 0.28}.get(i, 1)
        )
        for _ in range(n):
            p, v = r.choices(
                list(
                    zip(
                        ["Apparel", "Accessories", "Footwear", "Home", "Beauty"],
                        [7900, 4500, 10800, 5400, 3200],
                    )
                ),
                [34, 23, 14, 17, 12],
            )[0]
            q = r.choice([1, 1, 1, 2])
            rows.append([d, str(len(rows)), str(r.randrange(1, 1600)), p, q, v * q])
    # Keep sales and the original independent-buyer control identical.
    # Sample each customer before any future orders exist.
    if repeat_buyers:
        buyers = random.Random(2026)
        for row in rows:
            regular = buyers.random() < 0.55
            row[2] = str(
                buyers.randrange(1, 221) if regular else buyers.randrange(221, 3221)
            )
    return rows


def parse(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    if sorted(reader.fieldnames or []) not in (
        sorted(FIELDS),
        sorted([*FIELDS, "category"]),
    ):
        raise ValueError("Use the template headers")
    seen = set()
    orders = {}
    categories = {}
    rows = []
    for n, r in enumerate(reader, 2):
        try:
            if (
                n > 10001
                or None in r
                or any(
                    not v or v.strip() != v or len(v) > 80 or "\0" in v
                    for v in r.values()
                )
            ):
                raise ValueError
            key = r["order_id"], r["product_id"]
            t = datetime.fromisoformat(r["ordered_at"])
            if (
                not t.tzinfo
                or key in seen
                or r["currency"] != "USD"
                or r["status"] not in ("completed", "cancelled", "refunded")
            ):
                raise ValueError
            identity = r["customer_id"], t, r["status"]
            if orders.setdefault(key[0], identity) != identity:
                raise ValueError
            day = t.astimezone(UTC).date().isoformat()
            q, p, d = [int(r[k]) for k in FIELDS[-3:]]
            if not (0 < q <= 1000 and 0 <= p <= 10000000 and 0 <= d <= q * p):
                raise ValueError
            seen.add(key)
            if r["status"] == "completed":
                tag = [r["category"]] if "category" in r else []
                if categories.setdefault(key[1], tag) != tag:
                    raise ValueError
                rows.append([day, key[0], r["customer_id"], key[1], q, q * p - d, *tag])
        except (ValueError, OverflowError):
            raise ValueError(f"Invalid or duplicate item at row {n}")
    rows.sort()
    if (
        not rows
        or (date.fromisoformat(rows[-1][0]) - date.fromisoformat(rows[0][0])).days > 730
    ):
        raise ValueError("Need completed orders spanning at most 731 days")
    return rows


def series(rows):
    start = date.fromisoformat(rows[0][0])
    days = Counter()
    for r in rows:
        days[r[0]] += r[5]
    return [
        [str(start + timedelta(days=i)), days[str(start + timedelta(days=i))]]
        for i in range((date.fromisoformat(rows[-1][0]) - start).days + 1)
    ]


def summary(rows, days):
    line = series(rows)

    def totals(period):
        dates = {d for d, v in period}
        items = [r for r in rows if r[0] in dates]
        sales = sum(r[5] for r in items)
        orders = len({r[1] for r in items})
        return [
            sales,
            orders,
            round(sales / max(1, orders)),
            len({r[2] for r in items}),
        ]

    products = Counter()
    customers = {}
    receipts = {d: set() for d, _ in line[-days:]}
    buyers = {d: set() for d in receipts}
    for day, o, c, p, q, v, *_ in rows:
        customers[c] = day
        if day >= line[-min(days, len(line))][0]:
            products[p] += v
            receipts[day].add(o)
            buyers[day].add(c)
    alerts = []
    for i in range(28, len(line)):
        past = [v for d, v in line[i - 28 : i]]
        m = stats.median(past)
        mad = stats.median(abs(v - m) for v in past)
        if abs(line[i][1] - m) > max(1, 4.5 * mad):
            alerts.append([*line[i], m])
    return dict(
        line=line[-days:],
        daily=[
            [v, len(receipts[d]), round(v / max(1, len(receipts[d]))), len(buyers[d])]
            for d, v in line[-days:]
        ],
        previous=line[-2 * days : -days] if len(line) >= 2 * days else [],
        values=totals(line[-days:]),
        before=totals(line[-2 * days : -days]) if len(line) >= 2 * days else [0] * 4,
        products=products.most_common(10),
        alerts=alerts[::-1][:50],
        customers=sorted(customers.items(), key=lambda x: x[1])[:50],
    )


def candidates(y):
    from sklearn.linear_model import HuberRegressor
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline

    # Fit time trend and seven weekday effects with robust loss.
    def features(i):
        return [i, math.sin(2 * math.pi * i / 7), math.cos(2 * math.pi * i / 7)]

    scale = max(1, stats.median(y))
    fit = make_pipeline(StandardScaler(), HuberRegressor(max_iter=300)).fit(
        [features(i) for i in range(len(y))], [v / scale for v in y]
    )
    robust = max(0, round(float(fit.predict([features(len(y))])[0]) * scale))
    return {
        "Last day": y[-1],
        "Weekly": y[-7],
        "Seasonal median": stats.median([y[-7], y[-14], y[-21]]),
        "Robust trend": robust,
    }


def forecast(rows):
    line = series(rows)
    y = [v for d, v in line]
    if len(y) < 56:
        raise ValueError("Need 56 days")
    predictions = [candidates(y[:i]) for i in range(len(y) - 28, len(y) + 1)]

    def evaluate(start):
        actual = y[start : start + 14]
        scores = {}
        for k in predictions[0]:
            e = [
                abs(v - p[k])
                for v, p in zip(actual, predictions[start - len(y) + 28 :])
            ]
            scores[k] = dict(
                mae=round(sum(e) / 14, 2),
                rmse=round(math.sqrt(sum(a * a for a in e) / 14), 2),
                wape=round(100 * sum(e) / sum(actual), 2) if sum(actual) else None,
            )
        return scores

    validation = evaluate(len(y) - 28)
    best = min(validation, key=lambda k: validation[k]["mae"])
    return dict(
        model=best,
        validation=validation,
        scores=evaluate(len(y) - 14),
        next=predictions[-1][best],
        history=[
            dict(
                day=d, actual=v, predicted=estimate[best], error=abs(v - estimate[best])
            )
            for (d, v), estimate in zip(line[-14:], predictions[14:28], strict=True)
        ],
        start=line[-14][0],
        end=line[-1][0],
        churn=churn(rows),
    )


def churn(rows):
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import (
        average_precision_score,
        roc_auc_score,
        f1_score,
        brier_score_loss,
    )

    from sklearn.model_selection import StratifiedKFold, cross_val_score

    end = date.fromisoformat(rows[-1][0])
    if (end - date.fromisoformat(rows[0][0])).days < 179:
        return None

    def cohort(offset):
        cutoff = end - timedelta(days=offset)
        features = {}
        future = set()
        for t, o, c, p, q, v, *_ in rows:
            age = (cutoff - date.fromisoformat(t)).days
            if -60 <= age < 0:
                future.add(c)
            if 0 <= age < 60:
                f = features.setdefault(c, [age, set(), 0])
                f[0] = age
                f[1].add(o)
                f[2] += v
        return (
            list(features),
            [[a, len(b), v] for a, b, v in features.values()],
            [int(c not in future) for c in features],
        )

    _, x, y = cohort(120)
    _, test, labels = cohort(60)
    ids, live, _ = cohort(0)
    if any(min(l.count(0), l.count(1)) < 20 for l in [y, labels]):
        return None
    models = {
        "Logistic": make_pipeline(StandardScaler(), LogisticRegression()),
        "Forest": RandomForestClassifier(
            n_estimators=50, min_samples_leaf=15, random_state=42
        ),
    }
    # Select on the older cohort alone. Keep the next 60-day outcome unseen.
    folds = StratifiedKFold(3, shuffle=True, random_state=42)
    selection = {
        name: cross_val_score(model, x, y, cv=folds, scoring="average_precision")
        for name, model in models.items()
    }
    # Prefer the simpler model within one standard error of the leading mean.
    leader = max(selection.values(), key=lambda v: v.mean())
    threshold = leader.mean() - leader.std(ddof=1) / math.sqrt(len(leader))
    best = next(
        name for name, values in selection.items() if values.mean() >= threshold
    )
    scores = {}
    for name, m in models.items():
        prob = m.fit(x, y).predict_proba(test)[:, 1]
        k = prob.argsort()[-50:]
        scores[name] = {
            key: round(float(val), 4)
            for key, val in dict(
                AP=average_precision_score(labels, prob),
                ROC=roc_auc_score(labels, prob),
                F1=f1_score(labels, prob >= 0.5),
                Brier=brier_score_loss(labels, prob),
                P50=sum(labels[i] for i in k) / len(k),
            ).items()
        }
    base = sum(labels) / len(labels)
    ranked = []
    if (
        scores[best]["AP"] > base
        and scores[best]["ROC"] >= 0.60
        and scores[best]["F1"] > 0
        and scores[best]["P50"] > base
    ):
        rates = models[best].fit(x + test, y + labels).predict_proba(live)[:, 1]
        ranked = [
            [ids[i], round(float(rates[i]) * 100, 1), live[i][0]]
            for i in rates.argsort()[::-1][:50]
        ]
    return dict(
        scores=scores,
        base=round(base, 4),
        ranked=ranked,
        best=best,
        eligible=len(ids),
        evaluated=len(labels),
        as_of=end.isoformat(),
        selection={k: round(float(v.mean()), 4) for k, v in selection.items()},
    )


def simulate(rows, s):
    units = sum(r[4] for r in rows)
    price = Decimal(sum(r[5] for r in rows)) / units
    change = Decimal(str(s.change)) / 100
    projected = max(
        0,
        round(
            units
            * (1 + change * Decimal(str(s.elasticity)))
            * (1 + Decimal(str(s.uplift)) / 100)
        ),
    )
    revenue = round(price * (1 + change) * projected)
    return dict(
        **s.model_dump(),
        units=projected,
        revenue=revenue,
        contribution=revenue - projected * s.cost - s.marketing,
    )
