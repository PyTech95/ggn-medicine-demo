/* SCRIBE concept: plain rules, no AI model, no sound. Same words in, same note out. Every value keeps the lines it came from.
   Requirements: UW I-TECH India, RFP-2026-27/001, Annexure I. The conversation is a role-play written by us. */
(function(g){
const U='शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस'.split(' ');
const N={};U.forEach((w,i)=>N[w]=i);Object.assign(N,{'पांच':5,'छः':6,'छे':6,'पन्द्रह':15,'चालीस':40,'पैंतालीस':45,'पचास':50,'साठ':60,'सत्तर':70,'अस्सी':80,'नब्बे':90,'पचानवे':95});
'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(' ').forEach((w,i)=>N[w]=i);Object.assign(N,{thirty:30,forty:40,fifty:50,sixty:60,seventy:70,eighty:80,ninety:90});
const M={'सौ':100,hundred:100,'हज़ार':1e3,'हजार':1e3,thousand:1e3,'लाख':1e5};
const words=t=>t.toLowerCase().replace(/(\d),(?=\d)/g,'$1').split(/[\s।,.?!;:()"“”]+/).filter(Boolean),dig=w=>w.replace(/[०-९]/g,c=>c.charCodeAt(0)-2406);
/* all numbers of a line, with the word that follows */
const nums=t=>{const w=words(t),o=[];for(let i=0;i<w.length;i++){let v=null,j=i,cur=0,tot=0,any=0;for(;j<w.length;j++){const x=dig(w[j]);if(/^\d+$/.test(x)){if(any&&cur)break;cur=+x;any=1}else if(N[x]!==undefined){const n=N[x];if(any&&cur%10===0&&cur>=20&&cur<100&&n<10&&/^[a-z]/.test(x))cur+=n;else if(any&&cur&&cur<100)break;else cur+=n;any=1}else if(M[x]&&any){if(M[x]===100)cur*=100;else{tot+=cur*M[x];cur=0}}else break}if(any){v=tot+cur;o.push({v,next:w[j]||'',word:w.slice(i,j).join(' ')});i=j-1}}return o};
const RX={miss:/छूट|miss/i,left:/बच[ीेा]|बची|left|remaining/i,cough:/खाँसी|खांसी|cough/i,fever:/बुखार|fever/i,weight:/वज़न|वजन|weight/i,sweat:/पसीन|sweat/i,vl:/viral load|वायरल लोड/i,next:/अगली मुलाक़ात|अगली मुलाकात|next visit/i};
const NO=/नहीं|नही|(^|\s)(no|not|never|none)(\s|$|[.,])/i,YES=/^(हाँ|हां|जी|yes)/i,PAST=/\sथ[ाीे]|(^|\s)(was|had)\s/i,TIME=/^(दिन|दिनों|महीन|हफ़्त|हफ्त|बजे|day|month|week|hour|पेग|peg)/;
const MON=[/जनवरी|january/i,/फ़रवरी|फरवरी|february/i,/मार्च|march/i,/अप्रैल|april/i,/(^|\s)मई|(^|\s)may/i,/जून|june/i,/जुलाई|july/i,/अगस्त|august/i,/सितंबर|september/i,/अक्टूबर|अक्तूबर|october/i,/नवंबर|november/i,/दिसंबर|december/i],MN='January February March April May June July August September October November December'.split(' ');
const DRUG=/शराब|दारू|alcohol|drink/i,KIN=/बहन|भाई|माँ|मां|पति|पत्नी|बेट[ाी]|sister|brother|mother|wife|husband|son|daughter/i;
const REG=[['TLD',/\btld\b|टी ?एल ?डी/i],['TLE',/\btle\b|टी ?एल ?ई/i]];
const PAIR={7:60,60:7,19:29,29:19};
const nf=n=>n.toLocaleString('en-IN');
const DEF=[['vl','Last viral load','Results',1],['reg','Regimen','Medicine',1],['miss','Tablets missed, last month','Medicine',1],['why','Reason','Medicine'],['left','Tablets left','Medicine',1],['adh','Adherence in percent','Medicine'],['cough','Cough','TB screen'],['fever','Fever','TB screen'],['weight','Weight loss','TB screen'],['sweat','Night sweats','TB screen'],['help','Support at home','Plan'],['plan','Agreed','Plan'],['next','Next visit','Plan',1]];
/* L: [{id,s:'C'|'B',t}]. lex: extra spoken forms from the programme's word list */
const read=(L,lex=[])=>{const F={},put=(k,v,src,x={})=>{F[k]={v,src,...x}};let q=[],ql=null;const reg=[...REG,...lex.map(([say,m])=>[m,{test:t=>t.toLowerCase().includes(say.toLowerCase())}])];
L.forEach(l=>{const t=l.t,own=Object.keys(RX).filter(k=>RX[k].test(t)),ns=nums(t),ask=l.s==='C'&&/\?/.test(t),cnt=ns.find(n=>!TIME.test(n.next)),src=k=>own.includes(k)||!ql?[l.id]:[ql,l.id];
for(const[c,r]of reg)if(r.test(t))put('reg',c,[l.id]);
if(own.includes('vl')&&cnt)put('vl',nf(cnt.v)+' copies/mL',[l.id],{num:cnt});
if(own.includes('next')){const m=MON.findIndex(r=>r.test(t)),d=ns.find(n=>MON.some(r=>r.test(' '+n.next)));if(m>=0&&d)put('next',d.v+' '+MN[m],[l.id],{num:d,...(d.v<1||d.v>new Date(2027,m+1,0).getDate()?{fl:'This date does not exist.'}:{})})}
if(/alarm|अलार्म/i.test(t)&&!ask){const h=ns.find(n=>/^(बजे|pm|am|o'clock)/.test(n.next));put('plan','Phone alarm'+(h?`, ${h.v} ${/रात|शाम|pm|night|evening/i.test(t)?'pm':'am'}`:''),[l.id])}
if(/प्रतिशत|percent|%/i.test(t)&&ns.length&&!ask)put('adh',ns[0].v+'%',[l.id],{num:ns[0],...(ns[0].v>100?{fl:'More than 100 percent is not possible.'}:{})});
if(l.s==='B'){const T=k=>own.includes(k)||(q.includes(k)&&!own.length);
if(own.includes('miss')||q.includes('miss')){const z=/एक भी नहीं|कोई नहीं|not one/i.test(t);if(cnt&&!z&&!own.includes('left'))put('miss',String(cnt.v),src('miss').length<2&&ql?[ql,l.id]:src('miss'),{num:cnt,...(cnt.v>31?{fl:'More than the days of one month.'}:{})});else if(NO.test(t)&&!F.miss)put('miss','0',ql?[ql,l.id]:[l.id]);
const w=DRUG.test(t)?'In the protected part':/काम|work/i.test(t)&&/बाहर|गाँव|travel|away/i.test(t)?'Travel for work':/भूल|forg/i.test(t)?'Forgot':/चक्कर|उल्टी|nausea|dizz|side effect/i.test(t)?'Side effect':/खत्म|ख़त्म|ran out/i.test(t)?'Ran out of tablets':'';if(w)put('why',w,[l.id])}
if(T('left')&&cnt){const v=cnt.v,p=PAIR[v];put('left',String(v),src('left'),{num:cnt,...(p!==undefined?{fl:`“${v===7||v===60?'सात':'उन्नीस'}” or “${v===7||v===60?'साठ':'उनतीस'}”? They sound alike.`,alt:p}:{})})}
if(DRUG.test(t))put('sub','Alcohol: spoken about',[l.id],{safe:1});
for(const k of['cough','fever','weight','sweat']){const s=t.split(/[।.]/).find(x=>RX[k].test(x))||(q.includes(k)&&!own.length?t:'');if(!s)continue;const d=nums(s).find(n=>/^(दिन|day)/.test(n.next)),sr=own.includes(k)&&!ql?[l.id]:[ql,l.id].filter(Boolean),dd=d?`${d.v} days`:'';if(PAST.test(' '+s))put(k,'Not now'+(dd?`. Had it for ${dd}`:', earlier yes'),sr,{as:'past'});else if(NO.test(s))put(k,'No',sr,{as:'no'});else if(own.includes(k)||YES.test(s.trim()))put(k,'Yes'+(dd?`, for ${dd}`:''),sr,{as:'yes'})}
if(/याद दिला|remind/i.test(t)&&KIN.test(t))put('help','One family member reminds',[l.id],{kin:1})}
if(l.s==='C'){q=ask?own:[];ql=ask?l.id:null}});
const out=DEF.map(([k,n,g,crit])=>({k,n,g,crit:!!crit,...(F[k]||{v:'',src:[]})}));if(F.sub)out.push({k:'sub',n:'Protected part',g:'Only for the treating team',crit:false,...F.sub});return out};
const T=[
['C','0:04','नमस्ते। पिछली बार viral load बारह सौ आया था। आज दवा की बात करते हैं।','Hello. Last time the viral load was twelve hundred. Let us talk about the medicine today.'],
['B','0:11','जी। TLD ही चल रही है, रात को एक गोली।','Yes. It is still TLD, one tablet at night.'],
['C','0:17','पिछले एक महीने में कितनी गोलियाँ छूटीं?','How many tablets were missed in the last month?'],
['B','0:22','चार छूट गईं। काम के लिए गाँव से बाहर जाना पड़ा था।','Four were missed. I had to leave the village for work.'],
['C','0:29','डिब्बे में अभी कितनी गोलियाँ बची हैं?','How many tablets are left in the box now?'],
['B','0:33','शायद सात।','Perhaps seven.'],
['C','0:36','खाँसी या बुखार है?','Any cough or fever?'],
['B','0:39','खाँसी नहीं है। बुखार दो दिन था, अब नहीं।','No cough. There was fever for two days, not now.'],
['C','0:46','घर पर कोई याद दिलाता है?','Does anybody at home remind you?'],
['B','0:49','बहन को पता है। वही याद दिलाती है।','My sister knows. She reminds me.'],
['C','0:55','ठीक है। फ़ोन में रात नौ बजे का alarm लगा लेते हैं।','All right. Let us set an alarm on the phone for nine at night.'],
['B','1:01','हाँ, यह हो जाएगा।','Yes, that will work.'],
['C','1:04','अगली मुलाक़ात सत्रह अगस्त को।','The next visit is on seventeen August.']].map(([s,m,t,e],i)=>({id:i+1,s,m,t,e}));
/* small groups are hidden, so that nobody can be recognised in a table */
const few=n=>n>0&&n<5?'fewer than 5':String(n);
/* a language is switched on only when every measured value passes. Numbers are examples; the limits are from Annexure D */
const LIM={term:95,crit:98,blank:95,who:95},LG=[{c:'hi',n:'Hindi',r:{term:96.8,crit:98.6,blank:97,who:96}},{c:'ta',n:'Tamil',r:{term:96.1,crit:98.2,blank:96,who:97}},{c:'te',n:'Telugu',r:{term:95.4,crit:98.1,blank:95.5,who:95.2}},{c:'mr',n:'Marathi',r:{term:95.9,crit:97.1,blank:96,who:96}},{c:'mni',n:'Manipuri',r:{term:91.3,crit:95.4,blank:95,who:94}}],LN={term:'programme words',crit:'critical values',blank:'fields rightly left empty',who:'who said it'};
const fails=l=>Object.keys(LIM).filter(k=>l.r[k]<LIM[k]);
g.SC={nums,read,T,few,LG,LIM,LN,fails,DEF};
})(typeof window==='undefined'?globalThis:window);
