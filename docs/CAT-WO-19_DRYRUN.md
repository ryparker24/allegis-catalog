# CAT-WO-19 · Fiscal period on Finance documents · dry run (throwaway)

Run 2026-11-30 23:38 local on throwaway `catwo19-throwaway-r2` (from main; main untouched; the first throwaway `catwo19-throwaway` held the rule-tuning runs). No Drive reads or writes; no label writes (the label counts below are what the nightly re-sync WOULD write). Codes and counts only: no file, LP or partner names, no paths; samples are file ids, the derived values and the matched date / period token.

Steps on the throwaway: requirements rebuilt (baseline) -> snapshot before -> migration `019_wo19.sql` -> `pipeline/period_wo19.py --apply` -> requirements rebuilt -> snapshot after.

Scope files (app.v_find_x, Finance drive + Confidential portal folders, not Revver, not Secrets and Tokens / ID): 48,903 before, 48,903 after. Scope documents checked: 40,704.

## Summary and findings (re-run 2026-12-01: PER-110 stored inactive, legal agreements out by design)

Change from the first dry run (coordinator, pending Ryan): **PER-110** (a date on a non-monthly, non-event document -> quarter) is
stored **inactive** (not deleted), and **legal_agreement** (amendments carry the same kind) joined the out-by-design list (Fiscal year
only, no Period). PER-111 and everything else unchanged. The re-run cleared this pass's own earlier writes that no longer hold
(quarter 1,418, FY 205, period end 1,413, FY flag 4), which also exercised the veto path. Two runs in a row give the same result.

- **Period coverage, Finance:** files with no Period 35,080 -> **11,568** (typed: 26,834 -> **4,757**); no Fiscal year 4,069 -> 3,373;
  no Effective date 46,859 -> 41,198. **Partner Portal:** no Period 1,192 -> **99**. **LP Portal:** 12 -> 11. No GP Portal folder holds
  catalog files today.
- **Blanks only:** 0 existing Period / Fiscal year values changed; no person-set value touched; nothing written to Drive.
- **Biggest gaps closed (files, no Period before -> after):** K-1 10,909 -> 35 · bank statements 5,037 -> 32 · tax returns 2,150 -> 4 ·
  tax forms 1,664 -> 94 · capital call notices 1,075 -> 116 · invoices 1,519 -> 501 · workpapers 1,052 -> 495 · PBC requests 471 -> 0 ·
  fund analysis 195 -> 119 · no kind 8,281 -> 6,843 · legal agreements 523 -> 523 (out by design).
- **Per rule (documents, Period filled; 21,808 in all):** PER-070 annual 12,767 · PER-102 year-month 6,014 · PER-104 dates on monthly /
  event docs 1,676 · PER-103 period-end dates 960 · PER-105 FY / TY markers 348 · PER-101 quarters 28 · PER-106 year end 11 ·
  PER-110 0 (inactive). Effective dates: PER-073 5,254 · PER-074 845. Tax year 10,867. Fiscal year 657. No-kind documents given a
  Period (PER-111): 1,351.
- **Period disagrees:** 543 documents with a reason; **584 files open in the lane** (the lane counts files, the reasons count
  documents). Review headline (review_total) 2,472 on main -> 3,056. Reasons: catalog year 199 · catalog period 142 · undated notice 134 ·
  sources period 53 · sources year 38 · ambiguous 33.
