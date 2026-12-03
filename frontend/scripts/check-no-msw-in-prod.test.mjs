import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { findMswInBuild } from "./check-no-msw-in-prod.mjs";

describe("check-no-msw-in-prod", () => {
  let dir;

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), "aegis-build-"));
    mkdirSync(join(dir, "assets"));
  });

  afterEach(() => rmSync(dir, { recursive: true, force: true }));

  it("build sạch thì không có vi phạm", () => {
    writeFileSync(join(dir, "index.html"), "<html><script src=\"/assets/app.js\"></script></html>");
    writeFileSync(join(dir, "assets", "app.js"), "console.log('AegiScam')");
    expect(findMswInBuild(dir)).toEqual([]);
  });

  it("phát hiện mã khởi động MSW trong bundle", () => {
    writeFileSync(join(dir, "assets", "app.js"), "const w = setupWorker(); w.start()");
    expect(findMswInBuild(dir)).toEqual([expect.stringContaining("setupWorker")]);
  });

  it("phát hiện file service worker bị copy vào build", () => {
    writeFileSync(join(dir, "mockServiceWorker.js"), "self.addEventListener('fetch', () => {})");
    expect(findMswInBuild(dir)).toEqual([expect.stringContaining("service worker")]);
  });
});
