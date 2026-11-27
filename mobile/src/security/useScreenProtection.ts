import { useEffect } from "react";
import { Alert, Platform } from "react-native";
import * as ScreenCapture from "expo-screen-capture";
import { apiRequest } from "../api/client";
import { getDeviceId, getDeviceName } from "./device";

/**
 * Prevents screenshots & screen recording on Android (FLAG_SECURE) and iOS,
 * and logs any detected screenshot attempt to the Med IQ security audit log.
 */
export function useScreenProtection(enabled: boolean, screenName = "protected") {
  useEffect(() => {
    if (!enabled || Platform.OS === "web") return;

    let active = true;
    ScreenCapture.preventScreenCaptureAsync().catch(() => {
      // Ignore on unsupported simulators/environments
    });

    const subscription = ScreenCapture.addScreenshotListener(async () => {
      if (!active) return;
      Alert.alert(
        "Protected Medical Content",
        "Screenshots and screen recording are restricted on Med IQ to protect exam content. This event has been logged."
      );
      try {
        const deviceId = await getDeviceId();
        await apiRequest("/security/events/", {
          method: "POST",
          body: JSON.stringify({
            event_type: "SCREENSHOT_ATTEMPT",
            device_id: deviceId,
            device_name: getDeviceName(),
            screen_name: screenName,
            detail: `Screenshot detected on ${Platform.OS}`,
          }),
        });
      } catch {
        // Best-effort audit logging
      }
    });

    return () => {
      active = false;
      subscription.remove();
      ScreenCapture.allowScreenCaptureAsync().catch(() => {});
    };
  }, [enabled, screenName]);
}
