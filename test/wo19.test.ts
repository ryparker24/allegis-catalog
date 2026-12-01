import { describe, expect, it } from "vitest";
import { checklistPref, checklistQuery, parseChecklistSpec, SpecError } from "@/lib/checklists";
import { LANES, parseReviewSpec, reviewQuery } from "@/lib/reviewq";

describe("CAT-WO-19 · Checklists Period filter (same key as Find)", () => {
  it("period fy = the annual rows; q1..q4 = that quarter; bound, never interpolated", () => {
    const fy = checklistQuery(parseChecklistSpec(new URLSearchParams({ rule: "K1-SET", period: "fy" })));
    expect(fy.sql).toContain("r.fiscal_year IS NOT NULL AND r.fiscal_quarter IS NULL");
    const q = checklistQuery(parseChecklistSpec(new URLSearchParams({ rule: "PCAP-Q", period: "q3" })));
    expect(q.sql).toMatch(/r\.fiscal_quarter = \$2/);
    expect(q.params).toEqual(["PCAP-Q", 3]);
    expect(q.countsSql).toContain("r.fiscal_quarter = $2");          // the counts follow the same scope
  });
  it("a fiscal-year range", () => {
    const s = parseChecklistSpec(new URLSearchParams({ rule: "PCAP-Q", fy_from: "2022", fy_to: "2024" }));
    expect([s.fyFrom, s.fyTo]).toEqual([2022, 2024]);
    const q = checklistQuery(s);
    expect(q.sql).toContain("r.fiscal_year >= $2 AND r.fiscal_year <= $3");
    expect(q.scopeParams).toEqual(["PCAP-Q", 2022, 2024]);
  });
  it("bad values are refused", () => {
    for (const bad of [{ period: "q5" } as Record<string, string>, { period: "month" }, { period: "fy'; --" }, { fy_from: "19x" }, { fy_to: "3000" }])
      expect(() => parseChecklistSpec(new URLSearchParams({ rule: "K1-SET", ...bad }))).toThrow(SpecError);
  });
  it("the remembered state keeps the period and the range", () => {
    expect(checklistPref({ rule: "PCAP-Q", period: "q2", fyFrom: 2021, fyTo: 2023 })).toMatchObject({ period: "q2", fyFrom: 2021, fyTo: 2023 });
    expect(checklistPref({ rule: "PCAP-Q", period: "x" })).toBeNull();
  });
});

describe("CAT-WO-19 · Period disagrees review lane", () => {
  it("is a whitelisted lane and the page query returns its reason codes", () => {
    expect(LANES).toContain("period_disagrees");
    const q = reviewQuery(parseReviewSpec(null, "period_disagrees"), [], 0);
    expect(q.params).toContainEqual(["period_disagrees"]);
    expect(q.sql).toContain("content_disagrees, period_disagrees");
  });
});
