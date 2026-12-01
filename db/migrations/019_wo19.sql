-- CAT-WO-19 · fiscal period on Finance documents (broad sweep 1; rulings R-069..R-074, proposed until Ryan clears the dry run).
-- Rules PER-070 / PER-073 / PER-074 / PER-101..PER-109 run in pipeline/period_wo19.py (after every derive, from
-- apply_derive_wo02): applies_to 'content' + a JSON spec, like BANK-L4 (drive_crawl reads only 'name' / path rules, so a
-- JSON pattern never reaches it). Not provisional: pages_wo06 --seed-rules never removes them. One row per pattern family:
-- a veto = a new version with active = false.
-- ops.period_check: what the pass derived per scope document (codes / period strings only, never a name or a path), what it
-- wrote on the fields ops.build_documents does not reset (so a vetoed rule's value can be cleared), and the reasons for the
-- review lane "Period disagrees". app.v_review_queue gains the lane (before Status unknown); app.v_review_counts appends
-- period_disagrees as its LAST column (CREATE OR REPLACE can only append). Re-runnable.
BEGIN;
CREATE TABLE IF NOT EXISTS ops.period_check (
  document_id    bigint PRIMARY KEY REFERENCES cat.document (document_id) ON DELETE CASCADE,
  fy             integer,
  period         text CHECK (period IS NULL OR period IN ('fy', 'q1', 'q2', 'q3', 'q4')),
  fy_rule        text,
  period_rule    text,
  fy_source      text CHECK (fy_source IS NULL OR fy_source IN ('folder', 'name', 'page1', 'eff')),
  period_source  text CHECK (period_source IS NULL OR period_source IN ('folder', 'name', 'page1', 'eff')),
  fy_token       text,          -- the matched date / period string (e.g. 2023-01, Q3 2024): never words
  period_token   text,
  eff_rule       text,
  w_fye          boolean NOT NULL DEFAULT false,   -- written by this pass (fields build_documents does not reset)
  w_pend         date,
  w_eff          date,
  disagrees      text[] CHECK (disagrees IS NULL OR disagrees <@ ARRAY['sources_year', 'sources_period', 'catalog_year',
                                                                     'catalog_period', 'undated_event', 'ambiguous']::text[]),
  flagged_at     timestamptz,   -- when the current reasons were first raised (a review event after it clears the lane)
  checked_at     timestamptz NOT NULL DEFAULT now()
);
-- what this pass wrote on the rule fields too: build_documents only resets documents that have rule signals, so a value
-- written on a document with none would otherwise look like a catalog value the next night
ALTER TABLE ops.period_check ADD COLUMN IF NOT EXISTS w_fy integer;
ALTER TABLE ops.period_check ADD COLUMN IF NOT EXISTS w_q smallint;
ALTER TABLE ops.period_check ADD COLUMN IF NOT EXISTS w_ty integer;
ALTER TABLE ops.period_check ADD COLUMN IF NOT EXISTS w_pt text;
REVOKE ALL ON ops.period_check FROM PUBLIC;
GRANT SELECT ON ops.period_check TO catalog_app;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM ops.decomposition_rule
             WHERE rule_id IN ('PER-070', 'PER-073', 'PER-074', 'PER-101', 'PER-102', 'PER-103', 'PER-104', 'PER-105', 'PER-106',
                               'PER-107', 'PER-108', 'PER-109', 'PER-110', 'PER-111') AND applies_to <> 'content') THEN
    RAISE EXCEPTION 'a CAT-WO-19 rule id is already used by a different rule: pick free rule ids';
  END IF;
