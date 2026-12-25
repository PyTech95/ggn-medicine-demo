from art import *
AUT=['#d9401f','#e8641c','#f08a1f','#f2a900','#b82a24']
def hero():
    s=S(11,2880,1800);w,h=2880,1500
    s.sky((0,'#ffe3b0'),(.4,'#fff1d6'),(1,'#ffd49a'))
    s.a('<g transform="translate(0 300)">')
    s.sun(1900,330,86,'#fffaf0','#ffd27a')
    for a in((300,330,700,.55),(1420,60,560,.7),(2400,30,760,.75),(2640,330,520,.5)):s.cloud(a[0],a[1],a[2],'#fffaf0',a[3],'#fbd9b0')
    r=s.ridge(560,70,.5,3);s.hill(r,s.grad((0,'#c9a0a8'),(1,'#f0cdb0')))
    r=s.ridge(625,74,.52,8);s.hill(r,s.grad((0,'#a8707f'),(1,'#e0a894')))
    r=s.ridge(690,54,.5,21);s.hill(r,s.grad((0,'#8a4a62'),(1,'#c9806c')))
    s.tline(r,0,w,30,'#7a3e58',17,mixr=['#a85660','#b96a58'])
    s.lake(735,930,'#f6d9b4','#c98f86','#fff6de',220,1900)
    r=s.ridge(905,34,.55,5);s.hill(r,s.grad((0,'#c26a35'),(1,'#d98a35')))
    s.tline(r,0,1250,86,'#5a2a40',30,'#8a4048',mixr=AUT);s.tline(r,2250,w,96,'#5a2a40',32,'#8a4048',mixr=AUT)
    r2=s.ridge(1010,40,.5,14);f=lambda x:s.yat(r2,x)
    s.hill(r2,s.grad((0,'#e8a23a'),(.5,'#cf7a2c'),(1,'#8e3a24')))
    s.grass(f,4000,['#f2b84a','#e08a2c','#b85a24','#8e3a24','#f7cf7a'],30,0,w,1010,1500)
    for x,k in((1290,60),(1370,80),(2240,90),(2330,70)):s.puff(x,f(x)-k*.6,k,s.R.choice(AUT),50)
    s.barn(1840,f(1900)+34,.72);s.silo(1790,f(1800)+22,.72);s.house(1480,f(1560)+38,1.0,smoke='#fff6e6')
    for x,k in((1440,52),(2130,64)):s.puff(x,f(x)-k*.4,k,s.R.choice(AUT),50)
    s.path([(1705,1040),(1730,1085),(1870,1140),(1900,1210),(1760,1290),(1800,1400),(2060,1540)],'#f7d79c','#b8632c',26,520)
    # fence
    for i in range(9):
        x=2170+i*95;y=1205+i*17;s.a(f'<path d="M{x-6} {y}V{y-92-i*2}H{x+8}V{y}Z" fill="#6b3a34"/><path d="M{x-6} {y}V{y-92-i*2}H{x-1}V{y}Z" fill="#a4685a"/>')
        if i<8:
            for q in(28,62):s.a(f'<path d="M{x} {y-q-12}L{x+95} {y+17-q-13}V{y+17-q-1}L{x} {y-q}Z" fill="#7d463c"/>')
    s.person(1905,1322,255,skin=2,hair='#2c1518',top='#a6192e',bot='#33243f',style='bun',baby='#fbe3b4',arm='hold_l',hold='l')
    s.a(person(1905,1322,255,skin=2,hair='#2c1518',top='#a6192e',bot='#33243f',style='bun',baby='#fbe3b4'))if 0 else None
    s.person(1812,1326,158,kind='child',skin=2,hair='#2c1518',top='#f2a900',bot='#5a2a40',style='pig',arm='up_r')
    s.maple(2660,1470,400,AUT[:4],lean=-40)
    s.maple(150,1530,330,AUT,lean=30)
    s.bush(520,1510,170,['#b82a24','#e8641c']);s.bush(2330,1510,130,['#b82a24','#f08a1f']);s.bush(860,1530,110,['#c8451f','#f2a900'])
    R=s.R
    for i in range(70):
        x,y=R.uniform(0,w),R.uniform(500,1450);s.a(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{R.uniform(6,12):.0f}" ry="5" transform="rotate({R.uniform(0,180):.0f} {x:.0f} {y:.0f})" fill="{R.choice(AUT)}" opacity=".9"/>')
    s.a('</g>')
    s.birds([(2250,520,1.4),(2330,480,1.1),(2390,540,.9),(2180,460,.8)],'#6b2a3a')
    return s
if __name__=='__main__':open('hero.svg','w').write(hero().svg())
