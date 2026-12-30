require('../public/core.js');const M=globalThis.MB,a=require('assert'),m=M.mk;
a.equal(M.day(m(6,12)),'Saturday 12 June');a.equal(M.pd('2027-06-12'),m(6,12));a.equal(M.pd('2027-02-30'),null);a.equal(M.pd(''),null);a.equal(M.iso(m(12,31)),'2027-12-31');
const j=r=>r.join('');let R=M.rows('h');a.equal(R.length,13);a.deepEqual(R.slice(0,4).map(j),['123456','214365','241635','426153']);R=M.rows('b');a.equal(R.length,61);a.equal(new Set(R.map(j)).size,60);a.equal(j(R[12]),'135264');R.forEach(r=>a.equal([...r].sort().join(''),'123456'));
const q=(o)=>({s:m(6,12),n:1,w:'Salisbury',k:'p',...o}),L=M.BOOK;
let f=M.fit(q(),L);a.equal(f[0].b,'t');a.equal(f[0].f.w,'Andover');a.equal(f[0].sum,325);a.equal(f.find(x=>x.b==='l').no,'z');console.log(f.map(x=>[x.b,x.m,x.f.w,x.sum,x.no]));
f=M.fit(q({w:'Alresford'}),L);a.equal(f[0].f.w,'Winchester');
f=M.fit({s:m(5,5),n:2,w:'Northampton',k:'s',in:1},L);a.equal(f[0].b,'c');a.equal(f[1].no,'in');console.log(f[0].R,f[0].sum,f[0].home);
a.equal(M.free({s:m(6,26),n:1,w:'Swindon',k:'w'},L).length,0);const O=M.other({s:m(6,26),n:1,w:'Swindon',k:'w'},L);a.equal(O.length,3);console.log(O.map(x=>[M.sd(x.s),x.b,x.m]));
a.equal(M.rate({k:'s',s:m(7,30),n:1}),'s');a.equal(M.rate({k:'s',s:m(7,30),n:2}),'p');a.equal(M.quote({s:m(8,2),n:3,w:'Winchester',k:'w',r:1},'t',[]).sum,425+200+450);
let x=M.quote({s:m(8,2),n:1,w:'York',k:'p'},'t',[]);const mi=M.miles('Winchester','York');a.equal(x.sum,Math.round((325+(mi-50)*.65)*100)/100);a.equal(M.quote({s:m(8,2),n:1,w:'York',k:'p'},'t',[],1).sum,Math.round((325+(mi-50)*1.3)*100)/100);console.log('Winchester York',mi,'London Oxford',M.miles('London','Oxford'),'Bristol Exeter',M.miles('Bristol','Exeter'));
const c=(d)=>M.cancel({...q(),b:'t'},m(6,12)-d);a.deepEqual([85,84,57,56,29,28,0].map(d=>c(d).p),[0,33,33,66,66,100,100]);a.equal(c(60).fee,107.25);a.equal(c(10).fee,325);
for(const b of L){a.ok(!M.busy(b.b,b,L),b.id+' clash');a.ok(M.TOWN[b.w]);if(b.dr){const v=M.tow(b,L).find(v=>v.id===b.dr);a.equal(v.no,'',b.id+' '+v.n+' '+v.no)}}for(const z of M.ASK)a.ok(M.TOWN[z.w]);
a.equal(M.town(' salisbury '),'Salisbury');a.equal(M.town('Atlantis'),null);console.log(M.tow(L[8],L).map(v=>v.n+' '+v.m+' '+v.no));console.log('core ok')
