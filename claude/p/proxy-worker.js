// Proxy gratuito (Cloudflare Workers) que resolve o bloqueio de CORS e cacheia 5 min.
// Deploy: dash.cloudflare.com → Workers → Create → colar este código → copiar a URL em CFG.PROXY no index.html
const UPSTREAM = "https://radarmeteorologico.com.br/api/v1/alertas?uf=RS";
export default {
  async fetch(req, env, ctx) {
    const cors = { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8" };
    if (req.method === "OPTIONS") return new Response(null, { headers: { ...cors, "Access-Control-Allow-Methods": "GET" } });
    const cache = caches.default, key = new Request(UPSTREAM);
    let res = await cache.match(key);
    if (!res) {
      const up = await fetch(UPSTREAM, { headers: { Accept: "application/json" } });
      if (!up.ok) return new Response(JSON.stringify({ erro: "upstream " + up.status }), { status: 502, headers: cors });
      res = new Response(await up.text(), { headers: { ...cors, "Cache-Control": "public, max-age=300" } });
      ctx.waitUntil(cache.put(key, res.clone()));
    }
    return new Response(res.body, { headers: cors });
  }
};
