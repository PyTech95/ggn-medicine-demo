/* The festival: its classes, who may enter them, fees, the timetable and the marks. No page code here, so node can test it. */
(g=>{'use strict';
const A=14; /* school year 1 to 13, 14 is an adult */
const SEC={P:['Piano','piano'],S:['Strings','strings'],W:['Woodwind and brass','wind'],G:['Guitar','guitar'],H:['Harp','harp'],V:['Singing','singing'],D:['Speech and drama','speech']};
/* what people choose, its section, and the words that classes of the other instruments carry */
const INS={pno:['Piano','P'],vio:['Violin or viola','S'],cel:['Cello or double bass','S'],win:['Woodwind','W'],bra:['Brass','W'],gui:['Guitar','G'],har:['Harp','H'],sin:['Singing','V'],spe:['Speech and drama','D']};
/* solo classes of the 2027 syllabus: number, title, first and last school year, lowest and highest grade (0 beginner, 9 any), minutes, fee, instrument when it is only for one. No minutes printed: 0 */
const R=`P1|Beethoven class|1|14|9|9|0|10.5
P2|Bach class|1|14|9|9|7|10.5
P3|Recital, two or three contrasting pieces|1|14|9|9|15|12
P4|Chopin class|1|14|9|9|10|10.5
P5|Contemporary music, published since 1945|1|14|9|9|7|10.5
P6|Own choice, open|1|14|9|9|7|10.5
P8|Own choice, Year 12 to adult|12|14|9|9|7|9.5
P9|Own choice, Years 10 and 11|10|11|9|9|5|9.5
P10|Own choice, Years 8 and 9|8|9|9|9|5|9.5
P11|Own choice, Years 6 and 7|6|7|9|9|4|9.5
P12|Own choice, Year 5|5|5|9|9|4|9.5
P13|Own choice, Year 4|4|4|9|9|3|8.5
P14|Own choice, Year 3 and below|1|3|9|9|3|8.5
P15|Beginners, Year 5 and below|1|5|0|0|2|8.5
P16|Beginners, Years 6 to 8|6|8|0|0|2|8.5
P17|Beginners, Year 9 to adult|9|14|0|0|3|8.5
P18|Junior Bach|1|7|9|9|3|9
P19|Junior Beethoven|1|11|9|9|5|9.5
P20|Junior Chopin|1|13|9|9|5|10
P21|Senior recital|11|13|9|9|12|12
P22|Intermediate recital|8|10|9|9|10|11.5
P23|Junior recital|1|7|9|9|8|10.5
P24|Light music, Year 8 and below|1|8|9|9|3|9
P25|Light music, Years 9 to 13|9|13|9|9|4|9.5
P26|Grade 1 piece|1|14|1|1|0|9
P27|Grade 2 piece|1|14|2|2|0|9
P28|Grade 3 piece|1|14|3|3|0|9.5
P29|Grade 4 piece|1|14|4|4|0|9.5
P30|Grade 5 piece|1|14|5|5|0|9.5
P31|Grade 6 piece|1|14|6|6|0|9.5
P32|Grades 7 and 8 piece|1|14|7|8|0|10
S3|Recital, open|1|14|9|9|15|12
S4|Violin or viola solo, open|1|14|9|9|10|11|vio
S5|Cello or double bass solo, open|1|14|9|9|10|11|cel
S6|Senior recital|11|13|9|9|12|11.5
S7|Intermediate recital|8|10|9|9|10|11
S8|Junior recital|1|7|9|9|8|10.5
S9|Beginners|1|14|0|0|3|8.5
S10|Preliminary, up to grade 1|1|14|0|1|3|8.5
S11|Violin or viola, grade 8|1|14|8|8|10|10|vio
S12|Violin or viola, grades 6 and 7|1|14|6|7|7|9.5|vio
S13|Violin or viola, grades 4 and 5|1|14|4|5|5|9.5|vio
S14|Violin or viola, grades 2 and 3|1|14|2|3|4|9|vio
S15|Violin or viola, grade 1|1|14|1|1|3|9|vio
S16|Cello or double bass, grade 8|1|14|8|8|10|10|cel
S17|Cello or double bass, grades 6 and 7|1|14|6|7|7|9.5|cel
S18|Cello or double bass, grades 4 and 5|1|14|4|5|5|9.5|cel
S19|Cello or double bass, grades 2 and 3|1|14|2|3|4|9|cel
S20|Cello or double bass, grade 1|1|14|1|1|3|9|cel
W2|Recital, open|1|14|9|9|15|12
W3|Woodwind or brass solo, open|1|14|9|9|10|11
W4|Senior recital|11|13|9|9|12|11.5
W5|Intermediate recital|8|10|9|9|10|11
W6|Junior recital|1|7|9|9|8|10.5
W7|Beginners|1|14|0|0|3|8.5
W8|Brass solo, about grade 8|1|14|8|8|10|10|bra
W9|Brass solo, grades 6 and 7|1|14|6|7|7|9.5|bra
W10|Brass solo, grades 4 and 5|1|14|4|5|5|9.5|bra
W11|Brass solo, grades 2 and 3|1|14|2|3|4|9|bra
W12|Brass solo, grade 1|1|14|1|1|3|9|bra
W13|Woodwind solo, about grade 8|1|14|8|8|10|10|win
W14|Woodwind solo, grades 6 and 7|1|14|6|7|7|9.5|win
W15|Woodwind solo, grades 4 and 5|1|14|4|5|5|9|win
W16|Woodwind solo, grades 2 and 3|1|14|2|3|4|9|win
W17|Woodwind solo, grade 1|1|14|1|1|3|9|win
W18|Light music, Years 11 to 13|11|13|9|9|6|10
W19|Light music, Years 8 to 10|8|10|9|9|5|10
W20|Light music, Year 7 and below|1|7|9|9|4|10
G1|Beginners|1|14|0|0|3|8.5
G2|Preliminary, up to grade 1|1|14|0|1|3|8.5
G3|Classical guitar, grade 1|1|14|1|1|3|9
G4|Classical guitar, grades 2 and 3|1|14|2|3|4|9
G5|Classical guitar, grades 4 and 5|1|14|4|5|5|9.5
G6|Classical guitar, grades 6 to 8|1|14|6|8|8|9.5
G7|Recital, open|1|14|9|9|15|12
G8|Light music, Year 10 and below|1|10|9|9|5|10
H1|Beginners|1|14|0|0|3|8.5
H2|Pedal harp, Year 8 and below|1|8|9|9|4|10
H3|Pedal harp, Years 9 to 13|9|13|9|9|5|10.5
H4|Non-pedal harp, Year 8 and below|1|8|9|9|5|10.5
H5|Non-pedal harp, Years 9 to 13|9|13|9|9|6|10.5
H6|Harp, open|1|14|9|9|6|11
H8|Light music|1|14|9|9|6|10
H9|Elementary recital, grades 1 to 3|1|14|1|3|6|10
H10|Intermediate recital, grades 4 and 5|1|14|4|5|10|11
H11|Concert harp recital, grades 6 and 7|1|14|6|7|10|11.5
H12|Advanced recital, grade 8 and over|1|14|8|8|15|13
V3|Oratorio, open|1|14|9|9|7|10.5
V5|Operatic, open|1|14|9|9|7|10.5
V7|Musical, open|1|14|9|9|6|10.5
V22|Own choice, Year 7 and below|1|7|9|9|0|9
V23|Own choice, Years 8 to 10|8|10|9|9|0|9.5
V24|Own choice, Years 11 to 13|11|13|9|9|0|10
V25|Sacred song, Year 8 and below|1|8|9|9|0|9.5
V26|Sacred song, Years 9 to 13|9|13|9|9|0|10
V27|Folk song, Year 7 and below|1|7|9|9|0|9
V28|Folk song, Years 8 to 10|8|10|9|9|0|9.5
V29|Folk song, Years 11 to 13|11|13|9|9|0|10
V30|Light music, Year 7 and below|1|7|9|9|4|9
V31|Light music, Years 8 to 10|8|10|9|9|4|9.5
V32|Light music, Years 11 to 13|11|13|9|9|4|10
V36|Junior recital, two songs|1|9|9|9|0|10.5
V37|Intermediate recital, two songs|10|13|9|9|0|11
V38|Grades 1 and 2 song|1|14|1|2|0|9
V39|Grades 3 and 4 song|1|14|3|4|0|9.5
V40|Grades 5 and 6 song|1|14|5|6|0|9.5
V41|Grades 7 and 8 song|1|14|7|8|0|10
D1|Verse speaking, two poems, adults|14|14|9|9|5|10.5
D12|Solo acting, adults|14|14|9|9|5|10.5
D13|Shakespeare solo, adults|14|14|9|9|5|10.5
D16|Verse speaking, Years 12 and 13|12|13|9|9|3|10
D17|Verse by Charles Causley, Years 10 and 11|10|11|9|9|3|9.5
D18|Verse by John Masefield, Year 9|9|9|9|9|3|9.5
D19|Verse on the sea, Year 8|8|8|9|9|2|9.5
D20|Verse by Elizabeth Jennings, Year 7|7|7|9|9|2|9
D21|Verse speaking, Year 6|6|6|9|9|2|9
D22|Comic verse, Year 5|5|5|9|9|2|9
D23|Verse speaking, Year 4|4|4|9|9|2|9
D24|Verse by Rosen or Prelutsky, Year 3|3|3|9|9|2|8.5
D25|Verse speaking, Year 2|2|2|9|9|2|8.5
D44|Prose speaking, Years 11 to 13|11|13|9|9|4|10
D45|Prose speaking, Years 8 to 10|8|10|9|9|3|9.5
D46|Prose speaking, Year 7|7|7|9|9|3|9
D47|Prose speaking, Year 6|6|6|9|9|3|9
D48|Prose speaking, Year 5|5|5|9|9|2|9
D75|Solo acting, Years 10 to 13|10|13|9|9|5|10
D76|Solo acting, Years 7 to 9|7|9|9|9|4|9.5
D77|Solo acting, Year 6 and below|1|6|9|9|3|9
D78|Shakespeare solo, Years 10 to 13|10|13|9|9|5|10
D79|Shakespeare solo, Years 7 to 9|7|9|9|9|4|9.5`;
const C=R.split('\n').map(l=>{const a=l.split('|');return{id:a[0],s:a[0][0],n:a[1],y:[+a[2],+a[3]],g:[+a[4],+a[5]],m:+a[6],f:+a[7],i:a[8]||''}}),cls=id=>C.find(c=>c.id===id);
/* which classes may this person enter? The narrowest ones first, the open ones last */
const find=(ins,year,grade)=>C.filter(c=>c.s===INS[ins][1]&&(!c.i||c.i===ins)&&year>=c.y[0]&&year<=c.y[1]&&(c.g[0]===9||(grade!==''&&+grade>=c.g[0]&&+grade<=c.g[1]))).sort((a,b)=>rank(a)-rank(b)),rank=c=>(c.g[0]===9?0:-20)+(c.y[1]-c.y[0])+(/ecital/.test(c.n)?6:0);
const ACC=11,ACCS='SWV',NEED=c=>!(c.g[0]===0&&c.s!=='P'),yr=y=>+y===A?'Adult':'Year '+y,gbp=n=>'£'+n.toFixed(2);
/* provisional dates on their page. When two sections share a day, the timetable must keep a person apart */
const DAY={P:['26 to 28 February, or 5 to 7 March','Bromley Parish Church',[26,27,28,105,106,107]],S:['27 or 28 February','Bromley High School',[27,28]],W:['27 or 28 February','Bromley High School',[27,28]],G:['28 February','Bromley High School',[28]],H:['7 March','Bromley Parish Church',[107]],V:['13 March','Farringtons School',[113]],D:['13 or 20 March','Farringtons School',[113,120]]};
const same=(a,b)=>a!==b&&DAY[a][2].some(d=>DAY[b][2].includes(d));
const fee=l=>cls(l.c).f+(l.acc?ACC:0),sum=ls=>ls.reduce((a,l)=>a+fee(l),0);
const check=(v,ls)=>{const m=[];if(!v.n?.trim())m.push(['n','Please write the name for the certificate.']);if(!/^\S+@\S+\.\S+$/.test(v.e||''))m.push(['e','Please check the email. The date and time are sent there.']);if(!v.ok)m.push(['ok','Please tick this box, or ask a parent or guardian.']);ls.forEach((l,i)=>{const c=cls(l.c);if(NEED(c)&&!(v['p'+i]||'').trim())m.push(['p'+i,'Rule 6B: title and composer or author must be here.']);const t=parseFloat(v['m'+i]);if(c.m&&t>c.m)m.push(['m'+i,`The limit in this class is ${c.m} minutes.`])});return m};
/* the day: Saturday 13 March, two halls. All people are made up */
const FN=['Amelie','Ben','Chidi','Daisy','Ewan','Freya','Gopal','Hana','Isaac','Jas','Kitty','Leo','Mina','Noah','Orla','Nia','Quinn','Rosa','Sam','Tara'],LN=['Adeyemi','Brook','Castle','Dhillon','Ellis','Frost','Grant','Hughes','Iqbal','Jarvis','Kaur','Lowe','Marsh'];
const P=(i)=>({id:'n'+i,n:FN[i*7%20]+' '+LN[i*5%13]}),row=(c,m,l)=>({c,m,p:l.map(P)});
const HALL={A:['Singing','Main hall'],B:['Speech and drama','Drama studio']};
const SEED={A:[row('V22',4,[1,2,3,4,5,6,7]),row('V30',4,[1,8,3,9,10]),row('V23',4,[11,12,13,14,15,16]),row('V31',4,[11,17,13,18]),row('V24',5,[19,20,21,22]),row('V32',4,[19,23,21])],B:[row('D22',2,[2,5,24,25,26,27]),row('D77',3,[1,28,29,7,30]),row('D20',2,[31,32,8,33]),row('D76',4,[34,12,35,36]),row('D45',3,[14,37,38,16,39]),row('D75',5,[40,20,41,42])]};
const START=570,GAP=2,LUNCH=45,WALK=10;
/* slots: every performer gets a planned minute. Lunch comes before the first class that would start after 12:30 */
const plan=rows=>{let t=START,l=0;return rows.map(r=>{let br=0;if(!l&&t>=750){br=t;t+=LUNCH;l=1}const s=t,p=r.p.map(x=>{const a=t;t+=r.m+GAP;return{...x,t:a,e:a+r.m}});t+=5;return{...r,s,e:t-5,p,br}})};
const clashes=(A,B)=>{const a=plan(A).flatMap(r=>r.p.map(x=>({...x,c:r.c}))),o=[];plan(B).forEach(r=>r.p.forEach(x=>a.filter(y=>y.id===x.id).forEach(y=>{if(x.t<y.e+WALK&&y.t<x.e+WALK)o.push({id:x.id,n:x.n,a:y,b:{...x,c:r.c}})})));return o};
/* try every order of the second hall, keep the one with no clash that moves the fewest classes */
const solve=(A,B)=>{let best=null;const go=(d,r)=>{if(!r.length){const k=clashes(A,d).length*100+d.reduce((n,x,i)=>n+Math.abs(i-B.indexOf(x)),0);if(!best||k<best[0])best=[k,d];return}r.forEach((x,i)=>go([...d,x],[...r.slice(0,i),...r.slice(i+1)]))};go([],B);return best[1]};
const T=m=>{m=Math.round(m);return String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0')};
/* what really happens in the demo: most people need a little longer */
const real=i=>[1,0,2,1,0,1,3,0,1,1][i%10];
const run=(rows,done)=>{const q=plan(rows).flatMap(r=>r.p.map(x=>({...x,c:r.c}))),n=Math.min(done,q.length);let late=0;for(let i=0;i<n;i++){late=Math.max(0,late+real(i));if(i+1<q.length&&q[i+1].t-q[i].e>GAP)late=Math.max(0,late-(q[i+1].t-q[i].e-GAP))}return{q,late,now:n<q.length?q[n]:null,at:n<q.length?q[n].t+late:q[q.length-1].e+late}};
const band=m=>m>=95?'Distinction':m>=85?'Honours':m>=75?'Merit':m>=65?'Performer':'';
const code=n=>{const L='ACDEFHJKLMNPRTUVWXY3479';let o='';n=(n*7919+72211)%L.length**4;for(let i=0;i<4;i++){o+=L[n%L.length];n=Math.floor(n/L.length)}return o};
const csv=r=>'\uFEFF'+r.map(x=>x.map(c=>{c=String(c??'');if(/^[=+\-@\t]/.test(c))c="'"+c;return'"'+c.replace(/"/g,'""')+'"'}).join(',')).join('\r\n');
/* last year's pupils of the made-up teacher, with the year they were in then */
const PUP=[['Kitty Marsh',4,'pno',2,'P13'],['Leo Hughes',6,'pno',4,'P11'],['Hana Iqbal',7,'pno',5,'P11'],['Sam Castle',10,'pno',7,'P9'],['Orla Ellis',3,'pno',1,'P14']].map((a,i)=>({k:'u'+i,n:a[0],was:a[1],y:a[1]+1,ins:a[2],g:a[3],l:a[4]}));
g.BF={A,SEC,INS,C,cls,find,ACC,ACCS,NEED,yr,gbp,DAY,same,fee,sum,check,HALL,SEED,plan,clashes,solve,run,T,band,code,csv,PUP,START};if(typeof module!=='undefined')module.exports=g.BF})(typeof window!=='undefined'?window:globalThis);
