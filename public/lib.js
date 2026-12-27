const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('ba1-'+k))??d}catch(e){return d}},set:(k,v)=>{try{localStorage.setItem('ba1-'+k,JSON.stringify(v));return true}catch(e){return false}}};
/* the clock in Cwmbran, wherever the visitor is */
const NOW=()=>LS.get('now',null)||new Date().toLocaleString('sv-SE',{timeZone:'Europe/London'}).slice(0,16).replace(' ','T'),TODAY=()=>NOW().slice(0,10);
const Q=new URLSearchParams(location.search);
/* English and Welsh stand next to each other in the code, so neither can be forgotten */
let CY=document.body.dataset.p!=='staff'&&(Q.get('lang')||LS.get('lang','en'))==='cy';const L=(e,c)=>CY?c:e,X=a=>a[CY?1:0],setL=()=>{document.documentElement.lang=CY?'cy':'en-GB'};setL();
const MO=['January February March April May June July August September October November December'.split(' '),'Ionawr Chwefror Mawrth Ebrill Mai Mehefin Gorffennaf Awst Medi Hydref Tachwedd Rhagfyr'.split(' ')],DA=['Sunday Monday Tuesday Wednesday Thursday Friday Saturday'.split(' '),'Dydd Sul,Dydd Llun,Dydd Mawrth,Dydd Mercher,Dydd Iau,Dydd Gwener,Dydd Sadwrn'.split(',')];
const day=(d,c=CY)=>`${DA[+c][BA.wd(d)]} ${+d.slice(8,10)} ${MO[+c][+d.slice(5,7)-1]}`,when=t=>`${+t.slice(8,10)} ${MO[+CY][+t.slice(5,7)-1].slice(0,CY?9:3)}, ${t.slice(11)}`;
const say=t=>{const e=$('#say');e.textContent='';setTimeout(()=>{e.textContent=t;e.classList.add('on')},30);clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),3000)};
/* what the editors changed lies over the pages that came with the site */
const ED=()=>LS.get('ed',{}),PAGES=()=>{const e=ED();return G0.map(g=>({...g,...(e[g.id]||{})}))},page=id=>PAGES().find(g=>g.id===id);
const NOTES=()=>LS.get('notes',N0),MINE=()=>LS.get('reps',[]),REPS=()=>{const o=LS.get('ov',{});return[...MINE(),...R0(TODAY()).map(r=>o[r.id]||r)]},keepR=r=>{const l=MINE(),i=l.findIndex(x=>x.id===r.id);if(i>=0){l[i]=r;return LS.set('reps',l)}const o=LS.get('ov',{});o[r.id]=r;return LS.set('ov',o)};
const para=t=>t.split(/\n+/).filter(x=>x.trim()).map(x=>`<p>${esc(x).replace(/(0\d{4} \d{6}|0800 052 0130|0800 111 999)/g,m=>`<a href="tel:${m.replace(/ /g,'')}">${m}</a>`).replace(/enquiries@bronafon\.org\.uk/,m=>`<a href="mailto:${m}">${m}</a>`)}</p>`).join('');
const PT={am:['mornings','boreau'],pm:['afternoons','prynhawniau'],any:['any time of day','unrhyw amser']},pname=p=>X(PR.find(x=>x[0]===p).slice(1,3));
if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js');
