from art import *
from hero import hero,AUT
W,H=1800,1200
GR=['#8fb04f','#a9c25c','#6f9440','#c3d36e','#567a38']
def base(seed,sky,hills,ground,lake=None,tl=None,g=GR,gy=800,ga=36,sunp=None,clouds=((350,230,560,.8),(1350,170,520,.7)),cl=('#ffffff','#e6e4ee')):
    s=S(seed,W,H);s.sky(*sky)
    if sunp:s.sun(*sunp)
    for a in clouds:s.cloud(a[0],a[1],a[2],cl[0],a[3],cl[1])
    for i,(y,a,c,c2)in enumerate(hills):r=s.ridge(y,a,.5,seed*7+i);s.hill(r,s.grad((0,c),(1,c2)))
    if tl:s.tline(r,0,W,tl[1],tl[0],tl[2],mixr=tl[3])
    if lake:s.lake(*lake)
    r=s.ridge(gy,ga,.5,seed*3);s.hill(r,s.grad(*[(i/(len(ground)-1),c)for i,c in enumerate(ground)]));f=lambda x:s.yat(r,x)
    return s,f
def pregnant():
    s,f=base(5,[(0,'#fbd3c4'),(.6,'#fff0e2')],[(560,60,'#d9a9b8','#f3cfc6'),(640,60,'#b98aa4','#e0b0b0'),(710,40,'#8a9a6a','#a9b06a')],['#b9c768','#7d9a48','#4d7038'],tl=('#5d7a4e',30,16,['#e79aa6','#f0b8b4','#9db060']),sunp=(1250,300,64,'#fffaf0','#ffd9a8'))
    s.house(1230,f(1350)+34,.72,wall='#fff7ea',roof='#7a3a4c')
    s.grass(f,1300,GR,28,0,W,800,1200);s.flowers(f,170,['#e8505b','#f2a900','#fff','#f08a7a'],860,1200)
    s.path([(1390,860),(1420,900),(1300,960),(1120,1010),(1000,1090),(960,1250)],'#f8e3b8','#93a04c',18,360)
    s.maple(420,1130,330,['#f3a5ae','#f7bcc0','#ec8a9a','#f9d0cc'],shade='#8a3050',light='#ffffff')
    s.person(1010,1130,400,skin=1,hair='#2a1414',top='#c8451f',bot='#4a2a50',style='curl',view='front',belly=True,arm='hug')
    s.bush(1640,1190,150,['#7d9a48','#a9c25c'],shade='#2f4a2a',light='#f0f3b0');s.bush(120,1200,130,['#e8505b','#f3a5ae'],light='#ffffff')
    for i in range(50):s.a(f'<ellipse cx="{s.R.uniform(0,W):.0f}" cy="{s.R.uniform(200,1150):.0f}" rx="8" ry="4.4" fill="#f7bcc0" transform="rotate({s.R.uniform(-30,30):.0f} 900 600)"/>')
    return s
def treatment():
    s=S(9,W,H);s.sky((0,'#2b1440'),(.45,'#7a2c55'),(.7,'#e2703f'),(1,'#ffc36b'))
    for i in range(110):s.a(f'<circle cx="{s.R.uniform(0,W):.0f}" cy="{s.R.uniform(0,430):.0f}" r="{s.R.uniform(1,3.2):.1f}" fill="#fff1d0" opacity="{s.R.uniform(.3,1):.2f}"/>')
    g=s.grad((0,'#fff1c9',.6),(1,'#fff1c9',0),r=True);s.a(f'<circle cx="360" cy="230" r="190" fill="{g}"/><circle cx="360" cy="230" r="62" fill="#fff4d8"/><circle cx="340" cy="215" r="10" fill="#f0dcb4"/><circle cx="380" cy="250" r="14" fill="#f0dcb4"/>')
    r=s.ridge(640,70,.5,4);s.hill(r,s.grad((0,'#8a3558'),(1,'#d9603f')));r=s.ridge(730,50,.5,9);s.hill(r,s.grad((0,'#5a2148'),(1,'#a23f48')));s.tline(r,0,W,46,'#3a1638',16)
    r=s.ridge(860,26,.5,2);s.hill(r,s.grad((0,'#4a2044'),(1,'#1f0c26')));f=lambda x:s.yat(r,x)
    for x in(560,640,700,1560,1640,1730):s.pine(x,f(x)+30,s.R.uniform(210,330),'#2a1030','#47204a')
    g=s.grad((0,'#ffc65a',.55),(1,'#ffc65a',0),r=True);s.a(f'<ellipse cx="1130" cy="850" rx="620" ry="330" fill="{g}"/>')
    s.house(860,940,1.75,wall='#e7b7a0',roof='#4a1a38',win='#ffdf8a',door='#c8322a',smoke='#d99a9a')
    s.grass(f,1200,['#6a2c50','#3a1638','#8a3a4c','#b85a48'],30,0,W,900,1200)
    s.path([(1255,945),(1240,980),(1120,1030),(900,1090),(760,1260)],'#f2b45e','#4a2044',60,430)
    s.person(880,1120,250,skin=2,hair='#1d0c18',top='#f2a900',bot='#2b1838',style='long',arm='hold_r');s.person(985,1128,150,kind='child',skin=2,hair='#1d0c18',top='#e8501f',bot='#2b1838',style='bun',arm='up_l')
    s.maple(230,1190,290,['#a63a32','#c8501f','#7a2a44'],shade='#2a0a2a',light='#ffb45a');s.bush(1660,1200,170,['#5a2148','#a63a32'],shade='#1f0c26',light='#ffb45a');s.bush(480,1210,110,['#5a2148','#8a3a4c'],shade='#1f0c26',light='#ffb45a')
    return s
