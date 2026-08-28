import { useState } from "react";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import { X, Plus } from "lucide-react";

function TagInput({ label, values = [], onChange, testid, placeholder }) {
  const [draft, setDraft] = useState("");
  const add = () => {
    const v = draft.trim();
    if (v && !values.includes(v)) onChange([...values, v]);
    setDraft("");
  };
  return (
    <div>
      <Label className="text-zinc-400 text-xs uppercase tracking-wider">{label}</Label>
      <div className="mt-2 flex flex-wrap gap-1.5 mb-2">
        {values.map((v) => (
          <span key={v} className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-md bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
            {v}
            <button data-testid={`remove-${testid}-${v}`} onClick={() => onChange(values.filter((x) => x !== v))}><X className="h-3 w-3" /></button>
          </span>
        ))}
      </div>
      <div className="flex gap-2">
        <Input data-testid={`input-${testid}`} value={draft} onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), add())}
          placeholder={placeholder} className="bg-black border-white/10 text-white" />
        <button data-testid={`add-${testid}`} onClick={add} className="px-3 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 text-white">
          <Plus className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}

const Section = ({ title, children }) => (
  <div className="surface rounded-2xl p-6">
    <h3 className="font-heading font-semibold text-white text-base mb-4">{title}</h3>
    {children}
  </div>
);

export function ProfileEditor({ profile, onChange }) {
  const p = profile;
  const setPersonal = (k, v) => onChange({ ...p, personal: { ...p.personal, [k]: v } });
  const setSkills = (k, v) => onChange({ ...p, skills: { ...p.skills, [k]: v } });
  const setPref = (k, v) => onChange({ ...p, preferences: { ...p.preferences, [k]: v } });

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <Section title="Personal">
        <div className="grid gap-3">
          {[["full_name", "Full name"], ["email", "Email"], ["phone", "Phone"], ["location", "Location"], ["work_authorization", "Work authorization"]].map(([k, lbl]) => (
            <div key={k}>
              <Label className="text-zinc-400 text-xs uppercase tracking-wider">{lbl}</Label>
              <Input data-testid={`profile-${k}`} value={p.personal?.[k] || ""} onChange={(e) => setPersonal(k, e.target.value)}
                className="mt-1.5 bg-black border-white/10 text-white" />
            </div>
          ))}
          <div>
            <Label className="text-zinc-400 text-xs uppercase tracking-wider">Total experience (years)</Label>
            <Input data-testid="profile-total-exp" type="number" step="0.5" value={p.total_experience_years || 0}
              onChange={(e) => onChange({ ...p, total_experience_years: parseFloat(e.target.value) || 0 })}
              className="mt-1.5 bg-black border-white/10 text-white" />
          </div>
        </div>
      </Section>

      <Section title="Skills">
        <div className="grid gap-4">
          <TagInput label="Programming Languages" testid="langs" values={p.skills?.programming_languages || []} onChange={(v) => setSkills("programming_languages", v)} placeholder="e.g. Python" />
          <TagInput label="Frameworks & Libraries" testid="frameworks" values={p.skills?.frameworks || []} onChange={(v) => setSkills("frameworks", v)} placeholder="e.g. React" />
          <TagInput label="Databases" testid="databases" values={p.skills?.databases || []} onChange={(v) => setSkills("databases", v)} placeholder="e.g. PostgreSQL" />
          <TagInput label="Cloud & DevOps" testid="cloud" values={[...(p.skills?.cloud || []), ...(p.skills?.devops || [])]} onChange={(v) => setSkills("cloud", v)} placeholder="e.g. AWS" />
          <TagInput label="AI / ML" testid="aiml" values={p.skills?.ai_ml || []} onChange={(v) => setSkills("ai_ml", v)} placeholder="e.g. PyTorch" />
        </div>
      </Section>

      <Section title="Education">
        {(p.education || []).length === 0 && <p className="text-sm text-zinc-500">No education parsed.</p>}
        {(p.education || []).map((ed, i) => (
          <div key={i} className="grid grid-cols-2 gap-3 mb-3">
            <Input data-testid={`edu-degree-${i}`} value={ed.degree || ""} placeholder="Degree"
              onChange={(e) => { const arr = [...p.education]; arr[i] = { ...ed, degree: e.target.value }; onChange({ ...p, education: arr }); }}
              className="bg-black border-white/10 text-white" />
            <Input data-testid={`edu-univ-${i}`} value={ed.university || ""} placeholder="University"
              onChange={(e) => { const arr = [...p.education]; arr[i] = { ...ed, university: e.target.value }; onChange({ ...p, education: arr }); }}
              className="bg-black border-white/10 text-white" />
            <Input value={ed.field || ""} placeholder="Field"
              onChange={(e) => { const arr = [...p.education]; arr[i] = { ...ed, field: e.target.value }; onChange({ ...p, education: arr }); }}
              className="bg-black border-white/10 text-white" />
            <Input value={ed.graduation_year || ""} placeholder="Grad year"
              onChange={(e) => { const arr = [...p.education]; arr[i] = { ...ed, graduation_year: e.target.value }; onChange({ ...p, education: arr }); }}
              className="bg-black border-white/10 text-white" />
          </div>
        ))}
      </Section>

      <Section title="Preferences">
        <div className="grid gap-4">
          <TagInput label="Preferred Roles" testid="roles" values={p.preferences?.preferred_roles || []} onChange={(v) => setPref("preferred_roles", v)} placeholder="e.g. Backend Engineer" />
          <TagInput label="Preferred Locations" testid="locations" values={p.preferences?.preferred_locations || []} onChange={(v) => setPref("preferred_locations", v)} placeholder="e.g. Bangalore" />
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-zinc-400 text-xs uppercase tracking-wider">Remote preference</Label>
              <select data-testid="pref-remote" value={p.preferences?.remote_preference || "any"} onChange={(e) => setPref("remote_preference", e.target.value)}
                className="mt-1.5 w-full rounded-lg bg-black border border-white/10 text-white text-sm px-3 py-2">
                {["any", "remote", "hybrid", "onsite"].map((o) => <option key={o} value={o}>{o}</option>)}
              </select>
            </div>
            <div>
              <Label className="text-zinc-400 text-xs uppercase tracking-wider">Experience level</Label>
              <select data-testid="pref-level" value={p.preferences?.experience_level || "entry"} onChange={(e) => setPref("experience_level", e.target.value)}
                className="mt-1.5 w-full rounded-lg bg-black border border-white/10 text-white text-sm px-3 py-2">
                {["intern", "entry", "junior", "mid"].map((o) => <option key={o} value={o}>{o}</option>)}
              </select>
            </div>
          </div>
        </div>
      </Section>
    </div>
  );
}
