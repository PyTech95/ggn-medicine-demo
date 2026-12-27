/* Working parts with no page in them, so they can be tested on their own. */
const MN={};(()=>{
const fold=MN.fold=s=>String(s??'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ø/g,'o').replace(/æ/g,'ae').replace(/[’']/g,'');
const STOP=new Set('a an and at by for from in into is it of on or our that the their to was were what where which who with my old photo photos picture pictures'.split(' '));
const stem=MN.stem=w=>w.length>4?w.replace(/ies$/,'y').replace(/(ch|sh|x|ss)es$/,'$1').replace(/(?<=[^s])s$/,'').replace(/ing$/,''):w.replace(/^skis$/,'ski');
const RAW={},toks=MN.toks=s=>fold(s).split(/[^a-z0-9]+/).filter(w=>w&&!STOP.has(w)).map(w=>{const t=stem(w);RAW[t]??=w;return t});
/* Words visitors use, and words catalogers use */
const SYN=[['quilt','coverlet','blanket','bedding'],['sled','sleigh','toboggan'],['vet','veterinary','veterinarian','animal'],['doctor','medical','medicine','physician'],['train','railroad','railway','depot'],['skate','skat'],['telephone','phone'],['pot','kettle','coffeepot'],['lamp','lantern','light'],['school','classroom','teacher'],['farm','agriculture','agricultural'],['fish','decoy','spear'],['norwegian','norway','rosemal','rosemaled'],['swedish','sweden'],['lumber','log','logger','sawmill','timber'],['cow','cattle','dairy','milk'],['clothes','clothing','dress','garment'],['boat','steamboat','canoe'],['vote','voting','ballot','election'],['music','band','instrument']].map(g=>g.map(stem));
const near=MN.near=(a,b)=>{if(a===b)return 0;if(Math.abs(a.length-b.length)>2)return 9;const d=[...Array(a.length+1)].map((_,i)=>[i]);for(let j=1;j<=b.length;j++)d[0][j]=j;for(let i=1;i<=a.length;i++)for(let j=1;j<=b.length;j++){d[i][j]=Math.min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]!==b[j-1]));if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])d[i][j]=Math.min(d[i][j],d[i-2][j-2]+1)}return d[a.length][b.length]};
const F=[['t','title',10],['ty','type',6],['p','people and makers',7],['pl','place',6],['m','material',4],['ac','accession number',9],['d','description',3]];
MN.index=(L,get)=>L.map(i=>({i,f:F.map(([k])=>toks(get(i,k)))}));
MN.search=(X,q)=>{const Q=[...new Set(toks(q))];if(!Q.length)return X.map(x=>({i:x.i,s:0,why:[]}));const R=[],TY=Object.fromEntries(fold(q).split(/[^a-z0-9]+/).map(w=>[stem(w),w])),SP=new Set(Q.filter(w=>!X.some(x=>x.f.some(T=>T.some(t=>t.startsWith(w))))));/* SP: only a word nobody uses is taken for a slip */
 for(const x of X){let s=0,hit=0;const why=[];for(const w of Q){const g=SYN.find(g=>g.includes(w));let b=0,y='';x.f.forEach((T,k)=>{for(const t of T){let v=0,h=0;if(t===w)v=1;else if(g&&g.includes(t)){v=.7;h=1}else if(w.length>2&&t.startsWith(w))v=.75;else if(SP.has(w)&&w.length>3&&t.length>3&&!/\d/.test(w+t)&&near(w,t)<=(w.length>6?2:1)){v=.55;h=1}v*=F[k][2];if(v>b){b=v;y=[TY[w]||w,h?RAW[t]:'',F[k][1]]}}});if(b){hit++;s+=b;why.push(y)}}
  if(hit===Q.length)R.push({i:x.i,s,why})}
 return R.sort((a,b)=>b.s-a.s)};
