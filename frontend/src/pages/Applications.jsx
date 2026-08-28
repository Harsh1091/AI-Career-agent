import { useEffect, useState, useCallback, useRef } from "react";
import api, { API_BASE } from "../lib/api";
import { useStream } from "../lib/useStream";
import { StatusBadge, PLATFORM_META } from "../components/StatusBadge";
import { toast } from "sonner";
import { Download, RotateCw, ListChecks, FileSpreadsheet, Loader2 } from "lucide-react";

const FILTERS = ["", "SUBMITTED", "ACTION_REQUIRED", "FAILED", "QUEUED", "INTERVIEW", "OFFER", "REJECTED"];
const STATUS_OPTIONS = ["SUBMITTED", "INTERVIEW", "REJECTED", "OFFER", "ACTION_REQUIRED"];

export default function Applications() {
  const [apps, setApps] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("");
  const [exporting, setExporting] = useState("");
  const timer = useRef();

  const load = useCallback(async () => {
    try {
      const params = filter ? { status: filter } : {};
      const { data } = await api.get("/v1/applications", { params });
      setApps(data.applications);
    } catch { toast.error("Failed to load applications"); }
    finally { setLoading(false); }
  }, [filter]);

  useEffect(() => {
    load();
    timer.current = setInterval(load, 6000); // slow fallback for manual status changes
    return () => clearInterval(timer.current);
  }, [load]);

  useStream((d) => {
    const st = d.automation?.status;
    if (st === "running" || d.control?.paused) load(); // refresh live during a run
  });

  const retry = async (id) => {
    try { await api.post(`/v1/applications/${id}/retry`); toast.success("Retry triggered"); load(); }
    catch (e) { toast.error(e.response?.data?.detail || "Retry failed"); }
  };

  const changeStatus = async (id, status) => {
    try { await api.patch(`/v1/applications/${id}/status`, { status }); toast.success("Status updated"); load(); }
    catch { toast.error("Update failed"); }
  };

  const exportFile = async (format) => {
    setExporting(format);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API_BASE}/v1/export/applications?format=${format}`, { headers: { Authorization: `Bearer ${token}` } });
      if (!res.ok) throw new Error();
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `applications.${format}`; a.click();
      URL.revokeObjectURL(url);
      toast.success(`Exported applications.${format}`);
    } catch { toast.error("Export failed"); }
    finally { setExporting(""); }
  };

  return (
    <div className="max-w-6xl mx-auto px-6 lg:px-8 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><ListChecks className="h-3.5 w-3.5" /> Application Tracker</p>
          <h1 className="font-heading text-3xl font-bold tracking-tight mt-2">Applications</h1>
          <p className="text-zinc-400 mt-1">{apps.length} applications · updates live as the queue runs</p>
        </div>
        <div className="flex gap-2">
          <button data-testid="export-xlsx" onClick={() => exportFile("xlsx")} disabled={exporting} className="inline-flex items-center gap-2 bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/25 font-medium px-4 py-2.5 rounded-full transition-colors">
            {exporting === "xlsx" ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileSpreadsheet className="h-4 w-4" />} Export Excel
          </button>
          <button data-testid="export-csv" onClick={() => exportFile("csv")} disabled={exporting} className="inline-flex items-center gap-2 bg-white/5 border border-white/10 hover:bg-white/10 text-white font-medium px-4 py-2.5 rounded-full transition-colors">
            {exporting === "csv" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />} CSV
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 mb-5">
        {FILTERS.map((f) => (
          <button key={f} data-testid={`filter-${f || "all"}`} onClick={() => setFilter(f)}
            className={`text-xs font-medium px-3 py-1.5 rounded-full border transition-colors ${filter === f ? "bg-indigo-500/15 text-indigo-300 border-indigo-500/30" : "bg-white/5 text-zinc-400 border-white/10 hover:bg-white/10"}`}>
            {f ? f.replace("_", " ") : "All"}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="space-y-3">{Array.from({ length: 5 }).map((_, i) => <div key={i} className="h-16 rounded-xl skeleton" />)}</div>
      ) : apps.length === 0 ? (
        <div className="surface rounded-2xl p-16 text-center" data-testid="apps-empty">
          <ListChecks className="h-10 w-10 text-zinc-600 mx-auto mb-4" />
          <h3 className="font-heading font-semibold text-lg">No applications yet</h3>
          <p className="text-zinc-400 mt-1">Start automation from the dashboard to populate your tracker.</p>
        </div>
      ) : (
        <div className="surface rounded-2xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-zinc-500 border-b border-white/5">
                  {["Company", "Role", "Platform", "Match", "Applied", "Status", "Next Action"].map((h) => (
                    <th key={h} className="px-4 py-3 font-medium text-xs uppercase tracking-wider">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {apps.map((a) => (
                  <tr key={a.id} data-testid={`app-row-${a.id}`} className="border-b border-white/5 hover:bg-white/[0.02] transition-colors">
                    <td className="px-4 py-3 font-medium text-white">{a.company}</td>
                    <td className="px-4 py-3 text-zinc-300">{a.title}</td>
                    <td className="px-4 py-3">
                      <span className="text-xs" style={{ color: PLATFORM_META[a.platform]?.color }}>{PLATFORM_META[a.platform]?.label || a.platform}</span>
                    </td>
                    <td className="px-4 py-3 font-mono text-zinc-300">{a.match_score}%</td>
                    <td className="px-4 py-3 text-zinc-500 text-xs">{a.applied_at ? a.applied_at.slice(0, 10) : "—"}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        {(a.status === "FAILED" || a.status === "ACTION_REQUIRED") && (
                          <button data-testid={`retry-${a.id}`} onClick={() => retry(a.id)} className="inline-flex items-center gap-1 text-xs px-2.5 py-1.5 rounded-lg bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 hover:bg-indigo-500/25 transition-colors">
                            <RotateCw className="h-3 w-3" /> Retry
                          </button>
                        )}
                        <select data-testid={`status-select-${a.id}`} value="" onChange={(e) => e.target.value && changeStatus(a.id, e.target.value)}
                          className="text-xs bg-black border border-white/10 rounded-lg px-2 py-1.5 text-zinc-400">
                          <option value="">Update…</option>
                          {STATUS_OPTIONS.map((s) => <option key={s} value={s}>{s}</option>)}
                        </select>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
