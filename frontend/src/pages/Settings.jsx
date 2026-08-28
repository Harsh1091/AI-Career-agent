import { useEffect, useState } from "react";
import api, { formatApiError } from "../lib/api";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Switch } from "../components/ui/switch";
import { toast } from "sonner";
import { Settings as SettingsIcon, Save, Loader2, X, Plus } from "lucide-react";

const THRESHOLDS = [40, 50, 60, 70, 80, 90];
const WINDOWS = [["24h", "24 hours"], ["3d", "3 days"], ["7d", "7 days"], ["30d", "30 days"]];

function CompanyTags({ label, values, onChange, testid }) {
  const [draft, setDraft] = useState("");
  return (
    <div>
      <Label className="text-zinc-400 text-xs uppercase tracking-wider">{label}</Label>
      <div className="mt-2 flex flex-wrap gap-1.5 mb-2">
        {(values || []).map((v) => (
          <span key={v} className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-md bg-white/5 text-zinc-300 border border-white/10">
            {v}<button data-testid={`rm-${testid}-${v}`} onClick={() => onChange(values.filter((x) => x !== v))}><X className="h-3 w-3" /></button>
          </span>
        ))}
      </div>
      <div className="flex gap-2">
        <Input data-testid={`in-${testid}`} value={draft} onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); if (draft.trim()) onChange([...(values || []), draft.trim()]); setDraft(""); } }}
          placeholder="Type and press Enter" className="bg-black border-white/10 text-white" />
        <button data-testid={`add-${testid}`} onClick={() => { if (draft.trim()) { onChange([...(values || []), draft.trim()]); setDraft(""); } }} className="px-3 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 text-white"><Plus className="h-4 w-4" /></button>
      </div>
    </div>
  );
}

export default function Settings() {
  const [s, setS] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get("/v1/settings").then((r) => setS(r.data.settings)).catch(() => toast.error("Failed to load settings")).finally(() => setLoading(false));
  }, []);

  const save = async () => {
    setSaving(true);
    try { await api.patch("/v1/settings", s); toast.success("Settings saved"); }
    catch (err) { toast.error(formatApiError(err.response?.data?.detail)); }
    finally { setSaving(false); }
  };

  if (loading || !s) return <div className="p-8"><div className="h-40 rounded-2xl skeleton" /></div>;
  const set = (k, v) => setS({ ...s, [k]: v });

  const Toggle = ({ k, label, desc }) => (
    <div className="flex items-center justify-between py-3">
      <div><p className="text-sm font-medium text-white">{label}</p><p className="text-xs text-zinc-500">{desc}</p></div>
      <Switch data-testid={`toggle-${k}`} checked={s[k]} onCheckedChange={(v) => set(k, v)} />
    </div>
  );

  return (
    <div className="max-w-4xl mx-auto px-6 lg:px-8 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><SettingsIcon className="h-3.5 w-3.5" /> Automation Settings</p>
          <h1 className="font-heading text-3xl font-bold tracking-tight mt-2">Settings</h1>
        </div>
        <button data-testid="save-settings" onClick={save} disabled={saving} className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white font-medium px-5 py-2.5 rounded-full transition-colors">
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Save
        </button>
      </div>

      <div className="space-y-5">
        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4">Matching</h3>
          <Label className="text-zinc-400 text-xs uppercase tracking-wider">Minimum match score</Label>
          <div className="mt-3 flex flex-wrap gap-2">
            {THRESHOLDS.map((t) => (
              <button key={t} data-testid={`threshold-${t}`} onClick={() => set("min_match_score", t)}
                className={`px-4 py-2 rounded-full text-sm font-mono font-medium border transition-colors ${s.min_match_score === t ? "bg-indigo-600 text-white border-indigo-500" : "bg-white/5 text-zinc-400 border-white/10 hover:bg-white/10"}`}>
                {t}%
              </button>
            ))}
          </div>
        </div>

        <div className="surface rounded-2xl p-6 divide-y divide-white/5">
          <h3 className="font-heading font-semibold mb-2">Automation</h3>
          <Toggle k="automation_on" label="Automation enabled" desc="Master switch for the AI agent." />
          <Toggle k="auto_cover_letter" label="Auto-generate cover letter" desc="AI writes a tailored cover letter per application." />
          <Toggle k="auto_tailored_resume" label="Auto-generate tailored resume" desc="Optimize resume per job (coming soon)." />
        </div>

        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4">Safety Limits</h3>
          <div className="grid sm:grid-cols-2 gap-5">
            <div>
              <Label className="text-zinc-400 text-xs uppercase tracking-wider">Apply only to jobs posted within</Label>
              <select data-testid="posted-within" value={s.posted_within} onChange={(e) => set("posted_within", e.target.value)} className="mt-2 w-full rounded-lg bg-black border border-white/10 text-white text-sm px-3 py-2.5">
                {WINDOWS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </div>
            <div>
              <Label className="text-zinc-400 text-xs uppercase tracking-wider">Max applications per day</Label>
              <Input data-testid="max-per-day" type="number" min="1" max="200" value={s.max_applications_per_day} onChange={(e) => set("max_applications_per_day", parseInt(e.target.value) || 1)} className="mt-2 bg-black border-white/10 text-white" />
            </div>
          </div>
        </div>

        <div className="surface rounded-2xl p-6 space-y-5">
          <h3 className="font-heading font-semibold">Company Preferences</h3>
          <CompanyTags label="Preferred companies" testid="preferred" values={s.preferred_companies} onChange={(v) => set("preferred_companies", v)} />
          <CompanyTags label="Excluded companies" testid="excluded" values={s.excluded_companies} onChange={(v) => set("excluded_companies", v)} />
          <CompanyTags label="Preferred locations" testid="pref-loc" values={s.preferred_locations} onChange={(v) => set("preferred_locations", v)} />
        </div>
      </div>
    </div>
  );
}
