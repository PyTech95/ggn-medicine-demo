import json,math,ephem
o=ephem.Observer();o.lat='39.676';o.lon='-104.953';o.elevation=1640;o.pressure=0;o.date='2027/1/17 3:00'
lst=float(o.sidereal_time());la=float(o.lat)
def aa(ra,de):
    ra=math.radians(ra);de=math.radians(de);h=lst-ra
    alt=math.asin(math.sin(de)*math.sin(la)+math.cos(de)*math.cos(la)*math.cos(h));az=math.atan2(-math.sin(h)*math.cos(de),math.sin(de)*math.cos(la)-math.cos(de)*math.sin(la)*math.cos(h));return math.degrees(alt),math.degrees(az)%360
D='dc/package/data/';S=[]
for f in json.load(open(D+'stars.6.json'))['features']:
    m=f['properties']['mag']
    if m>5.3:continue
    a,z=aa(*f['geometry']['coordinates'])
    if a>-1:S.append([round(a,1),round(z,1),round(m,1),round(float(f['properties']['bv'] or .5),1)])
L=[]
for f in json.load(open(D+'constellations.lines.json'))['features']:
    for l in f['geometry']['coordinates']:
        P=[aa(*p) for p in l]
        if min(p[0] for p in P)>2:L.append([round(v,1) for p in P for v in p])
g=aa(192.859,27.128);print(len(S),len(L),'pole',g,'sirius',aa(101.287,-16.716))
json.dump({'s':[v for s in S for v in s],'l':L},open('../src/sky.json','w'),separators=(',',':'))
