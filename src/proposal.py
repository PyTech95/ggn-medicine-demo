"""Osprey Lines note, no price in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,G,tb=ns['a'],ns['G'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/ferry/';P='/home/user/os/public/'
CSS=ns['CSS'].replace('Bri','Rd').replace('/home/user/ff/public/bg.woff2',P+'rd.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','500 900').replace('#10262b','#13233b').replace('#f5b83d','#ffcfb5').replace('#6d858c','#6d7d92').replace('#c3d3d6','#cdd6df')
F=f"@font-face{{font-family:Rt;src:url({P}rt.woff2);font-weight:400 700}}body{{font-family:Rt!important}}h1,h2,h3{{font-family:Rd!important}}.top img{{border:0;border-radius:6pt}}.top{{margin:0 0 12pt}}h1.t{{color:#10294a;font-size:31pt;letter-spacing:-.03em;line-height:1;margin-bottom:8pt}}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Tickets and times for Osprey Lines: a first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">One place for every sailing time</h1><p class="by">A first note for Osprey Lines Ltd, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Osprey Lines team,</p>
<p>People plan flights, weddings and funerals around your boats. The first thing they need is one sure answer: when does the next one leave? We built a working concept that starts with this answer and carries it to the ticket, the office and the dock.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Next boat, times, reservation, ticket.</div><div class="hi"><b>2. DEMO LOGIN: three staff roles</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Ticket office, dock, manager.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today, on ospreylines.com','In the concept'),[
('<b>Times and fares are pictures.</b> A screen reader cannot read them aloud, a search engine cannot answer with them, and a phone shows small letters','Real text. You change a time once, and the website and the tickets follow'),
('<b>No online reservation</b> that we could find','A seat in about a minute, for one boat or two, with a return. No account needed'),
('<b>“Subject to Change without Notice”</b>','Each ticket holder gets a message. Who prefers a call stands on a list for the office'),
('<b>The Contact menu leads to the front page</b>','Phone numbers and addresses on the page where people need them'),
('<b>Grenada to Petite Martinique</b> needs two boats and two harbours in Carriacou','One ticket shows both boats and the road between them')],('50%','50%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The next boat, first of all</figcaption></figure><figure><img src="m2.jpg"><figcaption>One ticket for two boats</figcaption></figure><figure><img src="m3.jpg"><figcaption>Manager: a new time</figcaption></figure><figure><img src="m4.jpg"><figcaption>Dock: people and bags</figcaption></figure></div>
<h3>What stays as it is</h3><p>Cash at the office and on the dock. The phone. Your people, who know the travellers by name. Card payment can come later, if you want it.</p>
<h2 {nb}>How we would do it</h2>
{tb(('Step','What happens','What we need from you'),[('<b>1. Talk</b>','One call with the office and one with someone from the dock. We learn your real times, fares and rules','Two short calls'),('<b>2. Website first</b>','Times and fares as text, on a site that you can edit yourselves','The current timetable'),('<b>3. Tickets</b>','Reservations and the office screen, tried on one route','One route and one person who tries it'),('<b>4. Dock and messages</b>','Boarding check, bag tags, WhatsApp and text messages','A phone for the dock'),('<b>5. Busy days</b>','Extra boats for Carnival and Regatta','Your plan for those days')],('22%','48%','30%'))}
<p>You could stop after step 2 and already have a better website. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security</h3><p>Separate accounts for office, dock and manager, with a second step for the manager. Encrypted connections, tested backups, and a security test before launch. Passenger names and phone numbers are kept only as long as you decide. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h3>What you should know</h3>
<ul><li>We have not finished a ferry ticket system for a customer yet. That is why we made this concept first.</li><li>We did not copy your own timetable from the pictures. Times and fares in the concept come from ourcarriacou.com and puregrenada.com and may be out of date. Fares to Petite Martinique, seat numbers and the 45-minute rule are examples.</li><li>Passengers and staff are made up. The office photo was made with AI. AI tools helped us write the code and this note. The concept sends no messages and takes no money.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
