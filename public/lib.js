const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('cp1-'+k))??d}catch(e){return d}},set:(k,v)=>{try{localStorage.setItem('cp1-'+k,JSON.stringify(v));return true}catch(e){return false}}};
/* the date in Paris, wherever the visitor is */
const TODAY=()=>LS.get('now',null)||new Date().toLocaleDateString('sv-SE',{timeZone:'Europe/Paris'}),Q=new URLSearchParams(location.search);
const MO='janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(' '),JO='dimanche lundi mardi mercredi jeudi vendredi samedi'.split(' ');
const jour=d=>`${+d.slice(8)===1?'1er':+d.slice(8)} ${MO[+d.slice(5,7)-1]}`,date=d=>jour(d)+' '+d.slice(0,4),wday=d=>JO[new Date(d+'T12:00Z').getUTCDay()],hour=h=>h.replace(':',' h ').replace(' 00','').replace(/^0/,'');
const quand=e=>e.f?`Du ${e.d.slice(0,7)===e.f.slice(0,7)?(+e.d.slice(8)===1?'1er':+e.d.slice(8)):jour(e.d)} au ${date(e.f)}`:`${wday(e.d)[0].toUpperCase()+wday(e.d).slice(1)} ${date(e.d)}${e.h?', '+hour(e.h):''}`;
const pl=(n,a,b)=>n>1?`${n} ${b||a+'s'}`:n===1?`1 ${a}`:`Aucun ${a}`;
const say=t=>{const e=$('#say');e.textContent='';setTimeout(()=>{e.textContent=t;e.classList.add('on')},30);clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),4000)};
const save=(name,text,type)=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000)};
const region=id=>REG.find(r=>r.id===id),EVENTS=()=>[...LS.get('ev',[]),...EV].filter(e=>(e.f||e.d)>=TODAY()).sort((a,b)=>a.d<b.d?-1:1),PUB=()=>LS.get('pub',null);
const OB=()=>{const s=LS.get('obs',{});return[...LS.get('ob',[]),...OB0].map(o=>({...o,...(s[o.no]||{})}))},STAT={neuf:'Reçu',cours:'En cours',fait:'Corrigé'};
const pic=(s,a,big,extra='')=>`<img src="art/${s}${big?'':'-s'}.webp"${big?` srcset="art/${s}-s.webp 900w, art/${s}.webp 2200w" sizes="${big}"`:''} width="${big?2200:900}" height="${big?1238:506}" alt="${esc(a)}"${extra}>`;
const ext=u=>/^http/.test(u)&&!u.startsWith(location.origin),lien=(t,u,c='')=>`<a href="${esc(u)}"${c?` class="${c}"`:''}>${esc(t)}${ext(u)?'<span class="ex"> (autre site)</span>':''}</a>`;
const block=b=>b.k==='img'?`<figure>${pic(b.s,b.d?'':b.a,'(min-width:900px) 780px, 100vw')}${b.c?`<figcaption>${esc(b.c)}</figcaption>`:''}</figure>`:b.k==='a'?`<p>${lien(b.x,b.u,'go')}</p>`:`<${b.k}>${esc(b.x)}</${b.k}>`;
if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js');
