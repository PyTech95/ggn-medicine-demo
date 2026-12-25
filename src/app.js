const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
$('.exit')?.addEventListener('click',()=>location.replace('https://www.weather.gov/'));
const SYN={rehab:'treatment residential',addiction:'substance treatment',drugs:'substance treatment',alcohol:'substance treatment',daycare:'early childhood education',childcare:'early childhood education',preschool:'early childhood education',jail:'kids-a-part incarcerated',prison:'kids-a-part incarcerated',therapy:'outpatient counseling',counselling:'counseling',donate:'giving gift',money:'giving gift',job:'careers',jobs:'careers',baby:'pregnant infant home visits',birth:'roots adoption',custody:'supervised visitation',refer:'referral',fostering:'older child adoption',foster:'older child adoption'};
function dist(a,b){if(Math.abs(a.length-b.length)>2)return 9;let p=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){let q=[i];for(let j=1;j<=b.length;j++)q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(a[i-1]!==b[j-1]));p=q}return p[b.length]}
const words=s=>s.toLowerCase().match(/[a-z0-9-]+/g)||[];const STOP=new Set('a an the to for of in and or my i is with at on how do can need want'.split(' '));
function search(q){const vocab=new Set(INDEX.flatMap(d=>words(d.t+' '+d.k)));let used=null;
 const terms=words(q).filter(w=>!STOP.has(w)).map(w=>{const syn=(SYN[w]||'').split(' ').filter(Boolean);const known=[...vocab].some(v=>v.startsWith(w));
  if(!known&&!syn.length&&w.length>4){const c=[...new Set([...vocab,...Object.keys(SYN)])].filter(v=>v.length>3).map(v=>[dist(w,v),v]).sort((a,b)=>a[0]-b[0])[0];if(c&&c[0]<=2){used=c[1];return{w:c[1],syn:(SYN[c[1]]||'').split(' ').filter(Boolean)}}}return{w,syn}});
 const r=INDEX.map(d=>{let s=0,hit=0;for(const{w,syn}of terms){let x=0;for(const[f,k]of[[d.t,8],[d.k,5],[d.b,1]])for(const v of words(f)){if(v===w)x+=k;else if(v.startsWith(w)&&w.length>2)x+=k*.6;else if(syn.includes(v))x+=k*.5}if(x)hit++;s+=x}return{d,s:hit===terms.length?s*2:s*hit/Math.max(1,terms.length)}}).filter(x=>x.s>1.5).sort((a,b)=>b.s-a.s).slice(0,8);
 return{r,used,terms}}
const sr=$('#results');if(sr){const q=new URLSearchParams(location.search).get('q')||'';const inp=$('#q');inp.value=q;
 const run=()=>{const v=inp.value.trim();if(!v){sr.innerHTML='';$('#count').textContent='Type a word, or a question in your own words.';return}
  const{r,used,terms}=search(v);const hl=s=>terms.reduce((o,t)=>t.w.length>2?o.replace(new RegExp('\\b('+t.w.replace(/[^a-z0-9-]/g,'')+'\\w*)','gi'),'<mark>$1</mark>'):o,esc(s));
  $('#count').textContent=(used?`Showing results for “${used}”. `:'')+(r.length?`${r.length} result${r.length>1?'s':''} for “${v}”`:`No results for “${v}”. Call (802) 864-7467 and we will point you to the right person.`);
  sr.innerHTML=r.map(({d})=>`<li><div><a class="t" href="${d.u}">${hl(d.t)}</a><p>${hl(d.b)}</p></div><span class="where"><span class="tag">${d.y}</span></span></li>`).join('')};
 inp.addEventListener('input',run);$('#sf').addEventListener('submit',e=>{e.preventDefault();history.replaceState(0,'','?q='+encodeURIComponent(inp.value));run()});run()}
const ff=$('#finder');if(ff){const show=()=>{const g=n=>ff.elements[n].value,who=g('who'),need=g('need'),where=g('where');
  const L=PROGRAMS.filter(p=>(!who||p.who.includes(who))&&(!need||p.need.includes(need))&&(!where||p.area==='statewide'||where==='chittenden'));
  $('#fc').textContent=(who||need||where)?`${L.length} program${L.length===1?'':'s'} may fit`:'All programs';
  $('#fr').innerHTML=L.map(p=>`<li><div><a class="t" href="${p.u}">${esc(p.t)}</a><p>${esc(p.s)}</p></div><span class="where">${esc(p.w)}</span></li>`).join('')||'<li><p>Nothing matches exactly. Call (802) 864-7467 and a person will help you work it out.</p></li>'};
 const pre=new URLSearchParams(location.search);for(const[k,v]of pre)if(ff.elements[k])ff.elements[k].value=v;ff.addEventListener('change',show);ff.addEventListener('reset',()=>setTimeout(show));show()}
const rp=$('#rprog');if(rp){const s=()=>{const p=PROGRAMS.find(x=>x.u===rp.value);$('#rout').innerHTML=p?`<h3>${esc(p.t)}</h3><p>${esc(p.start)}</p><p><a class="btn" href="${p.u}">Read about this program</a></p>`:'<p>Choose a program to see how to refer.</p>'};rp.addEventListener('change',s);s()}
$$('form[data-demo]').forEach(f=>f.addEventListener('submit',e=>{e.preventDefault();const o=$('.out',f);o.hidden=false;o.focus()}));
