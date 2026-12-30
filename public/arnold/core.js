/* City of Arnold website concept by PyTech Digital. City facts: arnoldmo.org, read December 30, 2026. People, requests, drafts, alerts and figures are sample data. */
(g=>{'use strict';
const Y0=Date.UTC(2027,0,1),mk=(y,m,d)=>(Date.UTC(y,m-1,d)-Y0)/864e5,D=n=>new Date(Y0+n*864e5),F=o=>{const f=new Intl.DateTimeFormat('en-US',{timeZone:'UTC',...o});return n=>f.format(D(n))},day=F({weekday:'long',month:'long',day:'numeric'}),dayy=F({weekday:'long',month:'long',day:'numeric',year:'numeric'}),md=F({month:'long',day:'numeric'}),mdy=F({month:'long',day:'numeric',year:'numeric'}),wd=n=>D(n).getUTCDay(),TODAY=mk(2027,1,6),NOW=10;
const iso=s=>{const m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(s||'');return m?mk(+m[1],+m[2],+m[3]):null};
const CAT={home:'Home and property',util:'Trash and utilities',road:'Streets',parks:'Parks and recreation',gov:'Government and business'};
/* one record per service. body is light markup: "## heading", "- list item", "1. step", blank line = paragraph */
const SV={
trash:{t:'Trash and recycling',url:'trash.html',cat:'util',dept:'Public Works',ic:'trash-2',kw:'trash garbage rubbish recycling recycle pickup picked bin can waste missed collection',
sum:'Republic Services collects trash and recycling in Arnold. Find your next pickup day, including holiday changes.',
facts:[['Collected by','Republic Services'],['Missed pickup','636-947-5959'],['Phone hours','Monday to Friday, 7:30 a.m. to 5 p.m.']],tel:'636-947-5959',
body:`## Holiday schedule
Pickup moves one day later in a week with one of these holidays, from the day of the holiday onward:
- New Year’s Day
- Memorial Day
- Labor Day
- Thanksgiving
- Christmas

## If your pickup was missed
Call Republic Services at 636-947-5959. The company runs the routes and can send a truck back.`,rel:['bills','report','snow']},
snow:{t:'Snow removal',url:'snow.html',cat:'road',dept:'Public Works',ic:'snowflake',img:'snow',alt:'An orange plow truck clears a residential street at dawn',kw:'snow plow plows plowed plowing ice icy salt winter street road shovel sidewalk',
sum:'City crews clear about 85 miles of city streets. State highways are cleared by the Missouri Department of Transportation.',
facts:[['City streets','About 85 miles'],['State roads','Jeffco Blvd, Telegraph Rd (231), Highway 141'],['State road contact','MoDOT']],tel:'636-296-2100',
body:`## How you can help
- Park in your driveway, so plows can clear the street to the curb.
- Keep children and pets away from a working plow.
- Allow extra time. Crews treat the busiest streets before quiet ones.

## Who clears which road
The city clears city streets. The state clears Jeffco Boulevard, Telegraph Road (State Road 231) and Highway 141.`,rel:['report','power','trash']},
shed:{t:'Building permits',url:'permits.html',cat:'home',dept:'Community Development',ic:'hammer',img:'deck',alt:'Tools and building plans on a half-finished backyard deck',kw:'shed permit permits build building garage deck wall construction remodel addition plans zoning',
sum:'Find out whether your project needs a permit, how far it must sit from the property line, and when to apply.',
facts:[['Apply','At least two weeks before work starts'],['Office','Community Development']],tel:'636-282-2378',
body:`## Projects that need a permit
- Sheds larger than 200 square feet
- Retaining walls taller than two feet
- Rebuilding a deck

## Distance from the property line
A shed larger than 120 square feet must stand 15 feet from the rear line and 8 feet from the side lines.

## How to apply
1. Draw a simple site plan that shows the project and the property lines.
2. Apply through the city’s MyGov portal at least two weeks before work starts.
3. Wait for approval, then schedule the inspections listed on your permit.`,rel:['move','work','report']},
move:{t:'Moving to Arnold',url:'moving.html',cat:'home',dept:'Community Development',ic:'house',kw:'move moving new home house rent renting tenant occupancy buy bought sell inspection resident',
sum:'Every household needs an occupancy permit. The permit is free. A home is inspected when it is sold or gets a new tenant.',
facts:[['Occupancy permit','Free'],['Inspection','$50']],tel:'636-282-2378',
body:`## Before you move in
1. The owner schedules the inspection. The fee is $50.
2. Apply for your occupancy permit. It is free.
3. Set up trash, water, gas and electricity.

## Useful next steps
- Register dogs and cats older than six months.
- Check your trash pickup day.`,rel:['bills','trash','pets']},
pets:{t:'Pets and registration',url:'pets.html',cat:'home',dept:'City Hall',ic:'paw-print',kw:'pet pets dog dogs cat cats animal animals puppy kitten rabies register license lost found leash',
sum:'A household may keep up to five animals: no more than three dogs and no more than five cats. Dogs and cats must be registered.',
facts:[['Animals per home','Up to 5'],['Dogs','Up to 3'],['Cats','Up to 5']],tel:'636-296-2100',
body:`## Registering a dog or cat
Dogs and cats older than six months need a current rabies vaccination and a city registration.
1. Ask your veterinarian for the rabies certificate.
2. Bring or send the certificate to City Hall.
3. Attach the tag to the collar.`,rel:['report','park','move']},
bills:{t:'Utility bills',url:'utilities.html',cat:'util',dept:'Finance',ic:'droplets',kw:'bill bills pay water gas stormwater sewer utility utilities spire',
sum:'The city bills stormwater only. Water, gas and electricity come from separate companies, listed here with their phone numbers.',
facts:[['Stormwater','City of Arnold, pay online'],['Water','Two providers, by address'],['Gas','Spire, 800-887-4173']],tel:'636-296-2100',
body:`## Who to call
- Water: Missouri American Water, 866-430-0820
- Water: Water District 1, 636-296-0659
- Gas: Spire, 800-887-4173
- Electricity: Ameren, 800-552-7583

## Stormwater
Stormwater is billed by the city. You can pay online at any time.`,rel:['power','trash','move']},
power:{t:'Power outages',url:'power.html',cat:'util',dept:'Public Works',ic:'zap',kw:'power outage electric electricity lights dark blackout ameren wire wires storm',
sum:'Ameren runs the electric grid in Arnold. Report an outage to Ameren, and stay away from any wire on the ground.',
facts:[['Report an outage','Ameren, 800-552-7583'],['In danger','Call 911']],tel:'800-552-7583',
body:`## During an outage
- Treat every fallen wire as live. Stay away and call 911 if somebody is in danger.
- Report the outage, even if a neighbor already has.
- Treat a dark traffic signal as a four-way stop.`,rel:['bills','snow','report']},
report:{t:'Report a problem',url:'report.html',cat:'road',dept:'Community Development',ic:'megaphone',kw:'report problem complaint complain neighbor weeds grass junk violation pothole broken light noise abandoned graffiti',
sum:'Tell us about a pothole, a dark street light, tall weeds or another problem. You get a tracking number right away.',
facts:[['By phone','636-296-0596']],tel:'636-296-0596',
body:`## What happens next
1. Your report goes straight to the right department.
2. An inspector or a crew looks at the place.
3. You can follow every step with your tracking number.`,rel:['snow','shed','trash']},
park:{t:'Reserve a pavilion',url:'pavilions.html',cat:'parks',dept:'Parks and Recreation',ic:'trees',img:'park',alt:'A timber picnic pavilion beside a small lake',kw:'pavilion park picnic party birthday reserve reservation rent rental book booking shelter reunion',
sum:'Reserve a pavilion in one of three city parks, up to 364 days ahead. Check your date and see when the deposit is due back.',
facts:[['Reserve','Up to 364 days ahead'],['Deposit','$150, refundable']],tel:'636-282-6680',
body:`## Parks with pavilions
- Arnold City Park
- Ferd B. Lang Park
- Strawberry Creek Nature Area

## Deposit
The deposit is $150. Cancel at least 30 business days before your date to get a refund.`,rel:['rec','pets','report']},
rec:{t:'Recreation Center',url:'recreation.html',cat:'parks',dept:'Parks and Recreation',ic:'waves',img:'pool',alt:'Morning light falls through tall windows onto an indoor lap pool',kw:'rec center recreation gym pool swim swimming fitness workout basketball track court membership exercise hours',
sum:'Pool, weight room and gym courts at 1695 Missouri State Road. Open every day of the week.',
facts:[['Address','1695 Missouri State Road'],['Rentals','636-282-6680']],tel:'636-282-2380',
body:`## Outdoor pool
The outdoor pool is open from the end of May through August. Members swim from 11 a.m. to 7 p.m., and everyone else from 11:30 a.m. to 7 p.m.`,rel:['park','report','trash']},
hall:{t:'City Council meetings',url:'government.html',cat:'gov',dept:'City Clerk',ic:'landmark',img:'council',alt:'An empty council chamber with a curved wooden dais',kw:'council meeting mayor agenda minutes vote speak alderman ward government hall clerk board commission records',
sum:'The City Council meets on the first and third Thursday of each month at 7 p.m. in City Hall. Meetings are open to the public.',
facts:[['Place','City Hall, 2101 Jeffco Blvd'],['Time','7 p.m.'],['Watch','Live on YouTube']],tel:'636-296-2100',
body:`## Speaking at a meeting
Public comment is at the start of every meeting. Come a few minutes early and sign in with the City Clerk.

## Who serves on the council
The mayor is elected by the whole city. Each of the four wards elects two council members.`,rel:['report','work','ticket']},
ticket:{t:'Pay a traffic ticket',url:'tickets.html',cat:'gov',dept:'Municipal Court',ic:'gavel',kw:'ticket traffic speeding fine court citation parking judge',
sum:'Pay a traffic ticket online, or contact the Municipal Court if you want to see a judge.',
facts:[['Office','Municipal Court'],['Address','2101 Jeffco Blvd']],tel:'636-296-2100',
body:`## Before you pay
1. Keep the ticket at hand. You need the number on it.
2. Paying the ticket closes the case.
3. If you want to see a judge, do not pay online. Contact the court before the date on the ticket.`,rel:['hall','work','report']},
work:{t:'Business licenses',url:'business.html',cat:'gov',dept:'City Clerk',ic:'briefcase',kw:'business license licence contractor company shop open opening start work electrician plumber insurance',
sum:'Contractors need a city business license before they work in Arnold. Electricians and plumbers also need a specialty license.',
facts:[['Office','City Clerk'],['Specialty bond','$5,000']],tel:'636-296-2100',
body:`## What to bring
- Proof of insurance
- Electricians and plumbers: a specialty license application and a $5,000 bond

## How to apply
1. Apply with the City Clerk at City Hall.
2. Pay the license fee.
3. Keep the license with you on the job.`,rel:['shed','ticket','hall']}};
const AK=Object.keys(SV),A=Object.fromEntries(AK.map(k=>[k,[SV[k].t,SV[k].dept,SV[k].kw+' '+SV[k].t.toLowerCase(),SV[k].sum]])),TOP=['trash','snow','shed','park','rec','report','hall','bills'];
const DEPTS=[['City Administrator','636-296-2100'],['City Clerk','636-296-2100'],['Community Development','636-282-2378'],['Finance','636-296-2100'],['Municipal Court','636-296-2100'],['Parks and Recreation','636-282-2380'],['Police','636-296-2100'],['Public Works','636-296-2100']],BOARDS=['Aging and Disabilities','Beautification','Board of Adjustment','Board of Appeals','Community Foundation','Historic Preservation','Parks and Recreation','Personnel','Planning','Police Personnel','Tourism','Veterans'];
const STOP=new Set('a an the i my me is are am was were be been do does did can could may to of in on for and or not no it this that there how what when where who which why will would have has had need want get got with at from you your we our please much many'.split(' ')),W=s=>String(s).toLowerCase().replace(/[’']/g,'').split(/[^a-z0-9]+/).filter(w=>w.length>1&&!STOP.has(w)),st=w=>w.length>4?w.replace(/(ing|ed|es|s)$/,''):w.replace(/s$/,'');
const ed=(a,b)=>{if(Math.abs(a.length-b.length)>1)return 9;let i=0;while(i<a.length&&a[i]===b[i])i++;const x=a.slice(i),y=b.slice(i);if(x.slice(1)===y.slice(1)||x.slice(1)===y||x===y.slice(1)||(x[0]===y[1]&&x[1]===y[0]&&x.slice(2)===y.slice(2)))return 1;return 9};
/* plain words in, the best answer out. Small typing errors are fine. */
const find=(q,own=[])=>{const w=W(q),R=[];for(const[k,ws]of[...AK.map(k=>[k,A[k][2].split(' ')]),...own.map(o=>[o.k,W(o.q)])]){let s=0;for(const x of w){let b=0;for(const y of ws)b=Math.max(b,x===y?3:st(x)===st(y)?2.6:x.length>4&&y.length>4&&ed(x,y)===1?1.8:x.length>3&&y.startsWith(x)?1.6:0);s+=b}if(s>0)R.push([k,s])}return R.sort((a,b)=>b[1]-a[1]).map(r=>r[0])};
/* trash: after a holiday, everything in that week is one day later */
const HOL=[[2027,1,1,'New Year’s Day'],[2027,5,31,'Memorial Day'],[2027,9,6,'Labor Day'],[2027,11,25,'Thanksgiving'],[2027,12,25,'Christmas']].map(h=>[mk(h[0],h[1],h[2]),h[3]]);
const trash=(w,t=TODAY)=>{for(let m=t-(wd(t)+6)%7-7;;m+=7){const b=m+w-1,h=HOL.find(h=>h[0]>=m&&h[0]<=b),d=b+(h?1:0);if(d>=t)return{d,h:h?h[1]:null}}};
const road=s=>/jeffco|telegraph|\b141\b|\b231\b|state road 231/i.test(s)?'modot':'city',shed=(a,b)=>({a:a*b,permit:a*b>200,back:a*b>120,start:TODAY+14});
const bizBack=(n,k)=>{while(k){n--;if(wd(n)%6)k--}return n},pav=d=>({open:d-364,dep:d-30,ref:bizBack(d,30),ok:d>TODAY&&d-364<=TODAY});
const thu=(t=TODAY)=>{for(let n=t;;n++)if(wd(n)===4){const q=D(n).getUTCDate();if(q<8||(q>14&&q<22))return n}},HRS=[[9,16],[5.5,20],[5.5,20],[5.5,20],[5.5,20],[5.5,16],[7,18]],fee=(a,s)=>a*6+s*5;
/* the text check: what a reader, or a screen reader, trips over */
const HARD={'prior to':'before',utilize:'use',commence:'start',commencing:'from',commencement:'start',patrons:'visitors',obtain:'get','in order to':'to',shall:'must',pursuant:'under',terminate:'end',facilitate:'help',approximately:'about','with regard to':'about',endeavor:'try',purchase:'buy','at this time':'now',subsequent:'next',regarding:'about','between the hours of':'from'},HR=Object.keys(HARD).sort((a,b)=>b.length-a.length);
const LINK=['arnoldmo.org','arnoldmo.org/events','arnoldmo.org/how-do-i','arnoldmo.org/winterweather','arnoldmo.org/community/rec-center','arnoldmo.org/community/utilities-services','arnoldmo.org/report-a-code-violation','arnoldmo.org/contact-the-city','ameren.com'],sent=t=>t.replace(/^## .*$/gm,'').replace(/^(- |\d+\. )(.*?)[.!?]?$/gm,'$2.').replace(/:$/gm,'.').replace(/\b([ap])\.m\.(?=\s+[A-Z]|\s*$)/gm,'$1m.').replace(/\b([ap])\.m\./gi,'$1m').split(/(?<=[.!?])\s+/).map(s=>s.trim()).filter(Boolean),check=t=>{const o=[];for(const h of HR)if(new RegExp('\\b'+h+'\\b','i').test(t)&&!o.some(x=>x.w?.includes(h)))o.push({t:`“${h}”: try “${HARD[h]}”`,w:h});if(/\bclick here\b|\bread more\b/i.test(t))o.push({t:'“Click here” means nothing to a screen reader. Name the destination',c:1});for(const u of t.match(/\b[\w.-]+\.(?:org|com|gov|us)\b[\w\/-]*/gi)||[])if(!LINK.includes(u.toLowerCase().replace(/^www\./,'').replace(/\/$/,'')))o.push({t:`Broken link: ${u}`,b:1});const up=t.match(/\b[A-Z]{4,}\b/g);if(up)o.push({t:'Avoid capitals: '+up[0],u:1});for(const s of sent(t)){const n=s.split(/\s+/).length;if(n>22)o.push({t:`A sentence runs to ${n} words. Aim for 20 or fewer`,l:1})}if(t.trim().length<20)o.push({t:'The page has no content',e:1});return o};
const easy=t=>{let r=t.replace(/\b[A-Z]{4,}\b/g,w=>w.toLowerCase()).replace(/between the hours of (.+?) and /gi,'from $1 to ');for(const h of HR)r=r.replace(new RegExp('\\b'+h+'\\b','gi'),HARD[h]);r=r.replace(/,?\s*(for details )?click here:?\s+(?=[\w.-]+\.(org|com|gov))/gi,'. See ').replace(/,?\s*(for details )?click here\.?/gi,'.');return r.replace(/([ap]\.m\.)\./g,'$1').replace(/(^|\n|(?<!\b[ap]\.m)[.!?]\s+)([a-z])/g,(m,a,b)=>a+b.toUpperCase())};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const md2=t=>{const o=[];let L=null;const end=()=>{if(L){o.push(`</${L}>`);L=null}};for(const r of String(t).split('\n')){const s=r.trim();let m;if(!s){end();continue}if(m=/^## (.+)/.exec(s)){end();o.push(`<h2>${esc(m[1])}</h2>`)}else if(m=/^- (.+)/.exec(s)){if(L!=='ul'){end();o.push('<ul>');L='ul'}o.push(`<li>${esc(m[1])}</li>`)}else if(m=/^\d+\. (.+)/.exec(s)){if(L!=='ol'){end();o.push('<ol>');L='ol'}o.push(`<li>${esc(m[1])}</li>`)}else{end();o.push(`<p>${esc(s)}</p>`)}}end();return o.join('')};
/* Flesch-Kincaid school grade */
const syl=w=>{w=w.toLowerCase().replace(/[^a-z]/g,'');if(w.length<4)return 1;return Math.max(1,(w.replace(/(?:es|ed|e)$/,'').match(/[aeiouy]+/g)||[]).length)};
const grade=t=>{const c=String(t).replace(/^## .*$/gm,'').replace(/^(- |\d+\. )(.*?)([.!?])?$/gm,'$2.'),s=sent(c.replace(/\n+/g,' ')).length,w=(c.match(/[A-Za-z’']+/g)||[]);if(!w.length)return 0;return Math.max(1,Math.round(.39*w.length/Math.max(1,s)+11.8*w.reduce((a,x)=>a+syl(x),0)/w.length-15.59))};
/* word diff for the version history */
const diff=(a,b)=>{const X=a.split(/(\s+)/),Y=b.split(/(\s+)/),n=X.length,m=Y.length,T=Array.from({length:n+1},()=>new Uint16Array(m+1));for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)T[i][j]=X[i]===Y[j]?T[i+1][j+1]+1:Math.max(T[i+1][j],T[i][j+1]);const o=[],p=(k,s)=>{const l=o[o.length-1];if(l&&l[0]===k)l[1]+=s;else o.push([k,s])};let i=0,j=0;while(i<n||j<m){if(i<n&&j<m&&X[i]===Y[j]){p('=',X[i]);i++;j++}else if(i<n&&(j>=m||T[i+1][j]>=T[i][j+1])){p('-',X[i]);i++}else{p('+',Y[j]);j++}}return o};
const meet=(n,t=TODAY)=>{const o=[];for(let d=t;o.length<n;d=o[o.length-1]+1)o.push(thu(d));return o};
const hm=h=>{const x=Math.floor(h)%12||12,m=h%1?':30':'';return x+m+(h<12?' a.m.':' p.m.')},WD=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const TYPE=[['Pothole or street damage','Public Works',3],['Street light out','Public Works',5],['Tall weeds or junk','Community Development',10],['Building work without a permit','Community Development',5],['Park or playground','Parks and Recreation',5],['Something else','City Hall',5]];
/* target day for an answer: working days */
const due=(d,k)=>{while(k){d++;if(wd(d)%6)k--}return d};
const J=(id,x,p,n,ty,d,s,who)=>({id,x,p,n,ty,d,s,who,due:due(d,TYPE[ty][2]),dept:TYPE[ty][1]});
const REQ=[J('AR-1048','Deep pothole in the right lane, about two feet wide','Maple Lane near No. 14','Dana Ruiz',0,0,'New',''),J('AR-1047','Street light has been dark since Sunday','Birch Street at Third','Ken Ostrow',1,4,'New',''),J('AR-1046','Couch and mattresses left on the sidewalk','Cedar Court 3','Lila Moss',2,3,'In progress','Dale'),J('AR-1045','Swing chain is broken at the small playground','Arnold City Park','Priti Anand',4,3,'In progress','Rosa'),J('AR-1044','Curb broken by a truck','Oak Ridge Drive 220','Tom Whitlock',0,-5,'In progress','Dale'),J('AR-1043','Sign down after the storm','Elm Street at Ninth','Grace Lund',0,-6,'Closed','Dale')];
const PEOPLE={wes:{n:'Wes Calder',r:'Editor',d:'Parks and Recreation',i:'WC',can:['edit']},cleo:{n:'Cleo Hart',r:'Publisher',d:'Communications',i:'CH',can:['edit','publish','alert','team']},al:{n:'Al Novak',r:'Service manager',d:'Public Works',i:'AN',can:['alert','request']}};
const DRAFTS={rec:{t:SV.rec.t,sum:SV.rec.sum,st:'review',by:'wes',at:'Today, 9:40 a.m.',body:SV.rec.body+`

## Lap swimming
PRIOR TO arrival, patrons shall reserve a lane at the front desk between the hours of 5:30 a.m. and 9 a.m. For details click here: arnoldmo.org/pool-2019`},pets:{t:SV.pets.t,sum:SV.pets.sum,st:'draft',by:'wes',at:'Yesterday, 3:15 p.m.',body:SV.pets.body+`

## Lost pets
Call City Hall if you find a dog or a cat. Tell us the place and the color of the collar.`}};
/* next review day: every page has an owner and a date */
const REV={trash:85,snow:-7,shed:40,move:120,pets:60,bills:150,power:96,report:110,park:33,rec:24,hall:180,ticket:-2,work:75};
const DAYS=[212,240,265,198,120,96,188,231,254,310,402,288,341,376],SEEK=[['trash pickup',214],['snow plow',187],['shed permit',96],['rec center hours',91],['council meeting',58]],MISS=[['christmas tree pickup',23],['fireworks',9]];
const ALERT={ty:'Winter weather',t:'Snow is expected tonight. Please park in your driveway, so plows can clear the street.',k:'snow',end:TODAY+1};
const LOG=[['Today, 9:40 a.m.','Wes Calder','Submitted “Recreation Center” for approval'],['Today, 8:55 a.m.','Al Novak','Published alert “Winter weather”'],['Today, 8:30 a.m.','Dale Pruitt','Closed request AR-1043'],['Yesterday, 4:05 p.m.','Cleo Hart','Published “Snow removal”, version 4'],['Yesterday, 3:15 p.m.','Wes Calder','Saved a draft of “Pets and registration”'],['January 4, 11:20 a.m.','Cleo Hart','Changed the role of Rosa Beltran to Editor']];
/* everything the visitor changes stays in this browser */
const P='ar2-',get=(k,d)=>{try{const v=localStorage.getItem(P+k);return v===null?d:JSON.parse(v)}catch{return d}},set=(k,v)=>{try{localStorage.setItem(P+k,JSON.stringify(v))}catch{}},reset=()=>{try{for(const k of Object.keys(localStorage))if(k.startsWith(P))localStorage.removeItem(k)}catch{}};
const live=k=>({...SV[k],...get('pub',{})[k]});
g.AR={mk,D,day,dayy,md,mdy,wd,iso,TODAY,NOW,CAT,SV,A,AK,TOP,DEPTS,BOARDS,find,trash,HOL,road,shed,pav,thu,meet,HRS,hm,WD,fee,check,easy,grade,diff,md2,esc,TYPE,due,REQ,PEOPLE,DRAFTS,REV,DAYS,SEEK,MISS,ALERT,LOG,get,set,reset,live};
})(typeof window==='undefined'?globalThis:window);
