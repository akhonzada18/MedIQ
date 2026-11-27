import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { useAuthStore } from "../store/authStore";
import { useTheme } from "../theme/ThemeProvider";

/**
 * Non-interactive forensic watermark overlay displaying the subscriber's email
 * and short account ID so camera photos of protected MCQs/theory remain traceable.
 */
export function WatermarkOverlay() {
  const user = useAuthStore((s) => s.user);
  const { isDark } = useTheme();

  if (!user) return null;
  const label = `${user.email} · ${user.id.slice(0, 8).toUpperCase()}`;
  const textColor = isDark
    ? "rgba(255, 255, 255, 0.06)"
    : "rgba(15, 23, 42, 0.06)";

  return (
    <View pointerEvents="none" style={styles.overlay} testID="watermark-overlay">
      {[0, 1, 2, 3].map((row) => (
        <Text
          key={row}
          selectable={false}
          numberOfLines={1}
          style={[styles.watermarkText, { color: textColor }]}
        >
          {label}   {label}
        </Text>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: {
    position: "absolute",
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    justifyContent: "space-around",
    alignItems: "center",
    overflow: "hidden",
    zIndex: 99,
  },
  watermarkText: {
    fontSize: 14,
    fontWeight: "700",
    transform: [{ rotate: "-24deg" }],
    letterSpacing: 1,
  },
});
