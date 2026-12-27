"""Bequia Express proposal, no price in it. Uses the layout and the company facts of the last proposal. Writes /tmp/f/pdf/p.html."""
o=open('/tmp/p15/p.py').read()
U='https://bequia-ferry-concept.onrender.com';a=lambda u,t:f'<a href="{u}">{t}</a>';G='https://play.google.com/store/apps/details?id='
ns={};exec(o[o.index('def tb('):o.index("P='/home")],ns);tb=ns['tb']
P='/home/user/bx/public/'
CSS=o[o.index("CSS='''")+7:o.index("nb='")].rsplit("'''",1)[0].replace("'''+P+'''",P).replace('bg.woff2','ar.woff2').replace('font-family:Bri;font-weight:200 800','font-family:Bri;font-weight:100 900;font-stretch:62% 125%').replace('hero.webp','ferry.webp').replace('52% 50%/cover','76% 50%/cover').replace('#0b3b45','#0f1f4d').replace('#f5b83d','#ffc21a').replace('#10262b','#101a33').replace('letter-spacing:-.055em','font-stretch:80%;letter-spacing:-.01em').replace('letter-spacing:-.03em','font-stretch:85%;letter-spacing:0')
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>One timetable for Bequia Express: proposal by PyTech Digital Private Limited</title><style>{CSS}</style></head><body>
<div class="cv"><div><h1>One timetable. Everything follows it.</h1><p>Website, tickets, office and dock</p></div><i></i></div><p class="by">A proposal for Bequia Express Company Ltd.<br><b>PyTech Digital Private Limited</b>, December 2026</p>
<p>Dear Bequia Express team,</p>
<p>In Christmas week your holiday times were on a poster, and the timetable page beneath it said something else. That is nobody’s fault. The poster and the page are made by hand, separately. We built a working concept where the times live in one place, and the website, the tickets, the dock list and the poster all read from it.</p>
<div class="lk"><div><b>1. The public site</b>{a(U,U[8:])}<br>Next boats, timetable, fares, booking.</div><div class="hi"><b>2. DEMO LOGIN: passenger, office or dock</b>{a(U+'/login.html',U[8:]+'/login.html')}<br>No password. Change a boat’s time, then open the ticket.</div></div>
<p>A {a(U+'/demo.mp4','video of one minute')} shows it from start to finish.</p>
<h2 {nb}>What we saw on bequiaexpress.com</h2>
<p>We looked at it as a passenger would, on 27 December 2026.</p>
{tb(('What we found','What it means for a passenger'),[
('<b>Two answers about Wednesdays.</b> The poster says no southern boat on Wednesdays from 1 to 20 December, or on the 30th. The timetable page lists 10:30 am every Wednesday','Someone may wait on the dock for a boat that is not coming'),
('<b>The holiday changes are a picture.</b> The timetable page mentions the 24th, but not the days without a boat: 25, 26, 27 and 30 December and 1 January','A picture can’t be searched or read aloud. It covered the front page the first time, and did not show when we opened the page again'),
('<b>The booking form asks for no name, phone or email,</b> and offers only Bequia and Kingstown','We could not see how the office would reach the person. We did not send the form'),
('<b>Some fares show as $0:</b> vehicles from Bequia to Canouan, Mayreau and Union Island, and to Mustique','Is it free, or is there no boat?'),
('<b>Weight:</b> the front page loads 140 files, about 9 MB, with no main heading. 14 of its 15 images have no description','Slow on a phone at the dock, and hard to use with a screen reader')],('58%','42%'))}
<h2>What the concept does</h2>
<div class="g4"><figure><img src="m1.jpg"><figcaption>Press two islands and see the next boats</figcaption></figure><figure><img src="m2.jpg"><figcaption>The ticket knows that the time has changed</figcaption></figure><figure><img src="m3.jpg"><figcaption>The poster draws itself from the same times</figcaption></figure><figure><img src="m4.jpg"><figcaption>The dock counts people and vehicles on board</figcaption></figure></div>
<p>The ticket also opens without a signal once it has been opened before. If a boat can’t run, the ticket says why and offers the next ones.</p>
<h2 {nb}>For your office</h2>
<figure style="width:80%"><img src="desk.jpg"><figcaption>Change one boat, and see who will be told and what they will read, before you publish.</figcaption></figure>
<ul><li>See how full each boat is, seats and vehicle deck.</li><li>Move or cancel a boat with one press. Every later stop moves with it.</li><li>Save the poster for Facebook, WhatsApp and the ticket window.</li><li>Change a fare yourself. A trip without a fare never shows a zero. We aim for something a ten-year-old could use.</li></ul>
<p><b>Please read it as a concept.</b> The times and fares are yours. The number of seats, the passengers and the staff are made up, and the photos are made with AI. No message is sent, no money is taken, and what people type stays in their own browser.</p>
<h2>How we would work</h2>
{tb(('When','Work','You see'),[
('<b>Weeks 1 to 2</b>','Conversations with the office, the crew and the dock. How a boat is really loaded, who may change what','A page plan and the final design'),
('<b>Weeks 3 to 6</b>','Timetable, fares, booking, tickets, office screens and the poster','A working link every week, on your own phone'),
('<b>Weeks 7 to 9</b>','Dock app with the camera, text or WhatsApp messages, card payment if you want it','A trial on one route'),
('<b>Weeks 10 to 11</b>','Tests on old phones, poor signal and full boats. Training by video','Fixes, a short guide, recorded training'),
('<b>Week 12</b>','Move to bequiaexpress.com. Old addresses lead to the new pages','The new system, live')],('17%','53%','30%'))}
<p>The timetable and the poster can go first, on their own. Card payment depends on which provider and bank serve you in St. Vincent, so we would settle that together at the start.</p>
<h3>What we use, and how it is protected</h3>
<ul><li>React for the website, React Native for the dock app, and an SQL database.</li><li>Staff sign in with a second step and see only their own part. Every change is recorded with a name and a time.</li><li>Passengers’ details are encrypted and kept only as long as you decide. Card numbers would stay with the payment provider.</li><li>Backups are tested, and an independent company can test the system before launch. No one can honestly promise that a website can’t be broken into, so we plan for that too.</li><li>The site, its content and its code belong to you.</li></ul>
'''
t=o[o.index("<h2>Who we are</h2>"):o.index("</body></html>'''")]
for x,y in [("Work for a good cause","A small team that looks after its own pages"),("We have not built a festival website before, and we are in India, so we would meet by video, in your working hours.","We have not built a ferry booking system before, and we are in India, so we would meet by video, in your working hours."),("We would rather hear first what you need and what the festival can carry.","We would rather hear first how you work and what you need.")]:
    assert x in t,x;t=t.replace(x,y)
H+=eval("f'''"+t+"'''",{'tb':tb,'a':a,'G':G})+'</body></html>'
open('/tmp/f/pdf/p.html','w').write(H)
