/* Rules of the mill, free of the page. Hours, prices and brick rules: littlechutewindmill.org, read on December 29, 2026. "example" marks what we made up. */
(function(g){
const pad=n=>String(n).padStart(2,'0'),D=s=>new Date(s+'T12:00:00Z'),iso=d=>d.toISOString().slice(0,10);
const HOL={'2027-05-28':'Memorial Day weekend','2027-05-29':'Memorial Day weekend','2027-07-02':'Independence Day weekend','2027-07-03':'Independence Day weekend','2027-09-03':'Labor Day weekend','2027-09-04':'Labor Day weekend'};
/* April and October: Friday, Saturday. May to September: Wednesday to Saturday. 11 to 3. */
const open=s=>{const d=D(s),m=d.getUTCMonth()+1,w=d.getUTCDay();if(d.getUTCFullYear()!==2027||m<4||m>10||HOL[s])return false;return m===4||m===10?w===5||w===6:w>=3&&w<=6};
const month=m=>{const n=new Date(Date.UTC(2027,m,0)).getUTCDate();return Array.from({length:n},(_,i)=>`2027-${pad(m)}-${pad(i+1)}`)};
const days=(from,n)=>{const o=[];let d=D(from);while(o.length<n&&d.getUTCFullYear()===2027){const s=iso(d);if(open(s))o.push(s);d=new Date(+d+864e5)}return o};
const say=(s,o={weekday:'long',month:'long',day:'numeric'})=>new Intl.DateTimeFormat('en-US',{...o,timeZone:'UTC'}).format(D(s));
/* example: 45 minutes, at most 20 people climb together, two groups at the same time */
const SL=['11:00','11:45','12:30','1:15','2:00'],MAX=20,PAR=2,CAP=80;
const split=n=>{const k=Math.ceil(n/MAX),b=Math.floor(n/k),r=n%k;return Array.from({length:k},(_,i)=>b+(i<r?1:0))};
/* used: how many groups already climb in each slot. Returns the start slots that work. */
const plan=(n,used=[0,0,0,0,0])=>{if(!(n>0)||n>CAP)return[];const gr=split(n),need=Math.ceil(gr.length/PAR),span=Math.max(2,need),o=[];for(let s=0;s+span<=SL.length;s++){const u=used.slice(),at=[];let ok=true;gr.forEach((_,i)=>{const k=s+Math.floor(i/PAR);if(u[k]>=PAR)ok=false;else{u[k]++;at.push(k)}});if(ok)o.push({s,end:s+span,groups:gr.map((c,i)=>({c,up:at[i],down:at[i]===s?s+1:s}))})}return o};
const fee=(k,a,c)=>k==='school'?(a+c)*4:a*8+c*5;
/* bricks: four lines, capitals, 24 characters with spaces */
const BL=24,BN=4,clean=s=>String(s).toUpperCase().replace(/[’‘]/g,"'").replace(/[^A-Z0-9 .,&'\-\/+()ÀÁÂÄÇÈÉÊËÍÎÏÑÓÔÖÚÛÜ]/g,'').replace(/ {2,}/g,' ').slice(0,BL);
const doubt=l=>{const o=[];l.forEach((t,i)=>{if(/([A-Z])\1\1/.test(t))o.push(`Line ${i+1}: the same letter three times`);const y=t.match(/\b\d{3,}\b/g)||[];y.forEach(v=>{if(!/^(1[5-9]|20)\d\d$/.test(v))o.push(`Line ${i+1}: is ${v} a year?`)});const w=t.split(' ');w.forEach((x,k)=>{if(x&&x===w[k+1])o.push(`Line ${i+1}: “${x}” twice`)})});if(l.some((t,i)=>!t.trim()&&l.slice(i+1).some(x=>x.trim())))o.push('There is an empty line in the middle');return o};
/* wind in miles an hour. The limits are examples, a miller sets the real ones */
const mill=w=>{const r=w<7?0:w>30?0:Math.min(20,(w-4)*.95);return{sail:Math.round(r),stone:Math.round(r)*6,cloth:w<7?1:w>30?0:Math.max(.3,1.25-w/27),t:w<7?'Too calm. The mill rests':w>30?'Too strong. The miller puts on the brake':w<13?'A light wind. The sails wear all their canvas':w<22?'A good wind for flour':'Strong. The miller takes canvas off'}};
const need=(s,q)=>{const n=q.filter(x=>x.d===s&&x.ok).reduce((t,x)=>t+split(x.n).length,0);return{Greeter:1,Miller:1,Guide:Math.max(1,Math.min(3,Math.ceil(n/2)+(n?1:0)))}};
const P=[
{id:'sails',n:'The sails',h:'It starts with canvas',f:'Four sails catch the wind, like a boat does. In a light wind the miller spreads all the canvas. When it blows hard, he rolls some of it up.',q:'How far does a sail tip travel in one turn?',a:'In our drawing about 240 feet, most of a football field.'},
{id:'cap',n:'The cap',h:'The roof can turn',f:'The wind changes, so the top of the mill turns with it. Down on the deck, people push a winch, and the whole cap swings to face the wind.',q:'What is the big wheel inside?',a:'The brake wheel. It sits on the same shaft as the sails, so it turns exactly as fast as they do.'},
{id:'shaft',n:'The long shaft',h:'Around becomes down',f:'The big wheel meets a small one, and the turning goes around a corner. Now a tall wooden shaft carries it down through the floors.',q:'Why is the second wheel smaller?',a:'A small wheel must hurry to keep up. In our drawing, the shaft turns twice for each turn of the sails.'},
{id:'stones',n:'The stones',h:'Two stones, a hair apart',f:'The lower stone never moves. The upper stone spins just above it. Grain falls into the hole in the middle and comes out at the edge as flour.',q:'Do the stones touch?',a:'They should not. The miller listens, feels the flour, and sets the gap.'},
{id:'flour',n:'The flour',h:'Still warm in the bag',f:'The flour slides down a chute, one floor below, into a sack. Volunteers grind wheat here, and barley too.',q:'How does the miller know it is good?',a:'With a thumb. Flour goes between thumb and finger, again and again, all day.'},
{id:'deck',n:'The deck',h:'The best view on Main Street',f:'You walk out on the wooden deck that runs around the mill. From here the miller reaches the sails, and you see the village.',q:'Why is there a deck at all?',a:'The sails must hang high to catch the wind, so the miller needs a floor up in the air.'},
{id:'door',n:'The front door',h:'Start here, on the ground',f:'In the Van Asten Visitor Center you can watch films, look at Dutch things and wooden shoes, and buy a gift. Then the tour goes up.',q:'Can everybody come in?',a:'Yes. The mill says that all areas are wheelchair accessible.'}];
const ROLE=['Greeter','Guide','Miller'];
/* examples */
const Q=[{c:'q1',k:'school',w:'Grade 4, Maple Street School',who:'Ms. Carver',d:'2027-05-13',a:6,ch:52,s:0,ok:0},{c:'q2',k:'group',w:'Thursday Walking Club',who:'Don',d:'2027-05-13',a:18,ch:0,s:3,ok:1},{c:'q3',k:'school',w:'Homeschool Friends',who:'Tess',d:'2027-05-14',a:9,ch:14,s:1,ok:0,x:'One child uses a wheelchair.'},{c:'q4',k:'school',w:'Grade 3, River Bend School',who:'Mr. Osei',d:'2027-05-19',a:5,ch:44,s:0,ok:1}].map(x=>({...x,n:x.a+x.ch}));
const SH={'2027-04-02':['Greeter Nora','Miller Wes'],'2027-04-03':['Miller Wes','Guide Ada'],'2027-05-13':['Greeter Nora','Guide Ada'],'2027-05-14':['Greeter Nora','Miller Wes','Guide Ada'],'2027-05-19':['Greeter Nora','Miller Wes','Guide Ada','Guide Sam']};
const B=[['THE CARVER FAMILY','MILWAUKEE TO MAIN STREET','','2027'],['IN MEMORY OF','GRANDPA JOE','HE BAKED EVERY SUNDAY',''],['FOURTH GRADE OF 2027','WE CLIMBED TO THE TOP','',''],['ADA AND SAM','MARRIED 19977','',''],['WELKOM','WELCOME','','']];
g.LW={open,month,days,say,HOL,SL,split,plan,fee,clean,doubt,mill,need,BL,BN,CAP,MAX,P,ROLE,Q,SH,B,BASE:9};
})(typeof window==='undefined'?globalThis:window);
