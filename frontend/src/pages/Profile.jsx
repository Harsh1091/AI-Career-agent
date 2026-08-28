import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api, { formatApiError } from "../lib/api";
import { ProfileEditor } from "../components/ProfileEditor";
import { toast } from "sonner";
import { Save, Loader2, FileText } from "lucide-react";

export default function Profile() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get("/v1/profile");
        if (!data.exists) { navigate("/onboarding"); return; }
        setProfile(data.profile);
      } catch (e) { toast.error("Failed to load profile"); }
      finally { setLoading(false); }
    })();
  }, [navigate]);

  const save = async () => {
    setSaving(true);
    try {
      await api.patch("/v1/profile", profile);
      toast.success("Profile updated");
    } catch (err) { toast.error(formatApiError(err.response?.data?.detail)); }
    finally { setSaving(false); }
  };

  if (loading) return <div className="p-8"><div className="h-40 rounded-2xl skeleton" /></div>;

  return (
    <div className="max-w-6xl mx-auto px-6 lg:px-8 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-8">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><FileText className="h-3.5 w-3.5" /> Candidate Profile</p>
          <h1 className="font-heading text-3xl font-bold tracking-tight mt-2">Your career profile</h1>
          <p className="text-zinc-400 mt-1">The single source of truth your AI agent uses to match and apply.</p>
        </div>
        <button data-testid="save-profile" onClick={save} disabled={saving} className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white font-medium px-5 py-2.5 rounded-full transition-colors">
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Save changes
        </button>
      </div>
      {profile && <ProfileEditor profile={profile} onChange={setProfile} />}
    </div>
  );
}
