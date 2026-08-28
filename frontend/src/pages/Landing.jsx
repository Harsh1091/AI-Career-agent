import { Link } from "react-router-dom";
import { Logo } from "../components/Logo";
import {
  ArrowRight, FileText, Search, Target, Bot, ListChecks, MessageSquare,
  Sparkles, ShieldCheck, Zap, Check,
} from "lucide-react";

const STEPS = [
  { icon: FileText, title: "AI Resume Intelligence", desc: "Upload a PDF or DOCX. Our ResumeAgent extracts a structured candidate profile — skills, experience, projects and preferences." },
  { icon: Search, title: "Smart Job Discovery", desc: "Connectors pull normalized jobs across LinkedIn, Naukri, Indeed, Greenhouse and Lever into one clean workspace." },
  { icon: Target, title: "Explainable Matching", desc: "A multi-signal engine scores every job 0–100 with a full breakdown of skills, experience, role and location fit." },
  { icon: Bot, title: "Application Automation", desc: "Set a match threshold and let the agent queue, prepare and submit applications through supported connectors." },
  { icon: ListChecks, title: "Application Tracking", desc: "Every application has a unique ID and lifecycle. Track status, retry failures, resolve action-required items." },
  { icon: MessageSquare, title: "Career Intelligence", desc: "See your skill strengths, gaps, most in-demand technologies and recommended next steps." },
];

const METRICS = [
  { label: "Jobs Found", value: "1,248" },
  { label: "Matches", value: "327" },
  { label: "Applications", value: "184" },
  { label: "Interviews", value: "12" },
  { label: "Offers", value: "2" },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-black text-white">
      {/* nav */}
      <header className="sticky top-0 z-50 glass border-b border-white/5">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
          <Logo />
          <div className="flex items-center gap-3">
            <Link data-testid="nav-login" to="/login" className="text-sm text-zinc-300 hover:text-white px-4 py-2 transition-colors">Log in</Link>
            <Link data-testid="nav-signup" to="/signup" className="text-sm font-medium bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-full transition-colors">Get Started</Link>
          </div>
        </div>
      </header>

      {/* hero */}
      <section className="relative grid-bg overflow-hidden">
        <div className="max-w-6xl mx-auto px-6 pt-24 pb-28">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-white/10 bg-white/5 text-xs text-zinc-300 mb-8 animate-fade-up">
            <Sparkles className="h-3.5 w-3.5 text-indigo-400" /> Autonomous AI career assistant · Demo Mode
          </div>
          <h1 className="font-heading text-5xl lg:text-7xl font-bold tracking-tighter max-w-3xl leading-[1.05] animate-fade-up">
            Your <span className="text-indigo-400 text-glow">AI Career</span> Agent
          </h1>
          <p className="mt-6 text-lg text-zinc-400 max-w-2xl animate-fade-up" style={{ animationDelay: "0.1s" }}>
            Find the right jobs, personalize your applications, and manage your entire job search
            from one intelligent workspace — built for fresh graduates and early-career engineers.
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-4 animate-fade-up" style={{ animationDelay: "0.2s" }}>
            <Link data-testid="hero-start" to="/signup" className="group inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-6 py-3.5 rounded-full transition-colors">
              Start Your AI Job Search
              <ArrowRight className="h-4 w-4 group-hover:translate-x-0.5 transition-transform" />
            </Link>
            <a data-testid="hero-how" href="#how" className="inline-flex items-center gap-2 border border-white/10 bg-white/5 hover:bg-white/10 text-white font-medium px-6 py-3.5 rounded-full transition-colors">
              See How It Works
            </a>
          </div>

          {/* product preview */}
          <div className="mt-16 animate-fade-up" style={{ animationDelay: "0.3s" }}>
            <div className="surface rounded-3xl p-6 md:p-8 shadow-2xl shadow-indigo-950/30">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <p className="text-xs uppercase tracking-[0.2em] text-zinc-500">Live Dashboard</p>
                  <p className="font-heading text-xl font-semibold mt-1">Your job search at a glance</p>
                </div>
                <span className="text-[10px] uppercase tracking-widest text-zinc-600 border border-white/10 rounded px-2 py-1">Demo Data</span>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                {METRICS.map((m) => (
                  <div key={m.label} className="rounded-2xl bg-white/[0.03] border border-white/5 p-5">
                    <p className="text-xs text-zinc-500">{m.label}</p>
                    <p className="font-mono text-3xl font-semibold mt-2 text-white">{m.value}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* how it works */}
      <section id="how" className="max-w-6xl mx-auto px-6 py-28">
        <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold">How it works</p>
        <h2 className="font-heading text-4xl font-bold tracking-tight mt-3 max-w-2xl">From resume to offer, on autopilot</h2>
        <div className="mt-14 grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {STEPS.map((s, i) => (
            <div key={s.title} className="surface surface-hover rounded-2xl p-6">
              <div className="h-11 w-11 rounded-xl bg-indigo-500/15 border border-indigo-500/20 grid place-items-center mb-4">
                <s.icon className="h-5 w-5 text-indigo-400" />
              </div>
              <h3 className="font-heading font-semibold text-lg">{s.title}</h3>
              <p className="text-sm text-zinc-400 mt-2 leading-relaxed">{s.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* safety */}
      <section className="max-w-6xl mx-auto px-6 pb-28">
        <div className="surface rounded-3xl p-8 md:p-12 grid md:grid-cols-3 gap-8">
          {[
            { icon: ShieldCheck, title: "Safety first", desc: "We never bypass CAPTCHA, MFA or anti-bot systems. Platform challenges pause as Action Required." },
            { icon: Zap, title: "Built to scale", desc: "Connector abstraction, background workers and a normalized job schema — architected for millions of users." },
            { icon: Check, title: "You stay in control", desc: "Pause, resume or stop the agent anytime. Change your threshold, limits and excluded companies." },
          ].map((f) => (
            <div key={f.title}>
              <f.icon className="h-6 w-6 text-indigo-400 mb-3" />
              <h3 className="font-heading font-semibold">{f.title}</h3>
              <p className="text-sm text-zinc-400 mt-2 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-white/5">
        <div className="max-w-6xl mx-auto px-6 py-10 flex flex-col md:flex-row items-center justify-between gap-4">
          <Logo />
          <p className="text-sm text-zinc-500">Prototype · Demo Mode · No real external submissions</p>
        </div>
      </footer>
    </div>
  );
}
