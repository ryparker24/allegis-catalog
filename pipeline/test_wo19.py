"""CAT-WO-19 · fiscal period rules (PER-070/073/074, PER-101..109). Offline (no DB, no Drive). Invented names only."""
import datetime as dt
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import period_wo19 as p

R = []
def check(name, cond, detail=""):
    R.append(bool(cond)); print(("PASS  " if cond else "FAIL  ") + name + (f"  -- {detail}" if detail and not cond else ""))

ALL = set(p.RULE_IDS)
def C(text, kind="workpaper", active=ALL):
    c = p.candidate(p.tokens(text), kind, active)
    return None if c is None else ("AMB" if c.ambiguous else (c.y, c.p))
def D(**k):
    base = dict(kind="workpaper", segments=[], name="", cfy=None, cq=None, cpe=None, eff=None, cur_fy=None, cur_period=None,
                cur_eff=None, cur_ty=None, cur_pend=None)
    base.update(k)
    return p.decide(base, k.pop("active", ALL) if "active" in k else ALL)

# ---- PER-101 quarter
check("Q1 YYYY-Qn / YYYY Qn / Qn YYYY / QnYY / Qn'YY / nQYY",
      [C(t) for t in ["Fund Metrics 2024 Q3", "Report 2024-Q3", "Valuation Support - Q2 2025", "Memo Q324", "Memo Q3'24", "PCAP 3Q24", "3Q 2024 deck"]]
      == [(2024, "q3"), (2024, "q3"), (2025, "q2"), (2024, "q3"), (2024, "q3"), (2024, "q3"), (2024, "q3")],
      str([C(t) for t in ["Fund Metrics 2024 Q3", "Report 2024-Q3", "Valuation Support - Q2 2025", "Memo Q324", "Memo Q3'24", "PCAP 3Q24", "3Q 2024 deck"]]))
check("Q2 a letter before Q is not a quarter (HQ2024, FAQ1 2024)", C("HQ2024 lease") is None and C("FAQ1 2024") is None)
# ---- PER-102 year-month
ym = ["CIP Admin- x4154 - 2022.02", "SVB stmt 2023-01", "2021_10 - Fund - Bank Reconciliation", "stmt 202405", "deposit coupon -12.2021",
      "GP Capital Call History - Dec 2024", "IRR by investment DEC2005", "IRR jun07", "Report September 2024"]
check("Y1 YYYY.MM / YYYY-MM / YYYY_MM / YYYYMM / MM.YYYY / month + year -> quarter of the month",
      [C(t, "bank_stmt") for t in ym] == [(2022, "q1"), (2023, "q1"), (2021, "q4"), (2024, "q2"), (2021, "q4"), (2024, "q4"), (2005, "q4"),
                                          (2007, "q2"), (2024, "q3")], str([C(t, "bank_stmt") for t in ym]))
check("Y2 a word that starts like a month is not one (Market 2024, Mayor 2023, Decision 2022)",
      C("Market 2024 outlook") is None and C("Mayor 2023") is None and C("Decision 2022") is None)
# ---- PER-103 / PER-104 dates
check("D1 period-end dates: 6-30-2024 -> Q2; 3.31.25 -> Q1; 9/30/2024 -> Q3", C("NAV 6-30-2024") == (2024, "q2") and C("x 3.31.25") == (2025, "q1")
      and C("TB 09-30-2024") == (2024, "q3"))
check("D2 12-31-YYYY / 12.31.YY -> FY for a general kind, Q4 for a quarterly kind",
      C("Fund 12.31.13 financial statements", "financial_statements") == (2013, "fy")
      and C("Fund 12.31.13 statement", "capital_statement") == (2013, "q4") and C("2016_12_31 - fs", "workpaper") == (2016, "fy"))
check("D3 other dates -> quarter of the month; YYYYMMDD, MMDDYYYY, Mon D YYYY",
      C("Drawdown Notice - Due 2.12.16", "capital_call_notice") == (2016, "q1") and C("20251130-statements", "bank_stmt") == (2025, "q4")
      and C("Contribution Report_12312021", "quarterly_report") == (2021, "q4") and C("Notice Aug 5, 2024", "capital_call_notice") == (2024, "q3"))
check("D4 not dates: 960.04 (an index), an 8-digit invoice number, 13/45/2024", C("960.04 - Fund - Notes") is None
      and C("Inv 84945557") is None and C("x 13.45.2024") is None)
check("D5 a full date wins over its own year-month (one token, not two)", [t.rule for t in p.tokens("Statement_2023-07-31_742")] == ["PER-104"])
# ---- PER-105 / PER-106
check("F1 FY2024, FY 24, TY2023, TY25, CY2022, '2019 Tax Returns' -> fiscal year + FY",
      [C(t) for t in ["Budget FY2024", "Plan FY 24", "TY2023 estimate", "Fund_TY25 Workpapers", "CY2022 summary", "2019 Tax Returns - Final"]]
      == [(2024, "fy"), (2024, "fy"), (2023, "fy"), (2025, "fy"), (2022, "fy"), (2019, "fy")])
