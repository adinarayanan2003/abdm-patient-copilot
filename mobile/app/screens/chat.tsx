import React, { useState, useEffect, useRef } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  FlatList,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
} from "react-native";
import { api } from "../services/api";
import { ChatMessage, SendMessageResponse } from "../services/types";
import { COLORS, SPACING, FONTS } from "../services/theme";

interface MessageBubbleProps {
  message: ChatMessage;
}

function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";
  return (
    <View style={[styles.bubble, isUser ? styles.bubbleUser : styles.bubbleAssistant]}>
      <Text style={[styles.bubbleText, isUser ? styles.bubbleTextUser : styles.bubbleTextAssistant]}>
        {message.content}
      </Text>
      {!message.safety_passed && (
        <Text style={styles.safetyNote}>Content flagged for safety review</Text>
      )}
      {message.language !== "en" && (
        <Text style={styles.langTag}>{message.language}</Text>
      )}
    </View>
  );
}

export default function ChatScreen() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputText, setInputText] = useState("");
  const [loading, setLoading] = useState(false);
  const [language, setLanguage] = useState("en");
  const flatListRef = useRef<FlatList<ChatMessage>>(null);

  useEffect(() => {
    initSession();
  }, []);

  const initSession = async () => {
    try {
      const savedId = await api.getSavedSessionId();
      if (savedId) {
        const session = await api.getSession(savedId);
        setSessionId(session.id);
        setLanguage(session.language);
        setMessages([
          {
            id: "welcome",
            session_id: session.id,
            role: "assistant",
            content: "Hello! I'm your ABDM Patient Copilot. How can I help you understand your health records today?",
            language: session.language,
            content_type: "text",
            safety_passed: true,
            safety_notes: [],
            timestamp: new Date().toISOString(),
          },
        ]);
      }
    } catch {
      try {
        const session = await api.createSession("", "en");
        setSessionId(session.id);
        setLanguage(session.language);
        setMessages([
          {
            id: "welcome",
            session_id: session.id,
            role: "assistant",
            content: "Hello! I'm your ABDM Patient Copilot. How can I help you understand your health records today?",
            language: "en",
            content_type: "text",
            safety_passed: true,
            safety_notes: [],
            timestamp: new Date().toISOString(),
          },
        ]);
      } catch (err) {
        console.error("Failed to create session:", err);
      }
    }
  };

  const handleSend = async () => {
    const text = inputText.trim();
    if (!text || !sessionId) return;

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      session_id: sessionId,
      role: "user",
      content: text,
      language,
      content_type: "text",
      safety_passed: true,
      safety_notes: [],
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputText("");
    setLoading(true);

    try {
      const response = await api.sendMessage(sessionId, text, language);
      const assistantMessage: ChatMessage = {
        id: response.message_id || `assistant-${Date.now()}`,
        session_id: sessionId,
        role: "assistant",
        content: response.emergency_detected ? response.emergency_message : response.content,
        language: response.language,
        content_type: "text",
        safety_passed: response.safety_passed,
        safety_notes: response.safety_notes || [],
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      const errorMessage: ChatMessage = {
        id: `error-${Date.now()}`,
        session_id: sessionId,
        role: "assistant",
        content: "Sorry, I couldn't process that. Please try again.",
        language,
        content_type: "text",
        safety_passed: true,
        safety_notes: [],
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const quickActions = [
    { label: "My Conditions", query: "What are my health conditions?" },
    { label: "My Medicines", query: "What are my medications and what do they do?" },
    { label: "Lab Results", query: "Can you explain my lab results?" },
    { label: "Load Demo", query: "" },
  ];

  const handleQuickAction = async (query: string, label: string) => {
    if (label === "Load Demo" && sessionId) {
      try {
        const result = await api.loadSyntheticRecords(sessionId, "patient_1");
        const summaryMessage: ChatMessage = {
          id: `summary-${Date.now()}`,
          session_id: sessionId,
          role: "assistant",
          content: result.readable_summary + "\n\nWhat would you like to know about these records?",
          language,
          content_type: "text",
          safety_passed: true,
          safety_notes: [],
          timestamp: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, summaryMessage]);
      } catch (err) {
        console.error("Failed to load demo:", err);
      }
      return;
    }
    if (query) {
      setInputText(query);
      setTimeout(() => handleSend(), 100);
    }
  };

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === "ios" ? "padding" : undefined}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>ABDM Patient Copilot</Text>
        <View style={styles.langBadge}>
          <Text style={styles.langBadgeText}>{language.toUpperCase()}</Text>
        </View>
      </View>

      <View style={styles.quickActions}>
        {quickActions.map((action) => (
          <TouchableOpacity
            key={action.label}
            style={styles.quickChip}
            onPress={() => handleQuickAction(action.query, action.label)}
          >
            <Text style={styles.quickChipText}>{action.label}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <FlatList
        ref={flatListRef}
        data={messages}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => <MessageBubble message={item} />}
        contentContainerStyle={styles.messageList}
        onContentSizeChange={() => flatListRef.current?.scrollToEnd({ animated: true })}
      />

      <View style={styles.inputBar}>
        <TextInput
          style={styles.input}
          placeholder="Ask about your health..."
          placeholderTextColor={COLORS.slate}
          value={inputText}
          onChangeText={setInputText}
          multiline
          maxLength={500}
          editable={!loading}
        />
        <TouchableOpacity
          style={[styles.sendButton, (!inputText.trim() || loading) && styles.sendButtonDisabled]}
          onPress={handleSend}
          disabled={!inputText.trim() || loading}
        >
          {loading ? (
            <ActivityIndicator size="small" color={COLORS.white} />
          ) : (
            <Text style={styles.sendButtonText}>Send</Text>
          )}
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.canvas },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: SPACING.lg,
    paddingVertical: SPACING.md,
    backgroundColor: COLORS.navy,
  },
  headerTitle: { fontSize: FONTS.sizes.body, fontWeight: "600", color: COLORS.white },
  langBadge: {
    backgroundColor: COLORS.teal,
    paddingHorizontal: SPACING.sm,
    paddingVertical: 2,
    borderRadius: 8,
  },
  langBadgeText: { color: COLORS.white, fontSize: FONTS.sizes.caption, fontWeight: "600" },
  quickActions: {
    flexDirection: "row",
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm,
    gap: SPACING.sm,
    backgroundColor: COLORS.white,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
  },
  quickChip: {
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.xs,
    borderRadius: 16,
    backgroundColor: COLORS.panelHover,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  quickChipText: { fontSize: FONTS.sizes.caption, color: COLORS.inkSecondary, fontWeight: "500" },
  messageList: { padding: SPACING.md, paddingBottom: SPACING.xl },
  bubble: {
    maxWidth: "80%",
    padding: SPACING.md,
    borderRadius: 12,
    marginBottom: SPACING.sm,
  },
  bubbleUser: {
    alignSelf: "flex-end",
    backgroundColor: COLORS.navy,
  },
  bubbleAssistant: {
    alignSelf: "flex-start",
    backgroundColor: COLORS.white,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  bubbleText: { fontSize: FONTS.sizes.body, lineHeight: 22 },
  bubbleTextUser: { color: COLORS.white },
  bubbleTextAssistant: { color: COLORS.ink },
  safetyNote: {
    fontSize: FONTS.sizes.caption,
    color: COLORS.warning,
    marginTop: SPACING.xs,
    fontStyle: "italic",
  },
  langTag: {
    fontSize: FONTS.sizes.micro,
    color: COLORS.slate,
    marginTop: SPACING.xs,
    textAlign: "right",
  },
  inputBar: {
    flexDirection: "row",
    alignItems: "flex-end",
    padding: SPACING.md,
    backgroundColor: COLORS.white,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  input: {
    flex: 1,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: 20,
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm,
    fontSize: FONTS.sizes.body,
    color: COLORS.ink,
    backgroundColor: COLORS.panel,
    maxHeight: 100,
  },
  sendButton: {
    marginLeft: SPACING.sm,
    backgroundColor: COLORS.teal,
    borderRadius: 20,
    paddingHorizontal: SPACING.lg,
    paddingVertical: SPACING.sm,
    justifyContent: "center",
    alignItems: "center",
    minWidth: 60,
  },
  sendButtonDisabled: { opacity: 0.4 },
  sendButtonText: { color: COLORS.white, fontSize: FONTS.sizes.body, fontWeight: "600" },
});
