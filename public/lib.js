const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('ff1-'+k))??d}catch(e){return d}},set:(k,v)=>localStorage.setItem('ff1-'+k,JSON.stringify(v))};
const SES=()=>LS.get('ses',null)||SEED_S.map(s=>({...s})),STL=()=>LS.get('stl',null)||SEED_T.map(s=>({...s})),VOL=()=>LS.get('vol',null)||SEED_V.map(s=>({...s,w:[...s.w]}));
const FRONT0={h:'Two days. 200 million years.',p:'Talks, shows, fossil walks and stalls across Lyme Regis. Coming in is free.',n:''},FRONT=()=>LS.get('front',FRONT0);
/* the clock in Lyme Regis, or the date the organiser is trying out */
const real=()=>new Date().toLocaleString('sv-SE',{timeZone:'Europe/London'}).slice(0,16).replace(' ','T'),NOW=()=>LS.get('now',null)||real();
const say=t=>{const e=$('#say');e.textContent='';setTimeout(()=>{e.textContent=t;e.classList.add('on')},30);clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),2800)};
const pl=(n,w)=>`${n} ${w}${n===1?'':'s'}`;
const nice=now=>{const d=new Date(now.slice(0,10)+'T12:00Z');return d.toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',year:'numeric',timeZone:'UTC'})};
const trying=()=>{const n=LS.get('now',null);if(!n)return;const b=document.createElement('aside');b.className='try';b.setAttribute('aria-label','Date you are trying');b.innerHTML=`<p class="w">You are seeing the site as it will be on <b>${nice(n)}, ${n.slice(11)}</b>. <button class="lk">Back to today</button></p>`;$('.top').before(b);$('button',b).onclick=()=>{localStorage.removeItem('ff1-now');location.reload()}};
if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js');
