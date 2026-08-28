import { useEffect, useState, useCallback, useRef } from "react";
import api, { formatApiError } from "../lib/api";
import { useStream } from "../lib/useStream";
import { StatusBadge, PLATFORM_META } from "../components/StatusBadge";
import { toast } from "sonner";
import { Bot, Play, Pause, Square, Loader2, ShieldCheck, ScrollText } from "lucide-react";

export default function Automation() {
  const [status, setStatus] = useState(null);
  const [queue, setQueue] = useState([]);
  const [connectors, setConnectors] = useState([]);
  const [logs, setLogs] = useState([]);
  const [busy, setBusy] = useState("");
  const timer = useRef();

  const load = useCallback(async () => {
    try {
      const [s, apps, logsRes] = await Promise.all([
        api.get("/v1/automation/status"),
        api.get("/v1/applications"),
        api.get("/v1/audit-log", { params: { limit: 20 } }),
      ]);
      setStatus(s.data);
      setQueue(apps.data.applications.slice(0, 15));
      setLogs(logsRes.data.logs);
    } catch {}
  }, []);

  useEffect(() => {
    load();
    api.get("/v1/connectors").then((r) => setConnectors(r.data.connectors)).catch(() => {});
  }, [load]);

  useStream((d) => {
    setStatus({ discovery: d.discovery, automation: d.automation, control: d.control });
    load(); // refresh live queue + audit log
  });

  const auto = status?.automation;
  const running = auto?.status === "running";
  const paused = auto?.status === "paused" || status?.control?.paused;

  const act = async (path, label, msg) => {
    setBusy(label);
    try { await api.post(path); toast.success(msg); await load(); }
    catch (err) { toast.error(formatApiError(err.response?.data?.detail)); }
    finally { setBusy(""); }
  };

  return (
    <div className="max-w-6xl mx-auto px-6 lg:px-8 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><Bot className="h-3.5 w-3.5" /> AI Agent</p>
          <h1 className="font-heading text-3xl font-bold tracking-tight mt-2">Automation</h1>
          <p className="text-zinc-400 mt-1">Control the agent and watch the application queue in real time.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span data-testid="automation-status-pill" className={`inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-full border capitalize ${running ? "bg-indigo-500/15 text-indigo-300 border-indigo-500/30" : paused ? "bg-amber-500/15 text-amber-300 border-amber-500/30" : "bg-white/5 text-zinc-400 border-white/10"}`}>
            {running && <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 animate-pulse" />}
            {paused ? "paused" : (auto?.status || "idle")}
          </span>
          {!running && !paused && (
            <button data-testid="auto-start" onClick={() => act("/v1/automation/start", "start", "Automation started")} disabled={busy} className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-4 py-2.5 rounded-full transition-colors disabled:opacity-60">
              {busy === "start" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Bot className="h-4 w-4" />} Start Automation
            </button>
          )}
          {running && (
            <button data-testid="auto-pause" onClick={() => act("/v1/automation/pause", "pause", "Paused")} className="inline-flex items-center gap-2 bg-amber-500/15 border border-amber-500/30 text-amber-300 hover:bg-amber-500/25 font-medium px-4 py-2.5 rounded-full transition-colors">
              <Pause className="h-4 w-4" /> PAUSE AI AGENT
            </button>
          )}
          {paused && (
            <button data-testid="auto-resume" onClick={() => act("/v1/automation/resume", "resume", "Resumed")} className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-4 py-2.5 rounded-full transition-colors">
              <Play className="h-4 w-4" /> Resume
            </button>
          )}
          {(running || paused) && (
            <button data-testid="auto-stop" onClick={() => act("/v1/automation/stop", "stop", "Stopped")} className="inline-flex items-center gap-2 bg-red-500/10 border border-red-500/30 text-red-300 hover:bg-red-500/20 font-medium px-4 py-2.5 rounded-full transition-colors">
              <Square className="h-4 w-4" /> Stop
            </button>
          )}
        </div>
      </div>

      {/* counters */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        {[["Queued", auto?.queued], ["Submitted", auto?.submitted], ["Action Required", auto?.action_required], ["Failed", auto?.failed]].map(([l, v]) => (
          <div key={l} className="surface rounded-2xl p-5">
            <p className="text-sm text-zinc-400">{l}</p>
            <p className="font-mono text-3xl font-semibold text-white mt-2">{v ?? 0}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        {/* queue */}
        <div className="lg:col-span-2 surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4">Application Queue</h3>
          {queue.length === 0 ? (
            <p className="text-sm text-zinc-500 py-8 text-center">Queue is empty. Start automation to populate it.</p>
          ) : (
            <div className="space-y-2">
              {queue.map((a, i) => (
                <div key={a.id} data-testid={`queue-item-${a.id}`} className="flex items-center gap-4 rounded-xl bg-white/[0.02] border border-white/5 p-3 animate-fade-up">
                  <span className="font-mono text-xs text-zinc-600 w-10">#{String(i + 1).padStart(3, "0")}</span>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-white truncate">{a.company} · <span className="text-zinc-400">{a.title}</span></p>
                    <p className="text-xs" style={{ color: PLATFORM_META[a.platform]?.color }}>{PLATFORM_META[a.platform]?.label}</p>
                  </div>
                  <span className="font-mono text-sm text-zinc-300">{a.match_score}%</span>
                  <StatusBadge status={a.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* connectors + audit */}
        <div className="space-y-5">
          <div className="surface rounded-2xl p-6">
            <h3 className="font-heading font-semibold mb-4 flex items-center gap-2"><ShieldCheck className="h-4 w-4 text-indigo-400" /> Connectors</h3>
            <div className="space-y-2.5">
              {connectors.map((c) => (
                <div key={c.platform} className="flex items-center justify-between text-sm">
                  <span className="capitalize text-zinc-300" style={{ color: PLATFORM_META[c.platform]?.color }}>{PLATFORM_META[c.platform]?.label || c.platform}</span>
                  <span className={`text-xs px-2 py-0.5 rounded-full border ${c.supports_submission ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/20" : "bg-orange-500/10 text-orange-300 border-orange-500/20"}`}>
                    {c.supports_submission ? "Auto-apply" : "Manual"}
                  </span>
                </div>
              ))}
            </div>
            <p className="text-[11px] text-zinc-600 mt-4 leading-relaxed">We never bypass CAPTCHA/MFA. Manual platforms pause as Action Required.</p>
          </div>

          <div className="surface rounded-2xl p-6">
            <h3 className="font-heading font-semibold mb-4 flex items-center gap-2"><ScrollText className="h-4 w-4 text-indigo-400" /> Audit Log</h3>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {logs.map((l) => (
                <div key={l.id} className="text-xs border-l-2 border-white/10 pl-3 py-0.5">
                  <p className="text-zinc-300">{l.action} · <span className={l.result === "SUCCESS" ? "text-emerald-400" : l.result === "FAILED" ? "text-red-400" : "text-zinc-500"}>{l.result}</span></p>
                  <p className="text-zinc-600">{l.created_at?.slice(0, 19).replace("T", " ")}</p>
                </div>
              ))}
              {logs.length === 0 && <p className="text-xs text-zinc-600">No activity yet.</p>}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
