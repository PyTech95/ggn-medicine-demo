/* Rules, free of the page. Course, prices, dates and refund rules: hdbka.org.uk, read on December 29, 2026. "example" marks what we made up. */
(function(g){
const D=s=>new Date(s+'T12:00:00Z'),iso=d=>d.toISOString().slice(0,10),plus=(s,n)=>iso(new Date(+D(s)+n*864e5)),left=(a,b)=>Math.round((D(a)-D(b))/864e5);
const say=(s,o={weekday:'long',day:'numeric',month:'long'})=>new Intl.DateTimeFormat('en-GB',{...o,timeZone:'UTC'}).format(D(s));
const FEE=100,MEM=33,SEATS=24,ROW=[6,7,6,5],BOTH='2027-01-28',LAST='2027-03-31',HOLD=7; /* HOLD: example, days a cell waits for the money */
const DAYS=['2027-04-24','2027-04-28','2027-05-01','2027-05-05','2027-05-08','2027-05-12','2027-05-15','2027-05-19'];
const total=member=>FEE+(member?0:MEM);
/* what comes back: by 28 January both, by 31 March the course fee, then nothing */
const back=(day,boughtMem,wantsMem=true)=>day<=BOTH?FEE+(boughtMem&&wantsMem?MEM:0):day<=LAST?FEE:0;
/* a cell: 0 free, 1 asked, 2 paid */
const T='2027-01-12';
const B=[[0,'Aisha',2,1,'M'],[1,'Greg',2,1,''],[2,'Noor',2,0,'S'],[3,'Callum',1,1,'L','2027-01-10'],[4,'Beth',2,1,'M'],[6,'Samir',2,1,'L'],[7,'Ines',2,1,''],[9,'Hugh',2,0,'XL'],[10,'Tamsin',1,1,'S','2027-01-03'],[11,'Kofi',2,1,'L'],[13,'Marie',2,1,'M'],[14,'Ola',2,1,''],[15,'Dev',2,1,'M'],[18,'Priya',1,0,'M','2027-01-08'],[19,'Stan',2,1,'L'],[20,'Wendy',2,1,'S'],[22,'Leo',2,1,'M']].map(([c,n,s,m,z,a])=>({c,n,s,m,z,a:a||'2026-12-20'}));
const WAIT=['Farah','Tomasz','Gwen'];
const late=(b,t=T)=>b.s===1&&left(t,b.a)>HOLD,states=l=>{const o=Array(SEATS).fill(0);l.forEach(b=>o[b.c]=b.s);return o};
/* swarm: is it one for the club? */
const KIND={bumble:['Bumblebee','Round, large and furry'],honey:['Honey bee','Slim, golden brown to almost black'],wasp:['Wasp','Smooth, bright yellow and black']};
const PLACE={ball:'A ball on a branch or a post',hole:'In a wall, a roof or a chimney',box:'In a bird box, a compost heap or under decking'};
const AREA={Huddersfield:[53.645,-1.785],Lindley:[53.66,-1.82],Golcar:[53.638,-1.85],Slaithwaite:[53.623,-1.88],Marsden:[53.601,-1.93],Meltham:[53.593,-1.85],Honley:[53.603,-1.793],Holmfirth:[53.57,-1.787],Kirkburton:[53.61,-1.7],Almondbury:[53.633,-1.745]};
const miles=(a,b)=>{const p=AREA[a],q=AREA[b],y=(p[0]-q[0])*69.1,x=(p[1]-q[1])*69.1*Math.cos(p[0]*Math.PI/180);return Math.round(Math.hypot(x,y))};
const judge=(k,p,m)=>k==='bumble'?{y:0,h:'Bumblebees. Leave them in peace',t:'A nest is small, and it ends by itself in autumn. They rarely sting. The club cannot move them, and they do not need it.'}:k==='wasp'?{y:0,h:'Wasps. Not one for beekeepers',t:'The club helps with honey bees only. Keep away from the nest. If it is in a bad place, a pest control firm can help.'}:!p?null:p==='hole'?{y:0,h:'They have moved in',t:'A colony that has made a home is work for a specialist, not for a swarm collector. Do not close the hole.'}:p==='box'?{y:2,h:'Look once more, please',t:'Honey bees rarely choose such a place, but bumblebees love it. Are they round and furry? Then it is the picture on the left.'}:m&&(m<4||m>7)?{y:2,h:'A strange time for a swarm',t:'Swarms come between April and July. Please ring the coordinator, and say what you see.'}:{y:1,h:'That is a honey bee swarm',t:'They are calm, because they only look for a home. Keep children and pets away, and do not touch them. A beekeeper can collect them. It is free, and a little for the petrol is welcome.'};
/* examples from here */
const COL=[{n:'Joan',a:'Honley',f:1},{n:'Rashid',a:'Lindley',f:1},{n:'Petra',a:'Slaithwaite',f:0},{n:'Mick',a:'Kirkburton',f:1}];
const SW=[{c:'s1',a:'Holmfirth',w:'Apple tree, 2 metres up',t:'14:05',n:'Mrs. Hall'},{c:'s2',a:'Golcar',w:'Fence post by the school gate',t:'13:40',n:'Mr. Iqbal'},{c:'s3',a:'Almondbury',w:'Hedge, one metre up',t:'11:15',n:'Jo'}];
const near=a=>COL.filter(x=>x.f).map(x=>({...x,d:miles(a,x.a)})).sort((p,q)=>p.d-q.d);
const CREW=['Aisha','Greg','Noor','Callum','Beth','Farah','Samir','Ines','Tomasz','Hugh','Gwen','Kofi','Rory','Marie','Ola','Dev','Lucia','Neil','Priya','Stan','Wendy','Ada','Leo','Jim'],SIZE='M,,S,L,M,S,L,,XL,XL,M,L,M,M,,M,S,L,M,L,S,,M,L'.split(',');
g.HB={D,plus,left,say,FEE,MEM,SEATS,ROW,BOTH,LAST,HOLD,DAYS,total,back,T,B,WAIT,late,states,KIND,PLACE,AREA,miles,judge,COL,SW,near,CREW,SIZE};
})(typeof window==='undefined'?globalThis:window);
