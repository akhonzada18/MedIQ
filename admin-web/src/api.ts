const API_BASE =
  (import.meta.env.VITE_API_URL as string | undefined) ||
  "http://127.0.0.1:8000/api/v1";

const TOKEN_KEY = "mediq_admin_access";

export function getAdminToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setAdminToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export async function adminFetch<T>(
  path: string,
  options: RequestInit & { isFormData?: boolean; skipAuth?: boolean } = {}
): Promise<T> {
  const { isFormData, skipAuth, headers, ...rest } = options;
  const token = skipAuth ? null : getAdminToken();

  const reqHeaders: Record<string, string> = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(headers as Record<string, string>),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: reqHeaders,
  });

  if (res.status === 204) return undefined as T;

  const text = await res.text();
  const data = text ? JSON.parse(text) : null;

  if (!res.ok) {
    const msg =
      data?.detail ||
      (typeof data === "object" && data ? JSON.stringify(data) : `Error ${res.status}`);
    throw new Error(msg);
  }

  return data as T;
}

export async function downloadImportTemplate() {
  const token = getAdminToken();
  const res = await fetch(`${API_BASE}/admin/questions/import-template/`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error("Failed to download template.");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "mediq_mcq_template.csv";
  a.click();
  URL.revokeObjectURL(url);
}
