/* Help and phone numbers open without a connection. Fresh pages first, saved ones if there is none. */
const V='ba-1',K=['index.html','repair.html','my.html','rent.html','help.html','homes.html','garages.html','style.css','at.woff2','ax.woff2','core.js','data.js','lib.js','app.js','icon.svg'];
addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(K)).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin||u.pathname.endsWith('.mp4'))return;e.respondWith(fetch(e.request).then(r=>{if(r.ok&&r.status===200){const c=r.clone();caches.open(V).then(k=>k.put(u.origin+u.pathname,c))}return r}).catch(async()=>await caches.match(u.origin+u.pathname)||(e.request.mode==='navigate'?caches.match('index.html'):Response.error())))});
