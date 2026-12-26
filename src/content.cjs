/* All content of the concept. Text pairs are [English, Hindi]. Facts were read on wadhwaniai.org in December 2026. */
const W='https://www.wadhwaniai.org/',P={h:W+'impact/healthcare/',e:W+'impact/education/',a:W+'impact/agriculture/',o:W};
const f=(id,v,en,hi,d,src,o={})=>({id,v,n:[en,hi],d,src,...o});
const FIGS=[
f('people',227e6,'people reached','लोगों तक पहुँच','2026-09-30',P.o,{p:1,old:[190e6,'2026-01-31']}),
f('students',12.5e6,'students assessed in reading','छात्रों की पढ़ने की जाँच','2026-09-30',P.o,{old:[7.9e6,'2026-01-31']}),
f('schools',1e5,'schools covered by the reading tool','स्कूलों में पढ़ने की जाँच','2026-09-30',P.o),
f('tele',319e6,'teleconsultations supported in e‑health','ई-स्वास्थ्य में टेली-परामर्श','2026-09-30',P.o,{p:1}),
f('solutions',10,'solutions','समाधान','2026-09-30',P.o),
f('eyes',18e3,'people screened for diabetic eye disease','लोगों की डायबिटीज़ से जुड़ी आँखों की जाँच','2026-09-30',P.o),
f('referred',7e3,'people referred to an eye doctor','लोग आँखों के डॉक्टर के पास भेजे गए','2026-09-30',P.o),
f('vaani',28e3,'questions put to AgriVaani','एग्रीवाणी से पूछे गए सवाल','2026-09-30',P.o),
f('health',178e6,'people reached through healthcare','स्वास्थ्य सेवाओं के ज़रिए लोगों तक पहुँच','2026-01-31',P.h,{p:1}),
f('farmers',1e6,'farmers reached','किसानों तक पहुँच','2026-01-31',P.a,{p:1}),
f('kisan',5e6,'grievances solved through Kisan e-Mitra','किसान ई-मित्र से सुलझी शिकायतें','',P.a,{p:1}),
f('saathi',279e3,'questions answered through Krishi Saathi','कृषि साथी से मिले जवाब','',P.a,{p:1})];
const WHO={teacher:['a teacher','शिक्षक की'],learner:['a student','छात्र की'],health:['a health worker','स्वास्थ्य कार्यकर्ता की'],doctor:['a doctor or a lab','डॉक्टर या लैब की'],farmer:['a farmer','किसान की'],dept:['a government department','सरकारी विभाग की']};
const SEC={h:['Healthcare','स्वास्थ्य'],e:['Education','शिक्षा'],a:['Agriculture','खेती']};
const s=(id,k,w,t,th,l,lh,fg=[])=>({id,k,w,t:[t,th],s:[l,lh],fg});
const SOL=[
s('oral-reading-fluency','e','teacher','Oral Reading Fluency','मौखिक पठन प्रवाह','Listens to a child reading aloud, and shows the teacher the speed, the accuracy and the words to practise.','बच्चे को ज़ोर से पढ़ते हुए सुनता है, और शिक्षक को गति, शुद्धता और अभ्यास वाले शब्द दिखाता है।',['students','schools']),
s('madhunetrai','h','doctor','MadhuNetrAI','मधुनेत्र एआई','Looks at a photograph of the retina and finds people with diabetes who need to see an eye doctor soon.','आँख के पर्दे की तस्वीर देखकर डायबिटीज़ के उन मरीज़ों को पहचानता है जिन्हें जल्द आँखों के डॉक्टर को दिखाना चाहिए।',['eyes','referred']),
s('agrivaani','a','farmer','AgriVaani','एग्रीवाणी','Answers the everyday questions of farmers and of the extension workers who visit them.','किसानों और उनके पास जाने वाले कृषि कार्यकर्ताओं के रोज़ के सवालों के जवाब देता है।',['vaani']),
s('cough-against-tb','h','health','Cough Against TB','कफ़ अगेंस्ट टीबी','Records a cough on a phone, without internet, and flags people who should be tested for TB.','फ़ोन पर खाँसी रिकॉर्ड करता है, बिना इंटरनेट के, और बताता है कि किसे टीबी की जाँच करानी चाहिए।'),
s('shishu-maapan','h','health','Shishu Maapan','शिशु मापन','Helps a health worker measure a newborn with a smartphone, so that low weight is noticed early.','स्मार्टफ़ोन से नवजात शिशु को मापने में मदद करता है, ताकि कम वज़न का पता जल्दी चले।'),
s('healthvaani','h','health','HealthVaani','हेल्थवाणी','Gives frontline workers guidance for their own role, in Hindi, English and a mix of both.','स्वास्थ्य कार्यकर्ताओं को उनके काम के हिसाब से हिंदी, अंग्रेज़ी और हिंग्लिश में सलाह देता है।'),
s('pregnancy-risk','h','health','Pregnancy Risk and Outcome Stratification','गर्भावस्था जोखिम पहचान','Shows which women are likely to miss a check-up, so that the nurse can visit them first.','बताता है कि किन महिलाओं की जाँच छूट सकती है, ताकि नर्स पहले उनके पास जाए।'),
s('tb-outcomes','h','health','Prediction of Adverse TB Outcomes','टीबी इलाज में जोखिम की पहचान','Finds the patients most at risk on the day their TB treatment starts.','टीबी का इलाज शुरू होते ही सबसे ज़्यादा जोखिम वाले मरीज़ों को पहचानता है।'),
s('line-probe-assay','h','doctor','Line Probe Assay Automation','लाइन प्रोब एसे ऑटोमेशन','Reads laboratory strips faster, so that drug-resistant TB is found sooner.','लैब की पट्टियाँ तेज़ी से पढ़ता है, ताकि दवा-प्रतिरोधी टीबी का पता जल्दी चले।'),
s('vulnerability-mapping','h','dept','Vulnerability Mapping','टीबी जोखिम मानचित्र','Points screening teams to the areas where TB is most likely.','जाँच टीमों को उन इलाक़ों की ओर भेजता है जहाँ टीबी की संभावना सबसे ज़्यादा है।'),
s('clinical-decision-support','h','doctor','Clinical Decision Support System','चिकित्सा निर्णय सहायता','Organises what a patient tells a doctor on eSanjeevani, and suggests possible diagnoses.','ई-संजीवनी पर मरीज़ की बताई बातों को व्यवस्थित करता है और संभावित रोग सुझाता है।',['tele']),
s('media-disease-surveillance','h','dept','Media Disease Surveillance','मीडिया रोग निगरानी','Reads the news in Indian languages and English, and warns of a possible outbreak.','भारतीय भाषाओं और अंग्रेज़ी की ख़बरें पढ़कर संभावित महामारी की चेतावनी देता है।'),
s('spoken-english','e','learner','Spoken English Assessment and Practice','बोलचाल की अंग्रेज़ी का अभ्यास','Listens to a student speak English on Swayam and gives feedback at once.','स्वयं पोर्टल पर छात्र की अंग्रेज़ी सुनकर तुरंत सुझाव देता है।'),
s('learn','e','learner','LEARN','लर्न','Suggests courses on Swayam, and divides long lectures into short chapters.','स्वयं पोर्टल पर कोर्स सुझाता है और लंबे व्याख्यान को छोटे अध्यायों में बाँटता है।'),
s('crop-ace','a','farmer','Crop Ace','क्रॉप एस','Names a pest or disease from a photograph of the crop: cotton, maize, chilli or rice.','फ़सल की तस्वीर से कीट या रोग पहचानता है: कपास, मक्का, मिर्च या धान।'),
s('kisan-e-mitra','a','farmer','Kisan e-Mitra','किसान ई-मित्र','Answers questions about PM-Kisan in several languages, and helps settle complaints.','पीएम-किसान से जुड़े सवालों के कई भाषाओं में जवाब देता है और शिकायतें सुलझाने में मदद करता है।',['kisan']),
s('krishi-saathi','a','farmer','Krishi Saathi','कृषि साथी','Gives call centre advisers the weather, the market price and crop advice while the farmer is on the line.','किसान के फ़ोन पर रहते हुए सलाहकार को मौसम, बाज़ार भाव और फ़सल की सलाह देता है।',['saathi']),
s('soybean-grain-analyzer','a','farmer','Soybean Grain Analyzer','सोयाबीन दाना विश्लेषक','Checks the quality of soybean from a photograph, for a fairer price.','तस्वीर से सोयाबीन की गुणवत्ता जाँचता है, ताकि सही दाम मिले।'),
s('agriai-collect','a','farmer','AgriAI Collect','एग्रीएआई कलेक्ट','Turns what a farmer says into an organised farm record.','किसान की बोली हुई बात को खेत के व्यवस्थित रिकॉर्ड में बदलता है।'),
s('pest-surveillance','a','dept','National Pest Surveillance System','राष्ट्रीय कीट निगरानी प्रणाली','Identifies and counts crop pests from photographs, for dozens of crops.','तस्वीरों से दर्जनों फ़सलों के कीट पहचानता और गिनता है।'),
s('krishi-24-7','a','dept','Krishi 24/7','कृषि 24/7','Follows farming news in regional languages and picks out pests, weather and prices.','क्षेत्रीय भाषाओं की कृषि ख़बरों में से कीट, मौसम और भाव की जानकारी चुनता है।')];
const ST=[
{t:'Hope, health and human touch',w:'Manimajra, Chandigarh',s:'Saleha is 68. Health workers noticed early that she might need more support during her TB treatment, and stayed close until she recovered.',k:'h'},
{t:'Strength in every breath',w:'Dimapur, Nagaland',s:'Lum’s TB was found early through the sound of a cough. She is well again, and now asks others to get tested.',k:'h'},
{t:'When data learns to care',w:'Civil Dispensary, Chandigarh',s:'Rabina visits people with TB. Now she knows each morning whom to see first.',k:'h'},
{t:'From the ground up',w:'A village in Gujarat',s:'A farmer missed the day for sowing after trusting an app over his father. Good tools listen to both.',k:'a'}];
const n=(id,d,k,t,src,b='')=>({id,d,k,t,src,s:'',b,st:'live'});
const NEWS=[n('n1','2026-10-08','In the news','Union Minister launches the World Development Report 2026 in New Delhi','PIB'),n('n2','2026-10-02','In the news','AI-based newborn assessment tool introduced in Arunachal’s East Siang','NorthEast News'),n('n3','2026-09-28','In the news','AI-powered agriculture solutions shown to the Government of Rajasthan','AgroSpectrum India'),n('n4','2026-02-23','In the news','Top 15 AI startups powering India’s self-reliance mission','Outlook'),n('n5','2026-02-16','In the news','Is AI really the great equaliser in society?','Channel News Asia'),n('n6','2026-02-10','In the news','Andhra Pradesh signs an agreement to improve crop management','Venu Lanka'),n('b1','','Blog','Evaluating verbatim ASR for oral reading fluency assessment','Wadhwani AI'),n('b2','','Blog','A father who couldn’t read is making sure his daughters can','Wadhwani AI'),n('b3','','Blog','What designing an AI English coach taught us about shame','Wadhwani AI'),n('b4','','Blog','What paper prototypes taught us about our users','Wadhwani AI'),n('b5','','Blog','Finding the TB cases we miss','Wadhwani AI'),n('r1','','Report','Annual Report 2025','Wadhwani AI'),n('r2','','Report','Education report, with The Bridgespan Group and Google.org','Wadhwani AI')];
const J=`P|Program Manager|Delhi
F|Pedagogy Expert|Delhi
P|Program Manager, Deployment|Delhi
F|Pedagogy and Language Consultant, Gujarati|Delhi
F|Language Consultant, Hindi|Delhi
F|Language Consultant, English|Delhi
F|Pedagogy and Language Consultant, Telugu|Delhi
F|Pedagogy and Language Consultant, English|Delhi
F|Pedagogy and Language Expert|Delhi
F|PI Engineering and Dashboards Trainee|Delhi
P|Senior Program Officer, Deployment|Dehradun
P|Security Engineer I|Delhi
P|Software Development Engineer III|Delhi
F|Engineering Trainee|Delhi
P|QA Engineer I|Delhi
P|Cloud Function Lead|Delhi
P|Software Development Engineer I|Delhi
P|Software Development Engineer I, second post|Delhi
P|Talent Acquisition Associate|Delhi
P|Machine Learning Scientist|Remote
P|Machine Learning Analyst|Delhi
P|MEL Lead, e-health|Delhi
P|MEL Officer, Education|Delhi
F|Data Expert, Medical and Public Health|Delhi
P|Data Analyst|Delhi
F|MEL Trainee|Delhi
P|Director, Partnerships and Fundraising|Delhi
F|Tech Policy Associate|Delhi
I|UX/UI Intern|Delhi`.split('\n').map(x=>{const[k,t,w]=x.split('|');return{k:{P:'Permanent',F:'Fixed term',I:'Internship'}[k],t,w}});
const tr=(e,h)=>({e,h});
const PAGES=[
{id:'index',t:'Home',st:'live',d:'Wadhwani AI builds AI tools for health workers, teachers and farmers in India.',b:[
 {k:'read',h:'When a child reads aloud, someone should be listening.',b:'We build AI tools that help teachers, health workers and farmers in India do work that is hard to do alone.',a:'read',l:'See the reading tool',u:'s-oral-reading-fluency.html'},
 {k:'finder',h:'Find the right tool'},
 {k:'sectors',h:'Made for the people who do the work',items:[{t:'In the clinic and at the door',s:'Early signs of TB, a newborn’s weight, an eye that needs a doctor. {health} people reached.',a:'cough',u:'solutions.html?k=h'},{t:'In the classroom',s:'{students} students assessed in reading, so that teachers know who needs help.',a:'read',u:'solutions.html?k=e'},{t:'In the field',s:'A pest named from a photograph, a question answered in the farmer’s language.',a:'field',u:'solutions.html?k=a'}]},
 {k:'figs',h:'Every number has a date',b:'We count again as the work grows, and keep the earlier count.',c:'people,tele,students,schools'},
 {k:'stories',h:'Stories of change'},
 {k:'news',h:'News',n:'3'},
 {k:'cta',h:'Bring a tool to your state, school or clinic',b:'Tell us who you work with. We will write back.',l:'Work with us',u:'partner.html'}],
 hi:{'0.h':tr('','जब बच्चा ज़ोर से पढ़े, तो कोई सुनने वाला होना चाहिए।'),'0.b':tr('','हम ऐसे एआई टूल बनाते हैं जो भारत के शिक्षकों, स्वास्थ्य कार्यकर्ताओं और किसानों का मुश्किल काम आसान करते हैं।'),'0.l':tr('','पढ़ने वाला टूल देखें'),'1.h':tr('','सही टूल ढूँढें'),'2.h':tr('','काम करने वालों के लिए बने'),'2.items.0.t':tr('','अस्पताल में और घर-घर'),'2.items.0.s':tr('','टीबी के शुरुआती लक्षण, नवजात का वज़न, आँख जिसे डॉक्टर चाहिए। {health} लोगों तक पहुँच।'),'2.items.1.t':tr('','कक्षा में'),'2.items.1.s':tr('','{students} छात्रों की पढ़ने की जाँच, ताकि शिक्षक जानें कि मदद किसे चाहिए।'),'2.items.2.t':tr('','खेत में'),'2.items.2.s':tr('','तस्वीर से कीट की पहचान, और किसान की भाषा में जवाब।'),'3.h':tr('','हर संख्या के साथ तारीख़'),'3.b':tr('','काम बढ़ने पर हम फिर गिनते हैं, और पिछली गिनती भी रखते हैं।'),'4.h':tr('','बदलाव की कहानियाँ'),'5.h':tr('','समाचार'),'6.l':tr('','साथ काम करें'),'6.h':tr('','अपने राज्य, स्कूल या अस्पताल में यह टूल लाएँ'),'6.b':tr('','बताइए कि आप किनके साथ काम करते हैं। हम जवाब देंगे।')}},
{id:'about',t:'About us',st:'live',menu:'1',d:'A program of the AI Unit of Lords Education and Health Society.',b:[
 {k:'hero',h:'AI for people who are often served last',b:'Wadhwani AI is a program of the AI Unit of Lords Education and Health Society. Its founders are Dr. Romesh Wadhwani and Sunil Wadhwani.',a:'field'},
 {k:'steps',h:'How we got here',items:[{t:'2018',s:'The program is inaugurated by the Prime Minister of India.'},{t:'2022',s:'More than 20 solutions work with seven government departments.'},{t:'2024',s:'More than ten million people reached.'},{t:'Today',s:'{people} people reached.'}]},
 {k:'text',h:'What we believe',b:'We serve, we care, we learn, and we communicate. A tool is useful only when the person holding it trusts it.'},
 {k:'cta',h:'Join the team',b:'We hire engineers, language experts and program managers.',l:'See open roles',u:'careers.html'}],hi:{}}];
PAGES[0].b.forEach((b,i)=>{const H=PAGES[0].hi;for(const p in H)if(+p.split('.')[0]===i){H[p].e=p.split('.').slice(1).reduce((o,k)=>o[k],b)}});
const ALT={read:'A girl in school uniform reads aloud while her teacher listens.',cough:'A health worker records an older man’s cough on a phone outside his home.',field:'A farmer photographs a damaged soybean leaf with a phone, beside an agriculture officer.'};
const READ=[{w:'Meena keeps a small red kite under her bed. On windy days she climbs to the roof and lets it fly. The kite pulls hard, but Meena never lets go of the string.'.split(' '),x:[13,32]},{w:'मीना अपनी खाट के नीचे एक छोटी लाल पतंग रखती है। जब हवा चलती है तो वह छत पर जाकर उसे उड़ाती है। पतंग ज़ोर से खींचती है, पर मीना डोर नहीं छोड़ती।'.split(' '),x:[21,26]}];
module.exports={W,FIGS,WHO,SEC,SOL,ST,NEWS,JOBS:J,PAGES,ALT,READ,HI:['index','solutions','figures','partner']};
