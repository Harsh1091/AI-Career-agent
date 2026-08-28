import { useEffect, useState } from "react";
import api from "../lib/api";
import {
  BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Tooltip, Cell,
  AreaChart, Area, CartesianGrid,
} from "recharts";
import { BarChart3, TrendingUp } from "lucide-react";

const Stat = ({ label, value, suffix }) => (
  <div className="surface rounded-2xl p-5">
    <p className="text-sm text-zinc-400">{label}</p>
    <p className="font-mono text-3xl font-semibold text-white mt-2">{value}{suffix}</p>
  </div>
);

export default function Analytics() {
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/v1/analytics").then((r) => setData(r.data)).catch(() => {}); }, []);

  if (!data) return <div className="p-8"><div className="h-40 rounded-2xl skeleton" /></div>;

  const dist = Object.entries(data.match_distribution || {}).map(([name, value]) => ({ name, value }));
  const colors = { "<50": "#ef4444", "50-59": "#f59e0b", "60-69": "#6366f1", "70-79": "#818cf8", "80-89": "#34d399", "90-100": "#10b981" };

  return (
    <div className="max-w-6xl mx-auto px-6 lg:px-8 py-8">
      <p className="text-xs uppercase tracking-[0.2em] text-indigo-400 font-semibold flex items-center gap-2"><BarChart3 className="h-3.5 w-3.5" /> Analytics</p>
      <h1 className="font-heading text-3xl font-bold tracking-tight mt-2 mb-8">Performance</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <Stat label="Applications" value={data.applications_total} />
        <Stat label="Interviews" value={data.interviews} />
        <Stat label="Offers" value={data.offers} />
        <Stat label="Interview Rate" value={data.interview_rate} suffix="%" />
        <Stat label="Offer Rate" value={data.offer_rate} suffix="%" />
        <Stat label="Response Rate" value={data.response_rate} suffix="%" />
        <Stat label="Rejected" value={data.rejected} />
        <Stat label="Avg Match" value={data.avg_match_score} suffix="%" />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-5">Match Distribution</h3>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={dist}>
              <XAxis dataKey="name" stroke="#71717a" fontSize={12} tickLine={false} axisLine={false} />
              <YAxis stroke="#71717a" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#09090b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: 12, color: "#fff" }} cursor={{ fill: "rgba(255,255,255,0.03)" }} />
              <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                {dist.map((d) => <Cell key={d.name} fill={colors[d.name] || "#6366f1"} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-5">Applications Over Time</h3>
          {data.applications_per_day?.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={data.applications_per_day}>
                <defs>
                  <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#6366f1" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                <XAxis dataKey="date" stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#71717a" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
                <Tooltip contentStyle={{ background: "#09090b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: 12, color: "#fff" }} />
                <Area type="monotone" dataKey="count" stroke="#818cf8" strokeWidth={2} fill="url(#g)" />
              </AreaChart>
            </ResponsiveContainer>
          ) : <p className="text-sm text-zinc-500 py-16 text-center">No submitted applications yet.</p>}
        </div>

        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4 flex items-center gap-2"><TrendingUp className="h-4 w-4 text-indigo-400" /> Top Companies</h3>
          <div className="space-y-2">
            {data.top_companies?.map((c) => (
              <div key={c.name} className="flex items-center justify-between text-sm">
                <span className="text-zinc-300">{c.name}</span>
                <span className="font-mono text-zinc-400">{c.count}</span>
              </div>
            ))}
            {(!data.top_companies || data.top_companies.length === 0) && <p className="text-sm text-zinc-600">No data yet.</p>}
          </div>
        </div>

        <div className="surface rounded-2xl p-6">
          <h3 className="font-heading font-semibold mb-4">Top Matched Skills</h3>
          <div className="flex flex-wrap gap-2">
            {data.top_skills?.map((s) => (
              <span key={s.name} className="text-xs px-2.5 py-1.5 rounded-lg bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">{s.name} · {s.count}</span>
            ))}
            {(!data.top_skills || data.top_skills.length === 0) && <p className="text-sm text-zinc-600">No data yet.</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
