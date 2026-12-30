require('../public/core.js');const M=globalThis.DS,a=require('assert'),s=()=>({loan:[...M.LOAN],req:[...M.REQ],app:[...M.APP],fix:[]});
a.equal(M.day(M.TODAY),'Saturday, January 16');a.equal(M.md(M.addM(M.mk(2027,1,31),1)),'February 28');
const x=s(),p=M.plan(x);for(const r of x.req)console.log(r.n,r.k,p[r.id],p[r.id].d&&M.day(p[r.id].d));
for(const k of M.KK)console.log(k,M.home(x,k),M.left(x,k),M.day(M.ask(x,k,M.mk(2020,1,1)).d));
for(const l of x.loan)console.log(l.n,l.k,M.mdy(l.due),M.late(l),M.more(x,l));
a.equal(M.home(x,'d8'),2);a.equal(M.day(p[22].d),'Wednesday, January 20');a.equal(M.day(p[21].d),'Wednesday, February 3');a.equal(M.mdy(p[23].wait),'March 19, 2027');a.equal(M.more(x,x.loan[4])[0],1);a.equal(M.more(x,x.loan[3])[0],0);
/* nobody is promised a telescope that is not there: count overlaps */
let sd=3;const R=n=>{sd=sd*16807%2147483647;return sd%n};for(let t=0;t<400;t++){const q=s();q.req=[];for(let i=0;i<8;i++)q.req.push({id:100+i,n:'x',k:M.KK[R(9)],j:M.TODAY-R(500)});const P=M.plan(q);for(const k of M.KK)for(let d=M.TODAY+1;d<M.TODAY+400;d+=3){const b=q.loan.filter(l=>l.k===k&&(M.late(l)||l.due>=d)).length+q.app.filter(z=>z.k===k&&M.addM(z.d,1)>=d).length+q.req.filter(r=>r.k===k&&P[r.id].d!==null&&P[r.id].d<=d&&M.addM(P[r.id].d,1)>=d).length;a.ok(b<=M.KIT[k][1],k+d)}for(const r of q.req)if(P[r.id].d!==null){a.ok(P[r.id].d>=M.elig(r.j,r.k));a.ok([3,6].includes(M.D(P[r.id].d).getUTCDay()))}}console.log('core ok')
