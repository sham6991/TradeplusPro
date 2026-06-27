import { describe, expect, it } from "vitest";
import fs from "node:fs";

const html = fs.readFileSync("frontend/index.html", "utf8").toLowerCase();

describe("secret safety", () => {
  it("does not render canary credential values", () => {
    expect(html).not.toContain("sample-api-secret");
    expect(html).not.toContain("fake-access-token-never-expose");
    expect(html).not.toContain("fake-request-token");
  });
});

