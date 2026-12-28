/* The car scheme: places, times, fares and drivers. No page code here, so node can test it. */
(g=>{'use strict';
/* the demo plays on Monday 4 January 2027 */
const TODAY='2027-01-04',CLOSED=['2027-01-01'];
/* twelve places the scheme covers, and where people need to go. Distances are worked out from the map, not measured */
const AREA={ivy:['Ivybridge',50.389,-3.921],cor:['Cornwood',50.416,-3.96],sha:['Shaugh Prior',50.449,-4.047],spa:['Sparkwell',50.404,-3.99],bri:['Brixton',50.351,-4.03],wem:['Wembury',50.322,-4.079],new:['Newton & Noss',50.313,-4.037],yea:['Yealmpton',50.349,-3.999],erm:['Ermington',50.364,-3.922],ugb:['Ugborough',50.385,-3.862],bre:['South Brent',50.427,-3.836],har:['Harford',50.418,-3.913]};
const PLACE={der:['Derriford Hospital',50.417,-4.114],mou:['Mount Gould Hospital',50.376,-4.112],tot:['Totnes Hospital',50.433,-3.684],tor:['Torbay Hospital',50.482,-3.554],ivd:['a doctor in Ivybridge',50.389,-3.916],ply:['a dentist in Plympton',50.387,-4.05]};
const miles=(a,b)=>{const y=(a[1]-b[1])*69.05,x=(a[2]-b[2])*69.17*Math.cos(50.4*Math.PI/180);return Math.max(1,Math.round(Math.hypot(x,y)*1.28*10)/10)};
const mins=m=>Math.max(5,Math.ceil((m*1.9+4)/5)*5);
/* six made-up drivers: home, and the half days they can do, Monday to Friday, a for morning and p for afternoon */
const DR=[['gra','Graham','ivy','1a 1p 2a 3a 4a 4p','Red hatchback'],['she','Sheila','erm','2a 2p 3a 3p','Blue estate'],['mar','Martin','yea','1a 3a 5a','Grey hatchback'],['pat','Pat','bre','2a 3a 4a 5a 5p','White hatchback'],['kei','Keith','cor','1p 3p 4a 5a','Green estate'],['ann','Anne','wem','2a 4a 4p','Silver hatchback']].map(a=>({id:a[0],n:a[1],ar:a[2],free:a[3].split(' '),car:a[4]})),drv=id=>DR.find(d=>d.id===id);
const D=s=>new Date(s+'T12:00:00Z'),iso=d=>d.toISOString().slice(0,10),plus=(s,n)=>iso(new Date(+D(s)+n*864e5)),wd=s=>D(s).getUTCDay(),F=(s,o)=>new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',...o}).format(D(s)).replace(',',''),long=s=>F(s,{weekday:'long',day:'numeric',month:'long'}),short=s=>F(s,{weekday:'short',day:'numeric',month:'short'});
const work=s=>wd(s)%6!==0&&!CLOSED.includes(s),next=(s,n)=>{while(n){s=plus(s,1);if(work(s))n--}return s},FIRST=next(TODAY,2),DAYS=[...Array(10)].map((_,i)=>i?next(FIRST,i):FIRST);
const T=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0'),M=s=>{const[a,b]=s.split(':');return a*60+ +b},gbp=n=>'£'+n.toFixed(2);
/* the whole trip in minutes of the day. The car is at the door so that you arrive ten minutes early */
const plan=(l,dr)=>{const m=mins(miles(AREA[l.ar],PLACE[l.pl])),e=dr?mins(miles(AREA[dr.ar],AREA[l.ar])):15,at=l.t-10,door=at-m,out=l.t+l.len;return{ride:m,leave:door-e,door,at,out,home:out+m,back:out+m+e}};
/* fares as on their page since 15 July 2024: £4 booking fee, 55p a mile empty, 60p with a passenger, at least £6.60 */
const FEE=4,EMPTY=.55,FULL=.6,LEAST=6.6,cost=(ride,empty)=>{const r=x=>Math.round(x*100)/100,f=r(ride*2*FULL),e=r(empty*2*EMPTY),s=r(FEE+f+e);return{fee:FEE,full:f,empty:e,least:s<LEAST,sum:Math.max(LEAST,s),ride,home:empty}};
const fare=(l,dr)=>cost(miles(AREA[l.ar],PLACE[l.pl]),miles(AREA[dr.ar],AREA[l.ar])),guess=l=>{const m=miles(AREA[l.ar],PLACE[l.pl]);return[Math.round(cost(m,1).sum),Math.round(cost(m,6).sum)]};
const half=(d,t)=>wd(d)+(t<750?'a':'p');
/* who can do it: free that half day, not on another lift, nearest first, because the empty miles are paid by the passenger */
const match=(l,all)=>DR.map(d=>{const p=plan(l,d),b=all.find(o=>o.c!==l.c&&o.dr===d.id&&o.d===l.d&&['yes','asked','door','there'].includes(o.st)&&(q=>q.leave<p.back&&p.leave<q.back)(plan(o,d)));return{d,p,f:fare(l,d),why:(l.no||[]).includes(d.id)?'said no':!d.free.includes(half(l.d,l.t))?'not free then':b?'on another lift':''}}).sort((a,b)=>!!a.why-!!b.why||a.f.sum-b.f.sum);
const AID={no:'No aid',st:'Walking stick',fr:'Walking frame',fo:'Folding wheelchair',po:'Powered wheelchair'};
const check=f=>{const m=[];if(!f.n?.trim())m.push(['n','Please tell us the name.']);const t=(f.tel||'').replace(/\D/g,'');if(t.length<10)m.push(['tel','We need a full phone number, because the driver rings you the day before.']);if(!f.aid)m.push(['aid','Please choose, so that the right car comes.']);return m};
const code=n=>{const A='ACDEFHJKLMNPRTUVWXY3479';let o='';n=(n*7919+61211)%A.length**4;for(let i=0;i<4;i++){o+=A[n%A.length];n=Math.floor(n/A.length)}return o};
const L=(c,n,ar,pl,d,t,len,aid,st,dr,x)=>({c,n,tel:'01632 9601'+String(10+n.length*7%80),ar,pl,d,t:M(t),len,aid,st,dr,...x});
/* people and lifts are made up. 01632 960 numbers are kept for drama and never ring */
const SEED=[L('K4TW','Doreen Tapp','ivy','der',TODAY,'10:30',60,'st','yes','gra',{esc:0,rc:1}),L('H7PA','Arthur Veale','yea','mou',TODAY,'11:00',30,'no','yes','mar',{}),
L('W3LC','Joan Luscombe','erm','der','2027-01-06','10:15',60,'fr','new','',{rc:1,note:'Needs an arm from the door to the car'}),L('R9DX','Ken Northcott','bre','tot','2027-01-07','14:00',30,'no','new','',{}),L('T7FY','Maureen Pearse','ivy','ply','2027-01-07','09:40',30,'st','asked','gra',{esc:1}),L('V4NE','Stan Horton','wem','der','2027-01-08','14:30',90,'fo','new','',{esc:1,rc:1}),
L('C9MJ','Betty Hext','cor','der','2027-01-06','11:30',30,'st','yes','pat',{}),L('P3UK','Roy Widger','ugb','tor','2027-01-06','10:00',60,'no','yes','she',{}),L('X7HA','Iris Coaker','new','mou','2027-01-07','10:45',30,'fr','yes','ann',{rc:1}),L('E4RL','Len Maddock','spa','der','2027-01-08','09:30',60,'no','yes','kei',{}),
L('D3WN','Vera Stidston','ivy','der','2026-12-22','10:00',60,'no','done','gra',{rc:1}),L('J9CT','Fred Yabsley','erm','tot','2026-12-17','11:15',30,'st','done','gra',{}),L('N4KV','Peggy Lang','ivy','mou','2026-12-15','09:30',60,'no','done','gra',{})];
const YEAR=[['Derriford Hospital',342],['Doctors and dentists nearby',148],['Mount Gould Hospital',87],['Totnes Hospital',51],['Torbay Hospital',26]],MISS=[['Friday afternoon',19],['Wednesday morning',11],['Thursday afternoon',7],['Monday afternoon',4]];
const csv=r=>'\uFEFF'+r.map(x=>x.map(c=>{c=String(c??'');if(/^[=+\-@\t]/.test(c))c="'"+c;return'"'+c.replace(/"/g,'""')+'"'}).join(',')).join('\r\n');
g.RR={TODAY,AREA,PLACE,DR,drv,DAYS,FIRST,AID,SEED,YEAR,MISS,miles,mins,plan,fare,guess,cost,match,half,check,code,csv,long,short,plus,next,T,M,gbp,wd};if(typeof module!=='undefined')module.exports=g.RR})(typeof window!=='undefined'?window:globalThis);
