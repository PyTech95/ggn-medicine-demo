/* Tides, tide windows, fees and forms. No page code here, so node can test it. Heights in metres above chart datum. */
(g=>{'use strict';
const D2=Math.PI/180,DAY=864e5,day=iso=>Date.UTC(+iso.slice(0,4),+iso.slice(5,7)-1,+iso.slice(8,10)),iso=t=>new Date(t).toISOString().slice(0,10),addD=(d,n)=>iso(day(d)+n*DAY);
/* British Summer Time: last Sunday of March to last Sunday of October, 01:00 UTC */
const lastSun=(y,m)=>{const d=new Date(Date.UTC(y,m+1,0));return d.getTime()-d.getUTCDay()*DAY+36e5},off=t=>{const y=new Date(t).getUTCFullYear();return t>=lastSun(y,2)&&t<lastSun(y,9)?60:0};
/* a simple tide: moon and sun, three terms. Spring and neap heights at Dunbar are 5.3, 4.1, 2.0 and 0.9 */
const Z0=3.08,A={m2:1.62,s2:.57,n2:.3},G={m2:67,s2:107,n2:46};
const ht=u=>{const d=(u-Date.UTC(2000,0,1,12))/DAY,s=218.316+13.176396*d,h=280.466+.985647*d,p=83.353+.111404*d,T=((u%DAY)/36e5)*15,m=2*(T+h-s),n=m-(s-p);return Z0+A.m2*Math.cos((m-G.m2)*D2)+A.s2*Math.cos((2*T-G.s2)*D2)+A.n2*Math.cos((n-G.n2)*D2)};
/* minute of a local day -> height */
const utc=(d,m)=>{const t=day(d)+m*6e4;return t-off(t)*6e4},tide=(d,m)=>ht(utc(d,m));
const ext=(d,a=0,b=1440)=>{const o=[];for(let m=a;m<b;m++){const x=tide(d,m-1),y=tide(d,m),z=tide(d,m+1);if(y>=x&&y>z)o.push({m,h:y,hw:1});if(y<=x&&y<z)o.push({m,h:y,hw:0})}return o};
/* the two example depths: the bed at the entrance and at the visitors' berth. The three hours are the harbour's own rule */
const BAR=1,BERTH=.5,UKC=.5,H3=180;
const ok=(d,m,dr,X)=>(X||ext(d,m-400,m+400)).some(e=>e.hw&&Math.abs(e.m-m)<=H3)&&tide(d,m)-BAR>=dr+UKC;
const runs=(f,a,b,step=5)=>{const o=[];let s=null;for(let m=a;m<=b;m+=step){const y=m<b&&f(m);if(y&&s===null)s=m;if(!y&&s!==null){o.push([s,m]);s=null}}return o};
const win=(d,dr,a=0,b=1440)=>{const X=ext(d,a-400,b+400);return runs(m=>ok(d,m,dr,X),a,b)},aground=(d,dr,a,b)=>runs(m=>tide(d,m)-BERTH<dr,a,b);
const pad=n=>String(n).padStart(2,'0'),T=m=>{m=((Math.round(m)%1440)+1440)%1440;return pad(Math.floor(m/60))+':'+pad(m%60)};
const WD=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],MO=['January','February','March','April','May','June','July','August','September','October','November','December'],dl=d=>{const x=new Date(day(d));return`${WD[x.getUTCDay()]} ${x.getUTCDate()} ${MO[x.getUTCMonth()]}`},ds=d=>{const x=new Date(day(d));return`${x.getUTCDate()} ${MO[x.getUTCMonth()].slice(0,3)}`};
const gbp=n=>'£'+(Number.isInteger(n)?n.toLocaleString('en-GB'):n.toFixed(2));
/* fees of April 2026 to March 2027 */
const night=L=>L>10?25:20,year=L=>348+Math.max(0,L-6)*58,hard=L=>25*L;
const code=n=>{const L='ACDEFHJKLMNPRTUVWXY3479';let o='';n=(n*6151+90121)%L.length**4;for(let i=0;i<4;i++){o+=L[n%L.length];n=Math.floor(n/L.length)}return o};
const PLACES=3,NOW={d:'2027-06-16',m:620};
/* people and boats are made up. a: arrival minute planned, n: nights */
const SEED=[{c:'K7MX',b:'Tern',n:'H. Lindqvist',L:9.2,dr:1.4,k:1,d:'2027-06-15',nt:2,a:null,st:'in',paid:1},{c:'R4HD',b:'Selkie Two',n:'M. Baird',L:11.3,dr:1.9,k:1,d:'2027-06-16',nt:1,a:900,st:'ok',paid:0},{c:'W9TF',b:'Pipit',n:'J. Osei',L:7.4,dr:.8,k:0,d:'2027-06-16',nt:1,a:1100,st:'ok',paid:0},{c:'C3VA',b:'Noordster',n:'P. de Wit',L:12.6,dr:2.1,k:1,d:'2027-06-17',nt:2,a:null,st:'ok',paid:0},{c:'Y7LN',b:'Bluebottle',n:'S. Rennie',L:8.1,dr:1.2,k:0,d:'2027-06-19',nt:2,a:null,st:'ok',paid:0},{c:'E4PJ',b:'Marram',n:'T. Quaye',L:9.8,dr:1.6,k:1,d:'2027-06-19',nt:1,a:null,st:'ok',paid:0},{c:'H9DK',b:'Fulmar Lass',n:'A. Doig',L:10.4,dr:1.7,k:1,d:'2027-06-19',nt:3,a:null,st:'ok',paid:0}];
const on=(l,d)=>l.filter(v=>v.st!=='no'&&v.d<=d&&addD(v.d,v.nt)>d),free=(l,d,n)=>{let f=PLACES;for(let i=0;i<n;i++)f=Math.min(f,PLACES-on(l,addD(d,i)).length);return Math.max(0,f)};
/* the bay dries: work is possible about three hours each side of low water */
const bay=(d,n)=>{const o=[];for(let i=0;i<n;i++){const x=addD(d,i);ext(x,0,1440).filter(e=>!e.hw&&e.m>=510&&e.m<=1140).forEach(e=>o.push({id:x+'-'+e.m,d:x,a:e.m-H3,b:e.m+H3,lw:e.m,h:e.h}))}return o};
const MOOR=[['Kittiwake','Leisure',5.4,'ok','2027-09-02'],['Provider II','Fishing',9.9,'ok','2027-11-20'],['Sea Holly','Leisure',7.8,'ins','2027-06-23'],['Mairi Ann','Fishing',8.4,'ok','2028-01-14'],['Puffin','Leisure',4.9,'ins','2027-06-11'],['Lammermuir','Leisure',9.1,'ok','2027-08-30'],['Girl Isobel','Fishing',10.6,'ins','2027-06-28']].map((a,i)=>({id:'m'+i,b:a[0],u:a[1],L:a[2],ins:a[4]}));
const WAIT=[['2025-11-03','Leisure',6.2,.7],['2026-02-17','Leisure',8.8,1.5],['2026-09-08','Fishing',7.2,.8],['2027-01-20','Leisure',5.1,.4]].map((a,i)=>({id:'w'+i,d:a[0],u:a[1],L:a[2],dr:a[3],n:['Applicant 1','Applicant 2','Applicant 3','Applicant 4'][i]}));
const csv=r=>'\uFEFF'+r.map(x=>x.map(c=>{c=String(c??'');if(/^[=+\-@\t]/.test(c))c="'"+c;return'"'+c.replace(/"/g,'""')+'"'}).join(',')).join('\r\n');
g.DH={tide,ht,ext,ok,win,aground,runs,T,dl,ds,addD,day,gbp,night,year,hard,code,PLACES,NOW,SEED,on,free,bay,MOOR,WAIT,csv,BAR,BERTH,UKC,off};if(typeof module!=='undefined')module.exports=g.DH})(typeof window!=='undefined'?window:globalThis);
