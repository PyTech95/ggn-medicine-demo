require('../public/core.js');const L=OP,a=require('assert');
a.equal(L.ALL,1492);a.equal(L.SUM,2520+11340+49500+11600+5600);a.equal(new Set([...Array(45).keys()].map(L.key)).size,32);a.equal(new Set([...Array(27).keys()].map(L.key)).size,27);a.equal(L.note(13),'C');a.equal(L.midi(0),36);a.equal(L.midi(14),60);a.equal(Math.round(L.hz(69)),440);a.equal(L.TUNE.map(x=>'CDEFGAB'[x[0]%7]).join(''),'CCBAGCDE');L.TUNE.flat().forEach(k=>a(L.byKey(k)>=0));
L.AD.forEach(x=>a.equal(L.size(x.f),x.z,x.i));a.equal(new Set(L.AD.map(x=>x.f)).size,L.AD.length);
a.equal(L.match(L.BK[0],L.AD).s,'sure');const m=L.match(L.BK[1],L.AD);a.equal(m.s,'pick');a.equal(m.L.length,2);a.equal(L.match(L.BK[2],L.AD).s,'other');a.equal(L.match({a:70,x:'PIPE 407'},L.AD).s,'sum');
const t=L.tally(L.AD);a.equal(t.n,15);a.equal(t.sum,75+90+70+100+100+35);a.equal(t.aid,(75+70+35)*.25);console.log('core ok')
