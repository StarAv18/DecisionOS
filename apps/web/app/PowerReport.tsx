"use client";
import { useEffect, useRef, useState } from "react";
import { ChartColumnBig } from "lucide-react";

type State = "loading" | "ready" | "unconfigured" | "error" | "sign_in";
export default function PowerReport({ settings }: { settings: () => void }) {
  const node = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<State>("loading");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const host = node.current!;
    const controller = new AbortController();
    let disposed = false,
      renewal: number,
      reset: (() => void) | undefined;
    setState("loading");
    const fail = () => {
      if (!disposed) {
        setState("error");
        dispose();
      }
    };
    const timeout = window.setTimeout(fail, 45000);
    function dispose() {
      disposed = true;
      controller.abort();
      clearTimeout(timeout);
      clearTimeout(renewal);
      reset?.();
    }
    async function token() {
      const res = await fetch("/api/v1/powerbi/embed", {
        method: "POST",
        headers: { "X-Decision": "1", "Content-Type": "application/json" },
        body: "{}",
        signal: controller.signal,
        cache: "no-store",
      });
      if (!res.ok) throw Error("Report unavailable");
      return res.json();
    }
    async function load() {
      const data = await token();
      if (disposed) return;
      if (data.status === "unconfigured" || data.status === "sign_in") {
        clearTimeout(timeout);
        setState(data.status);
        return;
      }
      if (data.status !== "ready") throw Error();
      const { models } = await import("powerbi-client");
      if (disposed) return;
      const sdk = window.powerbi;
      reset = () => sdk.reset(host);
      const report = sdk.embed(host, {
        type: "report",
        id: data.reportId,
        embedUrl: data.embedUrl,
        accessToken: data.accessToken,
        tokenType: models.TokenType.Embed,
        permissions: models.Permissions.Read,
        viewMode: models.ViewMode.View,
        settings: {
          panes: { filters: { visible: false } },
          layoutType: matchMedia("(max-width:650px)").matches
            ? models.LayoutType.MobilePortrait
            : models.LayoutType.Master,
        },
      });
      report.on("loaded", () => {
        if (!disposed) {
          clearTimeout(timeout);
          setState("ready");
        }
      });
      report.on("error", fail);
      function schedule(expiry: string) {
        const delay = Date.parse(expiry) - Date.now() - 90000;
        if (!Number.isFinite(delay) || delay < 1000) return fail();
        renewal = window.setTimeout(async () => {
          try {
            const next = await token();
            if (disposed) return;
            if (next.status !== "ready" || next.reportId !== data.reportId)
              throw Error();
            await report.setAccessToken(next.accessToken);
            if (!disposed) schedule(next.expiration);
          } catch {
            fail();
          }
        }, delay);
      }
      schedule(data.expiration);
    }
    load().catch(fail);
    return dispose;
  }, [attempt]);
  return (
    <article className="reportPanel">
      {state !== "ready" && (
        <div role="status" className="biMessage">
          <ChartColumnBig size={36} />
          <h3>
            {
              {
                loading: "Opening secure report…",
                error: "Couldn’t open Power BI",
                unconfigured: "Power BI isn’t connected",
                sign_in: "Sign in to open this report",
              }[state]
            }
          </h3>
          {state === "unconfigured" && (
            <p>
              Connect a private report in the server settings. Sales and
              forecast analysis are available in the other tabs.
            </p>
          )}
          {state === "error" && (
            <>
              <p>
                Check your session or ask the workspace owner to verify report
                access.
              </p>
              <button onClick={() => retry((v) => v + 1)}>Try again</button>
            </>
          )}
          {state === "sign_in" && (
            <>
              <p>Temporary demo sessions cannot access private reports.</p>
              <button onClick={settings}>Open settings</button>
            </>
          )}
        </div>
      )}
      <div
        ref={node}
        className="biFrame"
        hidden={state !== "ready" && state !== "loading"}
        aria-label="Embedded Power BI report"
      />
    </article>
  );
}
