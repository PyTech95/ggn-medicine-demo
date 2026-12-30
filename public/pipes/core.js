/* The appeal in numbers. Pipes and gifts: form "St Mary's Pipe Dream" of St Mary's, Thatcham, read 30 December 2026. */
(g=>{'use strict';
const T='2027-02-03',say=(s,o={day:'numeric',month:'long',year:'numeric'})=>new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',...o}).format(new Date(s+'T12:00:00Z'));
const SZ={s16:{n:'16 ft',c:116,p:100,w:'The longest. You feel them in the floor'},s8:{n:'8 ft',c:660,p:75,w:'The voice of the organ, as high as people sing'},s4:{n:'4 ft',c:324,p:35,w:'One octave higher, clear and bright'},s2:{n:'2 ft',c:168,p:15,w:'Small and silvery'},mix:{n:'Mixtures',c:224,p:25,w:'The sparkle on top'}};
const ALL=Object.values(SZ).reduce((a,z)=>a+z.c,0),SUM=Object.values(SZ).reduce((a,z)=>a+z.c*z.p,0),NEED=120000,HAVE=65000;
const NOTE='CDEFGAB',NF=27,N=45;
/* the drawing has 27 painted pipes and 18 small ones */
const key=i=>{if(i<NF){const k=i-13;return k===0?0:k>0?2*k-1:-2*k}const s=(i-NF)%9-4,r=(i-NF)/9|0;return 21+(s===0?0:s>0?2*s-1:-2*s)+r*2},midi=k=>36+12*(k/7|0)+[0,2,4,5,7,9,11][k%7],hz=m=>440*2**((m-69)/12),note=i=>NOTE[key(i)%7],size=i=>{if(i>=NF)return'mix';const k=Math.abs(i-13);return k<3?'s16':k<7?'s8':k<11?'s4':'s2'},byKey=k=>[...Array(N).keys()].find(i=>key(i)===k);
/* first line of the Old Hundredth, 16th century: tune, middle, bass, as white keys above C2 */
const TUNE=[[14,9,7],[14,9,7],[13,8,4],[12,7,5],[11,9,7],[14,9,5],[15,11,4],[16,11,7]];
const WHY={mem:'In memory of',cel:'To celebrate',fun:'Just for fun'};
/* examples: all names, texts and gifts are made up */
const AD=[{i:'a1',r:401,n:'Joan Harris',z:'s8',q:1,w:'mem',t:'my husband Peter, who sang bass',s:'ok',ga:1,pub:1,f:16},{i:'a2',r:402,n:'The Year 6 class',z:'s2',q:6,w:'fun',t:'',s:'ok',ga:0,pub:1,f:1},{i:'a3',r:403,n:'Kofi and Ama',z:'s4',q:2,w:'cel',t:'our wedding in this church',s:'ok',ga:1,pub:1,f:5},{i:'a4',r:404,n:'A friend',z:'s16',q:1,w:'fun',t:'',s:'ok',ga:0,pub:0,f:13},{i:'a5',r:405,n:'The bell ringers',z:'mix',q:4,w:'cel',t:'a hundred years of ringing beside the organ',s:'ok',ga:0,pub:1,f:31},{i:'a6',r:406,n:'Maureen',z:'s4',q:1,w:'mem',t:'Mum, who loved Christmas here',s:'ok',ga:1,pub:1,f:22},{i:'a7',r:407,n:'Tom Baker',z:'s8',q:1,w:'cel',t:'Ella, christened in May',s:'wait',ga:1,pub:1,f:9,how:'bank'},{i:'a8',r:408,n:'Sheila Price',z:'s4',q:1,w:'mem',t:'Arthur, organist for thirty years',s:'wait',ga:1,pub:1,f:20,how:'bank'},{i:'a9',r:409,n:'Dev Patel',z:'s4',q:1,w:'fun',t:'',s:'wait',ga:0,pub:1,f:4,how:'bank'}];
const BK=[{i:'b1',d:'2027-02-01',a:75,x:'PIPE 407'},{i:'b2',d:'2027-02-02',a:35,x:'ADOPT A PIPE'},{i:'b3',d:'2027-02-02',a:50,x:'ORGAN FUND'}];
const gift=a=>SZ[a.z].p*a.q,aid=a=>a.ga?gift(a)*.25:0,ref=a=>'PIPE '+a.r;
/* one line of the bank statement: sure, choose, or no pipe at all */
const match=(b,L)=>{const w=L.filter(a=>a.s==='wait'&&a.how!=='cash'),m=/PIPE\s*(\d{3,4})/.exec(b.x),h=m&&w.find(a=>a.r===+m[1]);if(h)return{s:gift(h)===b.a?'sure':'sum',L:[h]};if(!/PIPE/.test(b.x))return{s:'other',L:[]};const c=w.filter(a=>gift(a)===b.a);return{s:c.length?'pick':'none',L:c}};
const tally=L=>{const p=L.filter(a=>a.s==='ok'),by={};for(const z in SZ)by[z]=p.filter(a=>a.z===z).reduce((s,a)=>s+a.q,0);return{by,n:Object.values(by).reduce((a,b)=>a+b,0),sum:p.reduce((s,a)=>s+gift(a),0),aid:p.reduce((s,a)=>s+aid(a),0)}};
const line=a=>a.t?`${WHY[a.w]} ${a.t}`:a.w==='fun'?'Just for fun':WHY[a.w]+' somebody dear';
g.OP={T,say,SZ,ALL,SUM,NEED,HAVE,NF,N,key,midi,hz,note,size,byKey,TUNE,WHY,AD,BK,gift,aid,ref,match,tally,line};
})(typeof window==='undefined'?globalThis:window);
