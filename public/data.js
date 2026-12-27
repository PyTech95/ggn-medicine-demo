/* Venues, hours, access and dog rules come from fossilfestival.com. Sessions, people and stalls are made-up examples. */
const VEN={
 mar:{n:'Marine Theatre',step:1},
 jub:{n:'Jubilee Pavilion',step:1},
 pin:{n:'The Pine Hall',step:1},
 hub:{n:'The Hub',step:1,dog:'Guide dogs only'},
 mus:{n:'Lyme Regis Museum',step:1,dog:'Guide dogs only',many:1},
 mal:{n:'The Malthouse Gallery',step:1},
 bak:{n:'The Bakehouse Studio',step:0},
 lis:{n:'Lister Gardens',step:1,many:1},
 par:{n:'Marine Parade',step:1,many:1}};
const S=(id,day,s,e,v,k,a,t,x,tix)=>({id,day,s:FF.toM(s),e:FF.toM(e),v,k,a,t,x,tix:tix||0});
const KIND={talk:'Talk',show:'Show',make:'Hands-on',walk:'Fossil walk',meet:'Meet a scientist'},AGE={all:'Everyone',kids:'Children',deep:'Keen fossil hunters'};
const SEED_S=[
S('s1','sat','10:15','11:00','mar','talk','all','How a sea monster ends up in a cliff','From warm Jurassic sea to Dorset beach, in forty-five minutes.'),
S('s2','sat','11:30','12:30','mar','show','kids','Rocks, live','Loud, silly and accurate. Bring someone small.',1),
S('s3','sat','13:15','14:00','mar','talk','deep','Reading a bite mark','What broken bones say about who ate whom.'),
S('s4','sat','15:00','16:15','mar','show','all','Film and questions','A short film about a cliff rescue, then the people who dug.',1),
S('s5','sat','10:30','12:00','pin','make','kids','Cast your own ammonite','Mix, pour, wait, paint. You take it home.'),
S('s6','sat','13:00','14:30','pin','make','all','Draw a living ammonite','Palaeoart for people who say they can’t draw.'),
S('s7','sat','11:00','11:45','hub','talk','deep','Student talks, part one','Three new researchers, fifteen minutes each.'),
S('s8','sat','14:00','15:00','hub','meet','all','Bring your find','Put it on the table and ask a scientist what it is.'),
S('s9','sat','10:00','12:00','mus','walk','all','Guided fossil walk, morning tide','Meet at the Museum. Sturdy shoes, and book ahead.',1),
S('s10','sat','13:30','15:30','mus','walk','kids','Family fossil walk','Shorter and slower, with more stopping.',1),
S('s11','sat','12:30','13:15','jub','show','all','Mary’s story, told outside','A walk through Mary Anning’s life by the sea.'),
S('s12','sat','14:45','15:30','jub','show','kids','Dinosaur parade warm-up','Learn the stomp, then join in on Marine Parade.'),
S('s13','sat','11:00','12:30','bak','make','deep','Clean a fossil under the microscope','Small group, steady hands. Up a flight of stairs, no lift.',1),
S('s14','sat','10:00','17:00','mal','meet','all','Palaeoart corner','Artists at work all day. Ask them anything.'),
S('s15','sun','10:15','11:00','mar','talk','all','What Mary Anning got right','And why it took so long to say so.'),
S('s16','sun','11:30','12:30','mar','show','kids','Rocks, live','The same show again, for Sunday people.',1),
S('s17','sun','13:15','14:00','mar','talk','deep','Dinosaurs that swam, and those that didn’t','A friendly argument with slides.'),
S('s18','sun','10:30','12:00','pin','make','kids','Cast your own ammonite','Mix, pour, wait, paint. You take it home.'),
S('s19','sun','13:30','15:00','pin','make','all','Print with fossils','Ink, paper and a very old shell.'),
S('s20','sun','11:00','11:45','hub','talk','deep','Student talks, part two','Three more researchers, fifteen minutes each.'),
S('s21','sun','14:00','15:00','hub','meet','all','Bring your find','Put it on the table and ask a scientist what it is.'),
S('s22','sun','10:30','12:30','mus','walk','all','Guided fossil walk, morning tide','Meet at the Museum. Sturdy shoes, and book ahead.',1),
S('s23','sun','12:30','13:15','jub','show','all','Mary’s story, told outside','A walk through Mary Anning’s life by the sea.'),
S('s24','sun','13:00','14:30','bak','make','deep','Clean a fossil under the microscope','Small group, steady hands. Up a flight of stairs, no lift.',1),
S('s25','sun','10:00','16:30','mal','meet','all','Palaeoart corner','Artists at work all day. Ask them anything.'),
S('s26','sun','15:30','16:30','jub','show','all','Goodbye on the seafront','Prizes for the quiz trail, and thank you to the volunteers.')];
const AREA={lis:{n:'Lister Gardens marquees',p:['A1','A2','A3','A4','A5','A6','B1','B2','B3','B4','B5','B6']},mal:{n:'The Malthouse Gallery',p:['M1','M2','M3','M4']},par:{n:'Marine Parade',p:['P1','P2','P3','P4','P5','P6']}};
const st=(id,name,who,sell,where,pw,ins,s,p)=>({id,name,who,mail:id.toLowerCase()+'@example.org',sell,where,pw,ins,s,p:p||'',msg:'',t:0});
const SEED_T=[
st('FF-104','Spiral & Stone','Tom Harker','Dorset ammonites, cleaned by hand, from two pounds to two hundred.','lis',1,1,'new'),
st('FF-103','The Paper Trilobite','Asha Verma','Folded paper fossils and a table where children can make one.','mal',0,1,'new'),
st('FF-102','Cliff Top Coffee','Joe Manning','Coffee and cake from a small van.','par',1,0,'new'),
st('FF-101','Ichthy Prints','Rhian Powell','Lino prints of sea reptiles.','mal',0,1,'yes','M2'),
st('FF-100','Lyme Lantern Glass','Peter Oduya','Glass ammonites that catch the light.','lis',0,1,'yes','A2'),
st('FF-099','Young Rock Club','Meg Stone','Free badge making and a rock swap.','lis',0,1,'yes','A5'),
st('FF-098','Sea Lily Pottery','Hana Cole','Mugs with crinoids on them.','lis',1,1,'yes','B3'),
st('FF-097','The Bone Table','Will Archer','Replica skulls you may pick up.','par',0,1,'yes','P4')];
const SEED_V=[
{id:'v1',day:'sat',t:'Welcome hut, morning',h:'9:30 to 13:00',need:4,w:['Ella','Ravi','June']},
{id:'v2',day:'sat',t:'Welcome hut, afternoon',h:'12:45 to 17:15',need:4,w:['Mo']},
{id:'v3',day:'sat',t:'Marine Theatre doors',h:'9:45 to 16:30',need:3,w:['Kit','Barbara','Sol']},
{id:'v4',day:'sat',t:'Children’s activities, Pine Hall',h:'10:00 to 15:00',need:4,w:['Dee','Harriet'],dbs:1},
{id:'v5',day:'sun',t:'Welcome hut, morning',h:'9:30 to 13:00',need:4,w:['Ella','June','Femi','Kit']},
{id:'v6',day:'sun',t:'Marine Theatre doors',h:'9:45 to 14:30',need:3,w:['Barbara']},
{id:'v7',day:'sun',t:'Children’s activities, Pine Hall',h:'10:00 to 15:30',need:4,w:['Harriet','Dee','Ravi'],dbs:1},
{id:'v8',day:'sun',t:'Packing down',h:'16:30 to 19:00',need:8,w:['Mo','Sol','Femi']}];
const FOS=[
{k:'amm',n:'Ammonite',shape:['spiral'],feel:['ribs'],size:['coin','hand'],x:'A sea animal with a coiled shell, a distant cousin of squid. It lived in one chamber and used the others to float.',tip:'Look for the ribs. A smooth spiral is often just a modern sea snail.'},
{k:'bel',n:'Belemnite',shape:['bullet'],feel:['smooth'],size:['coin','hand'],x:'The hard inner part of an animal like a squid. People once thought they were made by lightning.',tip:'A real one is heavy and shows rings inside if it is broken.'},
{k:'cri',n:'Sea lily',shape:['star'],feel:['ribs','smooth'],size:['tiny','coin'],x:'A piece of the stalk of a crinoid, an animal related to starfish that stood on the sea floor like a flower.',tip:'They are tiny. Sit down and look closely at the finest shingle.'},
{k:'gry',n:'Devil’s toenail',shape:['curl'],feel:['ribs'],size:['coin','hand'],x:'Gryphaea, a kind of oyster that rested on soft mud. The curled shell explains the name.',tip:'Thick and heavy for its size, with one curled side.'},
{k:'ver',n:'Backbone of a sea reptile',shape:['disc'],feel:['smooth','holes'],size:['coin','hand'],x:'A round, dished bone, often from an ichthyosaur.',tip:'This can matter to science. Note where you found it and show it to the Museum or the Charmouth centre.'},
{k:'peb',n:'Probably a pebble',shape:['round'],feel:['smooth'],size:['tiny','coin','hand'],x:'A stone rounded by the sea. White lines are usually a mineral that filled a crack.',tip:'Everyone finds hundreds of these first. Keep going.'}];
const QZ=[['shape','What shape is it?',[['spiral','A flat spiral'],['bullet','Like a bullet or a pencil end'],['star','A small star'],['curl','Curled over, like a claw'],['disc','A round disc with a dip in it'],['round','Just rounded']]],['feel','What is the surface like?',[['ribs','Ridges or ribs'],['smooth','Smooth'],['holes','Tiny holes, like a sponge']]],['size','How big is it?',[['tiny','Smaller than a fingernail'],['coin','About a coin'],['hand','Fills your hand']]]];
const FAQ=[['Do I need a ticket?','No. Coming in is free, and most of what is on is free too. A few sessions are ticketed, and the programme marks them.'],['Can I bring my dog?','Yes, on a lead. In The Hub, the Museum and the Baptist Church venues, guide dogs only.'],['Is it for children?','It is for all ages. Choose “Children” in the programme to see what is made for them.'],['Can I get around without stairs?','All the venues listed here are accessible except the Bakehouse Studio, which is up a flight of stairs with no lift.'],['Can I buy fossils?','Yes, from several stalls.'],['Will there be food?','Yes, several food and drink stalls come each year.'],['How do I hear about changes?','If you save sessions here, this page shows you when one of them moves.']];
if(typeof module!=='undefined')module.exports={VEN,SEED_S,FOS,AREA,SEED_T};
