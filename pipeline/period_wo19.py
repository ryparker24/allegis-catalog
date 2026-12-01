r"""
CAT-WO-19 · fiscal period on Finance documents (broad sweep 1). Rulings R-069..R-074 (proposed; final when Ryan clears the
dry run - vetoes only). Rules PER-070, PER-073, PER-074 and PER-101..PER-109 (ops.decomposition_rule, applies_to 'content',
one row per pattern family so a veto switches one off).

  py pipeline\period_wo19.py --db-url-file <url file>             # dry run: counts only, nothing written
  py pipeline\period_wo19.py --db-url-file <url file> --apply     # writes *_auto (never *_confirmed) + ops.period_check

Scope: documents with a live, non-secret, non-noise copy in the shared drive LIMITED - Finance, or in My Drive >
Confidential - RYAN and CECILIA only > Partner Portal / LP Portal / GP Portal. Never the Revver copy, never a
"Secrets and Tokens" or "ID" folder.

R-069 calendar fiscal year: FY = calendar year, Qn = calendar quarter, tax year = fiscal year (K-1s, returns, tax forms).
R-071 source order: folder path -> file name -> page 1 (CAT-WO-06 content_*) -> effective date. The first source with a year
gives the fiscal year, the first source with a period gives the period. A later source that disagrees, a period from a
different year than the fiscal year, or a catalog value that differs sends the document to the review lane "Period
disagrees" (ops.period_check.disagrees); nothing is overwritten. A person's value (*_confirmed) is never touched.
R-072 patterns (one rule per family):
  PER-101 quarter      YYYY-Qn, YYYY Qn, Qn YYYY, QnYY, Qn'YY, nQYY ("Fund Metrics 2024 Q3", "Valuation Support - Q2 2025")
  PER-102 year-month   YYYY.MM, YYYY-MM, YYYY_MM, YYYYMM, MM.YYYY, month name + year (Dec 2024, DEC2005, jun07) -> quarter
  PER-103 period end   a full date that ends a quarter (3/31, 6/30, 9/30, 12/31) -> that quarter; 12/31 -> FY or Q4 by kind
  PER-104 other date   any other full date (YYYY-MM-DD, YYYYMMDD, M.D.YY(YY), MMDDYYYY, Mon D YYYY) -> quarter of the month
  PER-105 FY / TY      FY2024, FY 24, TY2024, TY24, CY2024, "2024 Tax Return(s)" -> fiscal year, period FY
  PER-106 year end     Year End 2024, YE 2024, YE24, FYE 2024, 2024 YE -> FY (Q4 for quarterly / monthly / event kinds)
  PER-107 year folder  a folder named by a year (2024, "2024 Audit") -> fiscal year only, never a period
  PER-108 page 1       CAT-WO-06 content_period_end / content_quarter / content_fiscal_year
  PER-109 eff. date    the document's effective date (last source)
  Bare years in a FILE NAME are never used; a year range (2011 - 2020, 2025-2026) gives nothing; two different periods in
  one source (e.g. "Q4 2025 draft for Q1 2026") = ambiguous, nothing from that source.
R-070 (PER-070) annual kinds (k1, tax_return, tax_form, audited_financial_statements, pbc_request): Period = FY whenever the
  fiscal year is known; quarter / month / filing dates in their names are not used.
R-073 (PER-073) monthly kinds (bank_stmt, invoice, receipt, payroll): Period = quarter of the month; Effective date =
  month-end for statements, the invoice / receipt date (a full date) for invoices and receipts; period_end_date = month-end.
R-074 (PER-074) event kinds (capital_call_notice, distribution_notice, wire_confirmation, escrow_notice): Period = quarter of
  the event date (name, else page 1); Effective date = the full date when one is found. Undated -> blank + review lane.
Out by design (Period blank): LPA + amendments, operating agreements, side letters, subscription docs, PPMs, NDAs, W-9/W-8,
  policies, templates, formation filings, vendor contracts, legal agreements (+ amendments). Fiscal year is still filled.
PER-110 (dates on other kinds) is stored INACTIVE (2026-12-01, pending Ryan); PER-111 stays active.

Runs after every derive (apply_derive_wo02 -> nightly_step): ops.build_documents resets fiscal_year_auto /
fiscal_quarter_auto / period_type_auto / tax_year_auto from the rules each night, so this pass re-applies; the fields it
owns and build does not reset (fye_flag_auto, period_end_date_auto, effective_date_auto) are cleared again when a vetoed
rule no longer gives them (only when the value is still the one this pass wrote).
Prints codes and counts only - never a name or a path.
"""
import argparse, calendar, collections, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FINANCE_DRIVE = "LIMITED - Finance"
CONF_ROOT = "My Drive/Confidential - RYAN and CECILIA only/"
PORTALS = ("Partner Portal", "LP Portal", "GP Portal")

ANNUAL = {"k1", "tax_return", "tax_form", "audited_financial_statements", "pbc_request"}
TAX = {"k1", "tax_return", "tax_form"}
MONTHLY = {"bank_stmt", "invoice", "receipt", "payroll"}
STATEMENT = {"bank_stmt"}
EVENT = {"capital_call_notice", "distribution_notice", "wire_confirmation", "escrow_notice"}
OUT = {"lpa", "lpa_amendment", "operating_agreement", "operating_agreement_amendment", "side_letter", "subscription_agreement",
       "ppm", "nda", "w9_w8", "policy", "template", "formation_filing", "vendor_contract",
       "legal_agreement"}       # coordinator 2026-12-01: legal agreements (and their amendments: same kind) get no Period
