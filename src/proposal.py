"""Festival note, no price in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/festival/';P='/home/user/bf/public/'
CSS=ns['CSS'].replace('Bri','Bo').replace('/home/user/ff/public/bg.woff2',P+'bo.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','400 900').replace('#10262b','#171b33').replace('#f5b83d','#fbd3df').replace('#6d858c','#6d7288').replace('#c3d3d6','#d3d6e0')
F=f"@font-face{{font-family:Cm;src:url({P}co.woff2);font-weight:100 900}}body{{font-family:Cm!important}}h1,h2,h3{{font-family:Bo!important;font-variation-settings:'opsz' 11;letter-spacing:-.01em!important;font-weight:700!important}}.top img{{border:0}}.top{{margin:0 0 12pt}}h1.t{{color:#1a2050;font-size:28pt;line-height:1.05;margin-bottom:8pt}}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Every entrant, one form, no clashes: a first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">One entry, no clashes</h1><p class="by">A first note for the Bromley (Kent) Festival of Music and Speech, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Jill Atkinson, dear committee,</p>
<p>Your 2027 syllabus is careful and complete. But the work behind it goes through PDF forms: one form and one payment for each section, a cheque or a proof of payment, and a line where entrants list their other classes so that you can keep them apart by hand. This is a working concept of the same festival, with your own classes and rules, where that work does itself. It is meant for the 2028 festival, not for the entries that close on 19 January.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Find a class, enter, follow the day.</div><div class="hi"><b>2. DEMO LOGIN: three roles</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Secretary, teacher, steward.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>About 250 classes</b> in the syllabus','Instrument, school year and grade, and only the classes that fit are left, with minutes and fee'),
('<b>One form and one payment for each section</b>','One entry for all sections. Accompanist and fees add themselves up'),
('<b>Rule 6B:</b> title and composer on the form','The entry does not go out without them, or when the piece is longer than the class allows'),
('<b>Entrants write down their other sections,</b> you avoid the clashes','The system finds everyone who is in two halls at once, and looks for an order of classes without a clash'),
('<b>Teachers fill in a table</b> every year','Last year’s pupils are there, one school year older, with the class that fits now'),
('<b>Marks and certificates</b> on paper','The steward types the mark, and the certificate is ready to print. Families see how late the hall runs')],('42%','58%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The classes that fit</figcaption></figure><figure><img src="m2.jpg"><figcaption>Secretary: the clashes</figcaption></figure><figure><img src="m3.jpg"><figcaption>Teacher: all pupils at once</figcaption></figure><figure><img src="m4.jpg"><figcaption>Families on the day</figcaption></figure></div>
<h3>What stays as it is</h3><p>Your rules, your classes, your section secretaries and the adjudicator’s handwritten sheet. Someone who sends a form on paper can still do so, and you type it in once. The concept shows 130 solo classes. Duets, choirs, groups and trophies would follow.</p>
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>After the festival,</b> April and May','We go through this year’s timetable with you, section by section','Your way of working'),('<b>June to August</b>','Entries, payments, timetable, and the page for the day','Two section secretaries who try it'),('<b>September</b>','The 2028 syllabus goes in, and teachers test it','One hour with some teachers'),('<b>Autumn</b>','Entries open, well before 18 January 2028','')],('24%','46%','30%'))}
<p>The months are our first estimate. If you only want help with one part, such as the timetable, we can start there. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security and privacy</h3><p>Most of your entrants are children. So their names are not on any public page, a family sees its own time only with its code, each helper signs in with their own account and a second step and sees only their section, and old entries are deleted after a time that you set. Data would be stored in the UK, connections are encrypted, backups are tested, and a security test comes before launch. We would write down with you how UK data protection law is met, including our access from India. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h3>What you should know</h3>
<ul><li>We have not built a festival system before. That is why we made this concept first.</li><li>Classes, fees, rules and provisional dates come from your public syllabus, read on 28 December 2026. People, entries, counts, times and marks are made up.</li><li>The photos were made with AI and show no real people or places. AI tools helped us write the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
