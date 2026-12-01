# CAT-WO-19 · Fiscal period on Finance documents (broad sweep 1) · handoff

**Status:** RELEASED on main 2026-12-01 ~19:35 UTC - **labels PENDING** (the label-visibility guard has failed since the catalog
labels' apply rights changed on 2026-12-01 06:16 UTC; the nightly re-sync writes them once it passes). Ryan: "release CAT-WO-19"
(2026-12-01 19:29 UTC), build with PER-110 stored inactive and legal agreements out by design.

## What it does
- `pipeline/period_wo19.py` runs after every derive (hook at the end of `apply_derive_wo02.run`): Fiscal year / Period (FY, Q1-Q4) /
  Effective date / period end / tax year for documents in LIMITED - Finance and the Confidential Partner / LP / GP Portal folders.
  Blanks only; a person's value is never touched; its own earlier writes are tracked in `ops.period_check` and cleared when a vetoed
  rule no longer gives them.
- Rulings R-069..R-074 (final): rules PER-070 / 073 / 074 and PER-101..109 + PER-111 active; **PER-110 inactive** (dates on
  non-monthly, non-event documents). Out by design (no Period): LPA + amendments, operating agreements (+ amendments), side letters,
  subscription docs, PPMs, NDAs, W-9/W-8, policies, templates, formation filings, vendor contracts, **legal agreements**.
- Review lane **Period disagrees** (app.v_review_queue / v_review_counts, migration 019). Checklists: Period filter (FY / Q1-Q4, Find's
  codes) and a fiscal-year range. Find unchanged (it already had a Period facet).
- A veto later = a new version of the rule row with active = false; the next nightly clears that rule's values.

## Release steps
1. CAT-WO-18 not released and not mid-release (app-only; it rebases onto this). Restore point **`pre-catwo19` = `br-icy-frost-bd0hjcdi`**.
2. Nightly disabled; `cat-wo-19` rebased on main `786234e`, tests pass (pipeline 44/44, vitest, tsc); fast-forward pushed to main
   `786234e..52eccfe`.
3. Migration `019_wo19.sql`; `period_wo19.py --release --apply`; requirements rebuilt.
4. `app-main` moved to `52eccfe` (the nightly runs this pass from there). Worker deployed: version **`03dd35ca-081a-4133-94aa-ec414a2921ae`**;
   unauthenticated `/`, `/checklists`, `/review` -> 302 to sign-in.
5. Nightly re-enabled (next run 2026-12-01 22:00 local).

## Results on main (identical to the dry run on catwo19-throwaway-r2)
| Scope | Files | No Period | No Period (typed) | No FY | No eff. date |
|---|---:|---:|---:|---:|---:|
| Finance | 46,966 | 35,080 -> **11,568** | 26,834 -> 4,757 | 4,069 -> 3,373 | 46,859 -> 41,198 |
| Partner Portal | 1,661 | 1,192 -> **99** | 1,168 -> 78 | 37 -> 37 | 1,632 -> 912 |
| LP Portal | 276 | 12 -> 11 | 1 -> 0 | 11 -> 11 | 276 -> 276 |

- Writes: Period 21,808 documents, FY 657, effective date 6,099, period end 31,240, tax year 10,867; Period disagrees 543 documents.
- Review: lane **584** files; review_total 2,472 -> **3,056**; open_total 24,054 -> 24,273.
- Checklists (app.v_requirement) unchanged: K1-SET Met 257 / Missing 108, PCAP-Q 377 / 181, LP-SUB 72 / 142, AUDITED-FS Met 32.
- Labels: ~24,705 labelled files' Period / Effective date / Fiscal year to write at the nightly re-sync once the guard passes.

**CATWO19 RELEASED (labels pending)**

## Open
- Label writes wait on the label-visibility guard (not bypassed, not edited).
- Keep `pre-catwo19`, `catwo19-throwaway` (br-late-lake-bdi66vwj) and `catwo19-throwaway-r2` (br-broad-smoke-bdh2rby1) until Ryan says.
- Remote branch `cat-wo-19` still holds the pre-rebase commits (main has the rebased ones); delete or reset it with Ryan's OK.