# 12/31 means Q4 (not FY) for these: quarterly reporting kinds + monthly + event kinds
Q4_KINDS = {"capital_statement", "quarterly_report", "valuation_memo", "cap_table", "409a", "fund_analysis", "journal_import",
            "board_materials"} | MONTHLY | EVENT

RULES = [  # rule_id, ruling, family, note
    ("PER-070", "R-070", "annual", "annual kinds (k1, tax_return, tax_form, audited FS, PBC request): Period = FY when the fiscal year is known; tax year = FY"),
    ("PER-073", "R-073", "monthly", "monthly kinds: Period = quarter of the month; Effective date = month-end (statements) / the invoice or receipt date; period end = month-end"),
    ("PER-074", "R-074", "event", "event kinds: Period = quarter of the event date; Effective date = that date; undated -> blank + Period disagrees lane"),
    ("PER-101", "R-072", "quarter", "YYYY-Qn, YYYY Qn, Qn YYYY, QnYY, Qn'YY, nQYY -> that quarter"),
    ("PER-102", "R-072", "year_month", "YYYY.MM, YYYY-MM, YYYY_MM, YYYYMM, MM.YYYY, month name + year -> quarter of the month"),
    ("PER-103", "R-072", "period_end_date", "a full date ending a quarter (3/31, 6/30, 9/30, 12/31) -> that quarter; 12/31 -> FY or Q4 by kind"),
    ("PER-104", "R-072", "other_date", "any other full date on a monthly / event document -> quarter of its month (R-073 / R-074)"),
    ("PER-105", "R-072", "fy_marker", "FYYYYY, FY YY, TY YYYY, CY YYYY, 'YYYY Tax Return(s)' -> fiscal year, period FY"),
    ("PER-106", "R-072", "year_end", "Year End YYYY, YE YYYY, YEYY, FYE YYYY, YYYY YE -> FY (Q4 for quarterly / monthly / event kinds)"),
    ("PER-107", "R-072", "year_folder", "a folder named by a year -> fiscal year only, never a period"),
    ("PER-108", "R-071", "page1", "CAT-WO-06 first page: content_period_end / content_quarter / content_fiscal_year"),
    ("PER-109", "R-071", "effective_date", "the document's effective date, last source"),
    ("PER-110", "R-072", "other_date_general", "widening: any other full date on any other kind (or no kind) -> quarter of its month"),
    ("PER-111", "R-072", "no_kind_period", "documents with no kind get a Period too (off: no-kind documents get the fiscal year only)"),
]
RULE_IDS = [r[0] for r in RULES]
FOLDER_DEPTH = 2          # quarter / month / date tokens count only in the parent and grandparent folders (year folders: any depth)

# ------------------------------------------------------------------ pure (unit-tested)
_Y = r"(199\d|20[0-3]\d)"                       # 1990-2039
_YY = r"(\d{2})"
_M = r"(0?[1-9]|1[0-2])"
_M2 = r"(0[1-9]|1[0-2])"
_D = r"(0?[1-9]|[12]\d|3[01])"
_D2 = r"(0[1-9]|[12]\d|3[01])"
_S = r"[-_. ]"
_MON = (r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?"
        r"|nov(?:ember)?|dec(?:ember)?)")
MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
NB = r"(?<![0-9])"          # no digit before
NA = r"(?![0-9])"           # no digit after
NL = r"(?<![A-Za-z])"       # no letter before
NLA = r"(?![A-Za-z])"       # no letter after

# (kind, regex) in precedence order: an earlier match claims its characters
PATTERNS = [
    ("range", re.compile(NB + _Y + r"\s*[-–]\s*" + _Y + NA)),
    ("date_ymd", re.compile(NB + _Y + r"([-_. ])" + _M + r"\2" + _D + NA)),
    ("date_ymd8", re.compile(NB + _Y + _M2 + _D2 + NA)),
    ("date_mdy", re.compile(r"(?<![0-9.])" + _M + r"([-_./])" + _D + r"\2" + r"(\d{4}|\d{2})" + NA)),
    ("date_mdy8", re.compile(NB + _M2 + _D2 + _Y + NA)),
    ("date_mon", re.compile(r"(?i)" + NL + _MON + r"\.?\s+" + _D + r",?\s+" + _Y + NA)),
    ("q_yq", re.compile(r"(?i)" + NB + _Y + r"[-_ ]?Q([1-4])" + NA)),
    ("q_qy", re.compile(r"(?i)" + r"(?<![A-Za-z0-9])Q([1-4])[-_ ]?" + _Y + NA)),
    ("q_qyy", re.compile(r"(?i)" + r"(?<![A-Za-z0-9])Q([1-4])[-_ ']?" + _YY + NA)),
    ("q_nq", re.compile(r"(?i)" + NB + r"([1-4])Q[-_ ']?" + r"(\d{4}|\d{2})" + NA)),
    ("ym_ym", re.compile(NB + _Y + _S + _M + NA + r"(?!" + _S + r"\d)")),
    ("ym_ym6", re.compile(NB + _Y + _M2 + NA)),
    ("ym_my", re.compile(r"(?<![0-9.])(?<![0-9][-_./])" + _M + r"[-_.]" + _Y + NA)),
    ("ym_mon", re.compile(r"(?i)" + NL + _MON + r"[-_ .,']*" + _Y + NA)),
    ("ym_mon2", re.compile(r"(?i)" + NL + _MON + _YY + NA)),
    ("ye", re.compile(r"(?i)" + NL + r"(?:year[- ]?end(?:ed|ing)?|fye|ye)[-_ ]*" + r"(\d{4}|\d{2})" + NA)),
    ("ye_post", re.compile(r"(?i)" + NB + _Y + r"[-_ ]*(?:ye|year[- ]end)" + NLA)),
    ("fy", re.compile(r"(?i)" + NL + r"(?:fy|ty|cy)[-_ ]?" + r"(\d{4}|\d{2})" + NA)),
    ("fy_tax", re.compile(r"(?i)" + NB + _Y + r"[-_ ]+tax[-_ ]returns?" + NLA)),
]
YEAR_FOLDER = re.compile(r"(?i)^\s*" + _Y + r"(?:\s*$|\s+[A-Za-z&])")


