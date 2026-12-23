import os, hashlib, secrets, time, csv, logging, threading
from datetime import date, datetime, UTC
from typing import Literal
from bi_analytics import analyze
from bi_embed import embed
from analyst import query
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response, HTTPException, Depends, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel, Field
from sqlalchemy import (
    create_engine,
    Column,
    String,
    JSON,
    Integer,
    select,
    update,
    delete,
    or_,
)
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.exc import IntegrityError
from analytics_core import sample, parse, summary, forecast, simulate, series

import certifi
from sqlalchemy.engine import make_url


def engine_for(raw):
    url = raw.replace("postgres://", "postgresql://", 1).replace(
        "postgresql://", "postgresql+psycopg://", 1
    )
    if os.getenv("RENDER") and not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("Persistent PostgreSQL required")
    database_url = make_url(url)
    if (database_url.host or "").endswith(".neon.tech"):
        database_url = database_url.update_query_dict(
            {"sslmode": "verify-full", "sslrootcert": certifi.where()}
        )
    return create_engine(database_url, pool_pre_ping=True, hide_parameters=True)


# The original DATABASE_URL is retained until cutover has been independently verified.
migration_phase = os.getenv("DECISIONOS_MIGRATION_PHASE", "")
if migration_phase not in {"", "prepare", "copy", "active"}:
    raise RuntimeError("Unknown database migration phase")
if migration_phase in {"prepare", "copy"} and os.getenv("PAUSE_WRITES") != "1":
    raise RuntimeError("Pause writes before migration")
if migration_phase == "active" and os.getenv("PAUSE_WRITES") == "1":
    raise RuntimeError("Remove write pause when activating the target")
source_db = None if migration_phase == "active" else engine_for(os.getenv("DATABASE_URL", "sqlite:///decision.db"))
db = source_db
if migration_phase in {"copy", "active"}:
    if not os.getenv("RENDER"):
        raise RuntimeError("Account cutover is restricted to the managed deployment")
    db = engine_for(os.environ["DECISIONOS_TARGET_URL"])
    from account_migration import validate_target

    validate_target(db)


class Base(DeclarativeBase):
    pass


class Space(Base):
    __tablename__ = "spaces"
    id = Column(String, primary_key=True)
    email = Column(String, unique=True)
    password = Column(String)
    token = Column(String, unique=True)
    expires = Column(Integer)
    name = Column(String)
    source = Column(String)
    rows = Column(JSON)
    version = Column(Integer, default=1)
    job = Column(String, default="idle")
    lease = Column(Integer, default=0)
    result = Column(JSON, nullable=True)
    scenarios = Column(JSON, default=list)
    audit = Column(JSON, default=list)

    def log(self, event):
        self.audit = [[datetime.now(UTC).isoformat(), event], *(self.audit or [])][:100]


def work():
    with Session(db, expire_on_commit=False) as s:
        now = int(time.time())
        pending = or_(
            Space.job == "queued", (Space.job == "running") & (Space.lease < now)
        )
        w = s.scalar(select(Space).where(pending).limit(1))
        if not w:
            return False
        match = (Space.id == w.id) & (Space.version == w.version)
        if not s.execute(
            update(Space)
            .where(match, pending)
            .values(job="running", lease=now + 300)
            .execution_options(synchronize_session=False)
        ).rowcount:
            return False
        s.commit()
        try:
            result, status = forecast(w.rows), "ready"
        except Exception:
            logging.exception("Forecast failed")
            result, status = None, "failed"
        s.execute(
            update(Space)
            .where(match, Space.lease == now + 300, Space.job == "running")
            .values(job=status, result=result, lease=0)
        )
        s.commit()
        return True


wake = threading.Event()


def worker(stop):
    while not stop.is_set():
        try:
            if not work():
                # A sleeping database should not be woken by an empty queue.
                with Session(db) as s:
                    active = s.scalar(
                        select(Space.lease).where(Space.job == "running").limit(1)
                    )
                wake.wait(max(1, active - int(time.time()) + 1) if active else None)
                wake.clear()
        except Exception:
            logging.exception("Queue error")
            stop.wait(5)


