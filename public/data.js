/* Sample data. Every person, place, number and rupee here is made up. */
const HR=36e5,DAY=864e5,T0=(()=>{const d=new Date();d.setHours(0,0,0,0);return+d})(),dayKey=n=>{const d=new Date(T0+n*DAY+12*HR);return`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`};
const PL={ho:{n:'Hosakere',x:16,y:14},be:{n:'Belagola',x:25,y:21},ma:{n:'Madapura',x:36,y:15},ch:{n:'Chikkanahalli',x:49,y:24},si:{n:'Sirivara',x:20,y:32},ka:{n:'Kallugudde',x:41,y:34},hn:{n:'Honnavalli',x:7,y:25},ta:{n:'Tavarekoppa',x:33,y:5}};
/* what must run in each kind of place: name, number, watts, hours a day */
const USE={clinic:{n:'Health centre',l:[['LED light',10,12,8],['Vaccine refrigerator',1,90,12],['Baby warmer',1,500,2],['Fan',5,45,8]]},school:{n:'School',l:[['LED light',16,12,5],['Fan',12,45,5],['Projector',1,220,3]]},shop:{n:'Shop or workshop',l:[['Sewing machine',3,90,6],['LED light',6,12,6],['Fan',3,45,8]]},home:{n:'Home',l:[['LED light',5,9,6],['Fan',2,45,8],['Phone charging',3,10,2]]},pump:{n:'Water pump',l:[['Pump, 1 HP',1,750,5]]}};
const SVC={visit:{n:'New solar system',d:'A site visit first, then quotes'},repair:{n:'Something is not working',d:'A repair visit'},yearly:{n:'Yearly check',d:'Cleaning, wiring and battery test'}};
const ROLE={asr:'Site assessor',eng:'Engineer',om:'Repair and maintenance'};
const TECH=[
{id:'A',n:'Manjunath H.',r:['asr'],pl:'be',cert:'SA-2291',exp:310,yr:6,ph:'98xxxx1101',fee:600,la:'Kannada, Hindi',ph2:'assess'},
{id:'E',n:'Farida Begum',r:['eng','om'],pl:'ma',cert:'EN-4410',exp:420,yr:8,ph:'98xxxx1102',fee:750,la:'Kannada, Urdu, English',ph2:'engineer'},
{id:'P',n:'Prakash Gowda',r:['eng'],pl:'si',cert:'EN-3127',exp:205,yr:11,ph:'98xxxx1103',fee:800,la:'Kannada'},
{id:'S',n:'Shilpa Naik',r:['eng','om'],pl:'ta',cert:'EN-3988',exp:150,yr:4,ph:'98xxxx1104',fee:700,la:'Kannada, English'},
{id:'R',n:'Ramesh K.',r:['asr'],pl:'ho',cert:'SA-1874',exp:9,yr:9,ph:'98xxxx1105',fee:550,la:'Kannada, Telugu'},
{id:'K',n:'Kavya M.',r:['om'],pl:'be',cert:'OM-5012',exp:380,yr:3,ph:'98xxxx1106',fee:500,la:'Kannada, English'},
{id:'I',n:'Imran Khan',r:['om'],pl:'ka',cert:'OM-4776',exp:240,yr:5,ph:'98xxxx1107',fee:450,la:'Kannada, Urdu'},
{id:'B',n:'Basavaraj T.',r:['om'],pl:'hn',cert:'OM-2208',exp:-6,yr:14,ph:'98xxxx1108',fee:500,la:'Kannada'},
{id:'D',n:'Deepa Shetty',r:['asr','eng'],pl:'ch',cert:'EN-4095',exp:260,yr:7,ph:'98xxxx1109',fee:700,la:'Kannada, Tulu, English'},
{id:'N',n:'Nagesh R.',r:['om'],pl:'ho',cert:'OM-6120',exp:700,yr:2,ph:'98xxxx1110',fee:450,la:'Kannada',nw:1},
{id:'O',n:'Roopa S.',r:['asr'],pl:'ta',cert:'SA-3302',exp:690,yr:4,ph:'98xxxx1111',fee:550,la:'Kannada, Marathi',nw:1},
{id:'U2',n:'Sunil P.',r:['eng'],pl:'ch',cert:'EN-3127',exp:300,yr:6,ph:'98xxxx1112',fee:650,la:'Kannada, Hindi',nw:1}];
const TB=Object.fromEntries(TECH.map(t=>[t.id,t])),WHO={U:{n:'Lakshmi',t:'Nurse in charge, Hosakere health centre'},A:{n:'Manjunath',t:'Site assessor'},E:{n:'Farida',t:'Engineer'},P:{n:'Anita',t:'Procurement, Grama Arogya Trust'},M:{n:'Suresh',t:'Platform team'}};
const DWHY={late:'Nobody came at the agreed time',bad:'The work is not finished or not right',pay:'Asked for more money than the quote',rude:'Behaviour',other:'Something else'};
const DDEC={redo:'Professional comes back, no charge',part:'Part of the money is returned',ok:'Work is fine, close it',stop:'Pause this professional'};
/* 90 days of finished requests, made with a fixed seed */
const HIST=(()=>{let s=4711;const r=()=>(s=(s*1103515245+12345)%2147483648)/2147483648,pick=a=>a[Math.floor(r()*a.length)],o=[],wt={ho:16,be:14,ma:13,ch:22,si:11,ka:9,hn:7,ta:6},pls=Object.entries(wt).flatMap(([k,n])=>Array(n).fill(k)),sat={A:4.7,E:4.8,P:4.2,S:4.6,R:4.4,K:4.6,I:4.1,B:3.9,D:4.5};
for(let i=0;i<132;i++){const pl=pls[Math.floor(r()*pls.length)],sv=r()<.42?'repair':r()<.45?'yearly':'visit',day=-2-Math.floor(r()*88),L=TECH.filter(t=>!t.nw&&(sv==='visit'?t.r.includes('eng'):t.r.includes('om')||t.r.includes('eng'))).sort((a,b)=>KC.road(PL[a.pl],PL[pl])-KC.road(PL[b.pl],PL[pl])),t=L[r()<.62?0:r()<.7?1:2],km=KC.road(PL[t.pl],PL[pl]),first=Math.round((3+km*.55+r()*14)*(pl==='ch'?1.9:1)*10)/10,wait=Math.max(1,Math.round((sv==='visit'?11:2)+km/14+r()*4)),done=day+wait,lost=r()<(pl==='ch'?.24:.08);
 const h={id:'R'+(2001+i),pl,sv,day,first,t:t.id,c:'97xxxx'+(2000+Math.floor(r()*7000)),lost};if(!lost&&done<0){h.done=T0+done*DAY;h.wait=wait;h.ok=r()<.55+(sat[t.id]-3.6)*.35;if(r()<.82)h.r=Math.max(1,Math.min(5,Math.round(sat[t.id]+(r()-.5)*1.7-(h.ok?0:.6))))}if(sv==='visit')h.as=TECH.filter(t=>!t.nw&&t.r.includes('asr')).sort((a,b)=>KC.road(PL[a.pl],PL[pl])-KC.road(PL[b.pl],PL[pl]))[0].id;o.push(h)}
for(let i=0;i<5;i++)o.push({id:'R'+(2201+i),pl:'ka',sv:'repair',day:-12+i,first:1,t:'I',c:'97xxxx7777',done:T0+(-9+i)*DAY,wait:1,ok:true,r:5});
o.push({id:'R2210',pl:'hn',sv:'yearly',day:-20,first:1,t:'B',c:'98xxxx1108',done:T0-18*DAY,wait:2,ok:true,r:5});return o.sort((a,b)=>a.day-b.day)})();
const rating=(id,extra=[])=>{const R=HIST.filter(h=>(h.t===id||h.as===id)&&h.r).map(h=>h.r).concat(extra);return R.length?{v:Math.round(R.reduce((a,b)=>a+b,0)/R.length*10)/10,n:R.length}:{v:0,n:0}};
/* prices used only to fill the sample quotes */
const makeQuote=(z,k=1,o={})=>({wp:Math.round(z.mods*(o.m||1))*400,bat:Math.round(z.cells*(o.c||1))*1280,ln:[['Panels and frame',Math.round(z.mods*(o.m||1))*400*34*k],['Battery',Math.round(z.cells*(o.c||1))*1280*17*k],['Inverter and wiring',(z.inv*9+9500)*k],['Installation work',(6500+z.mods*900)*k],...(o.noT?[]:[['Transport',1800*k]])].map(([a,b])=>[a,Math.round(b/50)*50])});
/* Live requests at the start, as small steps from the server */
const seedOps=()=>{const s=new KC.Store('S0'),L=[],put=(k,v,by,ago)=>{const o=s.set(k,v,by);o.forEach(x=>x.at=new Date(Date.now()-ago*HR).toISOString());L.push(...o)};const site=(u,d=1)=>{const l=USE[u].l.map(([n,c,w,h])=>({n,n_:c,w,h}));return{ld:l,days:d,sz:KC.size(l.map(x=>({n:x.n_,w:x.w,h:x.h})),d)}};
 TECH.forEach(t=>put('tech/'+t.id,{ok:t.nw?'wait':'yes'},'S',400));put('rule/1',{late:24,lim:50000},'M',400);
 const J=(id,v,ago)=>{put('job/'+id,v,v.who==='U'?'U':'P',ago);put('contact/'+id,{ph:'97xxxx'+(3000+ +id.slice(1)%997)},'S',ago);put('code/'+id,{c:KC.code(id)},'S',ago)},Q=(id,t,z,k,o)=>put(`quote/${id}.${t}`,{...makeQuote(z,k,o),days:o.days,war:o.war},t,o.ago);
 /* waiting for Farida's quote, two are in */
 J('R2301',{sv:'visit',use:'clinic',pl:'ho',cu:'Hosakere health centre',who:'U',txt:'Power goes for 5 to 6 hours a day. The vaccine refrigerator must keep running.',st:'quotes',asr:'A',day:dayKey(-2),part:'am'},96);let z=site('clinic');put('site/R2301',{...z,roof:'tile',area:34,shade:'none',by:'A'},'A',47);
 Q('R2301','P',z.sz,1.09,{days:9,war:24,ago:30});Q('R2301','D',z.sz,.71,{days:14,war:12,ago:22,m:.76,c:.75,noT:1});
 /* site visit today for Manjunath */
 J('R2304',{sv:'visit',use:'shop',pl:'be',cu:'Savitri Tailoring',who:'P',txt:'Three sewing machines stop when the power goes. We want to work in the evening too.',st:'visit',asr:'A',day:dayKey(0),part:'pm'},40);
 /* new request, no assessor has answered */
 J('R2306',{sv:'visit',use:'school',pl:'ch',cu:'Chikkanahalli primary school',who:'P',txt:'Fans and lights for four classrooms.',st:'asked',asr:'A',day:dayKey(2),part:'am'},29);
 /* booked for Farida tomorrow */
 J('R2302',{sv:'yearly',use:'clinic',pl:'ma',cu:'Madapura sub-centre',who:'P',txt:'Yearly check. The panels are dusty.',st:'booked',eng:'E',day:dayKey(1),part:'am'},70);
 /* repair, being done now by Kavya */
 J('R2305',{sv:'repair',use:'pump',pl:'si',cu:'Sirivara water committee',who:'P',txt:'The pump stops after ten minutes.',st:'work',eng:'K',day:dayKey(0),part:'am'},26);
 /* a finished one with a problem */
 J('R2296',{sv:'visit',use:'home',pl:'ka',cu:'Yashoda, Kallugudde',who:'P',txt:'Lights and two fans.',st:'done',eng:'P',day:dayKey(-5),part:'am'},260);z=site('home');put('site/R2296',{...z,roof:'tile',area:12,shade:'some',by:'R'},'R',230);Q('R2296','P',z.sz,1,{days:7,war:24,ago:220});put('disp/R2296',{why:'bad',txt:'One fan never worked and the wire hangs loose.',st:'open'},'P',52);
 return L};
