import { useEffect, useState, useCallback, useRef } from "react";
import { useNavigate } from "react-router-dom";
import api, { formatApiError } from "../lib/api";
import { useStream } from "../lib/useStream";
import { toast } from "sonner";
import {
  Search, Bot, Pause, Play, Square, Briefcase, Target, Send, Clock,
  CalendarCheck, XCircle, Award, AlertTriangle, Loader2, ArrowRight, Sparkles,
} from "lucide-react";

const METRICS = [
  { key: "jobs_found", label: "Jobs Found", icon: Briefcase, color: "text-sky-400" },
  { key: "matches", label: "Matches", icon: Target, color: "text-indigo-400" },
  { key: "applications", label: "Applications", icon: Send, color: "text-emerald-400" },
  { key: "pending", label: "Pending", icon: Clock, color: "text-amber-400" },
  { key: "interviews", label: "Interviews", icon: CalendarCheck, color: "text-violet-400" },
  { key: "rejected", label: "Rejected", icon: XCircle, color: "text-red-400" },
  { key: "offers", label: "Offers", icon: Award, color: "text-emerald-400" },
  { key: "action_required", label: "Action Required", icon: AlertTriangle, color: "text-orange-400" },
];

function useProfileGuard() {
  const navigate = useNavigate();
  const [ok, setOk] = useState(null);
  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get("/v1/profile");
        if (!data.exists) navigate("/onboarding");
        else setOk(true);
      } catch { setOk(true); }
    })();
  }, [navigate]);
  return ok;
}

