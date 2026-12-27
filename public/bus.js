/* Moves changes between the phones and the server. In this demo they all live in one browser, under separate keys, so the exchange can be watched. */
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),rs=n=>'₹'+Math.round(n).toLocaleString('en-IN');
const LS={get(k,d){try{const v=localStorage.getItem('dre1-'+k);return v===null?d:JSON.parse(v)}catch(e){return d}},set(k,v){localStorage.setItem('dre1-'+k,JSON.stringify(v))}},DEV=['U','A','E'];
const resetAll=()=>Object.keys(localStorage).filter(k=>k.startsWith('dre1-')).forEach(k=>localStorage.removeItem(k));
const oid=o=>o.dev+':'+o.seq,ops=d=>LS.get('ops-'+d,[]),openStore=d=>new KC.Store(d==='S'?'W':d,ops(d)),net=()=>LS.get('net',{}),setNet=x=>LS.set('net',{...net(),...x});
/* Who may hold what. A phone is never sent what its owner may not see. */
const canHold=(d,o,s)=>{if(d==='S')return true;const i=o.k.indexOf('/'),t=o.k.slice(0,i),[id,q]=o.k.slice(i+1).split('.');if(['tech','rule','off'].includes(t))return true;const j=s.get('job/'+id);if(!j)return false;
 if(d==='U')return j.who==='U';if(t==='code')return false;if(t==='quote')return q===d;if(t==='contact')return d==='A'?j.asr==='A'&&j.st!=='asked':j.eng==='E';if(t==='disp')return j.eng===d;return true};
const append=(d,list,s)=>{const L=ops(d),S=new Set(L.map(oid)),N=list.filter(o=>!S.has(oid(o))&&canHold(d,o,s));if(N.length)LS.set('ops-'+d,L.concat(N));return N.length};
if(LS.get('day')!==dayKey(0)||!LS.get('ops-S')){const n=LS.get('lang');resetAll();if(n)LS.set('lang',n);const S0=seedOps(),s=new KC.Store('W',S0);LS.set('ops-S',S0);DEV.forEach(d=>append(d,S0,s));LS.set('day',dayKey(0));LS.set('net',{U:true,A:true,E:true})}
const exchange=d=>{let c=0;if(d!=='S'&&net()[d])c+=append('S',ops(d));const s=openStore('S');c+=bot(s);if(d!=='S'&&net()[d])c+=append(d,ops('S'),s);return c};
const pending=d=>{const S=new Set(ops('S').map(oid));return ops(d).filter(o=>!S.has(oid(o)))};
const agoS=(s,k,f)=>{const h=s.head[k+'#'+f];return h?(Date.now()-new Date(h.at))/1000:0};
/* The people nobody is playing answer by themselves, after a few seconds. */
function bot(s){let L=[];const put=(k,v,by)=>L.push(...s.set(k,v,by));for(const j of s.all('job')){const a=agoS(s,'job/'+j.id,'st'),fresh=a<3600;
  if(j.st==='asked'&&j.asr!=='A'&&fresh&&a>4)put('job/'+j.id,{st:'visit'},j.asr);
  else if(j.st==='visit'&&j.asr!=='A'&&fresh&&a>5){const ld=USE[j.use].l.map(([n,c,w,h])=>({n,n_:c,w,h}));put('site/'+j.id,{ld,days:1,sz:sizeOf(ld,1),roof:'tile',area:30,shade:'none',by:j.asr},j.asr);put('job/'+j.id,{st:'quotes'},j.asr)}
  if(j.st==='quotes'&&fresh&&a>3){const z=s.get('site/'+j.id)?.sz;if(z&&!s.get(`quote/${j.id}.P`)){put(`quote/${j.id}.P`,{...makeQuote(z,1.09),days:9,war:24},'P');put(`quote/${j.id}.D`,{...makeQuote(z,.71,{m:.76,c:.75,noT:1}),days:14,war:12},'D')}}
  if(j.st==='booked'&&j.eng!=='E'&&fresh&&a>5)put('job/'+j.id,{st:'work'},j.eng);if(j.st==='work'&&j.eng!=='E'&&fresh&&a>6)put('job/'+j.id,{st:'done'},j.eng)}
 if(L.length)append('S',L,s);return L.length}