END $$;
INSERT INTO ops.decomposition_rule (rule_id, version, field, applies_to, pattern, value, priority, active, notes, multi, provisional) VALUES
 ('PER-070', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-070", "family": "annual", "kinds": ["k1", "tax_return", "tax_form", "audited_financial_statements", "pbc_request"]}',
  'PER-070', 5, true, 'CAT-WO-19 R-070: annual kinds get Period = FY when the fiscal year is known; tax year = FY (R-069) for K-1s, returns, tax forms', false, false),
 ('PER-073', 1, 'effective_date', 'content', '{"engine": "period_wo19", "ruling": "R-073", "family": "monthly", "kinds": ["bank_stmt", "invoice", "receipt", "payroll"]}',
  'PER-073', 5, true, 'CAT-WO-19 R-073: monthly docs: Period = quarter of the month; Effective date = month-end (statements) / invoice or receipt date; period end = month-end', false, false),
 ('PER-074', 1, 'effective_date', 'content', '{"engine": "period_wo19", "ruling": "R-074", "family": "event", "kinds": ["capital_call_notice", "distribution_notice", "wire_confirmation", "escrow_notice"]}',
  'PER-074', 5, true, 'CAT-WO-19 R-074: event docs: Period = quarter of the event date (name, else page 1); Effective date = that date; undated -> blank + Period disagrees', false, false),
 ('PER-101', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "quarter", "sources": ["folder_path", "name"]}',
  'PER-101', 5, true, 'CAT-WO-19 R-072: YYYY-Qn, YYYY Qn, Qn YYYY, QnYY, Qn''YY, nQYY -> that quarter', false, false),
 ('PER-102', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "year_month", "sources": ["folder_path", "name"]}',
  'PER-102', 5, true, 'CAT-WO-19 R-072: YYYY.MM, YYYY-MM, YYYY_MM, YYYYMM, MM.YYYY, month name + year -> quarter of the month', false, false),
 ('PER-103', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "period_end_date", "sources": ["folder_path", "name"]}',
  'PER-103', 5, true, 'CAT-WO-19 R-072: a full date ending a quarter (3/31, 6/30, 9/30, 12/31) -> that quarter; 12/31 -> FY or Q4 by kind', false, false),
 ('PER-104', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "other_date", "sources": ["folder_path", "name"]}',
  'PER-104', 5, true, 'CAT-WO-19 R-073 / R-074: any other full date on a monthly or event document -> quarter of its month', false, false),
 ('PER-105', 1, 'fiscal_year', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "fy_marker", "sources": ["folder_path", "name"]}',
  'PER-105', 5, true, 'CAT-WO-19 R-072: FYYYYY, FY YY, TY YYYY, CY YYYY, "YYYY Tax Return(s)" -> fiscal year, period FY', false, false),
 ('PER-106', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "year_end", "sources": ["folder_path", "name"]}',
  'PER-106', 5, true, 'CAT-WO-19 R-072: Year End YYYY, YE YYYY, YEYY, FYE YYYY, YYYY YE -> FY (Q4 for quarterly / monthly / event kinds)', false, false),
 ('PER-107', 1, 'fiscal_year', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "year_folder", "sources": ["folder_path"]}',
  'PER-107', 5, true, 'CAT-WO-19 R-072: a folder named by a year -> fiscal year only, never a period', false, false),
 ('PER-108', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-071", "family": "page1", "sources": ["content"]}',
  'PER-108', 5, true, 'CAT-WO-19 R-071: first page (CAT-WO-06 content_period_end / content_quarter / content_fiscal_year), after folder and name', false, false),
 ('PER-109', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-071", "family": "effective_date", "sources": ["effective_date"]}',
  'PER-109', 5, true, 'CAT-WO-19 R-071: the document''s effective date, last source', false, false),
 ('PER-110', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "other_date_general", "sources": ["folder_path", "name"]}',
  'PER-110', 5, false, 'CAT-WO-19 R-072 widening: any other full date on any other kind (or no kind) -> quarter of its month. Stored INACTIVE 2026-12-01 (pending Ryan)', false, false),
 ('PER-111', 1, 'period', 'content', '{"engine": "period_wo19", "ruling": "R-072", "family": "no_kind_period"}',
  'PER-111', 5, true, 'CAT-WO-19: documents with no kind get a Period too (inactive: fiscal year only)', false, false)
ON CONFLICT (rule_id, version) DO NOTHING;

