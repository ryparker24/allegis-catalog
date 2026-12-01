"use client";
import { display, type VocabList } from "@/lib/vocab";

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, { ...init, headers: { "content-type": "application/json", ...(init?.headers ?? {}) }, credentials: "same-origin" });
  if (r.status === 401) {
    window.location.href = `/api/auth/login?next=${encodeURIComponent(window.location.pathname)}`;
    throw new Error("signin_required");
  }
  const body = (await r.json().catch(() => ({}))) as T & { error?: string; login?: string };
  if (r.status === 409 && body.error === "consent_required" && body.login) {
    window.location.href = body.login; // incremental consent: drive.metadata on first Review write
    throw new Error("consent_required");
  }
  if (!r.ok) throw Object.assign(new Error(body.error || `HTTP ${r.status}`), { body, status: r.status });
  return body;
}

export interface Row {
  file_id: string;
  document_id: string | number | null;
  name: string;
  web_view_link: string;
  kind: string | null;
  entities: string[];
  portcos: string[];
  fiscal_year: number | null;
  period: string | null;
  stage: string | null;
  executed_date: string | null;
  workstream: string | null;
  issuer: string | null;
  tier: string | null;
  review_status: string | null;
  status: string | null;
  issued_date: string | null;
  issuing_entity: string | null;
  receiving_entities: string[];
  subject_codes?: string[];
  subject_person?: string | null;
  /** CAT-WO-03.1 Location (live-checked rows only) */
  location?: string | null;
  location_folder_id?: string | null;
  other_locations?: number | null;
  /** CAT-WO-04 version family */
  family_id?: string | number | null;
  version_role?: string | null;
  versions?: number | null;
  subject_candidates?: string[] | null;
  subject_reasons?: string[] | null;     // CAT-WO-06: Match subject reason codes (content)
  content_disagrees?: string[] | null;   // CAT-WO-06: fiscal_year / period / entity
  period_disagrees?: string[] | null;    // CAT-WO-19: sources_year / sources_period / catalog_year / catalog_period / undated_event / ambiguous
  signed_date: string | null;
  effective_date: string | null;
  is_primary: boolean | null;
  modified_time: string | null;
  file_type_family: string | null;
  queue_reason: string | null;
  requires_execution?: boolean | null;
  signals: string[] | null;
  confidence: string | null;
  stage_suggested: string | null;
  changed: string[];
  catalog: Record<string, unknown>;
}
export interface NotShown { noAccess: number; checkFailed: number; total: number }

const LIST_OF: Record<string, VocabList | undefined> = { kind: "kind", period: "period", stage: "stage", tier: "tier", workstream: "workstream", issuer: "issuer", review: "review", review_status: "review", status: "status", version_role: "version_role" };
export function show(col: string, v: unknown): string {
  if (v == null || v === "") return "";
  if (Array.isArray(v)) return v.join(", ");
  const list = LIST_OF[col];
  if (list) return display(list, String(v));
  if (typeof v === "boolean") return v ? "yes" : "";
  if (col.endsWith("_time") || col.endsWith("_date")) return String(v).slice(0, 10);
  return String(v);
}

export function previewUrl(fileId: string): string {
  return `https://drive.google.com/file/d/${encodeURIComponent(fileId)}/preview`;
}
