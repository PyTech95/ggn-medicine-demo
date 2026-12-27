/* Offline record store. Every change is a small step ("op"). Phones pass steps to each other or to the server, in any order, more than once, and end up with the same records. */
(function(root){
const cmp=(a,b)=>a.lc-b.lc||(a.dev<b.dev?-1:a.dev>b.dev?1:a.seq-b.seq);
class Store{
 constructor(dev,ops=[]){this.dev=dev;this.ops=new Map();this.vv={};this.lc=0;this.rec={};this.head={};this.clash=[];this.merge(ops)}
 /* one change to one field; "base" is the step this device had last seen for that field */
 set(key,vals,by){const out=[];for(const[f,v]of Object.entries(vals)){const h=this.head[key+'#'+f];if(h&&JSON.stringify(h.v)===JSON.stringify(v))continue;const o={dev:this.dev,seq:(this.vv[this.dev]||0)+1,lc:this.lc+1,at:new Date().toISOString(),by,k:key,f,v,base:h?h.dev+':'+h.seq:''};this.add(o);out.push(o)}return out}
 add(o){const id=o.dev+':'+o.seq;if(this.ops.has(id))return false;this.ops.set(id,o);this.vv[o.dev]=Math.max(this.vv[o.dev]||0,o.seq);this.lc=Math.max(this.lc,o.lc);const p=o.k+'#'+o.f,h=this.head[p];
  if(h){const hid=h.dev+':'+h.seq;if(!this.saw(o,hid)&&!this.saw(h,id)&&JSON.stringify(h.v)!==JSON.stringify(o.v))this.clash.push({k:o.k,f:o.f,a:cmp(h,o)<0?h:o,b:cmp(h,o)<0?o:h})}
  if(!h||cmp(h,o)<0){this.head[p]=o;(this.rec[o.k]=this.rec[o.k]||{})[o.f]=o.v}return true}
 /* did the writer of o know about step id? Walk back through the steps it was based on. */
 saw(o,id){let n=0;while(o&&o.base&&n++<200){if(o.base===id)return true;o=this.ops.get(o.base)}return false}
 merge(ops){let n=0;for(const o of [...ops].sort(cmp))if(this.add(o))n++;return n}
 /* only the steps the other side has not seen */
 since(vv,ok=()=>true){return[...this.ops.values()].filter(o=>o.seq>(vv[o.dev]||0)&&ok(o)).sort(cmp)}
 has(o){return this.ops.has(o.dev+':'+o.seq)}
 get(k){return this.rec[k]&&{id:k.slice(k.indexOf('/')+1),...this.rec[k]}}
 all(t){const p=t+'/';return Object.keys(this.rec).filter(k=>k.startsWith(p)).map(k=>this.get(k))}
 history(k){return[...this.ops.values()].filter(o=>o.k===k).sort(cmp)}
}

/* Solar sizing from the things that must run. All assumptions sit in RULE so SELCO can change them. */
const RULE={sun:5,loss:.7,dod:.8,spare:1.25,module:400,cell:1280,inv:[1000,2000,3000,5000,7500,10000]};
const size=(loads,days=1,R=RULE)=>{const wh=loads.reduce((s,l)=>s+l.n*l.w*l.h,0),peak=loads.reduce((s,l)=>s+l.n*l.w,0),mods=Math.max(1,Math.ceil(wh/(R.sun*R.loss)/R.module)),cells=Math.max(1,Math.ceil(wh*days/R.dod/R.cell));
 return{wh,peak,mods,wp:mods*R.module,cells,bat:cells*R.cell,inv:R.inv.find(x=>x>=peak*R.spare)||Math.ceil(peak*R.spare/1000)*1000,area:Math.ceil(mods*2.4)}};
const total=q=>q.ln.reduce((s,l)=>s+l[1],0),median=a=>{const b=[...a].sort((x,y)=>x-y),m=b.length>>1;return b.length%2?b[m]:(b[m-1]+b[m])/2};
/* Compare quotes on three things. The chosen one counts for 60%, the other two 20% each. A system smaller than the site visit asked for loses half its points, so it can't win on price alone. */
const rank=(qs,want='price',need)=>{const mp=Math.min(...qs.map(total)),md=Math.min(...qs.map(q=>q.days));return qs.map(q=>{const p={price:mp/total(q),soon:md/q.days,trust:(q.rate/5)*.7+Math.min(1,q.war/60)*.3};const fit=!need||(q.wp>=need.wp&&q.bat>=need.bat*.95);return{...q,p,fit,score:Math.round(100*(fit?1:.5)*Object.entries(p).reduce((s,[k,v])=>s+v*(k===want?.6:.2),0))}}).sort((a,b)=>b.score-a.score)};
const warn=(q,all,need)=>{const o=[],m=median(all.map(total));if(need&&q.wp<need.wp)o.push(['small',`Panels are ${Math.round((1-q.wp/need.wp)*100)}% smaller than the site visit asked for`]);if(need&&q.bat<need.bat*.95)o.push(['small',`Battery is ${Math.round((1-q.bat/need.bat)*100)}% smaller than asked for`]);if(all.length>2&&total(q)<m*.75)o.push(['low','Much cheaper than the others. Ask what is left out']);if(!q.ln.some(l=>/transport|travel/i.test(l[0])))o.push(['miss','Transport is not included']);return o};
const road=(a,b)=>Math.round(Math.hypot(a.x-b.x,a.y-b.y)*1.3);
/* Two visits on one day must leave time for the road between them. */
const clash=(day,part,pl,busy,P)=>{for(const b of busy)if(b.day===day){if(b.part===part)return'busy';if(road(P[b.pl],P[pl])>45)return'far'}return''};
/* Signs that a person should look at. Nothing is blocked by the computer alone. */
const checks=(hist,techs,now)=>{const o=[],D=864e5;for(const t of techs){const R=hist.filter(h=>h.t===t.id&&h.r),by={};R.forEach(h=>(by[h.c]=by[h.c]||[]).push(h));for(const[c,L]of Object.entries(by)){const s=L.map(h=>h.done).sort();for(let i=0;i+3<s.length;i++)if(s[i+3]-s[i]<14*D){o.push({k:'stars-'+t.id,t:t.id,w:`${L.length} ratings from one phone number in two weeks`,d:'Number '+c+'. All of them are five stars.'.slice(0,L.every(h=>h.r===5)?99:0)});break}}
  const self=hist.find(h=>h.t===t.id&&h.c===t.ph);if(self)o.push({k:'self-'+t.id,t:t.id,w:'Booked and rated from the professional’s own number',d:`Request ${self.id}`});
  const dup=techs.find(x=>x.id<t.id&&x.cert&&x.cert===t.cert);if(dup)o.push({k:'cert-'+t.id,t:t.id,w:'Certificate number is already used by someone else',d:`${t.cert} belongs to ${dup.n}`})}return o};
const code=id=>{let h=7;for(const c of id)h=(h*31+c.charCodeAt(0))%9000;return String(1000+h)};
const A={Store,RULE,size,total,median,rank,warn,road,clash,checks,code};if(typeof module!=='undefined'&&module.exports)module.exports=A;else root.KC=A;
})(typeof window!=='undefined'?window:globalThis);
