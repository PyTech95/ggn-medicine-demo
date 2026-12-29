/* The rules of costume hire. No page code here, so node can test it. */
(g=>{const ms=d=>Date.parse(d+'T00:00:00Z'),addD=(d,n)=>new Date(ms(d)+n*864e5).toISOString().slice(0,10),wd=d=>new Date(ms(d)).getUTCDay(),dif=(a,b)=>Math.round((ms(b)-ms(a))/864e5);
const WD=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],MO=['January','February','March','April','May','June','July','August','September','October','November','December'],ds=d=>`${+d.slice(8)} ${MO[+d.slice(5,7)-1]}`,dl=d=>`${WD[wd(d)]} ${ds(d)}`;
const NOW='2027-03-01',gbp=n=>'£'+(Number.isInteger(n)?n:n.toFixed(2));
/* the twelve examples: id, name, year, chest up to (inches), fee for the first week (example), place on the rail */
const C=[['regency','Ball dress','1811',36,14,'A1'],['tudor','Court gown','1536',38,28,'A2'],['bustle','Bustle dress','1875',36,24,'A4'],['hussar','Hussar uniform','1815',42,26,'C1'],['gown12','Evening gown and hat','1912',38,22,'A6'],['great','Army greatcoat','1916',46,18,'C3'],['flapper','Beaded party dress','1926',36,20,'B1'],['tails','Evening tails','1934',42,24,'C5'],['day43','Day dress and hat','1943',40,12,'B2'],['swing','Swing dress','1955',36,14,'B3'],['mod66','Mini dress','1966',34,10,'B5'],['dame','Pantomime dame','Panto',50,30,'D1']].map(([id,n,y,c,f,r])=>({id,n,y,c,f,r}));
const by=id=>C.find(x=>x.id===id),fits=(id,ch)=>!ch||(ch<=by(id).c&&ch>by(id).c-5);
/* Monday to Monday: out on the Monday on or before the first day, back on the Monday after the last day */
const mon=d=>addD(d,-((wd(d)+6)%7)),hire=(a,b)=>{const o=mon(a),k=addD(mon(b),7);return{o,k,w:dif(o,k)/7}};
/* second and later weeks at half price; the deposit is the same as the total */
const cost=(ids,w)=>{const f=ids.reduce((s,i)=>s+by(i).f,0),t=f+f*.5*(w-1);return{f,t,dep:t}};
const clash=(id,o,k,B)=>B.find(b=>b.i.includes(id)&&o<b.k&&b.o<k),next=(id,o,w,B)=>{for(let i=1;i<60;i++){const x=addD(o,7*i);if(!clash(id,x,addD(x,7*w),B))return x}return''};
const code=n=>{const a='ACDEFGHJKLMNPQRTUVWXY34679';let x=(n*51749+90121)%456976,s='';for(let i=0;i<4;i++){s+=a[x%26];x=Math.floor(x/26)+7}return s};
/* made-up hires */
const SEED=[{c:'K7RA',h:'Fernhill Players',o:'2027-02-22',k:'2027-03-01',i:['tails','gown12'],out:1},{c:'M4TE',h:'Orla Finch',o:'2027-02-15',k:'2027-03-01',i:['flapper'],out:1},{c:'W9DN',h:'Millbank School drama club',o:'2027-03-01',k:'2027-03-15',i:['regency','bustle']},{c:'P3LX',h:'Harbour Lights Musical Society',o:'2027-03-08',k:'2027-03-22',i:['hussar','great'],v:'2027-03-03',ask:1},{c:'T6HQ',h:'Tom Averill',o:'2027-03-22',k:'2027-03-29',i:['swing'],v:'2027-03-10',ask:1}];
const VIS=['2027-03-03','2027-03-08','2027-03-10','2027-03-17','2027-03-22'],OWN={n:'Our spring show',a:'2027-04-13',b:'2027-04-17'};
g.CH={addD,wd,dif,ds,dl,NOW,gbp,C,by,fits,mon,hire,cost,clash,next,code,SEED,VIS,OWN};if(typeof module!=='undefined')module.exports=g.CH})(typeof window!=='undefined'?window:globalThis);
