"""Denver Astronomical Society note, no price of ours in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/scope/';P='/home/user/ds/public/'
CSS=ns['CSS'].replace('Bri','Rs').replace('/home/user/ff/public/bg.woff2',P+'ig.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','200 800').replace('#10262b','#10162c').replace('#f5b83d','#ffd27a').replace('#6d858c','#65719a').replace('#c3d3d6','#d5dcec')
F="@font-face{font-family:Rp;font-weight:400 900;src:url("+P+"ig.woff2)}.g4 img{aspect-ratio:39/60;object-fit:cover;object-position:top}body{font-family:Rp!important}h1,h2,h3{font-family:Rp,sans-serif!important;font-weight:700!important;letter-spacing:-.02em}.top img{border:0;aspect-ratio:1366/600;object-fit:cover;object-position:top}.top{margin:0 0 12pt}h1.t{color:#0d1430;font-size:27pt;line-height:1.08;margin-bottom:8pt}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-US"><head><meta charset="utf-8"><title>Which telescope is at home? A first note from PyTech Digital</title><style>@page{{size:A4}}{CSS}{F}</style></head><body>
<h1 class="t">Which telescope is at home?</h1><p class="by">For the telescope loan team of the Denver Astronomical Society: a first note, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear friends of the night sky,</p>
<p>Your loan page has a wonderful list and clear rules. But the page cannot say which telescope is at home today. So each loan starts with an email, and somebody has to answer: is it free, has this person been a member long enough, which day suits? We built a small working concept where the page answers these questions, and your volunteers keep the part that needs a person: showing how a telescope works.</p>
<div class="lk"><div><b>1. The website</b>{a(U,U[8:])}<br>Choose the Moon, and watch the telescope turn.</div><div class="hi"><b>2. DEMO LOGIN: three people</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Lending, taking back, the deposits.</div></div>
<p>A {a(U+'demo.mp4','video of 41 seconds')} shows it from start to end.</p>
<h3>Who we are</h3><p>PyTech Digital, since 2022, in Gurugram, India: 15 people, among them 3 designers, 5 developers and 3 testers. Our own staff does the work. Rajeev Kumar leads the project and answers your messages. Raj: design. Priya: development. Dheeraj: testing. All work is remote.</p>
<h2 {nb}>What could get easier, and where to see it</h2>
{tb(('Today','In the concept'),[
('<b>“Subject to availability”</b>','Every item shows how many are at home, or from which day one is free'),
('<b>A new member may not know a Dobsonian from a Maksutov</b>','The first page asks what they would like to see, and names the telescope for it. The Sun gets the solar telescope only, with a warning'),
('<b>Three months of membership, or one for an 8-inch Dobsonian</b>','The page counts. If it is too early, it gives the first possible day, and offers the 8-inch if that is sooner'),
('<b>The coordinator writes back with a day</b>','The day is found already: who asked first, what comes back when, and your pick-up days. One tap confirms it'),
('<b>ID, contract, $100, training</b>','Four boxes to tick at the pick-up. Then the loan starts, with its return date'),
('<b>One month more, if nobody is waiting and they ask a week before</b>','Yes or no, with the reason next to it'),
('<b>Deposits</b>','How much you hold, for whom, and who should get $100 back')],('36%','64%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>The Moon tonight</figcaption></figure><figure><img src="m2.jpg"><figcaption>A day, or something sooner</figcaption></figure><figure><img src="m3.jpg"><figcaption>Walt: who gets which?</figcaption></figure><figure><img src="m4.jpg"><figcaption>Odile: what is out?</figcaption></figure></div>
<h3>Tools</h3><p>React for the pages, SQL for the lists. If you want an app later, React Native uses the same data. Everything is fully customized for you. A telescope, a rule or a text is so easy to change that a ten-year-old could do it. The society owns the code, the lists and every account.</p>
<h2 {nb}>How we would work with you</h2>
{tb(('When','What happens','What we need from you'),[('<b>Week 1</b>','We listen: how does a loan go today, from the first email to the returned deposit?','One call with the person who answers the loan emails'),('<b>Week 2</b>','Your list with true numbers. You use it next to your own way','What is out now, and until when. No names needed'),('<b>Week 3</b>','Requests, pick-up days and reminders before the end of a loan','Your pick-up days, and the contract'),('<b>Week 4</b>','Returns, repairs and deposits. Then two weeks of watching together','A yes to each rule and each sentence')],('18%','50%','32%'))}
<p>Your present website and your member portal can stay. The new page can open from the link “Telescope Loans”.</p>
<h3>Two questions we could not answer</h3><ul><li>Can the page ask your member portal how long somebody has been a member? In the demo, people type the months themselves.</li><li>On which days do you hand out telescopes? The demo says Wednesday and Saturday.</li></ul>
<h3>Experience</h3><p>11 apps on Google Play, 7 on the App Store and 20 websites: {a('https://pytechdigital.com/work','pytechdigital.com/work')}. We have not built a loan system for telescopes before. The concept is our example: please judge us by it.</p>
<h3>Privacy and security</h3><p>Visitors see what is free, never who has it. A copy of an ID would not be stored: the volunteer ticks that they saw it, unless you need it otherwise. Every change is recorded. Nobody can honestly promise a site that is never attacked, so there are strong logins and daily copies.</p>
<h3>What you should know</h3>
<ul><li>The equipment, the numbers and the rules are from your page about telescope loans, read on December 30, 2026.</li><li>Loans, requests, people and pick-up days in the demo are made up.</li><li>The sky is computed for Denver, January 16, 2027, 8 p.m. Star places: Hipparcos catalogue. Moon map: NASA. The telescope and the other views in the eyepiece are our own drawings, made with AI tools.</li><li>There is no price here. We would like to talk first.</li></ul>
<h3>Next step</h3><p>20 minutes on a call, in your hours, with the person who answers the loan emails. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
