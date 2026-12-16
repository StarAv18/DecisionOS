"""Offline checks for the public synthetic project. No Microsoft login required."""

import base64
import json
import re
import zlib
from collections import Counter
from pathlib import Path

from analytics_core import forecast
from bi_analytics import analyze

ROOT = Path(__file__).parent / "powerbi"
PROJECT = json.loads((ROOT / "DecisionOS.pbip").read_text())
REPORT = ROOT / PROJECT["artifacts"][0]["report"]["path"]
LINK = json.loads((REPORT / "definition.pbir").read_text())
MODEL = REPORT / LINK["datasetReference"]["byPath"]["path"]
DATABASE = json.loads((MODEL / "model.bim").read_text())["model"]
TABLES = {t["name"]: t for t in DATABASE["tables"]}


def snapshot(name):
    table = TABLES[name]
    source = table["partitions"][0]["source"]
    assert source["type"] == "m"
    query = "\n".join(source["expression"])
    payload = re.search(r'Binary.FromText\("([a-zA-Z0-9+/=]+)"', query)[1]
    records = json.loads(zlib.decompress(base64.b64decode(payload, validate=True), -15))
    assert all(r[:3] == ["demo-1", "Synthetic demo", 1] for r in records)
    return [
        dict(zip([c["name"] for c in table["columns"]], row, strict=True))
        for row in records
    ]


def test_embedded_demo_matches_application():
    sales = snapshot("Sales")
    assert len(sales) == 6078
    assert all(re.fullmatch(r"ORD\d{5}", r["order_key"]) for r in sales)
    rows = [
        [
            r["sale_date"],
            r["order_key"],
            "anonymous",
            r["product"],
            r["units"],
            r["revenue_cents"],
            r["category"],
        ]
        for r in sales
    ]
    from datetime import date

    totals = analyze(rows, start=date(2026, 5, 6))
    assert (totals["orders"], totals["units"], totals["revenue"]) == (
        5234,
        7604,
        35645224,
    )
    run = forecast(rows)
    points = snapshot("Forecasts")
    assert [
        (p["forecast_date"], p["actual_cents"], p["predicted_cents"], p["error_cents"])
        for p in points[:-1]
    ] == [(h["day"], h["actual"], h["predicted"], h["error"]) for h in run["history"]]
    assert points[-1]["predicted_cents"] == run["next"] == 182376
    assert run["scores"][run["model"]]["wape"] == 27.15
    scenarios = snapshot("Scenarios")
    assert len(scenarios) == 3
    for s in scenarios:
        assert (
            s["contribution_cents"]
            == s["projected_revenue_cents"]
            - s["unit_cost_cents"] * s["projected_units"]
            - s["marketing_cents"]
        )


def test_report_bindings_and_layout():
    assert (MODEL / "definition.pbism").is_file()
    permissions = DATABASE["roles"][0]
    assert permissions["name"] == "WorkspaceReader"
    assert {
        r["name"]: r["filterExpression"] for r in permissions["tablePermissions"]
    } == {
        n: "EXACT([scope_key], USERNAME())" for n in ("Sales", "Forecasts", "Scenarios")
    }
    pages = REPORT / "definition/pages"
    order = json.loads((pages / "pages.json").read_text())["pageOrder"]
    assert len(set(order)) == 4
    counts = Counter()
    for name in order:
        folder = pages / name
        page = json.loads((folder / "page.json").read_text())
        boxes = []
        for path in (folder / "visuals").glob("*/visual.json"):
            item = json.loads(path.read_text())
            assert item["name"] == path.parent.name
            box = item["position"]
            x, y = box["x"], box["y"]
            right, bottom = x + box["width"], y + box["height"]
            assert 0 <= x < right <= page["width"] and 0 <= y < bottom <= page["height"]
            assert all(
                right <= a or bottom <= b or x >= c or y >= d for a, b, c, d in boxes
            )
            boxes.append((x, y, right, bottom))
            visual = item["visual"]
            counts[visual["visualType"]] += 1
            if visual["visualType"] == "textbox":
                continue
            for role in visual["query"]["queryState"].values():
                for proj in role["projections"]:
                    ((kind, ref),) = proj["field"].items()
                    table = TABLES[ref["Expression"]["SourceRef"]["Entity"]]
                    fields = table["measures" if kind == "Measure" else "columns"]
                    assert ref["Property"] in {f["name"] for f in fields}
        assert boxes
    assert counts["card"] == 9 and counts["slicer"] == 9
