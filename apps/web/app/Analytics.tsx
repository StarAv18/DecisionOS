"use client";
import { useState, useEffect } from "react";
import {
  ArrowLeft,
  ChartColumnBig,
  ChevronRight,
  RotateCcw,
} from "lucide-react";
import PowerReport from "./PowerReport";
import "./analytics.css";

type Observation = {
  day: string;
  actual: number;
  predicted: number;
  error: number;
};
type Model = {
  model: string;
  next: number;
  history?: Observation[];
  scores: Record<string, { mae: number; rmse: number; wape: number | null }>;
};
type Data = {
  start: string;
  end: string;
  first: string;
  last: string;
  revenue: number;
  orders: number;
  units: number;
  aov: number | null;
  growth: number | null;
  categories: string[];
  distribution: [string, number][];
  trend: [string, number, number, number][];
  products: [string, string, number, number][];
};
type Filters = {
  start: string;
  end: string;
  category: string;
  product: string;
  grain: string;
};
const initial = { start: "", end: "", category: "", product: "", grain: "day" };
const dollars = (n: number) =>
  (n / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
const day = (d: string) =>
  new Date(d + "T00:00Z").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
const pct = (v: number | null) => (v === null ? "—" : v.toFixed(2) + "%");
const num = (n: number) => n.toLocaleString("en-US");
function Tiles({ stats }: { stats: [string, string][] }) {
  return (
    <div className="biTiles">
      {stats.map(([key, value]) => (
        <div key={key}>
          <small>{key}</small>
          <strong>{value}</strong>
        </div>
      ))}
    </div>
  );
}
function Plot({
  dates,
  lines,
  format,
}: {
  dates: string[];
  lines: { name: string; values: number[]; color: string }[];
  format: (n: number) => string;
}) {
  const [hover, select] = useState<number | null>(null);
  const i = Math.min(hover ?? dates.length - 1, dates.length - 1);
  const peak = Math.max(1, ...lines.flatMap((x) => x.values));
  const x = (idx: number) =>
    dates.length === 1 ? 300 : (600 * idx) / (dates.length - 1);
  const y = (v: number) => 190 - (180 * v) / peak;
  return (
    <div className="biPlot">
      <div className="biReadout">
        <b>{day(dates[i])}</b>
        {lines.map((l) => (
          <span key={l.name}>
            <i style={{ background: l.color }} />
            {l.name} <b>{format(l.values[i])}</b>
          </span>
        ))}
      </div>
      <div
        className="biGraph"
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          select(
            Math.max(
              0,
              Math.round(
                ((e.clientX - box.left) / box.width) * (dates.length - 1),
              ),
            ),
          );
        }}
      >
        {[0, 0.5, 1].map((n) => (
          <span key={n} style={{ top: y(peak * n) / 2 + "%" }}>
            {format(Math.round(peak * n))}
          </span>
        ))}
        <svg
          viewBox="0 0 600 200"
          preserveAspectRatio="none"
          role="img"
          aria-label={lines.map((l) => l.name).join(" and ") + " over time"}
        >
          <defs>
            <linearGradient id="biShade" x2="0" y2="1">
              <stop stopColor={lines[0].color} stopOpacity=".2" />
              <stop offset="1" stopColor={lines[0].color} stopOpacity=".01" />
            </linearGradient>
          </defs>
          {[10, 100, 190].map((t) => (
            <path
              key={t}
              d={"M0 " + t + " H600"}
              stroke="#dce3ea"
              strokeDasharray="4 5"
            />
          ))}
          {lines.map((l, j) => {
            const path = l.values
              .map((v, k) => (k ? "L" : "M") + x(k) + " " + y(v))
              .join(" ");
            return (
              <g key={l.name}>
                {!j && dates.length > 1 && (
                  <path d={path + " V190 H0 Z"} fill="url(#biShade)" />
                )}
                <path
                  d={path}
                  stroke={l.color}
                  fill="none"
                  strokeWidth="2.6"
                  strokeLinejoin="round"
                  strokeDasharray={j ? "7 4" : undefined}
                  vectorEffect="non-scaling-stroke"
                />
                <circle
                  cx={x(i)}
                  cy={y(l.values[i])}
                  r="4.5"
                  stroke="white"
                  strokeWidth="2"
                  fill={l.color}
                />
              </g>
            );
          })}
        </svg>
      </div>
      <div className="biEnds">
        <small>{day(dates[0])}</small>
        <small>{day(dates.at(-1)!)}</small>
      </div>
      <input
        type="range"
        aria-label={"Inspect " + lines[0].name}
        min="0"
        max={dates.length - 1}
        value={i}
        onChange={(e) => select(+e.target.value)}
      />
    </div>
  );
}
function Forecast({ result, go }: { result?: Model; go: (i: number) => void }) {
  if (!result?.history?.length)
    return (
      <article className="biMessage">
        <h3>{result ? "Refresh your forecast" : "No forecast yet"}</h3>
        <p>
          Run a forecast with at least 56 days of orders to save daily
          predictions and errors.
        </p>
        <button onClick={() => go(2)}>
          Open forecasts <ChevronRight size={16} />
        </button>
      </article>
    );
  const { history, model } = result,
    s = result.scores[model],
    dates = history.map((h) => h.day);
  return (
    <>
      <Tiles
        stats={[
          ["Next day", dollars(result.next)],
          ["MAE", dollars(s.mae)],
          ["RMSE", dollars(s.rmse)],
          ["WAPE ↓", pct(s.wape)],
        ]}
      />
      <p>
        {model} · All products · {dates[0]} to {dates.at(-1)} · Lower error is
        better. Each prediction uses only earlier days.
      </p>
      <div className="biSplit">
        <article>
          <h3>Actual vs. predicted</h3>
          <Plot
            dates={dates}
            format={dollars}
            lines={[
              {
                name: "Actual",
                values: history.map((h) => h.actual),
                color: "#008574",
              },
              {
                name: "Predicted",
                values: history.map((h) => h.predicted),
                color: "#6554cf",
              },
            ]}
          />
        </article>
        <article>
          <h3>Absolute error</h3>
          <Plot
            dates={dates}
            format={dollars}
            lines={[
              {
                name: "Error",
                values: history.map((h) => h.error),
                color: "#c56720",
              },
            ]}
          />
        </article>
      </div>
      <article>
        <h3>Daily forecast comparison</h3>
        <div className="biTable">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Actual</th>
                <th>Predicted</th>
                <th>Absolute error</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.day}>
                  <td>{h.day}</td>
                  <td>{dollars(h.actual)}</td>
                  <td>{dollars(h.predicted)}</td>
                  <td>{dollars(h.error)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </>
  );
}
function Sales() {
  const [f, set] = useState<Filters>(initial),
    [data, save] = useState<Data>(),
    [error, fail] = useState(""),
    [busy, wait] = useState(true),
    [measure, metric] = useState(1),
    [sort, rank] = useState(2);
  useEffect(() => {
    const ctrl = new AbortController();
    wait(true);
    fail("");
    const query = new URLSearchParams(Object.entries(f).filter(([, v]) => !!v));
    fetch("/api/v1/analytics?" + query, {
      signal: ctrl.signal,
      cache: "no-store",
    })
      .then(async (response) => {
        if (!response.ok)
          throw Error(
            response.status === 401
              ? "Session expired. Sign in again."
              : "Couldn’t load this range.",
          );
        const result = await response.json();
        if (result.empty) throw Error("Import orders first.");
        if (!ctrl.signal.aborted) save(result);
      })
      .catch((e) => {
        if (!ctrl.signal.aborted) fail(e.message);
      })
      .finally(() => {
        if (!ctrl.signal.aborted) wait(false);
      });
    return () => ctrl.abort();
  }, [f]);
  if (error)
    return (
      <article role="alert">
        {error}
        <button onClick={() => set({ ...initial })}>
          Retry with default filters
        </button>
      </article>
    );
  if (!data) return <article role="status">Loading sales…</article>;
  const d = data,
    max = Math.max(1, ...d.products.map((row) => Number(row[sort])));
  return (
    <div aria-busy={busy}>
      <div className="biFilters">
        <label>
          From
          <input
            type="date"
            min={d.first}
            max={d.end}
            value={f.start || d.start}
            onChange={(e) => {
              if (e.target.value && e.target.validity.valid)
                set({ ...f, start: e.target.value, end: d.end });
            }}
          />
        </label>
        <label>
          To
          <input
            type="date"
            min={d.start}
            max={d.last}
            value={f.end || d.end}
            onChange={(e) => {
              if (e.target.value && e.target.validity.valid)
                set({ ...f, start: d.start, end: e.target.value });
            }}
          />
        </label>
        <label>
          Category
          <select
            aria-label="Category"
            value={f.category}
            onChange={(e) =>
              set({ ...f, category: e.target.value, product: "" })
            }
          >
            <option value="">All categories</option>
            {d.categories.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <button onClick={() => set({ ...f, start: d.first, end: d.last })}>
          All dates
        </button>
        <button onClick={() => set(initial)}>
          <RotateCcw size={14} />
          Reset
        </button>
      </div>
      {f.product && (
        <button className="biBack" onClick={() => set({ ...f, product: "" })}>
          <ArrowLeft size={15} />
          All products · Viewing {f.product}
        </button>
      )}
      <Tiles
        stats={[
          ["Revenue", dollars(d.revenue)],
          ["Orders", num(d.orders)],
          ["Avg. order value", d.aov === null ? "—" : dollars(d.aov)],
          ["Units sold", num(d.units)],
          ["Revenue growth", pct(d.growth)],
        ]}
      />
      <p>
        {d.start} – {d.end} · Growth compares the preceding equal period. A dash
        means no valid comparison.
      </p>
      <div className="biSplit">
        <article>
          <header>
            <h3>Sales trends</h3>
            <select
              aria-label="Time interval"
              value={f.grain}
              onChange={(e) =>
                set({ ...f, start: d.start, end: d.end, grain: e.target.value })
              }
            >
              <option value="day">Daily</option>
              <option value="week">Weekly</option>
              <option value="month">Monthly</option>
            </select>
          </header>
          <div className="biSwitch">
            {["Revenue", "Orders", "Units"].map((label, j) => (
              <button
                key={label}
                aria-pressed={measure === j + 1}
                onClick={() => metric(j + 1)}
              >
                {label}
              </button>
            ))}
          </div>
          <Plot
            dates={d.trend.map((t) => t[0])}
            lines={[
              {
                name: ["", "Revenue", "Orders", "Units"][measure],
                values: d.trend.map((t) => Number(t[measure])),
                color: "#008574",
              },
            ]}
            format={measure === 1 ? dollars : num}
          />
        </article>
        <article>
          <h3>Revenue by category</h3>
          <p>Select a category to filter sales.</p>
          <div className="biList">
            {d.distribution.map(([c, v], j) => (
              <button
                key={c}
                onClick={() =>
                  set({
                    ...f,
                    category: f.category === c ? "" : c,
                    product: "",
                  })
                }
              >
                <span>
                  {c}
                  <b>{dollars(v)}</b>
                </span>
                <span className="biBar">
                  <span
                    style={{
                      width: (100 * v) / (d.revenue || 1) + "%",
                      background: ["#058574", "#6574da", "#da9134", "#bb608c"][
                        j % 4
                      ],
                    }}
                  />
                </span>
              </button>
            ))}
          </div>
          {!d.orders && <p>No orders in this selection.</p>}
          {d.categories.includes("Uncategorized") && (
            <p>Items without a category are shown as Uncategorized.</p>
          )}
        </article>
      </div>
      <article>
        <header>
          <h3>Product performance</h3>
          <select
            aria-label="Rank products"
            value={sort}
            onChange={(e) => rank(+e.target.value)}
          >
            <option value={2}>By units</option>
            <option value={3}>By revenue</option>
          </select>
        </header>
        <p>Select a product to explore its trend.</p>
        <div className="biTable">
          <table>
            <thead>
              <tr>
                <th>Product</th>
                <th>Category</th>
                <th>Units</th>
                <th>Revenue</th>
                <th>Share of sales</th>
              </tr>
            </thead>
            <tbody>
              {[...d.products]
                .sort((a, b) => Number(b[sort]) - Number(a[sort]))
                .map((row) => (
                  <tr key={row[0]}>
                    <td>
                      <button
                        onClick={() => {
                          set({ ...f, product: row[0] });
                          window.scrollTo(0, 0);
                        }}
                      >
                        {row[0]} <ChevronRight size={14} />
                      </button>
                      <div className="biBar">
                        <span
                          style={{
                            width: (100 * Number(row[sort])) / max + "%",
                          }}
                        />
                      </div>
                    </td>
                    <td>{row[1]}</td>
                    <td>{num(row[2])}</td>
                    <td>{dollars(row[3])}</td>
                    <td>
                      {pct(d.revenue ? (100 * row[3]) / d.revenue : null)}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </article>
    </div>
  );
}
export default function Analytics({
  result,
  go,
  hasRows,
}: {
  result?: Model;
  go: (i: number) => void;
  hasRows: boolean;
}) {
  const [tab, choose] = useState(0);
  return (
    <div className="analytics">
      <div className="biTabs">
        {["Sales & products", "Forecast quality", "Power BI"].map((name, i) => (
          <button key={name} aria-pressed={tab === i} onClick={() => choose(i)}>
            {i === 2 && <ChartColumnBig size={17} />}
            {name}
          </button>
        ))}
      </div>
      {tab === 2 ? (
        <PowerReport settings={() => go(8)} />
      ) : !hasRows ? (
        <article className="biMessage">
          <h3>No orders yet</h3>
          <button onClick={() => go(1)}>Import orders</button>
        </article>
      ) : tab === 1 ? (
        <Forecast go={go} result={result} />
      ) : (
        <Sales />
      )}
    </div>
  );
}
