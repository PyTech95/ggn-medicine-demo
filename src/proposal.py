"""Harbour note, no price in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/harbour/';P='/home/user/dh/public/'
CSS=ns['CSS'].replace('Bri','Ar').replace('/home/user/ff/public/bg.woff2',P+'ar.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','100 900;font-stretch:62% 125%').replace('#10262b','#152423').replace('#f5b83d','#d5ebe6').replace('#6d858c','#64797a').replace('#c3d3d6','#cbd7d6')
F="body{font-family:Ar!important}h1,h2,h3{font-family:Ar!important;font-stretch:118%;letter-spacing:-.02em!important;font-weight:750!important}.top img{border:0}.top{margin:0 0 12pt}h1.t{color:#12302f;font-size:25pt;line-height:1.05;margin-bottom:8pt}.two{display:grid;grid-template-columns:1fr 1fr;gap:8pt}.two img{width:100%;display:block}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>When can my boat come in? A first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<h1 class="t">When can my boat come in?</h1><p class="by">A first note for Dunbar Harbour Trust, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear Harbour Master, dear directors,</p>
<p>Your website asks visitors to call or text before they arrive, and tells them that the harbour gives “about 3 hours either side” of high water. The next question is always the same: does that work for my boat, on my day? And the yearly mooring form is a PDF that people print, sign and post before 31 December. This is a working concept in which the harbour answers the first question by itself, and the form fills itself in.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>Move the tide and see your boat.</div><div class="hi"><b>2. DEMO LOGIN: three roles</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Harbour master, skipper, trustee.</div></div>
<p>A {a(U+'demo.mp4','video under one minute')} shows it from start to end.</p>
<h2 {nb}>What we saw, and what the concept does</h2>
{tb(('Today','In the concept'),[
('<b>Visitors call or text,</b> and should book ahead','They ask for a berth at any hour. Only times with enough water for their draught are in the list'),
('<b>Tide tables on another website</b>','The day’s tide, the hours to come in, the hours on the bottom, and when they can leave again'),
('<b>Strong onshore wind closes the entrance</b>','One tap changes the public page and sends a message to every boat on the way'),
('<b>A PDF form</b> for a yearly mooring','A form that adds up your fees, from £348 a year, and shows the place in the queue'),
('<b>New insurance certificates</b> within a week','The system watches the dates and reminds the owners'),
('<b>The maintenance bay</b> is free three hours each side of low water','Skippers choose one of those tides, two weeks ahead')],('42%','58%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The visitor’s phone</figcaption></figure><figure><img src="m2.jpg"><figcaption>Harbour master: today</figcaption></figure><figure><img src="m3.jpg"><figcaption>Skipper: the bay</figcaption></figure><figure><img src="m4.jpg"><figcaption>The yearly mooring</figcaption></figure></div>
<h3>What stays as it is</h3><p>The phone, your rules and fees, and the harbour master’s last word on every berth. Boats without internet still call, and the harbour master types them in once.</p>
<h2 {nb}>How we would do it</h2>
{tb(('When','What happens','What we need from you'),[('<b>First</b>','One call, to hear what we got wrong','20 minutes'),('<b>Weeks 1 and 2</b>','Licensed tide predictions, real depths at the entrance and berths','The harbour master’s knowledge'),('<b>Weeks 3 to 6</b>','Visitors, messages, and the page for the day','A few skippers who try it'),('<b>Weeks 7 to 9</b>','Yearly moorings, insurance dates, the bay','Your form and conditions'),('<b>Before renewals</b>','Owners renew online, well before 31 December 2027','')],('22%','46%','32%'))}
<p>The weeks are our first estimate. You can also take only one part, such as the visitors. The finished system would be fully customized for you, and so easy to edit that a ten-year-old could do it. We build with React, React Native and SQL.</p>
<h3>Safety, security and privacy</h3><p>The concept is not for navigation. Its tide is a simple calculation, and the depths are examples. The real system would use licensed predictions, and the harbour master sets the depths and the margin. Each person signs in with their own account and a second step, phone numbers are seen only by the harbour master, and old visits are deleted after a time that you set. Data would be stored in the UK, connections are encrypted, backups are tested, and a security test comes before launch. We would write down with you how UK data protection law is met, including our access from India. Nobody can honestly promise a system that is never attacked, so there is also a plan for that day.</p>
<h3>Who we are</h3>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
<h3>What you should know</h3>
<ul><li>We have not built a harbour system before. That is why we made this concept first.</li><li>Fees and rules come from your public pages, read on 28 December 2026. Depths, number of places, people, boats and yearly numbers are examples.</li><li>The harbour is a 3D drawing, not a survey. AI tools helped us make the drawing, the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
