"""Pine SWCD note, no price in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,G,tb=ns['a'],ns['G'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/trees/';P='/home/user/pt/public/'
CSS=ns['CSS'].replace('Bri','Zs').replace('/home/user/ff/public/bg.woff2',P+'z7.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','700').replace('#10262b','#1b2a22').replace('#f5b83d','#f8d988').replace('#6d858c','#6b7d73').replace('#c3d3d6','#cfd8d1')
F=f"@font-face{{font-family:Al;src:url({P}al.woff2);font-weight:400 700}}body{{font-family:Al!important}}h1,h2,h3{{font-family:Zs!important;letter-spacing:0!important;font-weight:700!important}}.top img{{border:0}}.top{{margin:0 0 12pt}}h1.t{{color:#173d2e;font-size:30pt;line-height:1;margin-bottom:8pt}}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>One list for the tree sale: a first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">One list for the whole tree sale</h1><p class="by">A first note for Pine Soil and Water Conservation District, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Eddie Johnson, dear Paul Swanson,</p>
<p>A tree sale is a small shop that runs once a year, next to all your other work. Orders come on paper, checks come by mail, and each number that changes has to be changed in several places. We built a working concept in which it changes once.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Trees to scale, order, paper form.</div><div class="hi"><b>2. DEMO LOGIN: three staff roles</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Front office, forester, pickup day.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>“Orders cannot be taken online.”</b> People print a form, fill it in and mail it with a check','An order in about two minutes. The check can still come by mail, with a four-letter code on it'),
('<b>Two places for the stock.</b> The sale page of December 17 shows nannyberry in stock, the 2027 form marks it as sold out','One number. The website shows it, and the paper form is made from it when you print it'),
('<b>Two last days.</b> April 23 on the tree form, April 21 on the plant and seed form','One date in one place'),
('<b>The choice needs the fact sheets</b> on another page','All 26 trees and shrubs, drawn to one scale from the heights on your form. “Under a power line” leaves only what stays low'),
('<b>Pickup on two weekends</b>','Each family chooses a half hour, and the shed sees what to load')],('50%','50%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>What fits my place?</figcaption></figure><figure><img src="m2.jpg"><figcaption>The code for the check</figcaption></figure><figure><img src="m3.jpg"><figcaption>Front office: open checks</figcaption></figure><figure><img src="m4.jpg"><figcaption>Pickup day in the shed</figcaption></figure></div>
<h3>What stays as it is</h3><p>Paper orders, checks, cash at the office, your rules and your nurseries. A person who mails the form is counted in the same list, typed in by the front office in a minute.</p>
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>Now, during the sale</b>','One call. If it helps this season, only the live stock list and the printed form','Your list as it is today'),('<b>Spring</b>','We listen on a pickup day, by phone or video','One hour afterwards'),('<b>Summer</b>','Orders, checks, stock and pickup, tried by your staff','Two people who try it'),('<b>Fall</b>','The sale for 2028 opens with it','Your new list and prices')],('24%','46%','30%'))}
<p>The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL. Card payment can come later, if the district wants it.</p>
<h3>Security</h3><p>Each person signs in with their own account and a second step. The system keeps names, phone numbers and orders, and never a bank or card number. Connections are encrypted, backups are tested, and a security test comes before launch. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h3>What you should know</h3>
<ul><li>We work from India and have not built a tree sale for a district before. That is why we made this concept first. If the county has rules about who may supply software, please tell us early.</li><li>Heights, the price of 40 dollars, dates and rules come from your page and form, read on December 28, 2026. Some sizes, the heights of ninebark and redosier dogwood, prices of bundles, kits and seed, stock numbers and pickup days are examples.</li><li>People and orders are made up. The trees are drawn by our own program and show typical shapes. The photo was made with AI, and AI tools helped us write the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