@asynccontextmanager
async def lifespan(app):
    if migration_phase in {"copy", "active"}:
        from account_migration import copy_or_verify

        try:
            copy_or_verify(source_db, db, migration_phase)
        except Exception:
            # Do not leak connection URLs, credentials, or workspace contents.
            raise RuntimeError("DecisionOS account migration stopped before activation") from None
    if migration_phase == "prepare":
        with source_db.connect() as conn:
            from account_migration import normalized_host, SOURCE_HOST
            if normalized_host(source_db) != SOURCE_HOST or source_db.url.database != "neondb":
                raise RuntimeError("Unexpected source database; migration refused")
            conn.execute(select(Space.id).limit(1))
        print("DecisionOS migration: source verified; new writes paused", flush=True)
    if os.getenv("TRANSFER_SOURCE_URL"):
        from migration_rehearsal import startup_transfer

        try:
            startup_transfer(os.environ["TRANSFER_SOURCE_URL"], db)
        except Exception as exc:
            # Never emit raw driver errors, DSNs, SQL parameters or workspace data.
            import traceback

            locations = [
                frame.lineno
                for frame in traceback.extract_tb(exc.__traceback__)
                if frame.filename.endswith("migration_rehearsal.py")
            ]
            reason = next(
                (
                    x
                    for x in (
                        "channel binding",
                        "certificate",
                        "password authentication",
                        "timeout",
                        "timed out",
                        "could not translate",
                        "name resolution",
                        "permission denied",
                        "does not exist",
                        "connection refused",
                        "ssl error",
                        "connection is insecure",
                        "connection failed",
                        "wrong source",
                        "wrong destination",
                        "drain jobs",
                        "unexpected source",
                        "row verification",
                    )
                    if x in str(exc).lower()
                ),
                "unclassified",
            )
            print(
                "Migration failure",
                type(exc).__name__,
                locations,
                reason,
                getattr(getattr(exc, "orig", None), "sqlstate", None),
                flush=True,
            )
            raise RuntimeError("Workspace transfer stopped before activation") from None
    Base.metadata.create_all(db)
    stop = threading.Event()
    thread = threading.Thread(target=worker, args=(stop,), daemon=True)
    thread.start()
    yield
    stop.set()
    wake.set()
    thread.join(3)


app = FastAPI(lifespan=lifespan)
prefix = "/api/v1"
counts = {}


@app.middleware("http")
async def guard(request: Request, call_next):
    if os.getenv("PAUSE_WRITES") == "1" and request.method == "POST":
        return JSONResponse(
            {"detail": "Database maintenance in progress. Please retry shortly."},
            503,
            headers={"Retry-After": "90"},
        )
    if request.method == "POST":
        if request.headers.get("x-decision") != "1":
            return Response(status_code=403)
        length = request.headers.get("content-length", "")
        limit = 2000000 if request.url.path.endswith("/imports") else 4096
        if not length.isdecimal() or len(length) > 8 or int(length) > limit:
            return JSONResponse({"detail": "Body missing or too large"}, 413)
        bucket = int(time.time()) // 60
        if counts.get("time") != bucket:
            counts.clear()
            counts["time"] = bucket
        key = request.url.path.split("/")[-1]
        counts[key] = counts.get(key, 0) + 1
        if counts[key] > {"session": 30, "model-runs": 10, "imports": 30}.get(key, 100):
            return JSONResponse({"detail": "Retry next minute"}, 429)
    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Check input fields and allowed ranges"}, 422)


@app.get("/health/live")
def live():
    return {"ok": True}


@app.get("/health/ready")
def ready():
    with Session(db) as s:
        s.execute(select(Space.id).limit(1))
    return live()


def session():
    with Session(db) as s:
        yield s


def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()


def current(request: Request, s=Depends(session)):
    statement = select(Space).where(
        Space.token == digest(request.cookies.get("sid", "")),
        Space.expires > int(time.time()),
    )
    if request.method == "POST":
        statement = statement.with_for_update()
    w = s.scalar(statement)
    if not w:
        raise HTTPException(401, "Sign in again")
    return w


class Account(BaseModel):
    email: str = Field(pattern=r"^[^ @]+@[^ @]+\.[^ @]+$", max_length=120)
    password: str = Field(min_length=10, max_length=128)
    name: str = Field(default="", max_length=48)


@app.post(prefix + "/session")
def login(response: Response, data: Account | None = None, s=Depends(session)):
    key = secrets.token_hex(16)
    if data:
        email = data.email.lower()
        w = s.scalar(select(Space).where(Space.email == email))
        salt = w.id if w else key
        password = hashlib.scrypt(
            data.password.encode(), salt=salt.encode(), n=16384, r=8, p=1
        ).hex()
        if data.name.strip():
            if w:
                raise HTTPException(409, "Account exists")
            w = Space(
                id=key,
                name=data.name.strip(),
                email=email,
                password=password,
                source="Empty",
                rows=[],
            )
        elif not w or not secrets.compare_digest(w.password, password):
            raise HTTPException(401, "Check your credentials")
    else:
        s.execute(
            delete(Space).where(Space.email.is_(None), Space.expires < int(time.time()))
        )
        w = Space(
            id=key, name="Northstar Store", source="Synthetic demo", rows=sample()
        )
    token = secrets.token_urlsafe(32)
    w.token = digest(token)
    w.expires = int(time.time()) + 86400
    w.log("Session started")
    s.add(w)
    try:
        s.commit()
    except IntegrityError:
        raise HTTPException(409, "Account exists")
    response.set_cookie(
        "sid",
        token,
        httponly=True,
        samesite="strict",
        secure=bool(os.getenv("RENDER")),
        max_age=86400,
    )
    return live()


