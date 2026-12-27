const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('bx1-'+k))??d}catch(e){return d}},set:(k,v)=>localStorage.setItem('bx1-'+k,JSON.stringify(v))};
const CH=()=>LS.get('ch',{}),FARE=()=>LS.get('fare',FARE0),TIX=()=>LS.get('tix',[]),IN=()=>LS.get('in',{}),P=BX.PORT;
/* the clock in Kingstown, wherever the visitor is */
const NOW=()=>LS.get('now',null)||new Date().toLocaleString('sv-SE',{timeZone:'America/St_Vincent'}).slice(0,16).replace(' ','T'),TODAY=()=>NOW().slice(0,10);
const say=t=>{const e=$('#say');e.textContent='';setTimeout(()=>{e.textContent=t;e.classList.add('on')},30);clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),2800)};
const pl=(n,w,m)=>`${n} ${n===1?w:m||w+'s'}`,ec=n=>'EC$'+n.toLocaleString('en-GB');
const dayName=d=>d===TODAY()?'Today':d===BX.add(TODAY(),1)?'Tomorrow':BX.nice(d,{weekday:'long'}),dayFull=d=>`${dayName(d)}, ${BX.nice(d,{day:'numeric',month:'long'})}`;
const who=q=>[q.a&&pl(q.a,'adult'),q.t&&pl(q.t,'teen'),q.c&&pl(q.c,'child','children')].filter(Boolean).join(', ');
/* everybody on one sailing: the made-up passengers and the tickets bought in this browser */
const onBoard=s=>[...seedB(s),...TIX().filter(k=>k.legs.some(g=>g.sid===s.sid))],load=s=>{const l=onBoard(s);return{p:l.reduce((n,k)=>n+BX.heads(k.q),0),v:l.filter(k=>k.car).length}};
const left=sid=>{const s=BX.find(sid,CH());if(!s)return{p:0,v:0};const l=load(s),c=CAP[s.line];return{p:Math.max(0,c.p-l.p),v:Math.max(0,c.v-l.v)}};
const route=s=>s.stops.map(x=>P[x[0]]).join(s.stops.length===2?' to ':', ');
if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js');
