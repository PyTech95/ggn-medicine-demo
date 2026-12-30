import re
N='layout-dashboard scan-barcode clipboard-list hand-coins boxes users receipt-text chart-column shield-check flag shirt printer camera pencil-ruler arrow-right chevron-left chevron-right plus minus x check search log-out rotate-ccw triangle-alert circle-check circle-alert wifi wifi-off cloud-upload copy truck store phone upload languages play map-pin clock calendar-days banknote smartphone landmark arrow-right-left fuel zap spray-can wallet message-square-text lock image trash-2 file-check'.split()
o='<svg xmlns="http://www.w3.org/2000/svg">'
for n in N:
    s=open(f'/tmp/lu/package/icons/{n}.svg').read();b=re.sub(r'\s+',' ',re.search(r'<svg[^>]*>(.*)</svg>',s,re.S)[1]).strip()
    o+=f'<symbol id="{n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{b}</symbol>'
open('/home/user/gs/public/icons.svg','w').write(o+'</svg>');print(len(N))
