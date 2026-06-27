import { describe, expect, it } from "vitest";
import fs from "node:fs";

const html = fs.readFileSync("frontend/index.html", "utf8");

describe("status badges", () => {
  it("separates operating modes and real lock status", () => {
    expect(html).toContain("CONTROLLED 1-LOT ONLY");
    expect(html).toContain("PAPER MODE");
    expect(html).toContain("BACKTEST MODE");
    expect(html).toContain("Expansion locked");
  });
});

