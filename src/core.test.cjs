require('../public/core.js');const L=LW,a=require('assert');
a(L.open('2027-04-02')&&!L.open('2027-04-01')&&L.open('2027-05-05')&&!L.open('2027-05-04')&&!L.open('2027-05-29')&&L.open('2027-10-30')&&!L.open('2027-11-05'));
a.deepEqual(L.split(58),[20,19,19]);a.deepEqual(L.days('2027-01-01',2),['2027-04-02','2027-04-03']);
let p=L.plan(58);a.equal(p.length,4);p[0].groups.forEach(x=>a.notEqual(x.up,x.down));a.equal(L.plan(58,[2,0,0,0,0])[0].s,1);a.equal(L.plan(81).length,0);a.equal(L.plan(80)[0].groups[3].up,1);
a.equal(L.plan(18,[0,0,0,1,0]).length,4);a.equal(L.fee('school',6,52),232);a.equal(L.fee('group',2,3),31);
a.equal(L.clean('Oma’s <kitchen>  1998 and much more of it'),"OMA'S KITCHEN 1998 AND M");a.equal(L.clean('x'.repeat(40)).length,24);a.equal(L.doubt(['ADA','MARRIED 19977','','']).length,1);a.equal(L.doubt(['A','','B','']).length,1);a.equal(L.doubt(['THE CARVER FAMILY','','','']).length,0);a.equal(L.doubt(['A','B','','2027']).length,1);
a.equal(L.mill(3).sail,0);a.equal(L.mill(15).stone,L.mill(15).sail*6);a.equal(L.mill(35).sail,0);console.log('core ok')