def children():
    s,f=base(3,[(0,'#8fd0dc'),(.7,'#e9f6ea')],[(600,60,'#9cc4c4','#cfe2cc'),(680,50,'#79a78a','#aecb93')],['#c4d765','#94b84a','#5d8a3a'],tl=('#4f7d56',44,17,['#8fb04f','#a9c25c','#f2a900']),gy=790,ga=22,sunp=(1500,220,62,'#fffbe6','#ffe9a0'))
    s.barn(140,f(300)+30,.8)
    s.grass(f,900,GR,24,0,W,800,1200);s.flowers(f,90,['#e8505b','#f2a900','#fff'],880,1190)
    # swing set
    def pole(a,b,c,d,w=16,k='#a6192e'):s.a(f'<path d="M{a} {b}L{c} {d}" stroke="{k}" stroke-width="{w}" stroke-linecap="round"/><path d="M{a-w*.22} {b}L{c-w*.22} {d}" stroke="#e2566a" stroke-width="{w*.25}" stroke-linecap="round"/>')
    s.a('<ellipse cx="1130" cy="1040" rx="430" ry="34" fill="#2f4a2a" opacity=".22"/>')
    pole(840,530,770,1040);pole(840,530,905,1010);pole(1420,530,1350,1010);pole(1420,530,1490,1040);pole(825,530,1435,530,20)
    s.a('<path d="M960 535L910 850M1010 535L968 850M1220 535L1264 830M1270 535L1322 830" stroke="#4a3a40" stroke-width="4"/>')
    s.a('<g transform="rotate(8 940 860)"><rect x="902" y="850" width="74" height="12" rx="4" fill="#f2a900"/></g><g transform="rotate(-9 1292 840)"><rect x="1256" y="832" width="74" height="12" rx="4" fill="#f2a900"/></g>')
    s.person(938,1000,200,kind='child',skin=3,hair='#1d0f12',top='#f47b20',bot='#33407a',style='curl',view='front',arm='up_l');s.person(1294,985,200,kind='child',skin=0,hair='#a8542a',top='#a6192e',bot='#5a3a5a',style='pig',view='front',arm='up_r')
    s.person(560,1120,235,kind='child',skin=1,hair='#24100f',top='#f2a900',bot='#7a2c55',style='none',view='front',arm='up_r')
    s.person(420,1130,400,skin=1,hair='#24100f',top='#7a2c55',bot='#33243f',style='long',view='front',arm='none',hold='l')
    s.a('<circle cx="1110" cy="1120" r="40" fill="#e8501f"/><path d="M1078 1097q32 26 66 2M1076 1140q34-22 66 2" stroke="#fff1d0" stroke-width="6" fill="none"/><ellipse cx="1112" cy="1162" rx="44" ry="7" fill="#2f4a2a" opacity=".3"/>')
    s.maple(1660,1130,280,['#7fae45','#9cc552','#5f9440'],shade='#234a2c',light='#f4f7a8');s.bush(90,1200,130,['#7fae45','#a9c25c'],shade='#234a2c',light='#f4f7a8')
    return s
def adoption():
    s,f=base(6,[(0,'#ffcf8a'),(.7,'#fff0cf')],[(600,70,'#d79a7e','#f0c496'),(690,50,'#a8704e','#d9a45c')],['#efb84a','#d98a2c','#a4501f'],lake=(735,840,'#fbdca8','#dda06c','#fffbe8',90),tl=('#7a4a44',34,16,['#c8602c','#e08a2c','#a63a32']),gy=850,ga=20,sunp=(900,470,120,'#fffaf0','#ffc85a'),clouds=((300,200,520,.6),(1480,260,560,.6)),cl=('#fffaf0','#fbdcae'))
    s.grass(f,1700,['#f7cf6a','#e8a23a','#c86a24','#a4501f'],32,0,W,850,1200)
    s.maple(300,1150,380,AUT);s.maple(1620,1180,310,AUT[1:4])
    for a in(dict(x=700,y=1120,h=390,skin=1,hair='#24100f',top='#a6192e',bot='#3a2440',style='none',arm='hold_r'),dict(x=835,y=1125,h=235,kind='child',skin=3,hair='#1d0f12',top='#f47b20',bot='#4a2a50',style='curl',arm='up_l'),dict(x=948,y=1128,h=200,kind='child',skin=0,hair='#8a4a24',top='#fff1d0',bot='#7a2c55',style='pig',arm='up_r'),dict(x=1078,y=1120,h=375,skin=0,hair='#6b3420',top='#5c2a5a',bot='#2b2038',style='long',hold='l')):x,y,h=a.pop('x'),a.pop('y'),a.pop('h');s.person(x,y,h,**a)
    s.bush(1250,1210,120,['#c8451f','#f2a900']);s.birds([(1200,240,1.4),(1280,200,1.1),(1340,260,.9)],'#7a3a3a');return s
def homevisit():
    s,f=base(8,[(0,'#a9d8dc'),(.7,'#f4f6e2')],[(560,60,'#a7c6c4','#d6e2cc'),(660,50,'#86ab84','#b7cd94')],['#b9cf62','#86aa46','#4f7a38'],tl=('#55805a',40,16,['#8fb04f','#c3d36e']),gy=790,ga=20)
    s.pine(1500,850,420,'#3f6a4c','#6a9a62');s.pine(1650,870,520,'#355c44','#5c8c58');s.pine(640,850,300,'#3f6a4c','#6a9a62')
    s.house(720,1010,2.35,wall='#fff4dd',roof='#a6192e',win='#bfe3e2',door='#f2a900')
    s.grass(f,700,GR,30,0,700,860,1200);s.grass(f,500,GR,30,1400,W,960,1200);s.flowers(f,60,['#e8505b','#f2a900','#fff'],1020,1190,1380,W,9);s.flowers(f,60,['#e8505b','#f2a900','#fff'],960,1190,300,800,9)
    s.path([(1240,1012),(1225,1040),(1130,1090),(960,1240)],'#f8e3b8','#86aa46',130,480)
    s.person(1150,1080,330,skin=3,hair='#1d0f12',top='#f47b20',bot='#3a2440',style='curl',view='front',baby='#fff1d0')
    s.person(900,1130,350,skin=0,hair='#6b3420',top='#5c2a5a',bot='#33243f',style='bun',arm='up_r',bag='#f2a900')
    s.maple(230,1160,330,['#7fae45','#9cc552','#5f9440'],shade='#234a2c',light='#f4f7a8');return s
