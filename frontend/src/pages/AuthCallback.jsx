import { useEffect, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Logo } from "../components/Logo";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";

export default function AuthCallback() {
  const location = useLocation();
  const navigate = useNavigate();
  const { googleSession } = useAuth();
  const processed = useRef(false);

  useEffect(() => {
    if (processed.current) return;
    processed.current = true;
    const params = new URLSearchParams(location.hash.replace(/^#/, ""));
    const sessionId = params.get("session_id");
    if (!sessionId) { navigate("/login", { replace: true }); return; }
    (async () => {
      try {
        await googleSession(sessionId);
        window.history.replaceState({}, "", "/dashboard");
        navigate("/dashboard", { replace: true });
        toast.success("Signed in with Google");
      } catch {
        toast.error("Google sign-in failed");
        navigate("/login", { replace: true });
      }
    })();
  }, [location.hash, googleSession, navigate]);

  return (
    <div className="min-h-screen bg-black grid place-items-center">
      <div className="text-center">
        <div className="mb-6 flex justify-center"><Logo /></div>
        <Loader2 className="h-8 w-8 text-indigo-400 animate-spin mx-auto" />
        <p className="text-zinc-400 mt-4 text-sm">Completing sign-in…</p>
      </div>
    </div>
  );
}
