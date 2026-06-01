import axios from "axios";

export const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8765";

export const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

export interface Connection {
  id: number;
  site_name: string;
  site_url: string;
  api_key: string;
  is_active: boolean;
  last_test_success: boolean | null;
  last_test_message: string | null;
  last_sync_at: string | null;
  erp_user: string | null;
  erp_full_name: string | null;
  is_administrator: boolean;
}

export interface Chat {
  id: number;
  title: string;
  connection_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: number;
  role: string;
  content: string;
  charts?: ChartPayload[];
  queries?: Record<string, unknown>[];
  created_at: string;
}

export interface ChartPayload {
  chart_type: string;
  title?: string;
  data: {
    labels?: string[];
    datasets?: { label: string; data: number[] }[];
  };
}

export interface AppSettings {
  language: string;
  ai: {
    provider: string;
    model: string;
    temperature: number;
    max_tokens: number;
    ollama_base_url?: string | null;
    openai_api_key?: string | null;
    openai_base_url?: string | null;
  };
  permissions: { read_only: boolean; write_mode_enabled: boolean };
  active_connection_id: number | null;
}

export interface ProviderInfo {
  id: string;
  name: string;
  models: string[];
}

export interface SessionInfo {
  active_connection_id: number | null;
  language: string;
  connection: {
    id: number;
    site_name: string;
    site_url: string;
    erp_user: string | null;
    erp_full_name: string | null;
    last_sync_at: string | null;
    is_administrator: boolean;
  } | null;
  write_mode_available: boolean;
  write_mode_enabled: boolean;
}
