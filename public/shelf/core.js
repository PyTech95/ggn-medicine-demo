/* The rules, free of the page. Team names marked * are on the public tender page of the Foundation. Everything else here is an example. */
(function(g){
const T='2027-06-14',D=s=>new Date(s+'T12:00:00Z'),left=(a,b=T)=>Math.round((D(a)-D(b))/864e5),plusY=(s,n)=>`${+s.slice(0,4)+n}${s.slice(4)}`;
const say=(s,o={day:'numeric',month:'long',year:'numeric'})=>new Intl.DateTimeFormat('en-GB',{...o,timeZone:'UTC'}).format(D(s));
/* What is the document called, without the noise people add? A year stays: the report of 2025 is not the report of 2024. */
const NOISE=/\b(final|finally|new|newest|latest|last|old|copy of|copy|draft|clean|signed|updated|update|edited|edits|approved|use this( one)?|real|version|ver|v|rev|r)\b/g;
const base=f=>{let s=f.trim().replace(/\.[a-z0-9]{2,4}$/i,'').replace(/([a-z])([A-Z])/g,'$1 $2').toLowerCase().replace(/[_\-.+]+/g,' ').replace(/\(\d+\)/g,' ').replace(/\b(v|ver|version|rev|r)\s?\d+(\s\d+)?\b/g,' ').replace(/\b\d{1,2} \d{1,2} (\d{2}|\d{4})\b/g,' ').replace(/\b(\d{4}) ?(\d{2}) ?(\d{2})\b/g,' ').replace(NOISE,' ');const y=s.match(/\b(19|20)\d\d\b/g)||[];s=s.replace(/\b(?!(19|20)\d\d\b)\d+\b/g,' ').replace(/[^\p{L}\d ]/gu,' ').replace(/\s+/g,' ').trim();return s||f.trim().toLowerCase()};
const vno=f=>{const m=f.toLowerCase().replace(/[_\-]+/g,' ').match(/\b(?:v|ver|version|rev)\.?\s?(\d+(?:[. ]\d+)?)\b/);return m?parseFloat(m[1].replace(' ','.')):null};
const group=L=>{const m=new Map();L.map(x=>x.trim()).filter(Boolean).forEach(f=>{const k=base(f).split(' ').sort().join(' ');if(!m.has(k))m.set(k,{t:base(f),f:[]});m.get(k).f.push(f)});return[...m.values()].map(x=>{const n=x.f.map(vno),top=Math.max(...n.map(v=>v??-1)),w=x.f.filter((_,i)=>n[i]===top);/* one clear highest number is a hint, never a decision */return{...x,hint:x.f.length>1&&top>=0&&w.length===1?w[0]:null}}).sort((a,b)=>b.f.length-a.f.length)};
const TRY=['Travel Policy FINAL.docx','Travel_policy_v3.docx','travel policy final v2 (1).docx','Copy of Travel Policy.docx','TravelPolicy_latest_USE THIS.docx','Annual report 2024.pdf','Annual report 2025.pdf','Annual_Report_2025_final_v4.pdf','Grant agreement template.docx'];
/* four domains (example names) and their colours */
const DOM={sci:['Science programmes','#f4c430'],gro:['Grants and finance','#f2694a'],peo:['People and operations','#8fd3f4'],lea:['Learning and evidence','#c7e36b']};
const W={all:'All staff',team:'The team',few:'Named people'};
const DOCS=[
{i:'d1',t:'Travel policy',k:'trip flight per diem allowance hotel',ty:'Policy',d:'peo',o:'Business Optimisation*',s:'ok',v:4,ap:'2026-11-02',rv:'2027-11-02',w:'all',keep:7,cp:['Travel Policy FINAL.docx','Travel_policy_v3.docx','travel policy final v2 (1).docx','Copy of Travel Policy.docx','TravelPolicy_latest_USE THIS.docx']},
{i:'d2',t:'Leave and public holidays',k:'vacation sick maternity absence days off',ty:'Policy',d:'peo',o:'People',s:'ok',v:3,ap:'2027-01-18',rv:'2028-01-18',w:'all',keep:7,cp:['Leave policy 2.docx','LEAVE new.docx']},
{i:'d3',t:'Grant agreement template',k:'contract grantee award sub-grant',ty:'Template',d:'gro',o:'Grants',s:'ok',v:6,ap:'2027-03-09',rv:'2027-09-09',w:'all',keep:10,cp:['Grant agreement template v5.docx','grant_agreement_OLD.docx','Agreement clean.docx']},
{i:'d4',t:'Site visit report template',k:'monitoring field trip form',ty:'Template',d:'lea',o:'Knowledge Management and MEAL*',s:'ok',v:2,ap:'2026-05-20',rv:'2027-05-20',w:'all',keep:5,cp:['site visit form.docx']},
{i:'d5',t:'Passwords and devices',k:'laptop security login phone lost',ty:'Policy',d:'peo',o:'Information Technology*',s:'ok',v:2,ap:'2026-07-01',rv:'2027-07-01',w:'all',keep:7,cp:['IT policy.pdf']},
{i:'d6',t:'Mid-term review of the fellowships',k:'evaluation fellows learning evidence',ty:'Report',d:'lea',o:'Knowledge Management and MEAL*',s:'ok',v:1,ap:'2027-04-22',rv:'2029-04-22',w:'all',keep:10,cp:['MTR fellowships final.pdf','MTR_fellowships_final_2.pdf']},
{i:'d7',t:'Budget for the year 2027 to 2028',k:'finance costs plan money',ty:'Plan',d:'gro',o:'Finance',s:'dr',v:3,ap:'',rv:'',w:'team',keep:10,cp:[]},
{i:'d8',t:'Salary bands',k:'pay grades people hr',ty:'Record',d:'peo',o:'People',s:'ok',v:2,ap:'2027-02-01',rv:'2028-02-01',w:'few',keep:10,cp:['bands.xlsx']},
{i:'d9',t:'Science meeting: guide for hosts',k:'event conference agenda',ty:'Guide',d:'sci',o:'Science programmes',s:'ok',v:1,ap:'2027-02-26',rv:'2028-02-26',w:'all',keep:3,cp:[]},
{i:'d10',t:'How we score a grant application',k:'review panel criteria assessment',ty:'Guide',d:'gro',o:'Grants',s:'rv',v:5,ap:'2026-06-10',rv:'2027-06-10',w:'all',keep:10,cp:['Scoring guide v4.docx']}];
const ST={ok:'Approved',dr:'Draft',rv:'New version waits for approval'};
/* who sees what: a locked paper does not even show its title */
const sees=(d,role)=>d.w==='all'||(d.w==='team'&&role!=='staff')||(d.w==='few'&&role==='lead');
const find=(q,L,role)=>{const w=q.toLowerCase().split(/[^\p{L}\d]+/u).filter(x=>x.length>1),V=L.filter(d=>sees(d,role));if(!w.length)return V;return V.map(d=>{let n=0;const t=d.t.toLowerCase(),r=(d.k+' '+d.ty+' '+d.o).toLowerCase();for(const x of w)n+=t.includes(x)?5:r.split(/[^\p{L}\d]+/u).some(z=>z.startsWith(x))?2:-3;return[n,d]}).filter(x=>x[0]>0).sort((a,b)=>b[0]-a[0]).map(x=>x[1])};
/* nothing gets lost: every file that was found has exactly one place */
const HEAP=[{i:'h1',t:'Risk register',f:[['Risk register.xlsx','2027-05-30','Shared drive, Finance'],['Risk register (1).xlsx','2027-05-30','Shared drive, Finance'],['Risk_Register_FINAL.xlsx','2026-11-12','Email folder']],same:[0,1]},{i:'h2',t:'Fellowship handbook',f:[['Handbook v2.docx','2026-08-03','Old SharePoint'],['Handbook v3 comments.docx','2027-02-14','Personal folder']],same:[]},{i:'h3',t:'Office plan of 2019',f:[['office plan 2019.pdf','2019-03-01','Shared drive, Admin']],same:[],old:1}];
const base0={found:1240,moved:903,copy:271,arch:60};/* example numbers */
const tally=dec=>{const r={...base0,wait:0};for(const h of HEAP){const x=dec[h.i];if(!x)r.wait+=h.f.length;else if(x==='arch')r.arch+=h.f.length;else{r.moved++;h.f.forEach((_,k)=>{if(k!==+x)h.same.includes(k)&&h.same.includes(+x)?r.copy++:r.arch++})}}r.ok=r.moved+r.copy+r.arch+r.wait===r.found;return r};
/* one template, three teams */
const BL={now:'What we do now',num:'Numbers',doc:'Our papers',ppl:'Who to ask',next:'What comes next'};
const TEAMS=[{i:'t1',n:'Mental health research',d:'sci',m:'We fund and connect people in Africa who study mental health.',on:['now','num','doc','ppl','next'],now:[['Reading 64 applications',70],['Training for 12 reviewers',100],['Data plan with two universities',35]],num:[['64','applications'],['11','countries'],['12','reviewers']],doc:['d10','d3'],ppl:[['Naledi','applications'],['Yusuf','data']],next:[['2027-06-21','Review panel, first day'],['2027-07-05','Letters to all applicants']]},
{i:'t2',n:'Information Technology*',d:'peo',m:'We keep your laptop, your login and your files working and safe.',on:['now','ppl','doc','next'],now:[['Moving the shared drives',55],['New login for travellers',20]],num:[['98%','of calls answered in a day']],doc:['d5'],ppl:[['Baraka','laptops'],['Efua','logins']],next:[['2027-06-19','Short pause of the file server, 6 to 7 am']]},
{i:'t3',n:'Knowledge Management and MEAL*',d:'lea',m:'We ask what worked, and keep the answer where you can find it.',on:['num','now','doc','next','ppl'],now:[['Lessons from the fellowships',90],['A glossary of 80 words',45]],num:[['14','reviews'],['3','lessons used this year']],doc:['d6','d4'],ppl:[['Tariro','reviews'],['Mamadou','field visits']],next:[['2027-06-30','Lunch talk: what we got wrong']]}];
g.SF={T,D,left,plusY,say,base,vno,group,TRY,DOM,W,DOCS,ST,sees,find,HEAP,base0,tally,BL,TEAMS};
})(typeof window==='undefined'?globalThis:window);
