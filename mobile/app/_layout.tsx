import React, { useEffect } from "react";
import { ActivityIndicator, View } from "react-native";
import { Stack, useRouter, useSegments } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider, useTheme } from "../src/theme/ThemeProvider";
import { useAuthStore } from "../src/store/authStore";
import { useScreenProtection } from "../src/security/useScreenProtection";

const queryClient = new QueryClient();

function RootNavigator() {
  const { colors, isDark, setMode } = useTheme();
  const { user, isHydrated, hydrate } = useAuthStore();
  const segments = useSegments();
  const router = useRouter();

  useScreenProtection(Boolean(user), segments.join("/") || "app");

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  useEffect(() => {
    if (user?.profile?.theme_preference) {
      setMode(user.profile.theme_preference);
    }
  }, [user?.profile?.theme_preference, setMode]);

  useEffect(() => {
    if (!isHydrated) return;
    const inAuthGroup = segments[0] === "(auth)";
    if (!user && !inAuthGroup) {
      router.replace("/(auth)/login");
    } else if (user && inAuthGroup) {
      router.replace("/(tabs)");
    }
  }, [user, isHydrated, segments, router]);

  if (!isHydrated) {
    return (
      <View
        style={{
          flex: 1,
          alignItems: "center",
          justifyContent: "center",
          backgroundColor: colors.background,
        }}
      >
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  return (
    <>
      <StatusBar style={isDark ? "light" : "dark"} />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: colors.surface },
          headerTintColor: colors.text,
          contentStyle: { backgroundColor: colors.background },
        }}
      >
        <Stack.Screen name="(auth)" options={{ headerShown: false }} />
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen
          name="exam/[id]"
          options={{ title: "Practice Session", headerBackTitle: "Back" }}
        />
        <Stack.Screen
          name="theory/[slug]"
          options={{ title: "Study Notes", headerBackTitle: "Theory" }}
        />
        <Stack.Screen
          name="profile"
          options={{ title: "Profile & Settings" }}
        />
      </Stack>
    </>
  );
}

export default function RootLayout() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <RootNavigator />
      </ThemeProvider>
    </QueryClientProvider>
  );
}
