import React, { useMemo, useState } from "react";
import { Alert, ScrollView, StyleSheet, Text, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "../../src/api/client";
import {
  ExamItem,
  ExamSessionDetail,
  MockExamPreset,
  PastPaperSummary,
  SubjectItem,
  SystemItem,
  TopicItem,
} from "../../src/types/api";
import { useTheme } from "../../src/theme/ThemeProvider";
import {
  Card,
  Chip,
  InputField,
  PrimaryButton,
  SectionTitle,
} from "../../src/components/UI";

type HubTab = "mcq" | "papers" | "mock";

export default function PracticeHubScreen() {
  const { colors } = useTheme();
  const router = useRouter();
  const params = useLocalSearchParams<{ tab?: string }>();
  const [activeTab, setActiveTab] = useState<HubTab>(
    params.tab === "papers" || params.tab === "mock" ? params.tab : "mcq"
  );

  // MCQ Builder State
  const [selectedSubject, setSelectedSubject] = useState<number | null>(null);
  const [selectedSystem, setSelectedSystem] = useState<number | null>(null);
  const [selectedTopic, setSelectedTopic] = useState<number | null>(null);
  const [pool, setPool] = useState<"all" | "unattempted" | "incorrect">("all");
  const [mode, setMode] = useState<"PRACTICE_TUTOR" | "PRACTICE_TIMED">("PRACTICE_TUTOR");
  const [questionCount, setQuestionCount] = useState("10");

  // Past Paper filter
  const [paperExamId, setPaperExamId] = useState<number | null>(null);

  // Custom Mock State
  const [mockCount, setMockCount] = useState("10");
  const [mockDuration, setMockDuration] = useState("15");
  const [launching, setLaunching] = useState(false);

  const { data: exams = [] } = useQuery({
    queryKey: ["exams"],
    queryFn: () => apiRequest<ExamItem[]>("/taxonomy/exams/", { skipAuth: true }),
  });
  const { data: subjects = [] } = useQuery({
    queryKey: ["subjects"],
    queryFn: () => apiRequest<SubjectItem[]>("/taxonomy/subjects/"),
  });
  const { data: systems = [] } = useQuery({
    queryKey: ["systems"],
    queryFn: () => apiRequest<SystemItem[]>("/taxonomy/systems/"),
  });
  const { data: topics = [] } = useQuery({
    queryKey: ["topics", selectedSubject, selectedSystem],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (selectedSubject) qs.set("subject", String(selectedSubject));
      if (selectedSystem) qs.set("system", String(selectedSystem));
      return apiRequest<TopicItem[]>(`/taxonomy/topics/?${qs.toString()}`);
    },
  });

  const countQuery = useMemo(() => {
    const qs = new URLSearchParams({ pool });
    if (selectedSubject) qs.set("subjects", String(selectedSubject));
    if (selectedSystem) qs.set("systems", String(selectedSystem));
    if (selectedTopic) qs.set("topics", String(selectedTopic));
    return qs.toString();
  }, [pool, selectedSubject, selectedSystem, selectedTopic]);

  const { data: availableCount } = useQuery({
    queryKey: ["question-count", countQuery],
    queryFn: () => apiRequest<{ count: number }>(`/questions/count/?${countQuery}`),
  });

  const { data: pastPapersResp } = useQuery({
    queryKey: ["past-papers", paperExamId],
    queryFn: () =>
      apiRequest<{ results: PastPaperSummary[] }>(
        paperExamId ? `/past-papers/?exam=${paperExamId}` : "/past-papers/"
      ),
  });
  const pastPapers = pastPapersResp?.results ?? [];

  const { data: mockPresets = [] } = useQuery({
    queryKey: ["mock-presets"],
    queryFn: () => apiRequest<MockExamPreset[]>("/mock-presets/"),
  });

  const launchMCQSession = async () => {
    setLaunching(true);
    try {
      const session = await apiRequest<ExamSessionDetail>("/sessions/", {
        method: "POST",
        body: JSON.stringify({
          session_type: mode,
          subject_ids: selectedSubject ? [selectedSubject] : [],
          system_ids: selectedSystem ? [selectedSystem] : [],
          topic_ids: selectedTopic ? [selectedTopic] : [],
          pool,
          question_count: Math.max(1, parseInt(questionCount, 10) || 10),
        }),
      });
      router.push(`/exam/${session.id}`);
    } catch (err: any) {
      Alert.alert("Cannot start session", err?.message || "No matching MCQs found.");
    } finally {
      setLaunching(false);
    }
  };

  const launchPastPaper = async (paperId: string) => {
    setLaunching(true);
    try {
      const session = await apiRequest<ExamSessionDetail>(
        `/past-papers/${paperId}/start/`,
        { method: "POST" }
      );
      router.push(`/exam/${session.id}`);
    } catch (err: any) {
      Alert.alert("Error", err?.message || "Unable to start past paper.");
    } finally {
      setLaunching(false);
    }
  };

  const launchMock = async (presetId?: string) => {
    setLaunching(true);
    try {
      const body = presetId
        ? { session_type: "MOCK_EXAM", mock_preset_id: presetId }
        : {
            session_type: "MOCK_EXAM",
            title: "Custom Timed Mock Exam",
            subject_ids: selectedSubject ? [selectedSubject] : [],
            question_count: Math.max(1, parseInt(mockCount, 10) || 10),
            duration_minutes: Math.max(1, parseInt(mockDuration, 10) || 15),
          };
      const session = await apiRequest<ExamSessionDetail>("/sessions/", {
        method: "POST",
        body: JSON.stringify(body),
      });
      router.push(`/exam/${session.id}`);
    } catch (err: any) {
      Alert.alert("Cannot start mock", err?.message || "No matching questions found.");
    } finally {
      setLaunching(false);
    }
  };

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.background }}
      contentContainerStyle={styles.content}
    >
      <View style={styles.segmentRow}>
        <Chip label="MCQs" selected={activeTab === "mcq"} onPress={() => setActiveTab("mcq")} />
        <Chip
          label="Past Papers"
          selected={activeTab === "papers"}
          onPress={() => setActiveTab("papers")}
        />
        <Chip
          label="Mock Exams"
          selected={activeTab === "mock"}
          onPress={() => setActiveTab("mock")}
        />
      </View>

      {activeTab === "mcq" ? (
        <View>
          <SectionTitle
            title="Build MCQ Session"
            subtitle={`Matching published questions: ${availableCount?.count ?? 0}`}
          />
          <Card>
            <Text style={[styles.groupLabel, { color: colors.textSecondary }]}>Mode</Text>
            <View style={styles.wrap}>
              <Chip
                label="Tutor (Immediate)"
                selected={mode === "PRACTICE_TUTOR"}
                onPress={() => setMode("PRACTICE_TUTOR")}
              />
              <Chip
                label="Timed"
                selected={mode === "PRACTICE_TIMED"}
                onPress={() => setMode("PRACTICE_TIMED")}
              />
            </View>

            <Text style={[styles.groupLabel, { color: colors.textSecondary }]}>Question Pool</Text>
            <View style={styles.wrap}>
              {(["all", "unattempted", "incorrect"] as const).map((p) => (
                <Chip
                  key={p}
                  label={p[0].toUpperCase() + p.slice(1)}
                  selected={pool === p}
                  onPress={() => setPool(p)}
                />
              ))}
            </View>

            <Text style={[styles.groupLabel, { color: colors.textSecondary }]}>Subject</Text>
            <View style={styles.wrap}>
              <Chip
                label="All Subjects"
                selected={selectedSubject === null}
                onPress={() => {
                  setSelectedSubject(null);
                  setSelectedTopic(null);
                }}
              />
              {subjects.map((s) => (
                <Chip
                  key={s.id}
                  label={`${s.name} (${s.question_count})`}
                  selected={selectedSubject === s.id}
                  onPress={() => {
                    setSelectedSubject(s.id);
                    setSelectedTopic(null);
                  }}
                />
              ))}
            </View>

            <Text style={[styles.groupLabel, { color: colors.textSecondary }]}>System</Text>
            <View style={styles.wrap}>
              <Chip
                label="All Systems"
                selected={selectedSystem === null}
                onPress={() => {
                  setSelectedSystem(null);
                  setSelectedTopic(null);
                }}
              />
              {systems.map((sys) => (
                <Chip
                  key={sys.id}
                  label={sys.name}
                  selected={selectedSystem === sys.id}
                  onPress={() => {
                    setSelectedSystem(sys.id);
                    setSelectedTopic(null);
                  }}
                />
              ))}
            </View>

            {topics.length > 0 ? (
              <>
                <Text style={[styles.groupLabel, { color: colors.textSecondary }]}>Topic</Text>
                <View style={styles.wrap}>
                  <Chip
                    label="All Topics"
                    selected={selectedTopic === null}
                    onPress={() => setSelectedTopic(null)}
                  />
                  {topics.map((t) => (
                    <Chip
                      key={t.id}
                      label={t.name}
                      selected={selectedTopic === t.id}
                      onPress={() => setSelectedTopic(t.id)}
                    />
                  ))}
                </View>
              </>
            ) : null}

            <InputField
              label="Number of Questions"
              value={questionCount}
              onChangeText={setQuestionCount}
              keyboardType="number-pad"
            />

            <PrimaryButton
              title="Start Practice Session"
              onPress={launchMCQSession}
              loading={launching}
              disabled={(availableCount?.count ?? 0) === 0}
            />
          </Card>
        </View>
      ) : null}

      {activeTab === "papers" ? (
        <View>
          <SectionTitle title="Past Papers" subtitle="Browse by exam, year, and subject" />
          <View style={styles.wrap}>
            <Chip
              label="All Exams"
              selected={paperExamId === null}
              onPress={() => setPaperExamId(null)}
            />
            {exams.map((ex) => (
              <Chip
                key={ex.id}
                label={ex.code}
                selected={paperExamId === ex.id}
                onPress={() => setPaperExamId(ex.id)}
              />
            ))}
          </View>

          {pastPapers.map((paper) => (
            <Card key={paper.id}>
              <Text style={[styles.itemMeta, { color: colors.primary }]}>
                {paper.exam_code} · {paper.year}
                {paper.subject_name ? ` · ${paper.subject_name}` : ""}
              </Text>
              <Text style={[styles.itemTitle, { color: colors.text }]}>{paper.title}</Text>
              <Text style={[styles.itemSub, { color: colors.textSecondary }]}>
                {paper.question_count} MCQs · {paper.duration_minutes} mins · Attempts:{" "}
                {paper.user_attempt_count}
                {paper.best_score_percent !== null
                  ? ` (Best: ${paper.best_score_percent}%)`
                  : ""}
              </Text>
              <PrimaryButton
                title="Attempt Paper"
                onPress={() => launchPastPaper(paper.id)}
                loading={launching}
                style={{ marginTop: 10 }}
              />
            </Card>
          ))}
        </View>
      ) : null}

      {activeTab === "mock" ? (
        <View>
          <SectionTitle title="Custom Mock Exam" subtitle="Configure count and duration" />
          <Card>
            <InputField
              label="Question Count"
              value={mockCount}
              onChangeText={setMockCount}
              keyboardType="number-pad"
            />
            <InputField
              label="Duration (Minutes)"
              value={mockDuration}
              onChangeText={setMockDuration}
              keyboardType="number-pad"
            />
            <PrimaryButton
              title="Start Custom Mock Exam"
              onPress={() => launchMock()}
              loading={launching}
            />
          </Card>

          {mockPresets.length > 0 ? (
            <>
              <SectionTitle title="Curated Mock Exams" />
              {mockPresets.map((preset) => (
                <Card key={preset.id}>
                  <Text style={[styles.itemTitle, { color: colors.text }]}>
                    {preset.title}
                  </Text>
                  <Text style={[styles.itemSub, { color: colors.textSecondary }]}>
                    {preset.description || `${preset.question_count} MCQs · ${preset.duration_minutes} mins`}
                  </Text>
                  <PrimaryButton
                    title={`Start (${preset.question_count} Qs / ${preset.duration_minutes}m)`}
                    onPress={() => launchMock(preset.id)}
                    loading={launching}
                    style={{ marginTop: 10 }}
                  />
                </Card>
              ))}
            </>
          ) : null}
        </View>
      ) : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16, paddingBottom: 40 },
  segmentRow: { flexDirection: "row", marginBottom: 14 },
  groupLabel: { fontSize: 12, fontWeight: "700", marginTop: 10, marginBottom: 6 },
  wrap: { flexDirection: "row", flexWrap: "wrap", marginBottom: 6 },
  itemMeta: { fontSize: 12, fontWeight: "700" },
  itemTitle: { fontSize: 16, fontWeight: "700", marginTop: 4 },
  itemSub: { fontSize: 13, marginTop: 4 },
});
