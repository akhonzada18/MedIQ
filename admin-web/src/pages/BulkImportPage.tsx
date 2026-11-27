import React, { useEffect, useState } from "react";
import { adminFetch, downloadImportTemplate } from "../api";

interface SourceItem {
  id: string;
  title: string;
  source_type: string;
}

interface BatchItem {
  id: string;
  source_title: string;
  total_rows: number;
  created_count: number;
  duplicate_skipped_count: number;
  flagged_review_count: number;
  error_count: number;
  report_json: Array<Record<string, any>>;
  created_at: string;
}

export function BulkImportPage() {
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [batches, setBatches] = useState<BatchItem[]>([]);
  const [sourceId, setSourceId] = useState("");
  const [newSourceTitle, setNewSourceTitle] = useState("");
  const [newSourceType, setNewSourceType] = useState("TEXT_MCQ");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [latestBatch, setLatestBatch] = useState<BatchItem | null>(null);
  const [error, setError] = useState("");

  const load = async () => {
    const [src, b] = await Promise.all([
      adminFetch<SourceItem[]>("/admin/sources/"),
      adminFetch<BatchItem[]>("/admin/import-batches/"),
    ]);
    setSources(src);
    setBatches(b);
  };

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, []);

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!file) {
      setError("Please select a .csv or .xlsx file.");
      return;
    }
    if (!sourceId && !newSourceTitle.trim()) {
      setError("Select an existing source or enter a new source title.");
      return;
    }
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append("file", file);
      if (sourceId) form.append("source_id", sourceId);
      else {
        form.append("new_source_title", newSourceTitle.trim());
        form.append("new_source_type", newSourceType);
      }
      const result = await adminFetch<BatchItem>("/admin/questions/bulk-import/", {
        method: "POST",
        isFormData: true,
        body: form,
      });
      setLatestBatch(result);
      setFile(null);
      setNewSourceTitle("");
      await load();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Bulk Import MCQs (CSV / Excel)</h1>
          <p className="page-sub">
            Safely import questions from WhatsApp batches, past papers, or text banks.
            Duplicates are skipped and missing answers are never fabricated.
          </p>
        </div>
        <button className="btn btn-secondary" onClick={() => downloadImportTemplate()}>
          Download CSV Template
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <form onSubmit={handleImport}>
          <div className="grid-2">
            <div className="field">
              <label>Existing Content Source (optional)</label>
              <select
                className="select"
                value={sourceId}
                onChange={(e) => setSourceId(e.target.value)}
              >
                <option value="">-- Or create a new source --</option>
                {sources.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.title} ({s.source_type})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Or New Source Title</label>
              <input
                className="input"
                placeholder="e.g., UHS 2024 Pathology Past Paper"
                value={newSourceTitle}
                onChange={(e) => setNewSourceTitle(e.target.value)}
                disabled={Boolean(sourceId)}
              />
            </div>
          </div>

          {!sourceId && (
            <div className="field" style={{ maxWidth: 320 }}>
              <label>New Source Type</label>
              <select
                className="select"
                value={newSourceType}
                onChange={(e) => setNewSourceType(e.target.value)}
              >
                <option value="PAST_PAPER">Past Examination Paper</option>
                <option value="WHATSAPP_MESSAGE">WhatsApp / Message</option>
                <option value="HANDWRITTEN_NOTE">Handwritten Note</option>
                <option value="PDF_DOCUMENT">Document / PDF</option>
                <option value="TEXT_MCQ">Text-based MCQ</option>
              </select>
            </div>
          )}

          <div className="field">
            <label>Upload File (.csv or .xlsx)</label>
            <input
              type="file"
              accept=".csv,.xlsx"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </div>

          <button className="btn" type="submit" disabled={submitting}>
            {submitting ? "Importing..." : "Run Bulk Import"}
          </button>
        </form>
      </div>

      {latestBatch && (
        <div className="card">
          <div className="alert alert-success">
            Import finished: {latestBatch.created_count} created ·{" "}
            {latestBatch.duplicate_skipped_count} duplicates skipped ·{" "}
            {latestBatch.flagged_review_count} flagged for review ·{" "}
            {latestBatch.error_count} errors.
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Row</th>
                <th>Outcome</th>
                <th>Code / Details</th>
              </tr>
            </thead>
            <tbody>
              {latestBatch.report_json.map((r, i) => (
                <tr key={i}>
                  <td>#{r.row}</td>
                  <td>{r.status}</td>
                  <td>
                    {r.public_code ? <strong>{r.public_code} </strong> : null}
                    {r.reason || (r.warnings?.length ? r.warnings.join(" ") : "OK")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Import History</h3>
        <table className="table">
          <thead>
            <tr>
              <th>Source</th>
              <th>Rows</th>
              <th>Created</th>
              <th>Duplicates</th>
              <th>Flagged</th>
              <th>Errors</th>
            </tr>
          </thead>
          <tbody>
            {batches.map((b) => (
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
      </div>
    </div>
  );
}