check("F2 Year End 2024 / YE 2024 / YE24 / 2024 YE -> FY; Q4 for a quarterly kind",
      [C(t) for t in ["Year End 2024 pack", "YE 2024 close", "YE24 close", "2024 YE adj"]] == [(2024, "fy")] * 4
      and C("YE 2024 statement", "capital_statement") == (2024, "q4"))
check("F3 FY marker + a quarter of the same year -> the quarter", C("FY2024 Q3 board") == (2024, "q3"))
# ---- bare years, ranges, ambiguity
check("B1 bare years in a file name are never used", C("2024 Admin Financials v3") is None and C("Fund 2021 notes") is None)
check("B2 a year range gives nothing (2025-2026, 2011 - 2020)", C("Budget 2025-2026") is None and C("Archive 2011 - 2020") is None)
check("B3 two different periods in one name = ambiguous ('Q4 2025 draft for Q1 2026 meeting')", C("Q4 2025 draft for Q1 2026 meeting") == "AMB")
check("B4 a year folder gives the fiscal year only, never a period",
      (lambda c: (c.y, c.p, c.rule))(p.folder_candidate(["Finance", "07-Taxes", "2016", "PBC", "Fund"], "workpaper", ALL)) == (2016, None, "PER-107"))
check("B5 a folder date only within 2 levels; a far-up export-dated folder is ignored",
      p.folder_candidate(["Entities - 2026-10-21", "Fund 5", "LP REQUEST", "Family"], "workpaper", ALL) is None
      and (lambda c: (c.y, c.p))(p.folder_candidate(["Bank Statements", "SVB", "2023", "2023-01"], "bank_stmt", ALL)) == (2023, "q1"))
# ---- decide: R-071 source order
o = D(kind="bank_stmt", segments=["03-Cash", "SVB", "2023", "2023-01"], name="SVB_Statement_7072_2023-01-31.pdf")
check("S1 bank statement: folder month -> Q1 2023, eff. date = month-end, period end = month-end (R-073)",
      (o["w_fy"], o["w_per"], o["w_eff"], o["w_pend"], o["per_rule_w"], o["eff_rule"], o["disagrees"])
      == (2023, "q1", dt.date(2023, 1, 31), dt.date(2023, 1, 31), "PER-102", "PER-073", None), str(o))
o = D(kind="workpaper", segments=["Taxes", "2020", "CA Payments"], name="2021 03 12 - FTB - Form 3538 - payment.msg")
check("S2 year folder vs file name disagreeing: folder FY wins, period from the other year NOT written, lane",
      (o["w_fy"], o["w_per"], o["disagrees"]) == (2020, None, ["sources_year"]), str(o))
o = D(kind="invoice", segments=["06-Vendors", "AP 2021", "AP 02.01.2021"], name="Vendor Inv 4546_001.pdf")
check("S3 invoice: folder date gives the period; eff. date = the date found (R-073)",
      (o["w_fy"], o["w_per"], o["w_eff"]) == (2021, "q1", dt.date(2021, 2, 1)), str(o))
o = D(kind="capital_call_notice", segments=["Capital Calls", "Fund"], name="Fund - Drawdown Notice - Due 07.09.2021.pdf")
check("S4 event: quarter of the notice date, eff. date = that date (R-074)",
      (o["w_fy"], o["w_per"], o["w_eff"], o["eff_rule"]) == (2021, "q3", dt.date(2021, 7, 9), "PER-074"), str(o))
o = D(kind="capital_call_notice", segments=["Legal", "Fund"], name="Fund - Capital Call - Investor.pdf")
check("S5 event undated -> blank + lane", (o["w_per"], o["disagrees"]) == (None, ["undated_event"]), str(o))
o = D(kind="k1", segments=["K-1s", "2023"], name="Fund 2023 K-1 Investor.pdf")
check("S6 annual: K-1 in a year folder -> FY 2023, Period FY, tax year 2023 (R-070 / R-069)",
      (o["w_fy"], o["w_per"], o["w_ty"], o["per_rule_w"], o["w_pend"]) == (2023, "fy", 2023, "PER-070", dt.date(2023, 12, 31)), str(o))
