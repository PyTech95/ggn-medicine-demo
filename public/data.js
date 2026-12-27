/* Fares are the ones printed on bequiaexpress.com on 27 December 2026, in Eastern Caribbean dollars: [one way, return].
   Boats' sizes, staff and passengers are made-up examples. */
const CAR={car:'Car',moto:'Motorcycle',mini:'Minibus',bus:'Large bus'};
const f=(a,t,c,car,moto,mini,bus)=>({a,t,c,car,moto,mini,bus});
const FARE0={
'kin-beq':f([25,40],[20,35],[15,25],[60,100],[25,40],[80,150],[160,300]),
'kin-can':f([60,120],[35,70],[20,40],[200,350],[50,100],[250,450],[600,1000]),
'kin-may':f([80,160],[40,80],[25,50],[250,450],[50,100],[300,550],[700,1200]),
'kin-uni':f([80,160],[40,80],[25,50],[250,450],[70,130],[350,650],[700,1200]),
'can-may':f([25,50],[20,40],[20,40],[100,175],[50,90],[120,230],[250,450]),
'can-uni':f([40,80],[25,50],[20,40],[100,175],[25,45],[70,130],[140,260]),
'may-uni':f([20,40],[15,30],[10,20],[50,100],[30,50],[40,75],[80,150])};
const CAP={beq:{p:180,v:16},south:{p:150,v:12}};
const NAMES=['Ollivierre','Browne','Hazell','Simmons','Quashie','Gellizeau','Davis','Adams','Stowe','Peters','Joseph','Wallace','Gregg','Lewis','Mitchell','Snagg','Alexander','Bynoe','Leslie','Compton'],FIRST=['Ann','Kirk','Marlon','Verna','Dexter','Joy','Sheldon','Avis','Curtis','Nola','Trevor','Gail','Lennox','Ruth','Orton','Pearl'];
/* the same made-up passengers every time for the same sailing */
const seedB=s=>{let h=0;for(const c of s.sid)h=(h*31+c.charCodeAt(0))>>>0;const r=n=>{h=(h*1103515245+12345)>>>0;return Math.floor(h/65536)%n},P=s.stops,o=[],N=9+r(9);for(let i=0;i<N;i++){let a=0,b=P.length-1;if(P.length>2){do{a=r(P.length-1)}while(P[a][1]==null);b=a+1+r(P.length-1-a)}if(P[a][0]===P[b][0])b=a+1;const v=r(5)===0?['car','car','moto','mini'][r(4)]:'';o.push({id:'BX-'+(1000+((h>>>8)%440)*20+i),name:FIRST[r(16)]+' '+NAMES[r(20)],tel:'',q:{a:1+r(3),t:r(5)===0?1:0,c:r(4)===0?1+r(2):0},car:v,legs:[{sid:s.sid,a:P[a][0],b:P[b][0],t:P[a][1]}],seed:1})}return o};
if(typeof module!=='undefined')module.exports={FARE0,CAR,CAP,seedB};
