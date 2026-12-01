/**
 * CAT-WO-03 item 5 · Checklists: requirements (app.v_requirement, the nightly build with the latest person override
 * applied), summary counts, the Gaps matrix, and overrides (link / not required / clear; append-only).
 * Every filter and sort is whitelisted and bound. The best-document cell obeys the live Drive check as the user
 * (R-020 condition 1): a file the user can't open shows "on file (no access)" with its result, but no name or link.
 */
import type { Db } from "./db";
import type { Session } from "./session";
import { driveBatchGet, FILE_ID_RE, isTransient, type FetchLike } from "./google";
import { decodeLabels, INCLUDE_LABELS, SCHEMA, type LiveValues } from "./labels";
import { logEvent } from "./log";
import { buildEditMods, validateEdit, type EditSet } from "./edit";
import { liveWritable, recordEvents } from "./editflow";
import { modifyLabels } from "./google";

export const RULES = [
  { id: "LP-SUB", checklist: "lp_subscriptions", title: "LP subscription agreements", subtype: "OFF-03", subject: "entity_partner" },
  { id: "LP-SIDE", checklist: "lp_subscriptions", title: "Side letters", subtype: "OFF-05", subject: "entity_partner" },
  { id: "GP-COMMIT", checklist: "lp_subscriptions", title: "GP commitment", subtype: "OFF-04", subject: "entity_partner" },
  { id: "AUDITED-FS", checklist: "fund_level", title: "Audited financial statements", subtype: "AUD-01", subject: "entity_fy" },
  { id: "K1-SET", checklist: "fund_level", title: "K-1 set", subtype: "AUD-03", subject: "entity_partner_fy" },
  { id: "PCAP-Q", checklist: "fund_level", title: "PCAP (quarterly capital statements)", subtype: null, subject: "entity_partner_quarter" },
] as const;
export const RULE_IDS: readonly string[] = RULES.map((r) => r.id);
/** the kind a linked document is labelled with, per rule (CAT-WO-03.1) */
const LINK_KIND: Record<string, string> = {
  "LP-SUB": "subscription_agreement", "LP-SIDE": "side_letter", "GP-COMMIT": "subscription_agreement",
  "AUDITED-FS": "audited_financial_statements", "K1-SET": "k1", "PCAP-Q": "capital_statement",
};

/**
 * CAT-WO-03.1 (Ryan): "This is the one" also makes the document's LABELS match the requirement, as the person:
 * kind = the rule's kind, + the row's entity (kept with any others), fiscal year = the row's FY, and the period
 * (annual for audited FS, the quarter for a PCAP). Only values the published labels can hold; nothing else changes.
 */
export function linkEdits(key: string, live: Pick<LiveValues, "entities">): EditSet {
  const [rule, entity, , fyS, qS] = key.split("|");
  const ch = (f: string) => (SCHEMA.doc.fields as Record<string, { choices?: Record<string, string> }>)[f]?.choices ?? {};
  const out: EditSet = {};
  const kind = LINK_KIND[rule];
  if (kind && Object.hasOwn(ch("kind"), kind)) out.kind = kind;
  if (entity && Object.hasOwn(ch("entity"), entity) && !(live.entities ?? []).includes(entity)) out.entities = [...new Set([...(live.entities ?? []), entity])].sort();
  if (fyS) out.fiscal_year = Number(fyS);
  const period = rule === "AUDITED-FS" ? "fy" : qS ? qS.toLowerCase() : null;
  if (period && Object.hasOwn(ch("period"), period)) out.period = period;
  return out;
}
/** CAT-WO-13 (R-058): how often a rule expects a document per entity (ops.requirement_cadence; no row = annual) */
/** CAT-WO-19: Find's Period codes (labels: FY / Q1-Q4) */
export const PERIODS = ["fy", "q1", "q2", "q3", "q4"] as const;
export const CADENCES = ["quarterly", "annual", "none"] as const;
export const RESULTS = ["missing", "on_file", "none_found", "met", "not_required", "no_roster", "applicability_not_set"] as const;
const SORT: Record<string, string> = {
  urgency: "urgency", entity: "entity_code", partner: "partner_code", period: "fiscal_year", result: "result",
  best_date: "best_date", candidates: "n_candidates", kind: "best_kind",
};
export const SORTABLE = Object.keys(SORT);
const ENT = /^[A-Za-z0-9()_ -]{1,40}$/;
export const REQ_KEY = /^[A-Z0-9-]{2,20}\|[A-Za-z0-9()_ -]{1,40}\|[A-Z0-9-]{0,20}\|[0-9]{0,4}\|(Q[1-4])?$/;
export const PAGE_SIZES = [10, 25, 100];