- **Checklists:** Met / Missing unchanged on every rule. The Checklists screen gains a Period filter (FY / Q1-Q4, Find's codes) and a
  fiscal-year range; Find's Filters panel is not touched (it already has Period; no overlap with CAT-WO-18).
- **Labels:** no Label manager step needed (Period already has FY / Q1-Q4). At the nightly re-sync **24,705** labelled files would change
  (Period 24,606, Effective date 6,381, Fiscal year 696). The label-visibility guard currently fails (apply rights changed 2026-12-01
  06:16 UTC); this dry run made no label call and did not touch the guard. Those writes wait for it.
- Side effect of PER-110 off: a dated name on an out-by-design or general document no longer gives its Fiscal year either (FY filled
  657 vs 856 before); the year folder rules still give most of them a year.

### Still open for Ryan

- **PER-110** stays inactive unless Ryan turns it on (1,426 documents would get a quarter from a document date).
- **PER-111** (no-kind documents get a Period, 1,351) is active; a veto leaves them with the fiscal year only.
- **PER-073** also puts month-end Effective dates on the brokerage statements in Finance (kind bank_stmt).

## Coverage per scope (files)

| Scope | Files | No Period before | after | No Period (typed) before | after | No FY before | after | No eff. date before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Finance | 46,966 | 35,080 | 11,568 | 26,834 | 4,757 | 4,069 | 3,373 | 46,859 | 41,198 |
| Partner Portal | 1,661 | 1,192 | 99 | 1,168 | 78 | 37 | 37 | 1,632 | 912 |
| LP Portal | 276 | 12 | 11 | 1 | 0 | 11 | 11 | 276 | 276 |

## Coverage per kind (files, all scopes)

| Kind | Files | No Period before | after | No FY before | after | No eff. date before | after |
|---|---:|---:|---:|---:|---:|---:|---:|
| (no kind) | 12,511 | 8,281 | 6,843 | 1,728 | 1,520 | 12,511 | 12,511 |
| k1 | 11,198 | 10,909 | 35 | 35 | 35 | 11,169 | 11,169 |
| bank_stmt | 5,043 | 5,037 | 32 | 70 | 12 | 5,043 | 36 |
| financial_statements | 2,855 | 528 | 450 | 6 | 5 | 2,851 | 2,851 |
| tax_return | 2,177 | 2,150 | 4 | 4 | 4 | 2,151 | 2,151 |
| tax_form | 1,671 | 1,664 | 94 | 94 | 94 | 1,664 | 1,664 |
| invoice | 1,577 | 1,519 | 501 | 462 | 126 | 1,577 | 1,202 |
| correspondence | 1,523 | 903 | 783 | 392 | 365 | 1,523 | 1,523 |
| capital_statement | 1,472 | 1 | 1 | 0 | 0 | 1,472 | 1,472 |
| quarterly_report | 1,349 | 94 | 90 | 0 | 0 | 1,349 | 1,349 |
| workpaper | 1,142 | 1,052 | 495 | 26 | 26 | 1,142 | 1,142 |
| capital_call_notice | 1,111 | 1,075 | 116 | 47 | 39 | 1,111 | 207 |
| fund_analysis | 783 | 195 | 119 | 27 | 9 | 783 | 783 |
| legal_agreement | 562 | 523 | 523 | 242 | 231 | 562 | 562 |
| valuation_memo | 553 | 33 | 3 | 0 | 0 | 553 | 553 |
| pbc_request | 471 | 471 | 0 | 0 | 0 | 471 | 471 |
| audited_financial_statements | 410 | 0 | 0 | 0 | 0 | 360 | 360 |
| subscription_agreement | 348 | 348 | 348 | 313 | 306 | 348 | 348 |
| cap_table | 276 | 6 | 4 | 0 | 0 | 276 | 276 |
| journal_import | 237 | 104 | 57 | 4 | 4 | 237 | 237 |
| formation_filing | 222 | 120 | 120 | 92 | 92 | 222 | 222 |
| w9_w8 | 212 | 212 | 212 | 106 | 103 | 208 | 208 |
| lpa | 156 | 148 | 148 | 90 | 88 | 140 | 140 |
| gp_note | 149 | 143 | 102 | 83 | 83 | 149 | 149 |
| receipt | 123 | 120 | 12 | 13 | 6 | 123 | 46 |
| operating_agreement | 100 | 100 | 100 | 71 | 68 | 100 | 100 |
| lpa_amendment | 88 | 88 | 88 | 35 | 35 | 88 | 88 |
| distribution_notice | 72 | 72 | 20 | 2 | 0 | 72 | 55 |
| side_letter | 70 | 70 | 70 | 57 | 57 | 70 | 70 |
| template | 57 | 52 | 52 | 27 | 26 | 57 | 57 |
| vendor_contract | 51 | 51 | 51 | 18 | 18 | 51 | 51 |
| board_materials | 45 | 13 | 13 | 2 | 2 | 45 | 45 |
| safe_or_note | 39 | 3 | 1 | 1 | 1 | 39 | 39 |
| purchase_agreement | 32 | 16 | 16 | 8 | 8 | 32 | 32 |
| regulatory_filing | 32 | 32 | 30 | 4 | 4 | 32 | 32 |
| ppm | 30 | 30 | 30 | 15 | 15 | 30 | 30 |
| operating_agreement_amendment | 30 | 30 | 30 | 14 | 11 | 30 | 30 |
| wire_confirmation | 27 | 27 | 23 | 9 | 8 | 27 | 26 |
| policy | 22 | 22 | 22 | 4 | 4 | 22 | 22 |
| 409a | 13 | 0 | 0 | 0 | 0 | 13 | 13 |
| board_consent | 13 | 5 | 5 | 2 | 2 | 13 | 13 |
| escrow_notice | 13 | 7 | 7 | 0 | 0 | 13 | 13 |
| ddq | 8 | 8 | 6 | 5 | 5 | 8 | 8 |
| nda | 8 | 8 | 8 | 8 | 8 | 8 | 8 |
| merger_agreement | 7 | 6 | 6 | 0 | 0 | 7 | 7 |
| loc_agreement | 7 | 6 | 6 | 1 | 1 | 7 | 7 |
| minutes | 6 | 2 | 2 | 0 | 0 | 6 | 6 |
| investment_memo | 2 | 0 | 0 | 0 | 0 | 2 | 2 |

Existing (non-blank) Period or Fiscal year values changed: **0** (must be 0: blanks only).

## Counts per rule (documents)

| Rule | Ruling | Family | Period filled | FY filled | Eff. date filled | Documents where the rule gave the value |
|---|---|---|---:|---:|---:|---:|
| PER-070 | R-070 | annual | 12,767 | 0 | 0 | 13,138 |
| PER-073 | R-073 | monthly | 0 | 0 | 5,254 | 5,254 |
| PER-074 | R-074 | event | 0 | 0 | 845 | 845 |
| PER-101 | R-072 | quarter | 28 | 41 | 0 | 7,154 |
| PER-102 | R-072 | year_month | 6,014 | 386 | 0 | 6,708 |
| PER-103 | R-072 | period_end_date | 960 | 53 | 0 | 1,308 |
| PER-104 | R-072 | other_date | 1,676 | 173 | 0 | 1,687 |
| PER-105 | R-072 | fy_marker | 348 | 2 | 0 | 1,018 |
| PER-106 | R-072 | year_end | 11 | 0 | 0 | 20 |
| PER-107 | R-072 | year_folder | 0 | 0 | 0 | 22,697 |
| PER-108 | R-071 | page1 | 0 | 0 | 0 | 5 |
| PER-109 | R-071 | effective_date | 0 | 2 | 0 | 7 |
| PER-110 | R-072 | other_date_general | 0 | 0 | 0 | 0 |
| PER-111 | R-072 | no_kind_period | 0 | 0 | 0 | 0 |

PER-111 (switch, no pattern of its own): documents with no kind given a Period: 1,351 (their tokens are counted under PER-101..110 above).

Period filled by PER-070 = annual kinds given Period FY (the year can come from any source or the catalog). PER-073 / PER-074 count effective dates; their periods are counted under the token's family (PER-101..104).

## Period disagrees (review lane)

Documents with a reason: **543**; open in the lane (v_review_counts.period_disagrees, after earlier lanes): **584**; review_total 3,056, open_total 24,273.

| Reason | Documents |
|---|---:|
| catalog_year — the catalog's fiscal year differs (not overwritten) | 199 |
| catalog_period — the catalog's period differs (not overwritten) | 142 |
| undated_event — event notice with no date (R-074) | 134 |
| sources_period — a later source gives another period | 53 |
| sources_year — a later source gives another year (folder vs name vs page 1) | 38 |
| ambiguous — two periods in one source and no period otherwise | 33 |

Top kind x reason:

| Kind | Reason | Documents |
|---|---|---:|
| capital_call_notice | undated_event | 91 |
| (no kind) | catalog_year | 83 |
| (no kind) | catalog_period | 42 |
| financial_statements | catalog_period | 40 |
| invoice | sources_period | 39 |
| capital_statement | catalog_year | 28 |
| capital_call_notice | ambiguous | 24 |
| financial_statements | catalog_year | 21 |
| cap_table | catalog_year | 19 |
| wire_confirmation | undated_event | 18 |
| distribution_notice | undated_event | 18 |
| invoice | catalog_period | 18 |
| fund_analysis | catalog_period | 15 |
| regulatory_filing | catalog_year | 14 |
| invoice | sources_year | 11 |
| k1 | sources_year | 11 |
| invoice | catalog_year | 8 |
| tax_form | sources_year | 8 |
| cap_table | catalog_period | 8 |
| escrow_notice | undated_event | 7 |
| quarterly_report | catalog_period | 7 |
| lpa | catalog_year | 6 |
| quarterly_report | catalog_year | 5 |
| formation_filing | catalog_year | 5 |
| fund_analysis | catalog_year | 4 |
| correspondence | catalog_period | 4 |
| (no kind) | sources_year | 4 |
| receipt | sources_period | 4 |
| (no kind) | sources_period | 4 |
| correspondence | sources_period | 4 |

## Checklists Met / Missing (app.v_requirement, rebuilt before and after)

| Rule | Result | Before | After | Δ |
|---|---|---:|---:|---:|
| AUDITED-FS | met | 32 | 32 | +0 |
| AUDITED-FS | on_file | 2 | 2 | +0 |
| GP-COMMIT | missing | 14 | 14 | +0 |
| K1-SET | met | 257 | 257 | +0 |
| K1-SET | missing | 108 | 108 | +0 |
| K1-SET | on_file | 48 | 48 | +0 |
| LP-SIDE | met | 5 | 5 | +0 |
| LP-SIDE | none_found | 259 | 259 | +0 |
| LP-SIDE | on_file | 14 | 14 | +0 |
| LP-SUB | met | 72 | 72 | +0 |
| LP-SUB | missing | 142 | 142 | +0 |
| LP-SUB | on_file | 64 | 64 | +0 |
| PCAP-Q | met | 377 | 377 | +0 |
| PCAP-Q | missing | 181 | 181 | +0 |
| PCAP-Q | on_file | 23 | 23 | +0 |

Checklists do not move: a K-1 / audited FS with a blank Period already counted as annual, and the PCAP checklist reads capital statements, which already had their quarter (1 of 1,472 blank). The new Period values make every document sliceable by the same key as the checklists (fiscal_year + q1..q4 / fy).

Rows whose result moved:

| Rule | Before | After | Rows |
|---|---|---|---:|
| (none) | | | |

## Label writes the nightly re-sync would make (labelled files; NOT written)

Labelled files changing: Fiscal year 696 · Period 24,606 · Effective date 6,381 · any of the three 24,705.

New Period label values: fy 15,781, q1 2,132, q2 2,387, q3 2,210, q4 2,096.

The published Period field already has fy / q1..q4 (and month / as_of / n_a): **no new label choice is needed** (R-073 keeps months in Effective date). Fiscal year and Effective date are free fields.

Label guard: since 2026-12-01 06:16 UTC the catalog labels' apply rights changed (an extra audience, and Cecilia on Allegis Document), so the label-visibility guard fails. This dry run makes no label call at all (DB only), so it did not trip; the guard was not touched. The nightly re-sync of these values waits until the guard passes again.

## Samples (25 random per rule; file id, derived values, matched token)

### PER-070 (annual)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 1XvL_44qjap59v676RFSyVdSzAoNiCVFl | k1 | 2010 | fy |  | folder |  |  |  |
| 1R9L51CfBjSyxDgQlM7KlqaPpd6Zd0ZZ- | k1 | 2017 | fy |  | folder |  |  |  |
| 1yRBO-SW0VV4YWJwNcP_qvLy19yT4NJ8W | k1 | 2008 | fy |  | folder |  |  |  |
| 1n29S2MnrCilujsLRWiRgp1-mNyAU6LVo | tax_return | 2025 | fy |  | folder |  |  |  |
| 1mXGEJzQwHS8qH7IId-r07ZFjz5YxRIPR | k1 | 2003 | fy |  | folder |  |  |  |
| 1B9k2DFihU5qQzcAhRWzcT9R9iZoNAL_a | k1 | 2003 | fy |  | folder |  |  |  |
| 1Ovnsef_VRjFwMPwNQ3eTFRRuNFTfGvnW | k1 | 2010 | fy |  | folder |  |  |  |
| 1ViG7w-1MDG5VR2UsEwUvnDaVV8AHNRTs | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1g42N-Z-H1l4O9wEfQuhjj9U-GGF8cZwh | k1 | 2007 | fy |  | folder |  |  |  |
| 1RdXsUXQkGZfagJmcWtRbu0JLQ5PhpVYw | tax_form | 2017 | fy |  | folder |  |  |  |
| 1GJcdC1KplvRFLHqFRFoDyQReI2jNSS1G | k1 | 2021 | fy |  | folder |  |  |  |
| 16pKHa_ArtuTG1z3dbYu7PCaAt8Moan7q | k1 | 2010 | fy |  | folder |  |  |  |
| 1AHt6C0hex8jd8Z5F8obCOxrr0Tsu8oyJ | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1ZDV1BzCkjGcIg5U-LKwgTNNbD0pYlG1l | k1 | 2024 | fy |  | folder |  |  |  |
| 189KgeBxAEEnY2QtXcn2kgQ9-y8xaH2yO | k1 | 2012 | fy |  | folder |  |  |  |
| 1QDQTXwtSHoxjj-IXr-jWGpGTAxtFgA79 | pbc_request | 2025 | fy |  | folder |  |  |  |
| 1h1B3Us4spN3ufFSgfB5OINmIXp3_r5GG | k1 | 2005 | fy |  | folder |  |  |  |
| 1kXXYFZnUJwIlUP8BwSBPCOaMjSkeEAzE | k1 | 2008 | fy |  | folder |  |  |  |
| 1UexacUDNvXGIp1oxm7MMOf0BVJ5KY7pH | k1 | 2015 | fy |  | folder |  |  |  |
| 1V5n2133BRhUFQcUCEgkY47A-9NMkBVX3 | k1 | 2011 | fy |  | folder |  |  |  |
| 1l3jME2XQreDjkuEqSnrzBCE-z2ff4fGj | k1 | 2025 | fy | 2025-12-31 | folder | eff | effective_date |  |
| 1vEyAz7uIN5ivhH1p_QWQp1U_vprBIkjq | tax_return | 2014 | fy |  | folder | folder | 2014 Tax Returns |  |
| 1xr8pNkS-CXQeWjSbuiorDJyLTz00DUlg | k1 | 2009 | fy |  | folder |  |  |  |
| 1ZAYuFAC5dMRM_qG7jUYHjwZv4BRL53lo | audited_financial_statements | 2021 | fy |  | folder |  |  |  |
| 1sUb98lUOFg9kms3Jz1bRrnZOFrmio4Bs | tax_form | 2014 | fy |  | folder |  |  |  |

### PER-073 (monthly)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 1m-3mf5-ggBCtIvpDmtFOf3-24UNz_xvt | bank_stmt | 2019 | q3 | 2019-07-31 | folder | folder | 2019-07 |  |
| 1xgOzZsfjvlXfMWGTLF9lskgyQ6J-k3I7 | bank_stmt | 2021 | q4 | 2021-11-30 | folder | name | 2021.11 |  |
| 1W_FNAo_NghoSmTqyorPWl4biH27nTU15 | bank_stmt | 2024 | q1 | 2024-02-29 | folder | folder | 2024-02 |  |
| 18weBUAWeImuSXYRATwoY9S3ebQuzyL3i | bank_stmt | 2026 | q3 | 2026-09-30 | folder | folder | 2026-09 |  |
| 1JafE3NUqMoReYUPcmmeXqw0RDAe6U3MI | bank_stmt | 2023 | q1 | 2023-03-31 | folder | folder | 2023-03 |  |
| 1vukrXGJqzGb-PeXdrm2OmU-e8uwfgMur | bank_stmt | 2024 | q1 | 2024-02-29 | folder | name | 2024.02 |  |
| 17qScwfpMCSxK9rja-1lDE8Bzmh0rDNBX | bank_stmt | 2019 | q3 | 2019-09-30 | folder | folder | 2019-09 |  |
| 15MvcRjc-QglLcMFnymVUk3YkD5hDu1kd | bank_stmt | 2025 | q3 | 2025-07-31 | folder | folder | 2025-07 |  |
| 1BGXDqYEocBkdsXsUhE0drFcuNxG7eIkz | bank_stmt | 2025 | q2 | 2025-05-31 | folder | folder | 2025-05 |  |
| 1sCXFqcsslKcB6y61qCKbGqQ8VAye5yZ0 | bank_stmt | 2022 | q4 | 2022-12-31 | folder | folder | 2022-12 |  |
| 16rNQhPGcxoJ6gcWV4bQbF91TyoJD2KT9 | bank_stmt | 2022 | q2 | 2022-06-30 | folder | name | 2022.06 |  |
| 1YnNld0hqFXNDcsswq1f_K8_Tij4skEyy | bank_stmt | 2021 | q4 | 2021-12-31 | folder | folder | 2021-12 |  |
| 138VKaEs2ltoMYQtIPNiscEOxBcnTYFvd | bank_stmt | 2025 | q4 | 2025-12-31 | folder | name | 2025-12-31 |  |
| 1nxW-9Lurg5B6TKELiTuH2Mxgk3GppT5e | bank_stmt | 2023 | q2 | 2023-06-30 | folder | folder | 2023-06 |  |
| 1vPyOgg4ParNbwGm_lYJcMGJllfggBe6d | bank_stmt | 2024 | q2 | 2024-06-30 | folder | name | 2024-06-30 |  |
| 1P5P9LQcIa14X40QALSVHjiCTdthyoFLm | bank_stmt | 2025 | q2 | 2025-06-30 | folder | folder | 2025-06 |  |
| 1ULSD61mAELHuc49YrilyqMKX8ruSc9xV | bank_stmt | 2025 | q2 | 2025-05-31 | folder | folder | 2025-05 |  |
| 1x5p24jCm1Yqg1AIPIeD_VLymrrWF3V8o | bank_stmt | 2022 | q4 | 2022-10-31 | folder | folder | 2022-10 |  |
| 1PBrw2AHbQwSRxWtnrE5s-b538numvtKH | bank_stmt | 2021 | q3 | 2021-07-31 | folder | folder | 2021-07 |  |
| 1tHgqD9-HdeoqCAtIvfUZgIO-5-bHnjf5 | bank_stmt | 2025 | q2 | 2025-05-31 | folder | folder | 2025-05 |  |
| 17wJVWp2xOoSWGDDWnJU2zAKsHLqM3oVd | bank_stmt | 2020 | q3 | 2020-08-31 | folder | folder | 2020-08 |  |
| 1MoNFSZ5ILaW4DxI1JajR4lm_eyUvct3b | bank_stmt | 2024 | q2 | 2024-06-30 | folder | folder | 2024-06 |  |
| 1euwu06tI6tRer7aj-CpNWQEbDDVZnvf2 | bank_stmt | 2023 | q1 | 2023-03-31 | name | name | 2023.03 |  |
| 1xnNnHsN93R3zi4r-GCMUXHwJex4F8TpD | bank_stmt | 2022 | q1 | 2022-03-31 | folder | folder | 2022-03 |  |
| 1PoHSA4ktDAoPCJkSR4Crcud6WHmRL7s9 | bank_stmt | 2023 | q4 | 2023-12-31 | folder | name | 2023.12 |  |

### PER-074 (event)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 18iP77kB5_9J3ZfcqXq0sqzGKGEjVBkqE | capital_call_notice | 2024 | q1 | 2024-03-27 | name | name | Mar 27, 2024 |  |
| 1p958yEpTw-2nuWj3HvQRqCbQQzV1UwkG | capital_call_notice | 2025 | q4 | 2025-10-15 | name | name | Oct 15, 2025 |  |
| 1UkD6AVukhtAzKDk9b_NEvDeNWYYjPUU8 | capital_call_notice | 2021 | q3 | 2021-08-09 | name | name | Aug 9, 2021 |  |
| 1yVzF__mqQv5gdIZzBKSbHZQ49rjc2D39 | capital_call_notice | 2019 | q3 | 2019-09-30 | name | name | Sep 30, 2019 |  |
| 1kbMY7eb99WlDNQbeTX88jctJunqMRuuZ | capital_call_notice | 2024 | q2 | 2024-04-17 | name | name | Apr 17, 2024 |  |
| 1q6ISxR7PXNuaW1Qiyd357DaLLl5oEtxb | capital_call_notice | 2021 | q4 | 2021-12-17 | name | name | Dec 17, 2021 |  |
| 15PUHZbRH0OfymK6Ccqg2xzRN6oPJo1Mi | capital_call_notice | 2010 | q4 | 2010-12-31 | folder | name | 12.31.10 |  |
| 192yKjkf9bDOa1m2tHska81I4gvyPEBfL | capital_call_notice | 2023 | q1 | 2023-03-14 | name | name | Mar 14, 2023 |  |
| 1IZ2eC1vjwQ5xDaFuhhzJ2kUmy4hES12o | capital_call_notice | 2024 | q2 | 2024-04-19 | name | name | Apr 19, 2024 |  |
| 1cX2fCQ71nh8vxfrgs_UifwY7P1amUgK5 | capital_call_notice | 2025 | q1 | 2025-02-19 | name | name | Feb 19, 2025 |  |
| 1E0Bt6Uf7jOxrAy78OB6CMC3o5OtA31SX | capital_call_notice | 2022 | q3 | 2022-08-23 | name | name | Aug 23, 2022 |  |
| 1M7_HTztP7q1mV--nVzSSpg5_KMq7ui5h | capital_call_notice | 2022 | q4 | 2022-11-10 | name | name | Nov 10, 2022 |  |
| 1vR8VTyIYuwPYteRhnK_m1o4bqSSYnMsz | capital_call_notice | 2020 | q2 | 2020-05-01 | name | name | May 1, 2020 |  |
| 1uretJWBYmoUJVejvLdl3O2MYDgaOO7pg | capital_call_notice | 2026 | q3 | 2026-09-30 | name | name | 9-30-2026 |  |
| 1eKxbo8niMvpv1vrcHceW0Lqibbgwm53t | capital_call_notice | 2021 | q4 | 2021-12-17 | name | name | Dec 17, 2021 |  |
| 1mk54qm1AtOpqGXeoj-i2xvd3p8AaFdQX | capital_call_notice | 2019 | q4 | 2019-12-11 | name | name | Dec 11, 2019 |  |
| 1r6PYRIV4BO-iMwetb6dniEj7B8Wc-OnW | capital_call_notice | 2021 | q3 | 2021-08-09 | name | name | Aug 9, 2021 |  |
| 1zi5Y08Ey1E5HqE_b07ZPNRDhguS0C2eQ | capital_call_notice | 2024 | q2 | 2024-06-13 | name | name | Jun 13, 2024 |  |
| 118dSgSadcwDDpWvT5u1Rk_U-UGnpVcdz | capital_call_notice | 2020 | q2 | 2020-05-11 | name | name | May 11, 2020 |  |
| 1T11bgAEpVys4K2H8F5weCl3n00Yw0ItK | capital_call_notice | 2021 | q1 | 2021-02-22 | name | name | Feb 22, 2021 |  |
| 15O-LQ9o8vsKPdrwkblIhWdynR2n7qxYR | capital_call_notice | 2024 | q4 | 2024-12-31 | name | name | Dec 31, 2024 |  |
| 1_NYqjVA9m6dYFE6s1T2eGC3csWlAJp4u | capital_call_notice | 2024 | q1 | 2024-03-06 | name | name | Mar 6, 2024 |  |
| 1kHQ0ZV-i_gsR-rlaf2RbWeCZ8It_dZ7C | capital_call_notice | 2025 | q3 | 2025-09-10 | name | name | Sep 10, 2025 |  |
| 1eLpwytKFO13Byxc6EXKYrjTJDm3UWOkb | capital_call_notice | 2011 | q2 | 2011-06-30 | folder | name | 6.30.11 |  |
| 1XH6M_CRcQ4xLadMD_BojD2p1wcCvqxhS | capital_call_notice | 2020 | q4 | 2020-12-02 | name | name | Dec 2, 2020 |  |

### PER-101 (quarter)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 12ywkWFkyMx2cJ67FlyPFO_TacPonerKd | - | 2026 | q2 |  | folder | name | 2026-Q2 |  |
| 1CqYVom6XFglYiSYi0pawpNiaShi2Wt8h | quarterly_report | 2002 | q2 |  | folder | folder | Q2 02 |  |
| 1E0P3-nioI6IFrSRT7AUna8RjwCqt_VLC | - | 2026 | q3 |  | folder | folder | Q3 2026 |  |
| 1jkHzk_iFt-Z8CGNVIf79wbZM29u7qWHA | - | 2002 | q2 |  | folder | folder | Q2 02 |  |
| 1iGEPKcAWQmV5F9EtgYGgn41_c-MiI7rw | - | 2026 | q3 |  | folder | folder | Q3 2026 |  |
| 1VQCqr1vNTOZq6iKxucyPM4HrYl7G_Qqf | - | 2011 | q2 |  | folder | name | 2Q11 |  |
| 1E4ZN1qcqhNiG3XAUCxPN_CHQbXoojaiN | financial_statements | 2023 | q3 |  | folder | folder | 2023-Q3 |  |
| 17GetJLfNmbeEf9V9rjmGkETlHFnD_oM8 | financial_statements | 2006 | q4 |  | folder | folder | Q4 2006 |  |
| 1kRLF6_Qr3K-_rdP56ncLI2BZtSF-_l8d | - | 2014 | q3 |  | folder | name | Q3-2014 |  |
| 1Tmv_bMjjIh8iEMd0UAhjObLui-wFxOvQ | - | 2013 | q4 |  | folder | name | Q4-2013 |  |
| 1Sa51yfRk58Pqz0LLyE9rfu2BQadsf2lc | - | 2025 | q4 |  | folder | folder | Q4 2025 |  |
| 1zh5uRBKnB0w-pi0EuMDmngNXz8xn9vYr | - | 2010 | q1 |  | folder | folder | 2010 Q1 |  |
| 1z1CJLeHlLztS92oA2RQNU8RTPgNjVh-- | - | 2009 | q1 |  | folder | folder | 2009 Q1 |  |
| 1dgvqEJQLT6ekF5gu_rQtPN6w6kqZ35pu | financial_statements | 2025 | q2 |  | folder | folder | Q2 2025 |  |
| 1J-oh_y9_0h_GYpRySW97hDsYMycblzBv | quarterly_report | 2009 | q1 |  | folder | folder | 2009 Q1 |  |
| 1U-3yB0ZCI2Aiz77rlhHVfdvQqoxRpX3_ | cap_table | 2025 | q3 |  | folder | folder | Q3 2025 |  |
| 1VpyFrvKkfd-vrh7yGM54YsUyCV14C3X7 | - | 2024 | q2 |  | folder | folder | 2024 Q2 |  |
| 1YSe5SgnmFzakNnWo54CtgobjO3foTueF | - | 2004 | q4 |  | folder | folder | Q4 2004 |  |
| 1oxs7k-_9JUoTp4jC0HZsdIacKKYh7GET | - | 2004 | q4 |  | folder | folder | Q4 2004 |  |
| 1yykvfcwNQSh0yE8B88taO5q96EWejeR7 | - | 2021 | q3 |  | name | name | 2021 Q3 |  |
| 1h0p5SPy91fnVWlFTY_JwwDYJPcSZ-nv3 | valuation_memo | 2022 | q4 |  | folder | folder | 2022-Q4 |  |
| 1AUrr9fqtBJAlweTX23t0g0GU02NdWGNf | financial_statements | 2007 | q1 |  | folder | folder | Q1 2007 |  |
| 1xGddBuuULRGYKQMDxtHPFHsluXFdYQFd | quarterly_report | 2010 | q2 |  | folder | folder | 2010 Q2 |  |
| 1Pd7eRRP-tU4ZKO5aiHTijnSZ8AmIOORF | correspondence | 2009 | q2 |  | folder | folder | 2009 Q2 |  |
| 1VkN7uRTOsYJYv5p3hHkbpfV0tX0MwQSu | - | 2006 | q4 |  | folder | folder | Q4 2006 |  |

### PER-102 (year_month)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 1m-3mf5-ggBCtIvpDmtFOf3-24UNz_xvt | bank_stmt | 2019 | q3 | 2019-07-31 | folder | folder | 2019-07 |  |
| 1xgOzZsfjvlXfMWGTLF9lskgyQ6J-k3I7 | bank_stmt | 2021 | q4 | 2021-11-30 | folder | name | 2021.11 |  |
| 1AXVG7qGuUfa_fZJEZw5Tneyyol3PEO51 | capital_statement | 2023 | q1 |  | folder | name | 2023_03 |  |
| 1W_FNAo_NghoSmTqyorPWl4biH27nTU15 | bank_stmt | 2024 | q1 | 2024-02-29 | folder | folder | 2024-02 |  |
| 18weBUAWeImuSXYRATwoY9S3ebQuzyL3i | bank_stmt | 2026 | q3 | 2026-09-30 | folder | folder | 2026-09 |  |
| 1JafE3NUqMoReYUPcmmeXqw0RDAe6U3MI | bank_stmt | 2023 | q1 | 2023-03-31 | folder | folder | 2023-03 |  |
| 1vukrXGJqzGb-PeXdrm2OmU-e8uwfgMur | bank_stmt | 2024 | q1 | 2024-02-29 | folder | name | 2024.02 |  |
| 17qScwfpMCSxK9rja-1lDE8Bzmh0rDNBX | bank_stmt | 2019 | q3 | 2019-09-30 | folder | folder | 2019-09 |  |
| 15MvcRjc-QglLcMFnymVUk3YkD5hDu1kd | bank_stmt | 2025 | q3 | 2025-07-31 | folder | folder | 2025-07 |  |
| 1BGXDqYEocBkdsXsUhE0drFcuNxG7eIkz | bank_stmt | 2025 | q2 | 2025-05-31 | folder | folder | 2025-05 |  |
| 1sCXFqcsslKcB6y61qCKbGqQ8VAye5yZ0 | bank_stmt | 2022 | q4 | 2022-12-31 | folder | folder | 2022-12 |  |
| 1f88knAMW7YPGi9I62ccHtx6aWUyRNZfZ | - | 2025 | q2 |  | folder | folder | May 2025 |  |
| 16rNQhPGcxoJ6gcWV4bQbF91TyoJD2KT9 | bank_stmt | 2022 | q2 | 2022-06-30 | folder | name | 2022.06 |  |
| 1YnNld0hqFXNDcsswq1f_K8_Tij4skEyy | bank_stmt | 2021 | q4 | 2021-12-31 | folder | folder | 2021-12 |  |
| 1ILk94xtwl6udZm_vmmdTGjCuHLJmldwZ | - | 2026 | q3 |  | folder | name | July-2026 |  |
| 1nl1JwSCYZw9WkYvHLODlM4S8_2Hh8Si6 | - | 2026 | q3 |  | folder | name | Aug-2026 |  |
| 1nxW-9Lurg5B6TKELiTuH2Mxgk3GppT5e | bank_stmt | 2023 | q2 | 2023-06-30 | folder | folder | 2023-06 |  |
| 1P5P9LQcIa14X40QALSVHjiCTdthyoFLm | bank_stmt | 2025 | q2 | 2025-06-30 | folder | folder | 2025-06 |  |
| 1jr1BYC_lsbaryUNewwTP7k-7KOcToYZ4 | invoice | 2023 | q1 |  | folder | folder | 2023.03 |  |
| 1ULSD61mAELHuc49YrilyqMKX8ruSc9xV | bank_stmt | 2025 | q2 | 2025-05-31 | folder | folder | 2025-05 |  |
| 1x5p24jCm1Yqg1AIPIeD_VLymrrWF3V8o | bank_stmt | 2022 | q4 | 2022-10-31 | folder | folder | 2022-10 |  |
| 1PBrw2AHbQwSRxWtnrE5s-b538numvtKH | bank_stmt | 2021 | q3 | 2021-07-31 | folder | folder | 2021-07 |  |
| 1tHgqD9-HdeoqCAtIvfUZgIO-5-bHnjf5 | bank_stmt | 2025 | q2 | 2025-05-31 | folder | folder | 2025-05 |  |
| 17wJVWp2xOoSWGDDWnJU2zAKsHLqM3oVd | bank_stmt | 2020 | q3 | 2020-08-31 | folder | folder | 2020-08 |  |
| 1MoNFSZ5ILaW4DxI1JajR4lm_eyUvct3b | bank_stmt | 2024 | q2 | 2024-06-30 | folder | folder | 2024-06 |  |

### PER-103 (period_end_date)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 1JUI_o57jREvixK6gUQ8dq_ypoVGZRBck | - | 2026 | q2 |  | name | name | 2026-06-30 |  |
| 1t-7rCC9_5kWOsyG9s5mvxtUzeT9xkQ5L | - | 2006 | fy |  | folder | folder | 12.31.06 |  |
| 138VKaEs2ltoMYQtIPNiscEOxBcnTYFvd | bank_stmt | 2025 | q4 | 2025-12-31 | folder | name | 2025-12-31 |  |
| 1vPyOgg4ParNbwGm_lYJcMGJllfggBe6d | bank_stmt | 2024 | q2 | 2024-06-30 | folder | name | 2024-06-30 |  |
| 1DCxXLjiLbj2uoVYgMhYyVombIhOXErSL | - | 2024 | fy |  | folder | name | 2024-12-31 |  |
| 1yVzF__mqQv5gdIZzBKSbHZQ49rjc2D39 | capital_call_notice | 2019 | q3 | 2019-09-30 | name | name | Sep 30, 2019 |  |
| 1GMYtH2RX-5sGHtJOQeVzr-ld_QERUeR_ | valuation_memo | 2013 | q4 |  | folder | name | 2013.12.31 |  |
| 15PUHZbRH0OfymK6Ccqg2xzRN6oPJo1Mi | capital_call_notice | 2010 | q4 | 2010-12-31 | folder | name | 12.31.10 |  |
| 1f7aizV7GaFcgol0Sp9raI3uxH-jPhCuj | bank_stmt | 2025 | q2 | 2025-06-30 | folder | name | 2025-06-30 |  |
| 1mfJ3FgcibGujkiotTBj6k-xvNZUFYV-H | - | 2024 | fy |  | folder | name | 2024-12-31 |  |
| 163SWwm99jg5DwSlixZQF8BLqtIb30Ois | financial_statements | 2011 | fy |  | folder | name | 12.31.11 |  |
| 1MqlQTGH2NGd9gZoQwmxRv1qVDVaVnp2F | bank_stmt | 2026 | q3 | 2026-09-30 | folder | name | 2026-09-30 |  |
| 1VA5mQLmYUWGE5CK3NDTfymCdpZt8MNw1 | bank_stmt | 2022 | q4 | 2022-12-31 | folder | name | 2022-12-31 |  |
| 1r8jU-ESEWT_pDLmYx964eEpFEN40lH1_ | gp_note | 2013 | fy |  | folder | name | 12.31.13 |  |
| 1KzH7S6StVs8X5KSazfsw3hv_7LFickTy | correspondence | 2018 | q2 |  | folder | folder | 2018.06.30 |  |
| 1uretJWBYmoUJVejvLdl3O2MYDgaOO7pg | capital_call_notice | 2026 | q3 | 2026-09-30 | name | name | 9-30-2026 |  |
| 1zx3MNi18FtwBT9MqHtCT4idHGLbr3LRG | - | 2022 | fy |  | folder | name | 12312022 |  |
| 1FiVUwqijf9YVpkaLWIy0ikfT2q_iV_TA | - | 2006 | fy |  | folder | folder | 12.31.06 |  |
| 1K6pr-KLpT3mbYbBa1ZI5GNIad_Mi-id_ | capital_statement | 2025 | q3 |  | folder | name | 9.30.25 |  |
| 1lpvuQrUkNl5Xl7rqXR-rgnyNwRaEHzIw | valuation_memo | 2009 | q2 |  | folder | name | 6-30-09 |  |
| 14AvM_l1285lb07h79ExATf6x2BGrSZmA | - | 2024 | fy |  | folder | name | 2024-12-31 |  |
| 16ec3ZFEglGTEON2D6OYlSyppiMiCGbGq | - | 2012 | fy |  | folder | name | 2012.12.31 |  |
| 1vgV26WrDNAkYEn1nlUklhsuGK6GOJj4A | fund_analysis | 2013 | q2 |  | folder | folder | 6.30.2013 |  |
| 1DhMIiSX_8fpUv1QKsviYSg00rQdtrsCH | journal_import | 2013 | q4 |  | folder | name | 12.31.13 |  |
| 1Mf-8NPSmiirWxLgl2FGZuBZnm-9Qinyc | financial_statements | 2011 | q3 |  | folder | name | 9.30.11 |  |

### PER-104 (other_date)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 18iP77kB5_9J3ZfcqXq0sqzGKGEjVBkqE | capital_call_notice | 2024 | q1 | 2024-03-27 | name | name | Mar 27, 2024 |  |
| 1p958yEpTw-2nuWj3HvQRqCbQQzV1UwkG | capital_call_notice | 2025 | q4 | 2025-10-15 | name | name | Oct 15, 2025 |  |
| 1UkD6AVukhtAzKDk9b_NEvDeNWYYjPUU8 | capital_call_notice | 2021 | q3 | 2021-08-09 | name | name | Aug 9, 2021 |  |
| 1lFYCnv5ZW0GCcQRIiatys5uegEXrsdsC | receipt | 2021 | q3 | 2021-08-02 | folder | folder | 08.02.2021 |  |
| 1CszoR0w3ljrfkjPz2Z6O3yRHuZVqFsJO | invoice | 2021 | q1 | 2021-02-01 | folder | folder | 02.01.2021 | sources_period,sources_year |
| 1kbMY7eb99WlDNQbeTX88jctJunqMRuuZ | capital_call_notice | 2024 | q2 | 2024-04-17 | name | name | Apr 17, 2024 |  |
| 1q6ISxR7PXNuaW1Qiyd357DaLLl5oEtxb | capital_call_notice | 2021 | q4 | 2021-12-17 | name | name | Dec 17, 2021 |  |
| 1y28KUXcQ2hes4uyvPzBtcfo4LOwY8XvZ | bank_stmt | 2024 | q3 | 2024-08-31 | folder | name | 2024-08-31 |  |
| 1g4Q0qNhPr2uy2ed4FXWreW-dyXmeGYgx | receipt | 2024 | q1 | 2024-02-27 | name | name | 2024.02.27 |  |
| 1yYRUNsZbKEVJG-VsjZvRbcYIuFl99ByZ | bank_stmt | 2023 | q3 | 2023-07-31 | folder | name | 2023-07-31 |  |
| 1Q1_zbtahGn_g4VPJb8Oq5Dge27OlT6cB | bank_stmt | 2023 | q1 | 2023-02-28 | folder | name | 2023-02-28 |  |
| 192yKjkf9bDOa1m2tHska81I4gvyPEBfL | capital_call_notice | 2023 | q1 | 2023-03-14 | name | name | Mar 14, 2023 |  |
| 1IZ2eC1vjwQ5xDaFuhhzJ2kUmy4hES12o | capital_call_notice | 2024 | q2 | 2024-04-19 | name | name | Apr 19, 2024 |  |
| 1cX2fCQ71nh8vxfrgs_UifwY7P1amUgK5 | capital_call_notice | 2025 | q1 | 2025-02-19 | name | name | Feb 19, 2025 |  |
| 1eHIKRbRNkvzk55Pcej7LGVb6h8wct3y2 | bank_stmt | 2022 | q2 | 2022-04-30 | folder | name | 2022-04-30 |  |
| 1ezn5FQP1ElPFrK4FL5x-Ep33iqCjx3pd | receipt | 2024 | q2 | 2024-06-14 | name | name | 2024.06.14 |  |
| 1m2FjAthXxec-3tyfqMdemPYEF8O0oeT2 | invoice | 2010 | q3 | 2010-07-01 | folder | folder | 2010.7.1 |  |
| 1E0Bt6Uf7jOxrAy78OB6CMC3o5OtA31SX | capital_call_notice | 2022 | q3 | 2022-08-23 | name | name | Aug 23, 2022 |  |
| 1M7_HTztP7q1mV--nVzSSpg5_KMq7ui5h | capital_call_notice | 2022 | q4 | 2022-11-10 | name | name | Nov 10, 2022 |  |
| 1vR8VTyIYuwPYteRhnK_m1o4bqSSYnMsz | capital_call_notice | 2020 | q2 | 2020-05-01 | name | name | May 1, 2020 |  |
| 1eKxbo8niMvpv1vrcHceW0Lqibbgwm53t | capital_call_notice | 2021 | q4 | 2021-12-17 | name | name | Dec 17, 2021 |  |
| 1TADeBTcGrOgLnOXgQpQRPsEqVE9CLiH8 | bank_stmt | 2025 | q2 | 2025-06-30 | folder | name | 06092025 |  |
| 1glIKK_PTTucAIpUJo1aK8mwUUT2GqOPG | bank_stmt | 2024 | q3 | 2024-08-31 | name | name | 20240830 |  |
| 1mk54qm1AtOpqGXeoj-i2xvd3p8AaFdQX | capital_call_notice | 2019 | q4 | 2019-12-11 | name | name | Dec 11, 2019 |  |
| 1r6PYRIV4BO-iMwetb6dniEj7B8Wc-OnW | capital_call_notice | 2021 | q3 | 2021-08-09 | name | name | Aug 9, 2021 |  |

### PER-105 (fy_marker)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 1ViG7w-1MDG5VR2UsEwUvnDaVV8AHNRTs | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1AHt6C0hex8jd8Z5F8obCOxrr0Tsu8oyJ | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1vEyAz7uIN5ivhH1p_QWQp1U_vprBIkjq | tax_return | 2014 | fy |  | folder | folder | 2014 Tax Returns |  |
| 1kgw1VwT1qiuW6_ELcP410B6BzogSAqjq | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1yiCgAHLJgCgOeeg3Py9hDFVXOe4ONINE | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1MARHi5j-1pp6j4vZjHIoVwC2PN7KbrQs | correspondence | 2008 | fy |  | folder | folder | 2008 Tax Returns |  |
| 1eX_ei75qvyN_nFvA39-niIxUwz27uJtn | tax_return | 2014 | fy |  | folder | folder | 2014 Tax Returns |  |
| 1ENFjGvneRSsjobN86O-NDMgGJSuEkccD | - | 2011 | fy |  | folder | folder | 2011 Tax Returns |  |
| 1ABax5mgCH5ixV85VQKxyS5CHheQxQcqF | tax_return | 2013 | fy |  | folder | folder | 2013 Tax Returns |  |
| 1ZSBb1s_oWTavlWz1xTiZcDyEoq9PC8kF | workpaper | 2011 | fy |  | folder | folder | 2011 Tax Returns |  |
| 1bol72eLZuQwe9oxAjuPrQ64nejtaazK7 | tax_return | 2013 | fy |  | folder | folder | 2013 Tax Returns |  |
| 1RVJ7l22Ev8TGXJ8yZVeJyMQcevBeh_mj | tax_return | 2004 | fy |  | folder | folder | 2004 TAX RETURN |  |
| 1qJzWeuO_XxjY7nxHvcebJBaBndiOWTLA | - | 2004 | fy |  | folder | folder | 2004 TAX RETURN |  |
| 11rAosqWoIeqYCPNRWc-RUAv0veA3CeH9 | - | 2008 | fy |  | folder | folder | 2008 Tax Returns |  |
| 1ROxN9yVrPEPW0uHfw9-D3I8EiN883UOx | workpaper | 2011 | fy |  | folder | folder | 2011 Tax Returns |  |
| 1Zo5POVb5FrX9NcLeKUVrdD3tVcBIiLXk | - | 2025 | fy |  | folder | name | FY 2025 |  |
| 1AXQMLOGBS1hNuhbN5K16hXcKblcEjtI6 | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 118RsQl7VpftBRTgAGlD1JQQokWkUBxp5 | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1PMbvgCvEMXwD_PbkeZ2a8ii9DeqgGlQd | - | 2008 | fy |  | folder | folder | 2008 Tax Returns |  |
| 1vJBtVJLakSaTL2T-51gr6oCB93L8b5sh | - | 2013 | fy |  | folder | folder | 2013 Tax Returns |  |
| 1jgBel6VU_75YA7Kk8ilPrOK4fN8CETsP | - | 2014 | fy |  | folder | folder | 2014 Tax Returns |  |
| 1JVvbd474baXnYuC9y3IGuZEMh2zHxpZY | - | 2014 | fy |  | folder | folder | 2014 Tax Returns |  |
| 18Gi8sqTrMFhy6H6clmZ3aBGXe-3VSTzU | k1 | 2007 | fy |  | folder | folder | 2007 Tax Returns |  |
| 1yzJlDR99Rrk7rmaKAn4_GkAg-bhJuiIg | tax_return | 2010 | fy |  | folder | folder | 2010 Tax Returns |  |
| 1JLjj4bRQvJ4AxidVKaRDv8zBd3-pQ3S- | tax_return | 2010 | fy |  | folder | folder | 2010 Tax Returns |  |

### PER-106 (year_end)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 1-elgmqquoJNBf_jqjtEGHlrwoFamowyk | - | 2025 | fy |  | name | name | YE2025 |  |
| 1z8_jZ4fTfrbIGLZ6tuBe1bexc8SkSBpf | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1ccjOvMyg5mqY5xstmxvliWtRVZMG8zvQ | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1BO4dWCqR-GOnBQRJuON1Z0oCJDjgqWWp | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1kcY5vbC3FppgJLNnX41lbPwF_okT-17a | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1naPISWECiOAs_v8rD5N4UzlONIALFmsm | - | 2025 | fy |  | name | name | YE2025 |  |
| 1vJsPNgT3X5CqL7EplKss2iV8FMZJk1Ap | - | 2025 | fy |  | name | name | YE2025 |  |
| 1sLVmFa55AlWFUMiQNWHc9scVt9wGU0e3 | - | 2025 | fy |  | name | name | YE2025 |  |
| 18wTnzLhr4KclNfNC9REcU86ufr630btJ | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1qAqPtYXL-y-L8q9p16VyMV15kXC38UlR | - | 2025 | fy |  | name | name | YE2025 |  |
| 1AIO_jmR0PP9UWKI4RDDbbeiOOGOZDoz0 | - | 2008 | fy |  | folder | name | 2008 Year End |  |
| 15xAmQQs20NtM1JBUh1NgViNIWVF5LVqz | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1rqJT8YUGmHhYTniPWPPBFiaUfJccpE6z | - | 2009 | fy |  | folder | name | FYE 2009 |  |
| 10uO9Dof2hNFFFkVkOnFpJAwUKt9LQ_rT | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1G6-seR-IwR9T7k7UP2YszWpb67J1BL9W | - | 2025 | fy |  | name | name | YE2025 |  |
| 1TzrP9Xvu-1lgRdQV0nlz9D6bLxJeBZw7 | - | 2025 | fy |  | name | name | YE2025 |  |
| 1x7mtWNfHvOUdYdpLdUhwiaqTdUC5Yry0 | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 19tPyzuh4ljKq5AnsiHfjJZyAOh2LRGXp | quarterly_report | 2013 | q4 |  | folder | name | Year End 2013 |  |
| 1NZshVf1FTcFeav9ViyCw76neqkeCo1k1 | - | 2025 | fy |  | name | name | YE2025 |  |
| 1-Ol7nI6LlG_7f5Q-sgIamEQQkfnDQ_J9 | - | 2025 | fy |  | name | name | YE2025 |  |

### PER-107 (year_folder)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 1L1faFvDF5hMTHP92NTyJzBjUqipx5GYj | - | 2008 |  |  | folder |  | 2008 |  |
| 1XvL_44qjap59v676RFSyVdSzAoNiCVFl | k1 | 2010 | fy |  | folder |  | 2010 |  |
| 12ywkWFkyMx2cJ67FlyPFO_TacPonerKd | - | 2026 | q2 |  | folder | name | 2026 |  |
| 1xgOzZsfjvlXfMWGTLF9lskgyQ6J-k3I7 | bank_stmt | 2021 | q4 | 2021-11-30 | folder | name | 2021 |  |
| 1R9L51CfBjSyxDgQlM7KlqaPpd6Zd0ZZ- | k1 | 2017 | fy |  | folder |  | 2017 |  |
| 1yRBO-SW0VV4YWJwNcP_qvLy19yT4NJ8W | k1 | 2008 | fy |  | folder |  | 2008 |  |
| 1n29S2MnrCilujsLRWiRgp1-mNyAU6LVo | tax_return | 2025 | fy |  | folder |  | 2025 |  |
| 1KZaW9KTbik4wERxZD4iMJyFovSh310SZ | - | 2021 |  |  | folder |  | 2021 |  |
| 1mXGEJzQwHS8qH7IId-r07ZFjz5YxRIPR | k1 | 2003 | fy |  | folder |  | 2003 |  |
| 1pd1oFACp_TvbB3O1Z1gRqW2JlqKReqls | - | 2008 |  |  | folder |  | 2008 |  |
| 1R6a3kWbOmb-q4A9aKdSJd6p3CEQ5_kTi | quarterly_report | 2013 |  |  | folder |  | 2013 |  |
| 1B9k2DFihU5qQzcAhRWzcT9R9iZoNAL_a | k1 | 2003 | fy |  | folder |  | 2003 |  |
| 1Ovnsef_VRjFwMPwNQ3eTFRRuNFTfGvnW | k1 | 2010 | fy |  | folder |  | 2010 |  |
| 1AXVG7qGuUfa_fZJEZw5Tneyyol3PEO51 | capital_statement | 2023 | q1 |  | folder | name | 2023 |  |
| 1hA2oT4xH6d1DQrEsBF_Y7-qpL8YuChhl | - | 2021 |  |  | folder |  | 2021 |  |
| 1nbcyXadCJNcaGwH2TVQGGOOAq9NmDl75 | - | 2005 |  |  | folder |  | 2005 |  |
| 186H8hGm_yKX5JLcH8ZMrzNKvTYOElQSp | - | 2016 |  |  | folder |  | 2016 |  |
| 1io9qOvtHz4vd79sZj-fKj2ODpCzkDHjj | - | 2010 |  |  | folder |  | 2010 |  |
| 1FlliRMvDkDk7XOIkj2rN99uP0uQ64kJP | workpaper | 2015 |  |  | folder |  | 2015 |  |
| 1VQCqr1vNTOZq6iKxucyPM4HrYl7G_Qqf | - | 2011 | q2 |  | folder | name | 2011 |  |
| 1_jIX55hlpmnRIprTGD5Zyb4p3DVp5ns2 | - | 2021 |  |  | folder |  | 2021 |  |
| 1g42N-Z-H1l4O9wEfQuhjj9U-GGF8cZwh | k1 | 2007 | fy |  | folder |  | 2007 |  |
| 1kRLF6_Qr3K-_rdP56ncLI2BZtSF-_l8d | - | 2014 | q3 |  | folder | name | 2014 |  |
| 1Tmv_bMjjIh8iEMd0UAhjObLui-wFxOvQ | - | 2013 | q4 |  | folder | name | 2013 |  |
| 1RdXsUXQkGZfagJmcWtRbu0JLQ5PhpVYw | tax_form | 2017 | fy |  | folder |  | 2017 |  |

### PER-108 (page1)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 15nY9JjsPh8uoiT4o7-O3tCg5w4iPyjOh | k1 | 2024 | fy |  | page1 |  | page1:fiscal_year |  |
| 1ZMbx6MoMjdLv60kpJQyCetXANKFMzu0T | k1 | 2024 | fy |  | page1 |  | page1:fiscal_year |  |
| 19m0_uGuVQQdK_akpbs_6wNG_1e4XzomN | capital_statement | 2025 | q4 |  | folder | page1 | page1:period_end |  |
| 12R1mHEwB5j64iHIqfjYyl0s0a8FGoJrn | k1 | 2024 | fy |  | page1 |  | page1:fiscal_year |  |
| 1PA5veGhgIUT0429e1Mts3On3IRXhg8uP | k1 | 2024 | fy |  | page1 |  | page1:fiscal_year |  |

### PER-109 (effective_date)

| file_id | kind | FY | Period | Eff. date | FY from | Period from | Token | Disagrees |
|---|---|---|---|---|---|---|---|---|
| 11mYZUjqC2g8zCVglmli4DdW1hjsQ-ZfR | lpa | 2008 |  | 2008-12-10 | eff |  | effective_date | catalog_year |
| 1WuNW5JZsn1XWYUmRt9iUPlbAGqYI1sjM | lpa | 2015 |  | 2015-02-11 | eff |  | effective_date |  |
| 1SUJhd8DEZn6jZELBZ1wu6jq-8DHQ9L-L | lpa | 2015 |  | 2015-02-11 | eff |  | effective_date | catalog_year |
| 1vcd6u7Cj3Na6KxBEHNaYvKJiHsaMy2pN | financial_statements | 2023 | fy | 2023-12-31 | eff | eff | effective_date |  |
| 1JmjV7UQO_hNcBj7wZYDNJDFHSpUTmtos | lpa | 2008 |  | 2008-09-12 | eff |  | effective_date | catalog_year |
| 11G8KnESUyUXjw3yirNLz_bVP0WGgqej9 | lpa | 2009 |  | 2009-04-19 | eff |  | effective_date |  |
| 1zfSaFNrF_NruqkB29FlOXtiq_8ebDvVV | w9_w8 | 2026 |  | 2026-06-15 | eff |  | effective_date |  |

### PER-110 (other_date_general)

(no documents)

### PER-111 (no_kind_period)

(no documents)

