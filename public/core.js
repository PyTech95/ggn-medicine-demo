/* Pure logic, no page access. Runs the same in the browser and in tests. */
const FF=(()=>{
const DAYS={sat:'2027-06-12',sun:'2027-06-13'},DN={sat:'Saturday 12 June',sun:'Sunday 13 June'},OPEN=600,SHUT=1020;
const hm=m=>`${Math.floor(m/60)}:${String(m%60).padStart(2,'0')}`,toM=s=>{const m=/^(\d{1,2}):(\d{2})$/.exec(s||'');return m&&+m[1]<24&&+m[2]<60?+m[1]*60+ +m[2]:NaN};
/* "now" is a plain local string such as 2027-06-12T11:20, so a visitor abroad still sees Lyme Regis time */
const split=now=>({d:now.slice(0,10),m:toM(now.slice(11,16))});
const phase=now=>{const{d,m}=split(now);return d<DAYS.sat?'before':d>DAYS.sun||(d===DAYS.sun&&m>=SHUT)?'after':'during'};
const daysTo=now=>Math.round((Date.parse(DAYS.sat)-Date.parse(now.slice(0,10)))/864e5);
const state=(s,now)=>{const{d,m}=split(now),D=DAYS[s.day];if(d>D||(d===D&&m>=s.e))return'past';if(d===D&&m>=s.s)return'on';if(d===D&&s.s-m<=60)return'soon';return'later'};
const over=(a,b)=>a.day===b.day&&a.s<b.e&&b.s<a.e;
const order=(a,b)=>a.day===b.day?a.s-b.s||a.t.localeCompare(b.t):a.day==='sat'?-1:1;
const clashes=l=>{const o=[];l.forEach((a,i)=>l.slice(i+1).forEach(b=>over(a,b)&&o.push([a.id,b.id])));return o};
/* problems an organiser would want to know about before publishing */
const check=(s,all,venues)=>{const p=[];if(!s.t||s.t.trim().length<4)p.push('Give it a name.');if(isNaN(s.s)||isNaN(s.e))p.push('Fill in both times, like 11:30.');else if(s.e<=s.s)p.push('It ends before it starts.');else{if(s.s<OPEN||s.e>SHUT)p.push('The festival is open from 10:00 to 17:00.');all.filter(o=>o.id!==s.id&&o.v===s.v&&over(o,s)&&!venues[s.v].many).forEach(o=>p.push(`${venues[s.v].n} is taken from ${hm(o.s)} to ${hm(o.e)} by “${o.t}”.`))}return p};
const free=(s,all,venues)=>{const L=s.e-s.s;if(!(L>0))return null;for(let m=OPEN;m+L<=SHUT;m+=15){const c={...s,s:m,e:m+L};if(!all.some(o=>o.id!==s.id&&o.v===s.v&&over(o,c)))return m}return null};
const norm=t=>String(t||'').toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]/g,' ').replace(/\s+/g,' ').trim();
const lev=(a,b)=>{if(Math.abs(a.length-b.length)>1)return 9;let r=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){let p=r[0];r[0]=i;for(let j=1;j<=b.length;j++){const t=r[j];r[j]=Math.min(r[j]+1,r[j-1]+1,p+(a[i-1]!==b[j-1]));p=t}}return r[b.length]};
const STOP='the a an for of to in on at and with my is are what where when'.split(' ');
const hit=(q,t)=>{const W=norm(q).split(' ').filter(w=>w&&!STOP.includes(w)),T=norm(t).split(' ');return W.every(w=>T.some(x=>x.startsWith(w)||w.length>4&&(x.startsWith(w.replace(/s$/,''))||lev(w,x)<=1||x.length>w.length&&lev(w,x.slice(0,w.length))<=1)))};
const ics=(l,venues)=>{const z=n=>String(n).padStart(2,'0'),T=(d,m)=>DAYS[d].replace(/-/g,'')+'T'+z(Math.floor(m/60))+z(m%60)+'00',x=s=>s.replace(/([,;\\])/g,'\\$1');return['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Fossil Festival concept//EN',...l.flatMap(s=>['BEGIN:VEVENT','UID:'+s.id+'@fossil-festival-concept','DTSTAMP:20261227T000000Z','DTSTART;TZID=Europe/London:'+T(s.day,s.s),'DTEND;TZID=Europe/London:'+T(s.day,s.e),'SUMMARY:'+x(s.t),'LOCATION:'+x(venues[s.v].n+', Lyme Regis'),'END:VEVENT']),'END:VCALENDAR'].join('\r\n')};
/* what have I found? each answer adds points; the best score wins, and a tie or a low score says so */
const guess=(a,F)=>{const r=F.map(f=>({f,n:['shape','feel','size'].reduce((n,k)=>n+(a[k]&&f[k].includes(a[k])?(k==='shape'?3:1):0),0)})).sort((x,y)=>y.n-x.n);return r[0].n>=3?r:null};
const bad=s=>{const e={};if(!s.name||s.name.trim().length<2)e.name='Tell us the name of your stall.';if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(s.mail||''))e.mail='Check the email address. It needs an @ and a dot.';if(!s.sell||s.sell.trim().length<10)e.sell='Tell us in a few words what you will bring.';if(!s.where)e.where='Choose where you would like to be.';return e};
return{DAYS,DN,OPEN,SHUT,hm,toM,phase,daysTo,state,over,order,clashes,check,free,hit,ics,guess,bad}})();
if(typeof module!=='undefined')module.exports=FF;