const sizeOf=(ld,days)=>KC.size(ld.map(l=>({n:+l.n_,w:+l.w,h:+l.h})),days);
const quotes=(s,id)=>s.all('quote').filter(q=>q.id.startsWith(id+'.')&&q.ln).map(q=>{const t=q.id.split('.')[1];return{...q,t,rate:rating(t).v}});
const busyOf=(s,t,not)=>s.all('job').filter(j=>j.id!==not&&(j.eng===t||(j.asr===t&&!j.eng))&&['asked','visit','booked','work'].includes(j.st)).map(j=>({day:j.day,part:j.part,pl:j.pl})),offOf=(s,t)=>s.all('off').filter(o=>o.on&&o.id.startsWith(t+'.')).map(o=>{const[,day,part]=o.id.split('.');return{day,part,pl:TB[t].pl}});
const slots=(s,t,pl)=>{const o=[];for(let i=1;i<8;i++)for(const part of['am','pm']){const day=dayKey(i);if(new Date(day+'T12:00').getDay()===0)continue;const other=!['A','E'].includes(t)&&(+KC.code(t+day+part))%3===0;const c=other?'busy':KC.clash(day,part,pl,busyOf(s,t),PL)||(offOf(s,t).some(b=>b.day===day&&b.part===part)?'busy':'');o.push({day,part,c})}return o};
const okTech=(s,t)=>s.get('tech/'+t.id)?.ok==='yes'&&t.exp>0;
const find=(s,sv,pl)=>TECH.filter(t=>okTech(s,t)&&(sv==='visit'?t.r.includes('asr'):t.r.includes('om'))).map(t=>({...t,km:KC.road(PL[t.pl],PL[pl]),rt:rating(t.id),free:slots(s,t.id,pl).find(x=>!x.c)})).filter(t=>t.free).sort((a,b)=>(b.rt.v*10-b.km*.6)-(a.rt.v*10-a.km*.6));
const STN={asked:'Waiting for an answer',visit:'Site visit booked',quotes:'Getting quotes',pick:'Waiting for approval',booked:'Work booked',work:'Work going on',done:'Finished',no:'Not accepted'};
const clock=t=>new Date(t).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),nm=t=>TB[t]?.n||WHO[t]?.n||t;
/* one change, in plain words, for the updates list and the timeline */
const words=(s,o)=>{const i=o.k.indexOf('/'),t=o.k.slice(0,i),[id,q]=o.k.slice(i+1).split('.'),j=s.get('job/'+id)||{};if(t==='job'&&o.f==='st')return({asked:['{n} was asked for a visit',nm(j.asr)],visit:['{n} accepted the visit',nm(j.asr)],quotes:['Site visit finished, quotes can come in'],pick:['A quote was chosen, waiting for approval'],booked:['Work booked with {n}',nm(j.eng)],work:['Work has started'],done:['Work finished'],no:['{n} can’t come',nm(j.asr)]})[o.v];if(t==='job'&&o.f==='go'&&o.v)return['{n} is on the way',nm(o.by)];if(t==='quote'&&o.f==='ln')return['Quote from {n}',nm(q)];if(t==='rate'&&o.f==='n')return['Rated {n} out of 5',o.v];if(t==='disp'&&o.f==='why')return['A problem was reported'];if(t==='disp'&&o.f==='say')return['{n} answered the problem',nm(o.by)];if(t==='disp'&&o.f==='dec')return['The problem was decided'];return null};
const feed=(s,ok)=>[...s.ops.values()].filter(o=>/^(job|quote|rate|disp)\//.test(o.k)).map(o=>({o,w:words(s,o),id:o.k.split('/')[1].split('.')[0]})).filter(x=>x.w&&ok(s.get('job/'+x.id),x.o)).sort((a,b)=>b.o.at<a.o.at?-1:1);
