import math,random,sys
W,H=2400,1350
def mix(a,b,t):
    a=[int(a[i:i+2],16)for i in(1,3,5)];b=[int(b[i:i+2],16)for i in(1,3,5)]
    return'#'+''.join('%02x'%round(x+(y-x)*t)for x,y in zip(a,b))
class S:
    def __init__(s,seed=1,w=W,h=H):s.o=[];s.d=[];s.R=random.Random(seed);s.n=0;s.w=w;s.h=h
    def a(s,x):s.o.append(x)
    def grad(s,*st,x2=0,y2=1,units='',r=False):
        s.n+=1;i=f'g{s.n}'
        t='radialGradient' if r else 'linearGradient'
        c='' if r else f'x1="0" y1="0" x2="{x2}" y2="{y2}"'
        s.d.append(f'<{t} id="{i}" {c}>'+''.join(f'<stop offset="{o}" stop-color="{k}" stop-opacity="{al}"/>'for o,k,al in[(q+(1,))[:3]for q in st])+f'</{t}>');return f'url(#{i})'
    def ridge(s,y,amp,rough,seed,step=12):
        R=random.Random(seed);ph=[(R.uniform(0,6.28),R.uniform(.7,1.3))for _ in range(7)]
        pts=[]
        for x in range(-20,s.w+40,step):
            v=0
            for k,(p,q)in enumerate(ph):
                f=(1.7**k)*q;v+=math.sin(x/s.w*6.28*f*.75+p)*amp*rough**k
            pts.append((x,y-v))
        return pts
    def hill(s,pts,fill,extra=''):
        s.a(f'<path d="M-20 {s.h+20}L'+'L'.join(f'{x} {y:.1f}'for x,y in pts)+f'L{s.w+20} {s.h+20}Z" fill="{fill}" {extra}/>')
    def yat(s,pts,x):
        for(a,b),(c,d)in zip(pts,pts[1:]):
            if a<=x<=c:return b+(d-b)*(x-a)/(c-a)
        return pts[-1][1]
    def sky(s,*st):s.a(f'<rect width="{s.w}" height="{s.h}" fill="{s.grad(*st)}"/>')
    def sun(s,x,y,r,c,glow):
        g=s.grad((0,glow,.85),(.35,glow,.35),(1,glow,0),r=True)
        s.a(f'<circle cx="{x}" cy="{y}" r="{r*5}" fill="{g}"/><circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
    def cloud(s,x,y,w,c,op=.8,sh=None):
        R=s.R;p=[]
        for i in range(16):
            t=i/15;rx=w*(.10+.08*math.sin(t*3.14));ry=rx*.42*R.uniform(.8,1.4)
            p.append((x+(t-.5)*w,y-math.sin(t*3.14)*w*.05*R.uniform(.3,1.4),rx,ry))
        s.a(f'<g opacity="{op}">')
        if sh:
            for a,b,q,r in p:s.a(f'<ellipse cx="{a:.0f}" cy="{b+r*.35:.0f}" rx="{q:.0f}" ry="{r:.0f}" fill="{sh}"/>')
        for a,b,q,r in p:s.a(f'<ellipse cx="{a:.0f}" cy="{b:.0f}" rx="{q:.0f}" ry="{r:.0f}" fill="{c}"/>')
        s.a('</g>')
    def lake(s,y0,y1,top,bot,shine,n=130,gx=None):
        s.a(f'<rect x="0" y="{y0}" width="{s.w}" height="{y1-y0}" fill="{s.grad((0,top),(1,bot))}"/>')
        for i in range(n):
            t=s.R.random();y=y0+3+(y1-y0)*t**1.3;L=s.R.uniform(20,150)*(.4+t);x=s.R.uniform(0,s.w)if gx is None or s.R.random()<.45 else s.R.gauss(gx,90+t*170)
            s.a(f'<rect x="{x-L/2:.0f}" y="{y:.0f}" width="{L:.0f}" height="{1.5+3*t:.1f}" rx="2" fill="{shine}" opacity="{s.R.uniform(.12,.6):.2f}"/>')
    def pine(s,x,y,h,c,lit=None,snow=None):
        R=s.R;w=h*.36;L=[];n=7
        s.a(f'<rect x="{x-h*.02:.1f}" y="{y-h*.1:.1f}" width="{h*.04:.1f}" height="{h*.12:.1f}" fill="{mix(c,"#000000",.35)}"/>')
        def tier(k,side):
            t=k/n;ww=w*(.16+.84*t)/1;yy=y-h+h*.93*(t);return ww/2*R.uniform(.9,1.1)*side,yy
        l=[(x,y-h)];r=[]
        for k in range(1,n+1):
            a,b=tier(k,1);r+=[(x+a,b+h*.02),(x+a*.55,b-h*.012)]
            l+=[]
        ll=[]
        for k in range(1,n+1):
            a,b=tier(k,-1);ll+=[(x+a,b+h*.02),(x+a*.55,b-h*.012)]
        P=[(x,y-h)]+r+[(x,y-h*.05)]+ll[::-1]
        s.a('<path d="M'+'L'.join(f'{a:.1f} {b:.1f}'for a,b in P)+f'Z" fill="{c}"/>')
        if lit:
            P=[(x,y-h)]+ll+[(x-w*.08,y-h*.07)]+[(x-w*.02*(k%2+1),y-h+h*.93*k/n)for k in range(n-1,0,-1)]
            s.a('<path d="M'+'L'.join(f'{a:.1f} {b:.1f}'for a,b in P)+f'Z" fill="{lit}"/>')
        if snow:
            for k in range(1,n+1):
                a,b=ll[(k-1)*2];s.a(f'<path d="M{x} {b-h*.075:.1f}Q{(x+a)/2:.1f} {b-h*.05:.1f} {a:.1f} {b:.1f}Q{(x+a)/2:.1f} {b-h*.018:.1f} {x} {b-h*.03:.1f}Q{x+(x-a)*.45:.1f} {b-h*.02:.1f} {x+(x-a)*.8:.1f} {b-h*.006:.1f}Q{x+(x-a)*.4:.1f} {b-h*.055:.1f} {x} {b-h*.075:.1f}Z" fill="{snow}"/>')
    def tline(s,pts,x0,x1,h,c,gap,lit=None,snow=None,mixr=None):
        x=x0
        while x<x1:
            y=s.yat(pts,x)+h*.1;hh=h*s.R.uniform(.6,1.25)
            if mixr and s.R.random()<.6:s.puff(x,y-hh*.35,hh*.42,s.R.choice(mixr),16)
            else:s.pine(x,y,hh,c,lit,snow)
            x+=gap*s.R.uniform(.5,1.4)
    def puff(s,x,y,r,c,n=40):
        # simple rounded tree crown with shade and light
        R=s.R;dk=mix(c,'#3a0a1e',.38);lt=mix(c,'#fff0b0',.42)
        s.a(f'<rect x="{x-r*.07:.1f}" y="{y}" width="{r*.14:.1f}" height="{r*1.35:.1f}" fill="#4a2a24"/>')
        for col,dx,dy,k in((dk,.12,.14,1),(c,0,0,.86),(lt,-.24,-.26,.5)):
            for i in range(n):
                a=R.uniform(0,6.28);q=math.sqrt(R.random())*r*k*.82
                s.a(f'<circle cx="{x+dx*r+math.cos(a)*q:.1f}" cy="{y+dy*r+math.sin(a)*q*.92:.1f}" r="{r*R.uniform(.12,.26)*(1 if col!=lt else .55):.1f}" fill="{col}"/>')
    def maple(s,x,y,sz,cols,trunk='#4b2522',lean=0,dens=1,shade='#5c0d18',light='#ffe08a'):
        """big detailed foreground tree: base at x,y; sz crown radius"""
        R=s.R;tw=sz*.13;top=y-sz*1.25
        def br(x0,y0,a,l,w,d):
            x1=x0+math.cos(a)*l;y1=y0+math.sin(a)*l;nx,ny=math.sin(a)*w/2,-math.cos(a)*w/2
            s.a(f'<path d="M{x0-nx:.1f} {y0-ny:.1f}L{x1-nx*.6:.1f} {y1-ny*.6:.1f}L{x1+nx*.6:.1f} {y1+ny*.6:.1f}L{x0+nx:.1f} {y0+ny:.1f}Z" fill="{trunk}"/>')
            if d:
                for q in(-.5,.12,.6):br(x1,y1,a+q*R.uniform(.7,1.2),l*.7,w*.6,d-1)
        s.a(f'<path d="M{x-tw} {y}Q{x-tw*.4} {y-sz*.3} {x-tw*.45+lean*.6} {y-sz*.8}L{x+tw*.45+lean*.6} {y-sz*.8}Q{x+tw*.5} {y-sz*.3} {x+tw*1.2} {y}Z" fill="{trunk}"/><path d="M{x-tw} {y}Q{x-tw*.4} {y-sz*.3} {x-tw*.45+lean*.6} {y-sz*.8}L{x-tw*.1+lean*.6} {y-sz*.8}Q{x-tw*.1} {y-sz*.3} {x-tw*.4} {y}Z" fill="{mix(trunk,light,.25)}"/>')
        br(x+lean*.6,y-sz*.75,-1.57,sz*.42,tw*.8,3)
        cx,cy=x+lean,y-sz*1.55
        lobes=[(cx+math.cos(a)*sz*R.uniform(.42,.66),cy+math.sin(a)*sz*R.uniform(.34,.56),sz*R.uniform(.34,.47))for a in[i*6.28/9+R.uniform(-.2,.2)for i in range(9)]]+[(cx,cy,sz*.5),(cx-sz*.1,cy-sz*.3,sz*.45)]
        lobes.sort(key=lambda q:q[1])
        leaf=sz*.05
        for lx,ly,lr in lobes:
            base=R.choice(cols);dk=mix(base,shade,.55)
            for col,ox,oy,k,m,ls in((dk,.1,.16,1.04,95,1.35),(base,-.02,-.02,.93,95,1.15),(mix(base,light,.32),-.2,-.24,.66,50,.95),(mix(base,light,.68),-.34,-.42,.42,18,.75)):
                for i in range(int(m*dens)):
                    a=R.uniform(0,6.28);q=math.sqrt(R.random())*lr*k;u=lx+ox*lr+math.cos(a)*q;v=ly+oy*lr+math.sin(a)*q*.9
                    L=leaf*ls*R.uniform(.7,1.4);t=R.uniform(0,180)
                    s.a(f'<ellipse cx="{u:.0f}" cy="{v:.0f}" rx="{L:.1f}" ry="{L*.58:.1f}" transform="rotate({t:.0f} {u:.0f} {v:.0f})" fill="{col}"/>')
    def bush(s,x,y,r,cols,shade='#5c0d18',light='#ffe08a',n=90):
        R=s.R
        for base,ox,oy,k in((mix(cols[0],shade,.55),.05,.1,1),(cols[0],0,0,.9),(cols[-1],-.1,-.12,.75),(mix(cols[-1],light,.5),-.25,-.3,.45)):
            for i in range(n):
                a=R.uniform(3.0,6.4);q=math.sqrt(R.random())*r*k;u=x+ox*r+math.cos(a)*q*1.4;v=y+oy*r+math.sin(a)*q*.9;L=r*.1*R.uniform(.7,1.4)
                s.a(f'<ellipse cx="{u:.0f}" cy="{v:.0f}" rx="{L:.1f}" ry="{L*.55:.1f}" transform="rotate({R.uniform(0,180):.0f} {u:.0f} {v:.0f})" fill="{base}"/>')
    def grass(s,f,n,cols,h=26,x0=0,x1=None,y0=0,y1=None):
        R=s.R;L=[]
        for i in range(n):
            x=R.uniform(x0,x1 or s.w);y=R.uniform(y0,y1 or s.h);
            if y<f(x)+4:continue
            k=.35+.9*(y-y0)/((y1 or s.h)-y0);L.append((y,x,k))
        for y,x,k in sorted(L):
            hh=h*k*R.uniform(.6,1.4);b=R.uniform(-.5,.5)*hh
            s.a(f'<path d="M{x-2*k:.1f} {y:.1f}Q{x:.1f} {y-hh*.6:.1f} {x+b:.1f} {y-hh:.1f}Q{x+2*k:.1f} {y-hh*.5:.1f} {x+2.4*k:.1f} {y:.1f}Z" fill="{R.choice(cols)}"/>')
    def flowers(s,f,n,cols,y0,y1,x0=0,x1=None,r=6):
        R=s.R
        for i in range(n):
            x=R.uniform(x0,x1 or s.w);y=R.uniform(y0,y1)
            if y<f(x)+8:continue
            k=.4+(y-y0)/(y1-y0);s.a(f'<path d="M{x:.0f} {y:.0f}v{-18*k:.0f}" stroke="#4c6b3c" stroke-width="{2*k:.1f}"/><circle cx="{x:.0f}" cy="{y-20*k:.0f}" r="{r*k:.1f}" fill="{R.choice(cols)}"/><circle cx="{x-1:.0f}" cy="{y-21*k:.0f}" r="{r*k*.36:.1f}" fill="#fff3c4"/>')
    def house(s,x,y,k,wall='#fbf3e4',roof='#6d2430',win='#ffcf6b',door='#a6192e',chim=True,snow=None,smoke=None):
        """3/4 farmhouse, base-left at x,y, unit k~1 = 300 wide"""
        sh=mix(wall,'#7a4a5a',.32);g=f'<g transform="translate({x} {y}) scale({k})">'
        g+=f'<ellipse cx="170" cy="4" rx="230" ry="14" fill="#2a1020" opacity=".22"/>'
        if smoke:g+=f'<path d="M232-222q-22-30 4-58t0-62q-14-28 16-54" fill="none" stroke="{smoke}" stroke-width="16" stroke-linecap="round" opacity=".5"/>'
        if chim:g+='<rect x="216" y="-226" width="30" height="70" fill="#8e3a34"/><rect x="234" y="-226" width="12" height="70" fill="#6b2430"/><rect x="211" y="-232" width="40" height="10" fill="#5a2028"/>'
        g+=f'<path d="M110 0V-112H320V0Z" fill="{sh}"/><path d="M0 0V-112L55-190L110-112V0Z" fill="{wall}"/>'
        for i in range(1,11):g+=f'<path d="M0-{i*10.6:.0f}H110" stroke="{sh}" stroke-width="1.4" opacity=".7"/>'
        g+=f'<path d="M55-200L122-108H332L268-200Z" fill="{roof}"/><path d="M55-200L122-108H134L68-200Z" fill="{mix(roof,"#ffffff",.22)}"/><path d="M55-200L-12-104H0L58-184Z" fill="{mix(roof,"#000000",.2)}"/>'
        if snow:g+=f'<path d="M52-208Q160-216 270-207L332-112Q320-100 306-110 290-98 272-110 250-100 232-110 210-98 190-110 168-100 150-110 136-102 120-110Z" fill="{snow}"/><path d="M52-208L-14-106Q-4-98 4-108L58-188Z" fill="{mix(snow,"#7a86b8",.25)}"/>'
        def w(a,b,ww,hh):return f'<rect x="{a-4}" y="{b-4}" width="{ww+8}" height="{hh+8}" fill="{mix(wall,"#ffffff",.5)}"/><rect x="{a}" y="{b}" width="{ww}" height="{hh}" fill="{win}"/><path d="M{a+ww/2} {b}V{b+hh}M{a} {b+hh/2}H{a+ww}" stroke="{mix(wall,"#ffffff",.5)}" stroke-width="3"/>'
        g+=w(41,-160,28,30)+w(16,-88,30,40)+w(66,-88,30,40)+w(140,-88,30,40)+w(274,-88,30,40)
        g+=f'<rect x="202" y="-86" width="42" height="86" fill="{mix(wall,"#ffffff",.5)}"/><rect x="207" y="-81" width="32" height="81" fill="{door}"/><rect x="212" y="-74" width="22" height="24" fill="{win}"/><path d="M186-94H260L250-112H196Z" fill="{roof}"/><path d="M190-94V0M256-94V0" stroke="{mix(wall,"#ffffff",.5)}" stroke-width="5"/><rect x="184" y="-6" width="80" height="8" fill="{sh}"/>'
        s.a(g+'</g>')
    def barn(s,x,y,k,c='#a6192e',roof='#4a2a34',snow=None,win='#ffcf6b'):
        dk=mix(c,'#2a0818',.4);t='#fbf3e4'
        g=f'<g transform="translate({x} {y}) scale({k})"><ellipse cx="180" cy="4" rx="240" ry="13" fill="#2a1020" opacity=".22"/><rect x="118" y="-120" width="230" height="120" fill="{dk}"/>'
        for i in range(1,14):g+=f'<path d="M{118+i*17}-120V0" stroke="{mix(dk,"#000000",.2)}" stroke-width="1.5"/>'
        g+=f'<path d="M0 0V-120L18-168 59-208 100-168 118-120V0Z" fill="{c}"/>'
        for i in range(1,8):g+=f'<path d="M{i*14.7:.0f}-120V0" stroke="{dk}" stroke-width="1.4" opacity=".6"/>'
        g+=f'<path d="M59-216L106-172 128-116H358L332-172 286-216Z" fill="{roof}"/><path d="M106-172H332" stroke="{mix(roof,"#ffffff",.2)}" stroke-width="3"/><path d="M59-216L12-172-10-116H0L20-166 59-206 98-166 118-116H128L106-172Z" fill="{t}"/>'
        if snow:g+=f'<path d="M57-222Q170-228 288-221L336-172 360-116Q330-104 300-114 260-102 230-114 180-104 126-114L106-172Z" fill="{snow}"/>'
        g+=f'<rect x="32" y="-84" width="54" height="84" fill="{dk}"/><path d="M32-84H86V0H32ZM32-84L86 0M86-84L32 0" fill="none" stroke="{t}" stroke-width="5"/><rect x="46" y="-152" width="26" height="28" fill="{win}" stroke="{t}" stroke-width="4"/>'
        for a in(160,220,280):g+=f'<rect x="{a}" y="-84" width="26" height="30" fill="{win}" stroke="{t}" stroke-width="4"/>'
        s.a(g+'</g>')
    def silo(s,x,y,k):s.a(f'<g transform="translate({x} {y}) scale({k})"><rect x="0" y="-210" width="54" height="210" fill="#d9c3b4"/><rect x="34" y="-210" width="20" height="210" fill="#a98a8c"/><path d="M-3-210Q27-262 57-210Z" fill="#6d2430"/>'+''.join(f'<path d="M0-{i*26}H54" stroke="#a98a8c" stroke-width="2"/>'for i in range(1,8))+'</g>')
    def path(s,P,c,edge,w0,w1):
        """winding path through list of centre points, w0 far to w1 near"""
        L=[];Rr=[];n=len(P)
        for seg in range(n-1):
            p0=P[max(0,seg-1)];p1=P[seg];p2=P[seg+1];p3=P[min(n-1,seg+2)]
            for j in range(16):
                t=j/16;f=lambda a,b,c,d:.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)
                x=f(p0[0],p1[0],p2[0],p3[0]);y=f(p0[1],p1[1],p2[1],p3[1]);q=(seg+t)/(n-1);w=w0+(w1-w0)*q**1.6
                L.append((x-w/2,y));Rr.append((x+w/2,y+w*.03))
        for g,col,k in((0,edge,1.0),(1,c,.86)):
            M=[(l[0]+(r[0]-l[0])*(1-k)/2,l[1])for l,r in zip(L,Rr)];N=[(r[0]-(r[0]-l[0])*(1-k)/2,r[1])for l,r in zip(L,Rr)]
            s.a('<path d="M'+'L'.join(f'{a:.1f} {b:.1f}'for a,b in M+N[::-1])+f'Z" fill="{col}"/>')
    def birds(s,L,c):
        for x,y,k in L:s.a(f'<path d="M{x} {y}q{-10*k}{-12*k} {-24*k}{-8*k}q{14*k}{0} {24*k} {13*k}q{10*k}{-13*k} {24*k}{-13*k}q{-14*k}{-4*k}{-24*k} {8*k}Z" fill="{c}"/>')
    def snowfall(s,n,c='#ffffff'):
        for i in range(n):s.a(f'<circle cx="{s.R.uniform(0,s.w):.0f}" cy="{s.R.uniform(0,s.h):.0f}" r="{s.R.uniform(1.2,5):.1f}" fill="{c}" opacity="{s.R.uniform(.35,.95):.2f}"/>')
    def lights(s,x0,y0,x1,y1,sag,n,c='#ffd77a'):
        s.a(f'<path d="M{x0} {y0}Q{(x0+x1)/2} {(y0+y1)/2+sag*2} {x1} {y1}" fill="none" stroke="#2a1226" stroke-width="3"/>');g=s.grad((0,c,.75),(1,c,0),r=True)
        for i in range(1,n):
            t=i/n;x=(1-t)**2*x0+2*t*(1-t)*(x0+x1)/2+t*t*x1;y=(1-t)**2*y0+2*t*(1-t)*((y0+y1)/2+sag*2)+t*t*y1
            s.a(f'<circle cx="{x:.0f}" cy="{y+10:.0f}" r="34" fill="{g}"/><ellipse cx="{x:.0f}" cy="{y+11:.0f}" rx="6" ry="9" fill="#fff1c4"/>')
    def person(s,x,y,h,**k):s.a(person(x,y,h,**k))
    def svg(s,grain=.16):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}"><defs>{"".join(s.d)}<filter id="gr" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="3" seed="4"/><feColorMatrix values="0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 1"/></filter><filter id="n1" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="7"/><feColorMatrix type="saturate" values="0"/></filter></defs>{"".join(s.o)}<rect width="{s.w}" height="{s.h}" filter="url(#n1)" style="mix-blend-mode:soft-light" opacity="{grain*2}"/></svg>'
SK=['#f0bf98','#8a5236','#c98a5e','#5e3626','#e5a878']
def person(x,y,h,skin=0,hair='#3b1d1a',top='#a6192e',bot='#3a2440',kind='adult',view='back',hold=None,arm=None,flip=False,style='bun',baby=None,belly=False,scarf=None,hat=None,bag=None):
    """stylised figure, feet at x,y, height h. Units: 100 tall for adults, 100 for children with bigger head."""
    sk=SK[skin] if isinstance(skin,int) else skin;k=h/100;dk=lambda c,t=.28:mix(c,'#2a0a1e',t);lt=lambda c:mix(c,'#ffe9b8',.35)
    ch=kind=='child';hr=9.6 if ch else 6.9;hy=-100+hr+1;sy=hy+hr+(1.5 if ch else 2.6);hip=-40 if ch else -47;sw=9.5 if ch else 9.2
    g=f'<g transform="translate({x} {y}) scale({-k if flip else k} {k})"><ellipse cx="4" cy="0" rx="{20}" ry="2.6" fill="#2a1020" opacity=".28"/>'
    # legs mid-stride
    g+=f'<path d="M1 {hip}L8 {hip}Q9 {hip/2} 9.5-4L3.8-4Q3 {hip/2} 1 {hip+6}Z" fill="{dk(bot)}"/><path d="M-8 {hip}L2 {hip}Q0 {hip/2}-2.4-3L-8-3Q-8.6 {hip/2}-8 {hip}Z" fill="{bot}"/>'
    g+=f'<path d="M3.4-5H9.8L10.6 0H2.8Z" fill="#3b1d22"/><path d="M-8.6-4H-2L-1.4.6H-9.4Z" fill="#52282c"/>'
    # far arm
    if baby and hold=='l':g+=f'<path d="M{sw-3} {sy+2}Q{sw+6} {sy+12} {sw+2} {sy+22}L2 {sy+21}V{sy+17}L{sw-3} {sy+17}Z" fill="{dk(top)}"/>'
    elif arm=='hold_r':g+=f'<path d="M{sw-3} {sy+2}Q{sw+9} {sy+16} {sw+12} {sy+29}L{sw+7.6} {sy+30}Q{sw+3} {sy+18} {sw-4} {sy+12}Z" fill="{dk(top)}"/><circle cx="{sw+10}" cy="{sy+31}" r="2.6" fill="{sk}"/>'
    elif arm=='up_r':g+=f'<path d="M{sw-3} {sy+1}Q{sw+8} {sy-8} {sw+10} {sy-24}L{sw+14} {sy-23}Q{sw+12} {sy-2} {sw-2} {sy+10}Z" fill="{dk(top)}"/><circle cx="{sw+12.4}" cy="{sy-26}" r="2.7" fill="{sk}"/>'
    else:g+=f'<path d="M{sw-2} {sy+2}Q{sw+5} {sy+14} {sw+3} {sy+31}L{sw-1.5} {sy+31}Q{sw} {sy+18} {sw-4} {sy+12}Z" fill="{dk(top)}"/><circle cx="{sw+1}" cy="{sy+32.5}" r="2.4" fill="{sk}"/>'
    # torso/coat
    b=12 if not ch else 11.5;hem=hip+(12 if not ch else 9);bl=9 if belly else 0
    body=f'M{-sw+3} {sy}Q0 {sy-3.4} {sw-3} {sy}Q{sw+1} {sy+2} {sw+.6} {sy+9}Q{sw-.5+bl} {(sy+hem)/2+4} {b} {hem}Q0 {hem+3} {-b} {hem}Q{-sw+.5} {(sy+hem)/2} {-sw-.6} {sy+9}Q{-sw-1} {sy+2} {-sw+3} {sy}Z'
    g+=f'<path d="{body}" fill="{top}"/><path d="M{sw-5} {sy}Q{sw+1} {sy+2} {sw+.6} {sy+9}Q{sw-.5+bl} {(sy+hem)/2+4} {b} {hem}Q{b-3} {hem+1.6} {b-6} {hem+2}Q{sw-5+bl*.6} {(sy+hem)/2} {sw-5} {sy}Z" fill="{dk(top)}"/><path d="M{-sw+3} {sy}Q{-sw-1} {sy+2}-{sw+.6} {sy+9}Q{-sw+.5} {(sy+hem)/2}-{b} {hem}L{-b+2} {hem+.8}Q{-sw+2.5} {(sy+hem)/2} {-sw+2} {sy+9}Q{-sw+2} {sy+3} {-sw+5} {sy-.6}Z" fill="{lt(top)}"/>'
    if bag:g+=f'<rect x="-7.5" y="{sy+3}" width="15" height="21" rx="5" fill="{bag}"/><rect x="2" y="{sy+3}" width="5.5" height="21" rx="4" fill="{dk(bag)}"/><rect x="-5" y="{sy+13}" width="10" height="7" rx="2" fill="{lt(bag)}"/>'
    # neck+head
    g+=f'<rect x="-2.6" y="{hy+hr-3}" width="5.2" height="7" fill="{dk(sk,.18)}"/><circle cx="0" cy="{hy}" r="{hr}" fill="{sk}"/>'
    if view=='back':
        g+=f'<path d="M{-hr-.6} {hy+hr*.45}Q{-hr-1.6} {hy-hr*1.35} 0 {hy-hr*1.18}Q{hr+1.6} {hy-hr*1.35} {hr+.6} {hy+hr*.45}Q{hr*.4} {hy+hr*1.02} 0 {hy+hr*.95}Q{-hr*.4} {hy+hr*1.02} {-hr-.6} {hy+hr*.45}Z" fill="{hair}"/>'
    else:
        g+=f'<path d="M{-hr-.5} {hy+hr*.3}Q{-hr-1.4} {hy-hr*1.35} 0 {hy-hr*1.2}Q{hr+1.4} {hy-hr*1.35} {hr+.5} {hy+hr*.3}Q{hr*.75} {hy-hr*.35} {hr*.1} {hy-hr*.45}Q{-hr*.6} {hy-hr*.35} {-hr-.5} {hy+hr*.3}Z" fill="{hair}"/><circle cx="{-hr*.32}" cy="{hy+hr*.12}" r="{hr*.085}" fill="#2a1220"/><circle cx="{hr*.42}" cy="{hy+hr*.12}" r="{hr*.085}" fill="#2a1220"/><path d="M{-hr*.2} {hy+hr*.46}Q{hr*.05} {hy+hr*.66} {hr*.32} {hy+hr*.46}" fill="none" stroke="#7a2a2a" stroke-width="{hr*.09}" stroke-linecap="round"/><circle cx="{-hr*.55}" cy="{hy+hr*.4}" r="{hr*.16}" fill="#d9503c" opacity=".35"/><circle cx="{hr*.65}" cy="{hy+hr*.4}" r="{hr*.16}" fill="#d9503c" opacity=".35"/>'
    if style=='bun':g+=f'<circle cx="0" cy="{hy-hr*1.28}" r="{hr*.5}" fill="{hair}"/>'
    if style=='long':g+=f'<path d="M{-hr-.8} {hy}Q{-hr-2.4} {hy+hr*2.1} {-hr*.7} {hy+hr*2.5}Q0 {hy+hr*2.8} {hr*.7} {hy+hr*2.5}Q{hr+2.4} {hy+hr*2.1} {hr+.8} {hy}Z" fill="{hair}"/>' if view=='back' else f'<path d="M{-hr-.6} {hy-1}Q{-hr-2.6} {hy+hr*1.5} {-hr*.9} {hy+hr*2}L{-hr*.75} {hy+hr*.5}ZM{hr+.6} {hy-1}Q{hr+2.6} {hy+hr*1.5} {hr*.9} {hy+hr*2}L{hr*.75} {hy+hr*.5}Z" fill="{hair}"/>'
    if style=='curl':
        for a in range(0,360,40 if view=='back' else 36):
            if view!='back' and 20<a<160:continue
            g+=f'<circle cx="{math.cos(math.radians(a))*hr*.85:.1f}" cy="{hy-hr*.2+math.sin(math.radians(a))*hr*.85:.1f}" r="{hr*.5}" fill="{hair}"/>'
    if style=='pig':g+=f'<ellipse cx="{-hr-1.8}" cy="{hy+2}" rx="3" ry="4.8" fill="{hair}"/><ellipse cx="{hr+1.8}" cy="{hy+2}" rx="3" ry="4.8" fill="{hair}"/>'
    if hat:g+=f'<path d="M{-hr-1} {hy-hr*.2}Q{-hr} {hy-hr*1.6} 0 {hy-hr*1.55}Q{hr} {hy-hr*1.6} {hr+1} {hy-hr*.2}Z" fill="{hat}"/><rect x="{-hr-1.4}" y="{hy-hr*.42}" width="{2*hr+2.8}" height="{hr*.42}" rx="{hr*.2}" fill="{lt(hat)}"/><circle cx="0" cy="{hy-hr*1.65}" r="{hr*.32}" fill="{lt(hat)}"/>'
    if scarf:g+=f'<path d="M{-hr*.95} {hy+hr*.75}Q0 {hy+hr*1.5} {hr*.95} {hy+hr*.75}L{hr} {hy+hr*1.25}Q0 {hy+hr*2} {-hr} {hy+hr*1.25}Z" fill="{scarf}"/><path d="M{hr*.1} {hy+hr*1.4}L{hr*.8} {hy+hr*1.35} {hr*.9} {hy+hr*2.7} {hr*.25} {hy+hr*2.75}Z" fill="{dk(scarf)}"/>'
    if baby:g+=f'<g transform="translate({6 if view=="back" else -1} {sy+(6 if view=="back" else 12)})"><path d="M-6.4 0Q-7.4 13 0 14.6Q7.4 13 6.4 0Z" fill="{baby}"/><path d="M1 1Q3 10 1 14.4Q7.4 13 6.4 0Z" fill="{dk(baby)}"/><circle cx="0" cy="-2.6" r="4.7" fill="{sk}"/><path d="M-5-2.4Q-5.4-8.4 0-8Q5.4-8.4 5-2.4Q2-5.6-1-5.4Q-4-5-5-2.4Z" fill="{hair}"/></g>'
    if (baby and hold!='l') or arm=='hug':g+=f'<path d="M{-sw+.6} {sy+3}Q{-sw-5} {sy+16} {-sw+3} {sy+24}L{8} {sy+20.5}L{8.4} {sy+16.4}L{-sw+6} {sy+18}Q{-sw+3} {sy+12} {-sw+5} {sy+5}Z" fill="{lt(top) if view=="back" else mix(top,"#ffe9b8",.16)}"/><circle cx="9" cy="{sy+18.4}" r="2.5" fill="{sk}"/>'
    elif arm=='hold_l' or hold=='l':g+=f'<path d="M{-sw+3} {sy+2}Q{-sw-9} {sy+16} {-sw-12} {sy+29}L{-sw-7.6} {sy+30}Q{-sw-3} {sy+18} {-sw+4} {sy+12}Z" fill="{lt(top)}"/><circle cx="{-sw-10}" cy="{sy+31}" r="2.6" fill="{sk}"/>'
    elif arm=='up_l':g+=f'<path d="M{-sw+3} {sy+1}Q{-sw-8} {sy-8} {-sw-10} {sy-24}L{-sw-14} {sy-23}Q{-sw-12} {sy-2} {-sw+2} {sy+10}Z" fill="{lt(top)}"/><circle cx="{-sw-12.4}" cy="{sy-26}" r="2.7" fill="{sk}"/>'
    elif arm!='none':g+=f'<path d="M{-sw+2} {sy+2}Q{-sw-5} {sy+14} {-sw-3} {sy+31}L{-sw+1.5} {sy+31}Q{-sw} {sy+18} {-sw+4} {sy+12}Z" fill="{lt(top)}"/><circle cx="{-sw-1}" cy="{sy+32.5}" r="2.4" fill="{sk}"/>'
    return g+'</g>'
