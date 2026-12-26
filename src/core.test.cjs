const K=require('../public/core.js');let bad=0;const ok=(c,m)=>{c||bad++;console.log(c?'ok  ':'FAIL',m)};
let seed=5;const R=()=>(seed=(seed*16807)%2147483647)/2147483647;let same=1;
for(let t=0;t<300;t++){const S=['A','B','C'].map(d=>new K.Store(d));for(let i=0;i<40;i++){const a=S[R()*3|0];if(R()<.6)a.set('sample/'+(R()*4|0),{['f'+(R()*3|0)]:R()*9|0},a.dev);else{const b=S[R()*3|0];b.merge([...a.ops.values()].sort(()=>R()-.5))}}const all=S.flatMap(s=>[...s.ops.values()]);S.forEach(s=>s.merge([...all].sort(()=>R()-.5)));const J=S.map(s=>JSON.stringify(Object.keys(s.rec).sort().map(k=>[k,Object.entries(s.rec[k]).sort()])));if(new Set(J).size>1)same=0}
ok(same,'300 random exchanges end the same');
let slip=0,n=0;for(let i=1;i<400;i++){const id=K.newId('S','A',i);if(!K.okId(id))bad++;for(let j=2;j<6;j++){const w=id.slice(0,j)+((+id[j]+1)%10)+id.slice(j+1);n++;if(!K.okId(w))slip++}}ok(slip===n,`one wrong digit is always caught (${slip}/${n})`);
/* Code 39: 9 elements a character, 3 of them wide */
const B=K.bars('SA0001-K');ok(B.length===10*10-1,'barcode length');let w=1;for(let i=0;i<B.length;i+=10)if(B.slice(i,i+9).filter(x=>x===3).length!==3)w=0;ok(w,'every barcode character has three wide bars');
const P={l:[0,0],a:[0,5],b:[5,5],c:[5,0]},km=(x,y)=>Math.hypot(P[x][0]-P[y][0],P[x][1]-P[y][1]);ok(Math.abs(K.best('l',['b','a','c'],'l',km).d-20)<1e-9,'shortest round found');process.exit(bad?1:0)
