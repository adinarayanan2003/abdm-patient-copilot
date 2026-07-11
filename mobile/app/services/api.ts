import Constants from "expo-constants";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { ChatSession, ChatMessage, SendMessageResponse } from "./types";

const API_BASE = Constants.expoConfig?.extra?.apiBaseUrl ?? "http://localhost:8000/api";

class APIClient {
  private async request<T>(path: string, options?: RequestInit): Promise<T> {
    const url = `${API_BASE}${path}`;
    const response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options?.headers,
      },
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Request failed" }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }
    return response.json();
  }

  async createSession(abhaId: string = "", language: string = "en"): Promise<ChatSession> {
    const data = await this.request<ChatSession>("/chat/session", {
      method: "POST",
      body: JSON.stringify({ abha_id: abhaId, language }),
    });
    await AsyncStorage.setItem("session_id", data.id);
    return data;
  }

  async getSession(sessionId: string): Promise<ChatSession> {
    return this.request<ChatSession>(`/chat/session/${sessionId}`);
  }

  async deleteSession(sessionId: string): Promise<void> {
    await this.request(`/chat/session/${sessionId}`, { method: "DELETE" });
    await AsyncStorage.removeItem("session_id");
  }

  async sendMessage(
    sessionId: string,
    content: string,
    language: string = "en",
  ): Promise<SendMessageResponse> {
    return this.request<SendMessageResponse>("/chat/message", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, content, language }),
    });
  }

  async loadSyntheticRecords(sessionId: string, patientId: string = "patient_1"): Promise<{
    readable_summary: string;
    parsed_context: Record<string, unknown>;
  }> {
    return this.request("/records/context/load-synthetic", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, patient_id: patientId }),
    });
  }

  async explainTerm(sessionId: string, term: string): Promise<{
    explanation: string;
    terms_explained: Array<{ term: string; explanation: string }>;
  }> {
    return this.request("/records/explain", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, specific_term: term }),
    });
  }

  async translate(text: string, source: string, target: string): Promise<{
    translated_text: string;
    source_language: string;
    target_language: string;
  }> {
    return this.request("/language/translate", {
      method: "POST",
      body: JSON.stringify({ text, source_language: source, target_language: target }),
    });
  }

  async verifyABHA(abhaId: string): Promise<{ verified: boolean; name?: string; message: string }> {
    return this.request("/abdm/abha/verify", {
      method: "POST",
      body: JSON.stringify({ abha_id: abhaId }),
    });
  }

  async getHealthCheck(): Promise<Record<string, unknown>> {
    return this.request("/chat/health");
  }

  async getSavedSessionId(): Promise<string | null> {
    return AsyncStorage.getItem("session_id");
  }
}

export const api = new APIClient();
