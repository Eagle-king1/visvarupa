// Cloudflare Pages Function for every /api/* request, and only those: Pages builds _routes.json from this folder, so
// static pages and data never run a Function. The handler itself (MCP server, share-card redirect) is worker/index.js.
import worker from "../../worker/index.js";

export const onRequest = (context) => worker.fetch(context.request, context.env);
