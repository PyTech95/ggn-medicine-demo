from PIL import Image
import sys
d,w,c,out,*ns=sys.argv[1:];w=int(w);c=int(c)
im=[Image.open(f'{d}/{n}.png').convert('RGB') for n in ns];im=[i.resize((w,int(i.height*w/i.width))) for i in im]
rows=[im[i:i+c] for i in range(0,len(im),c)];s=Image.new('RGB',((w+10)*c,sum(max(i.height for i in r)+10 for r in rows)),'#888');y=0
for r in rows:
    for k,i in enumerate(r):s.paste(i,(k*(w+10),y))
    y+=max(i.height for i in r)+10
s.save(out)
