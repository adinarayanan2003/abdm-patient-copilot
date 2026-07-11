import React, { useState, useEffect } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  ActivityIndicator,
  Alert,
} from "react-native";
import { api } from "../services/api";
import { COLORS, SPACING, FONTS } from "../services/theme";

export default function LoginScreen() {
  const [abhaId, setAbhaId] = useState("");
  const [language, setLanguage] = useState("en");
  const [loading, setLoading] = useState(false);
  const demoAccounts = [
    { id: "patient_1", name: "Ramesh Kumar", desc: "Type 2 Diabetes + Hypertension" },
    { id: "patient_2", name: "Priya Patel", desc: "Post C-Section Recovery" },
  ];

  const handleLogin = async () => {
    if (!abhaId.trim()) {
      Alert.alert("Required", "Please enter your ABHA ID");
      return;
    }
    setLoading(true);
    try {
      const session = await api.createSession(abhaId.trim(), language);
      Alert.alert("Success", `Welcome, ${session.patient_name || "Patient"}!`);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Failed to connect";
      Alert.alert("Error", message);
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async (patientId: string) => {
    setLoading(true);
    try {
      const session = await api.createSession("", "en");
      await api.loadSyntheticRecords(session.id, patientId);
      Alert.alert("Demo Mode", "Synthetic patient records loaded. You can now ask questions about this patient.");
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Failed to load demo";
      Alert.alert("Error", message);
    } finally {
      setLoading(false);
    }
  };

  const languages = [
    { code: "en", label: "English" },
    { code: "hi", label: "हिंदी" },
    { code: "ta", label: "தமிழ்" },
    { code: "te", label: "తెలుగు" },
    { code: "bn", label: "বাংলা" },
    { code: "mr", label: "मराठी" },
  ];

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <Text style={styles.title}>ABDM Patient Copilot</Text>
        <Text style={styles.subtitle}>Your health records, explained in your language</Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Link Your ABHA ID</Text>
        <TextInput
          style={styles.input}
          placeholder="Enter 14-digit ABHA ID (91-XXXX-XXXX-XXXX)"
          placeholderTextColor={COLORS.slate}
          value={abhaId}
          onChangeText={setAbhaId}
          keyboardType="default"
          autoComplete="off"
        />

        <Text style={styles.label}>Preferred Language</Text>
        <View style={styles.languageRow}>
          {languages.map((lang) => (
            <TouchableOpacity
              key={lang.code}
              style={[styles.langChip, language === lang.code && styles.langChipActive]}
              onPress={() => setLanguage(lang.code)}
            >
              <Text style={[styles.langChipText, language === lang.code && styles.langChipTextActive]}>
                {lang.label}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        <TouchableOpacity
          style={[styles.button, loading && styles.buttonDisabled]}
          onPress={handleLogin}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color={COLORS.white} />
          ) : (
            <Text style={styles.buttonText}>Link & Continue</Text>
          )}
        </TouchableOpacity>
      </View>

      <View style={styles.divider}>
        <View style={styles.dividerLine} />
        <Text style={styles.dividerText}>OR</Text>
        <View style={styles.dividerLine} />
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Try Demo Mode</Text>
        <Text style={styles.cardDesc}>
          Explore with synthetic patient data. No real health records needed.
        </Text>
        {demoAccounts.map((account) => (
          <TouchableOpacity
            key={account.id}
            style={styles.demoButton}
            onPress={() => handleDemoLogin(account.id)}
          >
            <View>
              <Text style={styles.demoName}>{account.name}</Text>
              <Text style={styles.demoDesc}>{account.desc}</Text>
            </View>
            <Text style={styles.demoArrow}>→</Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={styles.footer}>
        Your health data is private and secure. Data is never shared without your consent.
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.canvas },
  content: { padding: SPACING.lg, paddingBottom: SPACING.xxl },
  header: { marginTop: SPACING.xl, marginBottom: SPACING.lg },
  title: {
    fontSize: FONTS.sizes.hero,
    fontWeight: "700",
    color: COLORS.navy,
    textAlign: "center",
  },
  subtitle: {
    fontSize: FONTS.sizes.body,
    color: COLORS.slate,
    textAlign: "center",
    marginTop: SPACING.sm,
  },
  card: {
    backgroundColor: COLORS.white,
    borderRadius: 12,
    padding: SPACING.lg,
    marginBottom: SPACING.lg,
    borderWidth: 1,
    borderColor: COLORS.border,
    shadowColor: COLORS.navy,
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 2,
  },
  cardTitle: {
    fontSize: FONTS.sizes.subtitle,
    fontWeight: "600",
    color: COLORS.ink,
    marginBottom: SPACING.md,
  },
  cardDesc: { fontSize: FONTS.sizes.small, color: COLORS.slate, marginBottom: SPACING.md },
  input: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: 8,
    padding: SPACING.md,
    fontSize: FONTS.sizes.body,
    color: COLORS.ink,
    backgroundColor: COLORS.panel,
    marginBottom: SPACING.md,
  },
  label: {
    fontSize: FONTS.sizes.small,
    fontWeight: "600",
    color: COLORS.inkSecondary,
    marginBottom: SPACING.sm,
  },
  languageRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: SPACING.sm,
    marginBottom: SPACING.md,
  },
  langChip: {
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.xs,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: COLORS.panel,
  },
  langChipActive: {
    backgroundColor: COLORS.teal,
    borderColor: COLORS.teal,
  },
  langChipText: { fontSize: FONTS.sizes.small, color: COLORS.inkSecondary },
  langChipTextActive: { color: COLORS.white, fontWeight: "600" },
  button: {
    backgroundColor: COLORS.navy,
    borderRadius: 8,
    padding: SPACING.md,
    alignItems: "center",
    marginTop: SPACING.sm,
  },
  buttonDisabled: { opacity: 0.6 },
  buttonText: { color: COLORS.white, fontSize: FONTS.sizes.body, fontWeight: "600" },
  divider: {
    flexDirection: "row",
    alignItems: "center",
    marginVertical: SPACING.md,
  },
  dividerLine: { flex: 1, height: 1, backgroundColor: COLORS.border },
  dividerText: { marginHorizontal: SPACING.md, color: COLORS.slate, fontSize: FONTS.sizes.small },
  demoButton: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingVertical: SPACING.md,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  demoName: { fontSize: FONTS.sizes.body, fontWeight: "600", color: COLORS.ink },
  demoDesc: { fontSize: FONTS.sizes.small, color: COLORS.slate, marginTop: 2 },
  demoArrow: { fontSize: FONTS.sizes.subtitle, color: COLORS.teal },
  footer: {
    fontSize: FONTS.sizes.caption,
    color: COLORS.slate,
    textAlign: "center",
    marginTop: SPACING.lg,
  },
});
