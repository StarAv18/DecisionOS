"use client";
import Analyst from "./Analyst";
import Analytics from "./Analytics";
import { useEffect, useState, useRef } from "react";
import {
  Layers,
  ChartColumnBig,
  LayoutDashboard,
  Users,
  ChartNoAxesCombined,
  Database,
  SlidersHorizontal,
  Sparkles,
  TriangleAlert,
  FileText,
  Settings,
  Store,
  CalendarDays,
  ChevronDown,
  Download,
  Bell,
  ShoppingBag,
  DollarSign,
  Wallet,
  Menu,
  ArrowUpRight,
  ArrowDownRight,
  ArrowRight,
} from "lucide-react";
const pages = [
  "Overview",
  "Data sources",
  "Forecasts",
  "Customers",
  "Anomalies",
  "Analyst",
  "Simulator",
  "Reports",
  "Settings",
  "Analytics",
];
const icons = [
  LayoutDashboard,
  Database,
  ChartNoAxesCombined,
  Users,
  TriangleAlert,
  Sparkles,
  SlidersHorizontal,
  FileText,
  Settings,
  ChartColumnBig,
];
const colors = [
  "#0c9681",
  "#6175e7",
  "#f6b84a",
  "#e78086",
  "#9cced2",
  "#8294a7",
];
const money = (v: number) =>
  (v / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
const date = (v: string) =>
  new Date(v + "T00:00Z").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
type Point = [string, number];
async function api(path: string, body?: unknown) {
  const r = await fetch("/api/v1/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: {
      "X-Decision": "1",
      "Content-Type": body instanceof File ? "text/csv" : "application/json",
    },
    body: body instanceof File ? body : JSON.stringify(body),
  });
  if (r.status === 401 && path.startsWith("metrics")) return null;
  const data = await r.json();
  if (!r.ok) throw Error(data.detail || "Check the fields and try again.");
  return data;
}
function Trend({ values, index }: { values: number[]; index: number }) {
  if (values.length < 2) return null;
  const min = Math.min(...values),
    span = Math.max(...values) - min;
  const points = values
    .map((v, i) =>
      [
        (100 * i) / (values.length - 1),
        span ? 30 - (26 * (v - min)) / span : 17,
      ].join(","),
    )
    .join(" ");
  return (
    <svg
      className="trend"
      viewBox="0 0 100 34"
      aria-hidden="true"
      style={{ color: ["#008675", "#496be2", "#8a52ce", "#c67b11"][index] }}
    >
      <defs>
        <linearGradient id={"spark" + index} x2="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".25" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon
        points={"0,34 " + points + " 100,34"}
        fill={"url(#spark" + index + ")"}
      />
      <polyline
        points={points}
        stroke="currentColor"
        strokeWidth="2"
        strokeLinejoin="round"
        fill="none"
      />
    </svg>
  );
}
function Chart({ line, prev }: { line: Point[]; prev: Point[] }) {
  const [hover, set] = useState(-1);
  const top = Math.max(400, ...[...line, ...prev].map((r) => r[1]));
  const step = 10 ** Math.max(0, Math.floor(Math.log10(top / 4)));
  const max = Math.ceil(top / 4 / step) * step * 4;
  const path = (rows: Point[]) =>
    rows
      .map(
        (r, i) =>
          (i ? "L" : "M") +
          (i * 600) / Math.max(1, rows.length - 1) +
          "," +
          (200 - (r[1] / max) * 200),
      )
      .join(" ");
  return (
    <article>
      <header>
        <h3>Sales trend</h3>
        <small>USD</small>
      </header>
      <div className="legend">
        <i />
        Current period{" "}
        {prev.length > 0 && (
          <>
            <i style={{ background: "#bac5d4" }} />
            Previous period
          </>
        )}
      </div>
      <div
        className="plot"
        onMouseLeave={() => set(-1)}
        onMouseMove={(e) => {
          const b = e.currentTarget.getBoundingClientRect();
          set(Math.round(((e.clientX - b.left) / b.width) * (line.length - 1)));
        }}
      >
        {[4, 3, 2, 1, 0].map((i) => (
          <div key={i} className="grid" style={{ top: (4 - i) * 25 + "%" }}>
            <span>
              $
              {((max * i) / 400).toLocaleString("en-US", {
                notation: "compact",
              })}
            </span>
          </div>
        ))}
        <svg
          viewBox="0 0 600 200"
          preserveAspectRatio="none"
          width="100%"
          height="100%"
        >
          <defs>
            <linearGradient id="fade" x2="0" y2="1">
              <stop stopColor="#14ac93" stopOpacity=".24" />
              <stop offset="1" stopColor="#14ac93" stopOpacity=".01" />
            </linearGradient>
          </defs>
          {prev.length > 0 && (
            <path
              d={path(prev)}
              stroke="#b9c6d5"
              strokeDasharray="6 5"
              strokeWidth="2"
              fill="none"
            />
          )}
          {line.length > 1 ? (
            <>
              <path d={path(line) + " L600 200 H0 Z"} fill="url(#fade)" />
              <path
                d={path(line)}
                fill="none"
                stroke="#079581"
                strokeLinejoin="round"
                strokeWidth="3"
              />
            </>
          ) : (
            <circle
              cx="0"
              cy={200 - (line[0][1] / max) * 200}
              r="6"
              fill="#079581"
            />
          )}
        </svg>
        {line[hover] && (
          <b
            className="tip"
            style={{ left: Math.min(68, (hover / line.length) * 100) + "%" }}
          >
            {date(line[hover][0])} · {money(line[hover][1])}
          </b>
        )}
        <header>
          {line.map(([d], i) =>
            i % Math.ceil(line.length / 6) === 0 ? (
              <small key={d}>{date(d)}</small>
            ) : null,
          )}
        </header>
      </div>
    </article>
  );
}
function Mix({ items, total }: { items: Point[]; total: number }) {
  let sum = 0;
  const top = items.slice(0, 5);
  const remainder = total - top.reduce((a, r) => a + r[1], 0);
  if (remainder) top.push(["Other", remainder]);
  const segments = top
    .map(
      ([p, v], i) =>
        colors[i] + " " + sum + "% " + (sum += (100 * v) / total) + "%",
    )
    .join(",");
  return (
    <article>
      <h3>Sales by product</h3>
      <div
        className="ring"
        style={{
          background: total ? "conic-gradient(" + segments + ")" : "#eee",
        }}
      >
        <div>
          <small>Net sales</small>
          <strong>{money(total).split(".")[0]}</strong>
        </div>
      </div>
      {top.map(([p, v], i) => (
        <div className="row" key={i}>
          <i style={{ background: colors[i] }} />
          <span>{p}</span>
          <b>{((100 * v) / (total || 1)).toFixed(1)}%</b>
        </div>
      ))}
    </article>
  );
}
export default function Home() {
  const [d, set] = useState<any>(),
    [page, P] = useState(0),
    [days, D] = useState(30),
    [error, E] = useState(""),
    [busy, B] = useState(false),
    [open, O] = useState(false),
    [signup, S] = useState(false),
    [file, F] = useState<File>(),
    [preview, V] = useState<any>();
  const id = useRef(0),
    initial = useRef(false);
  useEffect(() => {
    function sync() {
      P(
        location.pathname.startsWith("/analytics")
          ? 9
          : (history.state?.decisionPage ?? 0),
      );
      O(false);
    }
    sync();
    window.addEventListener("popstate", sync);
    return () => window.removeEventListener("popstate", sync);
  }, []);
  function go(i: number) {
    if (i !== page) {
      const path = i === 9 ? "/analytics/" : "/";
      const method = i === 9 || page === 9 ? "pushState" : "replaceState";
      window.history[method]({ decisionPage: i }, "", path);
      window.scrollTo(0, 0);
    }
    P(i);
    O(false);
    E("");

    V(null);
    F(undefined);
  }
  async function refresh(auto = false) {
    const key = ++id.current;
    let x = await api("metrics?days=" + days);
    if (!x && auto && !sessionStorage.getItem("visited")) {
      await api("session", null);
      sessionStorage.setItem("visited", "yes");
      x = await api("metrics?days=" + days);
    }
    if (key === id.current) set(x);
  }
  async function run(fn: () => Promise<unknown>) {
    B(true);
    E("");
    try {
      await fn();
      await refresh();
    } catch (e: any) {
      E(e.message);
    } finally {
      B(false);
    }
  }
  useEffect(() => {
    if (!initial.current) {
      initial.current = true;
      refresh(true).catch((e) => E(e.message));
    } else if (d) refresh().catch((e) => E(e.message));
  }, [days]);
  const pending = ["queued", "running"].includes(d?.job);
  useEffect(() => {
    if (pending) {
      const t = setInterval(() => refresh().catch((e) => E(e.message)), 1500);
      return () => clearInterval(t);
    }
  }, [pending, days]);
  const footer = <footer>developed by Aman kumar IITD</footer>;
  const brand = (
    <h2>
      <Layers size={30} color="#00947e" strokeWidth={2.7} />
      DecisionOS
    </h2>
  );
  const notice = error && <p role="alert">{error}</p>;
  if (!d)
    return (
      <main className="auth">
        {brand}
        {notice}
        {d === null ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const data = Object.fromEntries(new FormData(e.currentTarget));
              run(() => api("session", data));
            }}
          >
            <h1>{signup ? "Create workspace" : "Sign in"}</h1>
            {signup && <input required name="name" placeholder="Store name" />}
            <input name="email" type="email" placeholder="Email" required />
            <input
              name="password"
              type="password"
              required
              minLength={10}
              placeholder="Password · 10+ characters"
            />
            <button className="primary" disabled={busy}>
              Continue
            </button>
            <button type="button" onClick={() => S(!signup)}>
              {signup ? "Sign in instead" : "Create account"}
            </button>
            <button
              type="button"
              onClick={() => run(() => api("session", null))}
            >
              Explore synthetic demo
            </button>
          </form>
        ) : error ? (
          <button onClick={() => location.reload()}>Retry</button>
        ) : (
          <p>
            Loading your workspace… The first request can take a minute while
            the server starts.
          </p>
        )}
        {footer}
      </main>
    );
  const line: Point[] = d.line || [];
  const alerts: Point[] = d.alerts || [];
  const result = d.result,
    churn = result?.churn;
  const exportData = (
    <a
      download="sales.csv"
      href={
        "data:text/csv;charset=utf-8," +
        encodeURIComponent(
          "day_utc,net_sales_usd_minor\n" +
            line.map((r) => r.join(",")).join("\n"),
        )
      }
    >
      <Download size={16} />
      Export
    </a>
  );
  const alertList = (
    <article>
      <header>
        <h3>Recent anomalies</h3>
        {page === 0 && (
          <button className="link" onClick={() => go(4)}>
            View all <ArrowRight size={15} />
          </button>
        )}
      </header>
      <p>Daily sales compared with the preceding 28-day median · All history</p>
      {alerts.length
        ? alerts
            .slice(0, page === 0 ? 3 : 50)
            .map(([day, sales, median]: any) => (
              <div className="row record" key={day}>
                <TriangleAlert size={17} color="#d69026" />
                <span>
                  {day} · {sales > median ? "Sales spike" : "Sales dip"}
                </span>
                {money(sales)} vs {money(median)}
              </div>
            ))
        : "No signals yet"}
    </article>
  );
  return (
    <>
      <aside className={open ? "open" : ""}>
        {brand}
        <button className="store" onClick={() => go(8)}>
          <Store size={19} />
          {d.name}
          <ChevronDown size={15} />
        </button>
        {[0, 9, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => {
          const p = pages[i];
          const Icon = icons[i];
          return (
            <div key={p}>
              {[0, 5, 7].includes(i) && (
                <label>
                  {i === 0
                    ? "Workspace"
                    : i === 5
                      ? "Decision tools"
                      : "Manage"}
                </label>
              )}
              <button
                aria-current={i === page ? "page" : undefined}
                className={i === page ? "active" : ""}
                onClick={() => go(i)}
              >
                <Icon size={18} />
                {p}
                {i === 4 && alerts.length > 0 && <em>{alerts.length}</em>}
              </button>
            </div>
          );
        })}
        <button className="profile" onClick={() => go(8)}>
          <strong>{d.name.slice(0, 2).toUpperCase()}</strong>
          <div>
            {d.source === "Synthetic demo" ? "Demo workspace" : "Store owner"}
            <small>Personal account</small>
          </div>
        </button>
      </aside>
      <main>
        <nav>
          <button className="mobile" aria-label="Menu" onClick={() => O(!open)}>
            <Menu />
          </button>
          Workspace <span>/</span>
          <b>{pages[page]}</b>
          <small>
            {d.source} · v{d.version}
          </small>
          <button aria-label="Alerts" onClick={() => go(4)}>
            <Bell size={18} />
          </button>
        </nav>
        <section>
          <header className="title">
            <div>
              <h1>{pages[page]}</h1>
              <p>
                {line.length
                  ? ([0, 5, 7].includes(page)
                      ? date(line[0][0]) + " – "
                      : "Through ") +
                    date(line.at(-1)![0]) +
                    ", " +
                    line.at(-1)![0].slice(0, 4) +
                    " · UTC · USD"
                  : "Import orders to get started"}
              </p>
            </div>
            {line.length > 0 && [0, 5, 7].includes(page) && (
              <div className="actions">
                <div className="picker">
                  <CalendarDays size={16} />
                  <select
                    aria-label="Period"
                    value={days}
                    onChange={(e) => {
                      D(+e.target.value);
                    }}
                  >
                    {[7, 30, 90].map((n) => (
                      <option key={n} value={n}>
                        Last {n} days
                      </option>
                    ))}
                  </select>
                </div>
                {exportData}
              </div>
            )}
          </header>
          {notice}
          {page === 9 ? (
            <Analytics
              key={d.version}
              result={result}
              go={go}
              hasRows={!!line.length}
            />
          ) : page === 8 ? (
            <article>
              <h3>{d.name}</h3>
              <p>One workspace per account. Demo sessions are temporary.</p>
              <button
                onClick={() =>
                  run(async () => {
                    await api("logout", null);
                    sessionStorage.setItem("visited", "yes");
                    go(0);
                    set(null);
                  })
                }
              >
                Sign out / switch account
              </button>
              <h3>Audit history</h3>
              {d.audit.map(([t, v]: Point) => (
                <p key={t}>
                  {t} · {v}
                </p>
              ))}
            </article>
          ) : page === 1 || !line.length ? (
            <article>
              <h3>Import order items</h3>
              <p>
                UTF-8 CSV · USD · ISO timestamps with timezone · 2 MB / 10,000
                rows. One row per order and product. An optional category column
                can group products. Completed items only. Import replaces
                existing data and scenarios. Use synthetic data in this preview.
              </p>
              <a
                download="orders.csv"
                href="data:text/csv,order_id,customer_id,ordered_at,currency,status,product_id,quantity,unit_price_minor,discount_minor,category%0A1,C1,2026-01-01T00:00:00Z,USD,completed,Shirt,2,4000,100,Apparel"
              >
                Download template
              </a>
              <input
                type="file"
                accept=".csv"
                disabled={busy}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  F(f);
                  V(null);
                  if (f)
                    run(async () => V(await api("imports?preview=true", f)));
                }}
              />
              {preview && (
                <>
                  <p>
                    {preview.count} items · Date, order, buyer, product, units,
                    net cents
                  </p>
                  <pre>
                    {preview.items
                      .map((r: string[]) => r.join(" · "))
                      .join("\n")}
                  </pre>
                  <button
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        await api("imports", file);
                        go(0);
                      })
                    }
                  >
                    Confirm replacement
                  </button>
                </>
              )}
              <button
                disabled={busy}
                onClick={() => {
                  if (
                    confirm(
                      "Replace this dataset and scenarios with demo data?",
                    )
                  )
                    run(async () => {
                      await api("imports?demo=true", null);
                      go(0);
                    });
                }}
              >
                Load synthetic data
              </button>
            </article>
          ) : page === 0 ? (
            <>
              <div className="cards">
                {["Net sales", "Orders", "Avg. order value", "Customers"].map(
                  (name, i) => {
                    const Icon = [DollarSign, ShoppingBag, Wallet, Users][i],
                      delta = d.before[i]
                        ? 100 * (d.values[i] / d.before[i] - 1)
                        : null,
                      Arrow = (delta || 0) >= 0 ? ArrowUpRight : ArrowDownRight;
                    return (
                      <article key={name}>
                        <div className="metric">
                          <Icon size={17} />
                          {name}
                        </div>
                        <Trend
                          index={i}
                          values={d.daily.map((row: number[]) => row[i])}
                        />
                        <strong>
                          {i % 2
                            ? d.values[i].toLocaleString()
                            : money(d.values[i])}
                        </strong>
                        <small>
                          {delta === null ? (
                            "No comparable period"
                          ) : (
                            <>
                              <b className={delta < 0 ? "down" : "up"}>
                                <Arrow size={14} />
                                {Math.abs(delta).toFixed(1)}%
                              </b>{" "}
                              vs prior {days}d
                            </>
                          )}
                        </small>
                      </article>
                    );
                  },
                )}
              </div>
              <div className="panels">
                <Chart line={line} prev={d.previous} />
                <Mix items={d.products} total={d.values[0]} />
              </div>
              <div className="panels lower">
                {alertList}
                <article className="outlook">
                  <header>
                    <h3>Sales outlook</h3>
                    <ChartNoAxesCombined size={21} />
                  </header>
                  {result ? (
                    <>
                      <strong>{money(result.next)}</strong>
                      <p>Next day · {result.model}</p>
                    </>
                  ) : (
                    <p>
                      Compare four methods using your sales history to estimate
                      tomorrow’s revenue.
                    </p>
                  )}
                  <button onClick={() => go(2)}>
                    {result ? "Review forecast" : "Explore forecasts"}{" "}
                    <ArrowRight size={16} />
                  </button>
                </article>
              </div>
              <p>
                Net sales include completed items less discounts. Average order
                value divides net sales by distinct completed orders. Customers
                are unique buyers.
              </p>
            </>
          ) : page === 2 ? (
            <article>
              <header>
                <h3>Next-day net sales · {d.job}</h3>
                <button
                  className="primary"
                  disabled={busy || pending}
                  onClick={() => run(() => api("model-runs", {}))}
                >
                  Run forecast
                </button>
              </header>
              <p>
                Minimum 56 days. Missing days count as zero. Estimates are
                uncertain.
              </p>
              {result && (
                <>
                  <div className="forecastStats">
                    <div>
                      <small>Next-day estimate</small>
                      <h1>{money(result.next)}</h1>
                    </div>
                    <div>
                      <small>Mean absolute error</small>
                      <h1>{money(result.scores[result.model].mae)}</h1>
                    </div>
                    <div>
                      <small>Weighted error</small>
                      <h1>
                        {result.scores[result.model].wape == null
                          ? "Unavailable"
                          : result.scores[result.model].wape + "%"}
                      </h1>
                    </div>
                  </div>
                  <p>
                    {result.model} · Selected by lowest mean absolute error over
                    the 14 days before the evaluation window.
                  </p>
                  <h3>
                    One-day forecasts · {result.start} to {result.end}
                  </h3>
                  {Object.entries(result.scores).map(([name, s]: any) => (
                    <div className="comparison" key={name}>
                      <div>
                        <b>
                          {name}
                          {result.model === name ? " ✓" : ""}
                        </b>
                        <div className="track">
                          <div
                            style={{
                              width:
                                (100 * s.mae) /
                                  Math.max(
                                    1,
                                    ...Object.values(result.scores).map(
                                      (x: any) => x.mae,
                                    ),
                                  ) +
                                "%",
                              background:
                                result.model === name ? "#008574" : "#9aadc3",
                            }}
                          />
                        </div>
                      </div>
                      MAE {money(s.mae)} · RMSE {money(s.rmse)} · WAPE{" "}
                      {s.wape ?? "—"}%
                    </div>
                  ))}
                  <p>
                    WAPE measures total absolute error relative to sales. Lower
                    is better.
                  </p>
                </>
              )}
            </article>
          ) : page === 3 ? (
            <article className="insights">
              <header>
                <h3>Customer inactivity</h3>
                <span className="insightBadge">60-day outlook</span>
              </header>
              {d.source === "Synthetic demo" && (
                <p>
                  Synthetic buyers · New demos simulate regular and occasional
                  shoppers. Results describe this sample only.
                </p>
              )}
              {churn ? (
                <>
                  {churn.ranked.length ? (
                    <>
                      <div className="answerBox">
                        <strong>
                          Inactivity watchlist · {churn.ranked.length} buyers
                        </strong>
                        <p>
                          In the historical evaluation,{" "}
                          {(100 * churn.scores[churn.best].P50).toFixed(1)}% of
                          the top 50 did not return within 60 days, compared
                          with {(100 * churn.base).toFixed(1)}% overall.
                        </p>
                      </div>
                      <p>
                        Ranked by {churn.best} model score among buyers active
                        in the last 60 days. Scores are relative signals, not
                        calibrated probabilities.
                      </p>
                      <div className="riskrow">
                        <strong>Buyer</strong>
                        <strong>Score / 100</strong>
                        <span>Days since order</span>
                      </div>
                      {churn.ranked.map(([id, risk, age]: any) => (
                        <div key={id} className="riskrow">
                          <span>{id}</span>
                          <b>{risk}</b>
                          <span>{age}</span>
                        </div>
                      ))}
                    </>
                  ) : (
                    <p>
                      Model withheld · The ranking did not reliably identify
                      inactive buyers. Use purchase dates below.
                    </p>
                  )}
                  <details>
                    <summary>Model evaluation · {churn.best}</summary>
                    <p>
                      Historical inactivity rate {(100 * churn.base).toFixed(2)}
                      %{" "}
                      {churn.evaluated
                        ? " · " + churn.evaluated + " buyers"
                        : ""}
                    </p>
                    {Object.entries(churn.scores).map(([k, v]: any) => (
                      <p key={k}>
                        {k} ·{" "}
                        {Object.entries(v)
                          .map(([key, val]) => key + " " + val)
                          .join(" · ")}
                      </p>
                    ))}
                  </details>
                </>
              ) : (
                <>
                  <p>
                    {result
                      ? "Insufficient history or examples. Need 180 days and at least 20 returning and 20 inactive buyers in each historical cohort."
                      : "Run a forecast to evaluate buyer inactivity."}
                  </p>
                  <button onClick={() => go(2)}>Open forecasts</button>
                </>
              )}
              <p>Least recent buyers · Last completed purchase · 60-day rule</p>
              {d.customers.map(([id, t]: string[]) => (
                <div className="row record" key={id}>
                  <span>{id}</span>
                  {t} ·{" "}
                  {Date.parse(line.at(-1)![0]) - Date.parse(t) >= 60 * 86400000
                    ? "At risk"
                    : "Recent"}
                </div>
              ))}
            </article>
          ) : page === 4 ? (
            alertList
          ) : page === 5 ? (
            <Analyst
              key={d.version + "-" + days + "-" + d.job}
              ask={(question) => api("assistant/query", { question, days })}
              facts={`UTC ${line[0][0]} to ${line.at(-1)![0]} · Net sales ${money(d.values[0])} · Orders ${d.values[1]} · Average order ${money(d.values[2])} · Buyers ${d.values[3]}. ${result ? "Next-day forecast " + money(result.next) + "." : ""} ${churn?.ranked.length ? "Inactivity watchlist size " + churn.ranked.length + "." : ""}`}
            />
          ) : page === 6 ? (
            <article>
              <h3>Price sensitivity</h3>
              <p>
                Full history · Units × (1 + elasticity × price change) × (1 +
                uplift). Hypothetical only.
              </p>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const data = Object.fromEntries(
                    new FormData(e.currentTarget),
                  );
                  run(() => api("scenarios", data));
                }}
              >
                {Object.entries({
                  change: "Price change %",
                  elasticity: "Elasticity",
                  uplift: "Marketing uplift %",
                  cost: "Cost per unit (cents)",
                  marketing: "Extra marketing (cents)",
                }).map(([key, label], i) => (
                  <div key={key}>
                    <label htmlFor={key}>{label}</label>
                    <input
                      type="number"
                      step="any"
                      required
                      name={key}
                      id={key}
                      defaultValue={[5, -1, 0, 0, 0][i]}
                    />
                  </div>
                ))}
                <button disabled={busy} className="primary">
                  Calculate and save
                </button>
              </form>
              {d.scenarios.map((s: any, i: number) => (
                <p key={i}>
                  {s.change}% price · {s.elasticity} elasticity · {s.uplift}%
                  uplift · {money(s.cost)}/unit · {money(s.marketing)} marketing
                  → {s.units} units · {money(s.revenue)} sales ·{" "}
                  {money(s.contribution)} contribution
                </p>
              ))}
            </article>
          ) : (
            <article>
              <h3>Daily net sales</h3>
              {line.map(([day, v]) => (
                <div key={day} className="row record">
                  <span>{day}</span>
                  {money(v)}
                </div>
              ))}
            </article>
          )}
          {footer}
        </section>
      </main>
    </>
  );
}
