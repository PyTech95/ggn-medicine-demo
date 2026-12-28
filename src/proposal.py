"""Observatory note, no price of ours in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/observatory/';P='/home/user/mo/public/'
CSS=ns['CSS'].replace('Bri','Fg').replace('/home/user/ff/public/bg.woff2',P+'fg.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','400 700').replace('#10262b','#131b33').replace('#f5b83d','#ffc163').replace('#6d858c','#6a7488').replace('#c3d3d6','#d3d8e2')
F=".g4 img{aspect-ratio:39/62;object-fit:cover;object-position:top}body{font-family:Fg!important}h1,h2,h3{letter-spacing:-.01em!important;font-weight:700!important}.top img{border:0}.top{margin:0 0 12pt}h1.t{color:#131b33;font-size:33pt;line-height:1.05;margin-bottom:8pt}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Which evening should we come? A first note from PyTech Digital</title><style>@page{{size:Letter}}{CSS}{F}</style></head><body>
<h1 class="t">Which evening should we come?</h1><p class="by">A first note for the Martz-Kohl Observatory, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear members of the Marshal Martz Memorial Astronomical Association,</p>
<p>A teacher or troop leader who wants to visit sends you a form, and then you call or write to agree on a date. This is a working concept in which they see the free evenings, and the real sky above Frewsburg on each of them, and then book one.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Pick an evening and point the telescope.</div><div class="hi"><b>2. DEMO LOGIN: three people</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Coordinator, docent, member.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>Open every Wednesday at 7:30 PM.</b> From mid-March to September it is not dark yet at that time','Every evening shows when it gets dark, how bright the Moon is, and what will be up'),
('<b>Groups send a form,</b> and you get back to them to agree on a date','They see the free first and third Wednesdays and book one'),
('<b>The date</b> depends on when a docent is available','They tap the evenings they cannot come. The coordinator sees which group has nobody'),
('<b>A cloudy evening</b> is not mentioned','One tap. Each guest chooses: the tour indoors, or a new evening'),
('<b>GPS may be wrong,</b> says your directions page','Your own directions, step by step, on the page of each visit'),
('<b>Inside the dome</b>','A red screen for the docent, with the targets in order: what sets first comes first'),
('<b>Members borrow the Seestar</b>','A calendar that shows the dark weeks')],('42%','58%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The sky on a phone</figcaption></figure><figure><img src="m2.jpg"><figcaption>A troop’s visit</figcaption></figure><figure><img src="m3.jpg"><figcaption>When clouds come</figcaption></figure><figure><img src="m4.jpg"><figcaption>The docent, by red light</figcaption></figure></div>
<h3>What stays as it is</h3><p>Free visits, your suggested donation, the phone, and your last word on every date. People without internet still call, and you type them in once.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>Weeks 1 and 2</b>','The real evenings, limits, programs and messages','An hour of questions'),('<b>Weeks 3 and 4</b>','The sky page and booking, inside your present website or next to it','Access to the website'),('<b>Week 5</b>','Docents, clouds, the red screen, the Seestar','Two or three docents who try it'),('<b>Week 6</b>','Start, next to the present form','')],('22%','46%','32%'))}
<p>The weeks are our first estimate. You can also take only one part, such as the sky page. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security and privacy</h3><p>Each volunteer signs in with their own account and a second step. The public sees only which evenings are free. You ask for the number and age of the students, never for their names. Old bookings are deleted after a time that you set. Data would be stored in the United States, connections are encrypted, backups are tested, and a security test comes before launch. We would write down with you who can see what, including our access from India. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>What you should know</h3>
<ul><li>We have not built a system for an observatory before. That is why we made this concept first.</li><li>Ready-made booking services exist, and some are free for small groups. Ask us on the call where our way would be better for you, and where it would not.</li><li>Open evenings, group days, programs, suggested donations, lectures and directions come from your public pages, read on December 28, 2026. Your calendar of bookings is not public, so free evenings, limits, volunteers and guests are examples.</li><li>The sky is calculated with open tools (astronomy-engine and the star data of d3-celestial). The Moon and planets are drawn larger than they look. The building is a 3D drawing, not a picture of yours, and the eyepiece views are drawings too. AI tools helped us make the drawing, the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
