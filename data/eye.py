import numpy as np,json,math
from PIL import Image,ImageFilter
N=640;O='../public/art/';y,x=np.mgrid[0:N,0:N];u=(x+.5-N/2)/(N/2);v=-(y+.5-N/2)/(N/2);R=np.hypot(u,v);rg=np.random.default_rng(5)
def noise(sc,seed,oc=5):
    r=np.random.default_rng(seed);o=np.zeros((N,N));a=1;t=0
    for k in range(oc):
        n=int(sc*2**k)+2;g=Image.fromarray(r.random((n,n)).astype('f4'));o+=a*np.asarray(g.resize((N,N),Image.BICUBIC));t+=a;a*=.55
    return o/t
def star(img,px,py,m,c=(1,1,1),k=1):
    d=((u-px)**2+(v-py)**2)*(N/2)**2;s=max(.95,2.7-.2*m)*k;b=min(3,10**(-.13*(m-5.6)))
    img+=(b*np.exp(-d/(2*s*s))+.10*b*np.exp(-d/(2*(s*4)**2))*(m<6))[...,None]*np.array(c)
def bvc(b):b=max(-.3,min(1.6,b));return (1,.93,.86) if b>.9 else (1,.97,.93) if b>.4 else (.86,.92,1)
def save(n,img,bg=(.012,.016,.028)):
    img=img+np.array(bg);e=np.clip((1-R)*N/2/3,0,1)[...,None];img=np.clip(img,0,1)*e;Image.fromarray((img**(1/1.0)*255).astype('u1')).save(O+n+'.webp',quality=84)
S=[(f['geometry']['coordinates'],f['properties']) for f in json.load(open('dc/package/data/stars.8.json'))['features']]
def field(img,ra,de,fov,rot=0,mk=8.2):
    for (r,d),p in S:
        dx=((r-ra+180)%360-180)*math.cos(math.radians(de));dy=d-de
        if math.hypot(dx,dy)<fov/2:star(img,-dx/(fov/2),dy/(fov/2),p['mag'],bvc(float(p['bv'] or .4)))
def dust(img,n,seed,lo=8,hi=11):
    r=np.random.default_rng(seed)
    for _ in range(n):
        a=r.random()*6.28;q=math.sqrt(r.random());star(img,q*math.cos(a),q*math.sin(a),lo+(hi-lo)*r.random()**.4,(.95,.97,1))
# Moon, 64 per cent lit, field one degree
T=np.asarray(Image.open('tex/moon.jpg').convert('L')).astype('f4')/255;H,W=T.shape;rm=.53;mx,my=u/rm,v/rm;r2=mx**2+my**2;z=np.sqrt(np.clip(1-r2,0,1))
lon=np.arctan2(mx,z);lat=np.arcsin(np.clip(my,-1,1));tx=(lon/(2*np.pi)+.5)*(W-1);ty=(.5-lat/np.pi)*(H-1)
def smp(a,X,Y):
    i=np.clip(X.astype(int),0,W-2);j=np.clip(Y.astype(int),0,H-2);f=X-i;g=Y-j;return (a[j,i]*(1-f)+a[j,i+1]*f)*(1-g)+(a[j+1,i]*(1-f)+a[j+1,i+1]*f)*g