export class SpecError extends Error {}
export interface ChecklistSpec {
  rule: string; entity: string | null; fy: number | null; q: number | null; results: string[]; cadence: string | null;
  /** CAT-WO-19: the same period key as Find (fy = the annual row, q1..q4 = that quarter) and a fiscal-year range */
  period: string | null; fyFrom: number | null; fyTo: number | null;
  sort: { col: string; dir: "asc" | "desc" }; page: number; pageSize: number;
}

export function parseChecklistSpec(u: URLSearchParams): ChecklistSpec {
  const rule = u.get("rule") ?? "LP-SUB";
  if (!RULE_IDS.includes(rule)) throw new SpecError("rule");
  const entity = u.get("entity") || null;
  if (entity && !ENT.test(entity)) throw new SpecError("entity");
  const fy = u.get("fy") ? Number(u.get("fy")) : null;
  if (fy !== null && !(Number.isInteger(fy) && fy >= 1990 && fy <= 2100)) throw new SpecError("fy");
  const q = u.get("q") ? Number(u.get("q")) : null;
  if (q !== null && ![1, 2, 3, 4].includes(q)) throw new SpecError("q");
  const period = u.get("period") || null;
  if (period !== null && !(PERIODS as readonly string[]).includes(period)) throw new SpecError("period");
  const yr = (k: string) => {
    const v = u.get(k) ? Number(u.get(k)) : null;
    if (v !== null && !(Number.isInteger(v) && v >= 1990 && v <= 2100)) throw new SpecError(k);
    return v;
  };
  const fyFrom = yr("fy_from"), fyTo = yr("fy_to");
  const cadence = u.get("cadence") || null;
  if (cadence && !(CADENCES as readonly string[]).includes(cadence)) throw new SpecError("cadence");
  const results = (u.get("result") ?? "").split(",").filter(Boolean);
  if (!results.every((r) => (RESULTS as readonly string[]).includes(r))) throw new SpecError("result");
  const col = u.get("sort") ?? "urgency";
  if (!SORTABLE.includes(col)) throw new SpecError("sort");
  const pageSize = Number(u.get("pageSize") ?? 25);
  if (!PAGE_SIZES.includes(pageSize)) throw new SpecError("pageSize");
  const page = Math.max(0, Math.min(10_000, Number(u.get("page") ?? 0) || 0));
  return { rule, entity, fy, q, period, fyFrom, fyTo, results, cadence, sort: { col, dir: u.get("dir") === "desc" ? "desc" : "asc" }, page, pageSize };
}

export function checklistQuery(s: ChecklistSpec): { sql: string; countsSql: string; params: unknown[]; scopeParams: unknown[] } {
  const params: unknown[] = [];
  const p = (v: unknown) => { params.push(v); return `$${params.length}`; };
  const scope = [`r.rule_id = ${p(s.rule)}`];
  if (s.entity) scope.push(`r.entity_code = ${p(s.entity)}`);
  if (s.fy !== null) scope.push(`r.fiscal_year = ${p(s.fy)}`);
  if (s.q !== null) scope.push(`r.fiscal_quarter = ${p(s.q)}`);
  if (s.period === "fy") scope.push("r.fiscal_year IS NOT NULL AND r.fiscal_quarter IS NULL");
  else if (s.period) scope.push(`r.fiscal_quarter = ${p(Number(s.period.slice(1)))}`);
  if (s.fyFrom !== null) scope.push(`r.fiscal_year >= ${p(s.fyFrom)}`);
  if (s.fyTo !== null) scope.push(`r.fiscal_year <= ${p(s.fyTo)}`);
  if (s.cadence) scope.push(`r.cadence = ${p(s.cadence)}`);
  const scopeParams = [...params];
  const where = [...scope];
  if (s.results.length) where.push(`r.result = ANY(${p(s.results)}::text[])`);
  const dir = s.sort.dir === "desc" ? "DESC NULLS LAST" : "ASC NULLS LAST";
  const order = `${SORT[s.sort.col]} ${dir}, urgency, entity_code, partner_code NULLS FIRST, fiscal_year, fiscal_quarter`;
  return {
    params, scopeParams,
    // names: app.v_party only (display name beside the code; to the screen, never logged)
    sql: `SELECT r.req_key, r.rule_id, r.entity_code, r.partner_code, r.fiscal_year, r.fiscal_quarter, r.result, r.sub_status, r.urgency,
                 r.best_file_id, r.best_kind, r.best_stage, r.best_status, r.best_date, r.best_reason, r.best_source, r.best_out_of_scope, r.best_page, r.cadence,
                 r.n_candidates, r.override_action, r.override_note, r.override_by, r.override_at,
                 (SELECT v.display_name FROM app.v_party v WHERE v.entity_code = r.entity_code AND v.partner_code = r.partner_code LIMIT 1) AS partner_name,
                 count(*) OVER ()::int AS matched
          FROM app.v_requirement r WHERE ${where.join(" AND ")}
          ORDER BY ${order} LIMIT ${s.pageSize} OFFSET ${s.page * s.pageSize}`,
    countsSql: `SELECT r.result, count(*)::int AS n FROM app.v_requirement r WHERE ${scope.join(" AND ")} GROUP BY r.result`,
  };
}