-- the review lane "Period disagrees" (CAT-WO-15 mechanism): after Content disagrees, before Status unknown
CREATE OR REPLACE VIEW app.v_review_queue WITH (security_barrier = true) AS
 SELECT q.file_id, q.document_id, q.web_view_link, q.mime_type, q.file_type_family, q.modified_time, q.tier, q.kind, q.fiscal_year,
    q.period, q.effective_date, q.workstream, q.issuer, q.requires_execution, q.stage, q.signed_date, q.pii_lp, q.entities, q.portcos,
    q.is_primary, q.confidence, q.stage_suggested, q.signals, q.reviewed, q.queue_reason,
        CASE q.queue_reason
            WHEN 'stage_unknown'::text THEN 1
            WHEN 'low_confidence_executed'::text THEN 2
            WHEN 'no_kind'::text THEN 3
            WHEN 'match_subject'::text THEN 4
            WHEN 'content_disagrees'::text THEN 5
            WHEN 'period_disagrees'::text THEN 6
            ELSE 7
        END AS queue_rank,
        CASE q.confidence
            WHEN 'none'::text THEN 0
            WHEN 'low'::text THEN 1
            WHEN 'medium'::text THEN 2
            WHEN 'high'::text THEN 3
            ELSE 4
        END AS confidence_rank,
    q.status, q.subject_candidates,
    array_to_string(COALESCE(dl.path_segments, fo.path_segments), ' › '::text) AS location,
    COALESCE(dl.folder_id, fo.parent_ids[1]) AS location_folder_id,
    GREATEST(COALESCE(dl.n_folders, 1) - 1, 0) AS other_locations,
    q.subject_reasons, q.content_disagrees, q.period_disagrees
   FROM ( SELECT v.file_id, v.document_id, v.web_view_link, v.mime_type, v.file_type_family, v.modified_time, v.tier, v.kind,
            v.fiscal_year, v.period, v.effective_date, v.workstream, v.issuer, v.requires_execution, v.stage, v.signed_date, v.pii_lp,
            v.entities, v.portcos, v.is_primary, v.confidence, v.stage_suggested, v.signals, v.reviewed,
            COALESCE(d.status_confirmed, d.status_auto) AS status,
            sc.partner_codes AS subject_candidates,
            sc.reasons AS subject_reasons,
            cc.content_disagrees,
            pc.disagrees AS period_disagrees,
                CASE
                    WHEN NOT v.reviewed AND v.requires_execution AND v.stage = 'unknown'::text THEN 'stage_unknown'::text
                    WHEN NOT v.reviewed AND v.stage = 'fully_executed'::text AND v.confidence = 'low'::text THEN 'low_confidence_executed'::text
                    WHEN NOT v.reviewed AND v.kind IS NULL THEN 'no_kind'::text
                    WHEN sc.document_id IS NOT NULL AND (sc.content_lane OR NOT (EXISTS ( SELECT 1
                       FROM app.review_event m
                      WHERE m.document_id = v.document_id AND m.source = 'match_subject'::text))) THEN 'match_subject'::text
                    WHEN cc.content_disagrees IS NOT NULL AND NOT (EXISTS ( SELECT 1
                       FROM app.review_event m
                      WHERE m.document_id = v.document_id AND m.created_at > cc.content_read_at)) THEN 'content_disagrees'::text
                    WHEN pc.disagrees IS NOT NULL AND NOT (EXISTS ( SELECT 1
                       FROM app.review_event m
                      WHERE m.document_id = v.document_id AND m.created_at > pc.flagged_at)) THEN 'period_disagrees'::text
                    WHEN NOT v.reviewed AND NOT COALESCE(v.requires_execution, false) AND COALESCE(d.status_confirmed, d.status_auto) IS NULL THEN 'status_unknown'::text
                    ELSE NULL::text
                END AS queue_reason
           FROM app.v_find v
             LEFT JOIN cat.document d ON d.document_id = v.document_id
             LEFT JOIN app.v_subject_candidates sc ON sc.document_id = v.document_id
             LEFT JOIN cat.doc_content_check cc ON cc.document_id = v.document_id AND cc.content_disagrees IS NOT NULL
             LEFT JOIN ops.period_check pc ON pc.document_id = v.document_id AND pc.disagrees IS NOT NULL
          WHERE NOT v.reviewed OR sc.document_id IS NOT NULL OR cc.document_id IS NOT NULL OR pc.document_id IS NOT NULL) q
     LEFT JOIN cat.document_location dl ON dl.document_id = q.document_id
     LEFT JOIN cat.file fo ON fo.file_id = q.file_id
  WHERE q.queue_reason IS NOT NULL;
GRANT SELECT ON app.v_review_queue TO catalog_app;

CREATE OR REPLACE VIEW app.v_review_counts WITH (security_barrier = true) AS
 SELECT ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason = 'stage_unknown'::text) AS stage_unknown,
    ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason = 'low_confidence_executed'::text) AS low_confidence_executed,
    ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason = 'no_kind'::text) AS no_kind,
    ( SELECT count(*)::integer FROM app.v_review_queue) AS open_total,
    ( SELECT count(*)::integer FROM app.review_event r JOIN app.v_find v USING (file_id)
       WHERE r.created_at >= date_trunc('day'::text, now()) AND r.status = ANY (ARRAY['confirmed'::text, 'wrong'::text])) AS reviewed_today,
    ( SELECT count(DISTINCT r.file_id)::integer FROM app.review_event r JOIN app.v_find v USING (file_id)
       WHERE r.status = ANY (ARRAY['confirmed'::text, 'wrong'::text])) AS reviewed_total,
    ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason = 'status_unknown'::text) AS status_unknown,
    ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason = 'match_subject'::text) AS match_subject,
    ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason = 'content_disagrees'::text) AS content_disagrees,
    ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason <> ALL (ARRAY['no_kind'::text, 'status_unknown'::text])) AS review_total,
    ( SELECT count(*)::integer FROM app.v_review_queue WHERE queue_reason = 'period_disagrees'::text) AS period_disagrees;
GRANT SELECT ON app.v_review_counts TO catalog_app;
COMMIT;
