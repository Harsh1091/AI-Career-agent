import { MatchRing } from "./MatchRing";
import { PLATFORM_META } from "./StatusBadge";
import { MapPin, Building2, Clock, IndianRupee, ExternalLink, Check, Plus } from "lucide-react";

function money(min, max) {
  if (!min && !max) return "Not disclosed";
  const f = (n) => (n >= 100000 ? `${(n / 100000).toFixed(1)}L` : `${n}`);
  return `₹${f(min)} - ${f(max)}`;
}

export function JobCard({ job, onView }) {
  const meta = PLATFORM_META[job.platform] || { label: job.platform, color: "#71717A" };
  return (
    <div data-testid={`job-card-${job.external_id}`} className="surface surface-hover rounded-2xl p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-[10px] uppercase tracking-[0.15em] font-semibold px-2 py-0.5 rounded-md border"
              style={{ color: meta.color, borderColor: `${meta.color}55`, background: `${meta.color}18` }}>
              {meta.label}
            </span>
            <span className="text-[10px] uppercase tracking-[0.15em] text-zinc-600 font-semibold px-2 py-0.5 rounded-md border border-white/10">Demo</span>
          </div>
          <h3 className="font-heading font-semibold text-white text-lg truncate">{job.title}</h3>
          <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-zinc-400">
            <span className="flex items-center gap-1.5"><Building2 className="h-3.5 w-3.5" />{job.company}</span>
            <span className="flex items-center gap-1.5"><MapPin className="h-3.5 w-3.5" />{job.location}</span>
            <span className="flex items-center gap-1.5"><Clock className="h-3.5 w-3.5" />{job.posted_days_ago}d ago</span>
          </div>
        </div>
        <MatchRing score={job.match_score} />
      </div>

      <div className="mt-4 flex items-center gap-1.5 text-sm text-zinc-300">
        <IndianRupee className="h-3.5 w-3.5 text-zinc-500" />{money(job.salary_min, job.salary_max)}
        {job.remote && <span className="ml-2 capitalize text-xs px-2 py-0.5 rounded bg-white/5 text-zinc-400">{job.remote}</span>}
      </div>

      {job.matched_skills?.length > 0 && (
        <div className="mt-4">
          <p className="text-[11px] uppercase tracking-wider text-emerald-500/80 font-semibold mb-1.5">Matched</p>
          <div className="flex flex-wrap gap-1.5">
            {job.matched_skills.slice(0, 6).map((s) => (
              <span key={s} className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-md bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                <Check className="h-3 w-3" />{s}
              </span>
            ))}
          </div>
        </div>
      )}
      {job.missing_skills?.length > 0 && (
        <div className="mt-3">
          <p className="text-[11px] uppercase tracking-wider text-amber-500/80 font-semibold mb-1.5">Missing</p>
          <div className="flex flex-wrap gap-1.5">
            {job.missing_skills.slice(0, 5).map((s) => (
              <span key={s} className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-md bg-amber-500/10 text-amber-300 border border-amber-500/20">
                <Plus className="h-3 w-3" />{s}
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="mt-5 flex items-center gap-2">
        <button data-testid={`view-job-${job.external_id}`} onClick={() => onView?.(job)}
          className="flex-1 flex items-center justify-center gap-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 text-white text-sm font-medium py-2.5 transition-colors">
          View Details
        </button>
        <a data-testid={`external-job-${job.external_id}`} href={job.url} target="_blank" rel="noreferrer"
          className="rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 text-zinc-300 p-2.5 transition-colors">
          <ExternalLink className="h-4 w-4" />
        </a>
      </div>
    </div>
  );
}