/** Gaps matrix for a fund-level rule: entity x period cells with counts by result. */
export function gapsQuery(rule: string, entity: string | null, cadence: string | null = null): { sql: string; params: unknown[] } {
  if (!RULE_IDS.includes(rule)) throw new SpecError("rule");
  if (entity && !ENT.test(entity)) throw new SpecError("entity");
  if (cadence && !(CADENCES as readonly string[]).includes(cadence)) throw new SpecError("cadence");
  const params: unknown[] = [rule];
  const ent = entity ? (params.push(entity), ` AND entity_code = $${params.length}`) : "";
  const cad = cadence ? (params.push(cadence), ` AND cadence = $${params.length}`) : "";
  return {
    params,
    sql: `SELECT entity_code, cadence, fiscal_year, fiscal_quarter, result, count(*)::int AS n
          FROM app.v_requirement WHERE rule_id = $1${ent}${cad}
          GROUP BY 1, 2, 3, 4, 5 ORDER BY 1, 3, 4`,
  };
}

/** The remembered Checklists state per user (app.user_pref 'checklists'): whitelisted, null when invalid. */
export const CHECKLIST_COLUMNS = ["requirement", "result", "best", "kind", "stage", "date", "why", "candidates"];
export function checklistPref(x: unknown): Record<string, unknown> | null {
  const o = (x ?? {}) as Record<string, unknown>;
  try {
    const u = new URLSearchParams();
    for (const k of ["rule", "entity", "fy", "q", "period", "cadence", "sort", "dir", "pageSize"]) if (o[k] != null && o[k] !== "") u.set(k, String(o[k]));
    if (o.fyFrom != null && o.fyFrom !== "") u.set("fy_from", String(o.fyFrom));
    if (o.fyTo != null && o.fyTo !== "") u.set("fy_to", String(o.fyTo));
    if (Array.isArray(o.results)) u.set("result", (o.results as unknown[]).map(String).join(","));
    const s = parseChecklistSpec(u);
    const widths: Record<string, number> = {};
    for (const [k, v] of Object.entries((o.widths ?? {}) as Record<string, unknown>)) {
      const n = Math.round(Number(v));
      if (CHECKLIST_COLUMNS.includes(k) && Number.isFinite(n)) widths[k] = Math.max(60, Math.min(900, n));
    }
    const tab = o.tab === "gaps" ? "gaps" : "rows";
    return { rule: s.rule, entity: s.entity, fy: s.fy, q: s.q, period: s.period, fyFrom: s.fyFrom, fyTo: s.fyTo, cadence: s.cadence, results: s.results, sort: s.sort.col, dir: s.sort.dir, pageSize: s.pageSize, widths, tab };
  } catch { return null; }
}

// ------------------------------------------------------------------ live access on the best document
export type Access = { state: "ok"; name: string; link: string } | { state: "no_access" } | { state: "check_failed" } | { state: "out_of_scope" };

/** Drive files.get AS THE USER for the visible best documents; secret tier (live) is treated as no access. */
export async function accessFor(token: string, ids: string[], f?: FetchLike): Promise<{ map: Map<string, Access>; expired: boolean }> {
  const map = new Map<string, Access>();
  const uniq = [...new Set(ids.filter((x) => FILE_ID_RE.test(x)))];
  let unauth = 0;
  for (let i = 0; i < uniq.length; i += 100) {
    const chunk = uniq.slice(i, i + 100);
    const m = await driveBatchGet(token, chunk, { fields: "id,name,webViewLink,labelInfo", includeLabels: INCLUDE_LABELS }, f);
    for (const id of chunk) {
      const it = m.get(id);
      if (!it) { map.set(id, { state: "check_failed" }); continue; }
      if (it.status === 200 && it.body) {
        const live = decodeLabels(it.body.labelInfo as never);
        if (live.tier === "secret") map.set(id, { state: "no_access" });
        else map.set(id, { state: "ok", name: String(it.body.name ?? ""), link: String(it.body.webViewLink ?? "") });
        continue;
      }
      if (it.status === 401) { unauth++; map.set(id, { state: "check_failed" }); continue; }
      map.set(id, isTransient(it) ? { state: "check_failed" } : { state: "no_access" });
    }
  }
  return { map, expired: uniq.length > 0 && unauth === uniq.length };
}

