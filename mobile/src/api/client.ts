import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";
import { getDeviceId, getDeviceName } from "../security/device";

const API_BASE =
  process.env.EXPO_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

const ACCESS_KEY = "mediq_access_token";
const REFRESH_KEY = "mediq_refresh_token";

let memoryAccess: string | null = null;
let memoryRefresh: string | null = null;
let onSessionRevoked: ((message: string) => void) | null = null;

export function setSessionRevokedHandler(handler: (message: string) => void) {
  onSessionRevoked = handler;
}

async function storageSet(key: string, value: string) {
  if (Platform.OS === "web") {
    if (key === ACCESS_KEY) memoryAccess = value;
    else memoryRefresh = value;
    return;
  }
  await SecureStore.setItemAsync(key, value);
}

async function storageGet(key: string): Promise<string | null> {
  if (Platform.OS === "web") {
    return key === ACCESS_KEY ? memoryAccess : memoryRefresh;
  }
  return SecureStore.getItemAsync(key);
}

async function storageDelete(key: string) {
  if (Platform.OS === "web") {
    if (key === ACCESS_KEY) memoryAccess = null;
    else memoryRefresh = null;
    return;
  }
  await SecureStore.deleteItemAsync(key);
}

export async function saveTokens(access: string, refresh: string) {
  memoryAccess = access;
  memoryRefresh = refresh;
  await storageSet(ACCESS_KEY, access);
  await storageSet(REFRESH_KEY, refresh);
}

export async function clearTokens() {
  memoryAccess = null;
  memoryRefresh = null;
  await storageDelete(ACCESS_KEY);
  await storageDelete(REFRESH_KEY);
}

export async function getAccessToken(): Promise<string | null> {
  if (memoryAccess) return memoryAccess;
  memoryAccess = await storageGet(ACCESS_KEY);
  return memoryAccess;
}

async function tryRefreshToken(): Promise<{ access: string | null; revokedMessage?: string }> {
  const refresh = memoryRefresh || (await storageGet(REFRESH_KEY));
  if (!refresh) return { access: null };

  const res = await fetch(`${API_BASE}/auth/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;

  if (!res.ok) {
    await clearTokens();
    if (data?.code === "device_session_revoked") {
      return {
        access: null,
        revokedMessage:
          data.detail ||
          "Your account was signed in on another device. Only one active device is allowed.",
      };
    }
    return { access: null };
  }
  if (data?.access) {
    await saveTokens(data.access, data.refresh || refresh);
    return { access: data.access };
  }
  return { access: null };
}

export class ApiError extends Error {
  status: number;
  code?: string;
  payload: unknown;
  constructor(status: number, message: string, payload?: unknown, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
    this.payload = payload;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit & { skipAuth?: boolean } = {}
): Promise<T> {
  const { skipAuth, headers, ...rest } = options;
  const token = skipAuth ? null : await getAccessToken();
  const deviceId = await getDeviceId();
  const deviceName = getDeviceName();

  const buildHeaders = (authToken: string | null): Record<string, string> => ({
    "Content-Type": "application/json",
    "X-Device-Id": deviceId,
    "X-Device-Name": deviceName,
    ...(headers as Record<string, string>),
    ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
  });

  let response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: buildHeaders(token),
  });

  if (response.status === 401 && !skipAuth) {
    const clonedText = await response.clone().text();
    const clonedPayload = clonedText ? JSON.parse(clonedText) : null;

    if (clonedPayload?.code === "device_session_revoked") {
      await clearTokens();
      const msg =
        clonedPayload.detail ||
        "Your account was signed in on another device. Only one active device is allowed.";
      onSessionRevoked?.(msg);
      throw new ApiError(401, msg, clonedPayload, "device_session_revoked");
    }

    const refreshed = await tryRefreshToken();
    if (refreshed.revokedMessage) {
      onSessionRevoked?.(refreshed.revokedMessage);
      throw new ApiError(401, refreshed.revokedMessage, null, "device_session_revoked");
    }
    if (refreshed.access) {
      response = await fetch(`${API_BASE}${path}`, {
        ...rest,
        headers: buildHeaders(refreshed.access),
      });
    }
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const payload = text ? JSON.parse(text) : null;

  if (!response.ok) {
    const message =
      (payload && (payload.detail || payload.message)) ||
      `Request failed with status ${response.status}`;
    throw new ApiError(response.status, String(message), payload, payload?.code);
  }

  return payload as T;
}
