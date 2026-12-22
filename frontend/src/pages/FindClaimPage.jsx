import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api.js";

export default function FindClaimPage() {
  const [search, setSearch] = useState("");
  const { data = [], error } = useQuery({
    queryKey: ["claims", search],
    queryFn: () => api(`/claims?search=${encodeURIComponent(search)}`),
  });

  return (
    <>
      <h1>Find a claim</h1>
      <p className="muted">Includes paid and denied claims.</p>
      <input placeholder="Type a claim number" value={search} onChange={(e) => setSearch(e.target.value)} />
      {error && <p className="error">{error.message}</p>}
      <table>
        <thead><tr><th>Claim</th><th>Hospital</th><th>Status</th></tr></thead>
        <tbody>
          {data.map((claim) => (
            <tr key={claim.id}>
              <td><Link to={`/claims/${claim.id}`}>{claim.claim_number}</Link></td>
              <td>{claim.hospital}</td>
              <td>{claim.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}