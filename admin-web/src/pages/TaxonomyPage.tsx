import React, { useEffect, useState } from "react";
import { adminFetch } from "../api";

interface TaxRow {
  id: number;
  name: string;
  code?: string;
}

export function TaxonomyPage() {
  const [exams, setExams] = useState<TaxRow[]>([]);
  const [subjects, setSubjects] = useState<TaxRow[]>([]);
  const [systems, setSystems] = useState<TaxRow[]>([]);
  const [topics, setTopics] = useState<TaxRow[]>([]);
  const [examName, setExamName] = useState("");
  const [examCode, setExamCode] = useState("");
  const [subjectName, setSubjectName] = useState("");
  const [systemName, setSystemName] = useState("");
  const [topicName, setTopicName] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    const [ex, sub, sys, top] = await Promise.all([
      adminFetch<TaxRow[]>("/admin/exams/"),
      adminFetch<TaxRow[]>("/admin/subjects/"),
      adminFetch<TaxRow[]>("/admin/systems/"),
      adminFetch<TaxRow[]>("/admin/topics/"),
    ]);
    setExams(ex);
    setSubjects(sub);
    setSystems(sys);
    setTopics(top);
  };

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, []);

  const addItem = async (url: string, body: Record<string, any>, reset: () => void) => {
    setError("");
    try {
      await adminFetch(url, { method: "POST", body: JSON.stringify(body) });
      reset();
      await load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Curriculum & Taxonomy</h1>
          <p className="page-sub">Manage exams, subjects, organ systems, and topics.</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Exams ({exams.length})</h3>
          <div className="row" style={{ marginBottom: 12 }}>
            <input
              className="input"
              style={{ width: 90 }}
              placeholder="Code"
              value={examCode}
              onChange={(e) => setExamCode(e.target.value)}
            />
            <input
              className="input"
              style={{ flex: 1 }}
              placeholder="Exam Name"
              value={examName}
              onChange={(e) => setExamName(e.target.value)}
            />
            <button
              className="btn btn-sm"
              onClick={() =>
                examCode &&
                examName &&
                addItem("/admin/exams/", { code: examCode, name: examName }, () => {
                  setExamCode("");
                  setExamName("");
                })
              }
            >
              Add
            </button>
          </div>
          {exams.map((e) => (
            <div key={e.id} style={{ padding: "6px 0", borderBottom: "1px solid var(--border)" }}>
              <strong>{e.code}</strong> — {e.name}
            </div>
          ))}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Subjects ({subjects.length})</h3>
          <div className="row" style={{ marginBottom: 12 }}>
            <input
              className="input"
              style={{ flex: 1 }}
              placeholder="Subject Name"
              value={subjectName}
              onChange={(e) => setSubjectName(e.target.value)}
            />
            <button
              className="btn btn-sm"
              onClick={() =>
                subjectName &&
                addItem("/admin/subjects/", { name: subjectName }, () => setSubjectName(""))
              }
            >
              Add
            </button>
          </div>
          {subjects.map((s) => (
            <div key={s.id} style={{ padding: "6px 0", borderBottom: "1px solid var(--border)" }}>
              {s.name}
            </div>
          ))}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Systems ({systems.length})</h3>
          <div className="row" style={{ marginBottom: 12 }}>
            <input
              className="input"
              style={{ flex: 1 }}
              placeholder="System Name"
              value={systemName}
              onChange={(e) => setSystemName(e.target.value)}
            />
            <button
              className="btn btn-sm"
              onClick={() =>
                systemName &&
                addItem("/admin/systems/", { name: systemName }, () => setSystemName(""))
              }
            >
              Add
            </button>
          </div>
          {systems.map((s) => (
            <div key={s.id} style={{ padding: "6px 0", borderBottom: "1px solid var(--border)" }}>
              {s.name}
            </div>
          ))}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Topics ({topics.length})</h3>
          <div className="row" style={{ marginBottom: 12 }}>
            <input
              className="input"
              style={{ flex: 1 }}
              placeholder="Topic Name"
              value={topicName}
              onChange={(e) => setTopicName(e.target.value)}
            />
            <button
              className="btn btn-sm"
              onClick={() =>
                topicName &&
                addItem("/admin/topics/", { name: topicName }, () => setTopicName(""))
              }
            >
              Add
            </button>
          </div>
          {topics.map((t) => (
            <div key={t.id} style={{ padding: "6px 0", borderBottom: "1px solid var(--border)" }}>
              {t.name}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
