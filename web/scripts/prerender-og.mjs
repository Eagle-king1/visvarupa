// Pre-render the share cards that Cloudflare serves as static files (the free Workers plan allows ~10 ms of CPU per
// request, far too little to draw a PNG live). Cards drawn: home, every fixed page (PAGES) and every Sacred Text.
// worker/index.js answers /api/og?… with a redirect to the closest of these: a verse, entity or chain → its text's card.
//   node web/scripts/prerender-og.mjs [outDir]        (default web/dist/og; data from VISVARUPA_DATA_DIR or web/public/data)
import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { getCanon } from "../../api/_lib/data.js";
import { renderOgPng } from "../../api/_lib/ogcard.js";
import { cardFor, homeCard } from "../../api/_lib/ogspec.js";
import { PAGES } from "../../api/_lib/pages.js";

const out = process.argv[2] ?? join("web", "dist", "og");
await mkdir(out, { recursive: true });
const canon = await getCanon();

const jobs = [["home", homeCard(canon)]];
for (const page of Object.keys(PAGES)) jobs.push([`page-${page}`, await cardFor(canon, new URLSearchParams({ type: "page", page }))]);
for (const p of canon.packs) jobs.push([`pack-${p.slug}`, await cardFor(canon, new URLSearchParams({ type: "pack", slug: p.slug }))]);

for (const [name, card] of jobs) {
  if (!card) throw new Error(`prerender-og: no card for ${name}`);
  await writeFile(join(out, `${name}.png`), await renderOgPng(card));
}

// what the Worker needs to pick a card without loading the 2 MB api-index.json
const map = {
  pages: Object.keys(PAGES),
  packs: Object.fromEntries(canon.packs.map((p) => [p.id, p.slug])),
  corpora: Object.fromEntries([...canon.corpusPack].map(([c, p]) => [c, p.slug])),
};
await writeFile(join(out, "map.json"), `${JSON.stringify(map)}\n`);
console.log(JSON.stringify({ out, cards: jobs.length }));
