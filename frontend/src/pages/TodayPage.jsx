import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../api.js";
import { money, shortDate } from "../format.js";

function Deadline({ claim }) {
  if (claim.days_left === null) return <span className="muted">No appeal deadline</span>;
  if (claim.days_left < 0) return <span className="tag red">Missed — please check</span>;
  return (
    <>
      <span className={claim.days_left <= 30 ? "tag amber" : "tag"}>{claim.days_left} days left</span>{" "}
      {shortDate(claim.appeal_deadline)}
      {claim.deadline_is_estimate && " (estimated)"}
    </>
  );
}

export default function TodayPage() {
  const { data, error, isPending } = useQuery({ queryKey: ["worklist"], queryFn: () => api("/worklist") });

  if (isPending) return <p>Loading…</p>;
  if (error) return <p className="error">{error.message}</p>;
  if (data.length === 0) return <p>Nothing to work. Upload hospital files to get started.</p>;

  return (
    <>
      <h1>Today's work ({data.length})</h1>
      <p className="muted">Start at the top: nearest appeal deadlines first, then the most money owed.</p>
      <table>
        <thead>
          <tr><th>Claim</th><th>Hospital</th><th>Payer</th><th>Status</th><th>Still owed</th><th>Appeal deadline</th></tr>
        </thead>
        <tbody>
          {data.map((claim) => (
            <tr key={claim.id}>
              <td><Link to={`/claims/${claim.id}`}>{claim.claim_number}</Link></td>
              <td>{claim.hospital}</td>
              <td>{claim.payer}</td>
              <td>{claim.status}</td>
              <td>{money(claim.owed)}</td>
              <td><Deadline claim={claim} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}