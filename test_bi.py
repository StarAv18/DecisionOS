from datetime import date
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text

import bi_embed
from analytics_core import forecast, parse, sample, simulate, summary
from bi_analytics import analyze
from test_api import Session, Space, client, db

folder = Path(__file__).parent / "powerbi"
fixture = (folder / "example.csv").read_bytes()


def account():
    a = client()
    assert a.post(
        "session",
        json={
            "email": str(uuid4()) + "@example.invalid",
            "password": "only-for-tests",
            "name": "BI fixture",
        },
    ).is_success
    return a


def test_sales_and_isolation():
    assert client().get("analytics").status_code == 401
    a, b = account(), account()
    assert a.post("imports", content=fixture).is_success
    d = a.get("analytics").json()
    assert (d["revenue"], d["orders"], d["units"], d["aov"]) == (6900, 4, 9, 1725)
    assert a.get("metrics").json()["values"][:3] == [6900, 4, 1725]
    assert d["distribution"] == [["Kitchen", 3500], ["Apparel", 3400]]
    assert d["products"][0] == ["Mug", "Kitchen", 6, 3500]
    assert b.get("analytics?workspace=other").json() == {"empty": True}
    assert a.get("analytics?grain=month").json()["trend"] == [
        ["2026-11-01", 6900, 4, 9]
    ]
    assert a.get("analytics?grain=week").json()["trend"] == [
        ["2026-11-01", 2500, 1, 3],
        ["2026-11-02", 4400, 3, 6],
    ]
    assert a.get("analytics?category=Apparel").json()["units"] == 3
    assert a.get("analytics?product=Hat").json()["revenue"] == 1500
    assert a.get("analytics?start=2026-11-03&end=2026-11-04").json()["growth"] == -35.71
    assert a.get("analytics?start=2026-11-05").status_code == 422
    assert a.get("analytics?grain=hour").status_code == 422
    assert a.get("analytics?category=absent").json()["aov"] is None
    assert (
        a.post(
            "imports",
            content=fixture.replace(b"Mug,2,600,0,Kitchen", b"Mug,2,600,0,Food"),
        ).status_code
        == 422
    )


def test_existing_demo_and_missing_days():
    rows = sample()
    d = analyze(rows)
    assert [d["revenue"], d["orders"], d["aov"]] == summary(rows, 30)["values"][:3]
    assert d["categories"] == ["Uncategorized"]
    assert d["start"] == date(2026, 5, 31)
    assert analyze([rows[0], rows[-1]])["trend"][0][1:] == [0, 0, 0]


def test_history():
    r = forecast(sample())
    h = r["history"]
    assert len(h) == 14 and h[0]["day"] == r["start"] and h[-1]["day"] == r["end"]
    assert all(t["error"] == abs(t["predicted"] - t["actual"]) for t in h)
    assert (
        round(sum(t["error"] for t in h) * 100 / sum(t["actual"] for t in h), 2)
        == r["scores"][r["model"]]["wape"]
    )


def configure(monkeypatch):
    for name in bi_embed.IDS:
        monkeypatch.setenv("POWERBI_" + name, str(uuid4()))
    monkeypatch.setenv("POWERBI_CLIENT_SECRET", "fake-test-only")
    import os

    return {k: os.environ["POWERBI_" + k] for k in bi_embed.IDS}


def test_embed_disabled(monkeypatch):
    monkeypatch.delenv("POWERBI_CLIENT_SECRET", raising=False)
    assert client().post("powerbi/embed", json={}).status_code == 401
    assert account().post("powerbi/embed", json={}).json()["status"] == "unconfigured"
    configure(monkeypatch)
    a = client()
    a.post("session")
    assert a.post("powerbi/embed", json={}).json()["status"] == "sign_in"


