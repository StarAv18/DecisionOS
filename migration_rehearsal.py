"""Rehearse a DecisionOS workspace transfer. Destination always rolls back."""

import os
from sqlalchemy import create_engine, select, inspect, text
from api import Space

table = Space.__table__


def rehearse(source, target):
    if source.dialect.name != "postgresql" or target.dialect.name != "postgresql":
        raise ValueError("PostgreSQL required")
    with source.connect() as src, target.connect() as dst:
        src.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        dst.execute(text("SET LOCAL lock_timeout = '3s'"))
        if inspect(dst).has_table(table.name):
            raise ValueError("Destination already has a spaces table")
        if set(c["name"] for c in inspect(src).get_columns(table.name)) != set(
            table.columns.keys()
        ):
            raise ValueError("Unexpected source schema")
        table.create(dst)
        count = 0
        for row in src.execute(
            select(table).order_by(table.c.id).execution_options(yield_per=10)
        ).mappings():
            if row["job"] in {"running", "queued"}:
                raise ValueError("Drain jobs before transfer")
            expected = dict(row)
            # Existing session cookies must never grant access after a transfer.
            expected.update(token=None, expires=0)
            dst.execute(table.insert(), expected)
            actual = (
                dst.execute(select(table).where(table.c.id == row["id"]))
                .mappings()
                .one()
            )
            if dict(actual) != expected:
                raise ValueError("Row verification failed")
            count += 1
        dst.rollback()
        if inspect(dst).has_table(table.name):
            raise ValueError("Destination rollback could not be verified")
        return count


def local():
    # Only disposable loopback databases, with fixed names and no production URL input.
    from sqlalchemy import URL
    from sqlalchemy.orm import Session

    engines = [
        create_engine(
            URL.create(
                "postgresql+psycopg",
                username="postgres",
                password=os.environ["POSTGRES_PASSWORD"],
                host="127.0.0.1",
                database="rehearsal_" + role + "_" + str(os.getpid()),
            )
        )
        for role in ("source", "target")
    ]
    src, dst = engines
    admin = create_engine(
        src.url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with admin.connect() as conn:
        for engine in engines:
            conn.execute(text("CREATE DATABASE " + engine.url.database))
    table.create(src)
    with Session(src) as s:
        for i in range(12):
            s.add(
                Space(
                    id=str(i),
                    email=f"synthetic{i}@example.invalid",
                    name="Test",
                    token=f"dummy{i}",
                    expires=123,
                    rows=[["2026-01-01", "1", "buyer", "item", 2, 199]],
                    audit=[["2026-01-01", "Imported"]],
                    result={"scores": {"weekly": 1.2}},
                    scenarios=[{"change": 5}],
                    job="ready",
                )
            )
        s.commit()
    for _ in range(2):
        assert rehearse(src, dst) == 12
    with src.begin() as conn:
        assert conn.scalar(select(table.c.token).where(table.c.id == "0")) == "dummy0"
        conn.execute(table.update().where(table.c.id == "9").values(job="running"))
    try:
        rehearse(src, dst)
    except ValueError as exc:
        assert "Drain jobs" in str(exc)
    else:
        raise AssertionError("Active job was not rejected")
    assert not inspect(dst).has_table("spaces")
    table.create(dst)
    try:
        rehearse(src, dst)
    except ValueError as exc:
        assert "already has" in str(exc)
    else:
        raise AssertionError("Existing destination was accepted")
    print(
        "12 synthetic workspaces verified twice. Rollback, source preservation, active-job and existing-table checks passed."
    )


if __name__ == "__main__":
    local()
