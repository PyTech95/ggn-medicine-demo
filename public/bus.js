/* Moves steps between the two phones and the server. Here all three live in this browser, under separate keys, so the exchange can be watched. */
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get(k,d){try{const v=localStorage.getItem('kk1-'+k);return v===null?d:JSON.parse(v)}catch(e){return d}},set(k,v){localStorage.setItem('kk1-'+k,JSON.stringify(v))},del(k){localStorage.removeItem('kk1-'+k)}};
if(LS.get('day')!==day(0)||!LS.get('seed')){Object.keys(localStorage).filter(k=>k.startsWith('kk1-')).forEach(k=>localStorage.removeItem(k));LS.set('seed',seedOps());LS.set('day',day(0));LS.set('net',{A:false,B:false,near:false})}
const oid=o=>o.dev+':'+o.seq,SEEDOPS=LS.get('seed'),isMh=o=>/^mh/.test(o.k);
const net=()=>LS.get('net',{A:true,B:true,near:false}),setNet=x=>{LS.set('net',{...net(),...x});dispatchEvent(new Event('kk'))};
const extra=d=>LS.get('ops-'+d,[]),append=(d,ops)=>{const L=extra(d),S=new Set(L.map(oid)),N=ops.filter(o=>!S.has(oid(o)));if(N.length)LS.set('ops-'+d,L.concat(N));return N.length};
const userOf=d=>LS.get('user-'+d,d==='A'?'u1':'u2'),seesMh=d=>USERS[userOf(d)]?.r==='lmhc';
const canHold=(d,o)=>!isMh(o)||seesMh(d);
const open=d=>new KC.Store(d,SEEDOPS.filter(o=>d==='S'||canHold(d,o)).concat(extra(d)));
/* one round of exchange for a phone. Returns how many steps moved. */
function exchange(d){const n=net();let c=0;if(LS.get('wiped-'+d))return 0;if(n[d]){const up=extra(d),dn=extra('S');c+=append('S',up);c+=append(d,dn.filter(o=>canHold(d,o)));if(c)LS.set('seen-'+d,new Date().toISOString());const w=extra('S').filter(o=>o.k==='device/'+d&&o.f==='wipe').at(-1);if(w&&w.v&&LS.get('wdone-'+d)!==oid(w)){LS.del('ops-'+d);LS.set('wdone-'+d,oid(w));LS.set('wiped-'+d,1)}}
 if(n.near&&!LS.get('wiped-A')&&!LS.get('wiped-B')){const a=extra('A'),b=extra('B');c+=append('B',a.filter(o=>!isMh(o)));c+=append('A',b.filter(o=>!isMh(o)))}return c}
const pending=d=>{const S=new Set(extra('S').map(oid));return extra(d).filter(o=>!S.has(oid(o)))};
const resetAll=()=>{Object.keys(localStorage).filter(k=>k.startsWith('kk1-')).forEach(k=>localStorage.removeItem(k))};
/* plain words for a step */
const nm=(s,id)=>{const p=s.get('person/'+id);return p?`${p.n||''} ${p.sn||''}`.trim():'someone'};
function words(s,o){const[t,k]=[o.k.slice(0,o.k.indexOf('/')),o.k.slice(o.k.indexOf('/')+1)];const[a,b]=k.split('|');if(t==='att')return`Register: ${nm(s,a)}, ${o.f==='m'?(o.v?'had a meal':'no meal'):{P:'here',A:'away',S:'sick'}[o.v]}`;if(t==='evatt')return`Checked in: ${nm(s,b)}`;if(t==='person')return o.f==='into'?`Joined two records for ${nm(s,o.v||a)}`:`${nm(s,a)}: ${{n:'first name',sn:'surname',dob:'birth date',ph:'phone number',cg:'caregiver',ok:'consent',code:'ID',cls:'class',site:'site',kind:'new record',sex:'girl or boy',lang:'language'}[o.f]||o.f} ${typeof o.v==='string'&&!['cg','kind','site'].includes(o.f)?`“${o.v}”`:''}`;if(t==='req')return`Request: ${o.f==='st'?o.v.toLowerCase():o.f}`;if(isMh(o))return'Counselling record (details hidden)';if(t==='form')return`Form: ${o.f==='v'?'version '+o.v:o.f==='q'?'questions':o.f}`;if(t==='device')return'Phone '+k+': '+(o.v?'wipe requested':'wipe cancelled');if(t==='rule')return`Rule “${k}” set to ${o.v}`;if(t==='user')return`User ${s.get(o.k)?.n||k}: ${o.f}`;if(t==='event')return`Event “${s.get(o.k)?.t||k}”: ${o.f}`;return o.k}
const live=(s,k)=>s.all('person').filter(p=>!p.into&&p.n&&(!k||p.kind===k));
function streak(s,id){const D=s.all('att').filter(a=>a.id.startsWith(id+'|')).sort((a,b)=>b.id.localeCompare(a.id));let n=0;for(const a of D){if(a.s==='P')break;n++}return n}
