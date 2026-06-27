import { describe, expect, it } from "vitest";
import fs from "node:fs";

const html = fs.readFileSync("frontend/index.html", "utf8").toLowerCase();

describe("navigation quality", () => {
  it("does not show raw icon keys as visible nav text", () => {
    for (const key of ["grid", "plug", "target", "pulse", "compass", "shield", "radar"]) {
      expect(html).not.toContain(`>${key}<`);
    }
  });
});

