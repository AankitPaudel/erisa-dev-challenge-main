import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api.js";

export default function FindClaimPage() {
  const [search, setSearch] = useState("");
  const { data = [], error, isPending } = useQuery({
    queryKey: ["claims", search],
    queryFn: () => api(`/claims?search=${encodeURIComponent(search)}`),
  });

  return (
    <>
      <h1>Find a claim</h1>
      <p className="muted">Includes paid and denied claims.</p>
      <label className="find-search" htmlFor="claim-search">Claim number</label>
      <input
        id="claim-search"
        className="find-search-input"
        type="search"
        placeholder="Type a claim number"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      {error && <p className="error">{error.message}</p>}
      {isPending ? (
        <p className="muted" role="status">Searching claims…</p>
      ) : data.length === 0 ? (
        <p className="card muted">No claims found. Try a different claim number.</p>
      ) : (
        <>
          <p className="muted">{data.length} {data.length === 1 ? "claim" : "claims"} found.</p>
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
      )}
    </>
  );
}