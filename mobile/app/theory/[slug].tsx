import React, { useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Image,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "../../src/api/client";
import { ExamSessionDetail, TheoryArticleDetail } from "../../src/types/api";
import { useTheme } from "../../src/theme/ThemeProvider";
import { Card, PrimaryButton } from "../../src/components/UI";
import { WatermarkOverlay } from "../../src/components/WatermarkOverlay";

export default function TheoryReaderScreen() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const router = useRouter();
  const { colors } = useTheme();
  const [launching, setLaunching] = useState(false);

  const { data: article, isLoading } = useQuery({
    queryKey: ["theory-detail", slug],
    queryFn: () => apiRequest<TheoryArticleDetail>(`/theory/${slug}/`),
  });

  const handlePracticeLinked = async () => {
    setLaunching(true);
    try {
      const session = await apiRequest<ExamSessionDetail>(
        `/theory/${slug}/practice/`,
        {
          method: "POST",
          body: JSON.stringify({ mode: "tutor" }),
        }
      );
      router.push(`/exam/${session.id}`);
    } catch (err: any) {
      Alert.alert("Unavailable", err?.message || "No linked MCQs available.");
    } finally {
      setLaunching(false);
    }
  };

  if (isLoading || !article) {
    return (
      <View style={[styles.center, { backgroundColor: colors.background }]}>
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      <WatermarkOverlay />
      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={styles.content}
      >
      <Text style={[styles.meta, { color: colors.primary }]}>
        {article.subject_name}
        {article.system_name ? ` · ${article.system_name}` : ""}
        {article.topic_name ? ` · ${article.topic_name}` : ""}
      </Text>
      <Text style={[styles.title, { color: colors.text }]}>{article.title}</Text>
      {article.summary ? (
        <Text style={[styles.summary, { color: colors.textSecondary }]}>
          {article.summary}
        </Text>
      ) : null}

      {article.sections.map((sec) => {
        if (sec.section_type === "HEADING") {
          return (
            <Text key={sec.id} style={[styles.heading, { color: colors.text }]}>
              {sec.heading || sec.body}
            </Text>
          );
        }
        if (sec.section_type === "CALLOUT") {
          return (
            <Card
              key={sec.id}
              style={{
                backgroundColor: colors.primarySoft,
                borderColor: colors.primary,
              }}
            >
              {sec.heading ? (
                <Text style={[styles.calloutTitle, { color: colors.primary }]}>
                  {sec.heading}
                </Text>
              ) : null}
              <Text style={[styles.body, { color: colors.text }]}>{sec.body}</Text>
            </Card>
          );
        }
        if (sec.section_type === "IMAGE_DIAGRAM" && sec.image) {
          return (
            <Card key={sec.id}>
              <Image
                source={{ uri: sec.image }}
                style={styles.diagram}
                resizeMode="contain"
              />
              {sec.caption ? (
                <Text style={[styles.caption, { color: colors.textSecondary }]}>
                  {sec.caption}
                </Text>
              ) : null}
            </Card>
          );
        }
        return (
          <View key={sec.id} style={{ marginBottom: 12 }}>
            {sec.heading ? (
              <Text style={[styles.subHeading, { color: colors.text }]}>
                {sec.heading}
              </Text>
            ) : null}
            <Text style={[styles.body, { color: colors.text }]}>{sec.body}</Text>
          </View>
        );
      })}

      {article.linked_question_count > 0 ? (
        <PrimaryButton
          title={`Practice ${article.linked_question_count} Linked MCQ(s)`}
          onPress={handlePracticeLinked}
          loading={launching}
          style={{ marginTop: 16 }}
        />
      ) : null}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  content: { padding: 16, paddingBottom: 40 },
  meta: { fontSize: 12, fontWeight: "700" },
  title: { fontSize: 22, fontWeight: "800", marginTop: 4 },
  summary: { fontSize: 14, marginTop: 6, marginBottom: 16, lineHeight: 20 },
  heading: { fontSize: 18, fontWeight: "700", marginTop: 12, marginBottom: 6 },
  subHeading: { fontSize: 15, fontWeight: "700", marginBottom: 4 },
  body: { fontSize: 15, lineHeight: 23 },
  calloutTitle: { fontSize: 14, fontWeight: "800", marginBottom: 4 },
  diagram: { width: "100%", height: 220, borderRadius: 8 },
  caption: { fontSize: 12, marginTop: 8, textAlign: "center" },
});