def bridge():
    s,f=base(12,[(0,'#f7c9a0'),(.7,'#fff0d8')],[(520,80,'#cf9a9a','#f0c8b0'),(620,60,'#9a5a68','#cf8a74')],['#e0943a','#c06a2c','#7a3428'],tl=('#6b344a',50,17,AUT),gy=760,ga=14,sunp=(420,280,66,'#fffaf0','#ffd27a'))
    s.a(f'<path d="M0 930C300 900 560 960 900 940S1500 900 1800 940V1200H0Z" fill="{s.grad((0,"#7fb0b4"),(1,"#3f7284"))}"/>')
    for i in range(110):y=s.R.uniform(955,1195);L=s.R.uniform(20,130);s.a(f'<rect x="{s.R.uniform(0,W):.0f}" y="{y:.0f}" width="{L:.0f}" height="4" rx="2" fill="#e6f3e6" opacity="{s.R.uniform(.15,.6):.2f}"/>')
    s.a('<path d="M0 760Q150 760 330 800L420 1010Q250 1060 0 1050Z" fill="#b85f2a"/><path d="M1800 750Q1600 760 1470 800L1380 1010Q1560 1060 1800 1060Z" fill="#a4501f"/><path d="M330 800L420 1010 370 1030 280 810ZM1470 800L1380 1010 1440 1030 1530 810Z" fill="#7c5a58"/>')
    c='#a6192e';d='#6b0f22'
    s.a(f'<path d="M330 560H1470V812H330Z" fill="{d}"/>'+''.join(f'<path d="M{330+i*24} 560V812" stroke="#4a0a18" stroke-width="2"/>'for i in range(48)))
    s.a('<path d="M430 610H1370V740H430Z" fill="#ffe0a0"/>')
    s.person(760,775,150,skin=1,hair='#24100f',top='#f2a900',bot='#33243f',style='none',arm='hold_r',view='front');s.person(822,777,98,kind='child',skin=1,hair='#24100f',top='#e8501f',bot='#4a2a50',style='pig',arm='up_l',view='front')
    s.a(f'<rect x="430" y="726" width="940" height="16" fill="{c}"/>'+''.join(f'<rect x="{430+i*156.6-9:.0f}" y="604" width="18" height="140" fill="{c}"/>'for i in range(7))+''.join(f'<path d="M{439+i*156.6:.0f} 735L{578+i*156.6:.0f} 612" stroke="{d}" stroke-width="0"/>'for i in range(6)))
    s.a(f'<path d="M330 560H1470V604H330ZM330 742H1470V812H330Z" fill="{c}"/>'+''.join(f'<path d="M{330+i*24} 742V812M{330+i*24} 560V604" stroke="{d}" stroke-width="2"/>'for i in range(48)))
    s.a(f'<path d="M380 440H1420L1510 570H290Z" fill="#4a2a34"/><path d="M380 440H1420L1432 458H368Z" fill="#7a4a50"/><path d="M290 570H1510V584H290Z" fill="#fbf3e4"/><rect x="318" y="806" width="1164" height="22" fill="#4a2a34"/><rect x="318" y="828" width="1164" height="10" fill="#2a1220" opacity=".5"/>')
    s.a('<path d="M340 850H1460L1400 930H400Z" fill="#2f5a6c" opacity=".35"/>')
    s.maple(170,1080,290,AUT);s.maple(1650,1080,280,AUT[:4]);s.bush(420,1060,90,['#c8451f','#f2a900']);s.bush(1390,1060,90,['#c8451f','#f08a1f']);return s
def lake():
    s=S(15,W,H);s.sky((0,'#3a1a52'),(.35,'#a23a5c'),(.55,'#f07a3c'),(.7,'#ffd07a'));s.sun(1180,640,84,'#fff2c8','#ffb84a')
    for a in((420,250,620,.5),(1300,190,700,.5)):s.cloud(a[0],a[1],a[2],'#f7a06a',a[3],'#8a3a62')
    r=s.ridge(640,70,.5,4);s.hill(r,s.grad((0,'#7a3058'),(1,'#c85a48')));r=s.ridge(700,34,.5,17);s.hill(r,s.grad((0,'#54204a'),(1,'#8a3a50')))
    s.lake(715,1200,'#f7a45c','#4a1c4e','#ffe2a0',260,1180)
    for x,y,k in((620,800,1),(850,765,.6),(1500,820,1.2)):s.a(f'<g transform="translate({x} {y}) scale({k})"><path d="M-4-150V0" stroke="#3a1a3a" stroke-width="5"/><path d="M4-146Q70-70 60-14H4Z" fill="#fff1d6"/><path d="M-10-120Q-50-60-52-14H-10Z" fill="#f2a900"/><path d="M-66-4H76Q60 24 34 24H-40Q-60 20-66-4Z" fill="#a6192e"/><rect x="-60" y="26" width="120" height="5" fill="#ffe2a0" opacity=".5"/></g>')
    s.a('<path d="M0 1010H1800V1200H0Z" fill="#4a2030"/><path d="M0 1010H1800V1026H0Z" fill="#a4604a"/>'+''.join(f'<path d="M{i*75-40} 1026L{i*75-90} 1200" stroke="#2a1020" stroke-width="4"/>'for i in range(27)))
    for x in(110,900,1690):s.a(f'<rect x="{x-9}" y="430" width="18" height="600" fill="#2a1226"/>')
    s.lights(110,450,900,450,60,13);s.lights(900,450,1690,450,60,13)
    for a in(dict(x=300,h=330,skin=0,hair='#6b3420',top='#a6192e',bot='#2b1838',style='bun',view='back'),dict(x=420,h=350,skin=3,hair='#1d0f12',top='#f2a900',bot='#2b1838',style='none',view='back',arm='hold_r'),dict(x=530,h=200,kind='child',skin=3,hair='#1d0f12',top='#fff1d0',bot='#5a2148',style='curl',arm='up_l'),dict(x=1080,h=345,skin=1,hair='#24100f',top='#7a2c55',bot='#2b1838',style='long',arm='none'),dict(x=1190,h=335,skin=2,hair='#2c1518',top='#e8501f',bot='#2b1838',style='bun',baby='#fff1d0'),dict(x=1430,h=350,skin=0,hair='#c9b8b0',top='#33507a',bot='#2b1838',style='none')):x,h=a.pop('x'),a.pop('h');s.person(x,1130,h,**a)
    return s
