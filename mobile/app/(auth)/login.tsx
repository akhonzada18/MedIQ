import React, { useState } from "react";
import {
  Alert,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { Link } from "expo-router";
import { useAuthStore } from "../../src/store/authStore";
import { useTheme } from "../../src/theme/ThemeProvider";
import { Card, InputField, PrimaryButton } from "../../src/components/UI";

export default function LoginScreen() {
  const { colors } = useTheme();
  const login = useAuthStore((s) => s.login);
  const [email, setEmail] = useState("student@mediq.local");
  const [password, setPassword] = useState("StudentPass123!");
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    if (!email || !password) {
      Alert.alert("Missing fields", "Enter your email and password.");
      return;
    }
    setLoading(true);
    try {
      await login(email, password);
    } catch (err: any) {
      Alert.alert("Sign in failed", err?.message || "Invalid credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === "ios" ? "padding" : undefined}
      style={[styles.container, { backgroundColor: colors.background }]}
    >
      <View style={styles.brandHeader}>
        <Text style={[styles.brand, { color: colors.primary }]}>Med IQ</Text>
        <Text style={[styles.tagline, { color: colors.textSecondary }]}>
          Focused medical exam preparation
        </Text>
      </View>

      <Card>
        <InputField
          label="Email"
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          keyboardType="email-address"
          placeholder="you@medicalschool.edu"
        />
        <InputField
          label="Password"
          value={password}
          onChangeText={setPassword}
          secureTextEntry
          placeholder="••••••••"
        />
        <PrimaryButton title="Sign In" onPress={handleLogin} loading={loading} />
      </Card>

      <Link href="/(auth)/register" asChild>
        <Pressable style={styles.footerLink}>
          <Text style={{ color: colors.textSecondary }}>
            New to Med IQ?{" "}
            <Text style={{ color: colors.primary, fontWeight: "700" }}>
              Create an account
            </Text>
          </Text>
        </Pressable>
      </Link>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: "center",
    padding: 20,
  },
  brandHeader: {
    alignItems: "center",
    marginBottom: 24,
  },
  brand: {
    fontSize: 34,
    fontWeight: "800",
    letterSpacing: -0.5,
  },
  tagline: {
    fontSize: 14,
    marginTop: 4,
  },
  footerLink: {
    alignItems: "center",
    marginTop: 14,
  },
});