def _yy(s):
    """a 2- or 4-digit year -> int in 1990..2039, else None"""
    if s is None:
        return None
    y = int(s)
    if len(s) == 2:
        y = 2000 + y if y <= 39 else (1900 + y if y >= 90 else None)
    return y if y is not None and 1990 <= y <= 2039 else None


def _date(y, m, d):
    try:
        return datetime.date(y, m, d)
    except (TypeError, ValueError):
        return None


def q_of(month):
    return (month - 1) // 3 + 1


def month_end(y, m):
    return datetime.date(y, m, calendar.monthrange(y, m)[1])


def q_end(y, q):
    return month_end(y, q * 3)


def is_q_end(d):
    return (d.month, d.day) in ((3, 31), (6, 30), (9, 30), (12, 31))


class Tok:
    """one period token found in a text: family rule, year, quarter, month, full date, the matched text (a date / period
    string by construction - the patterns never capture words)."""
    __slots__ = ("rule", "y", "q", "m", "d", "fy", "text")

    def __init__(self, rule, y, q=None, m=None, d=None, fy=False, text=""):
        self.rule, self.y, self.q, self.m, self.d, self.fy, self.text = rule, y, q, m, d, fy, text

    def __repr__(self):
        return f"Tok({self.rule},{self.y},q={self.q},m={self.m},d={self.d},fy={self.fy},{self.text!r})"


def tokens(text, folder=False):
    """all period tokens in one file name or folder segment, earliest pattern first, non-overlapping."""
    if not text:
        return []
    if not folder:
        text = re.sub(r"\.(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]{1,5}$", "", text)   # an extension has a letter (".2021" is not one)
    taken = [False] * len(text)
    out = []
    for kind, rx in PATTERNS:
        for m in rx.finditer(text):
            a, b = m.span()
            if any(taken[a:b]):
                continue
            t = _tok(kind, m)
            if t is False:
                continue
            for i in range(a, b):
                taken[i] = True
            if t is not None:
                t.text = m.group(0).strip()
                out.append(t)
    if folder and not out:
        m = YEAR_FOLDER.match(text)
        if m:
            out.append(Tok("PER-107", int(m.group(1)), text=m.group(1)))
    return out


def _tok(kind, m):
    """-> Tok, None (claims the span, gives nothing: a year range) or False (not a token: does not claim)"""
    g = m.groups()
    if kind == "range":
        return None
    if kind == "date_ymd":
        d = _date(int(g[0]), int(g[2]), int(g[3]))
    elif kind == "date_ymd8":
        d = _date(int(g[0]), int(g[1]), int(g[2]))
    elif kind == "date_mdy":
        y = _yy(g[3])
        if len(g[0]) == 1 and len(g[2]) == 1 and len(g[3]) == 2:    # 4.3.14 reads as a section number, not a date
            return False
        d = _date(y, int(g[0]), int(g[2])) if y else None
    elif kind == "date_mdy8":
        d = _date(int(g[2]), int(g[0]), int(g[1]))
    elif kind == "date_mon":
        d = _date(int(g[2]), MONTHS[g[0][:3].lower()], int(g[1]))
    else:
        d = None
    if kind.startswith("date"):
        if d is None:
            return False
        return Tok("PER-103" if is_q_end(d) else "PER-104", d.year, q_of(d.month), d.month, d)
    if kind == "q_yq":
        return Tok("PER-101", int(g[0]), int(g[1]))
    if kind in ("q_qy", "q_qyy"):
        y = _yy(g[1]); return Tok("PER-101", y, int(g[0])) if y else False
    if kind == "q_nq":
        y = _yy(g[1]); return Tok("PER-101", y, int(g[0])) if y else False
    if kind == "ym_ym":
        return Tok("PER-102", int(g[0]), q_of(int(g[1])), int(g[1]))
    if kind == "ym_ym6":
        return Tok("PER-102", int(g[0]), q_of(int(g[1])), int(g[1]))
    if kind == "ym_my":
        return Tok("PER-102", int(g[1]), q_of(int(g[0])), int(g[0]))
    if kind in ("ym_mon", "ym_mon2"):
        y = _yy(g[1]); mo = MONTHS[g[0][:3].lower()]
        return Tok("PER-102", y, q_of(mo), mo) if y else False
    if kind in ("ye", "ye_post"):
        y = _yy(g[0]); return Tok("PER-106", y, fy=True) if y else False
    if kind == "fy":
        y = _yy(g[0]); return Tok("PER-105", y, fy=True) if y else False
    if kind == "fy_tax":
        return Tok("PER-105", int(g[0]), fy=True)
    return False


def same_period(y1, p1, y2, p2):
    """equal, or the same year's FY and Q4 (a year-end is the fourth quarter's end)"""
    return y1 == y2 and (p1 == p2 or {p1, p2} == {"fy", "q4"})


def kind_class(kind):
    if kind in ANNUAL: return "annual"
    if kind in MONTHLY: return "monthly"
    if kind in EVENT: return "event"
    if kind in OUT: return "out"
    return "general"


