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
/* IDs made without a server: a letter for the kind, the phone's own code, its counter, and a check letter that catches typing slips. */
const AL='ACDEFGHJKLMNPQRTUVWXY',check=s=>AL[[...s].reduce((a,c,i)=>(a+c.charCodeAt(0)*(i*2+3))%AL.length,0)];
const newId=(t,dev,n)=>{const b=t+dev+String(n).padStart(4,'0');return b+'-'+check(b)},okId=s=>{const m=/^([A-Z0-9]+)-([A-Z])$/.exec(String(s).trim().toUpperCase());return!!m&&check(m[1])===m[2]};
/* Code 39, a barcode ordinary lab scanners read. Returns bar widths, dark and light in turn. */
const C39={'0':'nnnwwnwnn','1':'wnnwnnnnw','2':'nnwwnnnnw','3':'wnwwnnnnn','4':'nnnwwnnnw','5':'wnnwwnnnn','6':'nnwwwnnnn','7':'nnnwnnwnw','8':'wnnwnnwnn','9':'nnwwnnwnn',A:'wnnnnwnnw',B:'nnwnnwnnw',C:'wnwnnwnnn',D:'nnnnwwnnw',E:'wnnnwwnnn',F:'nnwnwwnnn',G:'nnnnnwwnw',H:'wnnnnwwnn',I:'nnwnnwwnn',J:'nnnnwwwnn',K:'wnnnnnnww',L:'nnwnnnnww',M:'wnwnnnnwn',N:'nnnnwnnww',O:'wnnnwnnwn',P:'nnwnwnnwn',Q:'nnnnnnwww',R:'wnnnnnwwn',S:'nnwnnnwwn',T:'nnnnwnwwn',U:'wwnnnnnnw',V:'nwwnnnnnw',W:'wwwnnnnnn',X:'nwnnwnnnw',Y:'wwnnwnnnn',Z:'nwwnwnnnn','-':'nwnnnnwnw','*':'nwnnwnwnn'};
const bars=t=>[...('*'+t+'*')].map(c=>[...C39[c]].map(x=>x==='w'?3:1).concat(1)).flat().slice(0,-1);
/* Shortest round: tries every order of the stops that are left. Fine up to eight stops. */
const perms=a=>a.length<2?[a]:a.flatMap((x,i)=>perms([...a.slice(0,i),...a.slice(i+1)]).map(p=>[x,...p]));
const trip=(start,stops,end,km)=>[start,...stops,end].reduce((s,x,i,a)=>i?s+km(a[i-1],x):0,0);
const best=(start,stops,end,km)=>perms(stops).reduce((b,p)=>{const d=trip(start,p,end,km);return!b||d<b.d-1e-9?{p,d}:b},null);
const A={Store,newId,okId,check,bars,trip,best};if(typeof module!=='undefined'&&module.exports)module.exports=A;else root.KC=A;
})(typeof window!=='undefined'?window:globalThis);
