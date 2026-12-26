/* Moves steps between the three phones and the server. In this demo all four live in one browser, under separate keys, so the exchange can be watched. */
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get(k,d){try{const v=localStorage.getItem('st1-'+k);return v===null?d:JSON.parse(v)}catch(e){return d}},set(k,v){localStorage.setItem('st1-'+k,JSON.stringify(v))}};
const resetAll=()=>Object.keys(localStorage).filter(k=>k.startsWith('st1-')).forEach(k=>localStorage.removeItem(k));
if(LS.get('day')!==day(0)||!LS.get('seed')){resetAll();LS.set('seed',seedOps());LS.set('day',day(0));LS.set('net',{A:false,B:false,C:true})}
const SEEDOPS=LS.get('seed'),PH=['A','B','C'],oid=o=>o.dev+':'+o.seq,net=()=>LS.get('net',{}),setNet=x=>LS.set('net',{...net(),...x});
/* The rider's phone never receives patient codes or results. */
const PRIV=['pt','res','rj','seen'],canHold=(d,o)=>d!=='B'||!(o.k.startsWith('sample/')&&PRIV.includes(o.f));
const extra=d=>LS.get('ops-'+d,[]),append=(d,ops)=>{const L=extra(d),S=new Set(L.map(oid)),N=ops.filter(o=>!S.has(oid(o))&&canHold(d,o));if(N.length)LS.set('ops-'+d,L.concat(N));return N.length};
const openStore=d=>new KC.Store(d==='S'?'W':d,SEEDOPS.filter(o=>canHold(d,o)).concat(extra(d)));
function exchange(d){if(!net()[d])return 0;let c=append('S',extra(d));c+=append(d,extra('S'));return c}
/* Scanning a box label hands its list from phone to phone, with no internet. */
const handOver=(from,to)=>append(to,extra(from));
const pending=d=>{const S=new Set(extra('S').map(oid));return extra(d).filter(o=>!S.has(oid(o)))};
const T_=(s,ty)=>s.get('type/'+ty)||{n:ty,h:ty,lim:24,lo:2,hi:8},samples=s=>s.all('sample').filter(x=>x.ty),inBox=(s,b)=>samples(s).filter(x=>x.box===b);
const status=(s,x)=>{if(x.rj)return'rejected';if(x.res)return'result';if(x.ck)return'lab';const b=x.box&&s.get('box/'+x.box);if(!b)return'made';return b.st==='packed'?'packed':b.st==='moving'?'moving':'arrived'};
const STN={made:'Collected',packed:'Packed',moving:'On the road',arrived:'At the lab door',lab:'Being tested',result:'Result ready',rejected:'Not accepted'};
/* share of the allowed time already used, 0 to 1 and beyond */
const used=(s,x,now=Date.now())=>((x.ck||now)-x.col)/(T_(s,x.ty).lim*HR),left=(s,x,now=Date.now())=>x.col+T_(s,x.ty).lim*HR-now;
const dur=ms=>{const a=Math.abs(ms),h=Math.floor(a/HR),m=Math.floor(a%HR/6e4);return h>=48?Math.round(h/24)+' days':h?`${h} h${m?` ${m} min`:''}`:`${m} min`};
const clock=t=>new Date(t).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'});
const barcode=t=>{let x=0;const B=KC.bars(t);const W=B.reduce((a,b)=>a+b,0);return`<svg class="bar" viewBox="0 0 ${W} 34" preserveAspectRatio="none" role="img" aria-label="Barcode ${t}">${B.map((w,i)=>{const r=i%2?'':`<path d="M${x} 0h${w}v34h-${w}z"/>`;x+=w;return r}).join('')}</svg>`};
/* where a rider is now */
const where=r=>{const a=SITES[r.at]||SITES.lab;if(r.st!=='moving'||!SITES[r.to])return{x:a.x,y:a.y,p:1};const b=SITES[r.to],p=Math.min(1,(Date.now()-r.t0)/(r.sec*1000));return{x:a.x+(b.x-a.x)*p,y:a.y+(b.y-a.y)*p,p}};
const stopsOf=r=>String(r.stops||'').split(',').filter(Boolean);
/* plain words for one step */
function words(s,o){o={...o,v:String(o.v)};const i=o.k.indexOf('/'),t=o.k.slice(0,i),k=o.k.slice(i+1);const st=x=>SITES[x]?.n||x;
 if(t==='sample')return({ty:`${k}: ${String(T_(s,o.v).n).toLowerCase()} sample collected`,pt:`${k}: patient code saved`,box:`${k}: put in box ${o.v}`,ck:`${k}: accepted at the lab`,res:`${k}: result entered`,rj:`${k}: not accepted, ${(WHY[o.v]||[o.v])[0].toLowerCase()}`,urg:`${k}: marked urgent`,seen:`${k}: result read at the centre`,redo:`${k}: collected again as ${o.v}`}[o.f]||'');
 if(t==='box')return({st:`Box ${k}: ${{packed:'packed and ready',moving:'taken by the rider',done:'received at the lab'}[o.v]||o.v}`,t1:`Box ${k}: ${o.v} °C when packed`,t2:`Box ${k}: ${o.v} °C at the lab`,tm:`Box ${k}: ${o.v} °C at pick-up`}[o.f]||'');
 if(t==='round')return({st:`${USERS[k].n}: ${{moving:'on the way',there:'arrived',ready:'ready to start',done:'round finished'}[o.v]||o.v}`,stops:`${USERS[k].n}: new round, ${o.v.split(',').map(st).join(', ')}`}[o.f]||'');
 if(t==='prob')return o.f==='w'?`${PROB[o.v]?.[0]||o.v}`:o.f==='ok'?'Problem closed':'';if(t==='type')return({n:`Sample type “${o.v}” changed`,lim:`${T_(s,k).n}: limit is now ${o.v} hours`,hi:`${T_(s,k).n}: highest temperature ${o.v} °C`}[o.f]||'');if(t==='rule')return`Early warning at ${o.v}% of the time`;if(t==='export')return'File downloaded';return''}
