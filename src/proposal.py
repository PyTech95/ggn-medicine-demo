"""Bron Afon website proposal, no price in it. Uses the layout and the company facts of the last proposal. Writes /tmp/f/pdf/p.html."""
o=open('/tmp/p15/p.py').read()
U='https://bron-afon-website-concept.onrender.com';a=lambda u,t:f'<a href="{u}">{t}</a>';G='https://play.google.com/store/apps/details?id='
ns={};exec(o[o.index('def tb('):o.index("P='/home")],ns);tb=ns['tb']
P='/home/user/ba/public/'
CSS=o[o.index("CSS='''")+7:o.index("nb='")].rsplit("'''",1)[0].replace("'''+P+'''",P).replace('bg.woff2','at.woff2').replace('font-weight:200 800','font-weight:100 800').replace('hero.webp','street.webp').replace('52% 50%/cover','60% 50%/cover').replace('#0b3b45','#14283c').replace('#f5b83d','#ffd24d').replace('#10262b','#14283c').replace('letter-spacing:-.055em','letter-spacing:-.02em').replace('letter-spacing:-.03em','letter-spacing:-.01em')
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Bron Afon website: concept proposal by PyTech Digital Private Limited</title><style>{CSS}</style></head><body>
<div class="cv"><div><h1>What do you need?</h1><p>A new website for Bron Afon</p></div><i></i></div><p class="by">A concept for Bron Afon Community Housing (BAF26042).<br><b>PyTech Digital Private Limited</b>, December 2026</p>
<p>Dear procurement team,</p>
<p>Someone whose boiler has stopped wants one answer: ring now, or wait for a visit? We built a working concept of a website that gives that answer after two questions, in English and in Welsh. The tools for Communications and the repairs team are in it too.</p>
<div class="lk"><div><b>1. The public site</b>{a(U,U[8:])}<br>Press Cymraeg at the top for Welsh.</div><div class="hi"><b>2. DEMO LOGIN: tenant, Communications or repairs</b>{a(U+'/login.html',U[8:]+'/login.html')}<br>No password. Report a repair, then book it as Gareth.</div></div>
<p>A {a(U+'/demo.mp4','video of about a minute')} shows it from start to finish. This document explains the concept. It is not our formal tender, which goes through Sell2Wales.</p>
<h2 {nb}>What the notice asks for, and where to see it</h2>
{tb(('In the notice','In the concept'),[
('Modern and accessible','Large type, strong contrast, short sentences. The pages we built passed an automatic check against WCAG 2.2 AA, on a computer, a tablet and a phone. People would test it too'),
('Bilingual','Each page has an English and a Welsh side. If only one of them changes, the page can’t be published'),
('Everything the current site does, and better','Repairs, rent, garages, homes, swaps, help pages, notices. My Bron Afon and Homeseeker stay where they are and are linked'),
('Flexible, able to evolve','Communications changes pages and notices without a developer. The list of failed searches says what to write next'),
('Support and improvement over three years','A fixed rhythm: security updates, a monthly look at searches and speed, and a small improvement in each round')],('36%','64%'))}
<h2>What we saw on bronafon.org.uk</h2>
<p>We read it as a visitor would, on 27 December 2026.</p>
<ul><li>In the menu, “Residents” leads to the address http://residents/, which does not exist.</li><li>On the pages we opened we found no switch to Welsh. Some documents are in Welsh.</li><li>On the front page, 6 of 11 pictures have no description for people who use a screen reader.</li><li>One question about a roof leak has an answer about invoices.</li></ul>
<h2 {nb}>What the concept does</h2>
<div class="g4"><figure><img src="m1.jpg"><figcaption>A spelling mistake still finds the answer</figcaption></figure><figure><img src="m2.jpg"><figcaption>An emergency by your published list: ring now</figcaption></figure><figure><img src="m3.jpg"><figcaption>The same front page in Welsh</figcaption></figure><figure><img src="m4.jpg"><figcaption>The tenant sees the booked visit</figcaption></figure></div>
<figure style="width:72%"><img src="desk.jpg"><figcaption>Megan changed the English only, so the page waits for the Welsh.</figcaption></figure>
<p>A notice has a start and an end, and disappears by itself. The words that people searched for without finding anything are kept, without who searched. Megan gives such a word to a page, and the search knows it from then on.</p>
<h2 {nb}>How we would work</h2>
<p>The notice gives 15 February 2027 to 15 February 2030. This is our first idea. It will change with the full tender documents.</p>
{tb(('When','Work','You see'),[
('<b>February and March</b>','Time with tenants, Communications, ICT and the contact centre. A list of every page: keep, shorten, join or drop','Tested page plan in both languages'),
('<b>April and May</b>','Design and build of search, repairs, rent, homes, garages, help and the editor','A working link every two weeks'),
('<b>June</b>','Moving content, Welsh by a qualified translator, links to your other systems','The full site on a test address'),
('<b>July</b>','Test with people who use a screen reader, security test, redirects from old addresses, training','Reports, fixes, then the new site'),
('<b>After that</b>','Support, updates and a round of improvements at an agreed rhythm, to February 2030','A short report each time')],('23%','49%','28%'))}
<h3>What we use, and how it is protected</h3>
<ul><li>React and an SQL database, built for you, with an editor made for your team. If your ICT team prefers a known CMS, we would like to hear that early.</li><li>Staff sign in with a second step, and each person sees only their own area. A log shows who changed what.</li><li>Data is encrypted, kept in the UK if you require it, and deleted after a time you decide. Search words are stored without a name.</li><li>No one can honestly promise that a system can’t be broken into. So we plan for regular updates, tested backups, an outside security test and a written plan for a bad day.</li><li>Texts can be changed without a developer. We aim for something a ten-year-old could use.</li></ul>
<p><b>Please read it as a concept.</b> It is not an official site. Reports, staff and notices are made up, no repair is booked, and the photos are made with AI. The Welsh is a draft that a translator must go through.</p>
'''
t=o[o.index("<h2>Who we are</h2>"):o.index("</body></html>'''")]
for x,y in [("<h2>Who we are</h2>","<h2 {nb}>Who we are</h2>"),("Work for a good cause","A public site that its own team keeps up to date"),("We have not built a festival website before, and we are in India, so we would meet by video, in your working hours.","We have not built a website for a housing association before, and we are in India. We would work by video, in your working hours, and would need a qualified Welsh translator. We would name that person in a formal tender."),("<h3>Cost and next step</h3>","<h3>Next step</h3>"),("We would rather hear first what you need and what the festival can carry. A 20-minute call is enough for that, and an honest figure follows after it.","We would like to answer the full documents on Sell2Wales by 15 January 2027. If the rules of the competition allow a short call before that, we would be glad to show you the concept.")]:
    assert x in t,x;t=t.replace(x,y)
H+=eval("f'''"+t+"'''",{'tb':tb,'a':a,'G':G,'nb':nb})+'</body></html>'
open('/tmp/f/pdf/p.html','w').write(H)
