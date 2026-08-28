import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Logo } from "../components/Logo";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { toast } from "sonner";
import { ArrowRight, Loader2 } from "lucide-react";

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
      <p className="text-sm text-zinc-400 mt-6 text-center">
        Already have an account? <Link data-testid="goto-login" to="/login" className="text-indigo-400 hover:text-indigo-300">Log in</Link>
      </p>
    </AuthShell>
  );
}
