/* Rules of the club, free of the page. Prices, limits and rules: nwgc.org.uk, read on December 29, 2026. "example" marks what we made up. */
(function(g){
const pad=n=>String(n).padStart(2,'0'),D=s=>new Date(s+'T12:00:00Z'),iso=d=>d.toISOString().slice(0,10);
const BANK={'2027-05-03':'Early May bank holiday','2027-05-31':'Spring bank holiday','2027-08-30':'Summer bank holiday'};
/* weekends and bank holidays, April to October (their pause in 2025-26, taken over for 2027) */
const open=s=>{const d=D(s),m=d.getUTCMonth()+1,w=d.getUTCDay();return d.getUTCFullYear()===2027&&m>=4&&m<=10&&(w===0||w===6||!!BANK[s])};
const month=m=>{const n=new Date(Date.UTC(2027,m,0)).getUTCDate();return Array.from({length:n},(_,i)=>`2027-${pad(m)}-${pad(i+1)}`)};
const say=(s,o={weekday:'long',day:'numeric',month:'long'})=>new Intl.DateTimeFormat('en-GB',{...o,timeZone:'UTC'}).format(D(s));
const PRICE=110,LAUNCH=10,JLAUNCH=8,SOAR=.45,CAP=4; /* CAP: example, visitors in one day */
const kg=(st,lb)=>Math.round((st*14+lb)*.45359237);
/* under 16 stone or 102 kg, about 5 ft to 6 ft or 152 to 183 cm */
const fit=(w,h)=>{const o=[];if(!(w>=30&&w<=200))o.push(['w','Please check the weight.']);if(!(h>=110&&h<=220))o.push(['h','Please check the height.']);if(o.length)return{er:o};const c=[];if(w>=102)c.push('The seat and the straps are made for less than 102 kg.');if(h<152)c.push('Your feet must reach the pedals. Under 152 cm a cushion may help.');if(h>183)c.push('The canopy is low. Over 183 cm it depends on your legs and your back.');return{er:[],call:c}};
const free=(d,b)=>CAP-b.filter(x=>x.d===d&&!x.done).length;
/* weather says no: everybody moves to the second day, if it still has room */
const callOff=(d,b)=>{const mv=[],ph=[],n=b.map(x=>({...x}));n.filter(x=>x.d===d&&!x.done).forEach(x=>{if(x.d2&&x.d2>d&&free(x.d2,n)>0){x.was=d;x.d=x.d2;x.d2='';mv.push(x)}else{x.was=d;x.d='';ph.push(x)}});return{b:n,mv,ph}};
const cost=(launches,min,junior)=>launches*(junior?JLAUNCH:LAUNCH)+min*SOAR,gbp=n=>'£'+(Number.isInteger(n)?n:n.toFixed(2));
const plus=(s,n)=>iso(new Date(+D(s)+n*864e5)),year=s=>{const d=D(s);d.setUTCFullYear(d.getUTCFullYear()+1);return iso(d)},left=(s,t)=>Math.round((D(s)-D(t))/864e5);
const CODE=/^DEE-\d{4}$/;
/* four skies. Minutes and heights are examples */
const SKY=[
{n:'Grey and calm',m:'5 to 8 minutes',h:'Up, around, and down again',t:'No sun, no warm air. The winch pulls you up, you glide a wide circle over the field, and you land. Then perhaps you go again.',k:'Often two short flights'},
{n:'Sun and small clouds',m:'15 to 40 minutes',h:'Warm air is a lift',t:'The sun heats a field, and the air above it rises like in a chimney. The pilot turns inside it and goes up without an engine. A small cloud shows where.',k:'Thermals'},
{n:'Wind on the hill',m:'As long as it blows',h:'The hill bends the wind upwards',t:'Wind hits the ridge and has only one way to go. The glider flies along the hill, there and back, on the rising side.',k:'Ridge lift'},
{n:'Smooth long clouds',m:'High and very quiet',h:'The air makes waves, like a river',t:'Behind the hills the wind goes up and down in long waves. Up there is no bump and hardly a sound. It is rare, so do not wait for it.',k:'Mountain wave'}];
/* examples from here */
const T='2027-05-20';
const B=[{c:'b1',n:'Gethin',v:'DEE-2741',w:78,h:176,d:'2027-05-22',d2:'2027-06-05'},{c:'b2',n:'Priti',v:'DEE-2688',w:61,h:163,d:'2027-05-22',d2:'2027-05-29'},{c:'b3',n:'Tom',v:'DEE-2702',w:95,h:182,d:'2027-05-22',d2:'2027-05-23'},{c:'b4',n:'Mair',v:'DEE-2715',w:55,h:158,d:'2027-05-23',d2:'2027-05-30'},{c:'b5',n:'Owen',v:'DEE-2733',w:88,h:180,d:'2027-05-23',d2:'2027-06-06'},{c:'b6',n:'Beth',v:'DEE-2650',w:70,h:171,d:'2027-05-23',d2:'2027-05-29'},{c:'b7',n:'Sanjay',v:'DEE-2751',w:82,h:178,d:'2027-05-23',d2:'2027-05-31'}];
const VO=[{v:'DEE-2609',n:'Carys',by:'2027-06-12',e:1},{v:'DEE-2617',n:'Rhodri',by:'2027-06-19',e:1},{v:'DEE-2631',n:'Mrs. Lloyd',by:'2027-07-04',e:0},{v:'DEE-2644',n:'Jonah',by:'2027-08-28',e:1}];
const FL=[{c:'f1',n:'Gethin',k:'Visitor'},{c:'f2',n:'Alun',k:'Member'},{c:'f3',n:'Priti',k:'Visitor'},{c:'f4',n:'Sioned',k:'Junior'},{c:'f5',n:'Tom',k:'Visitor'}];
g.GL={BANK,open,month,say,PRICE,CAP,kg,fit,free,callOff,cost,gbp,plus,year,left,CODE,SKY,T,B,VO,FL};
})(typeof window==='undefined'?globalThis:window);
