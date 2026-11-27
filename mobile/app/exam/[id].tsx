import React, { useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { apiRequest } from "../../src/api/client";
import { ExamSessionDetail, SessionQuestionItem } from "../../src/types/api";
import { useTheme } from "../../src/theme/ThemeProvider";
import { MCQCard } from "../../src/components/MCQCard";
import { Card, PrimaryButton } from "../../src/components/UI";
import { WatermarkOverlay } from "../../src/components/WatermarkOverlay";

function formatClock(totalSeconds: number) {
  const safe = Math.max(0, totalSeconds);
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export default function ExamRunnerScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { colors } = useTheme();

  const [session, setSession] = useState<ExamSessionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const autoSubmittedRef = useRef(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await apiRequest<ExamSessionDetail>(`/sessions/${id}/`);
        if (!active) return;
        setSession(data);
        setCurrentIndex(
          Math.min(data.current_index || 0, Math.max(0, data.items.length - 1))
        );
        setElapsedSeconds(data.elapsed_seconds || 0);
      } catch (err: any) {
        Alert.alert("Error", err?.message || "Failed to load session.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [id]);

  // Timer tick when IN_PROGRESS
  useEffect(() => {
    if (!session || session.status !== "IN_PROGRESS") return;
    const timer = setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [session?.status]);

  // Auto-submit if time_limit_seconds expires
  useEffect(() => {
    if (
      session &&
      session.status === "IN_PROGRESS" &&
      session.time_limit_seconds &&
      elapsedSeconds >= session.time_limit_seconds &&
      !autoSubmittedRef.current
    ) {
      autoSubmittedRef.current = true;
      handleSubmit(true);
    }
  }, [elapsedSeconds, session]);

  const handleSelectOption = async (optionId: string) => {
    if (!session || session.status !== "IN_PROGRESS") return;
    const item = session.items[currentIndex];
    try {
      const updated = await apiRequest<SessionQuestionItem>(
        `/sessions/${session.id}/answer/`,
        {
          method: "POST",
          body: JSON.stringify({
            session_question_id: item.id,
            option_id: optionId,
          }),
        }
      );
      setSession((prev) =>
        prev
          ? {
              ...prev,
              items: prev.items.map((it) => (it.id === updated.id ? updated : it)),
            }
          : prev
      );
    } catch (err: any) {
      Alert.alert("Error", err?.message || "Could not save answer.");
    }
  };

  const handleToggleBookmark = async () => {
    if (!session) return;
    const item = session.items[currentIndex];
    try {
      if (item.is_bookmarked) {
        await apiRequest(`/bookmarks/${item.question_id}/`, { method: "DELETE" });
      } else {
        await apiRequest("/bookmarks/", {
          method: "POST",
          body: JSON.stringify({ question_id: item.question_id }),
        });
      }
      setSession((prev) =>
        prev
          ? {
              ...prev,
              items: prev.items.map((it) =>
                it.id === item.id ? { ...it, is_bookmarked: !it.is_bookmarked } : it
              ),
            }
          : prev
      );
      queryClient.invalidateQueries({ queryKey: ["bookmarks"] });
    } catch (err: any) {
      Alert.alert("Error", err?.message || "Could not update bookmark.");
    }
  };

  const handleToggleFlag = async () => {
    if (!session) return;
    const item = session.items[currentIndex];
    const nextFlag = !item.is_flagged;
    setSession((prev) =>
      prev
        ? {
            ...prev,
            items: prev.items.map((it) =>
              it.id === item.id ? { ...it, is_flagged: nextFlag } : it
            ),
          }
        : prev
    );
    await apiRequest(`/sessions/${session.id}/progress/`, {
      method: "PATCH",
      body: JSON.stringify({
        elapsed_seconds: elapsedSeconds,
        current_index: currentIndex,
        flag_session_question_id: item.id,
        is_flagged: nextFlag,
      }),
    });
  };

  const handlePauseAndExit = async () => {
    if (!session) return;
    await apiRequest(`/sessions/${session.id}/progress/`, {
      method: "PATCH",
      body: JSON.stringify({
        elapsed_seconds: elapsedSeconds,
        current_index: currentIndex,
      }),
    });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    router.back();
  };

  const handleSubmit = async (silent = false) => {
    if (!session) return;
    setSubmitting(true);
    try {
      await apiRequest(`/sessions/${session.id}/progress/`, {
        method: "PATCH",
        body: JSON.stringify({
          elapsed_seconds: elapsedSeconds,
          current_index: currentIndex,
        }),
      });
      const completed = await apiRequest<ExamSessionDetail>(
        `/sessions/${session.id}/submit/`,
        { method: "POST" }
      );
      setSession(completed);
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["history"] });
      if (!silent) {
        Alert.alert(
          "Exam Submitted",
          `Score: ${completed.score_percent}% (${completed.correct_count}/${completed.total_questions})`
        );
      }
    } catch (err: any) {
      Alert.alert("Error", err?.message || "Could not submit session.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading || !session) {
    return (
      <View
        style={[
          styles.center,
          { backgroundColor: colors.background },
        ]}
      >
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  const currentItem = session.items[currentIndex];
  const isCompleted = session.status === "COMPLETED";
  const remaining = session.time_limit_seconds
    ? Math.max(0, session.time_limit_seconds - elapsedSeconds)
    : null;

  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      <WatermarkOverlay />
      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={styles.content}
      >
      <View style={styles.topBar}>
        <View style={{ flex: 1 }}>
          <Text style={[styles.title, { color: colors.text }]} numberOfLines={1}>
            {session.title}
          </Text>
          <Text style={{ color: colors.textSecondary, fontSize: 12 }}>
            {isCompleted
              ? `Completed · Score ${session.score_percent}% (${session.correct_count}/${session.total_questions})`
              : remaining !== null
              ? `Time Remaining: ${formatClock(remaining)}`
              : `Elapsed: ${formatClock(elapsedSeconds)}`}
          </Text>
        </View>
        {!isCompleted ? (
          <Pressable
            onPress={handlePauseAndExit}
            style={[
              styles.pauseBtn,
              { backgroundColor: colors.surfaceAlt, borderColor: colors.border },
            ]}
          >
            <Text style={{ color: colors.text, fontSize: 12, fontWeight: "600" }}>
              Save & Exit
            </Text>
          </Pressable>
        ) : null}
      </View>

      {isCompleted ? (
        <Card style={{ borderColor: colors.primary }}>
          <View style={styles.summaryRow}>
            <View style={styles.summaryCell}>
              <Text style={[styles.summaryNum, { color: colors.primary }]}>
                {session.score_percent}%
              </Text>
              <Text style={{ color: colors.textSecondary, fontSize: 12 }}>Score</Text>
            </View>
            <View style={styles.summaryCell}>
              <Text style={[styles.summaryNum, { color: colors.success }]}>
                {session.correct_count}
              </Text>
              <Text style={{ color: colors.textSecondary, fontSize: 12 }}>Correct</Text>
            </View>
            <View style={styles.summaryCell}>
              <Text style={[styles.summaryNum, { color: colors.danger }]}>
                {session.incorrect_count}
              </Text>
              <Text style={{ color: colors.textSecondary, fontSize: 12 }}>Incorrect</Text>
            </View>
            <View style={styles.summaryCell}>
              <Text style={[styles.summaryNum, { color: colors.textSecondary }]}>
                {session.unanswered_count}
              </Text>
              <Text style={{ color: colors.textSecondary, fontSize: 12 }}>Skipped</Text>
            </View>
          </View>
        </Card>
      ) : null}

      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        style={{ marginBottom: 12 }}
      >
        {session.items.map((it, idx) => {
          const isCurrent = idx === currentIndex;
          const isAnswered = it.selected_option !== null;
          let bg = colors.surfaceAlt;
          if (isCurrent) bg = colors.primary;
          else if (isCompleted && it.revealed_is_correct === true) bg = colors.successSoft;
          else if (isCompleted && it.revealed_is_correct === false) bg = colors.dangerSoft;
          else if (isAnswered) bg = colors.primarySoft;

          return (
            <Pressable
              key={it.id}
              onPress={() => setCurrentIndex(idx)}
              style={[
                styles.navPill,
                {
                  backgroundColor: bg,
                  borderColor: it.is_flagged ? colors.warning : colors.border,
                },
              ]}
            >
              <Text
                style={{
                  color: isCurrent ? colors.onPrimary : colors.text,
                  fontWeight: "700",
                  fontSize: 12,
                }}
              >
                {idx + 1}
              </Text>
            </Pressable>
          );
        })}
      </ScrollView>

      {currentItem ? (
        <MCQCard
          item={currentItem}
          index={currentIndex}
          total={session.items.length}
          onSelectOption={handleSelectOption}
          onToggleBookmark={handleToggleBookmark}
          onToggleFlag={handleToggleFlag}
          readOnly={isCompleted}
        />
      ) : null}

      <View style={styles.navButtons}>
        <PrimaryButton
          title="Previous"
          variant="secondary"
          disabled={currentIndex === 0}
          onPress={() => setCurrentIndex((i) => Math.max(0, i - 1))}
          style={{ flex: 1 }}
        />
        <PrimaryButton
          title={currentIndex < session.items.length - 1 ? "Next" : isCompleted ? "Done" : "Submit Exam"}
          loading={submitting}
          onPress={() => {
            if (currentIndex < session.items.length - 1) {
              setCurrentIndex((i) => i + 1);
            } else if (isCompleted) {
              router.back();
            } else {
              handleSubmit();
            }
          }}
          style={{ flex: 1 }}
        />
      </View>

      {!isCompleted && currentIndex < session.items.length - 1 ? (
        <PrimaryButton
          title="Submit Exam Early"
          variant="secondary"
          onPress={() => handleSubmit()}
          loading={submitting}
          style={{ marginTop: 10 }}
        />
      ) : null}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  content: { padding: 16, paddingBottom: 40 },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 12,
    gap: 10,
  },
  title: { fontSize: 16, fontWeight: "700" },
  pauseBtn: {
    borderRadius: 10,
    borderWidth: 1,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  summaryRow: { flexDirection: "row", justifyContent: "space-around" },
  summaryCell: { alignItems: "center" },
  summaryNum: { fontSize: 18, fontWeight: "800" },
  navPill: {
    width: 34,
    height: 34,
    borderRadius: 17,
    borderWidth: 1.5,
    alignItems: "center",
    justifyContent: "center",
    marginRight: 8,
  },
  navButtons: {
    flexDirection: "row",
    gap: 12,
    marginTop: 16,
  },
});
