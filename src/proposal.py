"""Canal boat note, no price of ours in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/boat/';P='/home/user/cb/public/'
CSS=ns['CSS'].replace('Bri','Cz').replace('/home/user/ff/public/bg.woff2',P+'as.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','100 900').replace('#10262b','#121a26').replace('#f5b83d','#ffc83d').replace('#6d858c','#74828f').replace('#c3d3d6','#c9d6de')
F="@font-face{font-family:Cp;font-weight:400;src:url("+P+"ys.woff2)}.g4 img{aspect-ratio:39/60;object-fit:cover;object-position:top}body{font-family:Cz!important}h1,h2,h3{font-family:Cp,serif!important;font-weight:400!important}.top img{border:0;aspect-ratio:1366/640;object-fit:cover;object-position:top}.top{margin:0 0 12pt}h1.t{color:#121a26;font-size:31pt;line-height:1.05;margin-bottom:8pt}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Twelve on board. A first note from PyTech Digital</title><style>@page{{size:A4}}{CSS}{F}</style></head><body>
<h1 class="t">Twelve on board</h1><p class="by">A first note for the Stockport Canal Boat Trust for Disabled People, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Sue Woodgate, dear trustees,</p>
<p>Your bookings for 2027 open on 1 January. Today a group looks at a calendar that is “not a definitive system”, then fills in a separate form. This is a working concept in which the calendar and the form are one thing, and your volunteers see at once which trips still need a crew.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Take the roof off, and see who sits where.</div><div class="hi"><b>2. DEMO LOGIN: three people</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Bookings, volunteer skipper, accounts.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h3>What stays as it is</h3><p>Your trips, your times, your suggested donations and your limits. Payment stays by invoice, bank transfer, card or cheque. People who like to phone still can, and you type their trip in once.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>A calendar, then a separate form</b>','One calendar that knows every booking. Two groups can never get the same time'),
('<b>An all-day trip needs the morning and the afternoon.</b> Evenings run from May to August','The calendar checks this for every day, and shows only what is really free'),
('<b>Twelve people by law,</b> helpers and children too. Three wheelchairs recommended','The places fill up in the boat while people choose, and nobody can go over the limit'),
('<b>Two or three volunteers for every trip.</b> Within 7 days nothing is certain before they are found','Volunteers see the trips that need them, and tap “I can come”. The group sees it too'),
('<b>An invoice four weeks before,</b> seven days to pay','A list of what to write this week, and what has not come yet'),
('<b>A refund that depends on the day</b>','The group sees what it would get back today, before it cancels'),
('<b>An amber warning:</b> another day, or the money back','One tap. The group sees three free days and chooses one')],('42%','58%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The boat on a phone</figcaption></figure><figure><img src="m2.jpg"><figcaption>The free days</figcaption></figure><figure><img src="m3.jpg"><figcaption>One group’s trip</figcaption></figure><figure><img src="m4.jpg"><figcaption>For volunteers</figcaption></figure></div>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>Weeks 1 and 2</b>','Your real trips, rules, texts and the bookings you have by then','An hour of questions'),('<b>Weeks 3 and 4</b>','Calendar, request and the page of each trip, inside your present website or next to it','Access to the website'),('<b>Week 5</b>','Crew list and invoices','Two volunteers who try it on their phones'),('<b>Week 6</b>','Your team and one group try it, then it opens','One friendly group')],('22%','46%','32%'))}
<p>The weeks are our first estimate. Your 2027 bookings can start on 1 January as you planned: we would move them over when the system is ready. It would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security and privacy</h3><p>Each person on your team signs in with their own account and a second step. The public sees only if a day is free, never who has it. What a group tells you about health or mobility is sensitive, so we would ask for as little as possible, show it only to the crew of that trip, and delete it after a time that you set. Data would be stored in the United Kingdom, connections are encrypted, backups are tested, and a security test comes before launch. We would write down with you who can see what, including our access from India. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>What you should know</h3>
<ul><li>We have not built a booking system for a canal boat before. That is why we made this concept first.</li><li>Ready-made booking programs exist. Ask us on the call where our way would be better for you, and where it would not.</li><li>Trips, times, donations and rules come from your public pages, read on 29 December 2026. Where your cancellation bands meet at 28 days, the demo takes the lower refund. Please tell us what is right.</li><li>Every group, volunteer, booking and free day in the demo is an example. The boat is a 3D drawing, not an exact copy of New Horizons, and the seats are our guess. AI tools helped us make the drawings, the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
