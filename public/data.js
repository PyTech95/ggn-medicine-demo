/* Made-up sample data. No real patient, health centre, rider or laboratory is shown. */
const HR=36e5,iso=d=>new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10),day=n=>iso(new Date(Date.now()+n*864e5));
/* places on the map, in kilometres */
const SITES={lab:{n:'District lab',h:'जिला लैब',x:31,y:17},s1:{n:'Rampura',h:'रामपुरा',x:9,y:6},s2:{n:'Belwadi',h:'बेलवाड़ी',x:21,y:4.5},s3:{n:'Chandanpur',h:'चंदनपुर',x:12,y:16},s4:{n:'Tilakganj',h:'तिलकगंज',x:19,y:24},s5:{n:'Sonkheda',h:'सोनखेड़ा',x:45,y:7},s6:{n:'Madhopur',h:'माधोपुर',x:47,y:23}};
const CLIN=Object.keys(SITES).filter(k=>k!=='lab');
const km=(a,b)=>{const p=SITES[a],q=SITES[b];return Math.round(Math.hypot(p.x-q.x,p.y-q.y)*12.5)/10},mins=k=>Math.round(k/28*60);
const USERS={A:{n:'Sunita',h:'सुनीता',r:'Health worker'},B:{n:'Imran',h:'इमरान',r:'Rider'},C:{n:'Farida',h:'फ़रीदा',r:'Laboratory'},M:{n:'Meena',h:'मीना',r:'Rider'},D:{n:'Kavita',h:'कविता',r:'District officer'}};
/* Limits are examples. The programme sets the real ones on the Rules page. */
const TYPES0={sputum:{n:'Sputum',h:'बलगम',t:'TB',lim:48,lo:2,hi:8},blood:{n:'Blood',h:'ख़ून',t:'Blood count',lim:8,lo:2,hi:8},serum:{n:'Serum',h:'सीरम',t:'Hepatitis B',lim:24,lo:2,hi:8},dbs:{n:'Dried blood spot',h:'सूखे ख़ून का धब्बा',t:'HIV, infant',lim:168,lo:2,hi:30},swab:{n:'Swab',h:'स्वाब',t:'Flu',lim:24,lo:2,hi:8}};
const WHY={leak:['The tube leaked','ट्यूब से रिसाव हुआ'],little:['Not enough sample','सैंपल कम है'],label:['Label missing or wrong','लेबल नहीं है या ग़लत है'],warm:['It got too warm','सैंपल गर्म हो गया'],late:['It arrived too late','सैंपल देर से पहुँचा']};
const RES={neg:['Not detected','नहीं मिला'],pos:['Detected','मिला'],rep:['Unclear, repeat','साफ़ नहीं, दोबारा जाँच']};
const PROB={road:['Road is closed','रास्ता बंद है'],bike:['The bike has broken down','गाड़ी ख़राब है'],leak:['A box is leaking','बॉक्स से रिसाव है'],shut:['The centre is closed','केंद्र बंद है']};
function seedOps(){const s=new KC.Store('S0');let q=11;const R=()=>(q=(q*16807)%2147483647)/2147483647,pick=a=>a[R()*a.length|0],now=Date.now(),TK=['sputum','sputum','sputum','blood','blood','serum','dbs','swab'];let n=0,b=0;
 const put=(k,v)=>s.set(k,v,'import');for(const[k,v]of Object.entries(TYPES0))put('type/'+k,v);put('rule/late',{v:75});
 const pt=()=>'P-'+(2000+(R()*7900|0));
 for(let d=-14;d<0;d++){if(new Date(day(d)+'T12:00').getDay()===0)continue;for(const c of CLIN){if(R()<.35)continue;b++;const id=KC.newId('B','0',b),t0=new Date(day(d)+'T08:30').getTime()+R()*HR,far=c==='s6',tr=(1.2+R()*1.6+(far?2.2:0)+(R()<.17?4+R()*5:0))*HR,rd=['s1','s2','s3'].includes(c)?'B':'M',temp=Math.round((3+R()*3.6+(R()<.05?6:0))*10)/10;
  put('box/'+id,{from:c,st:'done',pk:t0+HR,rd,up:t0+HR*1.4,at:t0+HR*1.4+tr,t1:4,t2:temp});const m=1+(R()*2.6|0);for(let i=0;i<m;i++){n++;const ty=pick(TK),sid=KC.newId('S','0',n),rj=temp>8&&ty!=='dbs'&&R()<.8?'warm':R()<(far?.16:.05)?pick(['leak','little','label']):tr>8*HR&&ty==='blood'?'late':'';
   put('sample/'+sid,{ty,pt:pt(),from:c,box:id,by:c==='s1'?'Sunita':'Centre staff',col:t0-R()*HR,ck:t0+HR*1.7+tr,...(rj?{rj,seen:1}:{res:R()<.12?'pos':'neg',rat:t0+HR*(4+R()*20)+tr,seen:1})})}}}
 /* today */
 const S=(o)=>{n++;const id=KC.newId('S','0',n);put('sample/'+id,{pt:pt(),...o});return id};const B=(o)=>{b++;const id=KC.newId('B','0',b);put('box/'+id,o);return id};
 S({ty:'sputum',from:'s1',by:'Sunita',col:now-1.1*HR});S({ty:'blood',from:'s1',by:'Sunita',col:now-.6*HR,urg:1});
 let x=B({from:'s2',st:'packed',pk:now-.5*HR,t1:4.2,rd:'B'});S({ty:'sputum',from:'s2',by:'Centre staff',col:now-2*HR,box:x});S({ty:'serum',from:'s2',by:'Centre staff',col:now-1.4*HR,box:x});
 x=B({from:'s3',st:'packed',pk:now-.8*HR,t1:3.9,rd:'B'});S({ty:'blood',from:'s3',by:'Centre staff',col:now-5.9*HR,box:x});S({ty:'dbs',from:'s3',by:'Centre staff',col:now-20*HR,box:x});
 x=B({from:'s6',st:'moving',pk:now-3*HR,up:now-2.4*HR,t1:4.4,rd:'M'});S({ty:'blood',from:'s6',by:'Centre staff',col:now-6.6*HR,box:x});S({ty:'sputum',from:'s6',by:'Centre staff',col:now-7*HR,box:x});
 x=B({from:'s4',st:'done',pk:now-7*HR,up:now-6.4*HR,at:now-5*HR,t1:4,t2:5.1,rd:'B'});S({ty:'sputum',from:'s4',by:'Centre staff',col:now-8*HR,box:x,ck:now-4.8*HR,res:'neg',rat:now-1.2*HR});S({ty:'swab',from:'s4',by:'Centre staff',col:now-8*HR,box:x,ck:now-4.8*HR});
 x=B({from:'s1',st:'done',pk:now-27*HR,up:now-26*HR,at:now-24*HR,t1:4,t2:4.8,rd:'B'});S({ty:'sputum',from:'s1',by:'Sunita',col:now-28*HR,box:x,ck:now-23.5*HR,res:'pos',rat:now-2*HR});S({ty:'serum',from:'s1',by:'Sunita',col:now-28*HR,box:x,ck:now-23.4*HR,rj:'little'});
 put('round/B',{stops:'s1,s3,s2',at:'lab',i:0,st:'ready',by:'Kavita'});put('round/M',{stops:'s6,s5',at:'s6',i:0,st:'moving',to:'s5',t0:now,sec:900,by:'Kavita'});
 const O=s.since({});O.forEach((o,i)=>{o.at=new Date(now-HR-(O.length-i)*500).toISOString()});return O}
