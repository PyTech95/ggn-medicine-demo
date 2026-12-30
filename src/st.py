import glob
from PIL import Image
S=dict(shop='8ee17450',shirt='ab756521',grad='9f25355c',paper='610da44c',wed='0c9c05c4')
for k,h in S.items():
    im=Image.open(glob.glob('/tmp/claude-tool-results/*/*-'+h+'.png')[0]).convert('RGB')
    for w in (1344,768):
        im.resize((w,round(w*756/1344)),Image.LANCZOS).save(f'public/img/{k}-{w}.webp',quality=82,method=6)
    print(k,im.size)
