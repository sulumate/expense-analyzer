import { currentMonth, formatDate, formatMoney, initials } from "./format";

describe("format helpers", () => {
  it("formats Kazakhstani tenge with a readable amount", () => {
    expect(formatMoney("12500")).toContain("12,500");
  });

  it("builds initials from at most two name parts", () => {
    expect(initials("Aruzhan Student Example")).toBe("AS");
  });

  it("formats ISO dates without a timezone shift", () => {
    expect(formatDate("2026-12-06")).toContain("06");
    expect(formatDate("2026-12-06")).toContain("Dec");
  });

  it("returns a first-of-month API value", () => {
    expect(currentMonth()).toMatch(/^\d{4}-\d{2}-01$/);
  });
});
