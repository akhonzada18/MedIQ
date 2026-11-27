import React, { useEffect, useState } from "react";
import { adminFetch } from "../api";

interface PastPaperItem {
  id: string;
  title: string;
  exam: number;
  exam_code: string;
  subject: number | null;
  subject_name: string | null;
  year: number;
  duration_minutes: number;
  instructions: string;
  status: string;
  attached_questions: Array<{
    question_number: number;
    question_id: string;
    public_code: string;
    stem: string;
  }>;
}

interface TaxItem {
  id: number;
  name: string;
  code?: string;
}

interface QuestionBrief {
  id: string;
  public_code: string;
  stem: string;
  status: string;
}

export function PastPapersPage() {
  const [papers, setPapers] = useState<PastPaperItem[]>([]);
  const [exams, setExams] = useState<TaxItem[]>([]);
  const [subjects, setSubjects] = useState<TaxItem[]>([]);
  const [questions, setQuestions] = useState<QuestionBrief[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState<PastPaperItem | null>(null);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const [title, setTitle] = useState("");
  const [examId, setExamId] = useState<number>(0);
  const [subjectId, setSubjectId] = useState<string>("");
  const [year, setYear] = useState("2025");
  const [duration, setDuration] = useState("60");
  const [selectedQIds, setSelectedQIds] = useState<string[]>([]);

  const load = async () => {
    const [p, ex, sub, qs] = await Promise.all([
      adminFetch<PastPaperItem[]>("/admin/past-papers/"),
      adminFetch<TaxItem[]>("/admin/exams/"),
      adminFetch<TaxItem[]>("/admin/subjects/"),
      adminFetch<QuestionBrief[]>("/admin/questions/"),
    ]);
    setPapers(p);
    setExams(ex);
    setSubjects(sub);
    setQuestions(qs);
    if (ex.length && !examId) setExamId(ex[0].id);
  };

  useEffect(() => {
    load().catch((e) => setMsg({ type: "error", text: e.message }));
  }, []);

  const openCreate = () => {
    setEditing(null);
    setTitle("");
    setExamId(exams[0]?.id || 0);
    setSubjectId("");
    setYear("2025");
    setDuration("60");
    setSelectedQIds([]);
    setShowModal(true);
  };

  const openEdit = (p: PastPaperItem) => {
    setEditing(p);
    setTitle(p.title);
    setExamId(p.exam);
    setSubjectId(p.subject ? String(p.subject) : "");
    setYear(String(p.year));
    setDuration(String(p.duration_minutes));
    setSelectedQIds(p.attached_questions.map((a) => a.question_id));
    setShowModal(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      title,
      exam: examId,
      subject: subjectId ? Number(subjectId) : null,
      year: Number(year),
      duration_minutes: Number(duration),
      question_ids: selectedQIds,
    };
    try {
      if (editing) {
        await adminFetch(`/admin/past-papers/${editing.id}/`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await adminFetch("/admin/past-papers/", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      setShowModal(false);
      setMsg({ type: "success", text: "Past paper saved." });
      await load();
    } catch (err: any) {
      setMsg({ type: "error", text: err.message });
    }
  };

  const transition = async (p: PastPaperItem, nextStatus: string) => {
    try {
      await adminFetch(`/admin/past-papers/${p.id}/transition/`, {
        method: "POST",
        body: JSON.stringify({ status: nextStatus }),
      });
      await load();
    } catch (err: any) {
      setMsg({ type: "error", text: err.message });
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Past Papers</h1>
          <p className="page-sub">
            Assemble past papers by attaching permanent-ID MCQs (reusable across multiple papers).
          </p>
        </div>
        <button className="btn" onClick={openCreate}>
          + Create Past Paper
        </button>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th>Paper</th>
              <th>Exam / Year</th>
              <th>MCQs</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {papers.map((p) => (
              <tr key={p.id}>
                <td>
                  <strong>{p.title}</strong>
                  {p.subject_name ? (
                    <div style={{ fontSize: 12, color: "var(--muted)" }}>
                      {p.subject_name} · {p.duration_minutes} mins
                    </div>
                  ) : null}
                </td>
                <td>
                  {p.exam_code} ({p.year})
                </td>
                <td>{p.attached_questions.length}</td>
                <td>
                  <span className={`badge badge-${p.status}`}>
                    {p.status.replace("_", " ")}
                  </span>
                </td>
                <td>
                  <div className="row" style={{ gap: 6 }}>
                    <button className="btn btn-secondary btn-sm" onClick={() => openEdit(p)}>
                      Edit
                    </button>
                    {p.status !== "APPROVED" && p.status !== "PUBLISHED" && (
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => transition(p, "APPROVED")}
                      >
                        Approve
                      </button>
                    )}
                    {p.status === "APPROVED" && (
                      <button
                        className="btn btn-sm"
                        onClick={() => transition(p, "PUBLISHED")}
                      >
                        Publish
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showModal && (
        <div className="modal-backdrop">
          <div className="modal">
            <h2 style={{ marginTop: 0 }}>
              {editing ? "Edit Past Paper" : "Create Past Paper"}
            </h2>
            <form onSubmit={handleSave}>
              <div className="field">
                <label>Title</label>
                <input
                  className="input"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </div>
              <div className="grid-2">
                <div className="field">
                  <label>Exam</label>
                  <select
                    className="select"
                    value={examId}
                    onChange={(e) => setExamId(Number(e.target.value))}
                  >
                    {exams.map((ex) => (
                      <option key={ex.id} value={ex.id}>
                        {ex.code} — {ex.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Subject (optional)</label>
                  <select
                    className="select"
                    value={subjectId}
                    onChange={(e) => setSubjectId(e.target.value)}
                  >
                    <option value="">All / Mixed</option>
                    {subjects.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="grid-2">
                <div className="field">
                  <label>Year</label>
                  <input
                    className="input"
                    type="number"
                    value={year}
                    onChange={(e) => setYear(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label>Duration (minutes)</label>
                  <input
                    className="input"
                    type="number"
                    value={duration}
                    onChange={(e) => setDuration(e.target.value)}
                  />
                </div>
              </div>
              <div className="field">
                <label>Attach MCQs ({selectedQIds.length} selected)</label>
                <div
                  style={{
                    maxHeight: 220,
                    overflowY: "auto",
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    padding: 8,
                  }}
                >
                  {questions.map((q) => {
                    const checked = selectedQIds.includes(q.id);
                    return (
                      <label
                        key={q.id}
                        style={{
                          display: "flex",
                          gap: 8,
                          padding: "6px 4px",
                          cursor: "pointer",
                          color: "var(--text)",
                          fontWeight: 400,
                        }}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() =>
                            setSelectedQIds(
                              checked
                                ? selectedQIds.filter((id) => id !== q.id)
                                : [...selectedQIds, q.id]
                            )
                          }
                        />
                        <span>
                          <strong>{q.public_code}</strong> — {q.stem.slice(0, 90)}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>
              <div className="row" style={{ justifyContent: "flex-end", marginTop: 16 }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn">
                  Save Past Paper
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
