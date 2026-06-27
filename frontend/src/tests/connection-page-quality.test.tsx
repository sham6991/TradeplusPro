import { describe, expect, it } from "vitest";
import fs from "node:fs";

const html = fs.readFileSync("frontend/index.html", "utf8");

describe("connection page quality", () => {
  it("contains required connection workflow cards", () => {
    for (const label of [
      "Connection Workflow Status",
      "Login Flow",
      "Instrument Master",
      "Permission Matrix",
      "Static IP",
      "Recent Events",
      "Safe Actions",
    ]) {
      expect(html).toContain(label);
    }
  });
});

