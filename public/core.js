/* The timetable, the fares and the rules. No page code here, so node can test it. */
(g=>{'use strict';
const TODAY='2026-12-28',NOW='08:05';/* the clock of the demo */
const D=s=>new Date(s+'T12:00:00Z'),plus=(s,n)=>new Date(+D(s)+n*864e5).toISOString().slice(0,10),dow=s=>D(s).getUTCDay();
const F=(s,o)=>new Intl.DateTimeFormat('en-US',{timeZone:'UTC',...o}).format(D(s)),long=s=>F(s,{weekday:'long',month:'long',day:'numeric'}),short=s=>F(s,{weekday:'short',month:'short',day:'numeric'});
const min=t=>+t.slice(0,2)*60+ +t.slice(3),hm=m=>`${String(Math.floor(m/60)).padStart(2,'0')}:${String(m%60).padStart(2,'0')}`,h12=t=>{const m=min(t),h=Math.floor(m/60);return`${h%12||12}:${String(m%60).padStart(2,'0')} ${h<12?'am':'pm'}`};
const ISLE={gre:'Grenada',car:'Carriacou',pma:'Petite Martinique'},PORT={gre:['The Carenage, St. George’s','gre'],tyr:['Tyrell Bay','car'],hil:['Hillsborough','car'],pma:['Petite Martinique jetty','pma']};
/* [id, from, to, time, days, minutes, boat]. From two public travel guides, not from the company */
const TT=[['g9','gre','tyr','09:00',[1,2,3,4,5,6],105,'S'],['g17','gre','tyr','17:00',[1,2,3,4,5],105,'E'],['c6','tyr','gre','06:00',[1,2,3,4,5],105,'S'],['c17','tyr','gre','17:00',[1,2,3,4,5,6],105,'S'],['p7','pma','hil','07:15',[1,2,3,4,5,6],30,'M'],['h12','hil','pma','12:00',[1,2,3,4,5,6],30,'M'],['h15','hil','pma','15:30',[1,2,3,4,5,6],30,'M']];
const BOAT={S:['Osprey Shuttle',200],E:['a second boat',120],M:['M.V. Shanchez',50]};
const FARE={big:[80,50,10],small:[20,15,5]};/* EC$ adult, child 5 to 12, under 5. The second row is a sample */
const HOL={'2026-12-25':'Christmas Day','2026-12-26':'Boxing Day','2027-01-01':'New Year’s Day','2027-03-26':'Good Friday','2027-12-25':'Christmas Day','2027-12-26':'Boxing Day'};
const HOLD=45,ROAD=45;/* minutes: when an unpaid seat is given away, and the time needed between the two Carriacou harbours */
const small=t=>t[1]==='pma'||t[2]==='pma';
/* all boats of one day, with what the office changed. st = {chg:{'date|id':{at,off,why}}, extra:[[id,from,to,time,date]]} */
const day=(d,st={})=>{const x=(st.extra||[]).filter(e=>e[4]===d).map(e=>[e[0],e[1],e[2],e[3],null,small(e)?30:105,small(e)?'M':'S']);const base=HOL[d]?[]:TT.filter(t=>t[4].includes(dow(d)));return[...base,...x].map(t=>{const c=(st.chg||{})[d+'|'+t[0]]||{};const at=c.at||t[3];return{id:t[0],k:d+'|'+t[0],d,f:t[1],t:t[2],was:t[3],at,arr:hm(min(at)+t[5]),boat:BOAT[t[6]][0],cap:BOAT[t[6]][1],off:!!c.off,why:c.why||'',moved:!!c.at&&c.at!==t[3],small:small(t)}}).sort((a,b)=>a.at<b.at?-1:1)};
/* ways from one island to another on one day. A change of harbour needs time on the road */
const ways=(a,b,d,st,from='00:00')=>{const L=day(d,st).filter(s=>!s.off&&s.at>=from),A=p=>PORT[p][1],o=[];if(a===b)return o;L.forEach(s=>{if(A(s.f)!==a)return;if(A(s.t)===b)return o.push([s]);const n=L.find(z=>A(z.f)===A(s.t)&&A(z.t)===b&&min(z.at)-min(s.arr)>=(z.f===s.t?20:ROAD));if(n)o.push([s,n])});return o.filter((w,i)=>!(w.length===2&&o.some((v,j)=>j!==i&&v.length===2&&v[1].k===w[1].k&&v[0].at>w[0].at)))};
const cost=(w,q)=>w.reduce((s,l)=>{const f=FARE[l.small?'small':'big'];return s+f[0]*q.a+f[1]*q.c+f[2]*q.u},0);
const next=(a,b,st)=>{for(let i=0;i<14;i++){const d=plus(TODAY,i),w=ways(a,b,d,st,i?'00:00':NOW);if(w.length)return w[0]}return null};
/* a full boat should look the same each time */
const seed=k=>{let h=7;for(const c of k)h=(h*31+c.charCodeAt(0))>>>0;return h};const taken=s=>Math.round(s.cap*(.3+(seed(s.k)%50)/100));
const check=f=>{const m=[];if(!f.n?.trim())m.push(['n','Whose name goes on the ticket?']);if((f.tel||'').replace(/\D/g,'').length<7)m.push(['tel','We need a number with at least 7 digits, to tell you if the boat changes.']);if(!f.how)m.push(['how','How should we tell you?']);return m};
const code=n=>{const A='ACDEFHJKLMNPRTUVWXY3479';let o='';n=(n*7919+104729)%A.length**4;for(let i=0;i<4;i++){o+=A[n%A.length];n=Math.floor(n/A.length)}return'OS-'+o};
const cents=n=>'EC$'+Number(n).toLocaleString('en-US');
const notice=(s,c)=>c.off?`Osprey Lines: the ${h12(s.at)} boat from ${PORT[s.f][0]} on ${short(s.d)} does not sail.${c.why?' '+c.why+'.':''} Your ticket stays good for any other boat. Answer here or call 440-8126.`:`Osprey Lines: your boat from ${PORT[s.f][0]} on ${short(s.d)} now leaves at ${h12(c.at)}, not ${h12(s.was)}.${c.why?' '+c.why+'.':''} Your ticket is already updated.`;
const csv=r=>'\uFEFF'+r.map(x=>x.map(c=>{c=String(c??'');if(/^[=+\-@\t]/.test(c))c="'"+c;return'"'+c.replace(/"/g,'""')+'"'}).join(',')).join('\r\n');
g.OS={TODAY,NOW,long,short,plus,min,hm,h12,ISLE,PORT,TT,FARE,HOL,HOLD,day,ways,cost,next,taken,check,code,cents,notice,csv,dow};if(typeof module!=='undefined')module.exports=g.OS})(typeof window!=='undefined'?window:globalThis);
