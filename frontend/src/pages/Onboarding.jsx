import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import api, { formatApiError } from "../lib/api";
import { ProfileEditor } from "../components/ProfileEditor";
import { Logo } from "../components/Logo";
import { toast } from "sonner";
import { UploadCloud, FileText, Loader2, Check, ArrowRight, Sparkles } from "lucide-react";

const PROC_MSGS = [
  "Reading your resume...",
  "Extracting skills...",
  "Understanding your experience...",
  "Building your career profile...",
  "Preparing your job search...",
];

export default function Onboarding() {
  const navigate = useNavigate();
  const [step, setStep] = useState("upload"); // upload | processing | review
  const [profile, setProfile] = useState(null);
  const [usedLlm, setUsedLlm] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [msgIdx, setMsgIdx] = useState(0);
  const fileRef = useRef();

  useEffect(() => {
    if (step !== "processing") return;
    const t = setInterval(() => setMsgIdx((i) => (i + 1) % PROC_MSGS.length), 1400);
    return () => clearInterval(t);
  }, [step]);

  const handleFile = async (file) => {
    if (!file) return;
    const ext = file.name.toLowerCase().split(".").pop();
    if (!["pdf", "docx"].includes(ext)) return toast.error("Only PDF and DOCX are supported.");
    if (file.size > 10 * 1024 * 1024) return toast.error("File exceeds the 10 MB limit.");
    setStep("processing");
    const form = new FormData();
    form.append("file", file);
    try {
      const { data } = await api.post("/v1/resumes", form, { headers: { "Content-Type": "multipart/form-data" } });
      setProfile(data.profile);
      setUsedLlm(data.used_llm);
      // ensure processing animation shows briefly
      setTimeout(() => setStep("review"), 1200);
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail) || "Failed to process resume");
      setStep("upload");
    }
  };

  const saveProfile = async () => {
    try {
      await api.patch("/v1/profile", profile);
      toast.success("Profile saved");
      navigate("/dashboard");
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail));
    }
  };

  return (
    <div className="min-h-screen bg-black text-white grid-bg">
      <header className="glass border-b border-white/5">
        <div className="max-w-5xl mx-auto px-6 h-16 flex items-center justify-between">
          <Logo />
          <div className="flex items-center gap-2 text-xs text-zinc-500">
            {["Upload", "Analyze", "Review"].map((s, i) => (
              <div key={s} className="flex items-center gap-2">
                <span className={`px-2.5 py-1 rounded-full border ${["upload", "processing", "review"][i] === step ? "border-indigo-500/40 text-indigo-300 bg-indigo-500/10" : "border-white/10"}`}>{s}</span>
                {i < 2 && <span className="text-zinc-700">—</span>}
              </div>
            ))}
          </div>
        </div>
      </header>

      <div className="max-w-5xl mx-auto px-6 py-14">
        {step === "upload" && (
          <div className="max-w-xl mx-auto text-center animate-fade-up">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-white/10 bg-white/5 text-xs text-zinc-300 mb-6">
              <Sparkles className="h-3.5 w-3.5 text-indigo-400" /> Step 1 · Resume upload
            </div>
            <h1 className="font-heading text-4xl font-bold tracking-tight">Upload your resume</h1>
            <p className="text-zinc-400 mt-3">Our AI will read it and build your candidate profile automatically.</p>
            <div
              data-testid="resume-dropzone"
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files?.[0]); }}
              onClick={() => fileRef.current?.click()}
              className={`mt-10 rounded-3xl border-2 border-dashed p-14 cursor-pointer transition-colors ${dragging ? "border-indigo-500 bg-indigo-500/5" : "border-white/10 hover:border-white/20 bg-white/[0.02]"}`}
            >
              <div className="h-16 w-16 mx-auto rounded-2xl bg-indigo-500/15 border border-indigo-500/20 grid place-items-center mb-5">
                <UploadCloud className="h-7 w-7 text-indigo-400" />
              </div>
              <p className="font-heading text-lg font-semibold">Drop your resume here</p>
              <p className="text-sm text-zinc-500 mt-1">PDF or DOCX · up to 10 MB</p>
              <input ref={fileRef} data-testid="resume-file-input" type="file" accept=".pdf,.docx" className="hidden" onChange={(e) => handleFile(e.target.files?.[0])} />
            </div>
          </div>
        )}

        {step === "processing" && (
          <div className="max-w-md mx-auto text-center py-16 animate-fade-up" data-testid="processing-state">
            <div className="h-20 w-20 mx-auto rounded-full bg-indigo-500/15 border border-indigo-500/30 grid place-items-center pulse-ring mb-8">
              <Loader2 className="h-9 w-9 text-indigo-400 animate-spin" />
            </div>
            <h2 className="font-heading text-2xl font-bold tracking-tight">{PROC_MSGS[msgIdx]}</h2>
            <div className="mt-8 space-y-2 text-left">
              {PROC_MSGS.map((m, i) => (
                <div key={m} className={`flex items-center gap-3 text-sm transition-opacity ${i <= msgIdx ? "text-zinc-300" : "text-zinc-600"}`}>
                  {i < msgIdx ? <Check className="h-4 w-4 text-emerald-400" /> : i === msgIdx ? <Loader2 className="h-4 w-4 text-indigo-400 animate-spin" /> : <div className="h-4 w-4 rounded-full border border-zinc-700" />}
                  {m}
                </div>
              ))}
            </div>
          </div>
        )}

        {step === "review" && profile && (
          <div className="animate-fade-up">
            <div className="flex flex-wrap items-center justify-between gap-4 mb-8">
              <div>
                <div className="flex items-center gap-2 mb-2">
                  <span className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                    <Check className="h-3 w-3" /> Profile extracted {usedLlm ? "by AI" : "(offline parser)"}
                  </span>
                </div>
                <h1 className="font-heading text-3xl font-bold tracking-tight">Review your profile</h1>
                <p className="text-zinc-400 mt-1">Everything is editable. Update anything that needs a fix.</p>
              </div>
              <button data-testid="save-profile-continue" onClick={saveProfile} className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-6 py-3 rounded-full transition-colors">
                Save & Continue <ArrowRight className="h-4 w-4" />
              </button>
            </div>
            <ProfileEditor profile={profile} onChange={setProfile} />
            <div className="mt-8 flex justify-end">
              <button onClick={saveProfile} data-testid="save-profile-bottom" className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-6 py-3 rounded-full transition-colors">
                Save & Continue to Dashboard <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