t=smp(T,tx,ty);low=np.asarray(Image.fromarray((T*255).astype('u1')).filter(ImageFilter.GaussianBlur(9))).astype('f4')/255;det=T-low;gx=smp(np.gradient(det,axis=1),tx,ty)
ph=math.radians(180-2*math.degrees(math.asin(math.sqrt(1-.64))));sa=math.pi-2*math.acos(math.sqrt(.64));sa=2*math.acos(math.sqrt(.64));sx,sz=math.sin(sa),math.cos(sa)
l=mx*sx+z*sz;sh=np.clip(l*1.0,0,1)**.62*np.clip(1-7.5*gx*(1-np.clip(l,0,1))*1.0,.35,1.7);m=(r2<1)
img=np.zeros((N,N,3));img+=(np.clip(t*1.55-.05,0,1)*sh*m*np.clip((1-np.sqrt(r2))*rm*N/2,0,1))[...,None]*np.array([1,.975,.93]);img+=(.018*t*m)[...,None];save('moon',img)
# Saturn, drawn larger. Rings open 6.8 degrees
img=np.zeros((N,N,3));a=math.radians(-14);X=u*math.cos(a)+v*math.sin(a);Y=-u*math.sin(a)+v*math.cos(a);rs=.225;B=math.sin(math.radians(6.8))
ry=Y/B;rr=np.hypot(X,ry)/rs;ring=np.where((rr>1.24)&(rr<2.27),1,0.)*np.interp(rr,[1.24,1.5,1.53,1.94,1.955,2.02,2.035,2.27],[.18,.30,.8,.95,.03,.03,.62,.5]);
AA=ring;gl=np.hypot(X,Y/.905)/rs;la=np.arcsin(np.clip(Y/.905/rs,-1,1));band=.86+.07*np.sin(la*9+.5)+.05*np.sin(la*21);gc=(band*np.clip(1-gl**2,0,1)**.28)[...,None]*np.array([1,.90,.68]);gm=np.clip((1-gl)*rs*N/2,0,1)
front=(Y<0);sh=np.where((~front)&(gl<1.0),0,1);rc=(ring*sh)[...,None]*np.array([.96,.90,.76]);img=gc*gm[...,None];k=ring[...,None]*(front|(gm<=0))[...,None];img=img*(1-k)+rc*np.where(front[...,None]|(gm<=0)[...,None],1,0)
shd=np.exp(-((Y-.012-.0)/.007)**2)*(gl<1);img*=(1-.45*shd)[...,None]
img=np.asarray(Image.fromarray((np.clip(img,0,1)*255).astype('u1')).filter(ImageFilter.GaussianBlur(1.1))).astype('f4')/255
for q in((.74,.12,8.4),(-.62,-.22,9.8),(.45,-.2,10.2)):star(img,*q[:2],q[2],(1,.95,.85))
save('saturn',img)
# Orion nebula, one degree
img=np.zeros((N,N,3));n1=noise(4,11,6);n2=noise(9,23,5);th=np.arctan2(v-.02,u);d=np.hypot(u,v-.03);wing=np.exp(-((np.abs(u)*.95-(.03-v)*.62-.10)/.16)**2)/(1+np.exp((v-.02)/.035))*np.exp(-d/.42);core=np.exp(-(d/.13)**2)*1.1+np.exp(-(d/.26)**2)*.55;fan=np.exp(-(d/.38)**2)*np.clip(.55-v*1.1,0,1.1)*.6
bay=1-.72*np.exp(-(((u+.12+.3*(n2-.5))/.13)**2+((v-.13+.25*(n1-.5))/.055)**2))-.35*np.exp(-(((u+.05)/.05)**2+((v-.09)/.05)**2));neb=(core+fan+wing*.65)*np.clip(bay,0,1)*(.35+1.25*n1**1.6)*(.65+.6*n2)
neb+=.35*np.exp(-(np.hypot(u+.045,v-.225)/.055)**2)*(.6+.6*n2);img+=neb[...,None]*np.array([.60,.80,.74])*.80;img=np.asarray(Image.fromarray((np.clip(img,0,1)*255).astype('u1')).filter(ImageFilter.GaussianBlur(1.6))).astype('f4')/255
field(img,83.82,-5.39,1.1);dust(img,60,4,8.6,11)
for p in((.0,.030),(.022,.022),(-.017,.012),(.006,.002)):star(img,p[0],p[1],6.4,(1,1,1),.8)
save('orion',img)
# Pleiades through big binoculars, 4.5 degrees
img=np.zeros((N,N,3));field(img,56.75,24.1,3.4);dust(img,170,8,8.3,10.6)
for (r,d),p in S:
    dx=-((r-56.75))*math.cos(math.radians(24.1))/1.7;dy=(d-24.1)/1.7
    if math.hypot(dx,dy)<.5 and p['mag']<4.4:img+=(.055*np.exp(-((u-dx)**2+(v-dy)**2)/.009))[...,None]*np.array([.7,.85,1])
save('pleiades',img)
# Andromeda
img=np.zeros((N,N,3));a=math.radians(38);X=u*math.cos(a)+v*math.sin(a);Y=-u*math.sin(a)+v*math.cos(a);e=np.hypot(X/1.0,Y/.24);g=.95*np.exp(-(np.hypot(X/.055,Y/.04))**1.2)+.55*np.exp(-e*3.4)+.12*np.exp(-e*1.2);lane=1-.34*np.exp(-((Y+.105+.10*X*X)/.022)**2)*np.exp(-(X/.6)**2);img+=(g*lane*(.93+.14*noise(20,3)))[...,None]*np.array([.98,.95,.88])
img+=(.5*np.exp(-np.hypot(u-.10,v+.36)/.030)+.22*np.exp(-np.hypot((u+.42)/1.3,(v-.42))/.075))[...,None]*np.array([.96,.95,.9]);dust(img,150,12,7.6,11);save('andromeda',img)
# Sun in red hydrogen light
img=np.zeros((N,N,3));rs=.62;r=R/rs;gr=noise(60,31,3);lg=noise(7,33,5);d=(.42+.58*np.clip(1-r*r,0,1)**.4)*(.72+.42*gr)*(.86+.28*lg)
fil=np.zeros((N,N))
for (cx,cy,an,ln,cv) in((-.22,.20,.5,.17,.5),(.24,-.14,-.6,.13,-.8),(.05,.36,.1,.10,.6),(-.30,-.24,-.3,.08,.4)):
    X=(u-cx)*math.cos(an)+(v-cy)*math.sin(an);Y=-(u-cx)*math.sin(an)+(v-cy)*math.cos(an)-cv*X*X*3;fil=np.maximum(fil,np.exp(-(Y/(.010+.012*lg))**2)*np.exp(-(X/ln)**4))
pl=np.exp(-(np.hypot(u-.12,(v-.10)*1.5)/.055)**2)+.8*np.exp(-(np.hypot(u+.12,(v+.04)*1.4)/.04)**2);d=d*(1-.5*fil)+.42*pl*(.5+gr);disk=np.clip((1-r)*rs*N/2,0,1);img+=(d*disk)[...,None]*np.array([1.0,.27,.09]);img[...,1]+=.18*pl*disk;
an=np.arctan2(v,u)
for a0,w,h in((.75,.10,.075),(2.35,.16,.045),(-1.05,.07,.095),(-2.6,.12,.05),(.15,.05,.035)):
    da=np.angle(np.exp(1j*(an-a0)));hh=h*np.exp(-(da/w)**2)*(.35+1.3*noise(34,41,3));k=np.clip((r-1)*rs/np.maximum(hh,1e-4),0,1);q=np.clip((1-k)*2.2,0,1)*(r>=.97)*(.30+.55*noise(26,44,4));img=np.maximum(img,q[...,None]*np.array([.80,.13,.05]))
save('sun',img,(.02,.005,.004))
