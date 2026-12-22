import { useMutation, useQuery } from "@tanstack/react-query";
import Markdown from "react-markdown";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { api } from "../api.js";
import { money } from "../format.js";

function Totals({ title, rows }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      <table>
        <tbody>
          {rows.map((row) => <tr key={row.name}><td>{row.name}</td><td>{money(row.amount)}</td></tr>)}
        </tbody>
      </table>
    </section>
  );
}

export default function DashboardPage() {
  const { data, error, isPending } = useQuery({ queryKey: ["dashboard"], queryFn: () => api("/dashboard") });
  const summary = useMutation({ mutationFn: () => api("/dashboard/summary", { method: "POST" }) });

  if (isPending) return <p>Loading…</p>;
  if (error) return <p className="error">{error.message}</p>;

  return (
    <>
      <h1>Money recovered</h1>
      <div className="card facts">
        <span>This month<b>{money(data.this_month)}</b></span>
        <span>All time<b>{money(data.total)}</b></span>
        <span>
          Payments with no matching claim
          <b>{data.unmatched.count} ({money(data.unmatched.amount)})</b>
        </span>
      </div>

      <section className="card">
        <button onClick={() => summary.mutate()} disabled={summary.isPending}>
          {summary.isPending ? "Writing… this can take a minute" : "Write an AI report"}
        </button>
        {summary.error && <p className="error">{summary.error.message}</p>}
        {summary.data && <div className="ai"><Markdown>{summary.data.summary}</Markdown></div>}
      </section>

      <section className="card">
        <h2>By month</h2>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={data.over_time}>
            <XAxis dataKey="month" />
            <YAxis width={100} tickFormatter={(value) => money(value)} />
            <Tooltip formatter={(value) => money(value)} />
            <Bar dataKey="amount" name="Recovered" fill="#2457a6" maxBarSize={60} />
          </BarChart>
        </ResponsiveContainer>
      </section>

      <Totals title="By hospital" rows={data.by_hospital} />
      <Totals title="By payer" rows={data.by_payer} />
    </>
  );
}