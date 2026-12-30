require('/home/user/dk/public/core.js');const a=require('assert'),D=globalThis.DK,A=D.SEED();
a.equal(new Set(A.map(s=>s.id)).size,A.length);a.equal(D.next(A),'S-1057');for(const d of D.DK)a.ok(D.live(A).some(s=>s.d===d)||d==='bag',d);
for(const s of A.filter(s=>s.st==='live'))a.deepEqual(D.numCheck({...s,h:s.h}),[],s.id+JSON.stringify(D.numCheck(s)));
const s=A.find(s=>s.id==='S-1054'),t={...s,u:s.ai.u,e:s.ai.e,ue:s.ai.ue,be:s.ai.be};const c=D.numCheck(t);a.equal(c.length,1);a.equal(c[0].n,'23');a.equal(c[0].k,'ue');for(const h of s.ai.h)a.equal(D.numCheck({...s,h}).length,0,h);const r=A.find(s=>s.id==='S-1055');a.equal(D.numCheck({...r,u:r.ai.u,ue:r.ai.ue,be:r.ai.be}).length,0);
a.deepEqual(D.nums('१२ और 1,500 तथा 4.5'),['12','1500','4.5']);
for(const s of A)for(const c of D.CK)a.ok(D.post(s,c).length<=D.CH[c][2],s.id+c+D.post(s,c).length);
a.ok(D.clash(D.ADS,'top',1,1));a.ok(!D.clash(D.ADS,'top',2,1));a.ok(D.clash(D.ADS,'art',0,2));a.ok(!D.clash(D.ADS,'art',0,1));a.equal(D.day(D.TODAY),'4 जनवरी 2027');a.equal(D.wd(D.TODAY),'सोमवार');console.log('core ok',A.length)
