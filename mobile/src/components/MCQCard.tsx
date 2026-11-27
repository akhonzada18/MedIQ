import React from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { useTheme } from "../theme/ThemeProvider";
import { SessionQuestionItem } from "../types/api";

interface MCQCardProps {
  item: SessionQuestionItem;
  index: number;
  total: number;
  onSelectOption: (optionId: string) => void;
  onToggleBookmark: () => void;
  onToggleFlag: () => void;
  readOnly?: boolean;
}

export function MCQCard({
  item,
  index,
  total,
  onSelectOption,
  onToggleBookmark,
  onToggleFlag,
  readOnly = false,
}: MCQCardProps) {
  const { colors } = useTheme();
  const isRevealed = item.explanation !== null || item.revealed_is_correct !== null;

  return (
    <View
      style={[
        styles.container,
        { backgroundColor: colors.surface, borderColor: colors.border },
      ]}
    >
      <View style={styles.headerRow}>
        <Text style={[styles.meta, { color: colors.textSecondary }]}>
          Question {index + 1} of {total} · {item.public_code}
        </Text>
        <View style={styles.actionsRow}>
          <Pressable
            onPress={onToggleFlag}
            accessibilityLabel="Flag question"
            style={styles.iconBtn}
          >
            <Ionicons
              name={item.is_flagged ? "flag" : "flag-outline"}
              size={20}
              color={item.is_flagged ? colors.warning : colors.textSecondary}
            />
          </Pressable>
          <Pressable
            onPress={onToggleBookmark}
            accessibilityLabel="Bookmark question"
            style={styles.iconBtn}
          >
            <Ionicons
              name={item.is_bookmarked ? "bookmark" : "bookmark-outline"}
              size={20}
              color={item.is_bookmarked ? colors.primary : colors.textSecondary}
            />
          </Pressable>
        </View>
      </View>

      <Text selectable={false} style={[styles.stem, { color: colors.text }]}>{item.stem}</Text>

      <View style={{ marginTop: 14 }}>
        {item.options.map((opt) => {
          const isSelected = item.selected_option === opt.id;
          let bg = colors.surfaceAlt;
          let border = colors.border;

          if (isRevealed) {
            if (opt.is_correct) {
              bg = colors.successSoft;
              border = colors.success;
            } else if (isSelected && !opt.is_correct) {
              bg = colors.dangerSoft;
              border = colors.danger;
            }
          } else if (isSelected) {
            bg = colors.primarySoft;
            border = colors.primary;
          }

          return (
            <Pressable
              key={opt.id}
              disabled={readOnly}
              onPress={() => onSelectOption(opt.id)}
              style={[
                styles.optionRow,
                { backgroundColor: bg, borderColor: border },
              ]}
            >
              <View
                style={[
                  styles.labelBadge,
                  {
                    backgroundColor: isSelected ? colors.primary : colors.surface,
                    borderColor: border,
                  },
                ]}
              >
                <Text
                  style={{
                    color: isSelected ? colors.onPrimary : colors.text,
                    fontWeight: "700",
                    fontSize: 13,
                  }}
                >
                  {opt.label}
                </Text>
              </View>
              <Text selectable={false} style={[styles.optionText, { color: colors.text }]}>
                {opt.text}
              </Text>
            </Pressable>
          );
        })}
      </View>

      {isRevealed ? (
        <View
          style={[
            styles.explanationBox,
            { backgroundColor: colors.surfaceAlt, borderColor: colors.border },
          ]}
        >
          <Text
            style={[
              styles.explanationTitle,
              {
                color:
                  item.revealed_is_correct === true
                    ? colors.success
                    : item.revealed_is_correct === false
                    ? colors.danger
                    : colors.primary,
              },
            ]}
          >
            {item.revealed_is_correct === true
              ? "Correct"
              : item.revealed_is_correct === false
              ? "Incorrect"
              : "Explanation"}
          </Text>
          <Text selectable={false} style={[styles.explanationBody, { color: colors.text }]}>
            {item.explanation || "No explanation provided yet."}
          </Text>
          {item.reference ? (
            <Text style={[styles.reference, { color: colors.textSecondary }]}>
              Reference: {item.reference}
            </Text>
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    borderRadius: 16,
    borderWidth: 1,
    padding: 16,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 10,
  },
  meta: {
    fontSize: 12,
    fontWeight: "600",
  },
  actionsRow: {
    flexDirection: "row",
    gap: 8,
  },
  iconBtn: {
    padding: 4,
  },
  stem: {
    fontSize: 16,
    lineHeight: 24,
    fontWeight: "500",
  },
  optionRow: {
    flexDirection: "row",
    alignItems: "center",
    borderRadius: 12,
    borderWidth: 1.5,
    padding: 12,
    marginBottom: 10,
  },
  labelBadge: {
    width: 28,
    height: 28,
    borderRadius: 14,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
    marginRight: 12,
  },
  optionText: {
    flex: 1,
    fontSize: 15,
    lineHeight: 21,
  },
  explanationBox: {
    marginTop: 12,
    padding: 14,
    borderRadius: 12,
    borderWidth: 1,
  },
  explanationTitle: {
    fontSize: 14,
    fontWeight: "700",
    marginBottom: 4,
  },
  explanationBody: {
    fontSize: 14,
    lineHeight: 21,
  },
  reference: {
    fontSize: 12,
    marginTop: 8,
    fontStyle: "italic",
  },
});
