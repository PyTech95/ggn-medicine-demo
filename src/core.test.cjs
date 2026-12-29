const O=require('../public/core.js'),A=require('assert');A.equal(O.dl('2027-01-13'),'Wednesday, January 13');A.equal(O.dl('2027-01-13',1),'miércoles, 13 de enero');A.equal(O.tm('16:00'),'4:00 PM');A.equal(O.tm('08:00'),'8:00 AM');A.equal(O.dif(O.NOW,O.BY),5);
A.equal(O.dues('bus',0,0,1),150);A.equal(O.dues('bus',0,0,0),200);A.equal(O.dues('cor',0,1,0),4500);A.equal(O.dues('per',1,1,0),null);A.equal(O.dues('gov',1,1,1),1400);
A.deepEqual(O.elig({anc:'y',liv:'y',hs:'y',gpa:'y',enr:'y'}),{no:[],op:0,ok:true});A.deepEqual(O.elig({gpa:'n'}).no,['gpa']);A.equal(O.elig({}).op,5);
A.deepEqual(O.TEXTS.map(O.state),['ok','oldEs','none','ok','ok','ok']);A(O.EV.every((e,i)=>!i||e.d>=O.EV[i-1].d));A.equal(new Set(O.APPS.map(x=>x.n)).size,64);
console.log('core ok',O.APPS.filter(x=>!x.m.length).length,'of 64 complete')
