/* Made-up network, scholars and numbers. One seed, so everyone sees the same demo. */
(function(g){
const rnd=(s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296})(20261218);
const nrm=()=>{let u=0;for(let i=0;i<6;i++)u+=rnd();return(u-3)/.707},pick=a=>a[Math.floor(rnd()*a.length)],cl=(x,a,b)=>Math.max(a,Math.min(b,x));
/* school days, August 24 to January 29. Holidays are left out. */
const OFF=new Set('2026-09-07 2026-10-12 2026-11-11 2026-11-25 2026-11-26 2026-11-27 2027-01-01 2027-01-18'.split(' ')),CAL=[];
for(let d=new Date('2026-08-24T12:00Z');d<new Date('2027-01-30');d=new Date(+d+864e5)){const i=d.toISOString().slice(0,10),w=d.getUTCDay();if(w&&w<6&&!OFF.has(i)&&!(i>'2026-12-18'&&i<'2027-01-02'))CAL.push(i)}
const NOW='2026-12-18',T=CAL.indexOf(NOW),DAYS=CAL.slice(0,T+1),Q2=CAL.indexOf('2026-11-02'),term=d=>d>=Q2?2:1;
const MON='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '),WD='Sun Mon Tue Wed Thu Fri Sat'.split(' ');
const day=i=>MON[+i.slice(5,7)-1]+' '+ +i.slice(8),wd=i=>new Date(i+'T12:00Z').getUTCDay(),full=i=>WD[wd(i)]+', '+day(i);
const wk=[];DAYS.forEach((d,i)=>{if(!i||wd(d)<wd(DAYS[i-1]))wk.push([]);wk[wk.length-1].push(i)});
const CAMP=[['dog','Dogwood',-2,8,.05],['jun','Juniper',-2,8,.075],['lin','Linden',-2,8,.085],['mag','Magnolia',-2,8,.06],['haw','Hawthorn',-2,8,.1],['syc','Sycamore',-2,8,.045],['onk','Online K to 8',0,8,.07],['car','Cardinal High',9,12,.12],['pot','Potomac High',9,12,.095]].map(([id,n,a,b,r])=>({id,n,a,b,r}));
const FN='Aaliyah Amari Andre Aniyah Anthony Ariana Brandon Brianna Caleb Camila Carlos Chloe Christian Daniel Dania David Deja Diego Elena Elijah Emmanuel Eva Faith Gabriel Grace Hannah Imani Isaiah Jada Jalen Jasmine Jayden Jeremiah Jordan Joshua Kayla Kennedy Khalil Kiara Laila Leah Liam Logan Lucia Makayla Malik Marcus Maya Micah Naomi Nia Noah Nyla Olivia Omar Paige Quincy Riley Rosa Samuel Sanaa Sofia Tariq Tiana Trinity Tyler Victor Xavier Yara Zion Zoe'.split(' '),LN='Adams Alvarez Baker Banks Barnes Bell Brooks Bryant Butler Campos Carter Chapman Coleman Cooper Cruz Daniels Davis Diaz Dixon Edwards Ellis Fields Fleming Flores Ford Foster Franklin Garcia Gibson Gordon Grant Greene Hall Harris Hayes Henderson Hill Holmes Howard Hughes Jackson James Jenkins Johnson Jordan Lawson Lewis Lopez Marshall Martin Mason Mendez Miller Mitchell Morales Morgan Nelson Owens Parker Perry Porter Price Ramirez Reed Rivera Robinson Ross Sanders Simmons Stewart Taylor Thomas Turner Walker Washington Watkins Webb West White Williams Wilson Woods Wright Young'.split(' ');
const GR=g=>g===-2?'PK3':g===-1?'PK4':g===0?'K':String(g),S=[];let no=10114;const used=new Set();
for(const c of CAMP)for(let gr=c.a;gr<=c.b;gr++)for(const L of c.a===9?['A','B','C']:c.id==='onk'?['A']:['A','B']){const n=17+Math.floor(rnd()*6);for(let k=0;k<n;k++){no+=1+Math.floor(rnd()*4);let fn,ln;do{fn=pick(FN);ln=pick(LN)}while(used.has(fn+ln));used.add(fn+ln);
const need=cl(nrm()*.5+.5,0,1.4),r=c.r*Math.exp(nrm()*.85)*.52*(gr<1?1.25:1)*(gr===9?1.2:1),abs=[];let run=0;
for(let i=0;i<=T;i++){const w=wd(DAYS[i]);let p=r*(w===1?1.25:w===5?1.4:.8)*(1+i/T*.35);if(run)p=Math.max(p,.38);if(rnd()<p){abs.push([i,rnd()<(r>.12?.3:.58)?1:0]);run=run?0:rnd()<.3}else run=0}
const pc=()=>cl(Math.round(50-need*22+nrm()*17+12),2,98),up=()=>Math.round(nrm()*6+3.4-abs.length*.28),rf=pc(),mf=cl(Math.round((rf+pc())/2),2,98),cr=()=>cl(Math.round(85-need*9+nrm()*6-abs.length*.6),41,99);
S.push({id:String(no),fn,ln,c:c.id,g:gr,hr:GR(gr)+L,abs,tardy:Math.floor(rnd()*rnd()*14),map:gr>=0&&gr<=10?{rf,rw:cl(rf+up(),1,99),mf,mw:cl(mf+up(),1,99)}:null,co:gr>=3?{Reading:cr(),Math:cr(),Science:cr(),'Social studies':cr()}:null,sp:rnd()<.16,el:rnd()<.13,age:gr+5+(rnd()<.35?1:0)})}}
/* one class did not take attendance on the last day */
const GAP={c:'lin',hr:'3B',d:T};S.filter(s=>s.c===GAP.c&&s.hr===GAP.hr).forEach(s=>s.abs=s.abs.filter(a=>a[0]!==T));
const by=new Map(S.map(s=>[s.id,s])),camp=id=>CAMP.find(c=>c.id===id);
const RULE={ch:10,co:65,map:5,sig:2};
const dn=(s,o)=>DAYS.length-(!o.gap&&s.c===GAP.c&&s.hr===GAP.hr?1:0);
const met=(s,o={})=>{const n=dn(s,o),a=s.abs.length,u=s.abs.filter(x=>!x[1]),R=o.rule||RULE;const miss=a/n*100,low=s.co?Object.entries(s.co).filter(([,v])=>v<R.co).map(x=>x[0]):[],fall=s.map?Math.max(s.map.rf-s.map.rw,s.map.mf-s.map.mw):0;
const sig=[];if(miss>=R.ch)sig.push(['att',`Missed ${a} of ${n} days`]);if(low.length)sig.push(['co',`${low.join(', ')} under ${R.co}`]);if(fall>=R.map)sig.push(['map',`Down ${fall} points in MAP`]);
return{n,a,u:u.length,uq:u.filter(x=>x[0]>=Q2).length,miss,ch:miss>=R.ch,rate:100-miss,low,fall,sig,need:sig.length>=R.sig,avg:s.co?Object.values(s.co).reduce((x,y)=>x+y)/4:null,grew:s.map?(s.map.rw+s.map.mw>=s.map.rf+s.map.mf):null}};
/* the steps DC asks schools to take, from OSSE's one-page guide for 2025-26 */
const steps=s=>{const out=[],u=s.abs.filter(x=>!x[1]).map(x=>x[0]);const add=(k,d,w,t,why)=>out.push({id:s.id+k,s:s.id,k,on:d,due:Math.min(d+w,CAL.length-1),t,why});
if(u.includes(T))add('call',T,0,'Call the family today','Unexcused absence today');
if(s.age>4&&s.age<18)for(const q of[1,2]){const x=u.filter(d=>term(d)===q);if(x[4]!=null)add('sst'+q,x[4],2,'Refer to the student support team','5 unexcused absences in marking period '+q)}
if(u[9]!=null&&s.age>4&&s.age<18){add('plan',u[9],2,'Send the plan to the principal','10 unexcused absences this year');add('osse',u[9],2,'Report to OSSE and send the letter','10 unexcused absences this year');if(s.age>=5&&s.age<=13)add('cfsa',u[9],2,'Refer to CFSA','10 unexcused absences, age 5 to 13')}
if(u[14]!=null&&s.age>=14&&s.age<=17)add('cssd',u[14],2,'Refer to CSSD and the Attorney General','15 unexcused absences, age 14 to 17');
/* older steps were done, a few were forgotten */
for(const o of out){const h=[...o.id].reduce((a,c)=>a*31+c.charCodeAt(0)>>>0,7);o.done=o.due<T&&h%41!==0||(o.due===T&&o.k!=='call'&&h%3===0)}
return out};
const pct=(a,b)=>b?a/b*100:0;
const MEAS={ch:{n:'Chronic absence',q:'missed 10% or more of their school days',f:m=>m.ch?100:0,has:()=>1,u:'%',good:-1},rate:{n:'Attendance',q:'average daily attendance',f:m=>m.rate,has:()=>1,u:'%',good:1},grew:{n:'MAP growth',q:'held or raised their MAP percentile since fall',f:m=>m.grew?100:0,has:m=>m.grew!==null,u:'%',good:1},low:{n:'Low course grades',q:'have a course under the line',f:m=>m.low.length?100:0,has:m=>m.avg!==null,u:'%',good:-1},need:{n:'Need help first',q:'have two or more warning signs',f:m=>m.need?100:0,has:()=>1,u:'%',good:-1}};
const GROUP={c:{n:'campus',k:s=>s.c,l:k=>camp(k).n,o:CAMP.map(c=>c.id)},g:{n:'grade',k:s=>s.g,l:k=>k<1?GR(k):'Grade '+k,o:[-2,-1,0,1,2,3,4,5,6,7,8,9,10,11,12]},hr:{n:'homeroom',k:s=>s.hr,l:k=>k,o:null},sp:{n:'special education',k:s=>s.sp?1:0,l:k=>k?'With an IEP':'Without an IEP',o:[1,0]},el:{n:'English learners',k:s=>s.el?1:0,l:k=>k?'English learners':'Other scholars',o:[1,0]}};
const hk=k=>/^PK3/.test(k)?-2:/^PK4/.test(k)?-1:/^K/.test(k)?0:parseInt(k);
const table=(list,m,by,o)=>{const M=MEAS[m],G=GROUP[by],h=new Map();for(const s of list){const t=met(s,o);if(!M.has(t))continue;const k=G.k(s);if(!h.has(k))h.set(k,[0,0]);const e=h.get(k);e[0]+=M.f(t);e[1]++}
const ks=G.o||[...h.keys()].sort((a,b)=>hk(a)-hk(b)||(a<b?-1:1));return ks.filter(k=>h.has(k)).map(k=>({k,l:G.l(k),n:h.get(k)[1],v:h.get(k)[1]<10?null:h.get(k)[0]/h.get(k)[1]}))};
const weeks=(list,o={})=>wk.map(w=>{let a=0,n=0;for(const s of list){const g=!o.gap&&s.c===GAP.c&&s.hr===GAP.hr;for(const d of w)if(!(g&&d===T))n++;for(const x of s.abs)if(x[0]>=w[0]&&x[0]<=w[w.length-1])a++}return{l:day(DAYS[w[0]]),v:100-pct(a,n)}});
const wdays=(list)=>[1,2,3,4,5].map(w=>{const ix=new Set(DAYS.map((d,i)=>wd(d)===w?i:-1).filter(i=>i>=0));let a=0;for(const s of list)for(const x of s.abs)if(ix.has(x[0]))a++;return{l:['','Monday','Tuesday','Wednesday','Thursday','Friday'][w],n:list.length,v:pct(a,ix.size*list.length)}});
const fold=t=>String(t).toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]/g,'').trim();
const near=(a,b)=>{if(a===b||b.startsWith(a))return 1;if(a.length<4||Math.abs(a.length-b.length)>1)return 0;let i=0,j=0,e=0;while(i<a.length&&j<b.length){if(a[i]===b[j]){i++;j++;continue}if(++e>1)return 0;if(a.length>b.length)i++;else if(a.length<b.length)j++;else{if(a[i+1]===b[j]&&a[j]===b[i+1]){i+=2;j+=2}else{i++;j++}}}return e+(a.length-i)+(b.length-j)<=1?1:0};
const find=(list,q)=>{const t=fold(q).split(/\s+/).filter(Boolean);return t.length?list.filter(s=>{const w=[...fold(s.fn+' '+s.ln).split(' '),s.id,fold(s.hr)];return t.every(x=>w.some(y=>/^\d+$/.test(x)?y.startsWith(x):near(x,y)))}):list};
const csv=r=>'\ufeff'+r.map(x=>x.map(v=>{v=String(v??'');if(/^[=+@\t-]/.test(v)&&isNaN(v))v="'"+v;return/[",\n]/.test(v)?`"${v.replace(/"/g,'""')}"`:v}).join(',')).join('\r\n');
g.FD={S,by,CAMP,camp,GR,DAYS,CAL,T,Q2,day,full,wk,wd,GAP,RULE,met,steps,MEAS,GROUP,table,weeks,wdays,find,csv,pct,NOW}})(typeof window==='undefined'?globalThis:window);
