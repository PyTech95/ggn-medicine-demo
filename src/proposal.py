"""Car scheme note, no price in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/lifts/';P='/home/user/rr/public/'
CSS=ns['CSS'].replace('Bri','Op').replace('/home/user/ff/public/bg.woff2',P+'op.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','100 900').replace('#10262b','#18211d').replace('#f5b83d','#ffe680').replace('#6d858c','#6a766f').replace('#c3d3d6','#cfd6d1')
F=f"@font-face{{font-family:Mu;src:url({P}mu.woff2);font-weight:200 1000}}body{{font-family:Mu!important}}h1,h2,h3{{font-family:Op!important;letter-spacing:-.012em!important;font-weight:750!important}}.top img{{border:0}}.top{{margin:0 0 12pt}}h1.t{{color:#00513b;font-size:27pt;line-height:1.05;margin-bottom:8pt}}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>A lift, seen from every side: a first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">A lift, seen from every side</h1><p class="by">A first note for Ivybridge Ring &amp; Ride, with a working concept for the car scheme<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Alex, dear trustees,</p>
<p>Your website says that the car scheme can only take people to medical appointments now, because there are too few volunteer drivers. We cannot find you drivers from India. But we could build something that makes each driver’s time go further, and that shows neighbours exactly where two free hours would help. This is a working concept of it.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Plan a lift, see the trip and the fare.</div><div class="hi"><b>2. DEMO LOGIN: three roles</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Coordinator, driver, trustee.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>By phone, 9 to 12,</b> two working days ahead','People can also ask online at any hour. “Someone rings” asks the same questions, and tells you what to say about time and fare'),
('<b>The fare is known late,</b> because it depends on where the driver lives','A range at once. The exact fare with the driver’s name, and how it is made up: booking fee, 55p and 60p a mile, at least £6.60'),
('<b>You match lift and driver</b>','Free drivers first, the nearest on top. That is also the lowest fare for the passenger'),
('<b>Cash, a mileage calculator, and a receipt</b> for the cash office at Derriford','Three taps by the driver. Cash, miles and receipt are written down'),
('<b>Too few drivers</b>','“Drive for us” shows real gaps, such as Friday afternoon, about three hours. No names, no villages. Trustees see which half day is short')],('42%','58%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The trip and the fare</figcaption></figure><figure><img src="m2.jpg"><figcaption>Coordinator: who can drive?</figcaption></figure><figure><img src="m3.jpg"><figcaption>Driver: yes, or not this time</figcaption></figure><figure><img src="m4.jpg"><figcaption>Trustee: the year</figcaption></figure></div>
<h3>What stays as it is</h3><p>The phone, your office hours, cash, your fares and your rules. Someone who never goes online notices nothing, except that the answer comes sooner. The buses are not part of this concept.</p>
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>Weeks 1 to 2</b>','We go through one real week of lifts with you, without names','Your way of working'),('<b>Weeks 3 to 6</b>','Asking, matching, the driver’s phone page and receipts','Two drivers who try it'),('<b>Weeks 7 to 8</b>','Paper and the new way side by side, then it opens','One hour with the drivers')],('20%','48%','32%'))}
<p>The weeks are our first estimate. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security and privacy</h3><p>Your lists say who is ill and when a house is empty. So each person signs in with their own account and a second step, a driver sees a phone number only after saying yes, and old details are deleted after a time that you set. Data would be stored in the UK, connections are encrypted, backups are tested, and a security test comes before launch. We would write down with you how UK data protection law is met, including our access from India. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h3>What you should know</h3>
<ul><li>We have not built a car scheme before. That is why we made this concept first.</li><li>Fares, rules and places come from your public pages, read on 28 December 2026. People, drivers and yearly numbers are made up. Miles and minutes are worked out from the map, so every fare is an example.</li><li>The photos were made with AI and show no real people or places. AI tools helped us write the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
