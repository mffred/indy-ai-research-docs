// GET /api/road-projects: every road project in the city's road-closure system (the dotMaps feed behind
// roadclosures.indy.gov), trimmed to the fields /public-works/road-projects shows. Vercel's edge cache keeps a copy
// for an hour, so the page is at most about an hour behind the city's own map and the feed is hit at most once an hour.
// The feed's contact emails are dropped on purpose. If the feed is down, the page falls back to the copy saved at
// build time (/public-works/projects.json). Same shape as slim_project() in _src/public-works-data/build.py.

const FEED = "https://indianapolis-public.dotmapsapp.com/publicapi/temporal_entity/project/";
const MAX_PAGES = 20; // about 1,500 projects today, 1,000 per page

const r5 = (v) => Math.round(v * 1e5) / 1e5;
function line(g) {
  if (!g) return [];
  if (g.type === "LineString") return [g.coordinates.map(([x, y]) => [r5(x), r5(y)])];
  if (g.type === "MultiLineString") return g.coordinates.map((part) => part.map(([x, y]) => [r5(x), r5(y)]));
  return [];
}
function slim(r) {
  const a = r.attrs || {};
  const full = String(a.name || "").trim();
  const m = full.match(/^\s*([A-Z]{2}-\d{2}-\d{3}[A-Z]?)/);
  const c = r.center && r.center.coordinates;
  return {
    id: r.id, name: String(a.project_name || a.name || "").replace(/\s+/g, " ").trim(), full, no: m ? m[1] : null,
    from: a.from || "", to: a.to || "", agency: a.agency || "", start: String(r.start || "").slice(0, 10), end: String(r.end || "").slice(0, 10),
    cs: a.construction_start || "", ce: a.construction_end || "", c: c ? [r5(c[0]), r5(c[1])] : null, l: line(r.shape),
  };
}

async function fetchAll(fetchImpl = fetch) {
  const out = [];
  let url = FEED;
  for (let i = 0; url && i < MAX_PAGES; i++) {
    if (!url.startsWith("https://indianapolis-public.dotmapsapp.com/publicapi/")) break; // only ever follow the feed's own pages
    const res = await fetchImpl(url, { headers: { "User-Agent": "airesearch.myfriendfred.org road projects" } });
    if (!res.ok) throw new Error("feed answered " + res.status);
    const d = await res.json();
    (d.results || []).forEach((r) => out.push(slim(r)));
    url = d.next;
  }
  return out;
}

module.exports = async function handler(req, res) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    res.setHeader("Allow", "GET");
    res.statusCode = 405;
    return res.end();
  }
  try {
    const projects = await fetchAll();
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.setHeader("Cache-Control", "public, s-maxage=3600, stale-while-revalidate=86400");
    res.statusCode = 200;
    res.end(JSON.stringify({ fetched: new Date().toISOString(), live: true, projects }));
  } catch (e) {
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.setHeader("Cache-Control", "no-store");
    res.statusCode = 502;
    res.end(JSON.stringify({ ok: false, error: "The city's road-closure feed didn't answer." }));
  }
};
module.exports.slim = slim;
module.exports.fetchAll = fetchAll;
