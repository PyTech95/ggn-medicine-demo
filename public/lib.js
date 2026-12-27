const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('nb1-'+k))??d}catch(e){return d}},set:(k,v)=>{try{localStorage.setItem('nb1-'+k,JSON.stringify(v));return true}catch(e){return false}}};
/* the clock in Bangladesh, wherever the visitor is */
const NOW=()=>LS.get('now',null)||new Date().toLocaleString('sv-SE',{timeZone:'Asia/Dhaka'}).slice(0,16).replace(' ','T'),TODAY=()=>NOW().slice(0,10);
const Q=new URLSearchParams(location.search);
/* English and Bangla sit next to each other in the code, so neither can be forgotten */
let BN=document.body.dataset.p!=='staff'&&(Q.get('lang')||LS.get('lang','en'))==='bn';const L=(e,b)=>BN?b:e,X=a=>a?a[BN?1:0]:'',setL=()=>{document.documentElement.lang=BN?'bn':'en'};setL();
const N=n=>BN?String(n).replace(/\d/g,d=>'০১২৩৪৫৬৭৮৯'[d]):String(n),tk=n=>n?'৳'+N(n):L('Free','বিনা মূল্যে');
const nice=(d,o={day:'numeric',month:'long',year:'numeric'})=>new Date(d.slice(0,10)+'T12:00Z').toLocaleDateString(BN?'bn-BD':'en-GB',{...o,timeZone:'UTC'}),hm=t=>N(t.slice(11));
const pl=(n,w,m)=>`${n} ${n===1?w:m||w+'s'}`,kb=n=>N(n<1e6?Math.max(1,Math.round(n/1e3)):(n/1e6).toFixed(1))+(n<1e6?' KB':' MB');
const say=t=>{const e=$('#say');e.textContent='';setTimeout(()=>{e.textContent=t;e.classList.add('on')},30);clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),3000)};
/* own applications live in this browser; what the office does to an example is kept beside it */
const APPS=()=>LS.get('apps',[]),ALL=()=>{const o=LS.get('ov',{});return[...APPS(),...SEED(TODAY()).map(a=>o[a.id]||a)]},find=id=>ALL().find(a=>a.id===id),DOWN=()=>LS.get('down',0);
const keep=a=>{const l=APPS(),i=l.findIndex(x=>x.id===a.id);if(i>=0){l[i]=a;return LS.set('apps',l)}const o=LS.get('ov',{});o[a.id]=a;return LS.set('ov',o)};
const note=(who,what)=>LS.set('aud',[{t:NOW(),who,what},...LS.get('aud',[])].slice(0,60));
const ST={draft:['Not sent yet','এখনো পাঠানো হয়নি'],wait:['Saved, waiting to go across','সংরক্ষিত, পাঠানোর অপেক্ষায়'],sent:['With the registrar','নিবন্ধকের কাছে'],ask:['We need something from you','আপনার কাছে একটি জিনিস দরকার'],done:['Registered','নিবন্ধিত'],no:['Not accepted','গৃহীত হয়নি']},tag=s=>`<span class="tg t-${s}">${X(ST[s])}</span>`;
const kindW=k=>k==='birth'?L('Birth registration','জন্ম নিবন্ধন'):L('Death registration','মৃত্যু নিবন্ধন');
if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js');
