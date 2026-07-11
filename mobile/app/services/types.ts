export interface ABHAPatient {
  abha_id: string;
  abha_address: string;
  name: string;
  age?: number;
  gender?: string;
  preferred_language: string;
  consent_active: boolean;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  language: string;
  content_type: "text" | "voice";
  safety_passed: boolean;
  safety_notes: string[];
  timestamp: string;
}

export interface ChatSession {
  id: string;
  patient_name: string;
  language: string;
  consent_valid: boolean;
  active_context?: Record<string, unknown>;
}

export interface ParsedHealthContext {
  conditions: Array<{ name: string; status: string; notes?: string }>;
  medications: Array<{ name: string; dose: string; frequency: string; notes?: string }>;
  observations: Array<{ name: string; value: string; unit: string; reference_range: string }>;
  procedures: Array<{ name: string; procedure_date: string }>;
  allergies: Array<{ substance: string; severity: string }>;
  immunizations: Array<{ vaccine_name: string; date_administered: string }>;
  recent_visits: Array<{ facility: string; visit_date: string; visit_type: string; doctor: string }>;
  source_record_ids: string[];
  record_date: string;
  patient_info: Record<string, unknown>;
  to_readable_text?: () => string;
}

export interface SendMessageResponse {
  message_id: string;
  role: string;
  content: string;
  language: string;
  safety_passed: boolean;
  safety_notes: string[];
  emergency_detected: boolean;
  emergency_message: string;
}
