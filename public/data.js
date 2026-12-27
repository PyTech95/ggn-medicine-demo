/* Public facts from france-paralympique.fr, read on 27 December 2026. What is made up says ex:1. */
const SITE='https://france-paralympique.fr/';
const FAM={M:'Handicap moteur',V:'Handicap visuel',A:'Handicap auditif',I:'Handicap intellectuel ou psychique'};
/* id | name | words | handicaps | federation | Games: E summer, H winter */
const SPORTS=`activites-gymniques|Activités gymniques|Expression, technique, équilibre|I|Sport adapté|
basket-fauteuil|Basket fauteuil|Communication, tactique, habileté|M|Handisport|E
blind-baseball|Blind baseball|Cohésion, stratégie, précision|V|Baseball et softball|
boccia|Boccia|Précision, tactique, maîtrise|M|Handisport|E
bowling|Bowling sourds|Habileté, précision, coordination|AM|Handisport|
cecifoot|Cécifoot|Solidarité, engagement, technique|V|Handisport|E
curling-fauteuil|Curling fauteuil|Concentration, précision, contrôle|M|Handisport|H
escrime-fauteuil|Escrime fauteuil|Réflexes, technique, habileté|M|Escrime|E
foot-fauteuil-electrique|Foot fauteuil électrique|Communication, tactique, esprit|M|Handisport|
futsal|Futsal|Communication, tactique, esprit|VAM|Handisport|
goalball|Goalball|Explosivité, maîtrise, agilité|V|Handisport|E
hand-fauteuil|Hand fauteuil|Coordination, coopération, communication|M|Handball|
handball-sourds|Handball sourds|Coopération, stratégie, coordination|AM|Handisport|
handifly|Handifly|Sensation, concentration, précision|MA|Parachutisme|
hockey-fauteuil|Hockey fauteuil|Coordination, communication, stratégie|MI|Handisport|
lutte-adaptee|Lutte adaptée|Intensité, technique, combat|I|Sport adapté|
padel-fauteuil|Padel fauteuil|Tactique, technique, maîtrise|M|Tennis|
para-athletisme|Para athlétisme|Force, vitesse, endurance|VMI|Handisport et Sport adapté|E
para-aviron|Para aviron|Intensité, endurance, technique|MV|Aviron|E
para-badminton|Para badminton|Agilité, précision, réflexes|M|Badminton|E
para-biathlon|Para biathlon|Technique, endurance, précision|MV|Handisport|H
para-canoe|Para canoë|Sprint, explosivité, technique|M|Canoë-kayak|E
para-cyclisme|Para cyclisme|Explosivité, endurance, tactique|MV|Cyclisme et Handisport|E
para-developpe-couche|Para développé couché|Force, contrôle, intensité|M|Force|E
para-equitation|Para équitation|Maîtrise, équilibre, créativité|VM|Équitation|E
para-escalade|Para escalade|Force, vitesse, souplesse|VAM|Montagne et escalade|E
para-hockey-sur-glace|Para hockey sur glace|Combat, vitesse, agilité|M|Hockey sur glace|H
para-judo|Para judo|Intensité, technique, combat|V|Judo|E
para-karate|Para karaté|Intensité, technique, combat|MVAI|Karaté|
para-natation|Para natation|Technique, endurance, force|VMI|Natation|E
para-ski-alpin|Para ski alpin|Engagement, technique, anticipation|MV|Handisport|H
para-ski-de-fond|Para ski de fond|Technique, endurance, concentration|MV|Handisport|H
para-snowboard|Para snowboard|Engagement, technique, équilibre|M|Handisport|H
para-surf|Para surf|Équilibre, concentration, coordination|MIVA|Surf|
para-taekwondo|Para taekwondo|Réflexe, combat, technique|M|Taekwondo|E
para-tennis-de-table|Para tennis de table|Habileté, réflexe, contrôle|MI|Tennis de table|E
para-tir-a-larc|Para tir à l’arc|Concentration, précision, régularité|MV|Tir à l’arc|E
para-tir-sportif-2|Para tir|Stabilité, précision, contrôle|MV|Tir|E
para-triathlon|Para triathlon|Endurance, intensité, engagement|MV|Triathlon|E
para-voile|Para voile|Équilibre, concentration, coordination|MAVI|Voile|
paragolf|Paragolf|Coordination, concentration, précision|VMI|Golf|
petanque|Pétanque|Tactique, précision, concentration|MVAI|Handisport et Sport adapté|
plongee-subaquatique|Plongée subaquatique|Concentration, autonomie|MVA|Handisport|
randonnee|Randonnée|Orientation, autonomie, connaissance|MIVA|Handisport|
roller|Roller|Équilibre, liberté, glisse|MIVA|Roller et skateboard|
rugby-fauteuil|Rugby fauteuil|Tactique, communication, combat|M|Handisport|E
rugby-fauteuil-a-xiii|Rugby fauteuil à XIII|Tactique, communication, combat|M|Rugby à XIII|
skateboard|Skateboard|Équilibre, liberté, glisse|MIVA|Roller et skateboard|
sport-boules|Sport boules|Tactique, précision, concentration|MVA|Sport boules|
squash|Squash|Communication, tactique, habileté|MAI|Squash|
tennis-fauteuil|Tennis fauteuil|Technique, tactique, maîtrise|M|Tennis|E
tir-a-la-sarbacane|Tir à la sarbacane|Concentration, tactique, précision|MVAI|Handisport|
volley-assis|Volley assis|Réflexes, communication, tactique|M|Volley|E
volley-sourd|Volley sourd|Réflexe, tactique, communication|A|Volley|`.split('\n').map(l=>{const[id,n,w,h,f,j]=l.split('|');return{id,n,w,h,f,j}});
/* id | name | référents | column | row on the small map */
const REG=`hauts-de-france|Hauts-de-France|Jérémy Houbeaut|3|1
normandie|Normandie|Alexane Denis|2|2
ile-de-france|Île-de-France|Thomas Urban|3|2
grand-est|Grand Est|Paul Caillet|4|2
bretagne|Bretagne|Antoine Laudrin|1|3
pays-de-la-loire|Pays de la Loire|Anthony Guidoux|2|3
centre-val-de-loire|Centre-Val de Loire|Emmanuelle Olier|3|3
bourgogne-franche-comte|Bourgogne-Franche-Comté|Élise Bouraghda|4|3
nouvelle-aquitaine|Nouvelle-Aquitaine|Stéphanie Renaud et Maxime Neny-Delobbe|2|4
auvergne-rhone-alpes|Auvergne-Rhône-Alpes|Benoit Chanal et Juliette Givernaud-Girau|4|4
occitanie|Occitanie|Apolline Vedrenne|3|5
provence-alpes-cote-dazur|Provence-Alpes-Côte d’Azur|Joffrey Chiron|4|5`.split('\n').map(l=>{const[id,n,r,c,o]=l.split('|');return{id,n,r,c,o}});
const L=(t,u)=>({k:'a',x:t,u:/^http|html/.test(u)?u:SITE+u}),P=x=>({k:'p',x}),H=x=>({k:'h2',x}),I=(s,a,c)=>({k:'img',s,a,c});
const TTP='https://trouvetonparasport.france-paralympique.fr/',FIN='https://financements.france-paralympique.fr/',CI='https://club-inclusif.fr/',EVT='https://evenement-accessible.france-paralympique.fr/',AUTO='https://autodiagnostic-esms.france-paralympique.fr/';
/* the four big entries; f is the easy-to-read draft */
const PAGES=[
{id:'qui',e:1,t:'Qui nous sommes',s:'Une association, 57 fédérations membres, 12 régions.',im:'course',al:'Une femme avec une lame de course sprinte sur une piste d’athlétisme au petit matin.',x:'comité histoire équipe gouvernance membres fédérations statuts documents officiels présidente association bureau contact adresse',b:[
P('Le Comité Paralympique et Sportif Français réunit les fédérations qui proposent du sport aux personnes en situation de handicap. Il conduit l’équipe de France aux Jeux Paralympiques et aux Deaflympics.'),
H('Deux missions'),P('Faire briller l’équipe de France dans les grandes compétitions. Et permettre à chaque personne en situation de handicap de pratiquer le sport de son choix, près de chez elle.'),
H('Une présence dans chaque région'),P('Depuis fin 2020, chaque région a au moins un référent paralympique. C’est votre interlocuteur pour toute question.'),L('Trouver le référent de votre région','regions.html'),
H('Gouvernance et documents'),P('Statuts, règlement intérieur, charte d’éthique, rapports d’activité et comptes rendus d’assemblée générale sont publics.'),L('Voir les documents officiels','documents/'),L('Découvrir l’équipe','equipe/'),L('Voir les fédérations membres','les-membres/')],
f:['Le CPSF est une association.','Le CPSF aide les personnes handicapées à faire du sport.','57 fédérations de sport travaillent avec le CPSF.','Il y a une personne du CPSF dans chaque région.','Cette personne répond à vos questions.']},
{id:'fait',e:1,t:'Ce que nous faisons',s:'Des clubs qui accueillent, une équipe de France qui se prépare.',im:'basket',al:'Cinq personnes jouent au basket fauteuil dans un gymnase municipal.',x:'missions programmes club inclusif esms sport adapté développement haut niveau la relève semaine olympique journée paralympique équipe de france jeux',b:[
P('Nos programmes suivent une même idée : le club de votre quartier doit pouvoir vous accueillir.'),
H('Développer la pratique'),P('Club inclusif forme les clubs ordinaires à l’accueil. Depuis 2022, 2 700 clubs ont été sensibilisés. Depuis novembre 2026, les fédérations accompagnent elles-mêmes leurs clubs.'),L('Voir le programme Club inclusif',CI),P('Dans les établissements médico-sociaux, un référent sport aide les personnes à bouger. Nous l’informons et nous l’outillons.'),L('Lire la page Sport en établissement','sport-en-esms/'),
H('Préparer les Jeux'),P('Prochains rendez-vous : les Deaflympics d’hiver en janvier 2027, Los Angeles en 2028 et les Alpes françaises en 2030. La Relève cherche les futurs athlètes.'),L('Découvrir La Relève','https://lareleve.france-paralympique.fr/'),
H('Faire connaître'),P('La Semaine Olympique et Paralympique entre dans les écoles chaque printemps. La Journée Paralympique fait essayer les parasports au grand public.'),L('Voir les prochains rendez-vous','agenda.html')],
f:['Le CPSF fait deux choses.','1. Le CPSF aide les clubs à accueillir les personnes handicapées.','2. Le CPSF prépare l’équipe de France pour les Jeux.','Vous pouvez essayer un sport.','Vous pouvez demander de l’aide dans votre région.']},
{id:'anime',e:1,t:'Ce qui nous anime',s:'L’accès au sport, l’accessibilité, le respect de chacun.',im:'boccia',al:'Un homme en fauteuil roulant lance une balle de boccia, une éducatrice est à côté de lui.',x:'enjeux valeurs accessibilité inclusion violences éthique règlosport santé héritage paris 2024 engagement',b:[
P('48 % des personnes en situation de handicap ne pratiquent pas d’activité physique ou sportive, contre 34 % dans le reste de la population. Ces chiffres du guide des parasports résument notre raison d’agir.'),
H('Un sport accessible'),P('Un événement sportif doit pouvoir être vécu par chacun. Un outil en ligne aide les organisateurs, étape par étape.'),L('Préparer un événement accessible',EVT),
H('Un sport sans violence'),P('Le Règlo’Sport aide à reconnaître une situation saine, gênante ou dangereuse. Il est conçu pour être compris par tous.'),L('Découvrir le Règlo’Sport','reglosport/'),
H('Un site pour tout le monde'),P('Vous êtes bloqué quelque part sur ce site ? Dites-le nous. Vous recevez un numéro et vous suivez la réponse.'),L('Signaler un obstacle','obstacle.html')],
f:['Beaucoup de personnes handicapées ne font pas de sport.','Nous voulons changer cela.','Le sport doit être ouvert à tous.','Le sport doit être sans violence.','Une page ne marche pas pour vous ? Dites-le nous.']}];
/* news: our own short summaries, the full text stays on the present site */
const N=(id,d,g,t,s,u,im,al)=>({id,d,g,t,s,u:SITE+'actualite/'+u+'/',im,al});
const NEWS=[
N('journees','2026-12-17','Territoires','Trois nouvelles Journées du parasport','Près de 300 acteurs du sport, du médico-social et des collectivités se sont réunis à Aix-en-Provence, Saint-Étienne et Toulouse pour faire le point sur la pratique dans leur région.','trois-nouvelles-journees-du-parasport'),
N('classif','2026-12-11','Haut niveau','Les classificateurs des fédérations se réunissent','Le CPSF a rassemblé les personnes qui classent les athlètes selon leur handicap, une étape indispensable pour des compétitions équitables.','cpsf-rencontre-classificateurs-federations'),
N('idf','2026-12-08','Établissements','Le sport dans les établissements franciliens','Une journée d’échanges pour aider les établissements médico-sociaux d’Île-de-France à proposer plus de sport.','une-journee-pour-favoriser-la-pratique-sportive-dans-les-esms-franciliens','boccia','Un homme en fauteuil roulant lance une balle de boccia, une éducatrice est à côté de lui.'),
N('outil','2026-12-02','Accessibilité','Un outil pour des événements accessibles','Le guide publié en septembre devient un outil en ligne : chaque organisateur choisit ses thèmes, construit son plan d’action et suit son avancement.','lancement-dun-outil-interactif-pour-des-evenements-accessibles'),
N('fede','2026-11-25','Clubs','26 fédérations s’engagent pour Club inclusif','Au stade Roland-Garros, 26 fédérations ont signé un acte d’engagement. Elles accompagnent désormais les clubs qui entrent dans le programme.','26-federations-signent-un-acte-dengagement-pour-club-inclusif','basket','Cinq personnes jouent au basket fauteuil dans un gymnase municipal.'),
N('sop','2026-11-18','Jeunesse','La 11e Semaine Olympique et Paralympique est lancée','Elle aura lieu du 30 mars au 3 avril 2027. C’est le premier temps fort du programme Génération 2030.','lancement-de-generation-2030-et-de-la-11e-edition-de-la-semaine-olympique-et-paralympique'),
N('sante','2026-11-09','Santé','Parasport et soignants : premier colloque en Normandie','Des professionnels de santé et des acteurs du sport se sont rencontrés pour mieux orienter les patients vers une pratique.','parasport-et-professionnels-de-sante-un-premier-colloque-en-normandie'),
N('deaf','2026-10-21','Haut niveau','Quatre athlètes aux Deaflympics d’hiver 2027','Quatre athlètes français sont sélectionnés pour les Jeux des athlètes sourds et malentendants, à Innsbruck et Seefeld.','quatre-athletes-selectionnes-pour-les-deaflympics-dhiver-2027')];
/* t theme, r region id or '' for all of France, a access notes */
const EV=[
{id:'deaf',n:'Deaflympics d’hiver 2027',d:'2027-01-15',f:'2027-01-24',l:'Innsbruck et Seefeld, Autriche',t:'Compétition',r:'',s:'Les Jeux des athlètes sourds et malentendants. Près de 1 400 participants sont attendus.',u:SITE+'actualite/j-110-avant-les-deaflympics-dhiver-2027/'},
{id:'debat',n:'Grand débat sur le sport',d:'2027-02-01',l:'Lieu à confirmer',t:'Rencontre',r:'',s:'Le collectif Sport 2027 invite les candidats à l’élection présidentielle à parler de sport.',u:SITE+'actualite/candidats-quetes-vous-prets-a-faire-pour-le-sport/'},
{id:'sop',n:'Semaine Olympique et Paralympique',d:'2027-03-30',f:'2027-04-03',l:'Partout en France',t:'Jeunesse',r:'',s:'Une semaine pour faire du sport et parler du handicap à l’école.',u:SITE+'la-semaine-olympique-et-paralympique/'},
{id:'web1',ex:1,n:'Webinaire : accueillir un premier pratiquant',d:'2027-01-12',h:'18:30',l:'En ligne',t:'Formation',r:'',s:'Une heure pour les bénévoles de club, avec un temps de questions.',a:['Sous-titres en direct','Interprète en langue des signes française','Enregistrement avec transcription']},
{id:'para',ex:1,n:'Essayer les parasports en famille',d:'2027-01-23',h:'14:00',l:'Rennes',t:'Découverte',r:'bretagne',s:'Boccia, basket fauteuil et cécifoot, avec des clubs de la région.',a:['Entrée et vestiaires de plain-pied','Salle calme','Fauteuils de sport prêtés']},
{id:'esms',ex:1,n:'Rencontre des référents sport en établissement',d:'2027-02-04',h:'09:30',l:'Lyon',t:'Rencontre',r:'auvergne-rhone-alpes',s:'Pour partager les activités qui fonctionnent et trouver un club partenaire.',a:['Boucle magnétique','Programme en facile à lire']},
{id:'mairie',ex:1,n:'Atelier pour les communes et les départements',d:'2027-02-18',h:'10:00',l:'Lille',t:'Formation',r:'hauts-de-france',s:'Comment proposer Club inclusif à tous les clubs de son territoire.',a:['Accès sans marche','Places réservées devant l’entrée']},
{id:'ski',ex:1,n:'Journée ski assis pour débuter',d:'2027-02-27',h:'09:00',l:'Vosges',t:'Découverte',r:'grand-est',s:'Matériel et moniteurs sur place. Pour les personnes qui n’ont jamais essayé.',a:['Navette accessible depuis la gare','Toilettes accessibles sur les pistes']}];
const THEMES=['Découverte','Formation','Rencontre','Compétition','Jeunesse'];
const NEED=[['Je n’ai pas compris le texte'],['Je ne peux pas utiliser la page au clavier'],['Mon lecteur d’écran ne lit pas quelque chose'],['Je vois mal le texte ou l’image'],['Une vidéo n’a pas de sous-titres'],['Autre chose']].map(x=>x[0]);
/* "Vous êtes": steps with one thing to do; R is the region step */
const WAY=[
{id:'club',n:'Un club',t:'Accueillir une personne en situation de handicap dans mon club',i:'Vous n’avez pas besoin d’être expert. Quatre étapes suffisent pour commencer.',st:[
{t:'Parlez à quelqu’un près de chez vous',x:'Un référent paralympique connaît les clubs, les aides et les formations de votre région.',R:1},
{t:'Formez votre équipe',x:'Club inclusif sensibilise les dirigeants, les bénévoles et les éducateurs. Votre fédération vous accompagne ensuite.',l:L('Entrer dans Club inclusif',CI)},
{t:'Regardez votre salle et votre accueil',x:'Une fiche aide à vérifier l’accès au bâtiment. Une autre explique comment accueillir selon le handicap.',l:L('Ouvrir les deux fiches','accueillir-un-pratiquant/')},
{t:'Dites que vous êtes prêt',x:'Trouve ton parasport oriente les personnes vers les clubs qui accueillent. Un moteur de recherche liste les aides pour le matériel et l’encadrement.',l:L('Chercher un financement',FIN)}]},
{id:'collectivite',n:'Une collectivité',t:'Développer le parasport dans ma commune ou mon département',i:'En avril 2025, 123 collectivités étaient déjà engagées dans Club inclusif. Voici comment les rejoindre.',st:[
{t:'Faites le point avec votre référent régional',x:'Il connaît les clubs et les établissements de votre territoire, et ce qui manque.',R:1},
{t:'Proposez une formation à tous vos clubs',x:'Vous organisez, le programme Club inclusif forme. Le guide des collectivités explique comment lancer une session.',l:L('Écrire à l’équipe Club inclusif',CI)},
{t:'Construisez votre politique sportive',x:'Le guide des parasports a été écrit avec l’association des élus en charge du sport, pour les élus.',l:L('Lire le guide des parasports','le-guide-des-parasports/')},
{t:'Rendez vos événements accessibles',x:'L’outil en ligne construit votre plan d’action thème par thème.',l:L('Commencer mon plan d’action',EVT)}]},
{id:'esms',n:'Un établissement médico-social',t:'Faire entrer le sport dans mon établissement',i:'Depuis la loi du 2 mars 2022, chaque établissement désigne un référent sport. Ce parcours est pour cette personne.',st:[
{t:'Situez votre établissement',x:'L’autodiagnostic est gratuit. Il propose ensuite des ressources adaptées à votre niveau.',l:L('Faire l’autodiagnostic',AUTO)},
{t:'Rejoignez les autres référents',x:'Le référent paralympique anime le réseau de votre région : rencontres, webinaires, groupes de travail.',R:1},
{t:'Trouvez un club partenaire',x:'ESMS&CLUBS relie un établissement et un club pour au moins 15 séances.',l:L('Découvrir ESMS&CLUBS','esmsclubs/')},
{t:'Choisissez un sport avec les personnes',x:'La liste des parasports peut être triée par handicap. Laissez chacun essayer.',l:L('Parcourir les parasports','sports.html')}]},
{id:'moi',n:'Une personne qui cherche un sport',t:'Trouver un sport qui me plaît',i:'Vous pouvez commencer sans rien savoir du sport, et changer d’avis.',st:[
{t:'Regardez ce qui existe',x:'54 parasports, triés par handicap.',l:L('Parcourir les parasports','sports.html')},
{t:'Répondez à quelques questions',x:'Trouve ton parasport propose des sports selon vos envies et vos capacités.',l:L('Ouvrir Trouve ton parasport',TTP)},
{t:'Demandez un coup de main',x:'Pas de club près de chez vous ? Le référent de votre région peut chercher avec vous.',R:1},
{t:'Venez essayer',x:'Des journées de découverte ont lieu toute l’année.',l:L('Voir les journées de découverte','agenda.html?t=Découverte')}]}];
const TOOLS=[['Trouve ton parasport',TTP,'des sports selon vos envies et vos capacités club près de chez moi'],['Solutions de financement',FIN,'aides subvention matériel encadrement prothèse fauteuil argent'],['Club inclusif',CI,'former club accueil bénévoles collectivité'],['Autodiagnostic en établissement',AUTO,'esms référent sport établissement médico-social'],['Guide pour des événements accessibles',EVT,'organisateur événement plan d’action accessibilité'],['La Relève','https://lareleve.france-paralympique.fr/','détection futurs athlètes haut niveau devenir champion'],['Classification','classification/','classes athlètes handicap compétition catégorie'],['Jeux Paralympiques, éditions passées et à venir','jeux-paralympiques/','histoire palmarès médailles paris tokyo rio los angeles'],['Foire aux questions','faq/','questions réponses licence différence handisport sport adapté'],['Rapports d’activité','documents/','document rapport annuel comptes assemblée générale statuts'],['Emplois','emplois/','travail stage recrutement offre'],['Contact','contacts/','téléphone adresse mail écrire presse']];
/* the team side: made up */
const OB0=[{no:'O-118',at:'2026-12-21',pg:'Agenda',k:2,x:'Quand je choisis une région, rien n’est annoncé. Je ne sais pas si la liste a changé.',who:'Karim',st:'fait',re:'Corrigé le 23 décembre. Le nombre de résultats est maintenant annoncé après chaque choix.'},{no:'O-121',at:'2026-12-26',pg:'Les parasports',k:0,x:'Je ne comprends pas « handicap neurologique évolutif ». C’est quoi ?',who:'Une visiteuse',st:'neuf'}];
const MED=[{id:'m1',s:'course',f:'DSC_0412_def_V2.jpg',mo:8.4,y:2024,p:3},{id:'m2',s:'course',f:'DSC_0412.jpg',mo:8.4,y:2024,p:0,same:'m1'},{id:'m3',s:'basket',f:'basket-gymnase.jpg',mo:5.1,y:2023,p:2},{id:'m4',s:'boccia',f:'IMG_20230911.jpg',mo:6.7,y:2023,p:1},{id:'m5',s:'cecifoot',f:'photo 3 (1).png',mo:12.2,y:2019,p:0},{id:'m6',s:'bureau',f:'reunion_equipe.jpg',mo:3.9,y:2018,p:0}];
const TASKS=[{id:'t1',t:'Trouver le nom du référent paralympique de votre région',u:'index.html'},{id:'t2',t:'Ajouter à votre calendrier la Semaine Olympique et Paralympique',u:'agenda.html'},{id:'t3',t:'Agrandir le texte, puis revenir à la taille normale',u:'index.html'}];
const VUES=[['Trouver un parasport',4120],['Agenda',2310],['Parcours club',1890],['Ce que nous faisons',1240],['Parcours collectivité',760],['Signaler un obstacle',95]],VIDE=[['para plongeon',14],['certificat médical',11],['danse fauteuil',9]];
const DRAFT={id:'brouillon',t:'Journées du parasport : la Normandie vous attend',s:'La région réunit les clubs, les établissements et les collectivités.',b:[P('La Normandie organise sa prochaine Journée du parasport. Les clubs, les établissements médico-sociaux, les collectivités et les services de l’État sont invités à partager leurs projets, leurs questions et les solutions qui fonctionnent déjà près de chez eux.'),{k:'h3',x:'Au programme'},P('Le matin, des témoignages. L’après-midi, des ateliers en petits groupes.'),I('cecifoot','',''),{k:'a',x:'Cliquez ici',u:SITE+'actualites/'}]};
if(typeof module!=='undefined')module.exports={SPORTS,REG,PAGES,NEWS,EV,WAY,DRAFT,TOOLS,FAM};
