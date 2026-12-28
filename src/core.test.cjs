const O=require('../public/core.js'),A=require('assert');
let s={x:12,v:0},t=0,mx=0;while(s.x<148&&t<200){s=O.step(s,.7,0,.02);t+=.02;mx=Math.max(mx,s.v)}console.log('to 148 m',t.toFixed(0)+'s','top',O.mph(mx).toFixed(1));A(t<60&&O.mph(mx)>6&&O.mph(mx)<10);const x0=s.x;while(s.v>0)s=O.step(s,0,.6,.02);console.log('stops in',(s.x-x0).toFixed(1));A(s.x-x0<14);
let c={x:12,v:0};for(let i=0;i<9000;i++)c=O.step(c,1,0,.02);A.equal(c.x,O.LEN);A.equal(c.v,0);let q=O.step({x:20,v:0},0,0,1);A.equal(q.v,0);
for(const v of O.SEED){A(O.offers(v.d).includes(v.e),v.c+' '+v.d+' '+O.steam(v.d));A(!v.i||!O.AWAY[v.i].includes(v.d),v.c)}
A.deepEqual(O.offers('2027-05-12'),[]);A(O.runs('2027-05-31'));console.log(O.days(O.NOW,10).map(d=>O.ds(d)+(O.steam(d)?'S':'D')).join(' '),O.crewFree('2027-05-15','pm',O.SEED,O.AWAY));
