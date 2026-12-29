require('../public/core.js');const L=SF,a=require('assert');
const G=L.group(L.TRY);a.deepEqual(G.map(x=>[x.t,x.f.length]),[['travel policy',5],['annual report 2025',2],['annual report 2024',1],['grant agreement template',1]]);a.equal(G[0].hint,'Travel_policy_v3.docx');
a.equal(L.base('Budget_2027-03-12_v2.xlsx'),'budget');a.equal(L.base('Report 12-03-26 FINAL final.docx'),'report');a.equal(L.base('final.docx'),'final.docx');a.equal(L.base('Politique de voyage v2.docx'),'politique de voyage');a.equal(L.vno('x v2.1.doc'),2.1);a.equal(L.vno('review 3.doc'),null);
a.equal(L.group(['a v1.doc','a v1 (1).doc'])[0].hint,null);
a.equal(L.find('travel policy',L.DOCS,'staff')[0].i,'d1');a.equal(L.find('holiday',L.DOCS,'staff')[0].i,'d2');a.equal(L.find('per diem',L.DOCS,'staff')[0].i,'d1');a.equal(L.find('salary',L.DOCS,'staff').length,0);a.equal(L.find('salary',L.DOCS,'lead')[0].i,'d8');a.equal(L.find('budget',L.DOCS,'owner').length,1);a.equal(L.find('zebra',L.DOCS,'lead').length,0);
for(const d of[{},{h1:'0'},{h1:'2',h2:'1',h3:'arch'},{h1:'arch',h2:'arch',h3:'0'}])a(L.tally(d).ok,JSON.stringify(d));const t=L.tally({h1:'0',h2:'1',h3:'arch'});a.deepEqual([t.moved,t.copy,t.arch,t.wait],[905,272,63,0]);
a.equal(L.left('2027-06-10'),-4);L.TEAMS.forEach(t=>t.doc.forEach(i=>a(L.DOCS.some(d=>d.i===i))));console.log('core ok')
