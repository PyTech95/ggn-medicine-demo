"""Lending closet note, no price in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/closet/';P='/home/user/lc/public/'
CSS=ns['CSS'].replace('Bri','Lx').replace('/home/user/ff/public/bg.woff2',P+'lx.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','100 900').replace('#10262b','#1b2730').replace('#f5b83d','#f7e2bf').replace('#6d858c','#66777f').replace('#c3d3d6','#ced7da')
F=f"@font-face{{font-family:Ss;src:url({P}ss.woff2);font-weight:200 900}}body{{font-family:Ss!important}}h1,h2,h3{{font-family:Lx!important;letter-spacing:-.015em!important;font-weight:600!important}}.top img{{border:0}}.top{{margin:0 0 12pt}}h1.t{{color:#1f4590;font-size:27pt;line-height:1.05;margin-bottom:8pt}}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The lending closet, open day and night: a first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">The lending closet, open day and night</h1><p class="by">A first note for Senior Care Volunteer Network, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Yolanda Maksymiw, dear Sarah Schrempf,</p>
<p>Somebody comes home from the hospital on Wednesday, and the family needs two answers: is there a wheelchair, and will it go through the bathroom door? Today both answers take a phone call between 9 am and 3 pm. We built a working concept that gives them at any hour, and that saves your office from writing each loan down twice.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>The door, the closet, a request.</div><div class="hi"><b>2. DEMO LOGIN: three staff roles</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Front desk, volunteer, manager.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>Stock by phone.</b> The page asks people to call, because stock changes often','Every piece with a number, and the website shows what is on the shelf now'),
('<b>“Database updated”, twice.</b> The loan form has this box for each thing when it leaves, and again when it is back','One click lends it. The form, the date and the count are the same thing'),
('<b>24 hours to pick up</b>','The hours start when the desk takes a piece from the shelf. Weekends and holidays do not count, and a late one is marked'),
('<b>“When do you expect to return it?”</b> is a question on the form','The answer becomes a date, and a short list of friendly calls'),
('<b>Donations need a call first</b>','Four taps with your own rules tell the giver if the closet can take it')],('50%','50%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>Does it fit my door?</figcaption></figure><figure><img src="m2.jpg"><figcaption>Sign with a finger</figcaption></figure><figure><img src="m3.jpg"><figcaption>Three checks by a volunteer</figcaption></figure><figure><img src="m4.jpg"><figcaption>The year, for a grant</figcaption></figure></div>
<h3>What stays as it is</h3><p>The phone, your office hours, your rules, the words of your agreement, and paper for everyone who prefers it. Rides stay in the system that you use now.</p>
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>Weeks 1 to 2</b>','We bring your present list into it and print number tags','Your list, in any form'),('<b>Weeks 3 to 6</b>','Loans, returns, cleaning and the public page, tried by your staff','Two people who try it'),('<b>Week 7</b>','Training by video, then it opens','One hour with the volunteers')],('22%','46%','32%'))}
<p>The weeks are our first estimate. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Security</h3><p>Each person signs in with their own account and a second step. The questions about income, background and service in the armed forces would be kept apart, seen only by the people you choose. Connections are encrypted, backups are tested, and a security test comes before launch. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h3>What you should know</h3>
<ul><li>We work from India and have not built a lending closet before. That is why we made this concept first.</li><li>Rules, hours and names of things come from your page, packet and loan form, read on December 28, 2026. Widths, numbers of pieces, dates, people and yearly numbers are examples.</li><li>The photos were made with AI and show no real people or places. AI tools helped us write the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
