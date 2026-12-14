// Viśvarūpa's edge handler on Cloudflare (free plan), mounted by functions/api/[[path]].js on Cloudflare Pages.
// Cloudflare serves web/dist as static files WITHOUT running this code: static requests are free, unlimited and never
// count against the daily Functions quota, and any path that matches no file gets index.html (SPA fallback). This runs
// only for /api/* — the MCP server and the share-card redirect — so if that quota ever runs out, only /api/* fails and
// the site itself stays up.
// Link-preview bots: the branch below gives them route-specific Open Graph tags, but only for app paths routed to it
// (e.g. a functions/explore/[[path]].js), and then every hard navigation to those paths counts against the quota too.
// The canon lives in the deployment's own assets (web/dist/data), read through the ASSETS binding: no network hop.
import { Canon } from "../api/_lib/canon.js";
import { handleMcp } from "../api/_lib/mcp.js";
import { injectMeta, routeMeta } from "../api/_lib/meta.js";

const BOT = /facebookexternalhit|Facebot|Twitterbot|LinkedInBot|Discordbot|Slackbot|Slack-ImgProxy|TelegramBot|WhatsApp|Pinterestbot|redditbot|Applebot|SkypeUriPreview|Embedly|Iframely|vkShare|Mastodon|Bluesky|Googlebot|bingbot|DuckDuckBot/i;
const NOT_APP = /^\/(api|data|assets|build|og|_vercel)(\/|$)/; // never the SPA shell: a miss here is a real 404
const CACHE_MAX = 800; // parsed shards kept per isolate (FIFO)

const site = (env, request) => String(env.SITE_URL || new URL(request.url).origin).replace(/\/$/, "");
const asset = (env, request, path) => env.ASSETS.fetch(new Request(new URL(path, request.url), { headers: { accept: "*/*" } }));

let canonP = null;
function getCanon(env, request) {
  if (!canonP) {
    canonP = (async () => {
      const cache = new Map();
      const load = (rel) => {
        let p = cache.get(rel);
        if (!p) {
          p = (async () => {
            if (rel.split("/").includes("..")) return null;
            const r = await asset(env, request, `/data/${rel}`);
            if (r.status === 404 || (r.headers.get("content-type") ?? "").includes("text/html")) return null; // SPA shell ≠ shard
            if (!r.ok) throw new Error(`data/${rel}: HTTP ${r.status}`);
            return r.json();
          })();
          p.catch(() => cache.delete(rel));
          cache.set(rel, p);
          if (cache.size > CACHE_MAX) cache.delete(cache.keys().next().value);
        }
        return p;
      };
      const ix = await load("api-index.json");
      if (!ix) throw new Error("api-index.json not found in this deployment: run `uv run visvarupa compile`");
      return new Canon(ix, load, { site: site(env, request) });
    })();
    canonP.catch(() => { canonP = null; });
  }
  return canonP;
}

// /api/og?type=…: share cards are pre-rendered at build time (web/scripts/prerender-og.mjs → /og/*.png); answer with
// the closest one. A verse, entity or chain gets its Sacred Text's card; a hub or anything unknown gets the home card.
let ogMapP = null;
async function ogCard(env, request) {
  ogMapP ??= asset(env, request, "/og/map.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const map = (await ogMapP) ?? { pages: [], packs: {}, corpora: {} };
  if (!map.pages.length) ogMapP = null;
  const q = new URL(request.url).searchParams;
  const type = q.get("type") || "home";
  const head = (s) => String(q.get(s) ?? "").split(":")[0];
  const slugs = new Set(Object.values(map.packs));
  let name = "home";
  if (type === "page" && map.pages.includes(q.get("page"))) name = `page-${q.get("page")}`;
  else if (type === "pack" && slugs.has(q.get("slug"))) name = `pack-${q.get("slug")}`;
  else if (type === "verse" && map.corpora[head("locus")]) name = `pack-${map.corpora[head("locus")]}`;
  else if ((type === "entity" || type === "chain") && map.packs[head("id")]) name = `pack-${map.packs[head("id")]}`;
  return new Response(null, {
    status: 302,
    headers: { location: new URL(`/og/${name}.png`, request.url).href, "cache-control": "public, max-age=86400", "access-control-allow-origin": "*" },
  });
}

async function shareMeta(env, request) {
  const url = new URL(request.url);
  const [canon, html] = await Promise.all([getCanon(env, request), asset(env, request, "/").then((r) => r.text())]);
  const meta = await routeMeta(canon, url.pathname, url.searchParams);
  return new Response(injectMeta(html, meta), {
    headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=0, s-maxage=3600", "x-robots-tag": "all" },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;
    if (path === "/api/mcp" || path === "/api/mcp/") return handleMcp(request, (req) => getCanon(env, req ?? request));
    if (path === "/api/og") return ogCard(env, request);
    if (path.startsWith("/api/") || path === "/api") {
      return new Response(JSON.stringify({ error: `No such endpoint: ${path}`, endpoints: ["/api/mcp", "/api/og"] }), {
        status: 404, headers: { "content-type": "application/json; charset=utf-8", "access-control-allow-origin": "*" },
      });
    }
    if (NOT_APP.test(path)) return new Response("Not found", { status: 404, headers: { "content-type": "text/plain; charset=utf-8" } });
    const get = request.method === "GET" || request.method === "HEAD";
    if (get && BOT.test(request.headers.get("user-agent") ?? "")) {
      try {
        return await shareMeta(env, request);
      } catch {
        /* the plain shell below still carries the site-wide tags */
      }
    }
    return asset(env, request, "/"); // the SPA shell for any other app path routed here
  },
};
