"""RecycleSpot concept, no price in it. Uses the layout and the company facts of an earlier proposal. Writes /tmp/f/pdf/p.html."""
o=open('/tmp/p15/p.py').read()
U='https://recyclespot-actions-concept.onrender.com';a=lambda u,t:f'<a href="{u}">{t}</a>';G='https://play.google.com/store/apps/details?id='
ns={};exec(o[o.index('def tb('):o.index("P='/home")],ns);tb=ns['tb']
P='/home/user/rs/public/'
CSS=o[o.index("CSS='''")+7:o.index("nb='")].rsplit("'''",1)[0].replace("'''+P+'''",P).replace('bg.woff2','hk.woff2').replace('font-weight:200 800','font-weight:100 900').replace('hero.webp','fix.webp').replace('52% 50%/cover','66% 50%/cover').replace('#0b3b45','#06343a').replace('#f5b83d','#cbe34a').replace('#10262b','#06343a')
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-US"><head><meta charset="utf-8"><title>RecycleSpot enhancements: concept by PyTech Digital Private Limited</title><style>{CSS}</style></head><body>
<div class="cv"><div><h1>Don’t trash it yet.</h1><p>Repair, borrow, share and rent on RecycleSpot</p></div><i></i></div><p class="by">A concept for the Mid-America Regional Council Solid Waste Management District.<br><b>PyTech Digital Private Limited</b>, December 2026</p>
<p>Dear Caroline Knecht,</p>
<p>Today RecycleSpot answers “where can I recycle this lamp?”. Your RFP wants it to answer an earlier question too: does the lamp have to go at all? We built a working concept of that search, with real places from your site and from repair cafés, a tool library and rental stores in the region.</p>
<div class="lk"><div><b>1. The public site</b>{a(U,U[8:])}<br>Try “broken lamp” near 64111.</div><div class="hi"><b>2. DEMO LOGIN: visitor, tool library or website coordinator</b>{a(U+'/login.html',U[8:]+'/login.html')}<br>No password. Suggest a place, then add it as Jordan.</div></div>
<p>A {a(U+'/demo.mp4','video of 48 seconds')} shows it from start to finish. This document explains the concept. It is not our formal proposal, which would follow your sections A to G by January 22.</p>
<h2 {nb}>Your five tasks, and where to see them</h2>
{tb(('In the RFP','In the concept'),[
('1. Material search','Repair, borrow, share and rent stand next to donate, recycle and safe drop-off. Results are sorted by action. The first question is about the thing: broken, working, or needed'),
('2. Menus and access to services','Three menus that open, instead of buttons. New things carry a “New” mark. Services by community are two clicks away'),
('3. Homepage','Our own draft, only to show the search. In the project we would build from the design you supply. Branding stays out, as you ask'),
('4. Events and news','Each category has a page of its own. An event leaves the list by itself after its day, and can be saved to a calendar'),
('5. WCAG 2.1 AA','The pages we built passed an automatic check against WCAG 2.1 and 2.2 AA, on a computer and a phone. In the project, people who use a screen reader would test it too')],('30%','70%'))}
<h2>What we saw on recyclespot.org</h2>
<p>We used it as a visitor would, on December 27, 2026.</p>
<ul><li>A search for “Lamps” within 50 miles of 64111 gives 90 recycling centers. The list shows no distances, and none of them repairs a lamp.</li><li>The material menu holds 432 entries, from which a visitor must choose one.</li><li>The green menu text has a contrast of 3.1 to 1, and the white headline on blue 2.4 to 1. WCAG 2.1 AA asks for 4.5 to 1, or 3 to 1 for large text.</li><li>The resources page says nothing yet about repairing, borrowing or renting.</li></ul>
<h2 {nb}>What the concept does</h2>
<div class="g4"><figure><img src="m1.jpg"><figcaption>One sentence is the whole search</figcaption></figure><figure><img src="m2.jpg"><figcaption>Broken: repair first, the next café on top</figcaption></figure><figure><img src="m3.jpg"><figcaption>A rake for one weekend: borrow it</figcaption></figure><figure><img src="m4.jpg"><figcaption>Can it go in my bin?</figcaption></figure></div>
<figure style="width:72%"><img src="desk.jpg"><figcaption>Jordan sees which places were not checked for more than a year. The dates are made up.</figcaption></figure>
<p>A shop owner can suggest a place. Nothing appears in public before Jordan has called. The words people searched for without finding anything are kept, without who searched, and show which place is missing.</p>
<h2 {nb}>How we would work</h2>
<p>These dates follow your RFP: start in March, testing by August 13, everything done by September 30, 2027.</p>
{tb(('When','Work','You see'),[
('<b>March</b>','Time with you, a look at the Drupal site, its modules and taxonomy, and a copy on a test address at Pantheon','A plan for each of the five tasks'),
('<b>April and May</b>','New action terms, place fields and the search. A list of repair, lending and rental places with you','Search on the test site, every two weeks'),
('<b>June</b>','Menus, homepage from your design, event and news categories with their pages','The full site on the test address'),
('<b>July to August 13</b>','WCAG review and fixes, test on phones, test with residents, your comments','Report with each finding and its fix'),
('<b>To September 30</b>','Launch, training for your editors, a written guide, a watch after launch','The new RecycleSpot')],('23%','49%','28%'))}
<h3>What we use, and how it is protected</h3>
<ul><li>Your site stays in Drupal 10 on Pantheon. Places stay content and actions become taxonomy terms, so your editors keep the forms they know. The concept itself is plain web code and runs in the browser.</li><li>Every change goes first to a test copy, with a backup, and can be taken back.</li><li>Editors sign in with a second step, and each sees only what they need. Search words are stored without a name.</li><li>No one can honestly promise that a site can’t be broken into. So we plan for regular updates, tested backups and a written plan for a bad day.</li><li>All data belongs to MARC. We aim for forms that a ten-year-old could use.</li></ul>
<p><b>How we used AI.</b> Your RFP asks for this. AI tools helped us write the code of the concept, gather public facts and draft this document, and they made the photos. We checked the pages with tests. In the project we would name every use, and a person would check every place and every line of code.</p>
<p><b>Please read it as a concept.</b> It is not an official site. Suggestions, check dates, Luis and Jordan are made up. It holds 48 places, not your full list, and each needs a call before a real launch.</p>
'''
t=o[o.index("<h2>Who we are</h2>"):o.index("</body></html>'''")]
for x,y in [("<h2>Who we are</h2>","<h2 {nb}>Who we are</h2>"),("Work for a good cause","A public site that its own team keeps up to date"),("We have not built a festival website before, and we are in India, so we would meet by video, in your working hours.","We are in India, so we would meet by video, in your working hours. The projects on this page are not built in Drupal. In a formal proposal we would name the Drupal developer who does this work."),("<h3>Cost and next step</h3>","<h3>Next step</h3>"),("We would rather hear first what you need and what the festival can carry. A 20-minute call is enough for that, and an honest figure follows after it.","We would like to send a formal proposal by January 22, 2027. If your rules allow a 20-minute call before that, we would be glad to show you the concept.")]:
    assert x in t,x;t=t.replace(x,y)
H+=eval("f'''"+t+"'''",{'tb':tb,'a':a,'G':G,'nb':nb})+'</body></html>'
open('/tmp/f/pdf/p.html','w').write(H)
