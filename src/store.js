/* Shared demo data. Everything stays in this browser (localStorage); nothing is sent anywhere. */
let MEM=null;
const iso=d=>new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10);
const day=n=>iso(new Date(Date.now()+n*864e5));
const SEED=()=>({role:'',news:{},pages:{},list:{},season:'auto',mySeason:'',hero:{},saved:[],banner:{on:false,kind:'info',text:'Nottingham Lake is open for skating today. Skate rentals at Nottingham Cabin.'},events:EVENTS.map(e=>({...e})),
 inbox:[{id:'s1',kind:'Listing update',sample:1,at:day(0),st:'New',who:'Loaded Joe’s (sample)',lid:'l-loaded-joes',up:{d:'Coffee in the morning, games and live music at night.',h:'Daily 7 am to 10 pm (sample)'},d:{Business:'Loaded Joe’s','About us':'Coffee in the morning, games and live music at night.',Hours:'Daily 7 am to 10 pm (sample)'}},
 {id:'s2',kind:'Event',sample:1,at:day(-1),st:'New',who:'Sample ski club',ev:{t:'Full moon snowshoe walk (sample)',d:'2027-02-20',d2:'',t1:'18:00',t2:'20:00',w:'Nottingham Park',s:'Bring a headlamp. Cocoa afterwards by the fire pit.',a:'snowshoe',k:'Community',cost:'Free',rep:'',wd:null},d:{Event:'Full moon snowshoe walk (sample)',Date:'February 20, 2027',Where:'Nottingham Park'}},
 {id:'s3',kind:'Question',sample:1,at:day(-2),st:'In progress',who:'Visitor (sample)',d:{'Your question':'Can we rent skates in children’s sizes?'}}],
 syn:{},redir:[],media:[],alts:{},users:[{n:'Alex (sample)',r:'Administrator',m:1,l:'Today'},{n:'Jordan (sample)',r:'Editor',m:1,l:'Yesterday'},{n:'Riley (sample)',r:'Listings manager',m:0,l:'Last week'}],log:[],done:{}});
function db(){if(MEM)return MEM;try{MEM=Object.assign(SEED(),JSON.parse(localStorage.getItem(KEY)||'{}'))}catch(e){MEM=SEED()}return MEM}
function save(what){const d=db();if(what)d.log.unshift({at:new Date().toISOString(),who:d.role||'Website visitor',what});d.log=d.log.slice(0,60);try{localStorage.setItem(KEY,JSON.stringify(d));return true}catch(e){return false}}
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,5);
const MON='January February March April May June July August September October November December'.split(' ');
const SN={winter:'Winter',spring:'Spring',summer:'Summer',autumn:'Autumn'};
const nice=s=>/^\d{4}-\d\d-\d\d$/.test(s||'')?`${MON[+s.slice(5,7)-1]} ${+s.slice(8)}, ${s.slice(0,4)}`:s||'';
const clock=t=>{if(!t)return'';const[h,m]=t.split(':').map(Number);return`${(h+11)%12+1}${m?':'+String(m).padStart(2,'0'):''} ${h<12?'am':'pm'}`};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const when=v=>(v.rep||nice(v.d)+(v.d2?' to '+nice(v.d2):''))+(v.t1?`, ${clock(v.t1)}${v.t2?' to '+clock(v.t2):''}`:'');
function allNews(){const o=db().news,base=NEWS.map(n=>o[n.id]?{...n,...o[n.id]}:{...n,st:'published'});const own=Object.values(o).filter(n=>n.own).sort((a,b)=>b.d.localeCompare(a.d)||b.id.localeCompare(a.id));return[...own,...base].filter(n=>!n.del)}
const live=n=>n.st==='published'&&!(/^\d{4}-/.test(n.d)&&n.d>day(0));
const liveNews=()=>allNews().filter(live);
const acts=()=>ACTS.map(p=>({...p,...(db().pages[p.id]||{})}));
const listings=()=>[...LIST.map(l=>({...l,...(db().list[l.id]||{})})),...Object.values(db().list).filter(l=>l.own)].filter(l=>!l.off);
const evUrl=v=>EVENTS.some(x=>x.id===v.id)?`e-${v.id}.html`:'event.html?id='+v.id;
const events=()=>[...db().events].sort((a,b)=>a.d.localeCompare(b.d));
const last=v=>v.d2||v.d;
const upcoming=()=>events().filter(v=>v.st==='published'&&last(v)>=day(0));
/* the next day a repeating event happens, on or after a date */
function nextDay(v,from=day(0)){if(!v.d2||v.d>=from)return v.d;if(v.wd==null)return from;const d=new Date(from+'T12:00');while((d.getDay()+6)%7!==v.wd)d.setDate(d.getDate()+1);return iso(d)}
const isOn=(v,x)=>x>=v.d&&x<=last(v)&&(!v.d2||v.wd==null||(new Date(x+'T12:00').getDay()+6)%7===v.wd);
const pic=a=>{const m=db().media.find(x=>x.id===a);return m?{src:m.src,big:m.src,alt:m.alt}:ALT[a]?{src:`art/${a}-s.webp`,big:`art/${a}.webp`,alt:db().alts[a]??ALT[a]}:{src:'art/lake-s.webp',big:'art/lake.webp',alt:ALT.lake}};
const okUrl=u=>/^(https?:\/\/|mailto:|tel:|[a-z0-9-]+\.html([?#].*)?$)/i.test(u);
/* Small, safe formatting: ## heading, - list, **bold**, [text](link) */
function md(t){const inl=s=>esc(s).replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,(m,a,u)=>okUrl(u.replace(/&amp;/g,'&'))?`<a href="${u}">${a}</a>`:a);
 return String(t||'').split(/\n{2,}/).map(b=>{b=b.trim();if(!b)return'';if(/^## /.test(b)){const[h,...r]=b.split('\n');return`<h2>${inl(h.slice(3))}</h2>`+(r.length?md(r.join('\n')):'')}const L=b.split('\n');if(L.every(x=>/^- /.test(x)))return'<ul>'+L.map(x=>`<li>${inl(x.slice(2))}</li>`).join('')+'</ul>';return'<p>'+L.map(inl).join('<br>')+'</p>'}).join('')}
