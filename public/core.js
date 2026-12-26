/* Offline record store. Every change is a small signed step ("op"). Phones pass steps to each other or to the server, in any order, more than once, and end up with the same records. */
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
/* Permanent IDs made without a server: device code + its own counter + a check letter that catches typing slips. */
const AL='ACDEFGHJKLMNPQRTUVWXY';const check=s=>AL[[...s].reduce((a,c,i)=>(a+c.charCodeAt(0)*(i*2+3))%AL.length,0)];
const newId=(dev,n)=>{const b=`${dev}${String(n).padStart(4,'0')}`;return`KK-${b}-${check(b)}`};const okId=s=>{const m=/^KK-([A-Z0-9]+)-([A-Z])$/.exec(s);return!!m&&check(m[1])===m[2]};
const fold=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[^a-z ]/g,'').trim();
const lev=(a,b)=>{const d=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){let p=d[0];d[0]=i;for(let j=1;j<=b.length;j++){const t=d[j];d[j]=Math.min(d[j]+1,d[j-1]+1,p+(a[i-1]!==b[j-1]));p=t}}return d[b.length]};
const near=(a,b)=>{a=fold(a);b=fold(b);if(!a||!b)return 0;return 1-lev(a,b)/Math.max(a.length,b.length)};
/* 0 to 100, with the reasons a person can check */
function alike(p,q){let s=0;const why=[];const f=near(p.n,q.n),l=near(p.sn,q.sn),x=(near(p.n,q.sn)+near(p.sn,q.n))/2;if(x>.85&&x>(f+l)/2){s+=48;why.push('names swapped')}else{s+=f*28+l*24;if(f===1&&l===1)why.push('same name');else if(f>.6&&l>.6)why.push('similar name')}
 if(p.dob&&q.dob){if(p.dob===q.dob){s+=28;why.push('same birth date')}else{const[a,b,c]=p.dob.split('-'),[d,e,g]=q.dob.split('-');if(a===d&&b===g&&c===e){s+=22;why.push('day and month swapped')}else if(a===d&&(b===e||c===g)){s+=13;why.push('birth date is close')}}}
 if(p.ph&&p.ph===q.ph){s+=12;why.push('same phone number')}if(p.site&&p.site===q.site){s+=8;why.push('same place')}if(p.kind!==q.kind)s=0;return{s:Math.min(100,Math.round(s)),why}}
/* forms: the same rules run on the phone and in the portal */
const show=(q,a)=>!q.if||String(a[q.if.q]??'')===String(q.if.is);
const score=(F,a)=>F.q.filter(q=>q.t==='scale'&&show(q,a)).reduce((s,q)=>s+(+a[q.id]||0),0);
const miss=(F,a)=>F.q.filter(q=>q.req&&show(q,a)&&(a[q.id]===undefined||a[q.id]===''));
const A={Store,newId,okId,alike,show,score,miss,near};if(typeof module!=='undefined'&&module.exports)module.exports=A;else root.KC=A;
})(typeof window!=='undefined'?window:globalThis);
