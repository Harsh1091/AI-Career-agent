import { Sparkles } from "lucide-react";

export function Logo({ size = "md", withText = true }) {
  const dim = size === "sm" ? "h-7 w-7" : size === "lg" ? "h-10 w-10" : "h-8 w-8";
  return (
    <div className="flex items-center gap-2.5" data-testid="app-logo">
      <div className={`${dim} rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-700 grid place-items-center shadow-lg shadow-indigo-900/40`}>
        <Sparkles className="h-1/2 w-1/2 text-white" strokeWidth={2.2} />
      </div>
      {withText && (
        <span className="font-heading font-bold tracking-tight text-lg text-white">
          Career<span className="text-indigo-400">Agent</span>
        </span>
      )}
    </div>
  );
}
