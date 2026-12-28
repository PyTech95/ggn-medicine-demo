"""Village hall note, no price of ours in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/hall/';P='/home/user/vh/public/'
CSS=ns['CSS'].replace('Bri','Ga').replace('/home/user/ff/public/bg.woff2',P+'ga.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','400 900').replace('#10262b','#2a1a1f').replace('#f5b83d','#ffd257').replace('#6d858c','#7d6a72').replace('#c3d3d6','#d9d0d3')
F="body{font-family:Ga!important}h1,h2,h3{letter-spacing:-.015em!important;font-weight:750!important}.top img{border:0}.top{margin:0 0 12pt}h1.t{color:#8f1d36;font-size:28pt;line-height:1.05;margin-bottom:8pt}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Is the hall free on Saturday? A first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">Is the hall free on Saturday?</h1><p class="by">A first note for St Catherine’s Village Hall, Guildford, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Bookings Secretary, dear trustees,</p>
<p>To learn if a date is free, people fill in an enquiry form or call you. Then they print a booking form, sign it, and post it with a cheque. This is a working concept in which the calendar answers the first question by itself, and the rest is one page. People can also set out the room in 3D, with your real sizes and your 96 chairs, before they book.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Pick a time and set out the hall.</div><div class="hi"><b>2. DEMO LOGIN: three roles</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Secretary, singing group, treasurer.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>An enquiry form or a call</b> to learn if a date is free','Every free session is in the calendar. Names are never shown'),
('<b>A PDF form and a cheque,</b> sent by post','One page and a card payment. The date is theirs at once'),
('<b>Regular groups</b> on “most” or “some” days, or the second Tuesday','The calendar knows these rules. A group gives back a day, and others can book it'),
('<b>Refunds</b> only with more than four complete weeks','The system counts the weeks, and says so before people pay'),
('<b>Alcohol</b> needs written permission from the trustees','The question goes to them, and the date is held'),
('<b>Keys</b> are collected from the bookings secretary','Hirers choose a time. You see who has the key'),
('<b>No caretaker,</b> so each hirer leaves the hall in order','Your own list, on their phone, before they lock the door')],('42%','58%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The hirer’s phone</figcaption></figure><figure><img src="m2.jpg"><figcaption>One page for a booking</figcaption></figure><figure><img src="m3.jpg"><figcaption>Bookings secretary</figcaption></figure><figure><img src="m4.jpg"><figcaption>A regular group</figcaption></figure></div>
<h3>What stays as it is</h3><p>The phone, your rules and charges, and the last word of the bookings secretary. People without internet still call, and you type them in once. Those who prefer a cheque can still send one.</p>
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>Weeks 1 and 2</b>','The real calendar, regular groups, charges and conditions','Your diary and an hour of questions'),('<b>Weeks 3 to 5</b>','Public calendar, booking, card payments, messages','A bank account for the payments'),('<b>Weeks 6 and 7</b>','Regular groups, keys, deposits, accounts','Two or three groups who try it'),('<b>Week 8</b>','Start, next to the old way for a month','')],('22%','46%','32%'))}
<p>The weeks are our first estimate. You can also take only one part, such as the public calendar. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security and privacy</h3><p>Each person signs in with their own account and a second step. The public sees only “free” or “taken”. Card details go to a licensed payment company and never to us or to you. Old bookings are deleted after a time that you set. Data would be stored in the UK, connections are encrypted, backups are tested, and a security test comes before launch. We would write down with you how UK data protection law is met, including our access from India. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h3>What you should know</h3>
<ul><li>We have not built a booking system for a village hall before. That is why we made this concept first.</li><li>Ready-made hall booking services exist, and some halls use them. Ask us on the call where our way would be better for you, and where it would not.</li><li>Sizes, chairs, charges, groups and rules come from your public pages, read on 28 December 2026. Your real diary is not public, so free and taken times are examples, as are the £100 deposit, private bookings and people.</li><li>The hall is a 3D drawing, not a survey. AI tools helped us make the drawing, the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
