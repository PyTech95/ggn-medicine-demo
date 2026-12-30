/* network first, copy kept for days without internet */
const C='dk-1',F=["./","index.html","story.html","district.html","section.html","epaper.html","login.html","app.html","site.css","app.css","font.css","core.js","paper.js","map.js","site.js","login.js","app.js","icons.svg","icon.svg","ad.woff2","al.woff2","nd.woff2","nl.woff2"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin||r.headers.has('range'))return;e.respondWith(fetch(r).then(x=>{if(x.ok&&x.type==='basic'&&x.status===200&&!/\.(mp4|pdf)$/.test(u.pathname)){const y=x.clone();caches.open(C).then(c=>c.put(r,y))}return x}).catch(()=>caches.match(r,{ignoreSearch:true})))});
