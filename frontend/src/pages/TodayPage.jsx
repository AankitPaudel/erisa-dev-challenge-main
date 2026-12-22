import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api.js";
import { money, shortDate } from "../format.js";

const GROUPS = {
    all: { label: "All work", help: "Start at the top: nearest appeal deadlines first, then the most money owed." },
    urgent: { label: "Due in 30 days", help: "Appeal these first. The deadline is close." },
    later: { label: "Due later", help: "These still need an appeal, but there is more time." },
    appealed: { label: "Waiting on payer", help: "Already appealed. Follow up with the payer." },
    check: { label: "Needs checking", help: "Deadline missed or missing, or marked Paid without the full money." },
};

function groupOf(claim) {
    if (claim.status === "Appealed") return "appealed";
    if (claim.days_left === null || claim.days_left < 0) return "check";
    return claim.days_left <= 30 ? "urgent" : "later";
}

const NO_FILTERS = { search: "", hospital: "", payer: "", status: "", dueBy: "" };

// The choices in a dropdown come from the claims on the list.
function Choice({ label, field, claims, filters, onChange }) {
    const options = [...new Set(claims.map((claim) => claim[field]))].sort();
    return (
        <label>
            {label}
            <select value={filters[field]} onChange={(e) => onChange(field, e.target.value)}>
                <option value="">All</option>
                {options.map((option) => <option key={option}>{option}</option>)}
            </select>
        </label>
    );
}

function matches(claim, { search, hospital, payer, status, dueBy }) {
    const text = `${claim.claim_number} ${claim.hospital} ${claim.payer}`.toLowerCase();
    return (
        text.includes(search.trim().toLowerCase()) &&
        (!hospital || claim.hospital === hospital) &&
        (!payer || claim.payer === payer) &&
        (!status || claim.status === status) &&
        (!dueBy || (claim.appeal_deadline !== null && claim.appeal_deadline <= dueBy))
    );
}

function totalOwed(claims) {
    return money(claims.reduce((sum, claim) => sum + claim.owed, 0));
}

function Deadline({ claim }) {
    if (claim.status === "Paid") return <span className="tag red">Money not fully received</span>;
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
    const [group, setGroup] = useState("all");
    const [filters, setFilters] = useState(NO_FILTERS);
    const { data, error, isPending } = useQuery({ queryKey: ["worklist"], queryFn: () => api("/worklist") });

    if (isPending) return <p>Loading…</p>;
    if (error) return <p className="error">{error.message}</p>;
    if (data.length === 0) return <p>Nothing to work. Upload hospital files to get started.</p>;

    const found = data.filter((claim) => matches(claim, filters));
    const inGroup = (key) => (key === "all" ? found : found.filter((claim) => groupOf(claim) === key));
    const rows = inGroup(group);
    const setFilter = (field, value) => setFilters({ ...filters, [field]: value });
    const choice = { claims: data, filters, onChange: setFilter };

    return (
        <>
            <h1>Today's work</h1>
            <div className="tabs">
                {Object.entries(GROUPS).map(([key, { label }]) => (
                    <button
                        key={key}
                        className={key === group ? "tab selected" : "tab"}
                        aria-pressed={key === group}
                        onClick={() => setGroup(key)}
                    >
                        <span>{label}</span>
                        <b>
                            {inGroup(key).length} {inGroup(key).length === 1 ? "claim" : "claims"}
                        </b>
                        <small>{totalOwed(inGroup(key))} owed</small>
                    </button>
                ))}
            </div>

            <div className="card filters">
                <label>
                    Search
                    <input
                        placeholder="Claim number, hospital or payer"
                        value={filters.search}
                        onChange={(e) => setFilter("search", e.target.value)}
                    />
                </label>
                <Choice label="Hospital" field="hospital" {...choice} />
                <Choice label="Payer" field="payer" {...choice} />
                <Choice label="Status" field="status" {...choice} />
                <label>
                    Deadline on or before
                    <input type="date" value={filters.dueBy} onChange={(e) => setFilter("dueBy", e.target.value)} />
                </label>
                <button className="clear-filters" onClick={() => setFilters(NO_FILTERS)}>Clear filters</button>
            </div>

            <p className="muted">
                {GROUPS[group].help} Showing {rows.length} of {data.length} claims, {totalOwed(rows)} still owed.
            </p>

            {rows.length === 0 ? (
                <p className="muted">No claims here.</p>
            ) : (
                <table>
                    <thead>
                        <tr><th>Claim</th><th>Hospital</th><th>Payer</th><th>Status</th><th>Still owed</th><th>Appeal deadline</th></tr>
                    </thead>
                    <tbody>
                        {rows.map((claim) => (
                            <tr key={claim.id}>
                                <td><Link to={`/claims/${claim.id}`}>{claim.claim_number}</Link></td>
                                <td>{claim.hospital}</td>
                                <td>{claim.payer}</td>
                                <td><span className={`tag status-${claim.status.split(" ")[0].toLowerCase()}`}>{claim.status}</span></td>
                                <td>{money(claim.owed)}</td>
                                <td><Deadline claim={claim} /></td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
        </>
    );
}