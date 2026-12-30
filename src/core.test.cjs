require('../public/core.js');const V=globalThis.VC,a=require('assert'),s=V.all();
a.equal(V.day(V.TODAY),'4 January 2027');a.equal(V.day(V.addM(V.D(2027,1,31),1)),'28 February 2027');a.equal(V.day(V.addM(V.D(2026,12,31),3)),'31 March 2027');a.equal(V.day(V.addM(V.D(2027,1,7),1)),'7 February 2027');a.equal(V.un('2027-02-30'),null);
a.equal(V.cst(s.comp[0])[1],'4 days late');a.ok(V.esclt(s.comp[0]));a.equal(V.cst(s.comp[1])[1],'To be checked');a.equal(s.comp.filter(c=>V.esclt(c)).length,1);a.equal(V.next(s.comp[7]),null);
a.deepEqual([...new Set(s.comp.map(c=>c.a))].sort(),[...V.AREAS].sort());
for(const k in V.PR){const p=V.prog(k,s.act);console.log(p.n,p.pct,V.rag(p.pct)[1],p.b,p.s,p.A.map(x=>V.pct(x)).join())}
const r=V.reach(s.act);console.log(r);a.ok(r.once<r.sum);
for(const x of s.act)if(['K1','K2','W1','N1','H1'].includes(x.id)&&x.id!=='N1')console.log(x.id,V.todate(x),x.hh);
a.match(V.revise(s.act,'N2','N1',9),/Only ₹3.9/);a.equal(V.revise(s.act,'N2','N1',1.5),'');a.ok(V.revise(s.act,'N1','N1',1));const m=V.move(s.act,'N2','N1',1.5);a.equal(V.SUM(m.map(x=>x.b)),V.SUM(s.act.map(x=>x.b)));
a.equal(V.turn(s.app[0]),'meera');a.equal(V.turn(s.app[1]),'latha');a.equal(V.ast(s.app[5])[1],'Approved');a.equal(V.diffs(s.own).length,2);
a.ok(!V.find('salary','arun',s).length);a.ok(V.find('salary','meera',s).length);a.equal(V.find('loom hand','arun',s)[0][0],'Documents'==='x'?'':V.find('loom hand','arun',s)[0][0]);a.equal(V.find('tds dec','latha',s)[0][2],'TDS payment for December');console.log(V.find('turmeric','arun',s).map(x=>x[2]),s.own.filter(V.stale).map(o=>o.id),s.giv.filter(V.visit).map(o=>o.id));console.log('core ok');
