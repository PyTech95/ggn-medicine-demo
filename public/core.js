/* Pure logic, no page access. Runs the same in the browser and in tests. */
const RS=(()=>{
const at=d=>Date.parse(d.slice(0,10)+'T12:00Z'),add=(d,n)=>new Date(at(d)+n*864e5).toISOString().slice(0,10),days=(a,b)=>Math.round((at(b)-at(a))/864e5);
const fold=s=>String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[’']/g,'').replace(/[^a-z0-9 ]/g,' ').split(/\s+/).filter(Boolean).map(w=>w.length>4?w.replace(/ies$/,'y').replace(/(ss|x|ch|sh)es$/,'$1').replace(/([^s])s$/,'$1'):w);
/* one letter wrong, missing, extra, or two swapped */
const near=(a,b)=>{if(a===b)return true;const x=a.length,y=b.length;if(Math.min(x,y)<4||Math.abs(x-y)>1)return false;let i=0;while(i<x&&i<y&&a[i]===b[i])i++;return x===y?a.slice(i+1)===b.slice(i+1)||a[i]===b[i+1]&&a[i+1]===b[i]&&a.slice(i+2)===b.slice(i+2):x>y?a.slice(i+1)===b.slice(i):a.slice(i)===b.slice(i+1)};
/* one sentence can hold the thing, its state, what to do and the ZIP code */
const SAY={repair:'repair fix mend sew rewire tuneup',borrow:'borrow lend loan share library',rent:'rent rental hire',donate:'donate give giveaway charity',recycle:'recycle recycling',dispose:'dispose throw trash dump'};
const STATE={broken:'broken torn ripped cracked dead damaged flat stained not doesnt wont stopped',works:'works working good usable wearable extra old unwanted',need:'need want borrow rent'};
const read=s=>{const w=fold(s),zip=(String(s).match(/\b(6[46]\d{3})\b/)||[])[1]||null,find=o=>Object.keys(o).find(k=>{const l=fold(o[k]);return w.some(x=>l.includes(x))})||null;const act=find(SAY);let st=find(STATE);if(act==='repair')st='broken';if(act==='borrow'||act==='rent')st='need';if(act==='donate'&&!st)st='works';return{zip,act,st,rest:w.filter(x=>x!==zip)}};
const STOP=new Set('a an the my is are in on of to for and or i it have has that where can what do how near from me with this some'.split(' '));
const match=(s,items)=>{const t=read(s).rest.filter(w=>!STOP.has(w)&&w.length>1),all=new Set(Object.values(SAY).concat(Object.values(STATE)).flatMap(fold)),q=t.filter(w=>!all.has(w));return q.length?items.map(i=>{const n=fold(i.n),k=fold(i.k);let s=0,c=0;for(const w of q){const h=l=>Math.max(0,...l.map(x=>x===w?4:w.length>2&&x.startsWith(w)?3:near(w,x)?2:0));const m=Math.max(h(n)*1.2,h(k));if(m)c++;s+=m}return{i,s:s*c/q.length}}).filter(x=>x.s>=1.5).sort((a,b)=>b.s-a.s).map(x=>x.i):[]};
/* miles along the ground */
const miles=(a,b)=>{const r=Math.PI/180,x=(b[1]-a[1])*r*Math.cos((a[0]+b[0])/2*r),y=(b[0]-a[0])*r;return Math.hypot(x,y)*3958.8};
/* keep it in use first, throw it away last. The state decides what makes sense. */
const ORDER={broken:['repair','recycle','dispose','donate'],works:['donate','share','recycle','dispose'],need:['borrow','rent','share','donate']};
const NAME={repair:'Repair',borrow:'Borrow',share:'Share',rent:'Rent',donate:'Donate',recycle:'Recycle',dispose:'Drop off safely'};
const can=(p,a,i,st)=>(p.does[a]||[]).some(x=>x===i||x===i+':'+st);
const search=(places,{item,st,from,within=20,only})=>ORDER[st].filter(a=>!only||a===only).map(a=>({a,l:places.filter(p=>p.ok!==false&&can(p,a,item,st)).map(p=>({p,m:p.at&&from?miles(from,p.at):null})).filter(x=>x.m===null||x.m<=within).sort((x,y)=>x.p.d&&y.p.d?(x.p.d<y.p.d?-1:1):(x.m??999)-(y.m??999))})).filter(g=>g.l.length);
/* is it open? hours are a list of [first weekday, last weekday, from, to] */
const open=(h,now)=>{if(!h)return null;const d=new Date(at(now)).getUTCDay(),t=now.slice(11,16);return h.some(([a,b,f,u])=>d>=a&&d<=b&&t>=f&&t<u)};
const stale=(p,today)=>!p.seen||days(p.seen,today)>365;
const phone=s=>{const n=String(s||'').replace(/\D/g,'').replace(/^1(?=\d{10}$)/,'');return/^[2-9]\d{2}[2-9]\d{6}$/.test(n)?`(${n.slice(0,3)}) ${n.slice(3,6)}-${n.slice(6)}`:null};
const ics=e=>['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//RecycleSpot concept//EN','BEGIN:VEVENT','UID:'+e.id+'@concept','DTSTAMP:20261227T000000Z',...(e.t?['DTSTART;TZID=America/Chicago:'+(e.d+'T'+e.t[0]+':00').replace(/[-:]/g,''),'DTEND;TZID=America/Chicago:'+(e.d+'T'+e.t[1]+':00').replace(/[-:]/g,'')]:['DTSTART;VALUE=DATE:'+e.d.replace(/-/g,'')]),'SUMMARY:'+e.n.replace(/[,;]/g,'\\$&'),'LOCATION:'+e.w.replace(/[,;]/g,'\\$&'),'END:VEVENT','END:VCALENDAR'].join('\r\n');
return{at,add,days,fold,near,read,match,miles,ORDER,NAME,search,can,open,stale,phone,ics}})();
if(typeof module!=='undefined')module.exports=RS;
