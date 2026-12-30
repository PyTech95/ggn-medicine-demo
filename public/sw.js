/* network first, copy kept for days without internet */
const C='gs-4ce6ebe0',F=['./','index.html','login.html','app.html','site.css','app.css','core.js','am.js','draw.js','site.js','app.js','icons.svg','icon.svg','tibeb.svg','hg.woff2','et.woff2'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin||r.headers.has('range'))return;e.respondWith(fetch(r).then(x=>{if(x.ok&&x.type==='basic'&&x.status===200&&!/\.(mp4|pdf)$/.test(u.pathname)){const y=x.clone();caches.open(C).then(c=>c.put(r,y))}return x}).catch(()=>caches.match(r,{ignoreSearch:true})))});
