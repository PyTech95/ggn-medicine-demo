import glob
from PIL import Image
S=dict(hills='46baad11 68fe81d9 ecb121a1 bb710d59 5a1614f4 a131d72f',field='d4453a9a 908bd427 676834b9 081ed203 619a75b9 b120c28d',loom='b2bdc52d d246bcd6 e6c34103 b941d69c 1c629535 2925cd57',water='ff2c8852 75f4cea5 1865c5a3 5f960ce3 77ec61a2 5c4d7fc7',desk='a2af44c9 ea204209 bd340209 cce6dd56 29719ece 6cb9975a')
sh=Image.new('RGB',(1440,540))
for i,(k,v) in enumerate(S.items()):
    im=Image.new('RGB',(1920,1080));p=[(0,642),(960,642),(0,0),(960,0),(0,438),(960,438)]
    f=[Image.open(glob.glob('/tmp/claude-tool-results/*/*-'+h+'.png')[0]).convert('RGB') for h in v.split()]
    for a,xy in zip([f[4],f[5],f[0],f[1],f[2],f[3]],p): im.paste(a.crop((0,0,960,436)) if xy[1]!=642 else a,xy)
    im.paste(im.crop((0,435,1920,436)),(0,436)); im.paste(im.crop((0,438,1920,439)),(0,437))
    im=im.crop((0,0,1920,1076))
    if k=='desk': im=im.crop((420,400,1920,1076))
    for w in (1920,960):
        w2=min(w,im.width);im.resize((w2,round(w2*im.height/im.width)),Image.LANCZOS).save(f'public/img/{k}-{w}.webp',quality=80,method=6)
    print(k,im.size)
    sh.paste(im.resize((480,round(480*im.height/im.width))),((i%3)*480,(i//3)*270))
sh.save('/tmp/ph/sheet56.jpg',quality=88)
