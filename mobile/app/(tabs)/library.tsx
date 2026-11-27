import React, { useState } from "react";
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiRequest } from "../../src/api/client";
import {
  BookmarkItem,
  ExamSessionDetail,
  ExamSessionSummary,
  ProgressAnalytics,
} from "../../src/types/api";
import { useTheme } from "../../src/theme/ThemeProvider";
import { Card, Chip, PrimaryButton, SectionTitle } from "../../src/components/UI";

export default function LibraryScreen() {
  const { colors } = useTheme();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<"progress" | "bookmarks" | "history">("progress");
  const [launching, setLaunching] = useState(false);

  const { data: analytics } = useQuery({
    queryKey: ["analytics"],
    queryFn: () => apiRequest<ProgressAnalytics>("/progress/analytics/"),
  });

  const { data: bookmarksResp } = useQuery({
    queryKey: ["bookmarks"],
    queryFn: () => apiRequest<{ results: BookmarkItem[] }>("/bookmarks/"),
  });
  const bookmarks = bookmarksResp?.results ?? [];

  const { data: history = [] } = useQuery({
    queryKey: ["history"],
    queryFn: () => apiRequest<ExamSessionSummary[]>("/sessions/"),
  });

  const launchRevision = async (type: "INCORRECT_REVISION" | "BOOKMARK_REVIEW") => {
    setLaunching(true);
    try {
      const session = await apiRequest<ExamSessionDetail>("/sessions/", {
        method: "POST",
        body: JSON.stringify({ session_type: type, question_count: 20 }),
      });
      router.push(`/exam/${session.id}`);
    } catch (err: any) {
      Alert.alert("Nothing to revise", err?.message || "No matching questions yet.");
    } finally {
      setLaunching(false);
    }
  };

  const removeBookmark = async (questionId: string) => {
    await apiRequest(`/bookmarks/${questionId}/`, { method: "DELETE" });
    queryClient.invalidateQueries({ queryKey: ["bookmarks"] });
    queryClient.invalidateQueries({ queryKey: ["analytics"] });
  };

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.background }}
      contentContainerStyle={styles.content}
    >
      <View style={styles.segment}>
        <Chip
          label="Progress"
          selected={tab === "progress"}
          onPress={() => setTab("progress")}
        />
        <Chip
          label={`Bookmarks (${bookmarks.length})`}
          selected={tab === "bookmarks"}
          onPress={() => setTab("bookmarks")}
        />
        <Chip
          label="History"
          selected={tab === "history"}
          onPress={() => setTab("history")}
        />
      </View>

      {tab === "progress" ? (
        <View>
          <Card>
            <View style={styles.row}>
              <View style={styles.statCell}>
                <Text style={[styles.statVal, { color: colors.primary }]}>
                  {analytics?.overall_accuracy_percent ?? 0}%
                </Text>
                <Text style={{ color: colors.textSecondary, fontSize: 12 }}>Accuracy</Text>
              </View>
              <View style={styles.statCell}>
                <Text style={[styles.statVal, { color: colors.text }]}>
                  {analytics?.total_answered ?? 0}
                </Text>
                <Text style={{ color: colors.textSecondary, fontSize: 12 }}>Solved</Text>
              </View>
              <View style={styles.statCell}>
                <Text style={[styles.statVal, { color: colors.danger }]}>
                  {analytics?.incorrect_pool_count ?? 0}
                </Text>
                <Text style={{ color: colors.textSecondary, fontSize: 12 }}>Incorrect</Text>
              </View>
            </View>
            <PrimaryButton
              title={`Revise Incorrect (${analytics?.incorrect_pool_count ?? 0})`}
              onPress={() => launchRevision("INCORRECT_REVISION")}
              loading={launching}
              disabled={(analytics?.incorrect_pool_count ?? 0) === 0}
              style={{ marginTop: 14 }}
            />
          </Card>

          <SectionTitle title="Subject Accuracy" />
          {(analytics?.subject_breakdown ?? []).length === 0 ? (
            <Card>
              <Text style={{ color: colors.textSecondary }}>
                Complete practice questions to see subject-wise accuracy.
              </Text>
            </Card>
          ) : (
            analytics?.subject_breakdown.map((sb) => (
              <Card key={sb.subject_id}>
                <View style={styles.between}>
                  <Text style={[styles.itemTitle, { color: colors.text }]}>
                    {sb.subject_name}
                  </Text>
                  <Text style={{ color: colors.primary, fontWeight: "700" }}>
                    {sb.accuracy_percent}% ({sb.correct}/{sb.answered})
                  </Text>
                </View>
              </Card>
            ))
          )}
        </View>
      ) : null}

      {tab === "bookmarks" ? (
        <View>
          {bookmarks.length > 0 ? (
            <PrimaryButton
              title="Practice Bookmarked Questions"
              onPress={() => launchRevision("BOOKMARK_REVIEW")}
              loading={launching}
              style={{ marginBottom: 12 }}
            />
          ) : null}
          {bookmarks.length === 0 ? (
            <Card>
              <Text style={{ color: colors.textSecondary }}>
                No bookmarked questions yet. Tap the bookmark icon during practice to save questions here.
              </Text>
            </Card>
          ) : (
            bookmarks.map((bm) => (
              <Card key={bm.id}>
                <Text style={{ color: colors.primary, fontSize: 12, fontWeight: "700" }}>
                  {bm.public_code} · {bm.subjects.join(", ")}
                </Text>
                <Text style={[styles.stem, { color: colors.text }]}>{bm.stem}</Text>
                <Pressable
                  onPress={() => removeBookmark(bm.question_id)}
                  style={{ marginTop: 8 }}
                >
                  <Text style={{ color: colors.danger, fontSize: 13, fontWeight: "600" }}>
                    Remove Bookmark
                  </Text>
                </Pressable>
              </Card>
            ))
          )}
        </View>
      ) : null}

      {tab === "history" ? (
        <View>
          {history.length === 0 ? (
            <Card>
              <Text style={{ color: colors.textSecondary }}>No practice sessions yet.</Text>
            </Card>
          ) : (
            history.map((sess) => (
              <Pressable
                key={sess.id}
                onPress={() => router.push(`/exam/${sess.id}`)}
              >
                <Card>
                  <View style={styles.between}>
                    <Text style={[styles.itemTitle, { color: colors.text, flex: 1 }]}>
                      {sess.title}
                    </Text>
                    <Text
                      style={{
                        color:
                          sess.status === "COMPLETED" ? colors.success : colors.warning,
                        fontSize: 12,
                        fontWeight: "700",
                      }}
                    >
                      {sess.status === "COMPLETED" ? `${sess.score_percent}%` : "In Progress"}
                    </Text>
                  </View>
                  <Text style={{ color: colors.textSecondary, fontSize: 12, marginTop: 4 }}>
                    {sess.answered_count}/{sess.total_questions} answered
                  </Text>
                </Card>
              </Pressable>
            ))
          )}
        </View>
      ) : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16, paddingBottom: 40 },
  segment: { flexDirection: "row", marginBottom: 14 },
  row: { flexDirection: "row", justifyContent: "space-around" },
  statCell: { alignItems: "center" },
  statVal: { fontSize: 22, fontWeight: "800" },
  between: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  itemTitle: { fontSize: 15, fontWeight: "700" },
  stem: { fontSize: 14, lineHeight: 20, marginTop: 4 },
});