@pytest.mark.parametrize("mode", ["ok", "wrong-dataset", "denied"])
def test_embed_identity(monkeypatch, mode):
    import json

    from api import digest

    a = account()
    a.post("imports", content=fixture)
    with Session(db) as s:
        w = s.query(Space).filter_by(token=digest(a.cookies["sid"])).one()
        expected = f"{w.id}-{w.version}"
    ids = configure(monkeypatch)
    sent = []

    def respond(req):
        if req.url.host == "login.microsoftonline.com":
            assert b"fake-test-only" in req.content
            return httpx.Response(200, json={"access_token": "private-oauth"})
        assert req.headers["authorization"] == "Bearer private-oauth"
        if req.method == "GET":
            return httpx.Response(
                200,
                json={
                    "id": ids["REPORT_ID"],
                    "datasetId": "bad"
                    if mode == "wrong-dataset"
                    else ids["DATASET_ID"],
                },
            )
        sent.append(json.loads(req.content))
        if mode == "denied":
            return httpx.Response(403, text="provider-private")
        return httpx.Response(
            200, json={"token": "test-embed", "expiration": "2099-01-01T00:00:00Z"}
        )

    original = httpx.Client
    monkeypatch.setattr(
        bi_embed.httpx,
        "Client",
        lambda **kwargs: original(transport=httpx.MockTransport(respond), **kwargs),
    )
    res = a.post(
        "powerbi/embed?workspace=ignored",
        json={"username": "other", "roles": ["Admin"]},
    )
    assert "no-store" in res.headers["cache-control"]
    assert all(
        value not in res.text
        for value in ["private-oauth", "fake-test-only", "provider-private"]
    )
    assert res.status_code == (200 if mode == "ok" else 502)
    if mode == "wrong-dataset":
        assert not sent
    else:
        assert sent[0]["identities"] == [
            {
                "username": expected,
                "roles": ["WorkspaceReader"],
                "datasets": [ids["DATASET_ID"]],
            }
        ]
        assert sent[0]["reports"] == [{"id": ids["REPORT_ID"], "allowEdit": False}]
    if mode == "ok":
        assert res.json()["accessToken"] == "test-embed"


@pytest.mark.skipif(
    db.dialect.name != "postgresql",
    reason="PostgreSQL views require disposable PostgreSQL",
)
def test_powerbi_views():
    rows = parse(fixture)
    predictions = forecast(sample())
    scenario = simulate(
        rows,
        SimpleNamespace(
            change=0,
            elasticity=-1,
            uplift=0,
            cost=50,
            marketing=10,
            model_dump=lambda: {
                "change": 0,
                "elasticity": -1,
                "uplift": 0,
                "cost": 50,
                "marketing": 10,
            },
        ),
    )
    with db.connect() as conn:
        conn.exec_driver_sql((folder / "views.sql").read_text())
        for id, email in [("testbi", "bi@example.invalid"), ("guestbi", None)]:
            conn.execute(
                Space.__table__.insert().values(
                    id=id,
                    email=email,
                    source="Synthetic demo",
                    rows=rows,
                    job="ready",
                    result=predictions,
                    scenarios=[scenario],
                )
            )
        totals = conn.execute(
            text(
                "SELECT sum(revenue_cents),count(distinct order_key),sum(units) FROM decision_bi.sales WHERE scope_key='testbi-1'"
            )
        ).one()
        assert tuple(totals) == (6900, 4, 9)
        assert (
            conn.scalar(
                text(
                    "SELECT count(*) from decision_bi.sales where scope_key='guestbi-1'"
                )
            )
            == 0
        )
        assert (
            conn.scalar(
                text(
                    "SELECT sum(revenue_cents) from decision_bi.sales where scope_key='testbi-1' and category='Kitchen'"
                )
            )
            == 3500
        )
        assert (
            conn.scalar(
                text(
                    "SELECT round(sum(error_cents)*100/sum(actual_cents),2)::float from decision_bi.forecasts where scope_key='testbi-1'"
                )
            )
            == 16.57
        )
        assert (
            conn.scalar(
                text(
                    "SELECT predicted_cents from decision_bi.forecasts where scope_key='testbi-1' and kind='Next day'"
                )
            )
            == predictions["next"]
        )
        assert (
            conn.scalar(
                text(
                    "SELECT contribution_cents from decision_bi.scenarios where scope_key='testbi-1'"
                )
            )
            == 6440
        )
        conn.rollback()
