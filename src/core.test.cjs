require('../public/core.js');const L=GL,a=require('assert');
a(L.open('2027-04-03')&&L.open('2027-05-31')&&!L.open('2027-05-25')&&!L.open('2027-11-06')&&L.open('2027-10-31')&&!L.open('2027-03-28'));
a.equal(L.kg(16,0),102);a.equal(L.fit(78,176).call.length,0);a.equal(L.fit(102,190).call.length,2);a.equal(L.fit(500,176).er.length,1);
a.equal(L.cost(2,30),33.5);a.equal(L.gbp(33.5),'£33.50');a.equal(L.cost(2,0,1),16);
let r=L.callOff('2027-05-22',L.B);a.deepEqual(r.mv.map(x=>x.n),['Gethin','Priti']);a.deepEqual(r.ph.map(x=>x.n),['Tom']);a.equal(L.B[0].d,'2027-05-22');a.equal(L.free('2027-05-23',L.B),0);
L.B.forEach(b=>{a(L.open(b.d)&&L.open(b.d2)&&L.CODE.test(b.v),b.n)});a.equal(L.year('2027-05-20'),'2028-05-20');a.equal(L.left('2027-06-12',L.T),23);console.log('core ok')
