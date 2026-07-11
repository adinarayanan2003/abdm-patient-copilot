import React, { useState, useEffect } from "react";
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
} from "react-native";
import { api } from "../services/api";
import { ParsedHealthContext } from "../services/types";
import { COLORS, SPACING, FONTS } from "../services/theme";

interface SectionProps {
  title: string;
  children: React.ReactNode;
}

function Section({ title, children }: SectionProps) {
  return (
    <View style={styles.section}>
      <Text style={styles.sectionTitle}>{title}</Text>
      {children}
    </View>
  );
}

export default function RecordsScreen() {
  const [context, setContext] = useState<ParsedHealthContext | null>(null);
  const [loading, setLoading] = useState(false);
  const [expandedTerm, setExpandedTerm] = useState<string | null>(null);
  const [explanation, setExplanation] = useState<string | null>(null);
  const [explanationLoading, setExplanationLoading] = useState(false);

  const loadPatient = async (patientId: string) => {
    setLoading(true);
    try {
      let sessionId = await api.getSavedSessionId();
      if (!sessionId) {
        const session = await api.createSession("", "en");
        sessionId = session.id;
      }
      const result = await api.loadSyntheticRecords(sessionId, patientId);
      setContext(result.parsed_context as unknown as ParsedHealthContext);
    } catch (err) {
      console.error("Failed to load records:", err);
    } finally {
      setLoading(false);
    }
  };

  const explainTerm = async (term: string) => {
    if (expandedTerm === term) {
      setExpandedTerm(null);
      setExplanation(null);
      return;
    }
    setExpandedTerm(term);
    setExplanationLoading(true);
    try {
      const sessionId = await api.getSavedSessionId();
      if (sessionId) {
        const result = await api.explainTerm(sessionId, term);
        setExplanation(result.explanation);
      }
    } catch (err) {
      setExplanation("Could not fetch explanation. Please try again.");
    } finally {
      setExplanationLoading(false);
    }
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>Health Records</Text>
        <Text style={styles.subtitle}>View and understand your medical history</Text>
      </View>

      <View style={styles.patientPicker}>
        <TouchableOpacity style={styles.patientBtn} onPress={() => loadPatient("patient_1")}>
          <Text style={styles.patientBtnText}>Ramesh Kumar</Text>
          <Text style={styles.patientBtnDesc}>Diabetes + HTN</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.patientBtn} onPress={() => loadPatient("patient_2")}>
          <Text style={styles.patientBtnText}>Priya Patel</Text>
          <Text style={styles.patientBtnDesc}>Post C-Section</Text>
        </TouchableOpacity>
      </View>

      {loading && (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color={COLORS.teal} />
          <Text style={styles.loadingText}>Loading records...</Text>
        </View>
      )}

      {context && (
        <View style={styles.content}>
          {context.patient_info && Object.keys(context.patient_info).length > 0 && (
            <View style={styles.patientCard}>
              <Text style={styles.patientName}>
                {String(context.patient_info.name || "Patient")}
              </Text>
              {context.patient_info.abha_id && (
                <Text style={styles.patientAbha}>ABHA: {String(context.patient_info.abha_id)}</Text>
              )}
            </View>
          )}

          {context.conditions && context.conditions.length > 0 && (
            <Section title="Conditions">
              {context.conditions.map((c, i) => (
                <TouchableOpacity
                  key={i}
                  style={styles.recordItem}
                  onPress={() => explainTerm(c.name)}
                >
                  <View>
                    <Text style={styles.itemName}>{c.name}</Text>
                    <Text style={styles.itemMeta}>Status: {c.status || "active"}</Text>
                  </View>
                  {expandedTerm === c.name && explanation && (
                    <Text style={styles.explanationText}>{explanation}</Text>
                  )}
                </TouchableOpacity>
              ))}
            </Section>
          )}

          {context.medications && context.medications.length > 0 && (
            <Section title="Medications">
              {context.medications.map((m, i) => (
                <TouchableOpacity
                  key={i}
                  style={styles.recordItem}
                  onPress={() => explainTerm(m.name)}
                >
                  <View>
                    <Text style={styles.itemName}>{m.name}</Text>
                    <Text style={styles.itemMeta}>
                      {m.dose} {m.frequency ? `— ${m.frequency}` : ""}
                    </Text>
                  </View>
                  {expandedTerm === m.name && explanation && (
                    <Text style={styles.explanationText}>{explanation}</Text>
                  )}
                </TouchableOpacity>
              ))}
            </Section>
          )}

          {context.observations && context.observations.length > 0 && (
            <Section title="Lab Results & Vitals">
              {context.observations.map((o, i) => (
                <TouchableOpacity
                  key={i}
                  style={styles.recordItem}
                  onPress={() => explainTerm(o.name)}
                >
                  <View>
                    <Text style={styles.itemName}>{o.name}</Text>
                    <Text style={styles.itemValue}>
                      {o.value} {o.unit}
                      {o.reference_range ? ` (Ref: ${o.reference_range})` : ""}
                    </Text>
                  </View>
                  {expandedTerm === o.name && explanation && (
                    <Text style={styles.explanationText}>{explanation}</Text>
                  )}
                </TouchableOpacity>
              ))}
            </Section>
          )}

          {context.allergies && context.allergies.length > 0 && (
            <Section title="Allergies">
              {context.allergies.map((a, i) => (
                <View key={i} style={styles.recordItem}>
                  <Text style={styles.itemName}>{a.substance}</Text>
                  <Text style={styles.itemMeta}>Severity: {a.severity}</Text>
                </View>
              ))}
            </Section>
          )}

          {context.procedures && context.procedures.length > 0 && (
            <Section title="Procedures">
              {context.procedures.map((p, i) => (
                <View key={i} style={styles.recordItem}>
                  <Text style={styles.itemName}>{p.name}</Text>
                  <Text style={styles.itemMeta}>{p.procedure_date}</Text>
                </View>
              ))}
            </Section>
          )}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.canvas },
  header: { padding: SPACING.lg, backgroundColor: COLORS.navy },
  title: { fontSize: FONTS.sizes.title, fontWeight: "700", color: COLORS.white },
  subtitle: { fontSize: FONTS.sizes.small, color: COLORS.borderLight, marginTop: SPACING.xs },
  patientPicker: {
    flexDirection: "row",
    gap: SPACING.md,
    padding: SPACING.md,
    backgroundColor: COLORS.white,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
  },
  patientBtn: {
    flex: 1,
    padding: SPACING.md,
    borderRadius: 8,
    backgroundColor: COLORS.panel,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  patientBtnText: { fontSize: FONTS.sizes.body, fontWeight: "600", color: COLORS.ink },
  patientBtnDesc: { fontSize: FONTS.sizes.caption, color: COLORS.slate, marginTop: 2 },
  loadingContainer: { alignItems: "center", padding: SPACING.xxl },
  loadingText: { marginTop: SPACING.md, color: COLORS.slate, fontSize: FONTS.sizes.body },
  content: { padding: SPACING.lg },
  patientCard: {
    backgroundColor: COLORS.white,
    borderRadius: 12,
    padding: SPACING.lg,
    marginBottom: SPACING.lg,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  patientName: { fontSize: FONTS.sizes.title, fontWeight: "600", color: COLORS.ink },
  patientAbha: { fontSize: FONTS.sizes.small, color: COLORS.slate, marginTop: SPACING.xs },
  section: {
    backgroundColor: COLORS.white,
    borderRadius: 12,
    padding: SPACING.lg,
    marginBottom: SPACING.md,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  sectionTitle: {
    fontSize: FONTS.sizes.subtitle,
    fontWeight: "600",
    color: COLORS.inkSecondary,
    marginBottom: SPACING.md,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
    paddingBottom: SPACING.sm,
  },
  recordItem: {
    paddingVertical: SPACING.sm,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
  },
  itemName: { fontSize: FONTS.sizes.body, fontWeight: "500", color: COLORS.ink },
  itemMeta: { fontSize: FONTS.sizes.small, color: COLORS.slate, marginTop: 2 },
  itemValue: { fontSize: FONTS.sizes.body, color: COLORS.teal, fontWeight: "600", marginTop: 2 },
  explanationText: {
    marginTop: SPACING.sm,
    padding: SPACING.md,
    backgroundColor: COLORS.panelHover,
    borderRadius: 8,
    fontSize: FONTS.sizes.small,
    color: COLORS.inkSecondary,
    lineHeight: 20,
  },
});
