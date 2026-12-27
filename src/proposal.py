"""BDRIS Citizen Portal proposal, no price in it. Uses the layout and the company facts of the last proposal. Writes /tmp/f/pdf/p.html."""
o=open('/tmp/p15/p.py').read()
U='https://birth-registration-concept.onrender.com';a=lambda u,t:f'<a href="{u}">{t}</a>';G='https://play.google.com/store/apps/details?id='
ns={};exec(o[o.index('def tb('):o.index("P='/home")],ns);tb=ns['tb']
P='/home/user/nb/public/'
CSS=o[o.index("CSS='''")+7:o.index("nb='")].rsplit("'''",1)[0].replace("'''+P+'''",P).replace('bg.woff2','la.woff2').replace('font-weight:200 800','font-weight:100 800').replace('hero.webp','family.webp').replace('52% 50%/cover','72% 50%/cover').replace('#0b3b45','#2b1420').replace('#f5b83d','#ff9dbb').replace('#10262b','#2b1420').replace('letter-spacing:-.055em','letter-spacing:-.02em').replace('letter-spacing:-.03em','letter-spacing:-.01em')
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>A citizen portal beside BDRIS: concept proposal by PyTech Digital Private Limited</title><style>{CSS}@font-face{{font-family:Bri;src:url(file://{P}bn.woff2);font-weight:100 800;unicode-range:U+0980-09FF}}</style></head><body>
<div class="cv"><div><h1>Register a birth, then follow it.</h1><p>A citizen portal beside BDRIS</p></div><i></i></div><p class="by">A concept for the British Council, E-ffective Governance Project (RFP1038457).<br><b>PyTech Digital Private Limited</b>, December 2026</p>
<p>Dear Rajiv Gupta,</p>
<p>A family should be able to start an application on a phone, stop when the baby cries, and carry on later. It should know the fee before it begins, and find its application again even on a day when BDRIS is down. We built a working concept of that portal, in Bangla and English, with the registrar’s side next to it.</p>
<div class="lk"><div><b>1. The public site</b>{a(U,U[8:])}<br>Press বাংলা at the top for Bangla.</div><div class="hi"><b>2. DEMO LOGIN: family, helper or registrar</b>{a(U+'/login.html',U[8:]+'/login.html')}<br>No password. Send an application, then approve it as the registrar.</div></div>
<p>A {a(U+'/demo.mp4','video of one minute')} shows it from start to finish. This document explains the concept. It is not our formal bid, which goes through MyProcurement.</p>
<h2 {nb}>What the notice asks for, and where to see it</h2>
{tb(('In the notice','In the concept'),[
('Citizens create an account and a dashboard','“My applications”, with the state of each one and what happened when. Signing in itself is described, not built'),
('Start, save and submit applications for a birth or a death','One subject per page, saved after every key press. A link leads back to the same page'),
('Upload documents','Only the papers that fit the date. A dark, small or blurred photo is refused at once, and a good one is made smaller'),
('Pay online','The fee follows from the date: free, ৳25 or ৳50. Mobile payment, card or at the office, played without real money'),
('Hand over to BDRIS by a private interface','Sent at once, or kept in order and sent when BDRIS is back. Try it: “Connection”, as the registrar'),
('BDRIS stays the authority','The portal keeps no register. Numbers and certificates come from BDRIS and the office')],('42%','58%'))}
<h2>What we saw on bdris.gov.bd</h2>
<p>We opened it as a visitor would, on 27 December 2026. We filled in nothing.</p>
<ul><li>The address of the application form, opened directly, shows only “Please type on browser: https://bdris.gov.bd”. A link shared by a hospital or a relative therefore leads nowhere.</li><li>On a window 894 pixels wide, the last menu item is cut by the line below it, and the form starts far down, after a long empty space.</li><li>The page is in Bangla, but tells screen readers that it is in English. It has no main heading.</li></ul>
<h2 {nb}>What the concept does</h2>
<div class="g4"><figure><img src="m1.jpg"><figcaption>One date, and the fee and papers are clear</figcaption></figure><figure><img src="m2.jpg"><figcaption>A bad photo is caught before it is sent</figcaption></figure><figure><img src="m3.jpg"><figcaption>BDRIS is down: saved, with a number</figcaption></figure><figure><img src="m4.jpg"><figcaption>One paper asked for again, in Bangla</figcaption></figure></div>
<figure style="width:80%"><img src="desk.jpg"><figcaption>The registrar’s side. Every look at an application is written down.</figcaption></figure>
<p>A helper at a Union Digital Centre can fill in the form with a citizen, after asking for consent and using the citizen’s own number. The screen says that the fee shown is the whole fee. After sending, the helper sees the number and the state, not the names or papers.</p>
<h2 {nb}>How we would work</h2>
<p>The notice gives 1 March 2027 to 29 February 2028. This is our first idea. It will change with the full tender documents.</p>
{tb(('When','Work','You see'),[
('<b>March and April</b>','Time with families, helpers and registrars, online and through your people in the pilot districts. Agree the rules, the papers and the interface with the Registrar General’s office','Tested page plan in Bangla, written interface agreement'),
('<b>May to July</b>','Accounts, both applications, uploads, dashboard, messages, payment in test mode','A working link every two weeks, on a cheap phone'),
('<b>August and September</b>','Connection to a BDRIS test system, waiting line, helper screens, administration','Full journeys from phone to registrar'),
('<b>October</b>','Independent security test, accessibility test, load test, trial in one office','Reports, and the fixes'),
('<b>November to February</b>','Pilot, improvements, training by video, handover to your team','The portal in use, guides, all code')],('21%','51%','28%'))}
<h3>What we use, and how people’s details are protected</h3>
<ul><li>React for the portal, an SQL database, and React Native if an app is wanted later. We would fit it to the servers and firewall listed for the project.</li><li>Citizens’ data can stay on servers in Bangladesh, run by the government. Our developers would work with made-up data and would not need real records.</li><li>A separate portal means the public never reaches the BDRIS back office. The portal can hand over an application and receive its state. It can’t read the register.</li><li>Data is encrypted. Staff sign in with a second step, and the log of who looked at what can’t be changed. Draft applications are deleted after a time you decide.</li><li>No one can honestly promise that a system can’t be broken into. So we plan for tested backups, an outside security test and a written plan for a bad day.</li><li>Texts can be changed in Bangla and English without a developer. We aim for something a ten-year-old could use.</li></ul>
<p><b>Please read it as a concept.</b> It is not an official site. Offices, people and numbers are made up, the connection to BDRIS is played, and the photos are made with AI. The papers for a death are simplified, and the Bangla is a draft that a native writer must go through.</p>
'''
t=o[o.index("<h2>Who we are</h2>"):o.index("</body></html>'''")]
for x,y in [("<h2>Who we are</h2>","<h2 {nb}>Who we are</h2>"),("Work for a good cause","A public site that its own team keeps up to date"),("We have not built a festival website before, and we are in India, so we would meet by video, in your working hours.","We have not built a civil registration system before, and we are in India. We would work by video, and would need a Bangla editor and someone on the ground for visits. We would name both in a formal bid."),("<h3>Cost and next step</h3>","<h3>Next step</h3>"),("We would rather hear first what you need and what the festival can carry. A 20-minute call is enough for that, and an honest figure follows after it.","We would like to read the full documents in MyProcurement and bid by 19 January 2027. If the rules of the competition allow a short call before that, we would be glad to show you the concept.")]:
    assert x in t,x;t=t.replace(x,y)
H+=eval("f'''"+t+"'''",{'tb':tb,'a':a,'G':G,'nb':nb})+'</body></html>'
open('/tmp/f/pdf/p.html','w').write(H)
