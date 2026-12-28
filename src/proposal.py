"""Park Heights Renaissance note, no price in it."""
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,G,tb=ns['a'],ns['G'],ns['tb'];U='https://neighborhood-site-concept.onrender.com';P='/home/user/ph/public/'
CSS=ns['CSS'].replace('Bri','Bc').replace('/home/user/ff/public/bg.woff2',P+'bc8.woff2').replace('/home/user/ff/public/art/hero.webp',P+'art/street.webp').replace('200 800','800').replace('#10262b','#1a211c').replace('#0b3b45','#124a2b').replace('#f5b83d','#ffb91a').replace('#6d858c','#77857c').replace('#c3d3d6','#d5ddd7').replace('font-size:54pt','font-size:47pt').replace('52% 50%','78% 50%')
F=f"@font-face{{font-family:Ba;src:url({P}b4.woff2);font-weight:400}}@font-face{{font-family:Ba;src:url({P}b6.woff2);font-weight:600 800}}body{{font-family:Ba!important}}h1,h2,h3{{font-family:Bc!important;letter-spacing:0!important}}"
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Website for Park Heights Renaissance: a first note from PyTech Digital</title><style>{CSS}{F}</style></head><body>
<div class="cv"><div><h1>Live here. Play here. Thrive here.</h1><p>A campaign website for Park Heights Renaissance</p></div><i></i></div><p class="by">First note, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p>
<p>Dear Park Heights Renaissance team,</p>
<p>Your RFP asks for a website that goes beyond a traditional nonprofit site and moves people to join. Your own footer already has the best line for it. We put those words first and built a concept around them, so that you can judge an idea and not a promise.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>The first page, in three languages.</div><div class="hi"><b>2. DEMO LOGIN: three staff roles</b>{a(U+'/login.html',U[8:]+'/login.html')}<br>No password. Propose a number, then approve it.</div></div>
<p>A {a(U+'/demo.mp4','46-second video')} shows it from start to end.</p>
<h2 {nb}>Your scope, in the concept</h2>
{tb(('In the RFP','What you can try today'),[
('<b>Campaign-style home page</b>','Three big lines, one large number, and one question with four paths: I live here, I want to partner, I want to give, I run a business'),
('<b>Impact and data</b>','385 finished homes, added up from four projects on your Housing page. Staff update numbers by hand or from a table. Each has a source, a day and a second person who approves'),
('<b>Events</b>','List, filter, calendar file and archive. Neighbors send events, and the form checks your published sharing rules'),
('<b>Forms</b>','Six kinds of letters, each to the right desk. Old letters are deleted after a set time'),
('<b>Donations</b>','The visitor chooses an amount, then your Network for Good page opens'),
('<b>Accessibility and phones</b>','Tested on three screen sizes with a WCAG 2.2 AA tool, keyboard use, and a button that stops all movement'),
('<b>English, Spanish, French</b>','The switch works on the first page. The two translations are drafts for a native speaker'),
('<b>Easy for staff</b>','Change the first page and see it before it is public')],('30%','70%'))}
<figure style="width:84%"><img src="desk.jpg"><figcaption>The first page. The photo was made with AI. Yours would show your neighbors.</figcaption></figure>
<div class="g4" {nb}><figure><img src="m1.jpg"><figcaption>First page</figcaption></figure><figure><img src="m2.jpg"><figcaption>Impact</figcaption></figure><figure><img src="m3.jpg"><figcaption>Events</figcaption></figure><figure><img src="m4.jpg"><figcaption>Staff: numbers</figcaption></figure></div>
<h2>What we noticed on today’s site</h2>
<ul><li>On the first page, “Clean and Green” leads to a page that does not exist.</li><li>The Who We Are page says over 22,000 residents, the Submit An Event page over 25,000.</li><li>15 of the 18 pictures on the first page have no description for blind visitors.</li><li>The holiday list says “November 26 to November 17”, and the Education page shows a different office number than the other pages.</li></ul>
<h2>From concept to WordPress</h2>
<p>You ask for WordPress on your own domain and hosting. The concept is plain web code, made to be judged quickly. The real site would be a custom WordPress theme with your own blocks, not a bought template. Texts, photos, events and numbers would be changed in forms so simple that a ten-year-old could do it. You would own the project’s code and keep all administrator accounts.</p>
<h2 {nb}>A plan for March 31</h2>
{tb(('When','Work','What we need from you'),[
('<b>January 8 to 22</b>','Review of the current site, sitemap, wireframes, look','One contact person, access, two meetings'),
('<b>January 25 to February 5</b>','Design of the main pages, list of what moves','Answers within three working days'),
('<b>February 8 to March 5</b>','Building in a test site, forms, donation link, events, numbers','Texts, photos, names for the numbers'),
('<b>March 8 to 19</b>','Moving content, redirects, tests with phones and keyboards','A test by five residents'),
('<b>March 22 to 31</b>','Corrections, training, written guide, launch','Approval by March 26'),
('<b>April</b>','30 days of corrections','A list of what bothers you')],('26%','42%','32%'))}
<p>The main risk is content that arrives late. If that happens, we would launch the first page, Impact, Events, Support and Contact on March 31, and move the older pages in April.</p>
<h3>Security and privacy</h3>
<ul><li>Two-step sign-in, rights by role, daily backups, and a test that restores one.</li><li>Few plugins, each named with its cost and its update plan.</li><li>Nobody can honestly promise a site that is never attacked. So a written plan says who does what in the first hour, and when you are told.</li></ul>
<h2 {nb}>Who we are</h2>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
{tb(('Project','What we made','Why it matters here'),[('<b>USP India</b><br>'+a('https://uspindia.org','uspindia.org'),'Website of a nonprofit','A public cause and its supporters'),(f"<b>Moonlight Neurocare</b><br>{a(G+'com.moonlightneurocare.app','Google Play')}",'App and website for a care center','Clear words for families'),(f"<b>Farmer Foods</b><br>{a(G+'in.farmerfoods.app','Google Play')}",'Customer, staff and admin apps on one database','Several roles, each with its own rights')],('27%','42%','31%'))}
<h3>What you should know</h3>
<ul><li>We work from India, with no office in Baltimore. Our day would overlap with your morning, and training would be by video.</li><li>We do not know Park Heights as you do. Facts and numbers come from your public website, read on December 28, 2026. We may have misread something.</li><li>Staff, letters and events marked “sample” in the concept are made up. The photos were made with AI and show no real neighbors. AI tools helped us write the code and this note.</li><li>You ask for two client references. We would arrange these talks with our clients at the right moment.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
