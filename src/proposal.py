"""Mobile Belfries note, no price of ours in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,tb=ns['a'],ns['tb'];U='https://neighborhood-site-concept.onrender.com/bells/';P='/home/user/mb/public/'
CSS=ns['CSS'].replace('Bri','Rs').replace('/home/user/ff/public/bg.woff2',P+'sg.woff2').replace('/home/user/ff/public/art/hero.webp','desk.jpg').replace('200 800','200 800').replace('#10262b','#101a33').replace('#f5b83d','#ffd23f').replace('#6d858c','#65719a').replace('#c3d3d6','#d5dcec')
F="@font-face{font-family:Rp;font-weight:400 900;src:url("+P+"sg.woff2)}.g4 img{aspect-ratio:39/60;object-fit:cover;object-position:top}body{font-family:Rp!important}h1,h2,h3{font-family:Rp,sans-serif!important;font-weight:700!important;letter-spacing:-.02em}.top img{border:0;aspect-ratio:1366/600;object-fit:cover;object-position:top}.top{margin:0 0 12pt}h1.t{color:#123a9c;font-size:27pt;line-height:1.08;margin-bottom:8pt}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>The bells come to you: a first note from PyTech Digital</title><style>@page{{size:A4}}{CSS}{F}</style></head><body>
<h1 class="t">The bells come to you</h1><p class="by">For the trustees of the Mobile Belfries Trust: a first note, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p><figure class="top"><img src="desk.jpg"></figure>
<p>Dear trustees,</p>
<p>Your website says that you already turn away bookings in the peak season, and that more people who can tow would mean more events. We thought about both. Which belfry is free? How far must it travel? Whose car can pull it? A page can answer that in a second, so your volunteers can spend the evening on ringing. We built a small working concept to show how.</p>
<div class="lk"><div><b>1. The website</b>{a(U,U[8:])}<br>Ring six bells, then ask for a belfry.</div><div class="hi"><b>2. DEMO LOGIN: three people</b>{a(U+'login.html',U[8:]+'login.html')}<br>No password. Bookings, towing, the money.</div></div>
<p>A {a(U+'demo.mp4','video of 45 seconds')} shows it from start to end, with bells.</p>
<h3>Who we are</h3><p>PyTech Digital, since 2022, in Gurugram, India: 15 people, among them 3 designers, 5 developers and 3 testers. Our own staff does the work. Rajeev Kumar leads the project and answers your messages. Raj: design. Priya: development. Dheeraj: testing. All work is remote.</p>
<h2 {nb}>What could get easier, and where to see it</h2>
{tb(('Today','In the concept'),[
('<b>Requests come by a form, and a person finds the right belfry</b>','The three belfries are sorted by free days and miles, with the reason next to each. The indoor rule for the Charmborough Ring is in it'),
('<b>Bookings are turned away in the peak season</b>','When all three are out, the page offers the nearest dates that work'),
('<b>A belfry can wait at one event for the next</b>','It counts the miles from there. Example: a fete in Salisbury is 20 miles from Andover, where the Touring Tower stands until the day before'),
('<b>Rates, extra days, miles beyond 50, ringers</b>','Your published charges for 2027, added up while the hirer types. A youth event at a weekend gets the public rate, as your page says'),
('<b>2,100, 2,000 or 1,475 kg to pull</b>','Only helpers whose car can pull it, sorted by miles, and nobody is asked twice for one day'),
('<b>Cancelled: 33, 66 or 100 per cent</b>','Choose the date, see the fee. If somebody else takes the date, there is none'),
('<b>“Where can I try it?”</b>','All public days, sorted by distance from your town')],('36%','64%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>Six bells on a phone</figcaption></figure><figure><img src="m2.jpg"><figcaption>Which belfry can come?</figcaption></figure><figure><img src="m3.jpg"><figcaption>Helen’s requests</figcaption></figure><figure><img src="m4.jpg"><figcaption>Who can tow it?</figcaption></figure></div>
<h3>Tools</h3><p>React for the pages, SQL for the bookings. If you want an app later, React Native uses the same data. Everything is fully customized for you. A rate, a date or a text is so easy to change that a ten-year-old could do it. The Trust owns the code, the bookings and every account.</p>
<h2 {nb}>How we would work with you</h2>
{tb(('When','What happens','What we need from you'),[('<b>Week 1</b>','We listen: how does a request travel from the form to a confirmed date today?','One call with the person who answers requests, and ten old ones without names'),('<b>Weeks 2 and 3</b>','The bookings page with your real calendar. You use it next to your own way for a while','Your calendar, and where the belfries are kept'),('<b>Week 4</b>','The page for hirers, with your charges','A yes to each sum and each sentence'),('<b>Week 5</b>','Towing helpers, fees and invoices. Then two weeks of watching together','Helpers who agree to be on the list')],('18%','50%','32%'))}
<p>Your present website can stay. The new pages can open from the links “Bookings” and “Hire charges”.</p>
<h3>Two questions we could not answer</h3><ul><li>65p a mile beyond 50 miles: is that one way, or there and back? In the demo it is one way, and Grace can change it with one tap.</li><li>The Lichfield belfry has its own trust. Should a request go straight to them, or to you first? The demo shows no charge for it.</li></ul>
<h3>Experience</h3><p>11 apps on Google Play, 7 on the App Store and 20 websites: {a('https://pytechdigital.com/work','pytechdigital.com/work')}. We have not built a booking system for mobile belfries before. The concept is our example: please judge us by it.</p>
<h3>Privacy and security</h3><p>The public sees public events only. Phone numbers and cars of helpers are only for the people who plan trips, and every change is recorded. Nobody can honestly promise a site that is never attacked, so there are strong logins and daily copies.</p>
<h3>What you should know</h3>
<ul><li>Charges, cancellation steps, towing weights and the notes of the bells are from mobilebelfries.org, read on 30 December 2026.</li><li>Bases, bookings, events, helpers and requests in the demo are made up. Miles are estimates, not a route.</li><li>The tower is our own 3D drawing, made with AI tools, and not a true picture of your belfries. The sound is made by the browser. It is not a recording.</li><li>There is no price of ours here. We would like to talk first.</li></ul>
<h3>Next step</h3><p>20 minutes on a call, in your hours, with the person who answers the requests. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
