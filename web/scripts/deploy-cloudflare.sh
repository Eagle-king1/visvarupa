#!/usr/bin/env bash
# Build and deploy Viśvarūpa to Cloudflare Pages (https://visvarupa.pages.dev; config in wrangler.jsonc).
#   bash web/scripts/deploy-cloudflare.sh            build, pre-render share cards, deploy
#   bash web/scripts/deploy-cloudflare.sh --no-build reuse the current web/dist (cards are still refreshed)
# First time on a machine: `npx wrangler login`. With several Cloudflare accounts, set CLOUDFLARE_ACCOUNT_ID.
# Wrangler is pinned: from 4.12x on, `wrangler pages …` may hand a missing project over to Workers instead.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export PYTHONUTF8=1
WRANGLER="npx --yes wrangler@4.80.0"

[[ "${1:-}" == "--no-build" ]] || bash web/scripts/build.sh

# the share-card renderer (resvg + HarfBuzz) lives in the root package
[[ -d node_modules/@resvg/resvg-wasm && -d node_modules/harfbuzzjs ]] || npm ci --omit=dev --no-audit --no-fund
SITE_URL="$(node -e "const t=require('fs').readFileSync('wrangler.jsonc','utf8');console.log(t.match(/\"SITE_URL\"\\s*:\\s*\"([^\"]+)\"/)[1])")"
echo "› pre-rendering share cards for ${SITE_URL} → web/dist/og"
VISVARUPA_SITE_URL="$SITE_URL" VISVARUPA_DATA_DIR=web/dist/data node web/scripts/prerender-og.mjs web/dist/og

echo "› deploying to Cloudflare Pages"
WRANGLER_SEND_METRICS=false $WRANGLER pages deploy web/dist --project-name visvarupa --branch main --commit-dirty=true
