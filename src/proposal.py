"""Friendship PCS note, no price in it. Run this, then print p.html with pdfn.cjs."""
import re
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,G,tb=ns['a'],ns['G'],ns['tb'];U='https://school-dashboard-concept.onrender.com';P='/home/user/fd/public/'
CSS=ns['CSS'].replace('Bri','Sg').replace('/home/user/ff/public/bg.woff2',P+'sg.woff2').replace('/home/user/ff/public/art/hero.webp',P+'art/hall.webp').replace('200 800','400 900').replace('#10262b','#23151f').replace('#0b3b45','#4a1239').replace('#f5b83d}.lk','#ffc94d}.lk').replace('#f5b83d','#ffc94d').replace('#6d858c','#8b7784').replace('#c3d3d6','#e3dae0').replace('font-size:54pt','font-size:41pt').replace('52% 50%','76% 50%')
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Unified Data Dashboard for Friendship Public Charter School: a first note from PyTech Digital</title><style>{CSS}</style></head><body>
<div class="cv"><div><h1>Five questions, answered before first period.</h1><p>Unified Data Dashboard for Friendship Public Charter School</p></div><i></i></div><p class="by">First note, with a working concept<br><b>PyTech Digital Private Limited</b>, December 2026</p>
<p>Dear Ruby Sherman,</p>
<p>Your RFP asks for a dashboard with views for each role, on top of one consistent scholar record. We wanted to test our understanding before a proposal, so we built a concept that you can open now, on a computer or a phone.</p>
<div class="lk"><div><b>1. The concept</b>{a(U,U[8:])}<br>The idea, and your ten deliverables.</div><div class="hi"><b>2. DEMO LOGIN: five roles</b>{a(U+'/login.html',U[8:]+'/login.html')}<br>No password. Start as the counselor.</div></div>
<p>A {a(U+'/demo.mp4','47-second video')} shows it from start to end. All campuses, scholars, staff and numbers in it are made up.</p>
<h2 {nb}>Start with questions, not with charts</h2>
<p>The RFP asks for “the priority questions the dashboard must answer.” We tried five. In the discovery phase your leaders, principals, counselors and teachers replace them with their own.</p>
{tb(('Question','What the dashboard answers','Who sees it first'),[
('<b>What must we do today?</b>','The next attendance step for each scholar and its date: the call, the support team, the letter, the referral','Counselor, principal'),
('<b>Who needs us first?</b>','Scholars with two of three warning signs, and the reason in plain words','Teacher, principal'),
('<b>Who is missing school?</b>','Chronic absence by campus, grade, homeroom and weekday','Network leader'),
('<b>Is learning moving?</b>','MAP from fall to winter, and course grades by subject','Network leader, teacher'),
('<b>Can we trust the numbers?</b>','Eight checks on every load. If a class did not send attendance, the page says so first','Everyone')],('27%','48%','25%'))}
<figure style="width:88%"><img src="desk.jpg"><figcaption>The first page of a principal. Each number opens the list behind it.</figcaption></figure>
<h2 {nb}>Your ten deliverables</h2>
{tb(('In the RFP','How we would do it'),[
('<b>1. Discovery and requirements</b>','Interviews by role, a list of the priority questions, and a list of every source with its condition'),
('<b>2. Architecture recommendation</b>','Two or three options with license, hosting and upkeep costs. You approve one before we build'),
('<b>3. Warehouse and integrations</b>','Scheduled loads from your student information system, tests, class lists and enrollment. When two records differ, a person decides if they are the same scholar'),
('<b>4. Dashboard by role</b>','React screens on an SQL warehouse, fitted to your team. They are tested with your staff every two weeks. A leader builds a new view by choosing three words'),
('<b>5. Security and privacy</b>','Your single sign-on, rights checked on the server, a record of every opened scholar page, groups under 10 hidden, FERPA and DC terms in the contract'),
('<b>6. Implementation plan</b>','See the next page'),
('<b>7. Testing and launch</b>','Each campus compares the totals with the source before anyone relies on them'),
('<b>8. Training and adoption</b>','Short sessions by role, a one-page guide for each, and training for your administrators'),
('<b>9. Documentation and handover</b>','Data dictionary inside the dashboard, data models, pipeline code. You own all of it'),
('<b>10. Ongoing support</b>','Written response times, a list of requests that you rank, and a dated plan for your team to take over')],('32%','68%'))}
<div class="g4"><figure><img src="m1.jpg"><figcaption>Counselor: today</figcaption></figure><figure><img src="m2.jpg"><figcaption>Steps with dates</figcaption></figure><figure><img src="m3.jpg"><figcaption>One scholar</figcaption></figure><figure><img src="m4.jpg"><figcaption>Your own question</figcaption></figure></div>
<h2 {nb}>A possible calendar</h2>
<p>You ask for a system in full operation by the start of school year 2027/28. We assume a start in February. The dates move with your award.</p>
{tb(('When','Work','What you see'),[
('<b>February</b>','Discovery: roles, questions, sources, data condition','List of questions and sources'),
('<b>March</b>','Architecture options, security review, your approval','Recommendation with costs'),
('<b>March to May</b>','Warehouse, first sources, checks, matching of records','Checked data, week by week'),
('<b>April to June</b>','Dashboards by role, tested with one elementary and one high school','A new link every week'),
('<b>June and July</b>','All campuses, accuracy tests, staff tests, corrections','Signed totals for each campus'),
('<b>August 2027</b>','Training by role, launch, daily help in the first weeks','The dashboard in use'),
('<b>After launch</b>','Support, new requests, step by step handover to your team','Regular report')],('23%','49%','28%'))}
<h3>Privacy and security</h3>
<ul><li>We would build and test with made-up scholars. Real records stay in your own cloud account in the United States, and we agree in writing who may reach them.</li><li>Two-step sign-in, rights by role, encryption on the way and at rest, and backups that we test by restoring them.</li><li>Nobody can honestly promise a system that is never attacked. So a written plan says who does what in the first hour, and when you are told.</li><li>Accessibility is tested to WCAG 2.2 AA with tools and by hand, on a phone too.</li></ul>
<h2 {nb}>Who we are</h2>
{tb(None,[('<b>Company</b>','PyTech Digital Private Limited, since 2022, Gurugram, India. 15 people: 3 designers, 5 developers and 3 testers among them'),('<b>Published work</b>','11 apps on Google Play, 7 on the App Store and 20 websites: '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Your team</b>','Rajeev Kumar leads the project. Raj for design, Priya for development, Dheeraj for testing')],('22%','78%'))}
{tb(('Project','What we made','Why it matters here'),[(f"<b>Farmer Foods</b><br>{a(G+'in.farmerfoods.app','Google Play')}",'Customer, staff and admin apps with a web portal on one PostgreSQL database','Several roles, each with its own rights, on the same data'),(f"<b>Moonlight Neurocare</b><br>{a(G+'com.moonlightneurocare.app','Google Play')}",'App and website for a care center','Care with personal information'),('<b>USP India</b><br>'+a('https://uspindia.org','uspindia.org'),'Website of a nonprofit','Work for a public cause')],('27%','42%','31%'))}
<h3>What you should know</h3>
<ul><li>We work from India, with no office in the United States. Our day would overlap with your morning, and we would agree on fixed meeting hours.</li><li>We have not yet built a data warehouse for a school network. This concept is meant to show how we would think about yours.</li><li>Your RFP asks for insurance, references, financial statements and CBE proof. Our insurance is in India today. Before a full proposal we would tell you plainly how we meet each point, or with which partner. We will gladly arrange talks with our clients at the right moment.</li><li>The attendance steps in the concept follow OSSE’s public guide for 2025-26. We would check each rule with you.</li><li>The two photos were made with AI, and AI tools helped us write the code and this note.</li></ul>
<h3>Next step</h3>
<p>A 20-minute call is enough to learn if this goes in the right direction. Rajeev Kumar, Founder and CEO, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, India.</p></body></html>'''
open('/tmp/f/pdf/p.html','w').write(H)
