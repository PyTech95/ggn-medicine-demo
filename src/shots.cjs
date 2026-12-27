const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),B='http://localhost:8140/',O='/tmp/f/pdf/';
const c=await b.newContext({viewport:{width:390,height:760},deviceScaleFactor:2.5}),p=await c.newPage();p.setDefaultTimeout(6000);const s=(n,sel)=>p.evaluate(e=>scrollTo(0,document.querySelector(e).getBoundingClientRect().top+scrollY-14),sel).then(()=>p.waitForTimeout(150)).then(()=>p.screenshot({path:O+n+'.jpg',type:'jpeg',quality:86}));
await p.goto(B);await p.evaluate(()=>LS.set('now','2026-12-28T10:05'));await p.reload();await p.fill('#q','boilr is off');await s('m1','.hs');
await p.goto(B+'repair.html?p=heat');await p.check('[value=n]');await s('m2','#q2');await p.check('[value=y]');await p.click('#ex');await p.click('.btn.big');await p.waitForURL(/my/);
await p.goto(B+'?lang=cy');await p.waitForTimeout(300);await s('m3','#main');await p.evaluate(()=>LS.set('lang','en'));
await p.evaluate(()=>{const r=MINE()[0];keepR({...r,s:'book',day:r.days[0],half:'am'})}).catch(e=>console.log(e.message));await p.goto(B+'my.html');await s('m4','#top');
const d=await(await b.newContext({viewport:{width:1240,height:940},deviceScaleFactor:2})).newPage();await d.goto(B+'staff.html?as=M#pages/damp');await d.fill('#b0','Ring us today. We come and look.');await d.screenshot({path:O+'desk.jpg',type:'jpeg',quality:86});await b.close()})()
