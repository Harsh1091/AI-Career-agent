const MAP = {
  DISCOVERED: { label: "Discovered", cls: "bg-zinc-500/15 text-zinc-300 border-zinc-500/20" },
  MATCHED: { label: "Matched", cls: "bg-indigo-500/15 text-indigo-300 border-indigo-500/20" },
  QUEUED: { label: "Queued", cls: "bg-sky-500/15 text-sky-300 border-sky-500/20" },
  PREPARING: { label: "Preparing", cls: "bg-amber-500/15 text-amber-300 border-amber-500/20" },
  READY: { label: "Ready", cls: "bg-cyan-500/15 text-cyan-300 border-cyan-500/20" },
  SUBMITTING: { label: "Submitting", cls: "bg-amber-500/15 text-amber-300 border-amber-500/20" },
  SUBMITTED: { label: "Submitted", cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/20" },
  FAILED: { label: "Failed", cls: "bg-red-500/15 text-red-300 border-red-500/20" },
  ACTION_REQUIRED: { label: "Action Required", cls: "bg-orange-500/15 text-orange-300 border-orange-500/20" },
  REJECTED: { label: "Rejected", cls: "bg-red-500/15 text-red-300 border-red-500/20" },
  INTERVIEW: { label: "Interview", cls: "bg-violet-500/15 text-violet-300 border-violet-500/20" },
  OFFER: { label: "Offer", cls: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30" },
};

export function StatusBadge({ status }) {
  const s = MAP[status] || { label: status, cls: "bg-zinc-500/15 text-zinc-300 border-zinc-500/20" };
  return (
    <span data-testid={`status-badge-${status}`} className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${s.cls}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {s.label}
    </span>
  );
}

export const PLATFORM_META = {
  linkedin: { label: "LinkedIn", color: "#0A66C2" },
  naukri: { label: "Naukri", color: "#4A90E2" },
  indeed: { label: "Indeed", color: "#2557A7" },
  greenhouse: { label: "Greenhouse", color: "#2E9E4F" },
  lever: { label: "Lever", color: "#6E56CF" },
  mock: { label: "Mock", color: "#71717A" },
};
