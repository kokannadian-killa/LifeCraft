// Repeat visits: versioned and /assets|/vendor answer cache-first (no background refresh).
// Other static assets stay stale-while-revalidate. Navigations and /api/ stay on the network.
// Map cells live in IndexedDB (app.js), not here.
const CACHE = "lifecraft-static-v2";
const ASSET = /\.(?:js|css|webp|png|jpe?g|gif|svg|json|woff2?|mp3|ogg|wav)$/i;

self.addEventListener("install", () => { self.skipWaiting(); });
self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.map((k) => (
      k.indexOf("lifecraft-static-") === 0 && k !== CACHE ? caches.delete(k) : Promise.resolve()
    )));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf("/api/") === 0) return;
  if (!ASSET.test(url.pathname)) return;
  const cacheFirst = url.searchParams.has("v")
    || url.pathname.indexOf("/assets/") === 0
    || url.pathname.indexOf("/vendor/") === 0;
  event.respondWith(cacheFirst ? fromCache(req) : stale(req));
});

async function fromCache(req) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(req);
  if (hit) return hit;
  try {
    const res = await fetch(req);
    if (res && res.ok) cache.put(req, res.clone());
    return res;
  } catch (e) {
    return new Response("", { status: 504 });
  }
}

async function stale(req) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(req);
  const fresh = fetch(req).then((res) => {
    if (res && res.ok) cache.put(req, res.clone());
    return res;
  }).catch(() => null);
  if (hit) return hit;
  const res = await fresh;
  return res || new Response("", { status: 504 });
}
