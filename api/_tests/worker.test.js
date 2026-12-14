// The Cloudflare Worker (worker/index.js) against the compiled data, with a stand-in for its ASSETS binding.
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, test } from "node:test";

const DATA = process.env.VISVARUPA_DATA_DIR ?? fileURLToPath(new URL("../../web/public/data", import.meta.url));
const HAVE_DATA = existsSync(join(DATA, "api-index.json"));
const { default: worker } = await import("../../worker/index.js");

const SITE = "https://visvarupa.example";
const SHELL = `<!doctype html><html><head><title>Viśvarūpa</title><meta property="og:title" content="site" /></head><body></body></html>`;
const MAP = { pages: ["cosmos"], packs: { gita: "bhagavad-gita", mbh: "mahabharata" }, corpora: { bg: "bhagavad-gita", mbh: "mahabharata" } };
const html = () => new Response(SHELL, { headers: { "content-type": "text/html; charset=utf-8" } });
const env = {
  SITE_URL: SITE,
  ASSETS: {
    async fetch(req) {
      const p = new URL(req.url).pathname;
      if (p === "/og/map.json") return Response.json(MAP);
      if (p.startsWith("/data/")) {
        try {
          return new Response(await readFile(join(DATA, ...p.slice(6).split("/"))), { headers: { "content-type": "application/json" } });
        } catch {
          return html(); // the asset layer's SPA fallback
        }
      }
      return html();
    },
  },
};
const call = (path, init = {}) => worker.fetch(new Request(`${SITE}${path}`, init), env);

describe("/api/og redirects to a pre-rendered card", () => {
  for (const [qs, card] of [
    ["", "home"], ["type=page&page=cosmos", "page-cosmos"], ["type=pack&slug=mahabharata", "pack-mahabharata"],
    ["type=verse&locus=bg:2.19", "pack-bhagavad-gita"], ["type=entity&id=mbh:person/bhishma", "pack-mahabharata"],
    ["type=chain&id=mbh:chain-001", "pack-mahabharata"], ["type=hub&id=canon:concept/maya", "home"], ["type=pack&slug=nope", "home"],
  ]) {
    test(`?${qs || "(none)"} → ${card}`, async () => {
      const r = await call(`/api/og?${qs}`);
      assert.equal(r.status, 302);
      assert.equal(r.headers.get("location"), `${SITE}/og/${card}.png`);
    });
  }
});

describe("routing", () => {
  test("unknown /api and missing static files are 404s, never the SPA shell", async () => {
    assert.equal((await call("/api/nope")).status, 404);
    assert.equal((await call("/data/nope/missing.json")).status, 404);
    assert.equal((await call("/_vercel/insights/script.js")).status, 404);
  });

  test("a person (any non-bot agent) on an app path gets the untouched shell", async () => {
    const r = await call("/explore/mahabharata", { headers: { "user-agent": "Mozilla/5.0 Firefox/140.0" } });
    assert.equal(r.status, 200);
    assert.equal(await r.text(), SHELL);
  });
});

describe("with compiled data", { skip: !HAVE_DATA && "run `uv run visvarupa compile` first" }, () => {
  test("a link-preview bot gets the route's own share tags", async () => {
    const r = await call("/explore/mahabharata/focus/mbh%3Aperson%2Fbhishma", { headers: { "user-agent": "WhatsApp/2.23" } });
    const page = await r.text();
    assert.match(page, /<title>Bhīṣma · Mahābhārata/);
    assert.match(page, new RegExp(`og:image" content="${SITE}/api/og\\?type=entity`));
  });

  test("/api/mcp answers tools/list and a search with canonical links", async () => {
    const post = (body) => call("/api/mcp", { method: "POST", headers: { "content-type": "application/json", accept: "application/json, text/event-stream" }, body: JSON.stringify(body) });
    const list = await (await post({ jsonrpc: "2.0", id: 1, method: "tools/list" })).json();
    assert.ok(list.result.tools.some((t) => t.name === "search_canon"));
    const hit = await (await post({ jsonrpc: "2.0", id: 2, method: "tools/call", params: { name: "search_canon", arguments: { query: "Karna" } } })).json();
    assert.ok(!hit.error, JSON.stringify(hit.error));
    assert.ok(JSON.stringify(hit.result).includes(SITE));
  });
});