class Cand:
    """what one source says: year, period ('fy' / 'q1'..'q4' / None = year only), month, date, rule, token; or ambiguous"""
    __slots__ = ("y", "p", "m", "d", "rule", "text", "ambiguous", "strong")

    def __init__(self, y=None, p=None, m=None, d=None, rule=None, text=None, ambiguous=False, strong=False):
        self.y, self.p, self.m, self.d, self.rule, self.text, self.ambiguous, self.strong = y, p, m, d, rule, text, ambiguous, strong

    def __repr__(self):
        return f"Cand({self.y},{self.p},m={self.m},d={self.d},{self.rule},{self.text!r},amb={self.ambiguous})"


def value_of(t, kind):
    """a token -> (year, period, strong) for this kind, or None when the kind does not use it"""
    cls = kind_class(kind)
    q4 = kind in Q4_KINDS
    if t.rule == "PER-107":
        return (t.y, None, False)
    if t.rule == "PER-105":
        return (t.y, "fy", False)
    if t.rule == "PER-106":
        return (t.y, "q4" if q4 else "fy", True)
    if cls == "annual":
        if t.rule == "PER-103" and t.d and (t.d.month, t.d.day) == (12, 31):
            return (t.y, "fy", True)
        return None                    # quarters / months / filing dates are not an annual document's period
    if t.rule == "PER-103" and t.d and (t.d.month, t.d.day) == (12, 31) and not q4:
        return (t.y, "fy", True)
    return (t.y, f"q{t.q}", True)


def rule_of(t, kind):
    """the rule a token counts under for this kind: a non-period-end date on a document that is not monthly / event is PER-110"""
    if t.rule == "PER-104" and kind_class(kind) not in ("monthly", "event"):
        return "PER-110"
    return t.rule


def candidate(toks, kind, active):
    """combine one source's tokens -> Cand or None. Two different strong values (or a weak year that contradicts the strong
    one) = ambiguous. A year-end 12/31 date read as FY gives way to a Q4 token of the same year."""
    vals = []
    for t in toks:
        r = rule_of(t, kind)
        if r not in active:
            continue
        if r != t.rule:
            t = Tok(r, t.y, t.q, t.m, t.d, t.fy, t.text)
        v = value_of(t, kind)
        if v is not None and v[0] is not None:
            vals.append((t, v))
    if not vals:
        return None
    strong = [(t, v) for t, v in vals if v[2]]
    weak = [(t, v) for t, v in vals if not v[2]]
    if strong:
        keys = {(v[0], v[1]) for _, v in strong}
        if len(keys) > 1:
            ys = {k[0] for k in keys}
            if len(ys) == 1 and {k[1] for k in keys} == {"fy", "q4"}:
                strong = [(t, v) for t, v in strong if v[1] == "q4"]; keys = {(v[0], "q4") for _, v in strong}
        if len(keys) > 1:
            return Cand(ambiguous=True, text="; ".join(t.text for t, _ in strong), rule=strong[0][0].rule)
        y, p = next(iter(keys))
        if any(v[0] != y for _, v in weak):
            return Cand(ambiguous=True, text="; ".join(t.text for t, _ in vals), rule=strong[0][0].rule)
        t0 = strong[0][0]
        dated = [t for t, _ in strong if t.d is not None]
        months = [t for t, _ in strong if t.m is not None]
        return Cand(y, p, m=(months[0].m if months else None), d=(dated[0].d if dated else None),
                    rule=t0.rule, text=t0.text, strong=True)
    ys = {v[0] for _, v in weak}
    if len(ys) > 1:
        return Cand(ambiguous=True, text="; ".join(t.text for t, _ in weak), rule=weak[0][0].rule)
    fyt = [t for t, v in weak if v[1] == "fy"]
    t0 = fyt[0] if fyt else weak[0][0]
    return Cand(t0.y, "fy" if fyt else None, rule=t0.rule, text=t0.text)


def folder_candidate(segments, kind, active):
    """nearest folder first; quarter / month / date tokens only within FOLDER_DEPTH levels; a year folder at any depth."""
    for depth, seg in enumerate(reversed(segments or []), 1):
        toks = tokens(seg, folder=True)
        if depth > 1:                        # a full date only in the parent folder (an export-dated folder higher up is not a period)
            toks = [t for t in toks if t.rule not in ("PER-103", "PER-104")]
        if depth > FOLDER_DEPTH:
            toks = [t for t in toks if t.rule == "PER-107"]
        c = candidate(toks, kind, active)
        if c is not None:
            return c
    return None


def content_candidate(cfy, cq, cpe, kind, active):
    if "PER-108" not in active:
        return None
    if cpe is not None:
        v = value_of(Tok("PER-103" if is_q_end(cpe) else "PER-104", cpe.year, q_of(cpe.month), cpe.month, cpe), kind)
        if v:
            return Cand(v[0], v[1], m=cpe.month, d=cpe, rule="PER-108", text="page1:period_end", strong=True)
        if cfy:
            return Cand(cfy, None, rule="PER-108", text="page1:fiscal_year")
        return None
    if cq and cfy:
        v = value_of(Tok("PER-101", cfy, cq), kind)
        return Cand(v[0], v[1], rule="PER-108", text="page1:quarter", strong=True) if v else Cand(cfy, None, rule="PER-108", text="page1:fiscal_year")
    if cfy:
        return Cand(cfy, None, rule="PER-108", text="page1:fiscal_year")
    return None


def eff_candidate(eff, kind, active):
    if "PER-109" not in active or eff is None:
        return None
    v = value_of(Tok("PER-103" if is_q_end(eff) else "PER-104", eff.year, q_of(eff.month), eff.month, eff), kind)
    if not v:
        return Cand(eff.year, None, rule="PER-109", text="effective_date")
    return Cand(v[0], v[1], m=eff.month, d=eff, rule="PER-109", text="effective_date", strong=True)


