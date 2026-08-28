import { useEffect, useState } from "react";
import api from "../lib/api";
import { Brain, TrendingUp, Target, Route, Zap } from "lucide-react";

export default function CareerIntelligence() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    api.get("/v1/career-intelligence").then((r) => setData(r.data)).catch(() => setError(true));
  }, []);

  if (error) return <div className="p-8"><div className="surface rounded-2xl p-12 text-center text-zinc-400">Upload a resume to unlock career intelligence.</div></div>;
  if (!data) return <div className="p-8"><div className="h-40 rounded-2xl skeleton" /></div>;

  return (
    <div className="max-w-6xl mx-auto px-6 lg:px-8 py-8">
      <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><Brain className="h-3.5 w-3.5" /> Career Intelligence</p>
      <h1 className="font-heading text-3xl font-bold tracking-tight mt-2 mb-2">Where you stand</h1>
      <p className="text-zinc-400 mb-8">Current profile: <span className="text-white font-medium">{data.current_role}</span></p>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4 flex items-center gap-2 text-emerald-400"><Zap className="h-4 w-4" /> Skill Strengths</h3>
          <div className="flex flex-wrap gap-2">
            {data.strengths?.map((s) => <span key={s} className="text-sm px-3 py-1.5 rounded-lg bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">{s}</span>)}
            {(!data.strengths || data.strengths.length === 0) && <p className="text-sm text-zinc-600">Add skills to your profile.</p>}
          </div>
        </div>

        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4 flex items-center gap-2 text-amber-400"><Target className="h-4 w-4" /> Skill Gaps</h3>
          <div className="space-y-2">
            {data.skill_gaps?.map((g) => (
              <div key={g.name} className="flex items-center justify-between text-sm">
                <span className="text-zinc-300">{g.name}</span>
                <span className="text-xs text-amber-400/80 font-mono">wanted in {g.demand} jobs</span>
              </div>
            ))}
            {(!data.skill_gaps || data.skill_gaps.length === 0) && <p className="text-sm text-zinc-600">No gaps detected — nice!</p>}
          </div>
        </div>

        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4 flex items-center gap-2 text-indigo-400"><TrendingUp className="h-4 w-4" /> Most In-Demand</h3>
          <div className="flex flex-wrap gap-2">
            {data.most_demanded?.map((d) => <span key={d.name} className="text-xs px-2.5 py-1.5 rounded-lg bg-white/5 text-zinc-300 border border-white/10">{d.name} · {d.count}</span>)}
          </div>
          <div className="mt-5">
            <p className="text-xs uppercase tracking-wider text-zinc-500 mb-2">Recommended to learn next</p>
            <div className="flex flex-wrap gap-2">
              {data.recommended_skills?.map((s) => <span key={s} className="text-sm px-3 py-1.5 rounded-lg bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">{s}</span>)}
            </div>
          </div>
        </div>

        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4 flex items-center gap-2 text-violet-400"><Route className="h-4 w-4" /> Potential Career Paths</h3>
          <div className="space-y-2">
            {data.career_paths?.map((p, i) => (
              <div key={p} className="flex items-center gap-3 rounded-xl bg-white/[0.02] border border-white/5 p-3">
                <span className="h-7 w-7 rounded-lg bg-violet-500/15 text-violet-300 grid place-items-center text-xs font-mono">{i + 1}</span>
                <span className="text-sm text-zinc-300">{p}</span>
              </div>
            ))}
          </div>
          <div className="mt-5">
            <p className="text-xs uppercase tracking-wider text-zinc-500 mb-2">Top roles for you</p>
            <div className="flex flex-wrap gap-2">
              {data.top_roles_for_you?.map((r) => <span key={r.name} className="text-xs px-2.5 py-1.5 rounded-lg bg-white/5 text-zinc-300 border border-white/10">{r.name}</span>)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
