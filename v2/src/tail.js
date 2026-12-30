const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const md2=t=>{const o=[];let L=null;const end=()=>{if(L){o.push(`</${L}>`);L=null}};for(const r of String(t).split('\n')){const s=r.trim();let m;if(!s){end();continue}if(m=/^## (.+)/.exec(s)){end();o.push(`<h2>${esc(m[1])}</h2>`)}else if(m=/^- (.+)/.exec(s)){if(L!=='ul'){end();o.push('<ul>');L='ul'}o.push(`<li>${esc(m[1])}</li>`)}else if(m=/^\d+\. (.+)/.exec(s)){if(L!=='ol'){end();o.push('<ol>');L='ol'}o.push(`<li>${esc(m[1])}</li>`)}else{end();o.push(`<p>${esc(s)}</p>`)}}end();return o.join('')};
/* Flesch-Kincaid school grade */
const syl=w=>{w=w.toLowerCase().replace(/[^a-z]/g,'');if(w.length<4)return 1;return Math.max(1,(w.replace(/(?:es|ed|e)$/,'').match(/[aeiouy]+/g)||[]).length)};
const grade=t=>{const c=String(t).replace(/^## .*$/gm,'').replace(/^(- |\d+\. )(.*?)([.!?])?$/gm,'$2.'),s=sent(c.replace(/\n+/g,' ')).length,w=(c.match(/[A-Za-z’']+/g)||[]);if(!w.length)return 0;return Math.max(1,Math.round(.39*w.length/Math.max(1,s)+11.8*w.reduce((a,x)=>a+syl(x),0)/w.length-15.59))};
/* word diff for the version history */
const diff=(a,b)=>{const X=a.split(/(\s+)/),Y=b.split(/(\s+)/),n=X.length,m=Y.length,T=Array.from({length:n+1},()=>new Uint16Array(m+1));for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)T[i][j]=X[i]===Y[j]?T[i+1][j+1]+1:Math.max(T[i+1][j],T[i][j+1]);const o=[],p=(k,s)=>{const l=o[o.length-1];if(l&&l[0]===k)l[1]+=s;else o.push([k,s])};let i=0,j=0;while(i<n||j<m){if(i<n&&j<m&&X[i]===Y[j]){p('=',X[i]);i++;j++}else if(i<n&&(j>=m||T[i+1][j]>=T[i][j+1])){p('-',X[i]);i++}else{p('+',Y[j]);j++}}return o};
const meet=(n,t=TODAY)=>{const o=[];for(let d=t;o.length<n;d=o[o.length-1]+1)o.push(thu(d));return o};
const hm=h=>{const x=Math.floor(h)%12||12,m=h%1?':30':'';return x+m+(h<12?' a.m.':' p.m.')},WD=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const TYPE=[['Pothole or street damage','Public Works',3],['Street light out','Public Works',5],['Tall weeds or junk','Community Development',10],['Building work without a permit','Community Development',5],['Park or playground','Parks and Recreation',5],['Something else','City Hall',5]];
/* target day for an answer: working days */
const due=(d,k)=>{while(k){d++;if(wd(d)%6)k--}return d};
const J=(id,x,p,n,ty,d,s,who)=>({id,x,p,n,ty,d,s,who,due:due(d,TYPE[ty][2]),dept:TYPE[ty][1]});
const REQ=[J('AR-1048','Deep pothole in the right lane, about two feet wide','Maple Lane near No. 14','Dana Ruiz',0,0,'New',''),J('AR-1047','Street light has been dark since Sunday','Birch Street at Third','Ken Ostrow',1,4,'New',''),J('AR-1046','Couch and mattresses left on the sidewalk','Cedar Court 3','Lila Moss',2,3,'In progress','Dale'),J('AR-1045','Swing chain is broken at the small playground','Arnold City Park','Priti Anand',4,3,'In progress','Rosa'),J('AR-1044','Curb broken by a truck','Oak Ridge Drive 220','Tom Whitlock',0,-5,'In progress','Dale'),J('AR-1043','Sign down after the storm','Elm Street at Ninth','Grace Lund',0,-6,'Closed','Dale')];
const PEOPLE={wes:{n:'Wes Calder',r:'Editor',d:'Parks and Recreation',i:'WC',can:['edit']},cleo:{n:'Cleo Hart',r:'Publisher',d:'Communications',i:'CH',can:['edit','publish','alert','team']},al:{n:'Al Novak',r:'Service manager',d:'Public Works',i:'AN',can:['alert','request']}};
const DRAFTS={rec:{t:SV.rec.t,sum:SV.rec.sum,st:'review',by:'wes',at:'Today, 9:40 a.m.',body:SV.rec.body+`

## Lap swimming
PRIOR TO arrival, patrons shall reserve a lane at the front desk between the hours of 5:30 a.m. and 9 a.m. For details click here: arnoldmo.org/pool-2019`},pets:{t:SV.pets.t,sum:SV.pets.sum,st:'draft',by:'wes',at:'Yesterday, 3:15 p.m.',body:SV.pets.body+`

## Lost pets
Call City Hall if you find a dog or a cat. Tell us the place and the color of the collar.`}};
/* next review day: every page has an owner and a date */
const REV={trash:85,snow:-7,shed:40,move:120,pets:60,bills:150,power:96,report:110,park:33,rec:24,hall:180,ticket:-2,work:75};
const DAYS=[212,240,265,198,120,96,188,231,254,310,402,288,341,376],SEEK=[['trash pickup',214],['snow plow',187],['shed permit',96],['rec center hours',91],['council meeting',58]],MISS=[['christmas tree pickup',23],['fireworks',9]];
const ALERT={ty:'Winter weather',t:'Snow is expected tonight. Please park in your driveway, so plows can clear the street.',k:'snow',end:TODAY+1};
const LOG=[['Today, 9:40 a.m.','Wes Calder','Submitted “Recreation Center” for approval'],['Today, 8:55 a.m.','Al Novak','Published alert “Winter weather”'],['Today, 8:30 a.m.','Dale Pruitt','Closed request AR-1043'],['Yesterday, 4:05 p.m.','Cleo Hart','Published “Snow removal”, version 4'],['Yesterday, 3:15 p.m.','Wes Calder','Saved a draft of “Pets and registration”'],['January 4, 11:20 a.m.','Cleo Hart','Changed the role of Rosa Beltran to Editor']];
/* everything the visitor changes stays in this browser */
const P='ar2-',get=(k,d)=>{try{const v=localStorage.getItem(P+k);return v===null?d:JSON.parse(v)}catch{return d}},set=(k,v)=>{try{localStorage.setItem(P+k,JSON.stringify(v))}catch{}},reset=()=>{try{for(const k of Object.keys(localStorage))if(k.startsWith(P))localStorage.removeItem(k)}catch{}};
const live=k=>({...SV[k],...get('pub',{})[k]});
g.AR={mk,D,day,dayy,md,mdy,wd,iso,TODAY,NOW,CAT,SV,A,AK,TOP,DEPTS,BOARDS,find,trash,HOL,road,shed,pav,thu,meet,HRS,hm,WD,fee,check,easy,grade,diff,md2,esc,TYPE,due,REQ,PEOPLE,DRAFTS,REV,DAYS,SEEK,MISS,ALERT,LOG,get,set,reset,live};
