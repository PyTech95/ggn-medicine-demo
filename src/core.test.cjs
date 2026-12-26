const C=require('../public/core.js'),A=require('assert');const D=C.rows();const near=(a,b,e=1e-6)=>A(Math.abs(a-b)<e,a+' '+b);
const d={x:{1:{v:{el:1000,co:2,dg:100}}}};const g=C.ghg(d,'x',[1]);near(g.s2,.675);near(g.s1,3.768+.268);near(C.energy(d,'x',[1]),3.6+39.2+3.612,.001);
near(C.target(100,5),79);near(C.farm({n:45,d:12,p:150,y:180}).t,(342+32.16+101.25)/180);
const q=C.Q.textile;const all={};q.forEach(s=>s[2].forEach(x=>all[x[0]]=0));const ck={};Object.keys(all).forEach(k=>ck[k]='ok');near(C.score(q,all,ck).v,100);near(C.score(q,all,{}).v,0);near(q.reduce((a,s)=>a+s[1],0),100);near(C.Q.food.reduce((a,s)=>a+s[1],0),100);
A(C.checks(D,'f2').some(x=>x.q==='wt'&&x.t==='high'));A.equal(C.checks(D,'f2').length,1);A.equal(C.checks(D,'f5').filter(x=>x.t==='miss').length,2);
A(/wrong unit/.test(C.flag(D,'f2',C.NOW,'el',140000000)));A(/times the usual/.test(C.flag(D,'f2',C.NOW,'el',300000)));A.equal(C.flag(D,'f2',C.NOW,'el',138000),'');
const y=C.ghg(D,'f2',C.FY(2025)),p=C.pcf(D,{n:45,d:12,p:150,y:180},{w:180,re:0});console.log('dye works FY25-26',y.s1.toFixed(0),y.s2.toFixed(0),'s3',C.s3(C.S3).toFixed(0),'tshirt',p.t.toFixed(2),p.st.map(s=>s[0]+' '+s[1].toFixed(3)).join(', '));A(C.pcf(D,{n:45,d:12,p:150,y:180},{w:180,re:50}).t<p.t);console.log('core ok');
