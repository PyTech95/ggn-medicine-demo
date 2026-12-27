const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('srp1-'+k))??d}catch(e){return d}},set:(k,v)=>localStorage.setItem('srp1-'+k,JSON.stringify(v))};
const CASES=()=>{let L=LS.get('cases',null);if(!L){L=SEED;LS.set('cases',L)}return L};
const HOME0={notice:'',h:'You saw it. You can say it.',p:'Report corruption without giving your name. We read every report, and you can come back for an answer.'},HOME=()=>LS.get('home',HOME0);
const ago=t=>{const h=(Date.now()-t)/36e5;return h<1?'just now':h<24?`${Math.floor(h)} ${Math.floor(h)===1?'hour':'hours'} ago`:h<48?'yesterday':`${Math.floor(h/24)} days ago`};
const say=t=>{const e=$('#say');e.textContent='';setTimeout(()=>{e.textContent=t;e.classList.add('on')},30);clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),2800)};
