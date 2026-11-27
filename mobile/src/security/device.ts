import * as SecureStore from "expo-secure-store";
import Constants from "expo-constants";
import { Platform } from "react-native";

const DEVICE_ID_KEY = "mediq_device_id";
let cachedDeviceId: string | null = null;

function generateRandomId(): string {
  const bytes = Array.from({ length: 16 }, () =>
    Math.floor(Math.random() * 256)
      .toString(16)
      .padStart(2, "0")
  ).join("");
  return `dev-${Platform.OS}-${bytes}`;
}

export async function getDeviceId(): Promise<string> {
  if (cachedDeviceId) return cachedDeviceId;
  if (Platform.OS === "web") {
    cachedDeviceId = generateRandomId();
    return cachedDeviceId;
  }
  const existing = await SecureStore.getItemAsync(DEVICE_ID_KEY);
  if (existing) {
    cachedDeviceId = existing;
    return existing;
  }
  const created = generateRandomId();
  await SecureStore.setItemAsync(DEVICE_ID_KEY, created);
  cachedDeviceId = created;
  return created;
}

export function getDeviceName(): string {
  const os = Platform.OS === "ios" ? "iOS" : Platform.OS === "android" ? "Android" : "Web";
  const name = Constants.deviceName || `${os} Device`;
  return `${os} (${name})`.slice(0, 150);
}
