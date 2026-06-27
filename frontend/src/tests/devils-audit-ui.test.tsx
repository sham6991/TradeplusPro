import { describe, expect, it } from "vitest";
import fs from "node:fs";

const html = fs.readFileSync("frontend/index.html", "utf8");

describe("devils audit UI contract", () => {
  it("contains institutional control-room sections", () => {
    expect(html).toContain("Release Candidate Control Room");
    expect(html).toContain("Connection Workflow Status");
    expect(html).toContain("Market Data Source");
    expect(html).toContain("Why / Why Not");
  });
});

