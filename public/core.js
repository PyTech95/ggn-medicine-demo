/* VCF Digital Hub concept by PyTech Digital. Structure follows the published terms of reference of 24 December 2026. All people, records, amounts and figures are sample data. */
(g=>{'use strict';
const DAY=864e5,D=(y,m,d)=>Math.floor(Date.UTC(y,m-1,d)/DAY),dt=n=>new Date(n*DAY),TODAY=D(2027,1,4),
MN=['January','February','March','April','May','June','July','August','September','October','November','December'],FM=['Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar'],
day=n=>{const d=dt(n);return`${d.getUTCDate()} ${MN[d.getUTCMonth()]} ${d.getUTCFullYear()}`},dm=n=>{const d=dt(n);return`${d.getUTCDate()} ${MN[d.getUTCMonth()].slice(0,3)}`},iso=n=>dt(n).toISOString().slice(0,10),
un=s=>{const m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(s||'');if(!m)return null;const n=D(+m[1],+m[2],+m[3]);return iso(n)===s?n:null},
addM=(n,k)=>{const d=dt(n),y=d.getUTCFullYear(),m=d.getUTCMonth()+k,last=new Date(Date.UTC(y,m+1,0)).getUTCDate(),eom=new Date(Date.UTC(y,d.getUTCMonth()+1,0)).getUTCDate()===d.getUTCDate();return Math.floor(Date.UTC(y,m,eom?last:Math.min(d.getUTCDate(),last))/DAY)},
num=n=>Math.round(n).toLocaleString('en-IN'),lakh=n=>'₹'+(Math.round(n*10)/10).toFixed(1)+' lakh',pl=(n,w)=>`${num(n)} ${w}${n===1?'':'s'}`,
esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const PEOPLE={meera:{n:'Meera Varma',i:'MV',r:'Chief Executive',d:'CEO office',s:'Sees every programme, decides approvals, receives escalations.'},latha:{n:'Latha Rao',i:'LR',r:'Compliance officer',d:'Governance and administration',s:'Checks evidence, keeps the calendar, the asset register and the documents.'},arun:{n:'Arun Teja',i:'AT',r:'Programme manager',d:'Livelihoods',s:'Reports progress, asks for budget changes, hands over programme assets.'}};
const CAN={meera:['approve','see:Restricted'],latha:['verify','comp','asset','doc','approve','see:Restricted'],arun:['report','revise','hand','approve']};
/* 3.3 compliance: twelve areas, one calendar */
const AREAS=['Statutory','Donor','Audit','Board','Policy','Risk','Contracts','HR and labour','Registrations','Data protection','Cybersecurity','Regulatory change'],RP={'':'Once',1:'Every month',3:'Every quarter',6:'Every half-year',12:'Every year'};
const C=(id,t,a,o,due,rp,st,ev='',x='')=>({id,t,a,o,due,rp,st,ev,x});
const COMP=[
C('C-118','Quarterly report to donor: weaver programme','Donor','Ravi Kumar',D(2026,12,31),3,'open','','Finance has confirmed the spending table. The story section is still missing.'),
C('C-121','TDS payment for December','Statutory','Kiran Das',D(2027,1,7),1,'check','challan-december.pdf','Challan uploaded by Finance. Tick the amount against the ledger before you confirm.'),
C('C-122','Review of access to shared folders','Cybersecurity','Naveen Paul',D(2027,1,10),3,'open','','Remove access for two people who left in November.'),
C('C-119','Board minutes of 18 December signed','Board','Latha Rao',D(2027,1,12),6,'open','','Draft minutes are with the chair.'),
C('C-123','PF and ESI contributions for December','HR and labour','Sunita Bose',D(2027,1,15),1,'open','','Wait for the final December salary list.'),
C('C-124','Utilisation certificate, livelihoods grant','Donor','Arun Teja',D(2027,1,15),6,'open','','Needs the certificate signed by the auditor.'),
C('C-125','Review of consent notices in field forms','Data protection','Latha Rao',D(2027,1,18),3,'open','','Check that forms ask only for what a programme needs.'),
C('C-126','Internal audit, second quarter: close finding 3','Audit','Kiran Das',D(2027,1,20),'','open','','Petty cash slips from the Paderu field office.'),
C('C-127','Quarterly review of the risk register','Risk','Meera Varma',D(2027,1,25),3,'open',''),
C('C-128','TDS return, October to December','Statutory','Kiran Das',D(2027,1,31),3,'open',''),
C('C-129','POSH committee annual report','HR and labour','Sunita Bose',D(2027,1,31),12,'open',''),
C('C-130','Office lease, Vijayawada: decide on renewal','Contracts','Latha Rao',D(2027,2,15),12,'open',''),
C('C-131','Check validity of 80G and 12A registration','Registrations','Kiran Das',D(2027,2,28),12,'open',''),
C('C-132','Procurement policy: yearly review','Policy','Latha Rao',D(2027,3,10),12,'open',''),
C('C-133','Note on new tax forms from April','Regulatory change','Kiran Das',D(2027,3,15),12,'open',''),
C('C-134','Board meeting, second half-year','Board','Meera Varma',D(2027,3,26),6,'open',''),
C('C-112','TDS payment for November','Statutory','Kiran Das',D(2026,12,7),1,'done','challan-november.pdf'),
C('C-115','Backup restore test','Cybersecurity','Naveen Paul',D(2026,12,18),6,'done','restore-test.pdf')];
const cst=(c,t=TODAY)=>{const l=c.due-t;return c.st==='done'?['g','Done']:c.st==='check'?['b','To be checked']:l<0?['r',`${pl(-l,'day')} late`]:l<=7?['a',l?`Due in ${pl(l,'day')}`:'Due today']:['','Planned']};
/* reminders go to the owner 30, 15 and 7 days before; a late item goes to the chief executive on day 3 */
const ladder=(c,t=TODAY)=>[[c.due-30,'Reminder to '+c.o],[c.due-15,'Second reminder to '+c.o],[c.due-7,'Reminder to owner and compliance officer'],[c.due,'Due date'],[c.due+3,'Escalation to the chief executive']].map(([d,x])=>({d,x,past:d<=t})),esclt=(c,t=TODAY)=>c.st==='open'&&t-c.due>=3,
next=c=>c.rp?{...c,due:addM(c.due,+c.rp),st:'open',ev:'',x:''}:null;
/* 3.4 plan: monthly plan and actual, April to March */
const PR={liv:['Livelihoods','Arun Teja'],cra:['Crafts','Ravi Kumar'],was:['Water and sanitation','Farida Khan'],nut:['Nutrition','Padma Reddy'],hea:['Health','Joseph Anand']};
const GOALS=[['A','Better incomes'],['B','Healthy, well-served villages'],['C','Strong local institutions']];
const X=(id,p,t,u,plan,act,b,s,goal,also,grp,hh)=>({id,p,t,u,plan,act,b,s,goal,also,grp,hh});
const ACT=[
X('L1','liv','Turmeric and coffee plots improved','plots',[80,120,240,320,320,240,160,160,160,200,200,200],[74,118,251,334,322,236,171,158,null,null,null,null],48,31.6,'A','C','v1',1660),
X('L2','liv','Training days for farmer groups','days',[6,8,12,14,14,12,10,10,10,8,8,8],[6,8,11,15,14,12,10,9,null,null,null,null],14,9.1,'C','A','v1',1420),
X('K1','cra','Weavers trained in design and finishing','weavers',[0,20,20,20,20,20,20,20,20,20,0,0],[0,18,22,20,21,19,20,20,18,null,null,null],22,17.2,'A','','v2',158),
X('K2','cra','Weaver enterprises supported','enterprises',[0,2,2,3,3,2,3,2,2,3,2,0],[0,1,2,2,3,2,2,2,2,null,null,null],18,11.9,'A','C','v2',16),
X('W1','was','Household toilets completed','toilets',[5,10,15,10,5,10,20,20,20,15,10,10],[4,8,12,8,3,8,15,17,19,null,null,null],36,21.4,'B','','v3',94),
X('W2','was','Water station quality checks','checks',[20,20,20,20,20,20,20,20,20,20,20,20],[20,19,20,20,20,20,18,20,20,null,null,null],9,6.3,'B','','v4',2360),
X('N1','nut','Nutrition gardens planted','gardens',[0,40,140,180,140,80,60,60,60,60,40,40],[0,22,81,102,92,51,42,44,43,null,null,null],16,12.8,'B','A','v1',477),
X('N2','nut','Cooking demonstrations at anganwadis','sessions',[8,8,8,8,8,8,8,8,8,8,8,8],[8,8,7,8,8,8,8,7,8,null,null,null],7,3.1,'B','','v4',910),
X('H1','hea','People screened at village camps','people',[400,600,600,600,600,600,700,700,700,600,600,500],[420,588,611,560,634,602,722,690,711,null,null,null],31,22.7,'B','','v4',5538)];
const SUM=a=>a.reduce((x,y)=>x+(y||0),0),done=a=>a.act.filter(v=>v!=null).length,todate=a=>{const n=done(a);return{n,p:SUM(a.plan.slice(0,n)),a:SUM(a.act.slice(0,n)),t:SUM(a.plan)}},pct=a=>{const x=todate(a);return x.p?Math.round(100*x.a/x.p):100},rag=v=>v>=95?['g','On track']:v>=80?['a','Watch']:['r','Behind'],
prog=(k,L)=>{const A=L.filter(a=>a.p===k);return{k,n:PR[k][0],o:PR[k][1],A,pct:Math.round(SUM(A.map(a=>pct(a)*a.b))/SUM(A.map(a=>a.b))),b:SUM(A.map(a=>a.b)),s:SUM(A.map(a=>a.s))}},
/* households: activities that reach the same villages (same grp) count once */
reach=L=>{const G={};for(const a of L)G[a.grp]=Math.max(G[a.grp]||0,a.hh);return{sum:SUM(L.map(a=>a.hh)),once:SUM(Object.values(G))}},
revise=(L,f,t,v)=>{const a=L.find(x=>x.id===f),b=L.find(x=>x.id===t);if(!a||!b||a===b)return'Choose two different activities';if(!(v>0))return'Enter an amount above zero';if(v>a.b-a.s+1e-9)return`Only ${lakh(a.b-a.s)} is unspent in “${a.t}”`;return''},
move=(L,f,t,v)=>L.map(a=>a.id===f?{...a,b:+(a.b-v).toFixed(2)}:a.id===t?{...a,b:+(a.b+v).toFixed(2)}:a);
/* 3.7 approvals: the same pattern for every kind of request */
const S=(w,st='',at='',nt='')=>({w,st,at,nt});
const APP=[
{id:'R-074',k:'Budget revision',t:'Move ₹1.5 lakh to nutrition gardens',by:'Padma Reddy',on:D(2026,12,30),due:D(2027,1,6),x:'More saplings are needed in 14 villages after the November rain. The money comes from cooking demonstrations, where kitchens were lent free of charge.',mv:['N2','N1',1.5],steps:[S('Finance','ok','31 December','Unspent amount checked.'),S('meera')]},
{id:'R-075',k:'Contract',t:'Water testing laboratory, one year',by:'Farida Khan',on:D(2026,12,29),due:D(2027,1,7),x:'Yearly contract for 240 samples. Three quotations are attached. The lowest one meets the standard.',steps:[S('latha'),S('meera')]},
{id:'R-076',k:'Policy',t:'Travel policy, version 3',by:'Sunita Bose',on:D(2026,12,28),due:D(2027,1,11),x:'Adds safe travel rules for field visits after dark and one form for all claims.',steps:[S('Finance','ok','30 December'),S('latha'),S('meera')]},
{id:'R-077',k:'New colleague',t:'Field coordinator, Paderu: laptop and access',by:'Sunita Bose',on:D(2027,1,2),due:D(2027,1,8),x:'Joins on 11 January. Needs a laptop, a Microsoft 365 account and access to the livelihoods site only.',steps:[S('arun'),S('IT')]},
{id:'R-073',k:'Asset disposal',t:'Three printers beyond repair',by:'Latha Rao',on:D(2026,12,22),due:D(2027,1,5),x:'The repair quotation is higher than the book value. An e-waste certificate will be filed.',steps:[S('Finance','ok','24 December'),S('meera')]},
{id:'R-071',k:'Board action',t:'Publish the annual report',by:'Meera Varma',on:D(2026,12,18),due:D(2026,12,30),x:'Action 4 from the board meeting.',steps:[S('latha','ok','22 December'),S('meera','ok','23 December')]}];
const ast=a=>a.steps.some(s=>s.st==='no')?['r','Sent back']:a.steps.every(s=>s.st)?['g','Approved']:['b','Waiting'],turn=a=>ast(a)[1]==='Waiting'?a.steps.find(s=>!s.st).w:'',pn=w=>PEOPLE[w]?.n||w;
/* 3.5 what VCF owns, 3.6 what goes to people */
const O=(id,t,c,w,v,bk,fin,war,ver)=>({id,t,c,w,v,bk,fin,war,ver});
const OWN=[O('VCF-0142','Laptop, 14 inch','Arun Teja','Paderu',0,52,52,D(2028,3,14),D(2026,9,12)),O('VCF-0143','Laptop, 14 inch','Padma Reddy','Vijayawada',0,52,52,D(2028,3,14),D(2026,9,12)),O('VCF-0118','Projector','Office pool','Vijayawada',0,38,38,D(2026,8,30),D(2026,3,20)),O('VCF-0097','Motorcycle','Field pool','Paderu',0,86,86,D(2025,6,1),D(2026,9,14)),O('VCF-0151','Tablet, 10 inch','Farida Khan','Bantumilli',0,24,24,D(2027,11,2),D(2026,11,8)),O('VCF-0156','Water test kit','Farida Khan','Bantumilli',0,31,28,D(2027,6,30),D(2026,11,8)),O('VCF-0063','Printer','Office pool','Vijayawada',0,19,0,D(2023,1,10),D(2025,12,2)),O('VCF-0160','Tablet, 10 inch','Joseph Anand','Vijayawada',0,24,24,D(2027,12,12),D(2026,12,14))].map(({v,...o})=>o);
const stale=o=>TODAY-o.ver>270,diffs=L=>L.filter(o=>o.bk!==o.fin);
const STG=['Ordered','Received','Handed over','Visit done'];
const G=(id,t,p,don,v,to,st,on)=>({id,t,p,don,v,to,st,on});
const GIV=[G('P-311','Solar dryer for turmeric','liv','Livelihoods grant','Paderu','Farmer group, 22 members',1,D(2026,12,28)),G('P-312','Polishing drum','liv','Livelihoods grant','Araku Valley','Farmer group, 31 members',2,D(2026,12,9)),G('P-308','Handloom, 48 inch','cra','Crafts grant','Venkatagiri','Household ref. CR-0221',3,D(2026,11,20)),G('P-314','Jacquard attachment','cra','Crafts grant','Venkatagiri','Household ref. CR-0240',0,D(2026,12,30)),G('P-309','Water purifier unit','was','Water grant','Bantumilli','Village water committee',3,D(2026,10,16)),G('P-315','Growth monitoring scale','nut','Nutrition grant','Kruthivennu','Anganwadi centre 7',2,D(2026,11,2)),G('P-316','Coffee pulper','liv','Livelihoods grant','Chintapalli','Farmer group, 18 members',0,D(2027,1,2))];
const visit=x=>x.st===2&&TODAY-x.on>60;
/* 3.2 documents: labels instead of folders */
const F=(id,t,s,k,l,v,o,on,rev)=>({id,t,s,k,l,v,o,on,rev});
const DOCS=[F('D-01','Travel policy','Policies','Policy',1,'2.0','Sunita Bose',D(2025,6,2),D(2027,1,31)),F('D-02','Livelihoods grant agreement','Livelihoods','Agreement',2,'1.0','Arun Teja',D(2026,3,28),D(2027,3,31)),F('D-03','Livelihoods work plan 2026-27','Livelihoods','Work plan',1,'3.1','Arun Teja',D(2026,10,5),D(2027,3,31)),F('D-04','Board minutes, 18 December','Board','Minutes',3,'0.2','Latha Rao',D(2026,12,21),D(2027,1,12)),F('D-05','Water quality report, November','Water and sanitation','Report',0,'1.0','Farida Khan',D(2026,12,4),D(2027,12,4)),F('D-06','Loom handover form','Crafts','Form',1,'1.4','Ravi Kumar',D(2026,8,19),D(2027,8,19)),F('D-07','Office lease, Vijayawada','Contracts','Contract',2,'1.0','Latha Rao',D(2024,4,1),D(2027,2,15)),F('D-08','Salary structure','Human resources','Record',3,'4.0','Sunita Bose',D(2026,4,1),D(2027,4,1)),F('D-09','Training material: nutrition garden','Nutrition','Training',0,'2.3','Padma Reddy',D(2026,7,11),D(2027,7,11)),F('D-10','Audit report 2025-26','Finance','Report',1,'1.0','Kiran Das',D(2026,9,4),D(2027,9,30)),F('D-11','Village camp checklist','Health','Form',1,'1.2','Joseph Anand',D(2026,10,22),D(2027,10,22)),F('D-12','Procurement policy','Policies','Policy',1,'3.0','Latha Rao',D(2026,3,10),D(2027,3,10))];
const LV=['Public','Internal','Confidential','Restricted'],sees=(me,d)=>d.l<3||CAN[me].includes('see:Restricted');
const LOG=[['4 January, 9:20','Kiran Das','Uploaded challan-december.pdf to C-121'],['4 January, 8:00','System','Escalated C-118 to Meera Varma, 4 days late'],['2 January, 16:45','Sunita Bose','Submitted R-077, new colleague in Paderu'],['31 December, 17:10','Finance','Approved step 1 of R-074'],['30 December, 11:25','Padma Reddy','Submitted R-074, budget revision'],['28 December, 15:02','Arun Teja','Recorded receipt of P-311, solar dryer']];
/* one search over every register; a restricted record is not even named */
const nz=s=>String(s).toLowerCase().normalize('NFKD').replace(/[^a-z0-9 ]+/g,' ').replace(/\s+/g,' ').trim(),find=(q,me,st)=>{const W=nz(q).split(' ').filter(Boolean);if(!W.length)return[];const R=[...st.comp.map(c=>['Compliance','compliance/'+c.id,c.t,`${c.id}, ${cst(c)[1].toLowerCase()}, ${c.o}`,c.a]),...st.act.map(a=>['Work plan','plan/'+a.id,a.t,`${PR[a.p][0]}, ${pct(a)}% of plan`,'activity']),...st.app.map(a=>['Approvals','approvals/'+a.id,a.t,`${a.id}, ${a.k.toLowerCase()}, ${ast(a)[1].toLowerCase()}`,a.by]),...st.own.map(o=>['VCF assets','assets/'+o.id,o.t,`${o.id}, ${o.c}, ${o.w}`,'']),...st.giv.map(o=>['Programme assets','given/'+o.id,o.t,`${o.id}, ${o.v}, ${STG[o.st].toLowerCase()}`,o.to]),...st.doc.filter(d=>sees(me,d)).map(d=>['Documents','documents/'+d.id,d.t,`${d.k}, version ${d.v}, ${d.o}`,d.s])];
return R.map(r=>{const t=nz(r[2]),a=nz(r.join(' '));let s=0;for(const w of W){if(!a.includes(w))return null;s+=t.startsWith(w)?4:(' '+t).includes(' '+w)?3:1}return{r,s}}).filter(Boolean).sort((a,b)=>b.s-a.s).map(x=>x.r)};
const P='vc-',get=(k,d)=>{try{const v=localStorage.getItem(P+k);return v===null?d:JSON.parse(v)}catch{return d}},set=(k,v)=>{try{localStorage.setItem(P+k,JSON.stringify(v))}catch{}},reset=()=>{try{for(const k of Object.keys(localStorage))if(k.startsWith(P))localStorage.removeItem(k)}catch{}},
all=()=>({comp:get('comp',COMP),act:get('act',ACT),app:get('app',APP),own:get('own',OWN),giv:get('giv',GIV),doc:get('doc',DOCS),log:get('log',LOG)});
g.VC={D,TODAY,MN,FM,day,dm,iso,un,addM,num,lakh,pl,esc,PEOPLE,CAN,AREAS,RP,cst,ladder,esclt,next,PR,GOALS,SUM,todate,done,pct,rag,prog,reach,revise,move,ast,turn,pn,stale,diffs,STG,visit,LV,sees,find,get,set,reset,all};
})(typeof window==='undefined'?globalThis:window);
