import React, { useEffect, useState } from "react";
import { adminFetch } from "../api";

interface OptionDraft {
  label: string;
  text: string;
  is_correct: boolean;
  display_order: number;
}

interface AdminQuestion {
  id: string;
  public_code: string;
  stem: string;
  explanation: string;
  reference: string;
  status: string;
  exam_ids: number[];
  subject_ids: number[];
  system_ids: number[];
  topic_ids: number[];
  options: OptionDraft[];
}

interface TaxItem {
  id: number;
  name: string;
  code?: string;
}

const EMPTY_OPTIONS: OptionDraft[] = [
  { label: "A", text: "", is_correct: true, display_order: 1 },
  { label: "B", text: "", is_correct: false, display_order: 2 },
  { label: "C", text: "", is_correct: false, display_order: 3 },
  { label: "D", text: "", is_correct: false, display_order: 4 },
];

export function QuestionsPage() {
  const [items, setItems] = useState<AdminQuestion[]>([]);
  const [exams, setExams] = useState<TaxItem[]>([]);
  const [subjects, setSubjects] = useState<TaxItem[]>([]);
  const [systems, setSystems] = useState<TaxItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const [editing, setEditing] = useState<AdminQuestion | null>(null);
  const [showModal, setShowModal] = useState(false);

  const [stem, setStem] = useState("");
  const [explanation, setExplanation] = useState("");
  const [reference, setReference] = useState("");
  const [options, setOptions] = useState<OptionDraft[]>(EMPTY_OPTIONS);
  const [examIds, setExamIds] = useState<number[]>([]);
  const [subjectIds, setSubjectIds] = useState<number[]>([]);
  const [systemIds, setSystemIds] = useState<number[]>([]);

  const load = async () => {
    const qs = new URLSearchParams();
    if (statusFilter) qs.set("status", statusFilter);
    if (search.trim()) qs.set("q", search.trim());
    const [qList, ex, sub, sys] = await Promise.all([
      adminFetch<AdminQuestion[]>(`/admin/questions/?${qs.toString()}`),
      adminFetch<TaxItem[]>("/admin/exams/"),
      adminFetch<TaxItem[]>("/admin/subjects/"),
      adminFetch<TaxItem[]>("/admin/systems/"),
    ]);
    setItems(qList);
    setExams(ex);
    setSubjects(sub);
    setSystems(sys);
  };

  useEffect(() => {
    load().catch((e) => setMsg({ type: "error", text: e.message }));
  }, [statusFilter]);

  const openCreate = () => {
    setEditing(null);
    setStem("");
    setExplanation("");
    setReference("");
    setOptions(EMPTY_OPTIONS.map((o) => ({ ...o })));
    setExamIds([]);
    setSubjectIds([]);
    setSystemIds([]);
    setShowModal(true);
  };

  const openEdit = (q: AdminQuestion) => {
    setEditing(q);
    setStem(q.stem);
    setExplanation(q.explanation || "");
    setReference(q.reference || "");
    setOptions(
      q.options.length > 0
        ? q.options.map((o, idx) => ({ ...o, display_order: idx + 1 }))
        : EMPTY_OPTIONS.map((o) => ({ ...o }))
    );
    setExamIds(q.exam_ids || []);
    setSubjectIds(q.subject_ids || []);
    setSystemIds(q.system_ids || []);
    setShowModal(true);
  };

  const toggleId = (list: number[], id: number, setter: (v: number[]) => void) => {
    setter(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    const cleanedOptions = options
      .filter((o) => o.text.trim())
      .map((o, idx) => ({
        label: o.label || String.fromCharCode(65 + idx),
        text: o.text.trim(),
        is_correct: o.is_correct,
        display_order: idx + 1,
      }));
    const payload = {
      stem,
      explanation,
      reference,
      exam_ids: examIds,
      subject_ids: subjectIds,
      system_ids: systemIds,
      options: cleanedOptions,
    };
    try {
      if (editing) {
        await adminFetch(`/admin/questions/${editing.id}/`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        setMsg({ type: "success", text: `Updated ${editing.public_code}.` });
      } else {
        await adminFetch("/admin/questions/", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setMsg({ type: "success", text: "Created new MCQ (Draft)." });
      }
      setShowModal(false);
      await load();
    } catch (err: any) {
      setMsg({ type: "error", text: err.message });
    }
  };

  const handleTransition = async (q: AdminQuestion, nextStatus: string) => {
    setMsg(null);
    try {
      await adminFetch(`/admin/questions/${q.id}/transition/`, {
        method: "POST",
        body: JSON.stringify({ status: nextStatus }),
      });
      setMsg({ type: "success", text: `${q.public_code} moved to ${nextStatus}.` });
      await load();
    } catch (err: any) {
      setMsg({ type: "error", text: err.message });
    }
  };

  const handleDelete = async (q: AdminQuestion) => {
    if (!confirm(`Delete ${q.public_code}?`)) return;
    try {
      await adminFetch(`/admin/questions/${q.id}/`, { method: "DELETE" });
      await load();
    } catch (err: any) {
      setMsg({ type: "error", text: err.message });
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">MCQ Bank</h1>
          <p className="page-sub">
            Create, review, approve, and publish MCQs. Only Approved MCQs can be Published.
          </p>
        </div>
        <button className="btn" onClick={openCreate}>
          + Add MCQ
        </button>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="card">
        <div className="row" style={{ marginBottom: 14 }}>
          {["", "DRAFT", "NEEDS_REVIEW", "APPROVED", "PUBLISHED"].map((st) => (
            <button
              key={st || "ALL"}
              className={`chip ${statusFilter === st ? "selected" : ""}`}
              onClick={() => setStatusFilter(st)}
            >
              {st ? st.replace("_", " ") : "All"}
            </button>
          ))}
          <div style={{ flex: 1, minWidth: 200 }}>
            <input
              className="input"
              placeholder="Search by MIQ code, stem, or reference..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
            />
          </div>
          <button className="btn btn-secondary" onClick={load}>
            Search
          </button>
        </div>

        <table className="table">
          <thead>
            <tr>
              <th>Code</th>
              <th>Question Stem</th>
              <th>Status</th>
              <th>Editorial Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.map((q) => (
              <tr key={q.id}>
                <td style={{ fontWeight: 700, whiteSpace: "nowrap" }}>{q.public_code}</td>
                <td>
                  <div style={{ fontWeight: 500 }}>{q.stem}</div>
                  <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 4 }}>
                    {q.options.length} options ·{" "}
                    {q.options.some((o) => o.is_correct)
                      ? "Correct answer set"
                      : "Missing correct answer"}
                  </div>
                </td>
                <td>
                  <span className={`badge badge-${q.status}`}>
                    {q.status.replace("_", " ")}
                  </span>
                </td>
                <td>
                  <div className="row" style={{ gap: 6 }}>
                    <button className="btn btn-secondary btn-sm" onClick={() => openEdit(q)}>
                      Edit
                    </button>
                    {q.status !== "APPROVED" && q.status !== "PUBLISHED" && (
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleTransition(q, "APPROVED")}
                      >
                        Approve
                      </button>
                    )}
                    {q.status === "APPROVED" && (
                      <button
                        className="btn btn-sm"
                        onClick={() => handleTransition(q, "PUBLISHED")}
                      >
                        Publish
                      </button>
                    )}
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={() => handleDelete(q)}
                    >
                      Delete
                    </button>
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
              {editing ? `Edit ${editing.public_code}` : "Create New MCQ"}
            </h2>
            <form onSubmit={handleSave}>
              <div className="field">
                <label>Question Stem</label>
                <textarea
                  className="textarea"
                  required
                  value={stem}
                  onChange={(e) => setStem(e.target.value)}
                />
              </div>

              <div className="field">
                <label>Options (select the correct answer)</label>
                {options.map((opt, idx) => (
                  <div key={idx} className="row" style={{ marginBottom: 8 }}>
                    <input
                      type="radio"
                      name="correctOpt"
                      checked={opt.is_correct}
                      onChange={() =>
                        setOptions(
                          options.map((o, i) => ({ ...o, is_correct: i === idx }))
                        )
                      }
                    />
                    <strong style={{ width: 22 }}>{opt.label}.</strong>
                    <input
                      className="input"
                      style={{ flex: 1 }}
                      value={opt.text}
                      placeholder={`Option ${opt.label}`}
                      onChange={(e) =>
                        setOptions(
                          options.map((o, i) =>
                            i === idx ? { ...o, text: e.target.value } : o
                          )
                        )
                      }
                    />
                  </div>
                ))}
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() =>
                    setOptions([
                      ...options,
                      {
                        label: String.fromCharCode(65 + options.length),
                        text: "",
                        is_correct: false,
                        display_order: options.length + 1,
                      },
                    ])
                  }
                >
                  + Add Option
                </button>
              </div>

              <div className="field">
                <label>Explanation</label>
                <textarea
                  className="textarea"
                  value={explanation}
                  onChange={(e) => setExplanation(e.target.value)}
                />
              </div>

              <div className="field">
                <label>Medical Reference</label>
                <input
                  className="input"
                  value={reference}
                  onChange={(e) => setReference(e.target.value)}
                />
              </div>

              <div className="field">
                <label>Exams</label>
                <div className="row">
                  {exams.map((ex) => (
                    <button
                      type="button"
                      key={ex.id}
                      className={`chip ${examIds.includes(ex.id) ? "selected" : ""}`}
                      onClick={() => toggleId(examIds, ex.id, setExamIds)}
                    >
                      {ex.code || ex.name}
                    </button>
                  ))}
                </div>
              </div>

              <div className="field">
                <label>Subjects</label>
                <div className="row">
                  {subjects.map((s) => (
                    <button
                      type="button"
                      key={s.id}
                      className={`chip ${subjectIds.includes(s.id) ? "selected" : ""}`}
                      onClick={() => toggleId(subjectIds, s.id, setSubjectIds)}
                    >
                      {s.name}
                    </button>
                  ))}
                </div>
              </div>

              <div className="field">
                <label>Systems</label>
                <div className="row">
                  {systems.map((sys) => (
                    <button
                      type="button"
                      key={sys.id}
                      className={`chip ${systemIds.includes(sys.id) ? "selected" : ""}`}
                      onClick={() => toggleId(systemIds, sys.id, setSystemIds)}
                    >
                      {sys.name}
                    </button>
                  ))}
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
                  Save MCQ
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
