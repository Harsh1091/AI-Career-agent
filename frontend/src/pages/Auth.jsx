import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Logo } from "../components/Logo";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { toast } from "sonner";
import { ArrowRight, Loader2 } from "lucide-react";

function startGoogleLogin() {
  // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
  const redirectUrl = window.location.origin + "/dashboard";
  window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
}

function GoogleButton() {
  return (
    <>
      <div className="flex items-center gap-3 my-5">
        <div className="h-px flex-1 bg-white/10" />
        <span className="text-xs text-zinc-600 uppercase tracking-wider">or</span>
        <div className="h-px flex-1 bg-white/10" />
      </div>
      <button data-testid="google-login" onClick={startGoogleLogin} type="button"
        className="w-full flex items-center justify-center gap-3 bg-white hover:bg-zinc-100 text-zinc-900 font-medium py-3 rounded-full transition-colors">
        <svg className="h-5 w-5" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z"/><path fill="#FBBC05" d="M5.84 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.18a11 11 0 0 0 0 9.88l3.66-2.84z"/><path fill="#EA4335" d="M12 4.75c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 1.48 14.97.5 12 .5A11 11 0 0 0 2.18 7.06l3.66 2.84C6.71 6.68 9.14 4.75 12 4.75z"/></svg>
        Continue with Google
      </button>
    </>
  );
}

function AuthShell({ title, subtitle, children }) {
  return (
    <div className="min-h-screen bg-black text-white flex">
      <div className="hidden lg:flex flex-col justify-between w-1/2 grid-bg p-12 border-r border-white/5">
        <Link to="/"><Logo /></Link>
        <div>
          <h1 className="font-heading text-4xl font-bold tracking-tighter max-w-md leading-tight">
            Land your next role with an agent that never sleeps.
          </h1>
          <p className="text-zinc-400 mt-4 max-w-sm">Upload once. Match, apply and track automatically across every platform.</p>
        </div>
        <p className="text-xs text-zinc-600">Demo Mode · No real external submissions</p>
      </div>
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-sm animate-fade-up">
          <div className="lg:hidden mb-8"><Link to="/"><Logo /></Link></div>
          <h2 className="font-heading text-3xl font-bold tracking-tight">{title}</h2>
          <p className="text-zinc-400 mt-2">{subtitle}</p>
          <div className="mt-8">{children}</div>
        </div>
      </div>
    </div>
  );
}

export function Login() {
  const { login, formatApiError } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("demo@aicareer.dev");
  const [password, setPassword] = useState("Demo1234!");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await login(email, password);
      toast.success("Welcome back");
      navigate("/dashboard");
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail) || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Welcome back" subtitle="Log in to your AI career workspace.">
      <form onSubmit={submit} className="space-y-4" data-testid="login-form">
        <div>
          <Label className="text-zinc-400 text-xs uppercase tracking-wider">Email</Label>
          <Input data-testid="login-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1.5 bg-black border-white/10 text-white" required />
        </div>
        <div>
          <Label className="text-zinc-400 text-xs uppercase tracking-wider">Password</Label>
          <Input data-testid="login-password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1.5 bg-black border-white/10 text-white" required />
        </div>
        <button data-testid="login-submit" disabled={loading} className="w-full flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white font-medium py-3 rounded-full transition-colors">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <>Log in <ArrowRight className="h-4 w-4" /></>}
        </button>
        <p className="text-xs text-zinc-500 text-center">Demo account is pre-filled. OAuth (Google) is architected and can be enabled next.</p>
      </form>
      <GoogleButton />
      <p className="text-sm text-zinc-400 mt-6 text-center">
        No account? <Link data-testid="goto-signup" to="/signup" className="text-indigo-400 hover:text-indigo-300">Create one</Link>
      </p>
    </AuthShell>
  );
}

export function Signup() {
  const { register, formatApiError } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await register(name, email, password);
      toast.success("Account created");
      navigate("/onboarding");
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail) || "Signup failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Create your account" subtitle="Start your AI-powered job search in minutes.">
      <form onSubmit={submit} className="space-y-4" data-testid="signup-form">
        <div>
          <Label className="text-zinc-400 text-xs uppercase tracking-wider">Full name</Label>
          <Input data-testid="signup-name" value={name} onChange={(e) => setName(e.target.value)} className="mt-1.5 bg-black border-white/10 text-white" required />
        </div>
        <div>
          <Label className="text-zinc-400 text-xs uppercase tracking-wider">Email</Label>
          <Input data-testid="signup-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1.5 bg-black border-white/10 text-white" required />
        </div>
        <div>
          <Label className="text-zinc-400 text-xs uppercase tracking-wider">Password</Label>
          <Input data-testid="signup-password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1.5 bg-black border-white/10 text-white" minLength={6} required />
        </div>
        <button data-testid="signup-submit" disabled={loading} className="w-full flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white font-medium py-3 rounded-full transition-colors">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <>Create account <ArrowRight className="h-4 w-4" /></>}
        </button>
      </form>
      <GoogleButton />
      <p className="text-sm text-zinc-400 mt-6 text-center">
        Already have an account? <Link data-testid="goto-login" to="/login" className="text-indigo-400 hover:text-indigo-300">Log in</Link>
      </p>
    </AuthShell>
  );
}
