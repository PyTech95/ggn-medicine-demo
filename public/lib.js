/* Small helpers shared by the public site and the staff side. */
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS={get(k,d){try{const v=localStorage.getItem('mnc1-'+k);return v===null?d:JSON.parse(v)}catch(e){return d}},set(k,v){localStorage.setItem('mnc1-'+k,JSON.stringify(v))}},SS={get(k,d){try{return JSON.parse(sessionStorage.getItem('mnc1-'+k))??d}catch(e){return d}},set(k,v){sessionStorage.setItem('mnc1-'+k,JSON.stringify(v))}};
/* changes a museum made that have reached the shared site */
const PUB=LS.get('pub',{});OB.forEach(o=>PUB[o.id]&&Object.assign(o,PUB[o.id]));const GAL=()=>LS.get('gal',GA);
