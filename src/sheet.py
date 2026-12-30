import sys
from PIL import Image
o,c,*f=sys.argv[1:];c=int(c);I=[Image.open(x).convert('RGB') for x in f];w=1900//c;R=[i.resize((w,round(w*i.height/i.width)),Image.LANCZOS) for i in I]
rows=[R[k:k+c] for k in range(0,len(R),c)];H=sum(max(i.height for i in r) for r in rows);s=Image.new('RGB',(w*c,H),'white');y=0
for r in rows:
    for n,i in enumerate(r): s.paste(i,(n*w,y))
    y+=max(i.height for i in r)
s.save(o,quality=88)
