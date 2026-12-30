require('../public/core.js');const M=globalThis.AR,a=require('assert');
const Q={'my trash was not picked up':'trash','garbge':'trash','can i build a shed':'shed','plowing':'snow','birthday party in the park':'park','swimming pool hours':'rec','dog license':'pets','lights are out power':'power','pay water bill':'bills','speeding ticket':'ticket','neighbor has tall weeds':'report','i bought a house':'move','next council meeting':'hall','start a business':'work','snow removal':'snow','pothole':'report','permit for a deck':'shed'};
for(const q in Q)a.equal(M.find(q)[0],Q[q],q);for(const q of['fireworks','christmas','','the of a'])a.equal(M.find(q).length,0,q);
for(let t=0;t<365;t++)for(let w=1;w<6;w++){const r=M.trash(w,t);a.ok(r.d>=t&&r.d<t+9&&M.wd(r.d)===(r.h?w+1:w))}
a.deepEqual(M.meet(4).map(M.md),['January 7','January 21','February 4','February 18']);a.equal(M.due(M.TODAY,3),M.TODAY+5);
a.ok(M.shed(10,21).permit&&!M.shed(10,20).permit&&M.shed(11,11).back);a.equal(M.fee(2,1),17);a.equal(M.md(M.pav(M.mk(2027,6,12)).dep),'May 13');
a.equal(M.md2('## A\n- x\n- <b>\n\n1. y\nz'),'<h2>A</h2><ul><li>x</li><li>&lt;b&gt;</li></ul><ol><li>y</li></ol><p>z</p>');
const d=M.diff('a b c','a x c');a.equal(d.filter(x=>x[0]!=='+').map(x=>x[1]).join(''),'a b c');a.equal(d.filter(x=>x[0]!=='-').map(x=>x[1]).join(''),'a x c');
for(const k of M.AK){const s=M.SV[k],i=M.check(s.sum+'\n'+s.body).map(x=>x.t),g=M.grade(s.sum+'\n'+s.body);if(i.length||g>9)console.log(k,g,i);for(const r of s.rel)a.ok(M.SV[r]&&r!==k)}
const r=M.DRAFTS.rec.body;console.log(M.grade(r),M.check(r).map(x=>x.t),M.check(M.easy(r)).map(x=>x.t));console.log(M.easy(r).slice(-190));console.log('core ok')
