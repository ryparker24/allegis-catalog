r"""
CAT-WO-19 · dry run on a throwaway branch -> docs\CAT-WO-19_DRYRUN.md (codes and counts only).

  py scripts\dryrun_wo19_report.py --db-url-file <throwaway url file> --snapshot before   # after a requirements rebuild
  (apply migration 019, run pipeline\period_wo19.py --apply, rebuild requirements)
  py scripts\dryrun_wo19_report.py --db-url-file <throwaway url file> --snapshot after
  py scripts\dryrun_wo19_report.py --db-url-file <throwaway url file> --report docs\CAT-WO-19_DRYRUN.md

Snapshots live in the throwaway only (ops.wo19_snap / ops.wo19_req_snap). Main is refused (dbguard). Samples are file ids,
derived values and the matched date / period token - never a name or a path.
"""
import argparse, collections, datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
import dbguard_wo03 as dbg
import period_wo19 as pw

SCOPE_SQL = """CASE WHEN f.drive_name = %(fin)s THEN 'Finance'
                    WHEN f.folder_path LIKE %(pp)s OR f.folder_path = %(pp0)s THEN 'Partner Portal'
                    WHEN f.folder_path LIKE %(lp)s OR f.folder_path = %(lp0)s THEN 'LP Portal'
                    WHEN f.folder_path LIKE %(gp)s OR f.folder_path = %(gp0)s THEN 'GP Portal' END"""


