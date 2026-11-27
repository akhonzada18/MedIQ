import React, { useEffect, useState } from "react";
import { adminFetch } from "../api";

interface OverviewData {
  questions: {
    total: number;
    published: number;
    approved: number;
    needs_review: number;
    draft: number;
  };
  past_papers_total: number;
  past_papers_published: number;
  theory_total: number;
  theory_published: number;
  users_total: number;
  device_locked_users: number;
  security_events_total: number;
  recent_imports: Array<{
    id: string;
    source_title: string;
    total_rows: number;
    created_count: number;
    duplicate_skipped_count: number;
    flagged_review_count: number;
    error_count: number;
    created_at: string;
  }>;
}

export function OverviewPage({ onNavigate }: { onNavigate: (tab: string) => void }) {
  const [data, setData] = useState<OverviewData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    adminFetch<OverviewData>("/admin/overview/")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return <div className="card">Loading overview...</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Med IQ Content Overview</h1>
          <p className="page-sub">
            Monitor editorial publishing status, imports, and subscription security.
          </p>
        </div>
        <div className="row">
          <button className="btn btn-secondary" onClick={() => onNavigate("import")}>
            Bulk Import CSV / Excel
          </button>
          <button className="btn" onClick={() => onNavigate("questions")}>
            + Add MCQ
          </button>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Published MCQs</div>
          <div className="kpi-value" style={{ color: "var(--primary)" }}>
            {data.questions.published}
          </div>
          <div className="kpi-meta">
            Total: {data.questions.total} · Review: {data.questions.needs_review} · Draft:{" "}
            {data.questions.draft}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Past Papers</div>
          <div className="kpi-value">{data.past_papers_published}</div>
          <div className="kpi-meta">Total papers: {data.past_papers_total}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Theory Articles</div>
          <div className="kpi-value">{data.theory_published}</div>
          <div className="kpi-meta">Total articles: {data.theory_total}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Users & Security</div>
          <div className="kpi-value">{data.users_total}</div>
          <div className="kpi-meta">
            Device Locked: {data.device_locked_users} · Security Alerts:{" "}
            {data.security_events_total}
          </div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Recent Bulk Imports</h3>
        {data.recent_imports.length === 0 ? (
          <p style={{ color: "var(--muted)", margin: 0 }}>
            No bulk imports yet. Use the Bulk Import tab to upload CSV or Excel question banks.
          </p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Source</th>
                <th>Total Rows</th>
                <th>Created</th>
                <th>Duplicates Skipped</th>
                <th>Flagged Review</th>
                <th>Errors</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_imports.map((b) => (
                <tr key={b.id}>
                  <td>{b.source_title}</td>
                  <td>{b.total_rows}</td>
                  <td>{b.created_count}</td>
                  <td>{b.duplicate_skipped_count}</td>
                  <td>{b.flagged_review_count}</td>
                  <td>{b.error_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