def decide(doc, active):
    """One document -> dict of what to write (only blank fields) + check record. Pure.
    doc: kind, segments, name, cfy, cq, cpe, eff (not this pass's own), cur_fy, cur_period ('fy'/'qN'/None),
         cur_eff, cur_ty, cur_pend (current values, this pass's own earlier writes removed), confirmed flags fy_c / per_c / eff_c."""
    kind = doc.get("kind")
    cls = kind_class(kind)
    srcs = [("folder", folder_candidate(doc.get("segments"), kind, active)),
            ("name", candidate(tokens(doc.get("name")), kind, active)),
            ("page1", content_candidate(doc.get("cfy"), doc.get("cq"), doc.get("cpe"), kind, active)),
            ("eff", eff_candidate(doc.get("eff"), kind, active))]
    dis, amb = [], []
    fy_src = per_src = None
    for s, c in srcs:
        if c is None:
            continue
        if c.ambiguous:
            amb.append(s); continue
        if fy_src is None and c.y is not None:
            fy_src = (s, c)
        if per_src is None and c.p is not None:
            per_src = (s, c)
    fy = fy_src[1].y if fy_src else None
    per = per_src[1].p if per_src else None
    # later sources that disagree (R-071)
    for s, c in srcs:
        if c is None or c.ambiguous:
            continue
        if fy is not None and c.y is not None and c.y != fy:
            dis.append("sources_year"); break
    for s, c in srcs:
        if c is None or c.ambiguous or per_src is None or c.p is None or s == per_src[0]:
            continue
        if not same_period(c.y, c.p, per_src[1].y, per):
            dis.append("sources_period"); break
    if per_src is not None and fy is not None and per_src[1].y != fy:
        per_src, per = None, None               # a period from another year than the fiscal year: not written
    out = dict(cls=cls, fy=fy, per=per, fy_rule=fy_src[1].rule if fy_src else None, fy_src=fy_src[0] if fy_src else None,
               fy_text=fy_src[1].text if fy_src else None, per_rule=per_src[1].rule if per_src else None,
               per_src=per_src[0] if per_src else None, per_text=per_src[1].text if per_src else None,
               w_fy=None, w_per=None, w_eff=None, w_pend=None, w_ty=None, w_pt=None, eff_rule=None, per_rule_w=None)
    cur_fy, cur_per = doc.get("cur_fy"), doc.get("cur_period")
    # catalog disagreement (never overwritten)
    if fy is not None and cur_fy is not None and fy != cur_fy and fy_src[1].strong and cls != "annual":
        dis.append("catalog_year")              # a year folder / FY marker against the catalog's year is not raised
    if fy is not None and cur_fy is not None and fy != cur_fy:
        cat_year_differs = True
    else:
        cat_year_differs = False
    final_fy = cur_fy if cur_fy is not None else fy
    if fy is not None and cur_fy is None and not doc.get("fy_c"):
        out["w_fy"] = fy
    if cls == "out" or (kind is None and "PER-111" not in active):
        per = None
        out["per"] = out["per_rule"] = out["per_src"] = out["per_text"] = None
    elif cls == "annual":
        if final_fy is not None:
            per = "fy"
            out["per"], out["per_rule"] = "fy", "PER-070"
    if per is not None and cur_per is not None and not cat_year_differs and not same_period(final_fy, per, final_fy, cur_per)             and cls != "annual":
        dis.append("catalog_period")
    per_ok = per is not None and cur_per is None and not doc.get("per_c") and "catalog_year" not in dis \
        and (cls == "annual" or (per_src is not None and per_src[1].y == final_fy))
    if per_ok:
        out["w_per"] = per
        out["per_rule_w"] = out["per_rule"]
        out["w_pt"] = "annual" if per == "fy" else ("month" if cls == "monthly" and per_src and per_src[1].m else "quarter")
    final_per = cur_per if cur_per is not None else (out["w_per"])
    # period end date
    pc = per_src[1] if per_src else None
    if final_per and final_fy and not doc.get("cur_pend") and not doc.get("pend_c"):
        if cls == "monthly" and pc is not None and pc.m and pc.y == final_fy and final_per == f"q{q_of(pc.m)}":
            out["w_pend"] = month_end(pc.y, pc.m)
        elif final_per == "fy":
            out["w_pend"] = datetime.date(final_fy, 12, 31)
        else:
            out["w_pend"] = q_end(final_fy, int(final_per[1]))
    # effective date (R-073 / R-074): only from the period's own token, when it lies in the period written / held
    in_period = pc is not None and pc.y == final_fy and final_per not in (None, "fy") and (pc.m or pc.d)         and final_per == f"q{q_of(pc.m or pc.d.month)}"
    if in_period and not doc.get("cur_eff") and not doc.get("eff_c"):
        if cls == "monthly" and "PER-073" in active:
            if kind in STATEMENT and pc.m:
                out["w_eff"], out["eff_rule"] = month_end(pc.y, pc.m), "PER-073"
            elif kind not in STATEMENT and pc.d is not None:
                out["w_eff"], out["eff_rule"] = pc.d, "PER-073"
        elif cls == "event" and "PER-074" in active and pc.d is not None:
            out["w_eff"], out["eff_rule"] = pc.d, "PER-074"
    if cls == "monthly" and "PER-073" not in active:
        out["w_eff"] = None
    # tax year (R-069)
    if kind in TAX and final_fy is not None and doc.get("cur_ty") is None and not doc.get("ty_c") and "PER-070" in active:
        out["w_ty"] = final_fy
    if cls == "annual" and "PER-070" not in active:
        out["w_per"] = out["per_rule_w"] = None; out["w_pt"] = None
        if out["w_pend"] and final_per == "fy" and cur_per is None:
            out["w_pend"] = None
    if out["w_fy"] is None and out["w_per"] is None:      # nothing blank was filled: the document is already settled
        dis = [x for x in dis if not x.startswith("sources_")]
    if cls == "event" and final_per is None and "PER-074" in active:
        dis.append("undated_event")
    if amb and final_per is None and cls not in ("out",):
        dis.append("ambiguous")
    out["disagrees"] = sorted(set(dis)) or None
    out["ambiguous_sources"] = amb or None
    return out


