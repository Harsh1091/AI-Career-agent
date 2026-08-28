import { useEffect, useState, useCallback } from "react";
import api from "../lib/api";
import { JobCard } from "../components/JobCard";
import { MatchRing } from "../components/MatchRing";
import { PLATFORM_META } from "../components/StatusBadge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../components/ui/dialog";
import { Input } from "../components/ui/input";
import { toast } from "sonner";
import { Search, SlidersHorizontal, Loader2, Briefcase, Wand2, ArrowRight } from "lucide-react";

const PLATFORMS = ["", "linkedin", "naukri", "indeed", "greenhouse", "lever"];

export default function Jobs() {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);
  const [tailor, setTailor] = useState(null);
  const [tailoring, setTailoring] = useState(false);
  const [filters, setFilters] = useState({ platform: "", remote: "", min_score: 0, role: "", posted_within: "", only_matches: false });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = { min_score: filters.min_score, sort: "match", only_matches: filters.only_matches };
      if (filters.platform) params.platform = filters.platform;
      if (filters.remote) params.remote = filters.remote;
      if (filters.role) params.role = filters.role;
      if (filters.posted_within) params.posted_within = filters.posted_within;
      const { data } = await api.get("/v1/jobs", { params });
      setJobs(data.jobs);
    } catch { toast.error("Failed to load jobs"); }
    finally { setLoading(false); }
  }, [filters]);

  useEffect(() => { load(); }, [load]);

  const runSearch = async () => {
    try { await api.post("/v1/jobs/search"); toast.success("Job search started — results appear shortly"); setTimeout(load, 2500); }
    catch { toast.error("Could not start search"); }
  };

  const openJob = (j) => { setSelected(j); setTailor(null); };

  const doTailor = async () => {
    setTailoring(true);
    try {
      const { data } = await api.post("/v1/resumes/tailor", { job_id: selected.id });
      setTailor(data);
      toast.success(`Optimized match: ${data.original_score}% → ${data.optimized_score}%`);
    } catch { toast.error("Tailoring failed"); }
    finally { setTailoring(false); }
  };

  return (
    <div className="max-w-6xl mx-auto px-6 lg:px-8 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><Briefcase className="h-3.5 w-3.5" /> Job Discovery</p>
          <h1 className="font-heading text-3xl font-bold tracking-tight mt-2">Matched jobs</h1>
          <p className="text-zinc-400 mt-1">{jobs.length} jobs · scored by the matching engine · <span className="text-zinc-500">Demo Data</span></p>
        </div>
        <button data-testid="jobs-run-search" onClick={runSearch} className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-4 py-2.5 rounded-full transition-colors">
          <Search className="h-4 w-4" /> Run AI Search
        </button>
      </div>

      {/* filters */}
      <div className="surface rounded-2xl p-4 mb-6 flex flex-wrap items-center gap-3">
        <SlidersHorizontal className="h-4 w-4 text-zinc-500" />
        <select data-testid="filter-platform" value={filters.platform} onChange={(e) => setFilters({ ...filters, platform: e.target.value })} className="rounded-lg bg-black border border-white/10 text-white text-sm px-3 py-2">
          {PLATFORMS.map((p) => <option key={p} value={p}>{p ? PLATFORM_META[p].label : "All platforms"}</option>)}
        </select>
        <select data-testid="filter-remote" value={filters.remote} onChange={(e) => setFilters({ ...filters, remote: e.target.value })} className="rounded-lg bg-black border border-white/10 text-white text-sm px-3 py-2">
          <option value="">Any location type</option>
          {["remote", "hybrid", "onsite"].map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
        <select data-testid="filter-posted" value={filters.posted_within} onChange={(e) => setFilters({ ...filters, posted_within: e.target.value })} className="rounded-lg bg-black border border-white/10 text-white text-sm px-3 py-2">
          <option value="">Any date</option>
          <option value="24h">24 hours</option><option value="3d">3 days</option><option value="7d">7 days</option><option value="30d">30 days</option>
        </select>
        <Input data-testid="filter-role" value={filters.role} onChange={(e) => setFilters({ ...filters, role: e.target.value })} placeholder="Role keyword" className="w-40 bg-black border-white/10 text-white" />
        <div className="flex items-center gap-2 text-sm text-zinc-400">
          Min match
          <input data-testid="filter-score" type="range" min="0" max="90" step="10" value={filters.min_score} onChange={(e) => setFilters({ ...filters, min_score: parseInt(e.target.value) })} className="accent-indigo-500" />
          <span className="font-mono text-white w-10">{filters.min_score}%</span>
        </div>
        <label className="flex items-center gap-2 text-sm text-zinc-400 cursor-pointer">
          <input data-testid="filter-eligible" type="checkbox" checked={filters.only_matches} onChange={(e) => setFilters({ ...filters, only_matches: e.target.checked })} className="accent-indigo-500" />
          Eligible only
        </label>
      </div>

      {loading ? (
        <div className="grid md:grid-cols-2 gap-5">{Array.from({ length: 4 }).map((_, i) => <div key={i} className="h-64 rounded-2xl skeleton" />)}</div>
      ) : jobs.length === 0 ? (
        <div className="surface rounded-2xl p-16 text-center" data-testid="jobs-empty">
          <Briefcase className="h-10 w-10 text-zinc-600 mx-auto mb-4" />
          <h3 className="font-heading font-semibold text-lg">No jobs yet</h3>
          <p className="text-zinc-400 mt-1">Run the AI job search to discover and score jobs.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {jobs.map((job) => <JobCard key={job.id} job={job} onView={openJob} />)}
        </div>
      )}

      <Dialog open={!!selected} onOpenChange={(o) => !o && setSelected(null)}>
        <DialogContent className="bg-zinc-950 border-white/10 text-white max-w-2xl max-h-[85vh] overflow-y-auto">
          {selected && (
            <>
              <DialogHeader>
                <DialogTitle className="font-heading text-2xl">{selected.title}</DialogTitle>
              </DialogHeader>
              <div className="flex items-start justify-between gap-4">
                <div className="text-sm text-zinc-400">
                  <p>{selected.company} · {selected.location}</p>
                  <p className="mt-1 capitalize">{PLATFORM_META[selected.platform]?.label} · {selected.remote} · {selected.posted_days_ago}d ago</p>
                </div>
                <MatchRing score={selected.match_score} size={72} />
              </div>
              {selected.breakdown && (
                <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {Object.entries(selected.breakdown).map(([k, v]) => (
                    <div key={k} className="rounded-xl bg-white/[0.03] border border-white/5 p-3">
                      <p className="text-[11px] uppercase tracking-wider text-zinc-500 capitalize">{k}</p>
                      <p className="font-mono text-lg font-semibold mt-0.5">{v}%</p>
                    </div>
                  ))}
                </div>
              )}
              <p className="mt-4 text-sm text-zinc-300 leading-relaxed">{selected.description}</p>
              {selected.explanation && <p className="mt-3 text-sm text-indigo-300 bg-indigo-500/10 border border-indigo-500/20 rounded-xl p-3">{selected.explanation}</p>}
              <div className="mt-5 grid grid-cols-2 gap-4">
                {selected.matched_skills?.length > 0 && (
                  <div>
                    <p className="text-xs uppercase tracking-wider text-emerald-500/80 font-semibold mb-2">Matched skills</p>
                    <div className="flex flex-wrap gap-1.5">{selected.matched_skills.map((s) => <span key={s} className="text-xs px-2 py-1 rounded-md bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">{s}</span>)}</div>
                  </div>
                )}
                {selected.missing_skills?.length > 0 && (
                  <div>
                    <p className="text-xs uppercase tracking-wider text-amber-500/80 font-semibold mb-2">Missing skills</p>
                    <div className="flex flex-wrap gap-1.5">{selected.missing_skills.map((s) => <span key={s} className="text-xs px-2 py-1 rounded-md bg-amber-500/10 text-amber-300 border border-amber-500/20">{s}</span>)}</div>
                  </div>
                )}
              </div>

              <div className="mt-6 border-t border-white/10 pt-5">
                <div className="flex items-center justify-between gap-4 flex-wrap">
                  <div>
                    <p className="font-heading font-semibold text-white flex items-center gap-2"><Wand2 className="h-4 w-4 text-indigo-400" /> AI Tailored Resume</p>
                    <p className="text-xs text-zinc-500 mt-1">Rewrite your resume for this role to lift the match score.</p>
                  </div>
                  <button data-testid="tailor-resume-btn" onClick={doTailor} disabled={tailoring}
                    className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-sm font-medium px-4 py-2.5 rounded-full transition-colors">
                    {tailoring ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />} Tailor Resume
                  </button>
                </div>
                {tailor && (
                  <div className="mt-4 animate-fade-up" data-testid="tailor-result">
                    <div className="flex items-center gap-3 mb-3 text-sm">
                      <span className="font-mono px-2.5 py-1 rounded-lg bg-white/5 border border-white/10 text-zinc-300">{tailor.original_score}%</span>
                      <ArrowRight className="h-4 w-4 text-zinc-500" />
                      <span className="font-mono px-2.5 py-1 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">{tailor.optimized_score}%</span>
                      {tailor.optimized_score > tailor.original_score && <span className="text-xs text-emerald-400">+{tailor.optimized_score - tailor.original_score}% match</span>}
                    </div>
                    <pre className="whitespace-pre-wrap text-sm text-zinc-300 bg-black/40 border border-white/10 rounded-xl p-4 max-h-64 overflow-y-auto font-sans">{tailor.tailored_resume}</pre>
                  </div>
                )}
              </div>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
