"""Makes src/video.cjs: the recorder from the last demo with this demo's story."""
v=open('/home/user/ff/src/video.cjs').read()
h=v[:v.index("await card(")].replace('8137','8138').replace('/home/user/ff/','/home/user/bx/').replace('/tmp/kf','/tmp/kb')
for a,b in [('#f5b83d','#ffc21a'),('#10262b','#101a33'),('#0b3b45','#0f1f4d'),('bg.woff2','ar.woff2'),('font-family:Bri;font-weight:200 800','font-family:Arc;font-weight:100 900;font-stretch:62% 125%'),('28px Bri','28px Arc'),('1.4 Bri','1.4 Arc'),("font:800 84px/.92 Bri;letter-spacing:-.05em","font:850 80px/.92 Arc;font-stretch:80%;letter-spacing:-.01em"),("52% 50%/cover","72% 50%/cover")]:
    assert a in h,a;h=h.replace(a,b)
S='''await p.goto(base);const put=(k,v)=>p.evaluate(([k,v])=>localStorage.setItem('bx1-'+k,JSON.stringify(v)),[k,v]);await put('now','2026-12-28T07:10');
await card('art/ferry.webp','One timetable. Everything follows it.','A working concept for Bequia Express: website, tickets, office and dock.<br><br>PyTech Digital, December 2026',3.4);
await go('index.html','Press where you are, then where you are going');await p.evaluate(()=>scrollTo(0,300));await ov();await shot(1.4);await to(L('[data-port=kin]'));await L('[data-port=kin]').click();await ov();await shot(.7);await to(L('[data-port=uni]'));await L('[data-port=uni]').click();await ov();await shot(1.2);cap='The next boats, with stops and free seats';await mid(L('.bd li'));await shot(2.2);
cap='';await go('times.html?a=kin&b=uni&d=2026-12-30','No boat on a holiday Wednesday, and it says which day there is one');await shot(2.6);
await go('book.html?s=2026-12-28_south&a=kin&b=uni','Booking: the price adds itself up');await shot(.8);await ck(L('[data-u=a]'),.4);await ck(L('[data-u=c]'),.4);await ck(L('.ch label','Car'),1.2);await mid(L('#rd'));await to(L('#rd'));await p.selectOption('#rd','2027-01-03');cap='Coming back on Sunday. The driver travels with the car.';await ov();await shot(1.8);await typ('#f-name','Nia Cole',.1);await typ('#f-tel','+1 784 555 0100',.2);await to(L('.bk .btn.big'));await L('.bk .btn.big').click();await p.waitForURL(/ticket/);await p.waitForTimeout(300);await top();cap='The ticket stays on the phone, also without a signal';await ov();await shot(3);
await go('login.html','Demo login, no password. Now Marva, in the office.');await shot(1.8);await to(L('.who a','Marva'));await L('.who a','Marva').click();await p.waitForURL(/staff/);await p.waitForTimeout(300);cap='Every boat, with how full it is';await ov();await shot(1.6);
await go('staff.html?as=M#sail/2026-12-28_south','Rough sea. The 11:30 will leave later.');await shot(1);await ck(L('.cb','new time'),.5);await p.fill('#nt','12:15');await ov();await shot(.5);cap='She sees who will be told, and what they will read';await ck(L('[data-w^="The sea"]'),2.6);cap='One press';await ck(L('#sv'),1);
await go('ticket.html','The passenger’s ticket already knows');await shot(3);
await go('staff.html?as=M#post','And so does the poster for Facebook and WhatsApp');await p.waitForTimeout(400);await mid(L('#cv'));await shot(3.4);
await go('staff.html?as=K#dock/2026-12-28_south','Kemron, on the dock: who is coming, people and cars');await shot(1.6);await typ('#q','Nia',.4);cap='On board. The count changes at once.';await ck(L('[data-in]'),2.2);
await go('staff.html?as=M#sail/2026-12-28_south','If the boat can’t run at all');await ck(L('.cb','not running'),.8);await ck(L('#sv'),.6);await p.evaluate(()=>localStorage.removeItem('bx1-in'));await go('ticket.html','The ticket says why, and offers the next boats for free');await shot(3.4);
await card('art/dock.webp','Try it yourself.','bequia-ferry-concept .onrender.com<br><b>Open “Demo login”. No password.</b><br><br>Passengers and staff are made up. Photos are made with AI.',3.6);
'''
t=v[v.index("list+=`file 'fr/${String(n-1)"):]
open('/home/user/bx/src/video.cjs','w').write(h+S+t)
