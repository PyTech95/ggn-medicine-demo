import json,math
K=dict(Uttarkashi='utk',Chamoli='cha',Rudraprayag='rud',**{'Tehri Garhwal':'teh','Dehradun':'deh','Pauri Garhwal':'pau','Haridwar':'har','Pithoragarh':'pit','Bageshwar':'bag','Almora':'alm','Champawat':'cpt','Nainital':'nai','Udham Singh Nagar':'usn'})
d=json.load(open('/tmp/geo/a.json'));A=[p for f in d['features'] for r in f['geometry']['coordinates'] for p in r]
x0=min(p[0] for p in A);x1=max(p[0] for p in A);y1=max(p[1] for p in A);y0=min(p[1] for p in A);c=math.cos(math.radians(30));S=700/((x1-x0)*c);H=(y1-y0)*S;print(H)
X=lambda p:(round((p[0]-x0)*c*S+5,1),round((y1-p[1])*S+5,1));o={}
def ins(x,y,P):
    r=False
    for (a,b),(e,f) in zip(P,P[1:]+P[:1]):
        if (b>y)!=(f>y) and x<(e-a)*(y-b)/(f-b)+a:r=not r
    return r
def dist(x,y,P):
    m=1e9
    for (a,b),(e,f) in zip(P,P[1:]+P[:1]):
        L=(e-a)**2+(f-b)**2;t=0 if L==0 else max(0,min(1,((x-a)*(e-a)+(y-b)*(f-b))/L));m=min(m,math.hypot(x-a-t*(e-a),y-b-t*(f-b)))
    return m
for f in d['features']:
    P=[X(p) for p in f['geometry']['coordinates'][0]];b=(0,0,0)
    xs=[p[0] for p in P];ys=[p[1] for p in P]
    for i in range(40):
        for j in range(40):
            x=min(xs)+(max(xs)-min(xs))*i/39;y=min(ys)+(max(ys)-min(ys))*j/39
            if ins(x,y,P):
                q=dist(x,y,P)
                if q>b[0]:b=(q,x,y)
    o[K[f['properties']['district']]]=['M'+'L'.join(f'{x} {y}' for x,y in P)+'Z',round(b[1]),round(b[2])];print(K[f['properties']['district']],[round(v) for v in b])
open('public/map.js','w').write('window.MAP='+json.dumps({'w':710,'h':round(H+10),'d':o},separators=(',',':'))+';')
