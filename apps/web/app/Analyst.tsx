"use client";
import { useState, useEffect, useRef } from "react";
import { Sparkles, ArrowUpRight } from "lucide-react";
import "./insights.css";

type Props = {
  ask: (question: string) => Promise<{ answer: string }>;
  facts: string;
};
export default function Analyst({ ask, facts }: Props) {
  const [prompt, setPrompt] = useState(""),
    [question, setQuestion] = useState(""),
    [reply, setReply] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [mode, setMode] = useState<"metrics" | "loading" | "ai">("metrics"),
    [progress, setProgress] = useState(0);
  const session = useRef<AbortController | null>(null);
  const model = useRef<import("@wllama/wllama/esm/index.js").Wllama | null>(
    null,
  );
  const timer = useRef<number | undefined>(undefined);
  function release() {
    clearTimeout(timer.current);
    session.current?.abort();
    session.current = null;
    void model.current?.exit().catch(() => {});
    model.current = null;
  }
  useEffect(() => release, []);
  function stop(message = "") {
    release();
    setMode("metrics");
    setBusy(false);
    setProgress(0);
    setReply("");
    setError(message);
  }
  async function enable() {
    if (
      !window.isSecureContext ||
      !navigator.storage?.getDirectory ||
      !window.WebAssembly
    )
      return stop(
        "Local AI needs a secure browser with WebAssembly and file storage. Metric questions still work.",
      );
    const controller = new AbortController();
    session.current = controller;
    const { signal } = controller;
    setMode("loading");
    setError("");
    setReply("");
    timer.current = window.setTimeout(
      () => stop("Model download timed out. Check your connection."),
      300000,
    );
    try {
      const { Wllama } = await import("@wllama/wllama/esm/index.js");
      if (signal.aborted) return;
      const engine = new Wllama({
        "single-thread/wllama.wasm": new URL(
          "@wllama/wllama/esm/single-thread/wllama.wasm",
          import.meta.url,
        ).href,
      });
      await engine.loadModelFromUrl(
        "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf",
        {
          n_threads: 1,
          n_ctx: 2048,
          signal,
          progressCallback: ({ loaded, total }) => {
            if (total && !signal.aborted)
              setProgress(Math.round((100 * loaded) / total));
          },
        },
      );
      if (signal.aborted) {
        await engine.exit();
        return;
      }
      clearTimeout(timer.current);
      model.current = engine;
      setMode("ai");
    } catch {
      if (!signal.aborted)
        stop(
          "Could not load local AI. Check storage, memory and model download access. Metric questions still work.",
        );
    }
  }
  async function submit(q: string) {
    if (!q.trim() || busy || mode === "loading") return;
    setQuestion(q.trim());
    setError("");
    setReply("");
    setBusy(true);
    if (mode === "ai" && session.current && model.current) {
      const { signal } = session.current;
      timer.current = window.setTimeout(
        () => stop("AI took too long. Try a shorter question."),
        180000,
      );
      try {
        const answer = await model.current.createChatCompletion(
          [
            {
              role: "system",
              content:
                "You are a concise business analyst. Use only these facts for store-specific claims. Never invent figures or causes. Say if evidence is missing. Answer in plain text. " +
                facts,
            },
            { role: "user", content: q.trim().replaceAll("<|", " ") },
          ],
          {
            nPredict: 160,
            sampling: { temp: 0.15 },
            abortSignal: signal,
            onNewToken: (_id, _piece, text) => {
              if (!signal.aborted) setReply(text);
            },
          },
        );
        if (!answer.trim()) throw Error();
        if (!signal.aborted) setReply(answer.trim());
      } catch {
        if (!signal.aborted)
          stop(
            "Local generation failed. Try a shorter prompt or return to metrics.",
          );
      } finally {
        if (!signal.aborted) {
          clearTimeout(timer.current);
          setBusy(false);
        }
      }
      return;
    }
    try {
      setReply((await ask(q.trim())).answer);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Please try again.");
    } finally {
      setBusy(false);
    }
  }
  const ai = mode === "ai";
  return (
    <article className="insights">
      <header>
        <h3>{ai ? "On-device AI" : "Ask your data"}</h3>
        <span className="insightBadge">
          {ai ? "Qwen 2.5 · local" : "Verified metrics"}
        </span>
      </header>
      <p>
        {ai
          ? "Ask for explanations or ideas. AI can make mistakes. Check its claims against the figures below."
          : "Ask in plain English about sales, orders, buyers, products or forecasts. Include a range like “last 7 days” to override the period above."}
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(prompt);
        }}
      >
        <input
          aria-label="Ask a question"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          maxLength={320}
          placeholder={
            ai
              ? "How could I improve retention?"
              : "How did sales change over the last 7 days?"
          }
        />
        <button
          className="askAction"
          disabled={busy || !prompt.trim() || mode === "loading"}
        >
          Ask <ArrowUpRight size={16} />
        </button>
      </form>
      <div className="prompts">
        {(ai
          ? ["Explain average order value", "Suggest a retention experiment"]
          : [
              "Sales",
              "Orders",
              "Customers",
              "Sales growth",
              "Top products",
              "Repeat buyers",
              "Churn risk",
              "Next day forecast",
            ]
        ).map((q) => (
          <button
            key={q}
            disabled={busy || mode === "loading"}
            onClick={() => {
              setPrompt(q);
              submit(q);
            }}
          >
            {q}
          </button>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      {(busy || reply) && (
        <div className="answerBox" aria-live="polite">
          <strong>{question}</strong>
          <p>{reply || "Working…"}</p>
        </div>
      )}
      {ai && <p>{facts}</p>}
      <div className="localAI">
        <h3>
          <Sparkles size={18} />{" "}
          {ai ? "On-device session" : "Optional AI assistant"}
        </h3>
        <p>
          {ai
            ? "Questions stay on this device. The model sees the selected period’s totals and saved forecast summary."
            : "Ask open-ended questions with a free local language model. Runs on your CPU. The first download is about 491 MB from Hugging Face. Use a recent browser with enough free storage and memory. No API key required."}
        </p>
        {mode === "loading" && <p role="status">Loading model · {progress}%</p>}
        {mode === "metrics" ? (
          <button disabled={busy} onClick={enable}>
            Enable local AI
          </button>
        ) : (
          <button onClick={() => stop()}>
            {ai ? "Return to metrics" : "Cancel download"}
          </button>
        )}
      </div>
    </article>
  );
}
