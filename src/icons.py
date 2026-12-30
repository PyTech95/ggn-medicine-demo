import re
N='menu x search languages newspaper log-in log-out arrow-right arrow-left chevron-left chevron-right clock map-pin share-2 copy type volume-2 play zoom-in zoom-out download printer check plus minus sun layout-dashboard inbox file-text pencil-line sparkles send undo-2 calendar-clock megaphone chart-column users shield-check rotate-ccw wifi wifi-off cloud-upload triangle-alert circle-check circle-alert image camera video message-circle message-square-text thumbs-up briefcase house graduation-cap crown indian-rupee eye captions list-checks radio trash-2 landmark mountain sprout trophy bell'.split()
o='<svg xmlns="http://www.w3.org/2000/svg">'
for n in N:
    s=open(f'/tmp/lu/package/icons/{n}.svg').read();b=re.sub(r'\s+',' ',re.search(r'<svg[^>]*>(.*)</svg>',s,re.S)[1]).strip()
    o+=f'<symbol id="{n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{b}</symbol>'
open('/home/user/dk/public/icons.svg','w').write(o+'</svg>');print(len(N))
