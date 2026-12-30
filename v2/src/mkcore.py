o=open('/home/user/ar/public/core.js').read()
def between(a,b):
    i=o.index(a);return o[i:o.index(b,i)]
dates=between("const Y0=","/* title, office")
search=between("const STOP=","/* the text check")
chk=between("/* the text check","const REQ=")
chk=chk.replace("patrons:'visitors',residents:'you',","patrons:'visitors',").replace("'“Click here” says nothing to a blind reader. Name the thing'","'“Click here” means nothing to a screen reader. Name the destination'").replace("This page does not exist: ","Broken link: ").replace("Capital letters are hard to read: ","Avoid capitals: ").replace("One sentence has ${n} words. Make two of it","A sentence runs to ${n} words. Aim for 20 or fewer").replace("There is no answer yet","The page has no content").replace("say “${HARD[h]}”","try “${HARD[h]}”")
import re as _r
i=chk.index("return r.replace(/(^|[.!?]");j=chk.index("};",i)
chk=chk[:i]+"return r.replace(/([ap]\\.m\\.)\\./g,'$1').replace(/(^|\\n|(?<!\\b[ap]\\.m)[.!?]\\s+)([a-z])/g,(m,a,b)=>a+b.toUpperCase())"+chk[j:]
chk=chk.replace("sent=t=>t.replace(","sent=t=>t.replace(/^## .*$/gm,'').replace(/^(- |\\d+\\. )(.*?)[.!?]?$/gm,'$2.').replace(/:$/gm,'.').replace(/\\b([ap])\\.m\\.(?=\\s+[A-Z]|\\s*$)/gm,'$1m.').replace(")
head=open('/home/user/ar2/src/data.js').read();tail=open('/home/user/ar2/src/tail.js').read()
open('/home/user/ar2/public/core.js','w').write("/* City of Arnold website concept by PyTech Digital. City facts: arnoldmo.org, read December 30, 2026. People, requests, drafts, alerts and figures are sample data. */\n(g=>{'use strict';\n"+dates+head+search+chk+tail+"})(typeof window==='undefined'?globalThis:window);\n")
