/* The rules of the trips. No page code here, so node can test it. */
(g=>{const ms=d=>Date.parse(d+'T00:00:00Z'),addD=(d,n)=>new Date(ms(d)+n*864e5).toISOString().slice(0,10),wd=d=>new Date(ms(d)).getUTCDay(),dif=(a,b)=>Math.round((ms(b)-ms(a))/864e5);
const WD=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],MO=['January','February','March','April','May','June','July','August','September','October','November','December'],ds=d=>`${+d.slice(8)} ${MO[+d.slice(5,7)-1]}`,dl=d=>`${WD[wd(d)]} ${ds(d)}`;
const NOW='2027-04-20',OPEN='2027-03-22',END='2027-10-31',MAX=12,WH=3,CREW=2;
/* four trips: arrive, start, back, suggested donation (2026), routes */
const T={am:{n:'Morning',ar:'10:00',st:'10:15',bk:'12:30',f:85,r:['High Lane']},pm:{n:'Afternoon',ar:'13:00',st:'13:15',bk:'16:30',f:125,r:['Higher Poynton','New Mills']},day:{n:'All day',ar:'10:00',st:'10:15',bk:'16:30',f:190,r:['Adlington','Whaley Bridge','Buxworth']},ev:{n:'Evening',ar:'17:45',st:'18:00',bk:'20:00',f:90,r:['High Lane']}};
const hits=(a,b)=>a===b||(a==='day'&&(b==='am'||b==='pm'))||(b==='day'&&(a==='am'||a==='pm'));
/* does this trip run on this day at all: evenings from May to August, not on Sundays */
const runs=(d,t)=>d>=OPEN&&d<=END&&(t!=='ev'||(d>='2027-05-01'&&d<='2027-08-31'&&wd(d)!==0)),free=(d,t,B)=>d>NOW&&runs(d,t)&&!B.some(b=>b.d===d&&hits(b.t,t));
const next=(d,t,B)=>{const o=[];for(let i=1;i<160&&o.length<3;i++){const x=addD(d,i);if(free(x,t,B))o.push(x)}return o};
/* the invoice goes out four weeks before, and is due after seven days; later bookings pay when they get it */
const bill=(d,now)=>{const s=addD(d,-28);return s>now?{on:s,due:addD(s,7)}:{on:now,due:now}},back=(d,now)=>{const n=dif(now,d);return n<=14?0:n<=28?50:n<=42?90:null};
const code=n=>{const a='ACDEFGHJKLMNPQRTUVWXY34679';let x=(n*51749+90121)%456976,s='';for(let i=0;i<4;i++){s+=a[x%26];x=Math.floor(x/26)+7}return s};
/* made-up groups and crew */
const GR='Beechfield day centre,Thornlea school,Marrow family,Hollins care home,Northgate stroke club,Willow Bank hospice,Tuesday lunch club,Ashdene sight group,Kestrel youth group,Rosedale nursing home,Linden parents group,Birch Court residents,Parr family,Fernside respite house'.split(','),VO=['Dennis','Hilary','Omar','Pauline','Graham','Tess','Wilf'];
const SEED=(()=>{let s=5;const R=()=>(s=(s*16807)%2147483647)/2147483647,o=[];let i=0;for(let d='2027-04-20';d<=END;d=addD(d,1)){const w=wd(d),k=R(),q=d==='2027-04-20'?['day']:k<.17?['day']:k<.30?['am','pm']:k<.42?['pm']:k<.52?['am']:[];if(w===0&&k<.4&&d!=='2027-04-20')continue;if(runs(d,'ev')&&R()<.18)q.push('ev');for(const t of q){const n=dif(NOW,d),p=5+Math.floor(R()*8),c=n<1?3:n<4?2:n<24?Math.min(3,Math.floor(R()*4)):n<40?Math.floor(R()*3):0,a=Math.floor(R()*7);o.push({c:'S'+String(i).padStart(3,'0'),d,t,g:GR[i%14],p,w:Math.min(3,Math.floor(R()*4)),r:T[t].r[Math.floor(R()*T[t].r.length)],cr:[...Array(c)].map((_,j)=>VO[(a+j*2)%7]),ok:n<100||i%6?1:0,pd:n<14||(n<28&&R()<.6)?1:0,iv:n<26?1:0});i++}}return o})();
g.CB={addD,wd,dif,ds,dl,WD,MO,NOW,OPEN,END,MAX,WH,CREW,T,hits,runs,free,next,bill,back,code,SEED,VO};if(typeof module!=='undefined')module.exports=g.CB})(typeof window!=='undefined'?window:globalThis);
