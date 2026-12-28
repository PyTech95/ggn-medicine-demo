const O=require('/tmp/mo-core.cjs'),A=require('assert');
A.equal(O.at('2027-02-24',1170).toISOString(),'2027-02-25T00:30:00.000Z');A.equal(O.at('2027-03-17',1170).toISOString(),'2027-03-17T23:30:00.000Z');A.equal(O.hm(1170),'7:30 PM');A.equal(O.hm(1455),'12:15 AM');
for(const d of O.weds){const n=O.night(d);console.log(O.sh(d),O.isG(d)?'G':' ','set',O.hm(n.set),'dark',O.hm(n.dark),'moon',(n.k*100).toFixed(0)+(n.moon?' up':' -'),n.T.map(x=>x.id+Math.round(x.alt)).join(' '));A(n.dark>n.set+40&&n.dark<n.set+110)}
console.log(O.plan('2027-03-03').map(x=>O.hm(x.t)+' '+x.id+' '+Math.round(x.alt)+O.dir(x.az)).join(' | '),O.jm('2027-02-24',1230));
A(O.jm('2027-02-24',1230).every(m=>Math.abs(m.x)<27));for(const v of O.SEED){A(O.weds.includes(v.d));A(v.k==='f'||O.isG(v.d),v.c);A(!v.i||O.free(v.d,O.AWAY).includes(v.i),v.c)}
A.equal(O.room('2027-03-03','g',O.SEED),0);A.equal(O.room('2027-04-07','g',O.SEED),40);A.equal(O.room('2027-03-10','f',O.SEED),13);A.equal(O.room('2027-05-19','f',O.SEED),0);A.equal(O.gift(4,17),54);
/* our own simple check of the star frame: the pole star stands in the north at the latitude */
const r=O.sky('2027-03-03',1230).rot,v=[Math.cos(89.26*Math.PI/180)*Math.cos(37.95*Math.PI/180),Math.cos(89.26*Math.PI/180)*Math.sin(37.95*Math.PI/180),Math.sin(89.26*Math.PI/180)],h=[0,1,2].map(i=>r[0][i]*v[0]+r[1][i]*v[1]+r[2][i]*v[2]);A(Math.abs(Math.asin(h[2])*180/Math.PI-42)<1&&h[0]>.7,h);console.log('core ok',h)
