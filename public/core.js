/* Pure logic, no page access. Runs the same in the browser and in tests. */
const NB=(()=>{
const FREE=45,ms=864e5,at=d=>Date.parse(d+'T12:00Z');
const isDate=d=>/^\d{4}-\d\d-\d\d$/.test(d||'')&&!isNaN(at(d))&&new Date(at(d)).toISOString().slice(0,10)===d;
const add=(d,n)=>new Date(at(d)+n*ms).toISOString().slice(0,10);
const days=(d,today)=>Math.round((at(today)-at(d))/ms);
/* full years on the day, so that a fifth birthday counts as five */
const years=(d,today)=>{const[a,b,c]=d.split('-').map(Number),[x,y,z]=today.split('-').map(Number);return x-a-(y<b||y===b&&z<c?1:0)};
/* fees set by the government: nothing within 45 days, 25 taka up to five years, 50 taka after that */
const fee=(d,today)=>days(d,today)<=FREE?0:years(d,today)<5?25:50;
const docs=(kind,d,today)=>{if(kind==='death')return['proof','deadid'];const n=days(d,today);return n<=FREE?['birthpaper','parentid','address']:years(d,today)<5?['epi','parentid','address']:['age','parentid','address']};
const bn=s=>/^[\u0980-\u09FF\u200c\u200d .:-]+$/.test((s||'').trim())&&/[\u0985-\u09B9]/.test(s),en=s=>/^[A-Za-z][A-Za-z .'-]*$/.test((s||'').trim());
/* people type digits in either script */
const lat=s=>String(s||'').replace(/[\u09E6-\u09EF]/g,c=>c.charCodeAt(0)-0x09E6);
const tel=s=>{const n=lat(s).replace(/[\s-]/g,'').replace(/^(\+?88)(?=01)/,'');return/^01[3-9]\d{8}$/.test(n)?n:null};
/* 17 digits, and the first four are the year of birth */
const brn=(s,today)=>{const n=lat(s).replace(/\s/g,'');if(!/^\d{17}$/.test(n))return null;const y=+n.slice(0,4);return y>=1850&&y<=+today.slice(0,4)?n:null};
const STEP={birth:['when','name','where','parents','papers','check'],death:['person','whend','where','teller','papers','check']};
/* the first thing wrong on each field; the page turns the codes into words */
const bad=(kind,step,d,papers,today)=>{const e={},need=(k,c='need')=>{if(!String(d[k]||'').trim())e[k]=c},nm=(b,n)=>{if(!d[b])e[b]='need';else if(!bn(d[b]))e[b]='bn';if(!d[n])e[n]='need';else if(!en(d[n]))e[n]='en'},dt=k=>{if(!isDate(d[k]))e[k]='date';else if(d[k]>today)e[k]='future';else if(years(d[k],today)>120)e[k]='old'};
if(step==='when'){dt('dob');need('sex','pick');need('order','pick')}
if(step==='name')nm('nb','ne');
if(step==='where'){need('place','pick');need('dist','pick');need('off','pick')}
if(step==='parents'){nm('mb','me');nm('fb','fe');if(d.mbrn&&!brn(d.mbrn,today))e.mbrn='brn';if(!tel(d.tel))e.tel='tel'}
if(step==='person'){if(!brn(d.brn,today))e.brn='brn';nm('nb','ne')}
if(step==='whend'){dt('dob');need('place','pick');const n=brn(d.brn,today);if(!e.dob&&n&&+d.dob.slice(0,4)<+n.slice(0,4))e.dob='before'}
if(step==='teller'){need('tn');need('rel','pick');if(!tel(d.tel))e.tel='tel'}
if(step==='papers'&&isDate(d.dob))docs(kind,d.dob,today).forEach(k=>{if(!papers[k])e['p-'+k]='paper'});return e};
const firstBad=(a,today)=>STEP[a.kind].slice(0,-1).find(s=>Object.keys(bad(a.kind,s,a.d,a.papers,today)).length)||null;
/* what leaves the portal. Only the fields BDRIS needs, and never the login. */
const pack=(a,today)=>({portal_ref:a.id,type:a.kind,office:a.d.off,event_date:a.d.dob,name_bn:a.d.nb,name_en:a.d.ne,...(a.kind==='birth'?{sex:a.d.sex,birth_order:+a.d.order,mother_bn:a.d.mb,mother_en:a.d.me,father_bn:a.d.fb,father_en:a.d.fe,...(a.d.mbrn?{mother_brn:brn(a.d.mbrn,today)}:{})}:{brn:brn(a.d.brn,today),informant:a.d.tn,relation:a.d.rel}),place:a.d.place,mobile:tel(a.d.tel),papers:Object.entries(a.papers).map(([k,p])=>({type:k,bytes:p.size})),fee_taka:a.paid?a.paid.sum:0,fee_paid:!a.paid||a.paid.how!=='office'});
const mask=s=>String(s).replace(/\d(?=\d{3})/g,'•');
/* sent applications go across at once; if BDRIS is down they wait here, oldest first, and are never lost or sent twice */
const send=(a,down,t)=>({...a,s:down?'wait':'sent',log:[...a.log,{t,k:'in'},{t,k:down?'wait':'sent'}]});
const flush=(l,t)=>l.map(a=>a.s==='wait'?{...a,s:'sent',log:[...a.log,{t,k:'sent'}]}:a);
return{FREE,STEP,isDate,add,days,years,fee,docs,bn,en,lat,tel,brn,bad,firstBad,pack,mask,send,flush}})();
if(typeof module!=='undefined')module.exports=NB;
