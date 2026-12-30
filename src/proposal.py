"""Mt. Eustis note, no price of ours in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/rope/';P='/home/user/me/public/'
CSS=ns['CSS'].replace('Bri','Rs').replace('/home/user/ff/public/bg.woff2',P+'fg.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','200 800').replace('#10262b','#141a2e').replace('#f5b83d','#ffcf5a').replace('#6d858c','#65719a').replace('#c3d3d6','#d5dcec')
F="@font-face{font-family:Rp;font-weight:400 900;src:url("+P+"fg.woff2)}.g4 img{aspect-ratio:39/60;object-fit:cover;object-position:top}body{font-family:Rp!important}h1,h2,h3{font-family:Rp,sans-serif!important;font-weight:700!important;letter-spacing:-.02em}.top img{border:0;aspect-ratio:1366/600;object-fit:cover;object-position:top}.top{margin:0 0 12pt}h1.t{color:#1a2547;font-size:27pt;line-height:1.08;margin-bottom:8pt}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-US"><head><meta charset="utf-8"><title>Is the rope running tonight? A first note from PyTech Digital</title><style>@page{{size:A4}}{CSS}{F}</style></head><body>
<h1 class="t">Is the rope running tonight?</h1><p class="by">For the board and the volunteers of Mt. Eustis Ski Hill: a first note, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear friends of the hill,</p>
<p>Your website says that the hill cannot open without volunteers, that the hours depend on the weather and on who can help, and that people should look on social media. So a good evening can be lost because nobody knew that one person was missing. We built a small working concept: the first page says if the rope runs tonight, and if not, which job is still open. When the last helper signs up, the lamps come on.</p>
<div class="lk"><div><b>1. The website</b>{a(U,U[8:])}<br>Press “I can come”, and look at the hill.</div><div class="hi"><b>2. DEMO LOGIN: three people</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. The hill, the helpers, the loaner skis.</div></div>
<p>A {a(U+'demo.mp4','video of 43 seconds')} shows it from start to end.</p>
<h3>Who we are</h3><p>PyTech Digital, since 2022, in Gurugram, India: 15 people, among them 3 designers, 5 developers and 3 testers. Our own staff does the work. Rajeev Kumar leads the project and answers your messages. Raj: design. Priya: development. Dheeraj: testing. All work is remote.</p>
<h2 {nb}>What could get easier, and where to see it</h2>
{tb(('Today','In the concept'),[
('<b>Hours change with the weather and the helpers</b>','Four checks: snow, weather, rope, helpers. From them comes one clear answer: yes, almost, or no'),
('<b>People look on social media to see if you are open</b>','One sentence is written from the four checks. It stands on the first page, and one tap copies it for Instagram and Facebook'),
('<b>The hill cannot open without volunteers</b>','The first page names the open job. A person signs up with a name and a phone number, without an account'),
('<b>Not everybody can run the rope</b>','A person who was never shown the rope can ask to learn it. Until then they are offered the hut only'),
('<b>Who could take an open job?</b>','For each open job, the people who are free that day, the ones with the fewest nights first'),
('<b>Loaner skis: children up to 12 first, then up to 15</b>','Sets are shared out by your rule and by shoe size. The page asks for the size, so no form comes in without it'),
('<b>Which sizes are short?</b>','A list you can post when you ask the town for old skis')],('36%','64%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The last helper came</figcaption></figure><figure><img src="m2.jpg"><figcaption>Dana: four checks, one sentence</figcaption></figure><figure><img src="m3.jpg"><figcaption>Lena: who could come?</figcaption></figure><figure><img src="m4.jpg"><figcaption>Skis for a child</figcaption></figure></div>
<h3>Tools</h3><p>React for the pages, SQL for the lists. If you want an app later, React Native uses the same data. Everything is fully customized for you. An hour, a job or a text is so easy to change that a ten-year-old could do it. The hill owns the code, the lists and every account.</p>
<h2 {nb}>How we would work with you</h2>
{tb(('When','What happens','What we need from you'),[('<b>Week 1</b>','We listen: how do you decide today, and who tells whom?','One call with the person who opens the hill'),('<b>Week 2</b>','The first page with the four checks. You use it next to your own way','Your limits, and the list of jobs for one night'),('<b>Week 3</b>','Helpers: sign up, learn the rope, reminders','Helpers who agree to be on the list'),('<b>Week 4</b>','Loaner skis, ready for the next October. Then two weeks of watching together','The sets you have, by size')],('18%','50%','32%'))}
<p>Your present website can stay. The new page can open from a link, or become the first page.</p>
<h3>Two questions we could not answer</h3><ul><li>How many helpers does one night really need? The demo says three: rope at the top, rope at the bottom, and the hut.</li><li>What is the least snow for the rope? The demo says eight inches. It is one number, and Dana can change it.</li></ul>
<h3>Experience</h3><p>11 apps on Google Play, 7 on the App Store and 20 websites: {a('https://pytechdigital.com/work','pytechdigital.com/work')}. We have not built a system for a ski hill before. The concept is our example: please judge us by it.</p>
<h3>Privacy and security</h3><p>Visitors see that a job is taken, not by whom. Phone numbers of helpers and names of children are only for the people who need them, and every change is recorded. Nobody can honestly promise a site that is never attacked, so there are strong logins and daily copies.</p>
<h3>What you should know</h3>
<ul><li>Days, hours, suggested gifts and the loaner rules are from mteustis.org, read in December 2026 from a saved copy. If something changed since, please tell us.</li><li>Snow, weather, helpers, children and sizes in the demo are made up. It is not a snow report.</li><li>The page does not decide if a rope is safe. A person does, and ticks the box.</li><li>The hill is our own 3D drawing, made with AI tools, and not a true picture of Mt. Eustis.</li><li>There is no price here. We would like to talk first.</li></ul>
<h3>Next step</h3><p>20 minutes on a call, in your hours, with the person who opens the hill. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
