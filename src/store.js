/* Shared demo data. Everything stays in this browser (localStorage); nothing is sent anywhere. */
const KEY='mida-demo-1';let MEM=null;
const iso=d=>new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10);
const day=n=>iso(new Date(Date.now()+n*864e5));
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,5);
const SHARE={family:'Family only',alliance:'Descendants only',public:'Everyone'};
const SEED=()=>({role:'',big:false,quiet:false,words:{},events:EVENTS.map(e=>({...e})),news:NEWS.map(n=>({...n,st:'live'})),arch:[],off:{},banner:{on:false,text:'Our spring story circle is open for sign-up. [See the date](events.html)'},
 stories:[{id:'s1',ref:'MIDA-4K7P',sample:1,at:day(-1),st:'New',who:'Sample family member',fam:'Griffin',t:'My grandmother’s Sunday bread (sample)',b:'This is a made-up example, to show how a family story arrives. She never wrote the recipe down. She said the dough would tell you when it was ready.',share:'public',name:'First name only',say:[],note:''},
 {id:'s2',ref:'MIDA-9TQ2',sample:1,at:day(-4),st:'In review',who:'Sample family member',fam:'Marks',t:'A photograph we are not sure about (sample)',b:'This is a made-up example. Two people in our family remember it differently, so we would like to talk before anything is shared.',share:'alliance',name:'No name',say:[{who:'Family reviewer (sample)',v:'Talk first',m:'I will call both sides of the family this week.'}],note:''}],
 inbox:[{id:'m1',kind:'Family connection',at:day(0),st:'New',who:'Sample visitor',d:{'Family name':'Darling','What they know':'My great-aunt mentioned the New Meadows River (sample).','Reply to':'sample@example.org'}},{id:'m2',kind:'Question',at:day(-2),st:'New',who:'Sample teacher',d:{Message:'Can my 8th grade class join the workshop? (sample)','Reply to':'teacher@example.org'}}],
 gifts:[{id:'g1',at:day(-3),who:'Sample donor',amt:50,ev:'Monthly',to:'Where it’s needed most'},{id:'g2',at:day(-9),who:'Sample donor',amt:100,ev:'Once',to:'Family research'}],
 subs:[{at:day(-6),e:'sample@example.org'}],rsvp:[],log:[],done:{},users:[{n:'Sample one',r:'Administrator'},{n:'Sample two',r:'Family reviewer'},{n:'Sample three',r:'Editor'}]});
function db(){if(MEM)return MEM;try{MEM=Object.assign(SEED(),JSON.parse(localStorage.getItem(KEY)||'{}'))}catch(e){MEM=SEED()}return MEM}
function save(what){const d=db();if(what)d.log.unshift({at:new Date().toISOString(),who:d.role||'Website visitor',what});d.log=d.log.slice(0,80);try{localStorage.setItem(KEY,JSON.stringify(d));return true}catch(e){return false}}
const MON='January February March April May June July August September October November December'.split(' ');
const nice=s=>/^\d{4}-\d\d-\d\d/.test(s||'')?`${MON[+s.slice(5,7)-1]} ${+s.slice(8,10)}, ${s.slice(0,4)}`:s||'';
const clock=t=>{if(!t)return'';const[h,m]=t.split(':').map(Number);return`${(h+11)%12+1}${m?':'+String(m).padStart(2,'0'):''} ${h<12?'am':'pm'}`};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const okUrl=u=>/^(https?:\/\/|mailto:|tel:|[a-z0-9-]+\.html([?#].*)?$)/i.test(u);
/* Small, safe formatting: ## heading, - list, **bold**, [text](link) */
function md(t){const inl=s=>esc(s).replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,(m,a,u)=>okUrl(u.replace(/&amp;/g,'&'))?`<a href="${u}">${a}</a>`:a);
 return String(t||'').split(/\n{2,}/).map(b=>{b=b.trim();if(!b)return'';if(/^## /.test(b)){const[h,...r]=b.split('\n');return`<h2>${inl(h.slice(3))}</h2>`+(r.length?md(r.join('\n')):'')}const L=b.split('\n');if(L.every(x=>/^- /.test(x)))return'<ul>'+L.map(x=>`<li>${inl(x.slice(2))}</li>`).join('')+'</ul>';return'<p>'+L.map(inl).join('<br>')+'</p>'}).join('')}
const events=()=>[...db().events].sort((a,b)=>a.d.localeCompare(b.d));
const upcoming=()=>events().filter(v=>v.st==='live'&&v.d>=day(0));
const liveNews=()=>db().news.filter(n=>n.st==='live'&&n.d<=day(0)).sort((a,b)=>b.d.localeCompare(a.d));
const archive=()=>[...db().arch,...ARCH].filter(a=>!db().off[a.id]);
const open_=()=>db().stories.filter(s=>s.st==='Published'&&s.share==='public');
const byline=s=>s.name==='Full name'?s.who:s.name==='First name only'?(s.sample?'A sample family member':s.who.split(' ')[0]):'A family member';
const when=v=>`${nice(v.d)}${v.t1?`, ${clock(v.t1)}${v.t2?' to '+clock(v.t2):''}`:''}`;
