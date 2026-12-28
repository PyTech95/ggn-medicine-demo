/* All dates and the sky. No page code here, so node can test it. The sky is calculated with astronomy-engine (MIT). */
import{Observer,Equator,Horizon,Body,Illumination,MakeTime,SearchAltitude,SearchRiseSet,Rotation_EQJ_HOR,JupiterMoons,GeoVector,Rotation_EQJ_EQD,MoonPhase}from'astronomy-engine';
const LAT=42.00856,LON=-79.06656,OB=new Observer(LAT,LON,450),P2=x=>String(x).padStart(2,'0');
const ms=d=>Date.parse(d+'T00:00:00Z'),addD=(d,n)=>new Date(ms(d)+n*864e5).toISOString().slice(0,10),wd=d=>new Date(ms(d)).getUTCDay();
const WD=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],MO=['January','February','March','April','May','June','July','August','September','October','November','December'];
const ds=d=>`${MO[+d.slice(5,7)-1]} ${+d.slice(8)}`,dl=d=>`${WD[wd(d)]}, ${ds(d)}`,sh=d=>`${MO[+d.slice(5,7)-1].slice(0,3)} ${+d.slice(8)}`;
/* US clock change: second Sunday of March to first Sunday of November */
const nth=(y,m,n)=>{const f=`${y}-${P2(m)}-01`;return addD(f,(7-wd(f))%7+(n-1)*7)},off=d=>{const y=+d.slice(0,4);return d>=nth(y,3,2)&&d<nth(y,11,1)?4:5};
const at=(d,min)=>new Date(ms(d)+(min+off(d)*60)*6e4),mins=(d,t)=>Math.round((t.getTime()-ms(d))/6e4)-off(d)*60,hm=m=>{const h=Math.floor(m/60)%24;return`${h%12||12}:${P2(Math.round(m)%60)} ${h<12?'AM':'PM'}`};
/* targets: name, type, right ascension (hours), declination, one plain line about the view */
const T={moon:['the Moon','b',Body.Moon,0,'Craters and mountains along the shadow line'],jupiter:['Jupiter','b',Body.Jupiter,0,'Two dark belts and up to four moons in a row'],saturn:['Saturn','b',Body.Saturn,0,'The rings, clear at last'],mars:['Mars','b',Body.Mars,0,'A small orange disk'],venus:['Venus','b',Body.Venus,0,'Very bright, with a phase like the Moon'],
m42:['the Orion Nebula','d',5.588,-5.39,'A gray cloud where stars are born'],m45:['the Pleiades','d',3.79,24.12,'A handful of blue-white stars'],m44:['the Beehive','d',8.67,19.67,'A loose swarm of stars'],m81:['two galaxies in Ursa Major','d',9.926,69.2,'Two faint smudges. Their light left 12 million years ago'],m3:['the star cluster M3','d',13.703,28.38,'A ball of many thousands of stars'],m13:['the Hercules Cluster','d',16.695,36.46,'A ball of many thousands of stars'],m31:['the Andromeda Galaxy','d',.712,41.27,'A long, soft glow. Its light left 2.5 million years ago'],m57:['the Ring Nebula','d',18.893,33.03,'A tiny gray smoke ring'],albireo:['Albireo','d',19.512,27.96,'A gold star beside a blue one']};
const hz=(k,t)=>{const x=T[k];let ra=x[2],dec=x[3];if(x[1]==='b'){const e=Equator(x[2],t,OB,true,true);ra=e.ra;dec=e.dec}const h=Horizon(t,OB,ra,dec,'normal');return{alt:h.altitude,az:h.azimuth}};
const sunAt=t=>{const e=Equator(Body.Sun,t,OB,true,true),h=Horizon(t,OB,e.ra,e.dec,'normal');return{alt:h.altitude,az:h.azimuth}};
const DIR=['north','northeast','east','southeast','south','southwest','west','northwest'],dir=a=>DIR[Math.round(a/45)%8],high=a=>a>58?'Almost overhead':a>35?`High`:a>18?'Halfway up':'Low';
const lit=t=>Illumination(Body.Moon,t).phase_fraction,wax=t=>MoonPhase(t)<180;
/* everything the page needs for one moment */
const sky=(d,min)=>{const t=at(d,min),s=sunAt(t),m=hz('moon',t),k=lit(t),glare=m.alt>0?k:0,out=Object.keys(T).map(id=>{const h=hz(id,t),b=T[id][1]==='b';return{id,n:T[id][0],line:T[id][4],...h,ok:h.alt>14&&(id==='moon'?s.alt<2:id==='venus'||id==='jupiter'?s.alt<-4:b?s.alt<-7:s.alt<-11&&!(glare>.75&&['m31','m81','m57','m42','m3'].includes(id)))}}).filter(x=>x.ok);
const all={};for(const b of['jupiter','saturn','mars','venus'])all[b]=hz(b,t);return{sun:s,moon:{...m,k,wax:wax(t)},T:out,all,snow:d<'2027-03-15'?1:d<'2027-04-05'?.5:0,rot:Rotation_EQJ_HOR(MakeTime(t),OB).rot}};
const evt=(d,a)=>{const x=SearchAltitude(Body.Sun,OB,-1,at(d,14*60),1,a);return x?mins(d,x.date):null};
const nc={},night=d=>nc[d]??=(()=>{const x=SearchRiseSet(Body.Sun,OB,-1,at(d,14*60),1),set=mins(d,x.date),dark=evt(d,-11),t=Math.max(20*60,dark+10),s=sky(d,t);return{set,dark,k:s.moon.k,moon:s.moon.alt>0,T:s.T,at:t}})();
/* Jupiter's four moons, left and right of the planet, in planet widths */
const jm=(d,min)=>{const t=MakeTime(at(d,min)),g=GeoVector(Body.Jupiter,t,true),j=JupiterMoons(t),r=Math.hypot(g.x,g.y,g.z),u=[g.x/r,g.y/r,g.z/r],R=71492/1.495978707e8,pole=[-.0146,-.4303,.9026],e=[pole[1]*u[2]-pole[2]*u[1],pole[2]*u[0]-pole[0]*u[2],pole[0]*u[1]-pole[1]*u[0]],q=Math.hypot(...e);return[j.io,j.europa,j.ganymede,j.callisto].map(m=>({x:(m.x*e[0]+m.y*e[1]+m.z*e[2])/q/R,back:m.x*u[0]+m.y*u[1]+m.z*u[2]>0}))};
/* evenings. Groups: first and third Wednesday. Families: every Wednesday */
const NOW='2027-02-22',END='2027-06-30',LECT={'2027-05-19':'NASA lecture'},wk=d=>Math.ceil(+d.slice(8)/7),isG=d=>wd(d)===3&&[1,3].includes(wk(d))&&!LECT[d],weds=(()=>{const o=[];for(let d=addD(NOW,(3-wd(NOW)+7)%7);d<=END;d=addD(d,7))o.push(d);return o})();
const PROG=['Solar system','Stars','Nebulas','Galaxies','Deep space objects','Aliens','Telescopes'],CREW={ho:'Hollis',re:'Renata',fe:'Ferris'};
/* made-up groups; k: g group, f family */
const SEED=[{c:'K7RW',k:'g',d:'2027-03-03',n:'Troop 41',ad:4,st:17,ag:'8 to 11',p:'Solar system',i:'ho'},{c:'M2TX',k:'f',d:'2027-02-24',n:'Okafor family',ad:3,st:4,ag:'',p:'',i:'re'},{c:'Q9LD',k:'g',d:'2027-03-17',n:'Fifth grade, Pine Street School',ad:6,st:26,ag:'10 to 11',p:'Aliens',i:''},{c:'T4HV',k:'f',d:'2027-03-10',n:'Lindqvist family',ad:2,st:5,ag:'',p:'',i:''}];
const AWAY={ho:['2027-03-17'],re:['2027-03-03'],fe:['2027-02-24','2027-03-17']},free=(d,aw)=>Object.keys(CREW).filter(i=>!(aw[i]||[]).includes(d));
/* an evening takes one group, or small parties up to 20 people */
const room=(d,k,A)=>{const l=A.filter(v=>v.d===d&&1);if(LECT[d])return 0;if(l.some(v=>v.k==='g'))return 0;const n=l.reduce((a,v)=>a+v.ad+v.st,0);return k==='g'?(isG(d)&&!l.length?40:0):Math.max(0,20-n)};
const gift=(ad,st)=>ad*5+st*2,code=n=>{const a='ACDEFGHJKLMNPQRTUVWXY34679';let x=(n*48271+90121)%456976,s='';for(let i=0;i<4;i++){s+=a[x%26];x=Math.floor(x/26)+7}return s};
/* the order for one evening: what sets first comes first */
const plan=d=>{const n=night(d),t0=Math.max(19*60+50,n.dark-10),o=[];const c=new Set();for(let i=0;i<5;i++){const t=t0+i*18,s=sky(d,t).T.filter(x=>!c.has(x.id)).map(x=>({...x,later:sky(d,t+110).T.find(y=>y.id===x.id)?.alt??0})).sort((a,b)=>(a.later>18)-(b.later>18)||W.indexOf(a.id)-W.indexOf(b.id))[0];if(!s)continue;c.add(s.id);o.push({t,...s})}return o};
const W=['moon','jupiter','saturn','mars','venus','m42','m45','m44','m13','m3','m31','m81','m57','albireo'];
export{LAT,LON,addD,wd,ds,dl,sh,WD,MO,at,hm,T,sky,night,jm,dir,high,NOW,END,LECT,isG,weds,PROG,CREW,SEED,AWAY,free,room,gift,code,plan,W};
