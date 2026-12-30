import re
N='layout-dashboard calendar-check target stamp laptop hand-heart files scroll-text shield-check circle-alert file-check scale plus git-compare check x paperclip history search blocks rotate-ccw arrow-right chevron-left play file-text'.split()
o=[]
for n in N:
    s=open(f'/tmp/lu/package/icons/{n}.svg').read();b=re.search(r'<svg[^>]*>(.*)</svg>',s,re.S)[1];b=re.sub(r'\s+',' ',b).strip()
    o.append(f'<symbol id="{n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">{b}</symbol>')
open('/home/user/vc/public/icons.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg">'+''.join(o)+'</svg>')