export default function Dashboard() {
  const guard = useProfileGuard();
  const [metrics, setMetrics] = useState(null);
  const [status, setStatus] = useState(null);
  const [busy, setBusy] = useState("");
  const timer = useRef();

  const load = useCallback(async () => {
    try {
      const [m, s] = await Promise.all([api.get("/v1/dashboard"), api.get("/v1/automation/status")]);
      setMetrics(m.data);
      setStatus(s.data);
    } catch {}
  }, []);

  useEffect(() => {
    load(); // initial paint
  }, [load]);

  // live updates over SSE (no polling)
  useStream((d) => {
    if (d.metrics) setMetrics(d.metrics);
    setStatus({ discovery: d.discovery, automation: d.automation, control: d.control });
  });

  const disc = status?.discovery;
  const auto = status?.automation;
  const discRunning = disc?.status === "running";
  const autoRunning = auto?.status === "running";
  const autoPaused = auto?.status === "paused" || status?.control?.paused;

  const act = async (fn, label) => {
    setBusy(label);
    try { await fn(); await load(); }
    catch (err) { toast.error(formatApiError(err.response?.data?.detail)); }
    finally { setBusy(""); }
  };

  const startSearch = () => act(async () => { await api.post("/v1/jobs/search"); toast.success("AI job search started"); }, "search");
  const startAuto = () => act(async () => { await api.post("/v1/automation/start"); toast.success("Automation started"); }, "auto");
  const pause = () => act(async () => { await api.post("/v1/automation/pause"); toast("Automation paused"); }, "pause");
  const resume = () => act(async () => { await api.post("/v1/automation/resume"); toast.success("Resumed"); }, "resume");
  const stop = () => act(async () => { await api.post("/v1/automation/stop"); toast("Automation stopped"); }, "stop");

  if (guard === null) return <div className="p-8"><div className="h-32 rounded-2xl skeleton" /></div>;

  return (
    <div className="max-w-6xl mx-auto px-6 lg:px-8 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><Sparkles className="h-3.5 w-3.5" /> Command Center</p>
          <h1 className="font-heading text-3xl font-bold tracking-tight mt-2">Dashboard</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <button data-testid="start-search-btn" onClick={startSearch} disabled={discRunning || busy}
            className="inline-flex items-center gap-2 bg-white/5 border border-white/10 hover:bg-white/10 text-white font-medium px-4 py-2.5 rounded-full transition-colors disabled:opacity-60">
            {busy === "search" || discRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            {discRunning ? "Searching…" : "Start AI Job Search"}
          </button>
          {!autoRunning && !autoPaused && (
            <button data-testid="start-automation-btn" onClick={startAuto} disabled={busy}
              className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-4 py-2.5 rounded-full transition-colors disabled:opacity-60">
              {busy === "auto" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Bot className="h-4 w-4" />} Start Automation
            </button>
          )}
          {(autoRunning || autoPaused) && (
            <>
              {autoPaused ? (
                <button data-testid="resume-automation-btn" onClick={resume} className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-4 py-2.5 rounded-full transition-colors">
                  <Play className="h-4 w-4" /> Resume
                </button>
              ) : (
                <button data-testid="pause-automation-btn" onClick={pause} className="inline-flex items-center gap-2 bg-amber-500/15 border border-amber-500/30 text-amber-300 hover:bg-amber-500/25 font-medium px-4 py-2.5 rounded-full transition-colors">
                  <Pause className="h-4 w-4" /> PAUSE AI AGENT
                </button>
              )}
              <button data-testid="stop-automation-btn" onClick={stop} className="inline-flex items-center gap-2 bg-red-500/10 border border-red-500/30 text-red-300 hover:bg-red-500/20 font-medium px-4 py-2.5 rounded-full transition-colors">
                <Square className="h-4 w-4" /> Stop
              </button>
            </>
          )}
        </div>
      </div>

      {/* metrics bento */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {METRICS.map((m, i) => (
          <div key={m.key} data-testid={`metric-${m.key}`} className="surface surface-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: `${i * 0.03}s` }}>
            <div className="flex items-center justify-between">
              <p className="text-sm text-zinc-400">{m.label}</p>
              <m.icon className={`h-4 w-4 ${m.color}`} />
            </div>
            <p className="font-mono text-4xl font-semibold mt-3 text-white">{metrics?.[m.key] ?? 0}</p>
          </div>
        ))}
      </div>

      {/* live workflow */}
      <div className="mt-6 grid gap-5 lg:grid-cols-2">
        <LivePanel title="Job Discovery" running={discRunning}
          items={[
            ["Jobs discovered", disc?.jobs_discovered ?? 0],
            ["Jobs analyzed", disc?.jobs_analyzed ?? 0],
            ["Matching threshold", disc?.jobs_matching ?? 0],
          ]}
          statusLabel={disc?.status || "idle"} testid="discovery-panel" />
        <LivePanel title="Application Queue" running={autoRunning}
          items={[
            ["Queued", auto?.queued ?? 0],
            ["Submitted", auto?.submitted ?? 0],
            ["Action required", auto?.action_required ?? 0],
            ["Failed", auto?.failed ?? 0],
          ]}
          statusLabel={autoPaused ? "paused" : (auto?.status || "idle")} testid="automation-panel" />
      </div>

      <div className="mt-6 surface rounded-2xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-heading font-semibold">Ready to go deeper?</h3>
          <p className="text-sm text-zinc-400 mt-1">Explore matched jobs, tune automation, or export your applications.</p>
        </div>
        <a href="/jobs" data-testid="goto-jobs" className="inline-flex items-center gap-2 text-indigo-400 hover:text-indigo-300 text-sm font-medium">
          Browse job discovery <ArrowRight className="h-4 w-4" />
        </a>
      </div>
    </div>
  );
}

function LivePanel({ title, running, items, statusLabel, testid }) {
  return (
    <div data-testid={testid} className="surface rounded-2xl p-6">
      <div className="flex items-center justify-between mb-5">
        <h3 className="font-heading font-semibold">{title}</h3>
        <span className={`inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full border capitalize ${running ? "bg-indigo-500/15 text-indigo-300 border-indigo-500/30" : "bg-white/5 text-zinc-400 border-white/10"}`}>
          {running && <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 animate-pulse" />}
          {statusLabel}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-4">
        {items.map(([label, val]) => (
          <div key={label} className="rounded-xl bg-white/[0.03] border border-white/5 p-4">
            <p className="text-xs text-zinc-500">{label}</p>
            <p className="font-mono text-2xl font-semibold text-white mt-1">{val}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
