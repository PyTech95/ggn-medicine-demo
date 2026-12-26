const {chromium}=require('/opt/node-tools/node_modules/playwright');const fs=require('fs');
const PREV=process.argv[2]=='prev';const D=PREV?'prev':'fr';fs.rmSync(D,{recursive:true,force:true});fs.mkdirSync(D);
const base='http://localhost:8126/';let n=0,list='',total=0;
(async()=>{const b=await chromium.launch();const c=await b.newContext({permissions:[],viewport:{width:1280,height:720},reducedMotion:'reduce',deviceScaleFactor:PREV?.5:1.5});const p=await c.newPage();p.setDefaultTimeout(4000);
let cap='',mx=900,my=400;
async function shot(sec){if(PREV&&sec<.5){return}const f=`${D}/${String(n++).padStart(5,'0')}.jpg`;await p.screenshot({path:f,type:'jpeg',quality:93});list+=`file '${f}'\nduration ${sec.toFixed(5)}\n`;total+=sec}
async function ov(){await p.evaluate(([cap,x,y])=>{let o=document.getElementById('vo');if(!o){o=document.createElement('div');o.id='vo';o.style.pointerEvents='none';o.innerHTML='<div id="vc" style="position:fixed;left:0;right:0;bottom:0;height:80px;background:#0c1226;color:#fff;z-index:9998;display:flex;align-items:center;justify-content:center;font:680 27px SG;border-top:5px solid #ffd60a;padding:0 40px;text-align:center"></div><svg id="vm" width="30" height="36" viewBox="0 0 24 30" style="position:fixed;z-index:9999;filter:drop-shadow(0 1px 2px #0008)"><path d="M2 2v22l6-5 4 9 4-2-4-9h8z" fill="#fff" stroke="#111" stroke-width="1.6"/></svg>';document.body.append(o);document.body.style.paddingBottom='80px';const x=document.querySelector('.exit');if(x)x.style.bottom='98px'}
document.getElementById('vc').textContent=cap;const m=document.getElementById('vm');m.style.left=x+'px';m.style.top=y+'px'},[cap,mx,my])}
const F=1/30;
async function go(u){await p.goto(base+u);await p.evaluate(()=>{document.documentElement.style.scrollBehavior='auto';return document.fonts.ready});await ov()}
async function say(t,s){cap=t;await ov();await shot(s)}
async function move(sel){const r=await p.locator(sel).first().boundingBox();const X=r.x+Math.min(r.width/2,170),Y=r.y+r.height/2,x0=mx,y0=my;for(let i=1;i<=18;i++){const t=i/18,k=t*t*(3-2*t);mx=x0+(X-x0)*k;my=y0+(Y-y0)*k;if(!PREV||i==18){await ov();await shot(F)}}}
async function type(sel,t){await p.focus(sel);for(const ch of t){await p.keyboard.type(ch);await shot(.11)}await shot(.4)}
async function scroll(y){const s=await p.evaluate(()=>scrollY);for(let i=1;i<=30;i++){const t=i/30,k=t*t*(3-2*t);await p.evaluate(v=>scrollTo(0,v),s+(y-s)*k);if(!PREV||i==30)await shot(F)}}
const SGF=fs.readFileSync('/home/user/kk/public/sg.woff2').toString('base64');const card=async(h,s,sec)=>{await p.setContent(`<style>@font-face{font-family:SG;src:url(data:font/woff2;base64,${SGF});font-weight:400 900}body{margin:0;height:720px;background:#ffd60a;color:#0c1226;font:520 29px/1.45 SG;display:flex;flex-direction:column;justify-content:center;padding:0 110px;box-sizing:border-box}h1{font-size:84px;line-height:.95;margin:0 0 28px;font-weight:780;letter-spacing:-.05em}p{margin:0 0 6px}</style><h1>${h}</h1>${s}`);await p.evaluate(()=>document.fonts.ready);await shot(sec)};const near=async sel=>{const y=await p.evaluate(s=>{const r=document.querySelector(s).getBoundingClientRect();return r.top<110||r.bottom>620?Math.max(0,scrollY+r.top-300):-1},sel);if(y>=0)await scroll(y)};const click=async sel=>{await near(sel);await move(sel);await shot(.25);await p.click(sel);await p.waitForTimeout(150);await ov()};
const center=async sel=>{const y=await p.evaluate(s=>{const r=document.querySelector(s).getBoundingClientRect();return Math.max(0,scrollY+r.top+r.height/2-330)},sel);await scroll(y)};

const sel=async(q,v)=>{await p.selectOption(q,v);await shot(.5)};

const A=p.frameLocator('iframe').first(),Q=p.frameLocator('iframe').last();
const fm=async(L)=>{const r=await L.boundingBox();const X=r.x+Math.min(r.width/2,120),Y=r.y+r.height/2,x0=mx,y0=my;for(let i=1;i<=16;i++){const t=i/16,k=t*t*(3-2*t);mx=x0+(X-x0)*k;my=y0+(Y-y0)*k;if(!PREV||i==16){await ov();await shot(F)}}};
const fc=async(L,s=.7)=>{await fm(L);await L.click();await p.waitForTimeout(150);await ov();await shot(s)};
const tg=async(n,s=.8)=>{await move(`.tg[data-n=${n}]`);await p.click(`.tg[data-n=${n}]`);await p.waitForTimeout(1700);await ov();await shot(s)};
await card('The work goes on<br>when the signal doesn’t','<p>A working concept for the Kuyakhanya digital platform</p><p>PyTech Digital, for IRD, December 2026</p>',3.6);
await go('phones.html');await p.addStyleTag({content:'.bar,.lab h1,.lab h1+p,.try,footer{display:none!important}.lab .w{padding-block:12px!important}.ph iframe{height:575px!important}.ph h2{margin:0 0 5px!important}.srv ul{min-height:150px!important}'});await p.waitForTimeout(500);await say('Two field phones. Neither has internet.',2.4);
await fc(A.locator('main [data-go=reg]'));await say('Phone A takes the register.',.6);await fc(A.locator('[data-all]'));await fc(A.locator('[data-s=A]').first(),1);await say('Every tap is saved on the phone. The yellow bar counts what is waiting.',2.4);
await say('Now the phones come near each other. Still no internet.',.8);await tg('near',.8);await fc(Q.locator('nav [data-go=reg]'),.5);await say('Phone B has the same register.',2.4);
await tg('near',.3);await say('Only phone B finds a signal.',.8);await tg('B',.6);await say('It delivers its own work, and phone A’s too.',2.8);await tg('B',.2);
await say('Both phones change the same phone number while offline.',.8);for(const[X,n]of[[A,'000 111 1111'],[Q,'000 222 2222']]){await X.locator('nav [data-go=ppl]').click();await X.locator('#q').fill('dudu');await X.locator('.rows button').first().click();await X.locator('#p1').fill(n);await ov();await shot(1);await fc(X.locator('form .b'),.4)}await tg('A',.2);await tg('B',.6);
await p.evaluate(()=>LS.set('role','u5'));await go('portal.html#qual');await p.waitForTimeout(400);await p.evaluate(()=>{const h=[...document.querySelectorAll('h2')].find(x=>/two phones/.test(x.textContent));scrollTo(0,h.offsetTop-90)});await say('In the portal, nothing was lost. A person chooses the right number.',2.8);await click('[data-w=a]');await shot(1);
await scroll(0);await say('Likely duplicates are shown side by side, never joined automatically.',3);
await p.evaluate(()=>LS.set('role','u6'));await go('portal.html#over');await p.reload();await p.waitForTimeout(300);await go('portal.html#form');await say('Change a question, and the phones get it. No app update.',1);await p.fill('#l0','');await type('#l0','Did you feel afraid?');await click('#pb');await shot(1.6);
await go('portal.html#dev');await say('A lost phone can be wiped from here.',.8);await click('[data-wi=A]');await shot(1.6);await go('portal.html#log');await say('Every change is kept, with the person, the phone and the time.',2.8);
await p.evaluate(()=>LS.set('role','u7'));await go('portal.html#over');await p.reload();await go('portal.html#care');await say('A programme manager sees counselling numbers, but no names.',2.8);
await go('portal.html#over');await say('Everyone else gets a clear picture of the work.',2.8);
await card('Try both phones yourself','<p>kuyakhanya-concept.onrender.com</p><p>Portal: add /login.html, no password</p><p style="margin-top:26px;font-size:23px">Not an official IRD product. Every person and record is made up.</p>',5);
list+=list.trim().split('\n').slice(-2)[0]+'\n';fs.writeFileSync(D+'.txt',list);console.log(n,'frames',total.toFixed(1),'s');await b.close()})()