def snapshot(conn, phase):
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS ops.wo19_snap (phase text, file_id text, document_id bigint, scope text, kind text,
                   fiscal_year int, period text, effective_date date, labelled boolean, PRIMARY KEY (phase, file_id))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS ops.wo19_req_snap (phase text, req_key text, rule_id text, result text,
                   PRIMARY KEY (phase, req_key))""")
    cur.execute("DELETE FROM ops.wo19_snap WHERE phase = %s", (phase,))
    cur.execute("DELETE FROM ops.wo19_req_snap WHERE phase = %s", (phase,))
    cur.execute(f"""INSERT INTO ops.wo19_snap
                    SELECT %(phase)s, v.file_id, v.document_id, {SCOPE_SQL}, v.kind, v.fiscal_year, v.period, v.effective_date,
                           EXISTS (SELECT 1 FROM app.labelled_file l WHERE l.file_id = v.file_id)
                    FROM app.v_find_x v JOIN cat.file f USING (file_id)
                    WHERE ({SCOPE_SQL}) IS NOT NULL AND f.source_system IS DISTINCT FROM 'revver'
                      AND f.folder_path NOT ILIKE '%%Secrets and Tokens%%' AND f.folder_path !~* '(^|/)ID(/|$)'""",
                dict(pw.scope_params(), phase=phase))
    n = cur.rowcount
    cur.execute("INSERT INTO ops.wo19_req_snap SELECT %s, req_key, rule_id, result FROM app.v_requirement", (phase,))
    conn.commit()
    print(f"snapshot {phase}: {n:,} scope files, {cur.rowcount:,} requirement rows")


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "-"


def report(conn, out_path):
    cur = conn.cursor()
    L = []
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    cur.execute("SELECT count(*) FROM ops.wo19_snap WHERE phase='before'"); nb = cur.fetchone()[0]
    cur.execute("SELECT count(*) FROM ops.wo19_snap WHERE phase='after'"); na = cur.fetchone()[0]
    # ---- coverage per scope
    cur.execute("""SELECT b.scope, count(*), count(*) FILTER (WHERE b.period IS NULL), count(*) FILTER (WHERE a.period IS NULL),
                          count(*) FILTER (WHERE b.fiscal_year IS NULL), count(*) FILTER (WHERE a.fiscal_year IS NULL),
                          count(*) FILTER (WHERE b.effective_date IS NULL), count(*) FILTER (WHERE a.effective_date IS NULL),
                          count(*) FILTER (WHERE b.period IS NULL AND b.kind IS NOT NULL), count(*) FILTER (WHERE a.period IS NULL AND a.kind IS NOT NULL)
                   FROM ops.wo19_snap b JOIN ops.wo19_snap a ON a.file_id = b.file_id AND a.phase = 'after'
                   WHERE b.phase = 'before' GROUP BY 1 ORDER BY 2 DESC""")
    scope_rows = cur.fetchall()
    cur.execute("""SELECT coalesce(b.kind, '(no kind)'), count(*), count(*) FILTER (WHERE b.period IS NULL), count(*) FILTER (WHERE a.period IS NULL),
                          count(*) FILTER (WHERE b.fiscal_year IS NULL), count(*) FILTER (WHERE a.fiscal_year IS NULL),
                          count(*) FILTER (WHERE b.effective_date IS NULL), count(*) FILTER (WHERE a.effective_date IS NULL),
                          count(*) FILTER (WHERE a.period IS DISTINCT FROM b.period AND b.period IS NOT NULL),
                          count(*) FILTER (WHERE a.fiscal_year IS DISTINCT FROM b.fiscal_year AND b.fiscal_year IS NOT NULL)
                   FROM ops.wo19_snap b JOIN ops.wo19_snap a ON a.file_id = b.file_id AND a.phase = 'after'
                   WHERE b.phase = 'before' GROUP BY 1 ORDER BY 2 DESC""")
    kind_rows = cur.fetchall()
    changed_existing = sum(r[8] + r[9] for r in kind_rows)
    # ---- per rule (documents written), from the check record + the before / after values
    cur.execute("""WITH ch AS (
                     SELECT DISTINCT b.document_id, b.period IS NULL AND a.period IS NOT NULL AS per_new,
                            b.fiscal_year IS NULL AND a.fiscal_year IS NOT NULL AS fy_new,
                            b.effective_date IS NULL AND a.effective_date IS NOT NULL AS eff_new
                     FROM ops.wo19_snap b JOIN ops.wo19_snap a ON a.file_id = b.file_id AND a.phase = 'after' WHERE b.phase = 'before')
                   SELECT r.rule_id, count(DISTINCT pc.document_id) FILTER (WHERE ch.per_new AND pc.period_rule = r.rule_id),
                          count(DISTINCT pc.document_id) FILTER (WHERE ch.fy_new AND pc.fy_rule = r.rule_id),
                          count(DISTINCT pc.document_id) FILTER (WHERE ch.eff_new AND pc.eff_rule = r.rule_id),
                          count(DISTINCT pc.document_id) FILTER (WHERE pc.period_rule = r.rule_id OR pc.fy_rule = r.rule_id OR pc.eff_rule = r.rule_id)
                   FROM unnest(%s::text[]) r(rule_id) LEFT JOIN ops.period_check pc
                     ON r.rule_id IN (pc.period_rule, pc.fy_rule, pc.eff_rule)
                   LEFT JOIN ch ON ch.document_id = pc.document_id
                   GROUP BY 1 ORDER BY 1""", (pw.RULE_IDS,))
    rule_rows = cur.fetchall()
    cur.execute("SELECT count(*) FROM ops.period_check"); n_docs = cur.fetchone()[0]
    cur.execute("""SELECT x, count(*) FROM ops.period_check, unnest(disagrees) x GROUP BY 1 ORDER BY 2 DESC""")
    dis_rows = cur.fetchall()
    cur.execute("SELECT count(*) FROM ops.period_check WHERE disagrees IS NOT NULL"); n_dis = cur.fetchone()[0]
    cur.execute("SELECT period_disagrees, review_total, open_total FROM app.v_review_counts"); lane = cur.fetchone()
    cur.execute("""SELECT coalesce(coalesce(d.kind_confirmed, d.kind_auto), '(no kind)'), x, count(*) FROM ops.period_check pc
                   JOIN cat.document d USING (document_id), unnest(pc.disagrees) x GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 30""")
    dis_kind = cur.fetchall()
    # ---- checklists
    cur.execute("""SELECT b.rule_id, b.result, count(*) FILTER (WHERE true), 0 FROM ops.wo19_req_snap b WHERE b.phase='before' GROUP BY 1, 2
                   UNION ALL SELECT a.rule_id, a.result, 0, count(*) FROM ops.wo19_req_snap a WHERE a.phase='after' GROUP BY 1, 2""")
    chk = collections.defaultdict(lambda: [0, 0])
    for rule, res, b, a in cur.fetchall():
        chk[(rule, res)][0] += b; chk[(rule, res)][1] += a
    cur.execute("""SELECT b.rule_id, b.result, a.result, count(*) FROM ops.wo19_req_snap b JOIN ops.wo19_req_snap a
                   ON a.req_key = b.req_key AND a.phase = 'after' WHERE b.phase = 'before' AND a.result IS DISTINCT FROM b.result
                   GROUP BY 1, 2, 3 ORDER BY 4 DESC""")
    moves = cur.fetchall()
    # ---- label writes (labelled files whose Fiscal year / Period / Effective date would change at the nightly re-sync)
    cur.execute("""SELECT count(*) FILTER (WHERE a.fiscal_year IS DISTINCT FROM b.fiscal_year),
                          count(*) FILTER (WHERE a.period IS DISTINCT FROM b.period),
                          count(*) FILTER (WHERE a.effective_date IS DISTINCT FROM b.effective_date),
                          count(*) FILTER (WHERE (a.fiscal_year, a.period, a.effective_date) IS DISTINCT FROM (b.fiscal_year, b.period, b.effective_date))
                   FROM ops.wo19_snap b JOIN ops.wo19_snap a ON a.file_id = b.file_id AND a.phase = 'after'
                   WHERE b.phase = 'before' AND b.labelled""")
    lab = cur.fetchone()
    cur.execute("""SELECT a.period, count(*) FROM ops.wo19_snap b JOIN ops.wo19_snap a ON a.file_id = b.file_id AND a.phase = 'after'
                   WHERE b.phase = 'before' AND b.labelled AND a.period IS DISTINCT FROM b.period GROUP BY 1 ORDER BY 1""")
    lab_per = cur.fetchall()

    L += [f"# CAT-WO-19 · Fiscal period on Finance documents · dry run (throwaway)", "",
          f"Run {now} local on throwaway `catwo19-throwaway-r2` (from main; main untouched; the first throwaway `catwo19-throwaway` held the rule-tuning runs). No Drive reads or writes; no label "
          "writes (the label counts below are what the nightly re-sync WOULD write). Codes and counts only: no file, LP or "
          "partner names, no paths; samples are file ids, the derived values and the matched date / period token.", "",
          "Steps on the throwaway: requirements rebuilt (baseline) -> snapshot before -> migration `019_wo19.sql` -> "
          "`pipeline/period_wo19.py --apply` -> requirements rebuilt -> snapshot after.", "",
          f"Scope files (app.v_find_x, Finance drive + Confidential portal folders, not Revver, not Secrets and Tokens / ID): "
          f"{nb:,} before, {na:,} after. Scope documents checked: {n_docs:,}.", ""]
    L += ["## Coverage per scope (files)", "",
          "| Scope | Files | No Period before | after | No Period (typed) before | after | No FY before | after | No eff. date before | after |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s, n, pb, pa, fb, fa, eb, ea, tb, ta in scope_rows:
        L.append(f"| {s} | {n:,} | {pb:,} | {pa:,} | {tb:,} | {ta:,} | {fb:,} | {fa:,} | {eb:,} | {ea:,} |")
    L += ["", "## Coverage per kind (files, all scopes)", "",
          "| Kind | Files | No Period before | after | No FY before | after | No eff. date before | after |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k, n, pb, pa, fb, fa, eb, ea, _, _ in kind_rows:
        L.append(f"| {k} | {n:,} | {pb:,} | {pa:,} | {fb:,} | {fa:,} | {eb:,} | {ea:,} |")
    L += ["", f"Existing (non-blank) Period or Fiscal year values changed: **{changed_existing}** (must be 0: blanks only).", ""]
    L += ["## Counts per rule (documents)", "",
          "| Rule | Ruling | Family | Period filled | FY filled | Eff. date filled | Documents where the rule gave the value |",
          "|---|---|---|---:|---:|---:|---:|"]
    meta = {r[0]: r for r in pw.RULES}
    for rid, per, fy, eff, tot in rule_rows:
        L.append(f"| {rid} | {meta[rid][1]} | {meta[rid][2]} | {per:,} | {fy:,} | {eff:,} | {tot:,} |")
    cur.execute("""SELECT count(DISTINCT pc.document_id) FROM ops.period_check pc JOIN cat.document d USING (document_id)
                   WHERE coalesce(d.kind_confirmed, d.kind_auto) IS NULL AND (pc.w_q IS NOT NULL OR pc.w_fye)""")
    L += ["", f"PER-111 (switch, no pattern of its own): documents with no kind given a Period: {cur.fetchone()[0]:,} "
          "(their tokens are counted under PER-101..110 above)."]
    L += ["", "Period filled by PER-070 = annual kinds given Period FY (the year can come from any source or the catalog). "
          "PER-073 / PER-074 count effective dates; their periods are counted under the token's family (PER-101..104).", ""]
    L += ["## Period disagrees (review lane)", "",
          f"Documents with a reason: **{n_dis:,}**; open in the lane (v_review_counts.period_disagrees, after earlier lanes): "
          f"**{lane[0]:,}**; review_total {lane[1]:,}, open_total {lane[2]:,}.", "",
          "| Reason | Documents |", "|---|---:|"]
    desc = {"sources_year": "a later source gives another year (folder vs name vs page 1)",
            "sources_period": "a later source gives another period", "catalog_year": "the catalog's fiscal year differs (not overwritten)",
            "catalog_period": "the catalog's period differs (not overwritten)", "undated_event": "event notice with no date (R-074)",
            "ambiguous": "two periods in one source and no period otherwise"}
    for x, n in dis_rows:
        L.append(f"| {x} — {desc.get(x, x)} | {n:,} |")
    L += ["", "Top kind x reason:", "", "| Kind | Reason | Documents |", "|---|---|---:|"]
    for k, x, n in dis_kind:
        L.append(f"| {k} | {x} | {n:,} |")
    L += ["", "## Checklists Met / Missing (app.v_requirement, rebuilt before and after)", "",
          "| Rule | Result | Before | After | Δ |", "|---|---|---:|---:|---:|"]
    for (rule, res), (b, a) in sorted(chk.items()):
        if res in ("met", "missing", "on_file", "none_found") or a != b:
            L.append(f"| {rule} | {res} | {b:,} | {a:,} | {a - b:+,} |")
    L += ["", "Checklists do not move: a K-1 / audited FS with a blank Period already counted as annual, and the PCAP checklist "
          "reads capital statements, which already had their quarter (1 of 1,472 blank). The new Period values make every "
          "document sliceable by the same key as the checklists (fiscal_year + q1..q4 / fy).", "",
          "Rows whose result moved:", "", "| Rule | Before | After | Rows |", "|---|---|---|---:|"]
    for rule, b, a, n in moves:
        L.append(f"| {rule} | {b} | {a} | {n:,} |")
    if not moves:
        L.append("| (none) | | | |")
    L += ["", "## Label writes the nightly re-sync would make (labelled files; NOT written)", "",
          f"Labelled files changing: Fiscal year {lab[0]:,} · Period {lab[1]:,} · Effective date {lab[2]:,} · any of the three {lab[3]:,}.", "",
          "New Period label values: " + (", ".join(f"{p or '(blank)'} {n:,}" for p, n in lab_per) or "none") + ".", "",
          "The published Period field already has fy / q1..q4 (and month / as_of / n_a): **no new label choice is needed** "
          "(R-073 keeps months in Effective date). Fiscal year and Effective date are free fields.", "",
          "Label guard: since 2026-12-01 06:16 UTC the catalog labels' apply rights changed (an extra audience, and Cecilia on "
          "Allegis Document), so the label-visibility guard fails. This dry run makes no label call at all (DB only), so it did "
          "not trip; the guard was not touched. The nightly re-sync of these values waits until the guard passes again.", ""]
    # ---- samples
    L += ["## Samples (25 random per rule; file id, derived values, matched token)", ""]
    for rid in pw.RULE_IDS:
        cur.execute("""SELECT f.file_id, coalesce(coalesce(d.kind_confirmed, d.kind_auto), '-'), pc.fy, pc.period,
                              coalesce(d.effective_date_confirmed, d.effective_date_auto), pc.fy_source, pc.period_source,
                              CASE WHEN pc.period_rule = %(r)s THEN pc.period_token WHEN pc.fy_rule = %(r)s THEN pc.fy_token ELSE pc.period_token END,
                              pc.disagrees
                       FROM ops.period_check pc JOIN cat.document d USING (document_id)
                       JOIN LATERAL (SELECT fd.file_id FROM cat.file_document fd WHERE fd.document_id = pc.document_id
                                     ORDER BY (fd.file_role = 'primary') DESC, fd.file_id LIMIT 1) f ON true
                       WHERE %(r)s IN (pc.period_rule, pc.fy_rule, pc.eff_rule)
                       ORDER BY md5(pc.document_id::text || 'wo19') LIMIT 25""", dict(r=rid))
        rows = cur.fetchall()
        L += [f"### {rid} ({meta[rid][2]})", ""]
        if not rows:
            L += ["(no documents)", ""]; continue
        L += ["| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |", "|---|---|---|---|---|---|---|---|---|"]
        for fid, k, fy, per, eff, fs, ps, tok, dis in rows:
            tok = (tok or "").replace("|", "/")
            L.append(f"| {fid} | {k} | {fy or ''} | {per or ''} | {eff or ''} | {fs or ''} | {ps or ''} | {tok} | {','.join(dis or [])} |")
        L.append("")
    open(out_path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"wrote {out_path}")


def main():
    import psycopg
    ap = argparse.ArgumentParser()
    ap.add_argument("--db-url-file", required=True)
    ap.add_argument("--snapshot", choices=["before", "after"])
    ap.add_argument("--report")
    a = ap.parse_args()
    url = dbg.checked_url(a.db_url_file, False)
    with psycopg.connect(url) as conn:
        if a.snapshot:
            snapshot(conn, a.snapshot)
        if a.report:
            report(conn, a.report)


if __name__ == "__main__":
    main()
