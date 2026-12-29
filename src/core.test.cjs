const O=require('../public/core.js'),A=require('assert'),top=(q,c,m)=>O.find(q,c,m)[0]?.p.id;
for(const[q,e]of[['my boyfriend is in jail','kap'],['daycare','childcare'],['adiction','residential'],['I was adopted, who is my birth mother?','roots'],['custody','visitation'],['pregnant and scared','options'],['pregnent','options'],['adopt a teenager','older'],['therapy by video','outpatient'],['doctor checkup baby','dulce']])A.equal(top(q),e,q+' -> '+top(q));
A.equal(O.find('zebra').length,0);A.equal(O.find('bail').length,0);A.equal(top('bail','',{kap:'bail'}),'kap');A.equal(O.find('the of').length,0);A(!O.reach(O.by('childcare'),'Rutland'));A(O.reach(O.by('ongoing'),'Rutland'));
A(O.near('adoption','adopton'));A(!O.near('jail','bail'));
for(const p of O.P){const g=O.grade(p.x);if(g>8)console.log('grade',g,p.id)}console.log('core ok',O.P.map(p=>O.grade(p.x)).join(','),O.LOG.map(l=>l[0]+':'+(top(l[0])||'-')).join(' | '))
