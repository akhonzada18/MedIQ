import React from "react";
import { Pressable } from "react-native";
import { Tabs, useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { useTheme } from "../../src/theme/ThemeProvider";

export default function TabsLayout() {
  const { colors } = useTheme();
  const router = useRouter();

  return (
    <Tabs
      screenOptions={{
        headerStyle: { backgroundColor: colors.surface },
        headerTintColor: colors.text,
        tabBarStyle: {
          backgroundColor: colors.surface,
          borderTopColor: colors.border,
        },
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textSecondary,
        headerRight: () => (
          <Pressable
            onPress={() => router.push("/profile")}
            style={{ marginRight: 16 }}
            accessibilityLabel="Profile and settings"
          >
            <Ionicons name="person-circle-outline" size={26} color={colors.text} />
          </Pressable>
        ),
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: "Med IQ",
          tabBarLabel: "Home",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="home-outline" size={size} color={typeof color === "string" ? color : colors.primary} />
          ),
        }}
      />
      <Tabs.Screen
        name="practice"
        options={{
          title: "Practice & Exams",
          tabBarLabel: "Practice",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="medkit-outline" size={size} color={typeof color === "string" ? color : colors.primary} />
          ),
        }}
      />
      <Tabs.Screen
        name="theory"
        options={{
          title: "Theory & Notes",
          tabBarLabel: "Theory",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="book-outline" size={size} color={typeof color === "string" ? color : colors.primary} />
          ),
        }}
      />
      <Tabs.Screen
        name="library"
        options={{
          title: "Bookmarks & Progress",
          tabBarLabel: "Library",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="stats-chart-outline" size={size} color={typeof color === "string" ? color : colors.primary} />
          ),
        }}
      />
    </Tabs>
  );
}