/** What the browser gets for a best / candidate document: the name and link ONLY when the live check passed. */
export function shownDoc(fileId: string | null, a: Access | undefined, outOfScope = false) {
  if (!fileId) return null;
  if (outOfScope) return { access: "out_of_scope" as const };
  if (!a || a.state !== "ok") return { access: (a?.state ?? "check_failed") as "no_access" | "check_failed" };
  return { access: "ok" as const, file_id: fileId, name: a.name, link: a.link };
}

// ------------------------------------------------------------------ overrides (append-only)
type Out = { status: number; body: Record<string, unknown> };
export async function overrideWrite(body: unknown, ctx: { session: Session; db: Db; fetch?: FetchLike }): Promise<Out> {
  const o = (body ?? {}) as Record<string, unknown>;
  const key = String(o.req_key ?? "");
  if (!REQ_KEY.test(key)) return { status: 400, body: { error: "bad_input", reason: "req_key" } };
  const action = String(o.action ?? "");
  if (!["link", "not_required", "clear"].includes(action)) return { status: 400, body: { error: "bad_input", reason: "action" } };
  const note = o.note == null || o.note === "" ? null : String(o.note);
  if (note !== null && note.length > 2000) return { status: 400, body: { error: "bad_input", reason: "note_too_long" } };
  if (action === "not_required" && !note?.trim()) return { status: 400, body: { error: "bad_input", reason: "reason_required" } };
  const req = await ctx.db.rows<{ override_action: string | null }>("SELECT override_action FROM app.v_requirement WHERE req_key = $1", [key]);
  if (!req.length) return { status: 404, body: { error: "not_found" } };
  if (note) {
    // CISO review: LP names live only in ref.party / ref.party_alias; a note naming a partner of that entity is refused
    const names = await ctx.db.rows<{ display_name: string }>("SELECT display_name FROM app.v_party WHERE entity_code = $1", [key.split("|")[1]]);
    const low = note.toLowerCase();
    if (names.some((n) => n.display_name && n.display_name.trim().length >= 4 && low.includes(n.display_name.trim().toLowerCase())))
      return { status: 400, body: { error: "bad_input", reason: "note_names_a_partner_use_the_code" } };
  }
  if (action === "clear" && !req[0].override_action) return { status: 400, body: { error: "bad_input", reason: "nothing_to_clear" } };
  let fileId: string | null = null, docId: string | null = null, labelsWritten: string[] = [];
  if (action === "link") {
    fileId = String(o.file_id ?? "");
    if (!FILE_ID_RE.test(fileId)) return { status: 400, body: { error: "bad_input", reason: "file_id" } };
    const f = await ctx.db.rows<{ document_id: string | null }>("SELECT document_id::text AS document_id FROM app.v_find_x WHERE file_id = $1", [fileId]);
    if (!f.length) return { status: 403, body: { error: "no_access" } };       // one answer for out of scope / can't open
    // the user must be able to open AND label it (the link writes its labels to match the requirement)
    const acc = await liveWritable(ctx.session.at, [fileId], ctx.fetch);
    if (acc.expired) return { status: 401, body: { error: "signin_required", login: "/api/auth/login" } };
    if (!acc.ok.length) return { status: 403, body: { error: acc.noAccess.length ? "no_access" : "access_check_failed" } };
    docId = f[0].document_id;
    const set = linkEdits(key, acc.live.get(fileId) ?? { entities: [] });
    if (Object.keys(set).length) {
      const v = validateEdit(set);
      if (!v.ok) return { status: 400, body: { error: "bad_input", reason: v.reason } };
      const { labelModifications, labels } = buildEditMods(v.value, ctx.session.email);   // a person's decision on THIS file: Confirmed
      const d = await modifyLabels(ctx.session.at, fileId, labelModifications, ctx.fetch);
      if (d.status !== 200) {
        logEvent("checklist_override", { outcome: "drive_refused", action, rule_id: key.split("|")[0], file_id: fileId, drive_status: d.status });
        return { status: d.status === 401 ? 401 : d.status === 403 || d.status === 404 ? 403 : 502, body: { error: "drive_write_failed", drive_status: d.status } };
      }
      // the event applies the values to the catalog at once (006 trigger), as person-set
      await recordEvents(ctx.db, [{ file_id: fileId, document_id: docId }], ctx.session.email, v.value, labels, "checklist_link");
      labelsWritten = labels;
    }
  }
  await ctx.db.exec(
    `INSERT INTO app.requirement_override (req_key, action, file_id, document_id, note, by_email) VALUES ($1, $2, $3, $4::bigint, $5, $6)`,
    [key, action, fileId, docId, note, ctx.session.email.toLowerCase()]);
  logEvent("checklist_override", { outcome: "ok", action, rule_id: key.split("|")[0], file_id: fileId ?? undefined, labels: labelsWritten });
  return { status: 200, body: { ok: true, labels: labelsWritten } };
}
