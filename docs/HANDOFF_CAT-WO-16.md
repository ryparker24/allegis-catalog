# CAT-WO-16 · Bank statement entity from the account's last 4 (BANK-L4 v2, R-068) · handoff

**Status:** RELEASED on main 2026-11-26 / 2026-12-01 - **Entity labels PENDING** (held: the catalog labels' apply rights changed on
2026-12-01 06:16 UTC; the label-visibility guard must clear first). Ryan: "Release cat-wo-16 with version 2 of the bank rule"
(2026-11-26 06:07 UTC = the R-068 ruling) and "Please release this in prod now" (2026-12-01 06:14 UTC).

## What it does
- `ref.bank_account` (40 rows, 32 entities; loaded from `C:\DriveCatalog\orders\CAT-WO-16_bank_last4_map.csv`, digits outside the
  repo). `ACCSO (GP)` and `CIP-III (GP)` are not catalog entities: skipped.
- BANK-L4 **v2 active**, v1 inactive (history): a mapped last 4 after an account cue, or as a delimited 4-digit token in the file
  name (date-shaped runs skipped), or the last 4 of a longer account number after Account / Acct / A/C on page 1. A person's entity
  is never touched; a contradiction with a machine entity goes to Content disagrees (never overwritten). Re-applied after every
  derive (apply_derive_wo02 hook); page 1 of new / changed statements at most 300 a night.

## Release steps
1. 2026-11-25 22:00 nightly clean; no other release in flight. Restore point **`pre-catwo16` = `br-proud-mode-bd0vpw7l`**; nightly
   disabled.
2. `cat-wo-16` fast-forwarded main `d507964..6efea35` and pushed; migrations 016 + 016b; map loaded; app-main moved.
3. `scripts/release_wo16.py derive` (2026-11-26): full derive, page 1 of 3,863 statements (Drive read), BANK-L4 v2, checklists.
4. The session stopped before the label step, **leaving the nightly disabled from 2026-11-26 to 2026-12-01** (5 nightlies missed).
5. 2026-12-01: label step started 06:15 UTC (label login) and was STOPPED during its first read segment on the hold above; the run row
   `resync_20261130_231501` stays unfinished (a few files may have been written before the stop; the next re-sync covers them all).
   016b re-run: BANK-L4 v1 inactive. Nightly re-enabled and run by hand (result below). No Worker deploy (no app change).

## Results on main (match the v2 dry run)
- Documents newly given an entity **2,870**; confirmations 773; conflicts **293** (not written; 110 bank documents in Content
  disagrees); ambiguous 113.
- Labelled bank statements with no entity **3,816 -> 1,083**; wire confirmations 11 -> 10.
- Labelled files whose Entity changes: **2,793** - label write PENDING.
- Checklists unchanged (PCAP-Q Met 377 / Missing 181; K1-SET Met 249 / Missing 111).

**CATWO16 RELEASED (labels pending)** - main + `app-main` on the handoff commit; restore point `pre-catwo16`.

## Open
- Entity label write for the 2,793 files once the label-permission question is settled (the nightly re-sync will also write them).
- Keep `pre-catwo16`, `catwo16-throwaway`, `catwo16-throwaway-r2` until Ryan says to delete.
