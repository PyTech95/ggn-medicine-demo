/* Rules with no screen: street-grid addresses, report numbers, search, plain-language and access checks. Runs in the browser and in Node. */
(function(g){
const DIR={NORTH:'N',SOUTH:'S',EAST:'E',WEST:'W'};
/* Utah street grid: Main Street is 0 east-west, Center Street is 0 north-south, 100 is one block. */
function parseAddr(t){
 const s=String(t||'').toUpperCase().replace(/[.,#]/g,' ').replace(/\b(NORTH|SOUTH|EAST|WEST)\b/g,m=>DIR[m]).replace(/\b(STREET|ST|AVENUE|AVE|CEDAR CITY|UTAH|UT|84720|84721)\b/g,' ').replace(/(\d)\s*([NSEW])\b/g,'$1 $2').replace(/\s+/g,' ').trim();
 const m=s.match(/^(\d{1,4}) ([NSEW]) (?:(\d{1,4}) ([NSEW])|(MAIN|CENTER))$/);if(!m)return null;
 const ns=d=>d==='N'||d==='S',sg=(n,d)=>d==='S'||d==='W'?-n:+n,d1=m[2];
 if(m[5]){if((m[5]==='MAIN')!==ns(d1))return{err:1};return m[5]==='MAIN'?{x:0,y:sg(+m[1],d1)}:{x:sg(+m[1],d1),y:0}}
 if(ns(d1)===ns(m[4]))return{err:1};
 return ns(d1)?{x:sg(+m[3],m[4]),y:sg(+m[1],d1)}:{x:sg(+m[1],d1),y:sg(+m[3],m[4])}}
function addrAt(x,y){const n=v=>Math.round(v/100)*100,dx=Math.abs(x-n(x)),dy=Math.abs(y-n(y)),r=v=>Math.max(2,Math.round(Math.abs(v)/2)*2);
 if(dx<=dy){const k=n(x);return`${r(y)} ${y<0?'S':'N'} ${k?Math.abs(k)+' '+(k<0?'W':'E'):'Main Street'}`}
 const k=n(y);return`${r(x)} ${x<0?'W':'E'} ${k?Math.abs(k)+' '+(k<0?'S':'N'):'Center Street'}`}
const LET='ABCDEFGHJKLMNPQRSTUVWXY',chk=n=>LET[String(n).split('').reduce((a,c,i)=>a+(+c)*(i+2),0)%23];
const ref=n=>`CC-${n}-${chk(n)}`;
function readRef(t){const m=String(t||'').toUpperCase().replace(/\s/g,'').match(/^(?:CC-?)?(\d{4})-?([A-Z])$/);return m?{n:+m[1],ok:m[1][0]!=='0'&&chk(m[1])===m[2]}:null}
const near=(L,c,x,y,d=150)=>L.filter(r=>r.cat===c&&r.st!=='done'&&Math.hypot(r.x-x,r.y-y)<=d).sort((a,b)=>Math.hypot(a.x-x,a.y-y)-Math.hypot(b.x-x,b.y-y));
/* Search */
const fold=s=>String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const STOP=new Set('a an and are at can city cedar de do does el en for from get how i in is it la las los my of on para que the to un una up what when where who will with y'.split(' '));
const toks=s=>fold(s).split(/[^a-z0-9]+/).filter(w=>w&&!STOP.has(w)).map(w=>w.length>4?w.replace(/(ies)$/,'y').replace(/([^s])s$/,'$1'):w);
function oneOff(a,b){if(Math.abs(a.length-b.length)>1)return false;let i=0,j=0,e=0;while(i<a.length&&j<b.length){if(a[i]===b[j]){i++;j++;continue}if(++e>1)return false;if(a[i+1]===b[j]&&a[i]===b[j+1]){i+=2;j+=2}else if(a.length>b.length)i++;else if(a.length<b.length)j++;else{i++;j++}}return e+(a.length-i)+(b.length-j)<=1}
const cmp=(q,w)=>q===w?3:q.length>2&&w.startsWith(q)?2:q.length>4&&w.length>4&&oneOff(q,w)?1.5:0;
function search(items,q){const Q=toks(q);if(!Q.length)return[];return items.map((it,i)=>{const K=it._k||(it._k=toks(it.k||'')),T=it._t||(it._t=toks(it.t)),B=it._b||(it._b=toks(it.b||''));let s=0,hit=0;for(const w of Q){const a=Math.max(0,...K.map(x=>cmp(w,x)))*3,b=Math.max(0,...T.map(x=>cmp(w,x)))*2.5,c=B.includes(w)?1:0,m=Math.max(a,b,c);if(m)hit++;s+=m}return{it,i,s:s*(hit/Q.length)+(it.w||0)*(hit?1:0),hit}}).filter(r=>r.hit/Q.length>=.5&&r.s>=1).sort((a,b)=>b.s-a.s||a.i-b.i).map(r=>r.it)}
/* School grade needed to read a text (Flesch-Kincaid). */
const syl=w=>{w=w.toLowerCase().replace(/[^a-z]/g,'');if(!w)return 0;if(w.length<4)return 1;w=w.replace(/(?:[^laeiouy]es|[^td]ed|[^laeiouy]e)$/,'').replace(/^y/,'');return Math.max(1,(w.match(/[aeiouy]{1,2}/g)||[]).length)};
function grade(t){const S=String(t).split(/[.!?\n]+/).filter(x=>/[a-z]/i.test(x)),W=String(t).split(/\s+/).filter(x=>/[a-z]/i.test(x));if(W.length<8)return null;return Math.max(1,Math.round(.39*W.length/S.length+11.8*W.reduce((a,w)=>a+syl(w),0)/W.length-15.59))}
const HARD={utilize:'use',commence:'start',terminate:'end',facilitate:'help','prior to':'before','in order to':'to',obtain:'get',endeavor:'try',ascertain:'find out',pursuant:'under',aforementioned:'this',expeditiously:'quickly',remuneration:'pay',henceforth:'from now on'};
const VAGUE=/^(click here|here|read more|read on|more|link|learn more|this link|this page)\.?$/i;
/* Blocks: {t:'h'|'p'|'li'|'btn'|'note'|'img', v, u?} */
function check(B){const out=[],add=(i,k,m,fix)=>out.push({i,k,m,fix});B.forEach((b,i)=>{const v=(b.v||'').trim();
 if(b.t==='img'){if(!v)add(i,'alt','This picture has no description, so blind residents miss it.');else if(/\.(jpe?g|png)$/i.test(v)||/^(img|image|photo|picture)\b/i.test(v)&&v.length<14)add(i,'alt','Say what the picture shows, not “photo” or the file name.');return}
 if(!v){add(i,'empty','This part is empty.','del');return}
 if(b.t==='btn'){if(VAGUE.test(v))add(i,'link',`“${v}” does not say where the button goes.`);if(!b.u)add(i,'nolink','This button has no link.');else if(/^https?:\/\/(192\.168|10\.|172\.(1[6-9]|2\d|3[01])|localhost)/i.test(b.u))add(i,'private','This link only works inside the office network. Residents will see an error.');else if(/^http:/i.test(b.u))add(i,'http','This link is not secure. Start it with https.')}
 if(b.t==='h'&&v.length>6&&v===v.toUpperCase()&&/[A-Z]{4}/.test(v))add(i,'caps','All capitals are slow to read.','caps');
 if(b.t==='p'||b.t==='li'||b.t==='note'){const L=v.toLowerCase();for(const w in HARD)if(new RegExp('\\b'+w+'\\b').test(L))add(i,'word',`“${w}”: write “${HARD[w]}”.`,'word:'+w);const n=v.split(/[.!?]+/).map(x=>x.trim().split(/\s+/).length);if(Math.max(...n)>28)add(i,'long','One sentence here has '+Math.max(...n)+' words. Split it.')}});return out}
const fixWord=(v,w)=>v.replace(new RegExp('\\b'+w+'\\b','gi'),m=>m[0]===m[0].toUpperCase()?HARD[w][0].toUpperCase()+HARD[w].slice(1):HARD[w]);
const fixCaps=v=>v.toLowerCase().replace(/^\s*\w/,c=>c.toUpperCase());
/* Calendar file */
const icsT=t=>new Date(t).toISOString().replace(/[-:]|\.\d{3}/g,'');
const ics=e=>['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Cedar City concept//EN','BEGIN:VEVENT','UID:'+e.id+'@concept','DTSTAMP:'+icsT(e.at),'DTSTART:'+icsT(e.at),'DTEND:'+icsT(e.at+(e.min||90)*6e4),'SUMMARY:'+e.t.replace(/([,;\\])/g,'\\$1'),'LOCATION:'+(e.where||'').replace(/([,;\\])/g,'\\$1'),'END:VEVENT','END:VCALENDAR'].join('\r\n');
/* Mountain Time, wherever the reader is */
const parts=t=>{const o={};new Intl.DateTimeFormat('en-US',{timeZone:'America/Denver',weekday:'short',year:'numeric',month:'numeric',day:'numeric',hour:'numeric',minute:'numeric',hourCycle:'h23'}).formatToParts(t).forEach(p=>o[p.type]=p.value);return{wd:['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].indexOf(o.weekday),y:+o.year,mo:+o.month,d:+o.day,h:+o.hour,m:+o.minute}};
function mt(y,mo,d,h,m=0){const u=Date.UTC(y,mo-1,d,h,m);let t=u+7*36e5;for(let i=0;i<2;i++){const p=parts(t);t+=u-Date.UTC(p.y,p.mo-1,p.d,p.h,p.m)}return t}
/* City Hall: Monday to Friday, 8 am to 5 pm */
function hall(t){const p=parts(t),wk=p.wd>0&&p.wd<6;if(wk&&p.h>=8&&p.h<17)return{open:true};let add=wk&&p.h<8?0:1;while([0,6].includes((p.wd+add)%7))add++;return{open:false,next:mt(p.y,p.mo,p.d+add,8)}}
g.CC={parseAddr,addrAt,ref,readRef,near,search,grade,check,fixWord,fixCaps,ics,parts,mt,hall,fold,toks,HARD};
if(typeof module!=='undefined')module.exports=g.CC})(typeof window!=='undefined'?window:globalThis);
