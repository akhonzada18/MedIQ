import React, { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "../../src/api/client";
import { SubjectItem, TheoryArticleSummary } from "../../src/types/api";
import { useTheme } from "../../src/theme/ThemeProvider";
import { Card, Chip, InputField, SectionTitle } from "../../src/components/UI";

export default function TheoryBrowserScreen() {
  const { colors } = useTheme();
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [subjectId, setSubjectId] = useState<number | null>(null);

  const { data: subjects = [] } = useQuery({
    queryKey: ["subjects"],
    queryFn: () => apiRequest<SubjectItem[]>("/taxonomy/subjects/"),
  });

  const { data: articlesResp } = useQuery({
    queryKey: ["theory", subjectId, search],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (subjectId) qs.set("subject", String(subjectId));
      if (search.trim()) qs.set("q", search.trim());
      return apiRequest<{ results: TheoryArticleSummary[] }>(
        `/theory/?${qs.toString()}`
      );
    },
  });

  const articles = articlesResp?.results ?? [];

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.background }}
      contentContainerStyle={styles.content}
    >
      <InputField
        label="Search Study Notes"
        value={search}
        onChangeText={setSearch}
        placeholder="Search topics, mechanisms, drugs..."
      />

      <View style={styles.wrap}>
        <Chip
          label="All Subjects"
          selected={subjectId === null}
          onPress={() => setSubjectId(null)}
        />
        {subjects.map((s) => (
          <Chip
            key={s.id}
            label={s.name}
            selected={subjectId === s.id}
            onPress={() => setSubjectId(s.id)}
          />
        ))}
      </View>

      <SectionTitle title={`Study Articles (${articles.length})`} />
      {articles.map((art) => (
        <Pressable
          key={art.id}
          onPress={() => router.push(`/theory/${art.slug}`)}
        >
          <Card>
            <Text style={[styles.meta, { color: colors.primary }]}>
              {art.subject_name}
              {art.system_name ? ` · ${art.system_name}` : ""}
            </Text>
            <Text style={[styles.title, { color: colors.text }]}>{art.title}</Text>
            {art.summary ? (
              <Text style={[styles.summary, { color: colors.textSecondary }]}>
                {art.summary}
              </Text>
            ) : null}
            <Text style={[styles.linkCount, { color: colors.textSecondary }]}>
              {art.linked_question_count} linked MCQ(s)
            </Text>
          </Card>
        </Pressable>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16, paddingBottom: 32 },
  wrap: { flexDirection: "row", flexWrap: "wrap", marginBottom: 12 },
  meta: { fontSize: 12, fontWeight: "700" },
  title: { fontSize: 16, fontWeight: "700", marginTop: 4 },
  summary: { fontSize: 13, marginTop: 4, lineHeight: 19 },
  linkCount: { fontSize: 12, marginTop: 8, fontWeight: "600" },
});
