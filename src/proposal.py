"""Railway note, no price of ours in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/railway/';P='/home/user/rw/public/'
CSS=ns['CSS'].replace('Bri','Sa').replace('/home/user/ff/public/bg.woff2',P+'sa.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','400 700').replace('#10262b','#14213a').replace('#f5b83d','#f7c31f').replace('#6d858c','#6a7488').replace('#c3d3d6','#d3d8e2')
F=".g4 img{aspect-ratio:39/62;object-fit:cover;object-position:top}body{font-family:Sa!important}h1,h2,h3{letter-spacing:-.01em!important;font-weight:700!important}.top img{border:0}.top{margin:0 0 12pt}h1.t{color:#b8281b;font-size:31pt;line-height:1.05;margin-bottom:8pt}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Drive an engine at Apedale: a first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">Which day can I drive the engine?</h1><p class="by">A first note for the Apedale Valley Light Railway, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear volunteers of the Apedale Valley Light Railway,</p>
<p>Your driver experiences are booked by phone or email: a guest says a date, and somebody has to look, answer and ask for a deposit. This is a working concept in which guests see the free days of the season and book one. Before that they can take the regulator themselves, in 3D, and try to stop at the board.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Let go of the brake.</div><div class="hi"><b>2. DEMO LOGIN: three people</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Organiser, driver, station shop.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>A phone call or an email</b> with a date that may not be free','Every free day of the season is on the page. A guest books one at once'),
('<b>The details are in a PDF leaflet</b> from 2025','One page, with the day hour by hour and your rules: 21 or over, no alcohol, able to climb on and off'),
('<b>A deposit,</b> arranged by hand','Paid by card with the booking'),
('<b>Fire risk in summer 2026:</b> could steam run or not?','One tap changes the public page. Each guest gets days that are really free, or an old diesel on the same day'),
('<b>Volunteers</b> teach when they can','They tap the days they cannot come. The organiser sees which guest has no instructor'),
('<b>A present</b> for somebody needs a call too','A gift card to print in a minute. The person chooses the day'),
('<b>Rides on the engine</b> are paid in the shop','The shop sees which trains still have a place')],('42%','58%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>Try it on a phone</figcaption></figure><figure><img src="m2.jpg"><figcaption>The guest’s day</figcaption></figure><figure><img src="m3.jpg"><figcaption>Too dry for steam</figcaption></figure><figure><img src="m4.jpg"><figcaption>The organiser</figcaption></figure></div>
<h3>What stays as it is</h3><p>The phone, your prices and your rules. The volunteers decide who drives and when it is safe to run. Guests without internet still call, and you type them in once.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>Weeks 1 and 2</b>','The real season, experiences, deposit and rules','Your running days and an hour of questions'),('<b>Weeks 3 to 5</b>','Public days, booking, card payments, messages, gift cards','A bank account for the payments'),('<b>Week 6</b>','Volunteers, dry days, the shop','Two or three volunteers who try it'),('<b>Week 7</b>','Start, next to the phone and email','')],('22%','46%','32%'))}
<p>The weeks are our first estimate. You can also take only one part, such as the free days and the gift cards. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security and privacy</h3><p>Each volunteer signs in with their own account and a second step. The public sees only which days are free. Card details go to a licensed payment company and never to us or to you. Old bookings are deleted after a time that you set. Data would be stored in the UK, connections are encrypted, backups are tested, and a security test comes before launch. We would write down with you how UK data protection law is met, including our access from India. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>What you should know</h3>
<ul><li>We have not built a booking system for a railway before. That is why we made this concept first.</li><li>Ready-made booking services for railways and attractions exist. Ask us on the call where our way would be better for you, and where it would not.</li><li>The experiences, your charges, hours, age rules, train times and stations come from your public pages, read on 28 December 2026. Your booking diary is not public, so steam days in 2027, free places, the £50 deposit and all people are examples.</li><li>The engine, coaches and line are a 3D drawing. They do not show one of your engines, and they do not teach anybody to drive. AI tools helped us make the drawing, the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
