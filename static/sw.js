/* Swansetu web app service worker: the app shell loads fast and opens offline; live data (/api) always comes from
   the network. Scope: /app */
const CACHE = 'swansetu-app-v38';
const SHELL = ['/app', '/static/style.css?v=38', '/static/js/icons.js?v=38', '/static/js/core.js?v=38', '/static/js/charts.js?v=38',
  '/static/js/patient.js?v=38', '/static/js/rider.js?v=38', '/static/js/lab.js?v=38', '/static/js/dist.js?v=38',
  '/static/js/admin.js?v=38', '/static/js/support.js?v=38', '/static/js/health.js?v=38', '/static/js/v5.js?v=38', '/static/js/v6.js?v=38', '/static/js/v7.js?v=38', '/static/js/v8.js?v=38', '/static/js/v9.js?v=38', '/static/js/v10.js?v=38', '/static/vendor/leaflet/leaflet.js',
  '/static/vendor/leaflet/leaflet.css', '/static/fonts/inter-latin-wght-normal.woff2', '/static/fonts/inter-latin-ext-wght-normal.woff2', '/static/icon.svg', '/static/icon-512.png', '/static/brand/mark.svg?v=1',
  '/static/brand/logo-full.svg?v=1'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).catch(() => null).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin || url.pathname.startsWith('/api/') || url.pathname.startsWith('/files/')) return;
  if (req.mode === 'navigate') {            // network first so a new release shows at once
    e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(CACHE).then(x => x.put('/app', c)); return r; })
      .catch(() => caches.match('/app').then(r => r || new Response('<h1>You are offline</h1><p>Connect to the internet and try again.</p>',
        { headers: { 'Content-Type': 'text/html' } }))));
    return;
  }
  if (url.pathname.startsWith('/static/')) { // cached copy now, refreshed in the background
    e.respondWith(caches.match(req).then(hit => {
      const net = fetch(req).then(r => { if (r.ok) { const c = r.clone(); caches.open(CACHE).then(x => x.put(req, c)); } return r; })
        .catch(() => hit);
      return hit || net;
    }));
  }
});