o = D(kind="k1", cur_fy=2022, name="K-1 package.pdf")
check("S7 annual: FY already known -> Period FY only", (o["w_fy"], o["w_per"], o["w_ty"]) == (None, "fy", 2022), str(o))
o = D(kind="tax_form", segments=["Taxes", "2020", "CA FTB"], name="2021 03 12 - FTB - 2020 Form 3538.msg")
check("S8 annual: a filing date in the name is not used (no lane, FY from the folder)", (o["w_fy"], o["w_per"], o["disagrees"]) == (2020, "fy", None), str(o))
o = D(kind="lpa", segments=["Legal", "LPA"], name="LPA - Fund 2014.12.09.pdf")
check("S9 out-by-design kind: Fiscal year filled, Period stays blank", (o["w_fy"], o["w_per"]) == (2014, None), str(o))
o = D(kind="workpaper", segments=["Recs"], name="2021_10 - Fund - Bank Reconciliation.pdf", cur_fy=2021, cur_period="q3")
check("S10 a catalog period that differs is never overwritten -> lane", (o["w_per"], o["disagrees"]) == (None, ["catalog_period"]), str(o))
o = D(kind="workpaper", name="x 2021_10 rec.pdf", cur_fy=2020)
check("S11 a catalog fiscal year that differs -> lane, nothing written", (o["w_fy"], o["w_per"], o["disagrees"]) == (None, None, ["catalog_year"]), str(o))
o = D(kind="workpaper", name="Q4 2025 draft for Q1 2026 meeting.docx")
check("S12 ambiguous name, nothing else -> blank + lane", (o["w_per"], o["disagrees"]) == (None, ["ambiguous"]), str(o))
o = D(kind="workpaper", segments=["Board", "2025-Q4"], name="Q4 2025 draft for Q1 2026 meeting.docx")
check("S13 ambiguous name but the folder says Q4 2025 -> Q4 2025, no lane", (o["w_fy"], o["w_per"], o["disagrees"]) == (2025, "q4", None), str(o))
o = D(kind="quarterly_report", name="Fund report.pdf", cfy=2024, cq=2)
check("S14 page 1 (CAT-WO-06 content) when folder and name have nothing (PER-108)", (o["w_fy"], o["w_per"], o["per_rule"]) == (2024, "q2", "PER-108"), str(o))
o = D(kind="quarterly_report", name="Fund report Q3 2024.pdf", cfy=2024, cq=2)
check("S15 name first; page 1 disagreeing -> lane, name's value kept", (o["w_per"], o["disagrees"]) == ("q3", ["sources_period"]), str(o))
o = D(kind="workpaper", name="memo.pdf", eff=dt.date(2024, 5, 3))
check("S16 effective date last (PER-109)", (o["w_fy"], o["w_per"], o["per_rule"]) == (2024, "q2", "PER-109"), str(o))
o = D(kind="bank_stmt", segments=["SVB", "2023-01"], name="stmt.pdf", active=ALL - {"PER-102"})
check("S17 a vetoed family is switched off (PER-102 off -> no month period)", (o["w_per"], o["w_fy"]) == (None, None), str(o))
o = D(kind="k1", segments=["K-1s", "2023"], name="K-1.pdf", active=ALL - {"PER-070"})
check("S18 PER-070 off -> annual kinds get no Period / tax year", (o["w_fy"], o["w_per"], o["w_ty"]) == (2023, None, None), str(o))
o = D(kind="k1", cur_fy=2022, cur_ty=2022, cur_period="fy", name="K-1 2022.pdf")
check("S19 nothing blank -> nothing written", all(o[k] is None for k in ("w_fy", "w_per", "w_eff", "w_ty")), str(o))
o = D(kind="bank_stmt", segments=["SVB", "2023-01"], name="stmt.pdf", cur_eff=dt.date(2023, 2, 1))
check("S20 a person's / existing effective date is kept", o["w_eff"] is None, str(o))

check("D6 a one-digit M.D.YY run is a section number, not a date (4.3.14_); 2.12.16 / 6.1.2015 still are",
      C("4.3.14_Fund Statements") is None and C("Due 2.12.16", "capital_call_notice") == (2016, "q1") and C("x 6.1.2015", "capital_call_notice") == (2015, "q2"))
o = D(kind="k1", cur_fy=2025, cur_period="q4", segments=["Taxes", "2025"], name="K-1.pdf")
check("S21 a catalog Q4 and a derived FY of the same year agree (no lane)", o["disagrees"] is None, str(o))
o = D(kind="tax_return", cur_fy=2012, segments=["Taxes", "2013", "Returns Final"], name="Fund - 2012 Federal 1065.pdf")
check("S22 a year folder against the catalog's year is not raised (filing-year folders)", o["disagrees"] is None and o["w_fy"] is None, str(o))
o = D(kind="bank_stmt", segments=["Entities - 2026-10-21", "Fund"], name="stmt.pdf")
check("S23 a full date in a grandparent folder is not used", o["w_per"] is None and o["w_fy"] is None, str(o))

check("P1 a non-period-end date on a general kind counts as PER-110 (its own veto); on a notice as PER-104",
      p.candidate(p.tokens("Cash Analysis - 2024.11.25"), "fund_analysis", ALL).rule == "PER-110"
      and p.candidate(p.tokens("Due 07.09.2021"), "capital_call_notice", ALL).rule == "PER-104"
      and p.candidate(p.tokens("Cash Analysis - 2024.11.25"), "fund_analysis", ALL - {"PER-110"}) is None)
o = D(kind="legal_agreement", segments=["Legal", "Amendments"], name="Agreement amendment 2018.09.26.doc")
check("P3 legal agreements (and amendments) are out by design: FY only", (o["w_fy"], o["w_per"]) == (2018, None), str(o))
o = D(kind=None, name="x 2023-05 summary.xlsx", active=ALL - {"PER-111"})
check("P2 PER-111 off -> a no-kind document gets the fiscal year only", (o["w_fy"], o["w_per"]) == (2023, None), str(o))

print(f"\n{sum(R)}/{len(R)} passed")
sys.exit(0 if all(R) else 1)
