import React, { useEffect, useState } from "react";
import { adminFetch } from "../api";

interface AdminUserRow {
  id: string;
  email: string;
  full_name: string;
  is_staff: boolean;
  is_active: boolean;
  device_lock_enabled: boolean;
  active_device_id: string;
  active_device_name: string;
}

interface SecurityEventRow {
  id: string;
  user_email: string;
  event_type: string;
  device_name: string;
  screen_name: string;
  detail: string;
  created_at: string;
}

export function UsersSecurityPage() {
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [events, setEvents] = useState<SecurityEventRow[]>([]);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const load = async () => {
    const [u, ev] = await Promise.all([
      adminFetch<AdminUserRow[]>("/admin/users/"),
      adminFetch<SecurityEventRow[]>("/admin/security-events/"),
    ]);
    setUsers(u);
    setEvents(ev);
  };

  useEffect(() => {
    load().catch((e) => setMsg({ type: "error", text: e.message }));
  }, []);

  const toggleLock = async (u: AdminUserRow) => {
    try {
      await adminFetch(`/admin/users/${u.id}/`, {
        method: "PATCH",
        body: JSON.stringify({ device_lock_enabled: !u.device_lock_enabled }),
      });
      await load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const resetDevice = async (u: AdminUserRow) => {
    try {
      await adminFetch(`/admin/users/${u.id}/reset-device/`, { method: "POST" });
      setMsg({ type: "success", text: `Reset bound device and signed out ${u.email}.` });
      await load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Users & Device Security</h1>
          <p className="page-sub">
            Enforce 1-device subscription lock, reset bound phones, and monitor screenshot alerts.
          </p>
        </div>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Registered Accounts</h3>
        <table className="table">
          <thead>
            <tr>
              <th>User</th>
              <th>Bound Device</th>
              <th>Hard Device Lock</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>
                  <strong>{u.full_name || u.email}</strong>
                  <div style={{ fontSize: 12, color: "var(--muted)" }}>
                    {u.email} {u.is_staff ? "· Admin" : ""}
                  </div>
                </td>
                <td>
                  {u.active_device_name || u.active_device_id ? (
                    <span>{u.active_device_name || u.active_device_id}</span>
                  ) : (
                    <span style={{ color: "var(--muted)" }}>Not bound</span>
                  )}
                </td>
                <td>
                  <span
                    className={`badge ${
                      u.device_lock_enabled ? "badge-PUBLISHED" : "badge-DRAFT"
                    }`}
                  >
                    {u.device_lock_enabled ? "Locked (1 Device)" : "Single Active Session"}
                  </span>
                </td>
                <td>
                  <div className="row" style={{ gap: 6 }}>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => toggleLock(u)}
                    >
                      {u.device_lock_enabled ? "Disable Hard Lock" : "Enable Hard Lock"}
                    </button>
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={() => resetDevice(u)}
                    >
                      Reset Device
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Security Audit Log</h3>
        {events.length === 0 ? (
          <p style={{ color: "var(--muted)", margin: 0 }}>No security events recorded yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Event</th>
                <th>User</th>
                <th>Device / Screen</th>
                <th>Detail</th>
              </tr>
            </thead>
            <tbody>
              {events.map((ev) => (
                <tr key={ev.id}>
                  <td>
                    <span className="badge badge-DANGER">{ev.event_type}</span>
                  </td>
                  <td>{ev.user_email}</td>
                  <td>
                    {ev.device_name || "—"} {ev.screen_name ? `(${ev.screen_name})` : ""}
                  </td>
                  <td>{ev.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
