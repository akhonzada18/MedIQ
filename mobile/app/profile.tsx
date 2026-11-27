import React, { useState } from "react";
import { Alert, ScrollView, StyleSheet, Text, View } from "react-native";
import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "../src/api/client";
import { ExamItem } from "../src/types/api";
import { useAuthStore } from "../src/store/authStore";
import { ThemeMode, useTheme } from "../src/theme/ThemeProvider";
import {
  Card,
  Chip,
  InputField,
  PrimaryButton,
  SectionTitle,
} from "../src/components/UI";

export default function ProfileScreen() {
  const { colors, mode, setMode } = useTheme();
  const { user, refreshMe, logout } = useAuthStore();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [primaryExamId, setPrimaryExamId] = useState<number | null>(
    user?.profile?.primary_exam_id ?? null
  );
  const [saving, setSaving] = useState(false);

  const { data: exams = [] } = useQuery({
    queryKey: ["exams"],
    queryFn: () => apiRequest<ExamItem[]>("/taxonomy/exams/", { skipAuth: true }),
  });

  const handleSave = async () => {
    setSaving(true);
    try {
      await apiRequest("/me/", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName,
          profile: {
            primary_exam_id: primaryExamId,
            target_exam_ids: primaryExamId ? [primaryExamId] : [],
            theme_preference: mode,
          },
        }),
      });
      await refreshMe();
      Alert.alert("Saved", "Profile and preferences updated.");
    } catch (err: any) {
      Alert.alert("Error", err?.message || "Could not update profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.background }}
      contentContainerStyle={styles.content}
    >
      <Card>
        <Text style={[styles.email, { color: colors.textSecondary }]}>
          {user?.email}
        </Text>
        <InputField label="Full Name" value={fullName} onChangeText={setFullName} />
      </Card>

      <SectionTitle title="Target Exam" />
      <Card>
        <View style={styles.chipWrap}>
          {exams.map((exam) => (
            <Chip
              key={exam.id}
              label={`${exam.code} (${exam.question_count})`}
              selected={primaryExamId === exam.id}
              onPress={() => setPrimaryExamId(exam.id)}
            />
          ))}
        </View>
      </Card>

      <SectionTitle title="Appearance" />
      <Card>
        <View style={styles.chipWrap}>
          {(["LIGHT", "DARK", "SYSTEM"] as ThemeMode[]).map((m) => (
            <Chip
              key={m}
              label={m === "LIGHT" ? "Light" : m === "DARK" ? "Dark" : "System"}
              selected={mode === m}
              onPress={() => setMode(m)}
            />
          ))}
        </View>
      </Card>

      <PrimaryButton
        title="Save Changes"
        onPress={handleSave}
        loading={saving}
        style={{ marginBottom: 12 }}
      />
      <PrimaryButton title="Sign Out" variant="danger" onPress={logout} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16, paddingBottom: 40 },
  email: { fontSize: 13, marginBottom: 12 },
  chipWrap: { flexDirection: "row", flexWrap: "wrap" },
});
