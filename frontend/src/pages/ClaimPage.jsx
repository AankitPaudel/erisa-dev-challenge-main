import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import Markdown from "react-markdown";
import { useParams } from "react-router-dom";

import { api } from "../api.js";
import { money, shortDate } from "../format.js";

const STATUSES = ["New", "In Review", "Appealed", "Paid", "Denied - Final"];
const TYPES = ["Call", "Email", "Chat", "Note"];

// Sends a change to the backend, then reloads the screen data.
function useSave(path, onDone) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (json) => api(path, { method: "POST", json }),
    onSuccess: () => {
      queryClient.invalidateQueries();
      onDone?.();
    },
  });
}

function EntryForm({ path, start = { type: "Call", note: "" }, label, onDone }) {
  const [entry, setEntry] = useState(start);
  const save = useSave(path, () => {
    setEntry({ type: "Call", note: "" });
    onDone?.();
  });

  function handleSubmit(event) {
    event.preventDefault();
    save.mutate(entry);
  }

  return (
    <form onSubmit={handleSubmit}>
      <select value={entry.type} onChange={(e) => setEntry({ ...entry, type: e.target.value })}>
        {TYPES.map((type) => <option key={type}>{type}</option>)}
      </select>
      <textarea
        required
        placeholder="What happened?"
        value={entry.note}
        onChange={(e) => setEntry({ ...entry, note: e.target.value })}
      />
      {save.error && <p className="error">{save.error.message}</p>}
      <button disabled={save.isPending}>{label}</button>
    </form>
  );
}

function History({ claimId, activities }) {
  const [editing, setEditing] = useState(null);
  const replaced = new Set(activities.map((a) => a.corrects_id));
  const current = activities.filter((a) => !replaced.has(a.id)).reverse();

  if (current.length === 0) return <p className="muted">Nothing logged yet.</p>;

  return current.map((entry) => (
    <div className="entry" key={entry.id}>
      <strong>{entry.type}</strong> · {shortDate(entry.activity_date)} · {entry.author}
      {entry.corrects_id && <span className="muted"> · corrected</span>}
      {editing === entry.id ? (
        <EntryForm
          path={`/claims/${claimId}/activities/${entry.id}/correct`}
          start={{ type: TYPES.includes(entry.type) ? entry.type : "Note", note: entry.note }}
          label="Save correction"
          onDone={() => setEditing(null)}
        />
      ) : (
        <>
          <p>{entry.note}</p>
          <button className="link" onClick={() => setEditing(entry.id)}>Correct this entry</button>
        </>
      )}
    </div>
  ));
}

function StatusForm({ claim }) {
  const [status, setStatus] = useState(claim.status);
  const [reason, setReason] = useState("");
  const save = useSave(`/claims/${claim.id}/status`, () => setReason(""));
  const reopening = claim.status === "Denied - Final";

  function handleSubmit(event) {
    event.preventDefault();
    save.mutate({ status, reason });
  }

  return (
    <form onSubmit={handleSubmit}>
      <select value={status} onChange={(e) => setStatus(e.target.value)}>
        {STATUSES.map((option) => <option key={option}>{option}</option>)}
      </select>
      <input
        required={reopening}
        placeholder={reopening ? "Why are you reopening it? (required)" : "Reason (optional)"}
        value={reason}
        onChange={(e) => setReason(e.target.value)}
      />
      {save.error && <p className="error">{save.error.message}</p>}
      <button disabled={save.isPending || status === claim.status}>Change status</button>
    </form>
  );
}

export default function ClaimPage() {
  const { id } = useParams();
  const { data, error, isPending } = useQuery({ queryKey: ["claim", id], queryFn: () => api(`/claims/${id}`) });
  const summary = useMutation({ mutationFn: () => api(`/claims/${id}/summary`, { method: "POST" }) });

  if (isPending) return <p>Loading…</p>;
  if (error) return <p className="error">{error.message}</p>;

  const { claim, payments, activities, status_history: changes } = data;
  const received = payments.reduce((sum, p) => sum + p.amount_cents, 0);
  const stillOwed = Math.max(0, claim.expected_cents - received);

  return (
    <>
      <h1>Claim {claim.claim_number}</h1>
      <div className="card facts">
        <span>Hospital<b>{data.hospital}</b></span>
        <span>Payer<b>{claim.payer_name ?? "Unknown payer"}</b></span>
        <span>Status<b>{claim.status}</b></span>
        <span>Denied because<b>{claim.denial_reason}</b></span>
        <span>Letter received<b>{shortDate(claim.denial_received_date)}</b></span>
        <span>Appeal deadline<b>{shortDate(data.appeal_deadline)}</b></span>
        <span>Expected<b>{money(claim.expected_cents / 100)}</b></span>
        <span>Received<b>{money(received / 100)}</b></span>
        <span>Still owed<b>{money(stillOwed / 100)}</b></span>
      </div>

      <section className="card">
        <h2>AI summary</h2>
        <button onClick={() => summary.mutate()} disabled={summary.isPending}>
          {summary.isPending ? "Writing… this can take a minute" : "Summarize this claim"}
        </button>
        {summary.error && <p className="error">{summary.error.message}</p>}
        {summary.data && (
          <>
            <div className="ai"><Markdown>{summary.data.summary}</Markdown></div>
            <p className="muted">Written by AI. Check it against the history.</p>
          </>
        )}
      </section>

      <section className="card">
        <h2>Log your work</h2>
        <EntryForm path={`/claims/${id}/activities`} label="Save entry" />
      </section>

      <section className="card">
        <h2>History</h2>
        <History claimId={id} activities={activities} />
      </section>

      <section className="card">
        <h2>Payments</h2>
        {payments.length === 0 && <p className="muted">No money received yet.</p>}
        {payments.map((p) => (
          <p key={p.id}>{shortDate(p.payment_date)} · {money(p.amount_cents / 100)} · {p.reference}</p>
        ))}
      </section>

      <section className="card">
        <h2>Status</h2>
        <StatusForm key={claim.status} claim={claim} />
        {changes.map((c) => (
          <p key={c.id} className="muted">
            {shortDate(c.changed_at)}: {c.old_status} → {c.new_status} by {c.changed_by} {c.reason && `(${c.reason})`}
          </p>
        ))}
      </section>
    </>
  );
}