def winter():
    s=S(21,W,H);s.sky((0,'#1f2a5a'),(.5,'#5a4a8a'),(.75,'#d98a9a'),(1,'#ffd9b0'))
    for i in range(80):s.a(f'<circle cx="{s.R.uniform(0,W):.0f}" cy="{s.R.uniform(0,380):.0f}" r="{s.R.uniform(1,3):.1f}" fill="#fff" opacity="{s.R.uniform(.3,1):.2f}"/>')
    r=s.ridge(600,80,.5,4);s.hill(r,s.grad((0,'#8f8fc4'),(1,'#d9b8cc')));r=s.ridge(690,50,.5,9);s.hill(r,s.grad((0,'#b9bce0'),(1,'#e6d4e4')));s.tline(r,0,W,60,'#3f4a78',19,snow='#e8ecfa')
    r=s.ridge(830,26,.5,2);s.hill(r,s.grad((0,'#f4f3fb'),(1,'#b4bce4')));f=lambda x:s.yat(r,x)
    g=s.grad((0,'#ffd27a',.6),(1,'#ffd27a',0),r=True)
    s.barn(1330,f(1400)+20,.95,snow='#fafaff');s.a(f'<ellipse cx="620" cy="860" rx="420" ry="190" fill="{g}"/>');s.house(420,900,1.3,wall='#f7dcc0',roof='#8e2a34',snow='#fafaff',smoke='#e6dcf0',win='#ffdc84')
    s.path([(700,905),(720,940),(860,990),(980,1060),(960,1250)],'#dfe2f6','#a4aedc',50,420)
    for x,h in((160,470),(290,350),(1230,300),(1700,520)):s.pine(x,1010 if x<400 else 960,h,'#2c4a5c','#47707a',snow='#fafaff')
    # lit tree
    s.pine(1130,1090,430,'#2f5a4a','#4c8262')
    for i in range(38):
        t=s.R.uniform(.12,.93);x=1130+s.R.uniform(-.46,.46)*430*.36*t;y=1090-430+430*.93*t;c=s.R.choice(['#ffd77a','#f0503c','#fff3c4','#f2a900']);s.a(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="7" fill="{c}"/><circle cx="{x:.0f}" cy="{y:.0f}" r="15" fill="{c}" opacity=".25"/>')
    s.a('<path d="M1130 632l9 20 22 2-17 15 5 22-19-11-19 11 5-22-17-15 22-2Z" fill="#ffd77a"/>')
    s.person(860,1120,310,skin=1,hair='#24100f',top='#a6192e',bot='#2b2a4a',style='none',hat='#f2a900',scarf='#fff1d0',view='front',arm='hug');s.person(735,1125,190,kind='child',skin=1,hair='#24100f',top='#f47b20',bot='#2b2a4a',style='none',hat='#a6192e',scarf='#f2a900',view='front',arm='up_r')
    for x,y,k,c,q in((868,1000,58,'#f2a900','#a6192e'),(1010,1110,80,'#a6192e','#ffd77a'),(1075,1125,56,'#f47b20','#fff1d0'),(1215,1118,70,'#33507a','#ffd77a')):s.a(f'<g transform="translate({x-k/2} {y-k*.8})"><rect width="{k}" height="{k*.8}" fill="{c}"/><rect x="{k*.7}" width="{k*.3}" height="{k*.8}" fill="#2a0818" opacity=".25"/><rect x="{k*.42}" width="{k*.16}" height="{k*.8}" fill="{q}"/><path d="M{k/2} 0Q{k*.1}-{k*.4} {k*.2}-{k*.05}ZM{k/2} 0Q{k*.9}-{k*.4} {k*.8}-{k*.05}Z" fill="{q}"/></g>')
    s.snowfall(330);return s
def town():
    s,f=base(18,[(0,'#f9d7a8'),(.7,'#fff3dc')],[(560,70,'#c9a0a8','#f0cdb0'),(650,60,'#8a5a6a','#c98a78')],['#e0a24a','#c07a34','#8a4a2a'],tl=('#6b3a50',44,16,AUT),gy=800,ga=12,sunp=(1420,250,62,'#fffaf0','#ffd27a'))
    s.a('<g transform="translate(880 830)"><rect x="0" y="-260" width="250" height="260" fill="#d9c0b4"/><path d="M-14-256L125-350 264-256Z" fill="#6d2430"/><rect x="82" y="-430" width="86" height="430" fill="#fbf3e4"/><rect x="138" y="-430" width="30" height="430" fill="#d3b7ae"/><path d="M74-430L125-660 176-430Z" fill="#8e2a34"/><path d="M125-660L176-430H142Z" fill="#5c1826"/><path d="M125-700V-650M111-684H139" stroke="#5c1826" stroke-width="0"/><rect x="106" y="-400" width="38" height="60" rx="19" fill="#4a2a44"/><circle cx="125" cy="-300" r="22" fill="#ffe7b0" stroke="#5c1826" stroke-width="4"/><path d="M125-300v-14M125-300h10" stroke="#5c1826" stroke-width="4"/><path d="M100 0V-70Q125-100 150-70V0Z" fill="#a6192e"/></g>')
    C=['#a6192e','#f0b04a','#fbf3e4','#c8602c','#7a4a62','#e7c8a4','#8e2a34'];x=60;R=s.R
    for i in range(9):
        w=R.randint(150,190);h=R.randint(230,330);c=C[i%7];
        if 830<x+w/2<1180:x=1160
        if x>1700:break
        dk=mix(c,'#2a0a1e',.35);t='#fff6e2' if c!='#fbf3e4' else '#a6192e';y=850
        s.a(f'<rect x="{x}" y="{y-h}" width="{w}" height="{h}" fill="{c}"/><rect x="{x+w-26}" y="{y-h}" width="26" height="{h}" fill="{dk}" opacity=".55"/>'+(f'<path d="M{x-8} {y-h}L{x+w/2} {y-h-74} {x+w+8} {y-h}Z" fill="{mix(c,"#2a0a1e",.55)}"/>' if i%2 else f'<rect x="{x-8}" y="{y-h-16}" width="{w+16}" height="20" fill="{mix(c,"#2a0a1e",.5)}"/>'))
        for a in range(3):
            for b in range(int((h-110)//74)+1):s.a(f'<rect x="{x+18+a*(w-50)/2.6:.0f}" y="{y-h+26+b*74}" width="28" height="42" fill="{R.choice(["#ffd98a","#ffe9b8","#8fb4bc"])}" stroke="{t}" stroke-width="4"/>')
        s.a(f'<rect x="{x+10}" y="{y-78}" width="{w-20}" height="78" fill="#3a1a30"/><rect x="{x+18}" y="{y-60}" width="{w-84}" height="46" fill="#ffd98a"/><rect x="{x+w-56}" y="{y-66}" width="34" height="66" fill="{dk}"/><path d="M{x+6} {y-90}H{x+w-6}L{x+w+4} {y-64}H{x-4}Z" fill="{t}"/>'+''.join(f'<path d="M{x+6+j*(w-12)/6:.0f} {y-90}h{(w-12)/12:.0f}l3 26h-{(w-8)/12:.0f}Z" fill="{"#a6192e" if t!="#a6192e" else "#f2a900"}"/>'for j in range(6)))
        x+=w+6
    s.a('<path d="M0 850H1800V1200H0Z" fill="#e6bd84"/><path d="M0 850H1800V872H0Z" fill="#b8804e"/><path d="M0 1010H1800V1200H0Z" fill="#c78f5a"/>'+''.join(f'<path d="M{i*150} 872L{i*190-200} 1010" stroke="#c99a62" stroke-width="3"/>'for i in range(13)))
    for x in(170,760,1300,1700):s.maple(x,985,120,AUT,dens=.5)
    for a in(dict(x=420,y=1110,h=330,skin=3,hair='#1d0f12',top='#33507a',bot='#2b1838',style='none',view='front'),dict(x=560,y=1120,h=310,skin=0,hair='#8a4a24',top='#a6192e',bot='#3a2440',style='long',view='front',baby='#fff1d0'),dict(x=980,y=1090,h=300,skin=2,hair='#2c1518',top='#f47b20',bot='#3a2440',style='bun',view='back',arm='hold_r'),dict(x=1085,y=1095,h=180,kind='child',skin=2,hair='#2c1518',top='#f2a900',bot='#5a2148',style='pig',arm='up_l'),dict(x=1480,y=1130,h=340,skin=0,hair='#d9ccc4',top='#7a2c55',bot='#33243f',style='bun',view='front')):x,y,h=a.pop('x'),a.pop('y'),a.pop('h');s.person(x,y,h,**a)
    return s
def roots():
    s,f=base(23,[(0,'#f4c08a'),(.7,'#fff0d4')],[(470,60,'#cf9a8a','#f0c8a0'),(550,50,'#9a5a4e','#d08a5c')],['#d98a2c','#a4501f'],tl=('#7a4038',38,16,AUT),gy=640,ga=10,sunp=(1330,230,66,'#fffaf0','#ffd27a'))
    s.grass(f,500,['#f7cf6a','#e8a23a','#a4501f'],24,0,W,630,730)
    s.a(f'<path d="M0 725Q450 700 900 722T1800 715V1200H0Z" fill="{s.grad((0,"#6b2f2a"),(.5,"#4a1a28"),(1,"#2a0e1e"))}"/>')
    R=s.R
    for i in range(90):s.a(f'<ellipse cx="{R.uniform(0,W):.0f}" cy="{R.uniform(770,1190):.0f}" rx="{R.uniform(6,24):.0f}" ry="{R.uniform(4,12):.0f}" fill="#8a4a3c" opacity=".5"/>')
    def rt(x,y,a,l,w,d):
        x1=x+math.cos(a)*l;y1=min(1185,y+math.sin(a)*l);mx=(x+x1)/2+R.uniform(-20,20);my=(y+y1)/2+R.uniform(-16,16)
        s.a(f'<path d="M{x:.0f} {y:.0f}Q{mx:.0f} {my:.0f} {x1:.0f} {y1:.0f}" stroke="{mix("#f2b45e","#a4501f",R.random()*.7)}" stroke-width="{w:.1f}" fill="none" stroke-linecap="round"/>')
        if d:
            for q in(-.42,.38):rt(x1,y1,a+q*R.uniform(.6,1.3),l*.76,w*.64,d-1)
    for a in(.25,.7,1.15,1.57,2.0,2.45,2.9):rt(620,700,a,150,30,4)
    s.maple(620,735,300,AUT)
    s.person(1080,745,270,skin=1,hair='#24100f',top='#a6192e',bot='#33243f',style='long',view='front',arm='up_l');s.person(1200,745,262,skin=1,hair='#c9b8b0',top='#5c2a5a',bot='#33243f',style='bun',view='front',arm='none')
    return s
def van():
    s,f=base(31,[(0,'#bfe0e2'),(.7,'#fff1d2')],[(520,90,'#b79ab0','#e6c6bc'),(620,70,'#8a5a70','#cc8a78')],['#e6a93e','#c9782c','#8a4326'],lake=(705,790,'#d6e8e2','#8fb8bc','#ffffff',60),tl=('#6b3a50',44,17,AUT),gy=800,ga=30,sunp=(300,250,60,'#fffaf0','#ffe0a0'),clouds=((760,190,520,.8),(1430,260,560,.7)))
    s.grass(f,1000,['#f7cf6a','#e8a23a','#a4501f'],26,0,W,810,960)
    s.barn(1330,f(1400)+30,.62);s.house(260,f(330)+30,.62,wall='#fff4dd',roof='#7a3a4c')
    s.a('<path d="M0 985Q500 930 950 965T1800 940V1130Q1300 1160 900 1140T0 1165Z" fill="#5a4a5c"/><path d="M0 985Q500 930 950 965T1800 940V956Q1400 975 950 980T0 1000Z" fill="#8a7684"/>'+''.join(f'<path d="M{i*150+20} {1072-10*math.sin(i*.55):.0f}l80 {-3 if i%2 else 2}" stroke="#ffd98a" stroke-width="9" stroke-linecap="round"/>'for i in range(12)))
    s.a('<g transform="translate(700 1085)"><ellipse cx="260" cy="8" rx="320" ry="18" fill="#1f0c26" opacity=".35"/><path d="M0-60V-250Q0-285 36-285H380Q412-285 430-258L490-165 548-146Q566-140 566-118V-60Q566-40 546-40H20Q0-40 0-60Z" fill="#fff6e6"/><path d="M0-118H566V-60Q566-40 546-40H20Q0-40 0-60Z" fill="#a6192e"/><path d="M0-130H566V-116H0Z" fill="#f2a900"/><path d="M300-255H374Q394-255 406-238L450-168H300Z" fill="#7fb0b8"/><path d="M300-255H330L372-168H300Z" fill="#b9dade"/><rect x="40" y="-255" width="100" height="84" rx="8" fill="#7fb0b8"/><rect x="164" y="-255" width="100" height="84" rx="8" fill="#7fb0b8"/><path d="M282-268V-46M150-268V-46" stroke="#d8c8bc" stroke-width="4"/><path d="M212-86C190-102 182-110 182-122 182-132 189-138 198-138 204-138 209-135 212-130 215-135 220-138 226-138 235-138 242-132 242-122 242-110 234-102 212-86Z" transform="translate(-122 20)" fill="#ffd25e"/><rect x="546" y="-128" width="20" height="22" rx="6" fill="#ffe9a0"/><rect x="-6" y="-72" width="20" height="26" rx="4" fill="#5a2a30"/><g fill="#2b1826"><circle cx="118" cy="-34" r="46"/><circle cx="450" cy="-34" r="46"/></g><g fill="#d9ccc4"><circle cx="118" cy="-34" r="22"/><circle cx="450" cy="-34" r="22"/></g><circle cx="352" cy="-196" r="17" fill="#8a5236"/><path d="M334-198Q334-218 352-218 372-218 370-196 362-208 334-198Z" fill="#24100f"/><path d="M330-168Q334-180 352-180T376-168Z" fill="#f47b20"/></g>')
    s.maple(110,1190,270,AUT);s.maple(1660,1200,300,AUT[:4]);s.bush(480,1210,120,['#c8451f','#f2a900']);s.bush(1330,1215,100,['#b82a24','#f08a1f']);return s
def rbase(seed,wall,floor,sill):
    s=S(seed,W,H);s.a(f'<rect width="{W}" height="{H}" fill="{s.grad((0,wall),(1,mix(wall,"#fff0d0",.35)))}"/><path d="M0 860H1800V1200H0Z" fill="{s.grad((0,floor),(1,mix(floor,"#3a1020",.3)))}"/><path d="M0 842H1800V866H0Z" fill="#fff4e0"/>')
    for i in range(14):s.a(f'<path d="M{i*150-60} 866L{i*210-480} 1200" stroke="{mix(floor,"#3a1020",.28)}" stroke-width="4"/>')
    return s
def window(s,x,y,w,h,sky,hill,tree):
    s.a(f'<clipPath id="w{x}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><rect x="{x-22}" y="{y-22}" width="{w+44}" height="{h+44}" fill="#fffaf0"/><g clip-path="url(#w{x})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{s.grad(*sky)}"/><path d="M{x} {y+h*.62}Q{x+w*.3} {y+h*.4} {x+w*.55} {y+h*.58}T{x+w} {y+h*.5}V{y+h}H{x}Z" fill="{hill[0]}"/><path d="M{x} {y+h*.8}Q{x+w*.4} {y+h*.66} {x+w} {y+h*.8}V{y+h}H{x}Z" fill="{hill[1]}"/>')
    s.maple(x+w*.74,y+h*1.02,h*.27,tree,dens=.5);s.maple(x+w*.2,y+h*1.0,h*.17,tree,dens=.5)
    s.a(f'</g><path d="M{x+w/2} {y}V{y+h}M{x} {y+h*.42}H{x+w}" stroke="#fffaf0" stroke-width="14"/><rect x="{x-40}" y="{y+h+18}" width="{w+80}" height="22" fill="#fffaf0"/><rect x="{x-40}" y="{y+h+34}" width="{w+80}" height="8" fill="#8a4a3c" opacity=".35"/>')
def plant(s,x,y,k,c=('#4f7d46','#7fae55')):
    for i,a in enumerate((-70,-48,-24,0,24,48,70,-60,35)):s.a(f'<g transform="translate({x} {y-90*k}) rotate({a}) scale({k})"><path d="M0 0Q-34-90 0-190Q34-90 0 0Z" fill="{c[i%2]}"/><path d="M0 0V-170" stroke="#2f5a34" stroke-width="3"/></g>')
    s.a(f'<g transform="translate({x} {y}) scale({k})"><path d="M-56-100H56L42 0H-42Z" fill="#c8602c"/><path d="M14-100H56L42 0H16Z" fill="#8e3a24"/><rect x="-62" y="-112" width="124" height="20" fill="#e07a3c"/></g>')
def seated(x,y,k,skin,hair,top,bot,flip=False,style=''):
    sk=SK[skin];d=mix(top,'#2a0a1e',.28)
    return f'<g transform="translate({x} {y}) scale({-k if flip else k} {k})"><path d="M-34-120Q-30-20 6-22H96Q112-22 112-4L118 118H88L80 24H-16Q-44 20-44-40Z" fill="{bot}"/><path d="M86 112H122L142 128H86Z" fill="#3b1d22"/><path d="M-46-160Q-40-198-4-198 34-196 38-156L36-20H-42Z" fill="{top}"/><path d="M10-198Q36-190 38-156L36-20H8Z" fill="{d}"/><path d="M-14-160Q24-160 28-120L34-78 86-62 82-42 14-56Q-8-96-14-160Z" fill="{mix(top,"#ffe9b8",.25)}"/><circle cx="88" cy="-52" r="12" fill="{sk}"/><rect x="-14" y="-218" width="26" height="28" fill="{mix(sk,"#2a0a1e",.18)}"/><circle cx="2" cy="-246" r="36" fill="{sk}"/><path d="M-40-232Q-50-296 4-292 44-290 34-250 14-270-8-262-14-240-22-222Z" fill="{hair}"/>'+(f'<path d="M-40-240Q-58-190-40-150L-10-160Q-26-200-18-232Z" fill="{hair}"/>' if style=='long' else f'<circle cx="-30" cy="-288" r="20" fill="{hair}"/>' if style=='bun' else '')+f'<circle cx="20" cy="-246" r="3.6" fill="#2a1220"/><path d="M14-226Q22-220 30-228" fill="none" stroke="#7a2a2a" stroke-width="3.5" stroke-linecap="round"/></g>'
def chair(x,y,k,c,flip=False):
    d=mix(c,'#2a0a1e',.35);l=mix(c,'#ffe9b8',.25)
    return f'<g transform="translate({x} {y}) scale({-k if flip else k} {k})"><ellipse cx="20" cy="140" rx="190" ry="16" fill="#2a1020" opacity=".25"/><path d="M-90 100L-104 140H-90L-70 100ZM110 100L128 140H114L92 100Z" fill="#4b2522"/><path d="M-120-210Q-118-260-66-260H-10Q34-258 38-210L44 20H-116Z" fill="{c}"/><path d="M-120-210Q-118-260-66-260L-50-250Q-92-240-94-200L-90 20H-116Z" fill="{l}"/><path d="M-116 0H120Q134 0 134 18V104H-116Z" fill="{d}"/></g>'
def chairarm(x,y,k,c,flip=False):
    return f'<g transform="translate({x} {y}) scale({-k if flip else k} {k})"><path d="M-128-60Q-128-92-96-92H70Q104-92 104-62 104-36 78-36H-64V104H-128Z" fill="{mix(c,"#ffe9b8",.12)}"/><path d="M-64-36H78V104H-64Z" fill="{mix(c,"#2a0a1e",.16)}"/></g>'
def room():
    s=rbase(41,'#f3b98a','#b8683c','')
    window(s,620,130,560,480,[(0,'#ffd9a0'),(1,'#fff3da')],('#a8707f','#d98a35'),AUT)
    s.a('<path d="M540 90Q600 380 520 700H440Q500 380 470 90ZM1260 90Q1200 380 1280 700H1360Q1300 380 1330 90Z" fill="#a6192e"/><path d="M505 90Q560 380 490 700H470Q530 380 490 90ZM1295 90Q1240 380 1310 700H1330Q1270 380 1310 90Z" fill="#6b0f22"/><rect x="420" y="76" width="960" height="18" rx="9" fill="#5a2a30"/><ellipse cx="900" cy="1080" rx="720" ry="105" fill="#fbe3b4"/><ellipse cx="900" cy="1080" rx="640" ry="88" fill="#e8a23a"/><ellipse cx="900" cy="1080" rx="590" ry="78" fill="#fbe3b4"/>')
    g=s.grad((0,'#fff1c0',.8),(1,'#fff1c0',0),r=True)
    s.a(f'<circle cx="1590" cy="380" r="300" fill="{g}"/><path d="M1584 360H1596V980H1584Z" fill="#5a2a30"/><path d="M1520 370L1548 250H1632L1660 370Z" fill="#fff1c4"/><path d="M1610 250H1632L1660 370H1622Z" fill="#f2cf84"/><ellipse cx="1590" cy="984" rx="70" ry="14" fill="#5a2a30"/>')
    for x,y,w,h,c in((150,190,130,170,'#7fae55'),(310,250,110,110,'#a6192e')):s.a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fffaf0"/><rect x="{x+14}" y="{y+14}" width="{w-28}" height="{h-28}" fill="{mix(c,"#fff0d0",.5)}"/><path d="M{x+14} {y+h-14}V{y+h*.6}Q{x+w*.4} {y+h*.35} {x+w*.6} {y+h*.62}T{x+w-14} {y+h*.55}V{y+h-14}Z" fill="{c}"/>')
    plant(s,190,1000,1.35)
    s.a(chair(560,960,1.25,'#5c2a5a')+seated(545,965,1.25,1,'#24100f','#f2a900','#33243f',style='long')+chairarm(560,960,1.25,'#5c2a5a'))
    s.a(chair(1250,960,1.25,'#c8451f',True)+seated(1265,965,1.25,0,'#8a4a24','#33507a','#4a2a40',True,'bun')+chairarm(1250,960,1.25,'#c8451f',True))
    s.a('<ellipse cx="905" cy="1090" rx="120" ry="14" fill="#2a1020" opacity=".25"/><path d="M860 965L830 1090H844L880 965ZM950 965L980 1090H966L930 965Z" fill="#4b2522"/><ellipse cx="905" cy="960" rx="135" ry="26" fill="#8e4a34"/><ellipse cx="905" cy="953" rx="135" ry="24" fill="#c07a4c"/><path d="M850 910H890V946Q870 956 850 946Z" fill="#fffaf0"/><path d="M890 918q18 0 16 14t-18 10" fill="none" stroke="#fffaf0" stroke-width="6"/><path d="M930 912H970V946Q950 956 930 946Z" fill="#a6192e"/><path d="M862 896q-8-14 2-24t0-22M944 898q-8-14 2-24t0-22" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".7"/>');return s
def playroom():
    s=rbase(43,'#a9d6d2','#d99a55','')
    window(s,230,120,480,420,[(0,'#9ad4e0'),(1,'#f0f7e4')],('#79a78a','#a9c25c'),['#7fae45','#9cc552','#5f9440'])
    s.a('<rect x="960" y="250" width="640" height="420" fill="#b8683c"/><rect x="980" y="270" width="600" height="380" fill="#8a4326"/><path d="M960 454H1600V474H960Z" fill="#c9784a"/><rect x="1262" y="270" width="18" height="380" fill="#c9784a"/>')
    x=996
    for i in range(12):
        w=s.R.randint(16,26);h=s.R.randint(110,160);s.a(f'<rect x="{x}" y="{454-h}" width="{w}" height="{h}" fill="{s.R.choice(["#a6192e","#f2a900","#fff1d0","#33507a","#5f9440","#f47b20"])}"/>');x+=w+3
    s.a('<circle cx="1360" cy="410" r="44" fill="#f47b20"/><path d="M1322 392q38 30 76 0" stroke="#fff1d0" stroke-width="7" fill="none"/><path d="M1440 454V380H1550V454Z" fill="#33507a"/><path d="M1440 380L1495 336 1550 380Z" fill="#a6192e"/><rect x="1480" y="412" width="30" height="42" fill="#ffd98a"/><g transform="translate(1080 560)"><circle cx="0" cy="40" r="48" fill="#c07a4c"/><circle cx="0" cy="-26" r="36" fill="#c07a4c"/><circle cx="-28" cy="-56" r="15" fill="#8e4a34"/><circle cx="28" cy="-56" r="15" fill="#8e4a34"/><ellipse cx="0" cy="-16" rx="16" ry="12" fill="#f0d0a8"/><circle cx="-12" cy="-34" r="4" fill="#2a1220"/><circle cx="12" cy="-34" r="4" fill="#2a1220"/><circle cx="0" cy="-20" r="5" fill="#2a1220"/></g><rect x="1310" y="560" width="230" height="90" fill="#f2a900"/><rect x="1370" y="590" width="110" height="18" rx="9" fill="#8a4326"/>')
    for i in range(9):s.a(f'<path d="M{760+i*110} 60L{815+i*110} 150 {870+i*110} 60Z" fill="{["#a6192e","#f2a900","#fff1d0","#f47b20"][i%4]}"/>')
    s.a('<path d="M740 58H1800" stroke="#5a2a30" stroke-width="6"/><ellipse cx="900" cy="1050" rx="760" ry="125" fill="#a6192e"/><ellipse cx="900" cy="1050" rx="640" ry="102" fill="#f2a900"/><ellipse cx="900" cy="1050" rx="500" ry="78" fill="#fff1d0"/>')
    s.person(520,1075,470,skin=3,hair='#1d0f12',top='#5c2a5a',bot='#33243f',style='curl',view='front',hold='l',arm='hold_r')
    s.person(700,1085,250,kind='child',skin=0,hair='#c8762c',top='#a6192e',bot='#33507a',style='pig',view='front',arm='up_l')
    s.person(1290,1080,255,kind='child',skin=1,hair='#24100f',top='#f47b20',bot='#4a2a50',style='none',view='front',arm='up_l')
    s.person(1450,1100,225,kind='child',skin=2,hair='#2c1518',top='#7fae45',bot='#5a2148',style='bun',view='front')
    for x,y,c,l in((880,1080,'#33507a',''),(960,1080,'#a6192e',''),(1040,1080,'#7fae45',''),(920,1002,'#f47b20',''),(1000,1002,'#5c2a5a',''),(960,924,'#f2a900','')):s.a(f'<rect x="{x}" y="{y-76}" width="76" height="76" fill="{c}"/><rect x="{x+54}" y="{y-76}" width="22" height="76" fill="{mix(c,"#2a0a1e",.3)}"/><path d="M{x+27} {y-54}v32m-16-16h32" stroke="{mix(c,"#ffffff",.6)}" stroke-width="7" stroke-linecap="round" transform="rotate({s.R.choice([0,45])} {x+27} {y-38})"/>')
    plant(s,1700,1010,1.1);return s
A=dict(van=van,room=room,playroom=playroom,hero=hero,pregnant=pregnant,treatment=treatment,children=children,adoption=adoption,homevisit=homevisit,bridge=bridge,lake=lake,winter=winter,town=town,roots=roots)
if __name__=='__main__':
    for n in sys.argv[1:]or A:open(n+'.svg','w').write(A[n]().svg())
