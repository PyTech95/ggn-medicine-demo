const CAT={home:'Home and property',util:'Trash and utilities',road:'Streets',parks:'Parks and recreation',gov:'Government and business'};
/* one record per service. body is light markup: "## heading", "- list item", "1. step", blank line = paragraph */
const SV={
trash:{t:'Trash and recycling',url:'trash.html',cat:'util',dept:'Public Works',ic:'trash-2',kw:'trash garbage rubbish recycling recycle pickup picked bin can waste missed collection',
sum:'Republic Services collects trash and recycling in Arnold. Find your next pickup day, including holiday changes.',
facts:[['Collected by','Republic Services'],['Missed pickup','636-947-5959'],['Phone hours','Monday to Friday, 7:30 a.m. to 5 p.m.']],tel:'636-947-5959',
body:`## Holiday schedule
Pickup moves one day later in a week with one of these holidays, from the day of the holiday onward:
- New Year’s Day
- Memorial Day
- Labor Day
- Thanksgiving
- Christmas

## If your pickup was missed
Call Republic Services at 636-947-5959. The company runs the routes and can send a truck back.`,rel:['bills','report','snow']},
snow:{t:'Snow removal',url:'snow.html',cat:'road',dept:'Public Works',ic:'snowflake',img:'snow',alt:'An orange plow truck clears a residential street at dawn',kw:'snow plow plows plowed plowing ice icy salt winter street road shovel sidewalk',
sum:'City crews clear about 85 miles of city streets. State highways are cleared by the Missouri Department of Transportation.',
facts:[['City streets','About 85 miles'],['State roads','Jeffco Blvd, Telegraph Rd (231), Highway 141'],['State road contact','MoDOT']],tel:'636-296-2100',
body:`## How you can help
- Park in your driveway, so plows can clear the street to the curb.
- Keep children and pets away from a working plow.
- Allow extra time. Crews treat the busiest streets before quiet ones.

## Who clears which road
The city clears city streets. The state clears Jeffco Boulevard, Telegraph Road (State Road 231) and Highway 141.`,rel:['report','power','trash']},
shed:{t:'Building permits',url:'permits.html',cat:'home',dept:'Community Development',ic:'hammer',img:'deck',alt:'Tools and building plans on a half-finished backyard deck',kw:'shed permit permits build building garage deck wall construction remodel addition plans zoning',
sum:'Find out whether your project needs a permit, how far it must sit from the property line, and when to apply.',
facts:[['Apply','At least two weeks before work starts'],['Office','Community Development']],tel:'636-282-2378',
body:`## Projects that need a permit
- Sheds larger than 200 square feet
- Retaining walls taller than two feet
- Rebuilding a deck

## Distance from the property line
A shed larger than 120 square feet must stand 15 feet from the rear line and 8 feet from the side lines.

## How to apply
1. Draw a simple site plan that shows the project and the property lines.
2. Apply through the city’s MyGov portal at least two weeks before work starts.
3. Wait for approval, then schedule the inspections listed on your permit.`,rel:['move','work','report']},
move:{t:'Moving to Arnold',url:'moving.html',cat:'home',dept:'Community Development',ic:'house',kw:'move moving new home house rent renting tenant occupancy buy bought sell inspection resident',
sum:'Every household needs an occupancy permit. The permit is free. A home is inspected when it is sold or gets a new tenant.',
facts:[['Occupancy permit','Free'],['Inspection','$50']],tel:'636-282-2378',
body:`## Before you move in
1. The owner schedules the inspection. The fee is $50.
2. Apply for your occupancy permit. It is free.
3. Set up trash, water, gas and electricity.

## Useful next steps
- Register dogs and cats older than six months.
- Check your trash pickup day.`,rel:['bills','trash','pets']},
pets:{t:'Pets and registration',url:'pets.html',cat:'home',dept:'City Hall',ic:'paw-print',kw:'pet pets dog dogs cat cats animal animals puppy kitten rabies register license lost found leash',
sum:'A household may keep up to five animals: no more than three dogs and no more than five cats. Dogs and cats must be registered.',
facts:[['Animals per home','Up to 5'],['Dogs','Up to 3'],['Cats','Up to 5']],tel:'636-296-2100',
body:`## Registering a dog or cat
Dogs and cats older than six months need a current rabies vaccination and a city registration.
1. Ask your veterinarian for the rabies certificate.
2. Bring or send the certificate to City Hall.
3. Attach the tag to the collar.`,rel:['report','park','move']},
bills:{t:'Utility bills',url:'utilities.html',cat:'util',dept:'Finance',ic:'droplets',kw:'bill bills pay water gas stormwater sewer utility utilities spire',
sum:'The city bills stormwater only. Water, gas and electricity come from separate companies, listed here with their phone numbers.',
facts:[['Stormwater','City of Arnold, pay online'],['Water','Two providers, by address'],['Gas','Spire, 800-887-4173']],tel:'636-296-2100',
body:`## Who to call
- Water: Missouri American Water, 866-430-0820
- Water: Water District 1, 636-296-0659
- Gas: Spire, 800-887-4173
- Electricity: Ameren, 800-552-7583

## Stormwater
Stormwater is billed by the city. You can pay online at any time.`,rel:['power','trash','move']},
power:{t:'Power outages',url:'power.html',cat:'util',dept:'Public Works',ic:'zap',kw:'power outage electric electricity lights dark blackout ameren wire wires storm',
sum:'Ameren runs the electric grid in Arnold. Report an outage to Ameren, and stay away from any wire on the ground.',
facts:[['Report an outage','Ameren, 800-552-7583'],['In danger','Call 911']],tel:'800-552-7583',
body:`## During an outage
- Treat every fallen wire as live. Stay away and call 911 if somebody is in danger.
- Report the outage, even if a neighbor already has.
- Treat a dark traffic signal as a four-way stop.`,rel:['bills','snow','report']},
report:{t:'Report a problem',url:'report.html',cat:'road',dept:'Community Development',ic:'megaphone',kw:'report problem complaint complain neighbor weeds grass junk violation pothole broken light noise abandoned graffiti',
sum:'Tell us about a pothole, a dark street light, tall weeds or another problem. You get a tracking number right away.',
facts:[['By phone','636-296-0596']],tel:'636-296-0596',
body:`## What happens next
1. Your report goes straight to the right department.
2. An inspector or a crew looks at the place.
3. You can follow every step with your tracking number.`,rel:['snow','shed','trash']},
park:{t:'Reserve a pavilion',url:'pavilions.html',cat:'parks',dept:'Parks and Recreation',ic:'trees',img:'park',alt:'A timber picnic pavilion beside a small lake',kw:'pavilion park picnic party birthday reserve reservation rent rental book booking shelter reunion',
sum:'Reserve a pavilion in one of three city parks, up to 364 days ahead. Check your date and see when the deposit is due back.',
facts:[['Reserve','Up to 364 days ahead'],['Deposit','$150, refundable']],tel:'636-282-6680',
body:`## Parks with pavilions
- Arnold City Park
- Ferd B. Lang Park
- Strawberry Creek Nature Area

## Deposit
The deposit is $150. Cancel at least 30 business days before your date to get a refund.`,rel:['rec','pets','report']},
rec:{t:'Recreation Center',url:'recreation.html',cat:'parks',dept:'Parks and Recreation',ic:'waves',img:'pool',alt:'Morning light falls through tall windows onto an indoor lap pool',kw:'rec center recreation gym pool swim swimming fitness workout basketball track court membership exercise hours',
sum:'Pool, weight room and gym courts at 1695 Missouri State Road. Open every day of the week.',
facts:[['Address','1695 Missouri State Road'],['Rentals','636-282-6680']],tel:'636-282-2380',
body:`## Outdoor pool
The outdoor pool is open from the end of May through August. Members swim from 11 a.m. to 7 p.m., and everyone else from 11:30 a.m. to 7 p.m.`,rel:['park','report','trash']},
hall:{t:'City Council meetings',url:'government.html',cat:'gov',dept:'City Clerk',ic:'landmark',img:'council',alt:'An empty council chamber with a curved wooden dais',kw:'council meeting mayor agenda minutes vote speak alderman ward government hall clerk board commission records',
sum:'The City Council meets on the first and third Thursday of each month at 7 p.m. in City Hall. Meetings are open to the public.',
facts:[['Place','City Hall, 2101 Jeffco Blvd'],['Time','7 p.m.'],['Watch','Live on YouTube']],tel:'636-296-2100',
body:`## Speaking at a meeting
Public comment is at the start of every meeting. Come a few minutes early and sign in with the City Clerk.

## Who serves on the council
The mayor is elected by the whole city. Each of the four wards elects two council members.`,rel:['report','work','ticket']},
ticket:{t:'Pay a traffic ticket',url:'tickets.html',cat:'gov',dept:'Municipal Court',ic:'gavel',kw:'ticket traffic speeding fine court citation parking judge',
sum:'Pay a traffic ticket online, or contact the Municipal Court if you want to see a judge.',
facts:[['Office','Municipal Court'],['Address','2101 Jeffco Blvd']],tel:'636-296-2100',
body:`## Before you pay
1. Keep the ticket at hand. You need the number on it.
2. Paying the ticket closes the case.
3. If you want to see a judge, do not pay online. Contact the court before the date on the ticket.`,rel:['hall','work','report']},
work:{t:'Business licenses',url:'business.html',cat:'gov',dept:'City Clerk',ic:'briefcase',kw:'business license licence contractor company shop open opening start work electrician plumber insurance',
sum:'Contractors need a city business license before they work in Arnold. Electricians and plumbers also need a specialty license.',
facts:[['Office','City Clerk'],['Specialty bond','$5,000']],tel:'636-296-2100',
body:`## What to bring
- Proof of insurance
- Electricians and plumbers: a specialty license application and a $5,000 bond

## How to apply
1. Apply with the City Clerk at City Hall.
2. Pay the license fee.
3. Keep the license with you on the job.`,rel:['shed','ticket','hall']}};
const AK=Object.keys(SV),A=Object.fromEntries(AK.map(k=>[k,[SV[k].t,SV[k].dept,SV[k].kw+' '+SV[k].t.toLowerCase(),SV[k].sum]])),TOP=['trash','snow','shed','park','rec','report','hall','bills'];
const DEPTS=[['City Administrator','636-296-2100'],['City Clerk','636-296-2100'],['Community Development','636-282-2378'],['Finance','636-296-2100'],['Municipal Court','636-296-2100'],['Parks and Recreation','636-282-2380'],['Police','636-296-2100'],['Public Works','636-296-2100']],BOARDS=['Aging and Disabilities','Beautification','Board of Adjustment','Board of Appeals','Community Foundation','Historic Preservation','Parks and Recreation','Personnel','Planning','Police Personnel','Tourism','Veterans'];
