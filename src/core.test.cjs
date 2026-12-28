const O=require('../public/core.js'),A=require('assert');
for(const r in O.CAP)for(const s in O.CAP[r])for(let n=1;n<=O.CAP[r][s];n++){const p=O.plan(r,s,n),{L,W}=O.ROOM[r],T=`${r} ${s} ${n}`;
 if(s==='mats')A.equal(p.m.length,n,T);else A.equal(p.c.length+p.stand,n,T);
 for(const c of p.c)A(Math.abs(c.x)<=L/2-.2&&Math.abs(c.z)<=W/2-.2,T+' chair out '+c.x+','+c.z);
 for(const t of[...p.t,...p.m])A(Math.abs(t.x)+t.l/2<=L/2&&Math.abs(t.z)+t.w/2<=W/2,T+' table out');
 for(let i=0;i<p.c.length;i++){for(let j=0;j<i;j++)A(Math.hypot(p.c[i].x-p.c[j].x,p.c[i].z-p.c[j].z)>.42,T+` chairs touch ${i} ${j}`);for(const t of p.t)A(Math.abs(p.c[i].x-t.x)>=t.l/2+.1||Math.abs(p.c[i].z-t.z)>=t.w/2+.1,T+' chair in table')}
 for(let i=0;i<p.t.length;i++)for(let j=0;j<i;j++){const a=p.t[i],b=p.t[j];A(Math.abs(a.x-b.x)>=(a.l+b.l)/2-.001||Math.abs(a.z-b.z)>=(a.w+b.w)/2-.001,T+' tables overlap')}}
A.equal(O.reg('2027-05-12','M',0),'Pilates');A.equal(O.reg('2027-05-10','M',1),'Guildford Hard of Hearing Group');A.equal(O.reg('2027-05-17','M',1),'U3A Social Anthropology');A.equal(O.reg('2027-06-12','C',0),'SCPI');A.equal(O.reg('2027-05-08','C',0),null);
A.equal(O.back('2027-05-12','2027-06-09',50,100).sum,100);A.equal(O.back('2027-05-12','2027-06-10',50,100).sum,150);
for(const b of O.SEED)if(b.st!=='clash')A(!O.reg(b.d,b.r,b.s),'seed clash '+b.t);A(O.reg('2027-05-26','M',0));console.log('core ok',O.near('2027-05-26','M',0,O.SEED,[]));
