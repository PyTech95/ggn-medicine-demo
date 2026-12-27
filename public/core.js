/* Pure logic, no page access. Runs the same in the browser and in tests. */
const BA=(()=>{
const at=d=>Date.parse(d.slice(0,10)+'T12:00Z'),add=(d,n)=>new Date(at(d)+n*864e5).toISOString().slice(0,10),wd=d=>new Date(at(d)).getUTCDay();
/* bank holidays in Wales, so that "open now" is true on the day after Christmas too */
const HOL=['2026-12-25','2026-12-28','2027-01-01','2027-03-26','2027-03-29','2027-05-03','2027-05-31','2027-08-30','2027-12-27','2027-12-28'];
const workday=d=>wd(d)>0&&wd(d)<6&&!HOL.includes(d),open=n=>{const h=+n.slice(11,13);return workday(n.slice(0,10))&&h>=8&&h<17};
const nextOpen=n=>{let d=n.slice(0,10);if(workday(d)&&+n.slice(11,13)<8)return d;do d=add(d,1);while(!workday(d));return d};
/* the weeks of 2026 without rent, as published. Each starts on a Monday. */
const RF=['2026-08-24','2026-12-28'],rentFree=d=>{const now=RF.find(w=>d>=w&&d<=add(w,6));if(now)return{now};const next=RF.find(w=>w>d);return next?{next}:{}};
/* loss of heating is an emergency from 31 October to 1 May */
const cold=d=>{const m=d.slice(5,10);return m>='10-31'||m<='05-01'};
/* what happens with a problem: em = ring now, own = another company, book = choose a day */
const triage=(p,a,d)=>{const yes=k=>a[k]==='y';switch(p){case'heat':return yes('other')||!cold(d)?'book':'em';case'power':return yes('all')?'em':'book';case'leak':return yes('stop')?'em':'book';case'water':return'water';case'toilet':return yes('only')?'em':'book';case'drain':case'gas':return'em';case'roof':return yes('bad')?'em':'book';default:return'book'}};
/* ---- search: everyday words, small typing mistakes, and Welsh words whose first letter changes ---- */
const fold=s=>String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[’'-]/g,' ').replace(/[^a-z0-9 ]/g,' ').split(/\s+/).filter(Boolean);
const SKIP=new Set('a an the my is are in on of to for and or i it no not do how what can y yr a ar ac i o yn fy mae dim sut beth ydy eich'.split(' '));
/* cegin, gegin, chegin and nghegin are the same kitchen */
const MU=[['ngh','c'],['ng','g'],['mh','p'],['nh','t'],['ch','c'],['ph','p'],['th','t'],['dd','d'],['g','c'],['b','p'],['d','t'],['f','b'],['f','m'],['l','ll'],['r','rh'],['m','b'],['n','d']];
const forms=w=>[...new Set([w,...MU.filter(([a])=>w.startsWith(a)&&w.length>3).map(([a,b])=>b+w.slice(a.length)),...(w.length>3&&/^[aeiourlwy]/.test(w)?['g'+w]:[])])];
/* one letter wrong, missing, extra, or two swapped */
const near=(a,b)=>{if(a===b)return true;const x=a.length,y=b.length;if(Math.min(x,y)<4||Math.abs(x-y)>1)return false;let i=0;while(i<x&&i<y&&a[i]===b[i])i++;return x===y?a.slice(i+1)===b.slice(i+1)||a[i]===b[i+1]&&a[i+1]===b[i]&&a.slice(i+2)===b.slice(i+2):x>y?a.slice(i+1)===b.slice(i):a.slice(i)===b.slice(i+1)};
const hit=(q,ws)=>{let s=0;for(const[k,f]of forms(q).entries())for(const w of ws){const c=f===w?4:f.length>2&&w.startsWith(f)?3:!k&&near(f,w)?2:0;s=Math.max(s,k?c-.5:c)}return s};
const search=(q,L)=>{const t=fold(q).filter(w=>!SKIP.has(w)&&w.length>1);if(!t.length)return[];return L.map(g=>{const K=fold(g.k.join(' ')),T=fold(g.t.join(' ')),B=fold(g.b.join(' '));let s=0,n=0;for(const w of t){const a=hit(w,K)*3,b=hit(w,T)*2.5,c=hit(w,B);const m=Math.max(a,b,c);if(m>0)n++;s+=m}return{g,s:s*(n/t.length)}}).filter(x=>x.s>=2).sort((a,b)=>b.s-a.s).map(x=>x.g)};
/* ---- the editor ---- */
const words=s=>(s.match(/\S+/g)||[]).length,sents=s=>s.split(/[.!?]+(?=\s|$)|\n+/).map(x=>x.trim()).filter(Boolean);
/* both languages go live together: a change in one asks for the other */
const check=(p,old)=>{const e=[];const[en,cy]=p.b.map(x=>x.trim()),ch=i=>p.b[i].trim()!==old.b[i].trim()||p.t[i].trim()!==old.t[i].trim();if(!p.t[0].trim()||!en)e.push('en');if(!p.t[1].trim()||!cy)e.push('cy');if(!e.length&&ch(0)&&!ch(1))e.push('oldcy');if(!e.length&&ch(1)&&!ch(0))e.push('olden');if(en&&en===cy)e.push('same');const tips=[];const l=sents(en).filter(s=>words(s)>25);if(l.length)tips.push(['long',l[0]]);if(/\b(click here|here)\b\.?/i.test(en)&&/click here/i.test(en))tips.push(['link']);if(/[A-Z]{5,}/.test(en))tips.push(['caps']);return{e,tips}};
const live=(l,n)=>l.filter(x=>x.from<=n&&n<x.to).sort((a,b)=>a.from<b.from?1:-1);
const tel=s=>{const n=String(s||'').replace(/[\s()-]/g,'').replace(/^(\+|00)44/,'0');return/^0\d{9,10}$/.test(n)?n:null};
return{add,wd,HOL,workday,open,nextOpen,rentFree,cold,triage,fold,forms,near,search,check,live,tel,words}})();
if(typeof module!=='undefined')module.exports=BA;
