/* Rules of the miniature railway. Dates with a source: programme 2027 and booking page of LMMES, read 29 December 2026. */
(g=>{'use strict';
const T='2027-02-16',D=s=>new Date(s+'T12:00:00Z'),iso=d=>d.toISOString().slice(0,10),add=(s,n)=>{const d=D(s);d.setUTCDate(d.getUTCDate()+n);return iso(d)},left=(d,t=T)=>Math.round((D(d)-D(t))/864e5),wd=s=>D(s).getUTCDay(),say=(s,o={weekday:'long',day:'numeric',month:'long'})=>new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',...o}).format(D(s));
const HOL={'2027-03-26':'Good Friday','2027-03-28':'Easter Sunday','2027-03-29':'Easter Monday','2027-05-03':'Bank holiday','2027-05-31':'Bank holiday','2027-08-30':'Bank holiday'},THU=['2027-07-29','2027-08-05','2027-08-12','2027-08-19','2027-08-26','2027-09-02'];
const S0='2027-03-28',S1='2027-10-31';
const run=d=>{if(HOL[d])return{at:'10.30 am',to:'3.45 pm',why:HOL[d]};if(THU.includes(d))return{at:'1 pm',to:'4 pm',why:'School holidays'};if(wd(d)===0&&d>='2027-04-04'&&d<=S1)return{at:'10.30 am',to:'3.45 pm',why:'Sunday'};return null};
const next=(d,off=[])=>{for(let i=0;i<400;i++){const x=add(d,i);if(run(x)&&!off.includes(x))return x}return null};
/* days that are taken in the public programme */
const EV={'2027-04-06':'Members run their own engines','2027-06-01':'Members run their own engines','2027-06-05':'GL5 meeting','2027-07-03':'Open day','2027-07-06':'Members run their own engines','2027-07-17':'Another birthday party','2027-08-03':'Members run their own engines','2027-09-07':'Members run their own engines','2027-10-05':'Members run their own engines'};
const days=()=>{const o=[];for(let d=S0;d<=S1;d=add(d,1))if([2,6].includes(wd(d)))o.push(d);return o};
const state=(d,R=[])=>{if(d<S0||d>S1||![2,6].includes(wd(d)))return{s:'no'};if(EV[d])return{s:'ev',t:EV[d]};if(R.some(r=>r.d===d&&r.s==='ok'))return{s:'ev',t:'Another party'};if(R.some(r=>r.d===d&&r.s==='new'))return{s:'ask',t:'Somebody has asked, no answer yet'};if(left(d)<60)return{s:'soon',t:'Less than two months: ring us first'};return{s:'free'}};
const cars=n=>Math.ceil(n/4),adults=cars,money=st=>150+(st?25:0);
const hm=m=>`${(m/60|0)-12}${m%60?'.'+m%60:''} pm`,TI=[840,870,900],end=m=>Math.min(m+120,990),slot=m=>`${hm(m)} to ${hm(end(m))}`;
const free=(d,R)=>days().find(x=>x>d&&wd(x)===wd(d)&&state(x,R).s==='free')||days().find(x=>x>d&&state(x,R).s==='free')||null;
const RULE=[['One adult rides at the back of each carriage and looks after the children.','Adults: one for every four children'],['Everybody stays seated, with feet in the foot wells. No leaning out and no rocking.','Until the guard asks you to get off'],['Steam engines spit spots of oil, soot and small sparks. We wear old clothes.','That is their nature'],['There is no first aider on site, but there is a first aid box.','You may use it']];
const JOB={dr:'Driver',gu:'Guard',si:'Signal box',cl:'Clubhouse and tea'};
/* examples: people, requests and helpers are made up */
const RQ=[{i:'r1',d:'2027-04-24',m:840,n:'Helen',k:8,st:1,a:'2027-02-12',s:'new',c:{}},{i:'r2',d:'2027-04-24',m:870,n:'Imran',k:14,st:0,a:'2027-02-14',s:'new',c:{}},{i:'r3',d:'2027-05-11',m:840,n:'A nursery in Carnforth',k:18,st:0,a:'2027-02-10',s:'new',c:{}},{i:'r4',d:'2027-06-12',m:840,n:'Katie',k:11,st:1,a:'2027-01-20',s:'ok',c:{dr:'Alan',si:'Pat'}},{i:'r5',d:'2027-09-11',m:870,n:'Owen',k:16,st:0,a:'2027-02-01',s:'ok',c:{dr:'Sue',gu:'Alan',cl:'Pat'}}];
g.RR={T,D,add,left,wd,say,HOL,THU,run,next,EV,days,state,cars,adults,money,hm,TI,end,slot,free,RULE,JOB,RQ,S0,S1};
})(typeof window==='undefined'?globalThis:window);
