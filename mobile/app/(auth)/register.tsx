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

export default function RegisterScreen() {
  const { colors } = useTheme();
  const register = useAuthStore((s) => s.register);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRegister = async () => {
    if (!email || !password) {
      Alert.alert("Missing fields", "Email and password are required.");
      return;
    }
    setLoading(true);
    try {
      await register(email, fullName, password);
    } catch (err: any) {
      Alert.alert("Registration failed", err?.message || "Please check inputs.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === "ios" ? "padding" : undefined}
      style={[styles.container, { backgroundColor: colors.background }]}
    >
      <View style={styles.header}>
        <Text style={[styles.title, { color: colors.text }]}>Create Account</Text>
        <Text style={[styles.sub, { color: colors.textSecondary }]}>
          Prepare for MBBS, FCPS, USMLE, PLAB & more
        </Text>
      </View>

      <Card>
        <InputField
          label="Full Name"
          value={fullName}
          onChangeText={setFullName}
          placeholder="Dr. Aisha Khan"
        />
        <InputField
          label="Email"
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          keyboardType="email-address"
          placeholder="you@medicalschool.edu"
        />
        <InputField
          label="Password (min 8 characters)"
          value={password}
          onChangeText={setPassword}
          secureTextEntry
          placeholder="••••••••"
        />
        <PrimaryButton
          title="Get Started"
          onPress={handleRegister}
          loading={loading}
        />
      </Card>

      <Link href="/(auth)/login" asChild>
        <Pressable style={styles.footerLink}>
          <Text style={{ color: colors.textSecondary }}>
            Already have an account?{" "}
            <Text style={{ color: colors.primary, fontWeight: "700" }}>Sign In</Text>
          </Text>
        </Pressable>
      </Link>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: "center", padding: 20 },
  header: { alignItems: "center", marginBottom: 20 },
  title: { fontSize: 26, fontWeight: "800" },
  sub: { fontSize: 13, marginTop: 4 },
  footerLink: { alignItems: "center", marginTop: 14 },
});
