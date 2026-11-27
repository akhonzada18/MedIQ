import React from "react";
import {
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useRouter } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { Ionicons } from "@expo/vector-icons";
import { apiRequest } from "../../src/api/client";
import { DashboardData } from "../../src/types/api";
import { useAuthStore } from "../../src/store/authStore";
import { useTheme } from "../../src/theme/ThemeProvider";
import { Card, PrimaryButton, SectionTitle } from "../../src/components/UI";

export default function HomeDashboard() {
  const { colors } = useTheme();
  const router = useRouter();
  const user = useAuthStore((s) => s.user);

  const { data, isRefetching, refetch } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => apiRequest<DashboardData>("/dashboard/"),
  });

  const activeSession = data?.active_sessions?.[0];
  const stats = data?.stats;

  const quickActions = [
    {
      label: "MCQs",
      icon: "checkbox-outline" as const,
      route: "/(tabs)/practice?tab=mcq",
    },
    {
      label: "Past Papers",
      icon: "document-text-outline" as const,
      route: "/(tabs)/practice?tab=papers",
    },
    {
      label: "Mock Exams",
      icon: "timer-outline" as const,
      route: "/(tabs)/practice?tab=mock",
    },
    {
      label: "Theory",
      icon: "book-outline" as const,
      route: "/(tabs)/theory",
    },
  ];

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.background }}
      contentContainerStyle={styles.content}
      refreshControl={
        <RefreshControl refreshing={isRefetching} onRefresh={() => { refetch(); }} />
      }
    >
      <Text style={[styles.greeting, { color: colors.text }]}>
        Hello, {user?.full_name || "Doctor"}
      </Text>
      <Text style={[styles.subGreeting, { color: colors.textSecondary }]}>
        Stay consistent — pick up where you left off.
      </Text>

      {activeSession ? (
        <Card style={{ borderColor: colors.primary }}>
          <Text style={[styles.badge, { color: colors.primary }]}>
            CONTINUE SESSION
          </Text>
          <Text style={[styles.sessionTitle, { color: colors.text }]}>
            {activeSession.title}
          </Text>
          <Text style={[styles.sessionMeta, { color: colors.textSecondary }]}>
            {activeSession.answered_count} / {activeSession.total_questions} answered
          </Text>
          <PrimaryButton
            title="Resume Practice"
            onPress={() => router.push(`/exam/${activeSession.id}`)}
            style={{ marginTop: 12 }}
          />
        </Card>
      ) : null}

      <SectionTitle title="Quick Access" />
      <View style={styles.grid}>
        {quickActions.map((item) => (
          <Pressable
            key={item.label}
            onPress={() => router.push(item.route as any)}
            style={[
              styles.tile,
              { backgroundColor: colors.surface, borderColor: colors.border },
            ]}
          >
            <Ionicons name={item.icon} size={26} color={colors.primary} />
            <Text style={[styles.tileLabel, { color: colors.text }]}>
              {item.label}
            </Text>
          </Pressable>
        ))}
      </View>

      <SectionTitle title="Study Progress" />
      <Card>
        <View style={styles.statsRow}>
          <View style={styles.statBox}>
            <Text style={[styles.statVal, { color: colors.primary }]}>
              {stats?.total_questions_answered ?? 0}
            </Text>
            <Text style={[styles.statLbl, { color: colors.textSecondary }]}>
              Answered
            </Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statVal, { color: colors.success }]}>
              {stats?.accuracy_percent ?? 0}%
            </Text>
            <Text style={[styles.statLbl, { color: colors.textSecondary }]}>
              Accuracy
            </Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statVal, { color: colors.text }]}>
              {stats?.completed_sessions ?? 0}
            </Text>
            <Text style={[styles.statLbl, { color: colors.textSecondary }]}>
              Completed
            </Text>
          </View>
        </View>
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16, paddingBottom: 32 },
  greeting: { fontSize: 24, fontWeight: "800" },
  subGreeting: { fontSize: 14, marginTop: 2, marginBottom: 16 },
  badge: { fontSize: 11, fontWeight: "800", letterSpacing: 0.8 },
  sessionTitle: { fontSize: 17, fontWeight: "700", marginTop: 4 },
  sessionMeta: { fontSize: 13, marginTop: 2 },
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    marginBottom: 16,
  },
  tile: {
    width: "48%",
    borderRadius: 14,
    borderWidth: 1,
    padding: 18,
    marginBottom: 12,
    alignItems: "center",
    gap: 8,
  },
  tileLabel: { fontSize: 15, fontWeight: "600" },
  statsRow: { flexDirection: "row", justifyContent: "space-around" },
  statBox: { alignItems: "center" },
  statVal: { fontSize: 22, fontWeight: "800" },
  statLbl: { fontSize: 12, marginTop: 2 },
});
