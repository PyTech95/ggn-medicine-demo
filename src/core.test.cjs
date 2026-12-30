require('../public/core.js');const M=globalThis.ME,a=require('assert'),X=M.NIGHT,s=i=>M.state(X[i]);
a.equal(M.day(M.TODAY),'Wednesday, January 13');X.forEach(x=>a.ok([3,4,5,6].includes(M.wd(x.n))));a.equal(M.hrs(X[3].n),'10 a.m. to 2 p.m.');
a.deepEqual(X.map((_,i)=>s(i).kind),['need','need','wait','need','no','need','wait','need','need','need']);
const y={...X[0],c:{...X[0].c,hut:9}};a.equal(M.state(y).kind,'yes');a.equal(M.state(y,20).kind,'no');a.equal(M.state({...y,b:7}).why,'The snow is too thin.');a.equal(M.state({...y,off:'Broken rope.'}).why,'Broken rope.');a.equal(M.state({...y,r:0}).kind,'wait');a.equal(M.state({...y,w:'rain'}).kind,'no');
for(const x of X)for(const j of M.JK)if(x.c[j]){const h=M.HELP.find(h=>h.id===x.c[j]);a.ok(h.d.includes(M.wd(x.n)),x.n+j+h.n);a.ok(!M.JOB[j][1]||h.rope,'rope '+h.n+j)}
for(const x of X){const ids=Object.values(x.c);a.equal(new Set(ids).size,ids.length)}
a.deepEqual(M.who(X[0],'hut',M.HELP,h=>h.s).map(h=>h.n),['Sam Okafor','Ellie Stroud','Ines Rourke','Cal Whitcomb','Marcus Hale','Bea Lindqvist']);a.ok(M.who(X[1],'bot',M.HELP,h=>h.s).every(h=>h.rope));
[y,...X].forEach(x=>console.log(M.head(x,M.state(x)),M.line(x,M.state(x)),'|',M.msg(x,M.state(x))));
const d=M.deal(M.KID,M.SETS);console.log(d.wait.map(k=>k.n+k.z),M.short(d.wait));a.ok(d.wait.length>1);for(const k of M.KID)if(d.R[k.id]){const i=M.SZ.indexOf(k.z),j=M.SZ.indexOf(d.R[k.id]);a.ok(j===i||j===i+1)}a.ok(Object.values(d.left.s).every(v=>v>=0));a.equal(Object.keys(d.R).length+d.wait.length,15);console.log('core ok')
