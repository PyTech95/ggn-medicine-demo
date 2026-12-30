import re
b=open('src/build.cjs').read()
m=re.search(r'<svg viewBox="0 0 40 40" aria-hidden="true">(.*?)</svg>',b).group(1).replace('fill="#0e4a52"','fill="#1b7280"')
open('public/icon.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'+m+'</svg>')
b=b.replace("link lock'","link lock heading pilcrow list list-ordered arrow-up'");open('src/build.cjs','w').write(b)
p='public/admin.js';s=open(p).read()
i=s.index('<div class="f" style="margin:0"><label for="eb">');j=s.index('</div></div></section><section class="pn"><header><div class="tabs" role="tablist"')
s=s[:i]+'<div class="f" style="margin:0"><b id="bl">Content</b><div id="bs" role="group" aria-labelledby="bl">${blocks(parse(x.body),ro)}</div>${ro?"":`<div class="row ad"><span class="sm">Add</span>${Object.entries(BT).map(([y,[t,c]])=>`<button type="button" class="btn g" data-add="${y}">${i(c)}${t}</button>`).join("")}</div>`}</div>'+s[j+6:]
s=s.replace("/* editor */","""/* editor: a page is a stack of plain blocks */
const BT={h:['Heading','heading'],p:['Text','pilcrow'],ul:['List','list'],ol:['Steps','list-ordered']};
const parse=t=>{const o=[];for(const r of t.split('\\n')){const s=r.trim(),l=o[o.length-1];let m;if(!s){if(l)l.z=1;continue}const[y,v]=(m=/^## (.+)/.exec(s))?['h',m[1]]:(m=/^- (.+)/.exec(s))?['ul',m[1]]:(m=/^\\d+\\. (.+)/.exec(s))?['ol',m[1]]:['p',s];if(l&&l.y===y&&y!=='h'&&!l.z)l.v+='\\n'+v;else o.push({y,v})}return o};
const join=B=>B.map(({y,v})=>{const L=v.split('\\n').map(x=>x.trim()).filter(Boolean);return y==='h'?(L.length?'## '+L.join(' '):''):y==='p'?L.join('\\n'):L.map((x,n)=>(y==='ul'?'- ':n+1+'. ')+x).join('\\n')}).reduce((a,s,n)=>s?a+(a?(B[n-1]?.y==='h'?'\\n':'\\n\\n'):'')+s:a,'');
const blocks=(B,ro)=>B.map(({y,v},n)=>`<div class="bk" data-y="${y}"><div class="bh">${i(BT[y][1])}<label for="b${n}">${BT[y][0]}</label>${y==='ul'||y==='ol'?'<span class="sm">one item per line</span>':''}${ro?'':`<button type="button" class="ic" data-up="${n}" aria-label="Move ${BT[y][0].toLowerCase()} ${n+1} up"${n?'':' disabled'}>${i('arrow-up')}</button><button type="button" class="ic" data-out="${n}" aria-label="Remove ${BT[y][0].toLowerCase()} ${n+1}">${i('trash-2')}</button>`}</div><textarea id="b${n}" rows="${y==='h'?1:Math.max(2,v.split('\\n').reduce((a,l)=>a+Math.ceil(Math.max(1,l.length)/68),0))}"${ro?' readonly':''}>${esc(v)}</textarea></div>`).join('');
const read=()=>$$('.bk').map(b=>({y:b.dataset.y,v:$('textarea',b).value})),reb=(B,f)=>{$('#bs').innerHTML=blocks(B);side(route()[1]);const t=$('#b'+f);t&&t.focus()};
""")
s=s.replace("body:f.body.value.trim()","body:join(read())").replace("ro=$('#eb').readOnly","ro=$('#et').readOnly").replace("f.body.value=M.easy(f.body.value);side(k)","$('#bs').innerHTML=blocks(parse(M.easy(join(read()))));side(k)")
s=s.replace("if(d.r)dlg(d.r);","if(d.r)dlg(d.r);if(d.add){const B=read();B.push({y:d.add,v:''});reb(B,B.length-1)}if(d.up){const B=read(),n=+d.up;[B[n-1],B[n]]=[B[n],B[n-1]];reb(B,n-1)}if(d.out){reb(read().filter((_,n)=>n!==+d.out),Math.max(0,d.out-1))}")
open(p,'w').write(s)
c=open('public/admin.css').read()
c=c.replace("[readonly]{",".bk{border:1px solid #a9b5b2;border-radius:var(--r);margin-bottom:10px;background:#fff}.bk textarea{border:0;border-radius:0 0 var(--r) var(--r);min-height:0;resize:none;field-sizing:content;display:block;padding-top:4px}.bk[data-y=h] textarea{font-weight:600;font-size:18px}.bk:focus-within{border-color:#1b7a88;box-shadow:0 0 0 1px #1b7a88}.bk textarea:focus-visible{outline:0}.bh{display:flex;gap:8px;align-items:center;padding:6px 8px 0 12px;color:var(--mut);font-size:13.500px;min-height:36px}.bh .i{width:16px;height:16px}.bh .ic:first-of-type{margin-left:auto}.ic{width:32px;height:32px;display:grid;place-items:center;border:0;background:none;border-radius:4px;cursor:pointer;color:var(--mut)}.ic:hover{background:var(--stone);color:var(--ink)}.ic:disabled{opacity:.35;cursor:default}.ad{margin-top:14px}[readonly]{",1)
open('public/admin.css','w').write(c)
