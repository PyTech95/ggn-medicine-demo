/* Pure logic, no page access. Runs the same in the browser and in tests.
   One list of voyages feeds the search, the timetable, the tickets, the dock list and the poster. */
const BX=(()=>{
const PORT={kin:'Kingstown',beq:'Bequia',can:'Canouan',may:'Mayreau',uni:'Union Island'},ORD=Object.keys(PORT);
const toM=s=>{const m=/^(\d{1,2}):(\d{2})$/.exec(s||'');return m&&+m[1]<24&&+m[2]<60?+m[1]*60+ +m[2]:NaN};
const tm=m=>{if(m==null||isNaN(m))return'';const h=Math.floor(m/60)%24,n=String(m%60).padStart(2,'0');return`${h%12||12}:${n} ${h<12?'am':'pm'}`};
const h24=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
const dow=d=>new Date(d+'T12:00Z').getUTCDay(),add=(d,n)=>new Date(Date.parse(d+'T12:00Z')+n*864e5).toISOString().slice(0,10);
const nice=(d,o={weekday:'long',day:'numeric',month:'long'})=>new Date(d+'T12:00Z').toLocaleDateString('en-GB',{...o,timeZone:'UTC'});
const V=[];const v=(id,days,line,stops)=>V.push({id,days,line,stops:stops.map(([p,t])=>[p,t?toM(t):null])});
const W=[1,2,3,4,5],all=[0,1,2,3,4,5,6];
[['08:00',all],['09:30',[...W,6]],['12:30',[6]],['13:00',W],['16:15',W],['16:30',[6,0]],['17:00',all]].forEach(([t,d])=>v('k'+t.replace(':',''),d,'beq',[['kin',t],['beq']]));
[['06:30',all],['07:30',[...W,6]],['09:30',[...W,6]],['11:00',[0]],['13:00',[...W,6]],['16:00',all]].forEach(([t,d])=>v('b'+t.replace(':',''),d,'beq',[['beq',t],['kin']]));
v('south',[1,4,6],'south',[['kin','11:30'],['can','14:00'],['may','15:00'],['uni']]);
v('north',[2,5],'south',[['uni','06:00'],['may','06:15'],['can','07:45'],['kin']]);
v('sunday',[0],'south',[['uni','07:00'],['may','07:15'],['can','08:30'],['beq'],['kin']]);
v('nye',[],'south',[['kin','10:30'],['can','13:00'],['may','15:00'],['uni','16:30'],['can','17:30'],['kin']]);
/* the company's own Christmas and New Year poster: which southern voyages run on these days */
const SPEC={'2026-12-23':['south'],'2026-12-24':['north'],'2026-12-25':[],'2026-12-26':[],'2026-12-27':[],'2026-12-30':[],'2026-12-31':['nye'],'2027-01-01':[]};
const runs=(x,d)=>x.line==='south'&&SPEC[d]?SPEC[d].includes(x.id):x.days.includes(dow(d));
/* ch: what the office changed. {sid:{off:1,why}} or {sid:{by:minutes,why}} */
const day=(d,ch={},line)=>V.filter(x=>(!line||x.line===line)&&runs(x,d)).map(x=>{const sid=d+'_'+x.id,c=ch[sid]||{};return{sid,d,id:x.id,line:x.line,off:!!c.off,by:c.by||0,why:c.why||'',was:x.stops[0][1],stops:x.stops.map(([p,t])=>[p,t==null?null:t+(c.by||0)])}}).sort((a,b)=>a.stops[0][1]-b.stops[0][1]);
const find=(sid,ch={})=>{const[d]=String(sid).split('_');return day(d,ch).find(s=>s.sid===sid)||null};
/* the shortest ride from a to b on this voyage; a round trip can call at the same port twice */
const leg=(s,a,b)=>{let i=-1,j=-1;s.stops.forEach(([p,t],x)=>{if(p===a&&t!=null)s.stops.forEach(([q],y)=>{if(q===b&&y>x&&(i<0||y-x<j-i)){i=x;j=y}})});return i<0?null:{sid:s.sid,d:s.d,a,b,t:s.stops[i][1],was:s.stops[i][1]-s.by,via:s.stops.slice(i+1,j).map(x=>x[0]),off:s.off,by:s.by,why:s.why}};
const legs=(a,b,d,ch={})=>day(d,ch).map(s=>leg(s,a,b)).filter(Boolean).sort((x,y)=>x.t-y.t);
const open=(l,now)=>!l.off&&(l.d>now.slice(0,10)||l.d===now.slice(0,10)&&l.t>toM(now.slice(11,16)));
const next=(a,b,now,ch={},n=3)=>{const o=[];for(let i=0;i<21&&o.length<n;i++)o.push(...legs(a,b,add(now.slice(0,10),i),ch).filter(l=>open(l,now)));return o.slice(0,n)};
const key=(a,b)=>[a,b].sort((x,y)=>ORD.indexOf(x)-ORD.indexOf(y)).join('-');
/* people {a,t,c}, one vehicle or ''. The vehicle fare includes its driver, so one adult travels free with it. */
const price=(F,a,b,q,car,ret)=>{const f=F[key(a,b)];if(!f)return null;const i=ret?1:0,l=[];const ad=q.a-(car?1:0);if(ad>0)l.push(['Adult',ad,f.a[i]]);if(q.t)l.push(['Teen',q.t,f.t[i]]);if(q.c)l.push(['Child',q.c,f.c[i]]);if(car)l.push([car,1,f[car]?.[i]]);if(l.some(x=>!(x[2]>0)))return null;return{lines:l,sum:l.reduce((n,x)=>n+x[1]*x[2],0)}};
const heads=q=>q.a+q.t+q.c;
/* what a ticket says today, compared with the day it was bought */
const news=(k,ch)=>k.legs.map(g=>{const s=find(g.sid,ch),l=s&&leg(s,g.a,g.b);return!l?{g,z:'gone'}:l.off?{g,l,z:'off'}:l.t!==g.t?{g,l,z:'moved'}:{g,l,z:'ok'}});
const bad=o=>{const e={};if(!o.name||o.name.trim().length<2)e.name='Tell us your name, as it should be on the ticket.';if((o.tel||'').replace(/\D/g,'').length<7)e.tel='Check the phone number. We use it to tell you if the time changes.';return e};
return{PORT,ORD,V,toM,tm,h24,dow,add,nice,day,find,leg,legs,open,next,key,price,heads,news,bad}})();
if(typeof module!=='undefined')module.exports=BX;