/* When nothing matches: the closest word that is in the catalog */
MN.suggest=(X,q)=>{const V=MN._v||(MN._v=[...new Set(X.flatMap(x=>x.f.flat()))]);return toks(q).map(w=>V.includes(w)?w:V.map(v=>[near(w,v),v]).sort((a,b)=>a[0]-b[0]).filter(v=>v[0]<=3)[0]?.[1]||'').filter(Boolean).join(' ')};
/* Filters. Each group counts what you would get if you ticked it, with the other groups still on. */
MN.filter=(L,sel,val,skip)=>L.filter(r=>Object.entries(sel).every(([k,v])=>k===skip||!v.length||[].concat(val(r.i,k)).some(x=>v.includes(String(x)))));
MN.facet=(L,sel,val,k)=>{const n={};MN.filter(L,sel,val,k).forEach(r=>[].concat(val(r.i,k)).forEach(x=>{if(x!==''&&x!=null)n[x]=(n[x]||0)+1}));return Object.entries(n).sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:1))};
/* Advanced search: rows of field, rule, value. And / or between them. */
const has=(v,x)=>{const T=toks([].concat(v).join(' '));return toks(x).every(w=>T.some(t=>t===w||(w.length>2&&t.startsWith(w))))};
const RULE=MN.RULE={has:['has the words',has],is:['is exactly',(v,x)=>[].concat(v).some(y=>fold(y)===fold(x).trim())],not:['does not have',(v,x)=>!has(v,x)],from:['in or after',(v,x)=>Math.max(...[].concat(v).filter(Number))>=+x],to:['in or before',(v,x)=>Math.min(...[].concat(v).filter(Number))<=+x],none:['is empty',v=>![].concat(v).join('').trim()]};
MN.adv=(L,rows,any,get)=>{const R=rows.filter(r=>r.r==='none'||String(r.v).trim());return R.length?L.filter(o=>R[any?'some':'every'](r=>RULE[r.r][1](get(o,r.f),r.v))):[]};
MN.csv=L=>L.map(r=>r.map(x=>/[",\n]/.test(x=String(x??''))?'"'+x.replace(/"/g,'""')+'"':x).join(',')).join('\n');
/* Words for a picture: what a screen reader user would ask us to fix */
MN.alt=(a,o)=>{const E=[];a=String(a||'').trim();if(!a)return['Nothing is written yet.'];if(a.length<20)E.push('Too short to picture it. Say what it looks like.');if(a.length>250)E.push('Long. Move the history to the description.');if(/^(an? )?(image|photo|picture|photograph) of/i.test(a))E.push('Leave out “'+a.match(/^(an? )?\w+ of/i)[0].toLowerCase()+'”. Screen readers already say it is an image.');if(/\.(jpe?g|png|tiff?)$|^\w+_\d+$/i.test(a))E.push('This is a file name, not a description.');if(o&&fold(a)===fold(o))E.push('This only repeats the title.');return E};
const lum=h=>{const c=[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return.2126*c[0]+.7152*c[1]+.0722*c[2]};
MN.contrast=(a,b)=>{const[x,y]=[lum(a),lum(b)].sort((m,n)=>n-m);return Math.floor((x+.05)/(y+.05)*100)/100};
/* Who gets in. Nobody meets a robot question. */
MN.gate=(v,R)=>{if(v.kind==='engine')return v.real?['in','A search engine that proves who it is reads every public page.']:['stop','It says it is a search engine, but its address does not belong to one.'];if(v.kind==='bulk')return R.bulk==='stop'?['stop','Bulk collectors are turned away by your rule.']:['slow',`Bulk collectors get ${R.slow} pages a minute.`];if(v.rpm>R.person*(v.shared?R.shared:1))return['slow',`Faster than ${R.person*(v.shared?R.shared:1)} pages a minute, so the next pages wait a moment. No question is asked.`];return['in',v.shared?'Many people behind one address, such as a school, get more room.':'A person reading at a normal pace.']};
MN.sitemap=(U,P)=>'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+P.map(([p,d])=>`  <url><loc>${(U+p).replace(/&/g,'&amp;')}</loc><lastmod>${d}</lastmod></url>`).join('\n')+'\n</urlset>';
MN.cite=(o,c,u,f)=>f==='mla'?`“${o.t}.” ${o.when}, ${c}, ${o.ac}. MNCollections, ${u}.`:f==='wiki'?`{{cite web |title=${o.t} |url=${u} |publisher=${c} |id=${o.ac}}}`:`${o.t}, ${o.when}. ${o.ac}. ${c}. ${u}`;
if(typeof module!=='undefined')module.exports=MN})();
