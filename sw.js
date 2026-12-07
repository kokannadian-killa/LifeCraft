// Repeat visits: static files answer from the cache while a fresh copy is fetched.
// Navigations and /api/ stay on the network. Map cells live in IndexedDB (app.js), not here.
const CACHE = "lifecraft-static-v1";
const ASSET = /\.(?:js|css|webp|png|jpe?g|gif|svg|json|woff2?|mp3|ogg|wav)$/i;

self.addEventListener("install", () => { self.skipWaiting(); });
self.addEventListener("activate", (event) => { event.waitUntil(self.clients.claim()); });

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf("/api/") === 0) return;
  if (!ASSET.test(url.pathname)) return;
  event.respondWith(stale(req));
});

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
