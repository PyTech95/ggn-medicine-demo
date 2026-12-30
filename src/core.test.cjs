require('../public/core.js');const L=DK,a=require('assert');
a.equal(new Set([...Array(2500).keys()].map(L.walk)).size,2500);a.equal(L.TUBE.length,40);a(L.TUBE.every(L.ok));a.equal(L.cost(6),5);a.equal(L.cost(7),6);a.equal(L.cost(120),100);a.equal(new Date(L.RACE).getUTCDay(),1);
const c=L.count(L.base).slice(1);a.equal(c.reduce((x,y)=>x+y,0),3214);a.equal(Math.min(...c),1);a.equal(Math.max(...c),2);
const g=L.give(120,L.base);a.equal(new Set(g).size,120);g.forEach(d=>a.equal(c[d-1],1));const h=L.give(6,L.base,[],29);a.equal(h[0],29);a.equal(new Set(h).size,6);
const small=[{d:[...Array(2498).keys()].map(x=>x+1)}];a.deepEqual(L.give(3,small).slice(0,2).sort(),[2499,2500]);a.equal(L.give(6,L.base,g).filter(d=>g.includes(d)).length,0);
const Q=L.calls(L.TUBE,L.base);a(Q.length>40);const s={};let q=L.next(Q,s);a.equal(q.place,1);s[q.k]={t:1};a.notEqual(L.next(Q,s).k,q.k);Q.forEach(x=>s[x.k]={t:3});a.equal(L.next(Q,s),null);a(L.PRIZES.reduce((x,p)=>x+p[1],0)>=Q.length);console.log('core ok',L.base.length,Q.length,L.TUBE.slice(36))
