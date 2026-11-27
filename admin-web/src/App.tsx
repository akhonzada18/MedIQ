import React, { useEffect, useState } from "react";
import {
  BookOpen,
  FileSpreadsheet,
  FileText,
  FolderTree,
  LayoutDashboard,
  ListChecks,
  LogOut,
  ShieldAlert,
} from "lucide-react";
import { adminFetch, getAdminToken, setAdminToken } from "./api";
import { BulkImportPage } from "./pages/BulkImportPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PastPapersPage } from "./pages/PastPapersPage";
import { QuestionsPage } from "./pages/QuestionsPage";
import { TaxonomyPage } from "./pages/TaxonomyPage";
import { TheoryPage } from "./pages/TheoryPage";
import { UsersSecurityPage } from "./pages/UsersSecurityPage";

type TabId =
  | "overview"
  | "questions"
  | "import"
  | "papers"
  | "theory"
  | "taxonomy"
  | "security";

export default function App() {
  const [authed, setAuthed] = useState(Boolean(getAdminToken()));
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [email, setEmail] = useState("admin@mediq.local");
  const [password, setPassword] = useState("AdminPass123!");
  const [loginError, setLoginError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!authed) return;
    adminFetch("/admin/overview/").catch(() => {
      setAdminToken(null);
      setAuthed(false);
    });
  }, [authed]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError("");
    setLoading(true);
    try {
      const tokens = await adminFetch<{ access: string }>("/auth/login/", {
        method: "POST",
        skipAuth: true,
        body: JSON.stringify({
          email,
          password,
          device_id: "web-admin-portal",
          device_name: "Web Admin Portal",
        }),
      });
      setAdminToken(tokens.access);
      // Verify staff permissions
      await adminFetch("/admin/overview/");
      setAuthed(true);
    } catch (err: any) {
      setAdminToken(null);
      setLoginError(err.message || "Invalid admin credentials.");
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    setAdminToken(null);
    setAuthed(false);
  };

  if (!authed) {
    return (
      <div className="login-page">
        <div className="login-card">
          <div className="row" style={{ marginBottom: 18 }}>
            <div className="brand-mark">M</div>
            <div>
              <div style={{ fontWeight: 800, fontSize: 19 }}>Med IQ Admin Portal</div>
              <div style={{ fontSize: 12.5, color: "var(--muted)" }}>
                Medical Content & Exam Management
              </div>
            </div>
          </div>
          {loginError && <div className="alert alert-error">{loginError}</div>}
          <form onSubmit={handleLogin}>
            <div className="field">
              <label>Admin Email</label>
              <input
                className="input"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label>Password</label>
              <input
                className="input"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <button
              className="btn"
              style={{ width: "100%", justifyContent: "center" }}
              disabled={loading}
            >
              {loading ? "Signing in..." : "Sign In to Portal"}
            </button>
          </form>
        </div>
      </div>
    );
  }

  const navItems: Array<{ id: TabId; label: string; icon: React.ReactNode }> = [
    { id: "overview", label: "Overview", icon: <LayoutDashboard size={17} /> },
    { id: "questions", label: "MCQ Bank", icon: <ListChecks size={17} /> },
    { id: "import", label: "Bulk Import", icon: <FileSpreadsheet size={17} /> },
    { id: "papers", label: "Past Papers", icon: <FileText size={17} /> },
    { id: "theory", label: "Theory Notes", icon: <BookOpen size={17} /> },
    { id: "taxonomy", label: "Curriculum", icon: <FolderTree size={17} /> },
    { id: "security", label: "Users & Security", icon: <ShieldAlert size={17} /> },
  ];

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">M</div>
          <div>
            <div className="brand-title">Med IQ</div>
            <div className="brand-sub">Web Admin Portal</div>
          </div>
        </div>

        <nav>
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-btn ${activeTab === item.id ? "active" : ""}`}
              onClick={() => setActiveTab(item.id)}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button className="nav-btn" onClick={handleLogout}>
            <LogOut size={17} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      <main className="main">
        {activeTab === "overview" && (
          <OverviewPage onNavigate={(t) => setActiveTab(t as TabId)} />
        )}
        {activeTab === "questions" && <QuestionsPage />}
        {activeTab === "import" && <BulkImportPage />}
        {activeTab === "papers" && <PastPapersPage />}
        {activeTab === "theory" && <TheoryPage />}
        {activeTab === "taxonomy" && <TaxonomyPage />}
        {activeTab === "security" && <UsersSecurityPage />}
      </main>
    </div>
  );
}
