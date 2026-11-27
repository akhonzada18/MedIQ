import React, { useEffect, useState } from "react";
import { adminFetch } from "../api";

interface SectionDraft {
  order: number;
  section_type: string;
  heading: string;
  body: string;
}

interface TheoryItem {
  id: string;
  title: string;
  summary: string;
  subject: number;
  subject_name: string;
  system: number | null;
  status: string;
  sections: SectionDraft[];
  linked_question_ids: string[];
}

interface TaxItem {
  id: number;
  name: string;
}

interface QuestionBrief {
  id: string;
  public_code: string;
  stem: string;
}

export function TheoryPage() {
  const [articles, setArticles] = useState<TheoryItem[]>([]);
  const [subjects, setSubjects] = useState<TaxItem[]>([]);
  const [systems, setSystems] = useState<TaxItem[]>([]);
  const [questions, setQuestions] = useState<QuestionBrief[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState<TheoryItem | null>(null);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [subjectId, setSubjectId] = useState<number>(0);
  const [systemId, setSystemId] = useState<string>("");
  const [sections, setSections] = useState<SectionDraft[]>([]);
  const [linkedIds, setLinkedIds] = useState<string[]>([]);

  const load = async () => {
    const [arts, sub, sys, qs] = await Promise.all([
      adminFetch<TheoryItem[]>("/admin/theory/"),
      adminFetch<TaxItem[]>("/admin/subjects/"),
      adminFetch<TaxItem[]>("/admin/systems/"),
      adminFetch<QuestionBrief[]>("/admin/questions/"),
    ]);
    setArticles(arts);
    setSubjects(sub);
    setSystems(sys);
    setQuestions(qs);
    if (sub.length && !subjectId) setSubjectId(sub[0].id);
  };

  useEffect(() => {
    load().catch((e) => setMsg({ type: "error", text: e.message }));
  }, []);

  const openCreate = () => {
    setEditing(null);
    setTitle("");
    setSummary("");
    setSubjectId(subjects[0]?.id || 0);
    setSystemId("");
    setSections([{ order: 1, section_type: "PARAGRAPH", heading: "", body: "" }]);
    setLinkedIds([]);
    setShowModal(true);
  };

  const openEdit = (a: TheoryItem) => {
    setEditing(a);
    setTitle(a.title);
    setSummary(a.summary || "");
    setSubjectId(a.subject);
    setSystemId(a.system ? String(a.system) : "");
    setSections(
      a.sections.length
        ? a.sections
        : [{ order: 1, section_type: "PARAGRAPH", heading: "", body: "" }]
    );
    setLinkedIds(a.linked_question_ids || []);
    setShowModal(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      title,
      summary,
      subject: subjectId,
      system: systemId ? Number(systemId) : null,
      sections: sections.map((s, i) => ({ ...s, order: i + 1 })),
      linked_question_ids: linkedIds,
    };
    try {
      if (editing) {
        await adminFetch(`/admin/theory/${editing.id}/`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await adminFetch("/admin/theory/", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      setShowModal(false);
      setMsg({ type: "success", text: "Theory article saved." });
      await load();
    } catch (err: any) {
      setMsg({ type: "error", text: err.message });
    }
  };

  const transition = async (a: TheoryItem, nextStatus: string) => {
    try {
      await adminFetch(`/admin/theory/${a.id}/transition/`, {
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
          <h1 className="page-title">Theory & Study Notes</h1>
          <p className="page-sub">
            Author structured medical notes with headings, bullet points, callouts, and linked MCQs.
          </p>
        </div>
        <button className="btn" onClick={openCreate}>
          + Add Theory Article
        </button>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th>Article</th>
              <th>Subject</th>
              <th>Sections / Linked MCQs</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {articles.map((a) => (
              <tr key={a.id}>
                <td>
                  <strong>{a.title}</strong>
                  <div style={{ fontSize: 12, color: "var(--muted)" }}>{a.summary}</div>
                </td>
                <td>{a.subject_name}</td>
                <td>
                  {a.sections.length} blocks · {a.linked_question_ids.length} MCQs
                </td>
                <td>
                  <span className={`badge badge-${a.status}`}>
                    {a.status.replace("_", " ")}
                  </span>
                </td>
                <td>
                  <div className="row" style={{ gap: 6 }}>
                    <button className="btn btn-secondary btn-sm" onClick={() => openEdit(a)}>
                      Edit
                    </button>
                    {a.status !== "APPROVED" && a.status !== "PUBLISHED" && (
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => transition(a, "APPROVED")}
                      >
                        Approve
                      </button>
                    )}
                    {a.status === "APPROVED" && (
                      <button
                        className="btn btn-sm"
                        onClick={() => transition(a, "PUBLISHED")}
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
              {editing ? "Edit Theory Article" : "New Theory Article"}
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
              <div className="field">
                <label>Summary</label>
                <input
                  className="input"
                  value={summary}
                  onChange={(e) => setSummary(e.target.value)}
                />
              </div>
              <div className="grid-2">
                <div className="field">
                  <label>Subject</label>
                  <select
                    className="select"
                    value={subjectId}
                    onChange={(e) => setSubjectId(Number(e.target.value))}
                  >
                    {subjects.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>System (optional)</label>
                  <select
                    className="select"
                    value={systemId}
                    onChange={(e) => setSystemId(e.target.value)}
                  >
                    <option value="">None</option>
                    {systems.map((sys) => (
                      <option key={sys.id} value={sys.id}>
                        {sys.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="field">
                <label>Structured Content Sections</label>
                {sections.map((sec, idx) => (
                  <div
                    key={idx}
                    style={{
                      border: "1px solid var(--border)",
                      borderRadius: 10,
                      padding: 12,
                      marginBottom: 10,
                    }}
                  >
                    <div className="row" style={{ marginBottom: 8 }}>
                      <select
                        className="select"
                        style={{ maxWidth: 200 }}
                        value={sec.section_type}
                        onChange={(e) =>
                          setSections(
                            sections.map((s, i) =>
                              i === idx ? { ...s, section_type: e.target.value } : s
                            )
                          )
                        }
                      >
                        <option value="HEADING">Heading</option>
                        <option value="PARAGRAPH">Paragraph</option>
                        <option value="BULLET_LIST">Bullet List</option>
                        <option value="CALLOUT">High-Yield Callout</option>
                      </select>
                      <input
                        className="input"
                        style={{ flex: 1 }}
                        placeholder="Section heading (optional)"
                        value={sec.heading}
                        onChange={(e) =>
                          setSections(
                            sections.map((s, i) =>
                              i === idx ? { ...s, heading: e.target.value } : s
                            )
                          )
                        }
                      />
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() =>
                          setSections(sections.filter((_, i) => i !== idx))
                        }
                      >
                        Remove
                      </button>
                    </div>
                    <textarea
                      className="textarea"
                      placeholder="Section content..."
                      value={sec.body}
                      onChange={(e) =>
                        setSections(
                          sections.map((s, i) =>
                            i === idx ? { ...s, body: e.target.value } : s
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
                    setSections([
                      ...sections,
                      {
                        order: sections.length + 1,
                        section_type: "PARAGRAPH",
                        heading: "",
                        body: "",
                      },
                    ])
                  }
                >
                  + Add Section Block
                </button>
              </div>

              <div className="field">
                <label>Link Relevant MCQs ({linkedIds.length} linked)</label>
                <div
                  style={{
                    maxHeight: 160,
                    overflowY: "auto",
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    padding: 8,
                  }}
                >
                  {questions.map((q) => {
                    const checked = linkedIds.includes(q.id);
                    return (
                      <label
                        key={q.id}
                        style={{
                          display: "flex",
                          gap: 8,
                          padding: "4px",
                          color: "var(--text)",
                          fontWeight: 400,
                        }}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() =>
                            setLinkedIds(
                              checked
                                ? linkedIds.filter((id) => id !== q.id)
                                : [...linkedIds, q.id]
                            )
                          }
                        />
                        <span>
                          <strong>{q.public_code}</strong> — {q.stem.slice(0, 80)}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>

              <div className="row" style={{ justifyContent: "flex-end", marginTop: 14 }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn">
                  Save Theory Article
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