# ------------------------------------------------------------------ DB
DOCS_SQL = r"""
WITH s AS (
  SELECT fd.document_id, f.file_id, f.name, f.path_segments, f.folder_path, fd.file_role,
         row_number() OVER (PARTITION BY fd.document_id ORDER BY (fd.file_role = 'primary') DESC, f.file_id) rn
  FROM cat.file_document fd JOIN cat.file f ON f.file_id = fd.file_id
  WHERE f.removed_run IS NULL AND f.trashed IS NOT TRUE AND f.noise_flag IS NOT TRUE AND coalesce(f.handling, 'secret') <> 'secret'
    AND f.source_system IS DISTINCT FROM 'revver'
    AND (f.drive_name = %(fin)s
         OR f.folder_path LIKE %(pp)s OR f.folder_path LIKE %(lp)s OR f.folder_path LIKE %(gp)s
         OR f.folder_path = %(pp0)s OR f.folder_path = %(lp0)s OR f.folder_path = %(gp0)s)
    AND f.folder_path NOT ILIKE '%%Secrets and Tokens%%' AND f.folder_path !~* '(^|/)ID(/|$)')
SELECT d.document_id, coalesce(d.kind_confirmed, d.kind_auto) kind, s.name, s.path_segments, s.folder_path,
       c.content_fiscal_year, c.content_quarter, c.content_period_end,
       d.fiscal_year_auto, d.fiscal_year_confirmed, d.fiscal_quarter_auto, d.fiscal_quarter_confirmed,
       d.fye_flag_auto, d.fye_flag_confirmed, d.effective_date_auto, d.effective_date_confirmed,
       d.period_end_date_auto, d.period_end_date_confirmed, d.tax_year_auto, d.tax_year_confirmed, d.period_type_auto,
       pc.w_fye, pc.w_pend, pc.w_eff, pc.flagged_at, pc.disagrees, pc.w_fy, pc.w_q, pc.w_ty, pc.w_pt
FROM s JOIN cat.document d ON d.document_id = s.document_id
LEFT JOIN cat.doc_content_check c ON c.document_id = d.document_id AND c.content_read_at IS NOT NULL
LEFT JOIN ops.period_check pc ON pc.document_id = d.document_id
WHERE s.rn = 1
"""


def scope_params():
    return dict(fin=FINANCE_DRIVE, pp=CONF_ROOT + "Partner Portal/%", lp=CONF_ROOT + "LP Portal%/%", gp=CONF_ROOT + "GP Portal%/%",
                pp0=CONF_ROOT + "Partner Portal", lp0=CONF_ROOT + "LP Portal (Published Docs)", gp0=CONF_ROOT + "GP Portal")


def active_rules(cur):
    """the newest version of each PER-0xx/1xx rule of this order; a rule missing from the table counts as active (tests)."""
    act = set(RULE_IDS)
    if cur is None:
        return act
    cur.execute("""SELECT DISTINCT ON (rule_id) rule_id, active FROM ops.decomposition_rule
                   WHERE rule_id = ANY(%s) ORDER BY rule_id, version DESC""", (RULE_IDS,))
    for rid, a in cur.fetchall():
        if not a:
            act.discard(rid)
    return act


def segments_of(path_segments, folder_path):
    segs = list(path_segments or []) or [s for s in (folder_path or "").split("/") if s]
    return segs[1:] if segs else segs           # drop the drive / My Drive root


def load_docs(cur):
    cur.execute(DOCS_SQL, scope_params())
    docs = []
    for r in cur.fetchall():
        (did, kind, name, segs, fpath, cfy, cq, cpe, fya, fyc, fqa, fqc, fyea, fyec, effa, effc, pea, pec, tya, tyc, pta,
         w_fye, w_pend, w_eff, flagged_at, prev_dis, w_fy, w_q, w_ty, w_pt) = r
        fya = None if (w_fy is not None and fya == w_fy) else fya
        fqa = None if (w_q is not None and fqa == w_q) else fqa
        tya = None if (w_ty is not None and tya == w_ty) else tya
        pta = None if (w_pt is not None and pta == w_pt) else pta
        # this pass's own earlier writes on the fields build_documents does not reset are not "current" values
        fye_a = None if (w_fye and fyea) else fyea
        pend_a = None if (w_pend is not None and pea == w_pend) else pea
        eff_a = None if (w_eff is not None and effa == w_eff) else effa
        fq = fqc if fqc is not None else fqa
        fye = fyec if fyec is not None else fye_a
        cur_per = f"q{fq}" if fq is not None else ("fy" if fye else None)
        docs.append(dict(document_id=did, kind=kind, name=name, segments=segments_of(segs, fpath),
                         cfy=cfy, cq=cq, cpe=cpe, eff=(effc if effc is not None else eff_a),
                         cur_fy=fyc if fyc is not None else fya, cur_period=cur_per,
                         cur_eff=effc if effc is not None else eff_a, cur_pend=pec if pec is not None else pend_a,
                         cur_ty=tyc if tyc is not None else tya, fy_c=fyc is not None, per_c=(fqc is not None or fyec is not None),
                         eff_c=effc is not None, pend_c=pec is not None, ty_c=tyc is not None, pt=pta,
                         own=dict(fye=bool(w_fye), pend=w_pend, eff=w_eff), flagged_at=flagged_at, prev_dis=prev_dis,
                         raw=dict(fya=fya, fqa=fqa, fyea=fyea, effa=effa, pea=pea, tya=tya)))
    return docs


