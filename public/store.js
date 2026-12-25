/* Shared demo data. Everything stays in this browser (localStorage); nothing is sent anywhere. */
const KEY='lund-demo-3';let MEM=null;
const day=n=>{const d=new Date(Date.now()+n*864e5);return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)};
const SEED=()=>({role:'',news:{},prog:{},hero:'hero',banner:{on:false,kind:'info',text:'The JOY Drive is open. Drop off new, unwrapped gifts at 50 Joy Drive.'},
 events:[{id:'lake',t:'Lund by the Lake',date:'2027-05-06',time:'17:30',place:'Hula, 50 Lakeside Ave, Burlington',s:'An evening to celebrate families, with stories from the people Lund works with.',cap:240,a:'lake',st:'published',note:'Time and number of seats are examples.'}],
 inbox:[{id:'s1',kind:'Referral',sample:1,at:day(0),st:'New',who:'Pediatric office (sample)',d:{Program:'Home visits',Organization:'Sample Pediatrics','How soon':'In the next two weeks'}},{id:'s2',kind:'Call back request',sample:1,at:day(-1),st:'New',who:'J. (sample)',d:{About:'Residential treatment','A safe time to call':'Weekday morning','Voicemail':'No'}},{id:'s3',kind:'Volunteer',sample:1,at:day(-2),st:'In progress',who:'Sam (sample)',d:{Role:'Playground clean-up','Usually free':'Saturdays'}},{id:'s4',kind:'Contact',sample:1,at:day(-4),st:'Done',who:'Local reporter (sample)',d:{Topic:'Press',Message:'Who can I speak to about Kids-A-Part?'}}],
 syn:{},redir:[],media:[],alts:{},users:[{n:'Alex (sample)',r:'Administrator',m:1,l:'Today'},{n:'Jordan (sample)',r:'Editor',m:1,l:'Yesterday'},{n:'Riley (sample)',r:'Program staff',m:0,l:'Last week'}],log:[],done:{}});
function db(){if(MEM)return MEM;try{MEM=Object.assign(SEED(),JSON.parse(localStorage.getItem(KEY)||'{}'))}catch(e){MEM=SEED()}return MEM}
function save(what){const d=db();if(what)d.log.unshift({at:new Date().toISOString(),who:d.role||'Website visitor',what});d.log=d.log.slice(0,60);try{localStorage.setItem(KEY,JSON.stringify(d));return true}catch(e){return false}}
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,5);
const MON='January February March April May June July August September October November December'.split(' ');
const nice=s=>/^\d{4}-\d\d-\d\d$/.test(s||'')?`${MON[+s.slice(5,7)-1]} ${+s.slice(8)}, ${s.slice(0,4)}`:s||'';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function allNews(){const o=db().news,base=NEWS.map(n=>o[n.id]?{...n,...o[n.id]}:{...n,st:'published'});const own=Object.values(o).filter(n=>n.own).sort((a,b)=>b.d.localeCompare(a.d)||b.id.localeCompare(a.id));return[...own,...base].filter(n=>!n.del)}
const live=n=>n.st==='published'&&!(/^\d{4}-/.test(n.d)&&n.d>day(0));
const liveNews=()=>allNews().filter(live);
const programs=()=>PROGRAMS.map(p=>({...p,...(db().prog[p.id]||{})}));
const events=()=>[...db().events].sort((a,b)=>a.date.localeCompare(b.date));
const pic=a=>{const m=db().media.find(x=>x.id===a);return m?{src:m.src,big:m.src,alt:m.alt}:ALT[a]?{src:`art/${a}-s.webp`,big:`art/${a}.webp`,alt:db().alts[a]||ALT[a]}:{src:'art/hero-s.webp',big:'art/hero.webp',alt:ALT.hero}};
const okUrl=u=>/^(https?:\/\/|mailto:|tel:|[a-z0-9-]+\.html([?#].*)?$)/i.test(u);
/* Small, safe formatting: ## heading, - list, **bold**, [text](link) */
function md(t){const inl=s=>esc(s).replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,(m,a,u)=>okUrl(u.replace(/&amp;/g,'&'))?`<a href="${u}">${a}</a>`:a);
 return String(t||'').split(/\n{2,}/).map(b=>{b=b.trim();if(!b)return'';if(/^## /.test(b)){const[h,...r]=b.split('\n');return`<h2>${inl(h.slice(3))}</h2>`+(r.length?md(r.join('\n')):'')}const L=b.split('\n');if(L.every(x=>/^- /.test(x)))return'<ul>'+L.map(x=>`<li>${inl(x.slice(2))}</li>`).join('')+'</ul>';return'<p>'+L.map(inl).join('<br>')+'</p>'}).join('')}