@app.post(prefix + "/logout")
def logout(response: Response, w=Depends(current), s=Depends(session)):
    w.token = None
    s.commit()
    response.delete_cookie("sid")
    return live()


@app.get(prefix + "/metrics")
def metrics(days: int = Query(30, ge=1, le=365), w=Depends(current)):
    return dict(
        name=w.name,
        source=w.source,
        version=w.version,
        job=w.job,
        result=w.result,
        scenarios=w.scenarios,
        audit=w.audit,
        **(summary(w.rows, days) if w.rows else {}),
    )


@app.get(prefix + "/analytics")
def analytics(
    start: date | None = None,
    end: date | None = None,
    category: str | None = Query(None, max_length=80),
    product: str | None = Query(None, max_length=80),
    grain: Literal["day", "week", "month"] = "day",
    w=Depends(current),
):
    if not w.rows:
        return {"empty": True}
    try:
        return dict(
            version=w.version,
            source=w.source,
            **analyze(w.rows, start, end, category, product, grain),
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@app.post(prefix + "/powerbi/embed")
def powerbi(w=Depends(current)):
    return embed(w)


@app.post(prefix + "/imports")
async def upload(
    request: Request,
    w=Depends(current),
    s=Depends(session),
    preview: bool = False,
    demo: bool = False,
):
    if demo:
        rows = sample()
    else:
        raw = await request.body()
        if len(raw) > 2000000:
            raise HTTPException(413, "Maximum 2 MB")
        try:
            rows = parse(raw)
        except (ValueError, csv.Error) as e:
            raise HTTPException(
                422, str(e) if type(e) == ValueError else "Invalid UTF-8 CSV"
            )
    if preview:
        return dict(count=len(rows), items=rows[:3])
    w.rows = rows
    w.source = "Synthetic demo" if demo else "Orders CSV"
    w.version += 1
    w.job = "idle"
    w.result = None
    w.scenarios = []
    w.log("Imported dataset v" + str(w.version))
    s.commit()
    return live()


@app.post(prefix + "/model-runs", status_code=202)
def train(w=Depends(current), s=Depends(session)):
    if not w.rows or len(series(w.rows)) < 56:
        raise HTTPException(422, "Need 56 calendar days")
    if not s.execute(
        update(Space)
        .where(
            Space.id == w.id,
            Space.version == w.version,
            Space.job.in_(["idle", "failed", "ready"]),
        )
        .values(job="queued")
    ).rowcount:
        raise HTTPException(409, "Already queued")
    w.log("Forecast requested")
    s.commit()
    wake.set()
    return {"job": "queued"}


class Scenario(BaseModel):
    change: float = Field(ge=-90, le=100)
    elasticity: float = Field(ge=-5, le=0)
    uplift: float = Field(ge=0, le=100)
    cost: int = Field(ge=0, le=10000000)
    marketing: int = Field(ge=0, le=100000000)


@app.post(prefix + "/scenarios")
def scenario(data: Scenario, w=Depends(current), s=Depends(session)):
    if not w.rows:
        raise HTTPException(422, "No data")
    if len(w.scenarios) >= 20:
        raise HTTPException(429, "20 scenarios per dataset")
    result = simulate(w.rows, data)
    w.scenarios = [result, *w.scenarios]
    w.log("Scenario saved")
    s.commit()
    return result


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=320)
    days: int = Field(ge=1, le=365)


@app.post(prefix + "/assistant/query")
def answer(data: Question, w=Depends(current)):
    if not w.rows:
        raise HTTPException(422, "No data")
    return query(w, data.question, data.days)


# Keep the API routes first. Serve only the compiled dashboard in single-host mode.
if os.getenv("STATIC_DASHBOARD") == "1" or os.getenv("RENDER"):
    public = Path(__file__).resolve().parent / "apps/web/out"
    if not (public / "index.html").is_file():
        raise RuntimeError("Build the static dashboard before starting")
    app.mount("/", StaticFiles(directory=public, html=True), name="dashboard")
