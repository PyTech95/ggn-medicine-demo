/* the sea chart: true coast lines from Natural Earth, turned so that the route runs across the page */
const t=require('/tmp/geo/node_modules/topojson-client'),w=require('/tmp/geo/node_modules/world-atlas/countries-10m.json');const g=t.feature(w,w.objects.countries).features.find(f=>f.properties.name==='Grenada').geometry.coordinates.map(p=>p[0]);
const A=0,K=1230,k=Math.cos(12.27*Math.PI/180);const rot=([x,y])=>{const X=(x+61.79)*k*K,Y=(y-12)*K;return[X*Math.cos(A)-Y*Math.sin(A),-(X*Math.sin(A)+Y*Math.cos(A))]};
const O=[170,690],p=c=>{const[x,y]=rot(c);return[(x+O[0]).toFixed(1),(y+O[1]).toFixed(1)]};
const smooth=r=>{const q=r.slice(0,-1).map(p).map(a=>a.map(Number)),n=q.length;let d='';for(let i=0;i<n;i++){const a=q[i],b=q[(i+1)%n],m=[(a[0]+b[0])/2,(a[1]+b[1])/2];d+=i?`Q${a} ${m.map(v=>v.toFixed(1))}`:`M${m.map(v=>v.toFixed(1))}`}const a=q[0],b=q[1%n];return d+`Q${q[0]} ${[(a[0]+b[0])/2,(a[1]+b[1])/2].map(v=>v.toFixed(1))}Z`};
const land=g.map(smooth),pts={gre:[-61.752,12.049],car:[-61.489,12.456],hil:[-61.459,12.483],pma:[-61.388,12.517]};const P=Object.fromEntries(Object.entries(pts).map(([a,b])=>[a,p(b).map(Number)]));
const route=[[-61.752,12.049],[-61.79,12.1],[-61.775,12.18],[-61.70,12.27],[-61.56,12.39],[-61.489,12.456]].map(p).map(a=>a.map(Number)),r2=[pts.hil,[-61.45,12.52],[-61.40,12.53],pts.pma].map(p).map(a=>a.map(Number));
const cat=q=>{let d='M'+q[0];for(let i=0;i<q.length-1;i++){const a=q[i-1]||q[i],b=q[i],c=q[i+1],e=q[i+2]||c;d+=`C${[b[0]+(c[0]-a[0])/6,b[1]+(c[1]-a[1])/6].map(v=>v.toFixed(1))} ${[c[0]-(e[0]-b[0])/6,c[1]-(e[1]-b[1])/6].map(v=>v.toFixed(1))} ${c}`}return d};
require('fs').writeFileSync(__dirname+'/map.json',JSON.stringify({land,P,r1:cat(route),r2:cat(r2)}));console.log(P,land.map(l=>l.length))