def run(conn, apply=False, log=print, docs=None, active=None):
    """the whole pass; returns (counters, results per document). Commits when apply."""
    cur = conn.cursor()
    cur.execute("SELECT to_regclass('ops.period_check') IS NOT NULL")
    if not cur.fetchone()[0]:
        log("period (CAT-WO-19): ops.period_check missing - migration 019 not applied; skipped"); return collections.Counter(), {}
    active = active_rules(cur) if active is None else active
    docs = load_docs(cur) if docs is None else docs
    c = collections.Counter()
    res = {}
    for d in docs:
        o = decide(d, active)
        res[d["document_id"]] = o
        c["docs"] += 1
        for k in ("w_fy", "w_per", "w_eff", "w_pend", "w_ty"):
            if o[k] is not None: c[k] += 1
        if o["w_per"]: c[f"period_rule:{o['per_rule_w']}"] += 1
        if o["w_fy"] is not None: c[f"fy_rule:{o['fy_rule']}"] += 1
        if o["w_eff"]: c[f"eff_rule:{o['eff_rule']}"] += 1
        for x in o["disagrees"] or []: c[f"disagrees:{x}"] += 1
        if o["disagrees"]: c["disagrees_docs"] += 1
    log(f"period (CAT-WO-19): {c['docs']:,} scope documents; writes: FY {c['w_fy']:,}, Period {c['w_per']:,}, effective date "
        f"{c['w_eff']:,}, period end {c['w_pend']:,}, tax year {c['w_ty']:,}; Period disagrees {c['disagrees_docs']:,}"
        f"{'' if apply else ' (DRY RUN: nothing written)'}")
    if not apply:
        return c, res
    rows = []
    for d in docs:
        o = res[d["document_id"]]
        p = o["w_per"]
        rows.append((d["document_id"], o["w_fy"], int(p[1]) if p and p != "fy" else None, p == "fy" if p else None, o["w_pend"],
                     o["w_eff"], o["w_ty"], o["w_pt"], o["fy"], o["per"], o["fy_rule"], o["per_rule"] if o["per"] else None,
                     o["fy_src"], o["per_src"], o["fy_text"], o["per_text"] if o["per"] else None, o["eff_rule"], o["disagrees"]))
    cur.execute("""CREATE TEMP TABLE IF NOT EXISTS _per (document_id bigint, w_fy int, w_q smallint, w_fye boolean, w_pend date,
                   w_eff date, w_ty int, w_pt text, fy int, period text, fy_rule text, period_rule text, fy_source text,
                   period_source text, fy_token text, period_token text, eff_rule text, disagrees text[]) ON COMMIT DROP""")
    cur.execute("TRUNCATE _per")
    with cur.copy("COPY _per FROM STDIN") as cp:
        cp.set_types(["int8", "int4", "int2", "bool", "date", "date", "int4", "text", "int4", "text", "text", "text", "text", "text",
                      "text", "text", "text", "text[]"])
        for r in rows:
            cp.write_row(r)
    # undo this pass's own earlier writes that no longer hold (only where the value is still the one it wrote)
    cur.execute("""UPDATE cat.document d SET fye_flag_auto = NULL, updated_at = now() FROM ops.period_check pc
                   LEFT JOIN _per p ON p.document_id = pc.document_id
                   WHERE d.document_id = pc.document_id AND pc.w_fye AND d.fye_flag_auto AND p.w_fye IS NOT TRUE""")
    c["undo_fye"] = cur.rowcount
    cur.execute("""UPDATE cat.document d SET period_end_date_auto = NULL, updated_at = now() FROM ops.period_check pc
                   LEFT JOIN _per p ON p.document_id = pc.document_id
                   WHERE d.document_id = pc.document_id AND pc.w_pend IS NOT NULL AND d.period_end_date_auto = pc.w_pend
                     AND p.w_pend IS DISTINCT FROM pc.w_pend""")
    c["undo_pend"] = cur.rowcount
    cur.execute("""UPDATE cat.document d SET effective_date_auto = NULL, updated_at = now() FROM ops.period_check pc
                   LEFT JOIN _per p ON p.document_id = pc.document_id
                   WHERE d.document_id = pc.document_id AND pc.w_eff IS NOT NULL AND d.effective_date_auto = pc.w_eff
                     AND p.w_eff IS DISTINCT FROM pc.w_eff""")
    c["undo_eff"] = cur.rowcount
    for col, wcol in (("fiscal_year_auto", "w_fy"), ("fiscal_quarter_auto", "w_q"), ("tax_year_auto", "w_ty"), ("period_type_auto", "w_pt")):
        cur.execute(f"""UPDATE cat.document d SET {col} = NULL, updated_at = now() FROM ops.period_check pc
                        LEFT JOIN _per p ON p.document_id = pc.document_id
                        WHERE d.document_id = pc.document_id AND pc.{wcol} IS NOT NULL AND d.{col} = pc.{wcol}
                          AND p.{wcol} IS DISTINCT FROM pc.{wcol}""")
        c[f"undo_{wcol}"] = cur.rowcount
    # fill blanks only, never a person's value
    cur.execute("""UPDATE cat.document d SET fiscal_year_auto = p.w_fy, updated_at = now() FROM _per p
                   WHERE d.document_id = p.document_id AND p.w_fy IS NOT NULL AND d.fiscal_year_confirmed IS NULL
                     AND d.fiscal_year_auto IS NULL""")
    cur.execute("""UPDATE cat.document d SET fiscal_quarter_auto = p.w_q, updated_at = now() FROM _per p
                   WHERE d.document_id = p.document_id AND p.w_q IS NOT NULL AND d.fiscal_quarter_confirmed IS NULL
                     AND d.fye_flag_confirmed IS NULL AND d.fiscal_quarter_auto IS NULL AND d.fye_flag_auto IS NOT TRUE""")
    cur.execute("""UPDATE cat.document d SET fye_flag_auto = true, updated_at = now() FROM _per p
                   WHERE d.document_id = p.document_id AND p.w_fye AND d.fiscal_quarter_confirmed IS NULL
                     AND d.fye_flag_confirmed IS NULL AND d.fiscal_quarter_auto IS NULL AND d.fye_flag_auto IS NOT TRUE""")
    cur.execute("""UPDATE cat.document d SET period_type_auto = p.w_pt, updated_at = now() FROM _per p
                   WHERE d.document_id = p.document_id AND p.w_pt IS NOT NULL AND d.period_type_confirmed IS NULL
                     AND (d.period_type_auto IS NULL OR d.period_type_auto = 'range') AND d.period_type_auto IS DISTINCT FROM p.w_pt""")
    cur.execute("""UPDATE cat.document d SET period_end_date_auto = p.w_pend, updated_at = now() FROM _per p
                   WHERE d.document_id = p.document_id AND p.w_pend IS NOT NULL AND d.period_end_date_confirmed IS NULL
                     AND d.period_end_date_auto IS NULL""")
    cur.execute("""UPDATE cat.document d SET effective_date_auto = p.w_eff, updated_at = now() FROM _per p
                   WHERE d.document_id = p.document_id AND p.w_eff IS NOT NULL AND d.effective_date_confirmed IS NULL
                     AND d.effective_date_auto IS NULL""")
    cur.execute("""UPDATE cat.document d SET tax_year_auto = p.w_ty, updated_at = now() FROM _per p
                   WHERE d.document_id = p.document_id AND p.w_ty IS NOT NULL AND d.tax_year_confirmed IS NULL
                     AND d.tax_year_auto IS NULL""")
    # the check record (codes / period strings only); flagged_at kept while the same reasons stand
    cur.execute("""INSERT INTO ops.period_check AS pc (document_id, fy, period, fy_rule, period_rule, fy_source, period_source, fy_token,
                     period_token, eff_rule, w_fye, w_pend, w_eff, w_fy, w_q, w_ty, w_pt, disagrees, flagged_at, checked_at)
                   SELECT document_id, fy, period, fy_rule, period_rule, fy_source, period_source, fy_token, period_token, eff_rule,
                          coalesce(w_fye, false), w_pend, w_eff, w_fy, w_q, w_ty, w_pt, disagrees, CASE WHEN disagrees IS NOT NULL THEN now() END, now() FROM _per
                   ON CONFLICT (document_id) DO UPDATE SET fy = EXCLUDED.fy, period = EXCLUDED.period, fy_rule = EXCLUDED.fy_rule,
                     period_rule = EXCLUDED.period_rule, fy_source = EXCLUDED.fy_source, period_source = EXCLUDED.period_source,
                     fy_token = EXCLUDED.fy_token, period_token = EXCLUDED.period_token, eff_rule = EXCLUDED.eff_rule,
                     w_fye = EXCLUDED.w_fye, w_pend = EXCLUDED.w_pend, w_eff = EXCLUDED.w_eff, w_fy = EXCLUDED.w_fy, w_q = EXCLUDED.w_q,
                     w_ty = EXCLUDED.w_ty, w_pt = EXCLUDED.w_pt, disagrees = EXCLUDED.disagrees,
                     flagged_at = CASE WHEN EXCLUDED.disagrees IS NULL THEN NULL
                                       WHEN pc.disagrees IS NOT DISTINCT FROM EXCLUDED.disagrees AND pc.flagged_at IS NOT NULL THEN pc.flagged_at
                                       ELSE now() END,
                     checked_at = now()""")
    cur.execute("DELETE FROM ops.period_check pc WHERE NOT EXISTS (SELECT 1 FROM _per p WHERE p.document_id = pc.document_id)")
    conn.commit()
    log(f"   APPLIED (blanks only); own earlier writes cleared: FY-flag {c['undo_fye']}, quarter {c['undo_w_q']}, FY {c['undo_w_fy']}, "
        f"period end {c['undo_pend']}, eff {c['undo_eff']}")
    return c, res


def nightly_step(conn, log=print):
    """after derive (apply_derive_wo02.run): re-apply; a failure is logged and never stops the derive."""
    try:
        run(conn, apply=True, log=log)
    except Exception as e:   # noqa: BLE001 - the nightly must go on; the error class only (no data)
        conn.rollback()
        log(f"   period (CAT-WO-19) NOT run ({type(e).__name__})")


def main():
    import psycopg
    import dbguard_wo03 as dbg
    ap = argparse.ArgumentParser()
    dbg.add_args(ap)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    url = dbg.checked_url(a.db_url_file, a.release)
    with psycopg.connect(url) as conn:
        c, _ = run(conn, apply=a.apply)
        for k, n in sorted(c.items()):
            print(f"  {k:<36} {n:>8,}")


if __name__ == "__main__":
    main()
