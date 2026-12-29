require('../public/core.js');const L=RR,a=require('assert');
a.equal(L.wd('2027-03-28'),0);a.equal(L.wd('2027-05-31'),1);L.THU.forEach(d=>a.equal(L.wd(d),4));Object.keys(L.EV).forEach(d=>a([2,6].includes(L.wd(d)),d));
a.equal(L.next(L.T),'2027-03-26');a.equal(L.next('2027-03-30'),'2027-04-04');a.equal(L.next('2027-04-04',['2027-04-04']),'2027-04-11');a.equal(L.next('2027-11-01'),null);a.equal(L.run('2027-07-29').at,'1 pm');a.equal(L.run('2027-04-05'),null);
const q=d=>L.state(d,L.RQ).s;a.equal(q('2027-04-24'),'ask');a.equal(q('2027-06-12'),'ev');a.equal(q('2027-07-17'),'ev');a.equal(q('2027-04-13'),'soon');a.equal(q('2027-04-17'),'free');a.equal(q('2027-05-04'),'free');a.equal(q('2027-05-05'),'no');
a.equal(L.adults(8),2);a.equal(L.adults(9),3);a.equal(L.adults(20),5);a.equal(L.money(1),175);a.equal(L.slot(840),'2 pm to 4 pm');a.equal(L.slot(870),'2.30 pm to 4.30 pm');a.equal(L.slot(900),'3 pm to 4.30 pm');a.equal(L.free('2027-04-24',L.RQ),'2027-05-01');
console.log('core ok')
