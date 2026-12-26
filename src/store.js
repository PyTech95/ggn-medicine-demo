/* Demo data. Everything stays in this browser; nothing is sent anywhere. */
const KEY='gesda-demo-1';let MEM=null;const {esc,md,okUrl,nice,span,pic,btn,render,SCHEMA,FRESH,mapSvg,places,nrow,erow,hzs,pathOut}=GB;const C=GC;
const iso=d=>new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10);const day=n=>iso(new Date(Date.now()+n*864e5));const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,5);
const clone=o=>JSON.parse(JSON.stringify(o));
const SEED=()=>({role:'',lang:'en',pages:{},prev:{},draft:null,news:clone(C.NEWS),events:clone(C.EVENTS),map:clone(C.MAP),inbox:[{id:'i1',at:day(0),kind:'Host the Portal',who:'Example visitor',mail:'visitor@example.org',msg:'Our city museum has a free hall next spring. Could the Portal come to us? (example)',st:'New'},{id:'i2',at:day(-1),kind:'Partnership',who:'Example university',mail:'office@example.edu',msg:'We would like to host a Quantum Diplomacy Game for 25 students. (example)',st:'New'}],subs:[{e:'reader@example.org',at:day(-3)}],log:[],done:{},users:[{n:'Example one',r:'Administrator'},{n:'Example two',r:'Editor'},{n:'Example three',r:'Leadership team'}]});
function db(){if(MEM)return MEM;try{MEM=Object.assign(SEED(),JSON.parse(localStorage.getItem(KEY)||'{}'))}catch(e){MEM=SEED()}return MEM}
function save(what){const d=db();if(what)d.log.unshift({at:new Date().toISOString(),who:d.role||'Website visitor',what});d.log=d.log.slice(0,80);try{localStorage.setItem(KEY,JSON.stringify(d));return true}catch(e){return false}}
const liveNews=()=>db().news.filter(n=>n.st==='live'&&n.d<=day(0)).sort((a,b)=>b.d.localeCompare(a.d));
const upcoming=()=>db().events.filter(v=>v.st==='live'&&(v.d2||v.d)>=day(0)).sort((a,b)=>a.d.localeCompare(b.d));
window.GD=()=>({news:liveNews(),events:upcoming(),map:db().map});
const pages=()=>{const o={};C.PAGES.forEach(p=>o[p.id]=p);Object.assign(o,db().pages);return Object.values(o)};
const pageBy=id=>db().pages[id]||C.PAGES.find(p=>p.id===id);
const pageUrl=p=>C.PAGES.some(x=>x.id===p.id)?p.id+'.html':'page.html?id='+p.id;
const pageText=p=>[p.s,...(p.b||[]).flatMap(b=>[b.h,b.b,...(b.items||[]).flatMap(i=>[i.t,i.s,i.m])])].filter(Boolean).join(' ').replace(/[*#]/g,'');
