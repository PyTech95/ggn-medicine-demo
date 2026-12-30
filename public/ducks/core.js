/* The race in numbers. Prices, 2,500 ducks, 40 winners, 20 families for each order: fopv.org.uk, read 30 December 2026. */
(g=>{'use strict';
const N=2500,WIN=40,MAX=20,T='2027-03-20',RACE='2027-03-29',say=(s,o={weekday:'long',day:'numeric',month:'long',year:'numeric'})=>new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',...o}).format(new Date(s+'T12:00:00Z'));
const days=(a,b)=>Math.round((Date.parse(b)-Date.parse(a))/864e5),cost=n=>Math.floor(n/6)*5+n%6;
/* a fixed walk through all the ducks, so numbers look mixed and none is left out */
const walk=k=>(k*1237+811)%N+1,ok=n=>Number.isInteger(n)&&n>=1&&n<=N;
const count=L=>{const c=new Uint8Array(N+1);for(const o of L)for(const d of o.d)c[d]++;return c};
/* give n ducks: always those with the fewest owners, never the same duck twice to one person */
const give=(n,L,have=[],love=0,from=0)=>{const c=count(L),mine=new Set(have),out=[];if(ok(love)&&!mine.has(love)){out.push(love);mine.add(love)}let lo=0;while(out.length<n&&lo<200){for(let k=0;k<N&&out.length<n;k++){const d=walk(k+from);if(c[d]<=lo&&!mine.has(d)){out.push(d);mine.add(d)}}lo++}return out};
const owners=(d,L)=>L.filter(o=>o.d.includes(d));
/* examples: names, phones (07700 900 is a range for films and books), sales */
const F=['Priya','Tom','Aisha','Jack','Mei','George','Sofia','Kwame','Ellie','Omar','Hannah','Ravi','Grace','Liam','Zara','Ben','Ines','Alfie','Nadia','Joe','Freya','Samir','Lucy','Dan','Amara','Will','Chloe','Yusuf','Beth','Leo'],Z='SBHWTKMCPRLGD',PAT=[6,6,1,6,2,6,1,12,6,1,3,6];
const base=(()=>{const L=[];let k=0,i=0;while(k<3214){const n=Math.min(PAT[i%PAT.length],3214-k),d=[];for(let j=0;j<n;j++)d.push(walk(k+j));k+=n;L.push({i:'o'+i,r:100+i,n:F[i*7%30]+' '+Z[(i*5+(i/30|0))%13]+'.',p:'07700 900'+String(i*37%1000).padStart(3,'0'),d,ch:n%6?'cafe':i%4?'web':'cafe',t:i%23===4});i++}return L})();
const TUBE=[...Array(WIN)].map((_,i)=>walk(i*i*29+i*413+905)).filter((x,i,a)=>a.indexOf(x)===i);
const PRIZES=[['Meal for two in a pub',3],['Voucher from a builders’ merchant',1],['Archery lesson',1],['Two match day tickets',1],['Coffee and cake for two',8],['Day trip for two by coach',1],['House plant',3],['Voucher from a deli',6],['Crêpe voucher',10],['Box of tea and coffee',5],['Skateboard',1],['Children’s wild play day',4],['Voucher from a flower shop',12]];
const calls=(tube,L)=>tube.flatMap((d,i)=>owners(d,L).map(o=>({k:i+'-'+o.i,place:i+1,d,o})));
/* the next call: who was not reached waits at the end, three tries in all */
const next=(Q,st)=>{const open=Q.filter(c=>{const s=st[c.k]||{};return s.z==null&&(s.t||0)<3});open.sort((a,b)=>((st[a.k]?.t||0)-(st[b.k]?.t||0))||a.place-b.place);return open[0]||null};
const left=st=>PRIZES.map(([n,c],i)=>[n,c-Object.values(st).filter(s=>s.z===i).length]);
g.DK={N,WIN,MAX,T,RACE,say,days,cost,walk,ok,count,give,owners,base,TUBE,PRIZES,calls,next,left};
})(typeof window==='undefined'?globalThis:window);
