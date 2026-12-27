const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('rs1-'+k))??d}catch(e){return d}},set:(k,v)=>{try{localStorage.setItem('rs1-'+k,JSON.stringify(v));return true}catch(e){return false}}};
/* the clock in Kansas City, wherever the visitor is */
const NOW=()=>LS.get('now',null)||new Date().toLocaleString('sv-SE',{timeZone:'America/Chicago'}).slice(0,16).replace(' ','T'),TODAY=()=>NOW().slice(0,10);
const Q=new URLSearchParams(location.search);
const MO='January February March April May June July August September October November December'.split(' '),DA='Sunday Monday Tuesday Wednesday Thursday Friday Saturday'.split(' ');
const wday=d=>DA[new Date(RS.at(d)).getUTCDay()],date=d=>`${MO[+d.slice(5,7)-1]} ${+d.slice(8,10)}`,day=d=>`${wday(d)}, ${date(d)}`,full=d=>`${date(d)}, ${d.slice(0,4)}`;
const hour=t=>{const h=+t.slice(0,2),m=t.slice(3);return`${h%12||12}${m==='00'?'':':'+m} ${h<12?'am':'pm'}`};
const hours=h=>h.map(([a,b,f,t])=>`${DA[a].slice(0,3)}${a===b?'':' to '+DA[b].slice(0,3)}, ${hour(f)} to ${hour(t)}`).join('; ');
const say=t=>{const e=$('#say');e.textContent='';setTimeout(()=>{e.textContent=t;e.classList.add('on')},30);clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),3000)};
/* what the team changed lies over the places that came with the site */
const ED=()=>LS.get('ed',{}),PLACES=()=>{const e=ED();return[...LS.get('add',[]),...P0].map(p=>({...p,...(e[p.id]||{})}))},place=id=>PLACES().find(p=>p.id===id),EVENTS=()=>[...LS.get('ev',[]),...E0].filter(e=>e.d>=TODAY()).sort((a,b)=>a.d<b.d?-1:1);
const ideas=()=>{const g=LS.get('gone',[]);return[...LS.get('sug',[]),...S0].filter(s=>!g.includes(s.id))},item=id=>ITEMS.find(i=>i.id===id);
if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js');
