"""CPSF proposal in French, no price in it. Run this, then print p.html with pdfn.cjs."""
import re
src=open('/tmp/p15/p.py').read();ns={};exec(src[:src.index("nb=")],ns)
a,G,tb=ns['a'],ns['G'],ns['tb'];U='https://parasport-site-concept.onrender.com';P='/home/user/cp/public/'
CSS=ns['CSS'].replace('Bri','On').replace('/home/user/ff/public/bg.woff2',P+'on.woff2').replace('/home/user/ff/public/art/hero.webp',P+'art/course.webp').replace('200 800','100 900').replace('#10262b','#0d1440').replace('#0b3b45','#101d6b').replace('#f5b83d}.lk','#dfe3fb}.lk').replace('#f5b83d','#dfe3fb').replace('#6d858c','#6d76a3').replace('#c3d3d6','#cdd2e8').replace('font-size:54pt','font-size:41pt').replace('52% 50%','44% 50%')
nb='style="break-before:page;margin-top:0"'
H=f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Refonte du site du CPSF : note de PyTech Digital Private Limited</title><style>{CSS}</style></head><body>
<div class="cv"><div><h1>Un site où personne ne reste à la porte.</h1><p>Refonte du site du Comité Paralympique et Sportif Français</p></div><i></i></div><p class="by">Première note, avec un projet en ligne<br><b>PyTech Digital Private Limited</b>, décembre 2026</p>
<p>Madame, Monsieur,</p>
<p>Votre cahier des charges demande un site plus simple, plus vivant et accessible à tous. Nous avons préféré montrer plutôt que promettre. Le projet ci-dessous fonctionne déjà, sur ordinateur et sur téléphone.</p>
<div class="lk"><div><b>1. Le site public</b>{a(U,U[8:])}<br>Entrées, recherche, parcours, agenda.</div><div class="hi"><b>2. ACCÈS DÉMO : testeur ou équipe</b>{a(U+'/login.html',U[8:]+'/login.html')}<br>Sans mot de passe. Publiez une page.</div></div>
<p>Une {a(U+'/demo.mp4','vidéo de 49 secondes')} le montre du début à la fin.</p>
<h2 {nb}>Ce que nous avons compris</h2>
{tb(('Votre demande','Notre réponse dans le projet'),[
('<b>Quatre grandes entrées</b>','Qui nous sommes, Ce que nous faisons, Ce qui nous anime, Actualités. Elles occupent la première page'),
('<b>Une seule recherche</b>','Pages, parasports, articles, dates, régions et outils dans une liste. Elle comprend « olimpique » et « aveugle »'),
('<b>Un agenda dynamique</b>','Filtres par type, région et mois. Chaque rendez-vous dit ce qui est accessible et s’ajoute au calendrier'),
('<b>Un site facile à tenir à jour</b>','Des blocs à remplir. La page ne part pas tant qu’une image ou un lien exclurait quelqu’un'),
('<b>17 000 médias à trier</b>','Un écran par image : la décrire et la garder, ou la supprimer. Les doubles sont signalés'),
('<b>L’accessibilité vécue</b>','Tailles, contrastes, gris, lecture à voix haute, version facile à lire, et un bouton « Signaler un obstacle » avec une réponse suivie'),
('<b>Des statistiques à exporter</b>','Pages lues et mots cherchés sans réponse, dans un fichier pour Excel')],('30%','70%'))}
<h2>Ce que nous avons observé sur le site actuel</h2>
<p>Lecture du 27 décembre 2026, avec les yeux d’un visiteur.</p>
<ul><li>Sur la page d’accueil, 40 images sur 46 n’ont pas de texte de remplacement. Un lecteur d’écran ne peut donc pas dire ce qu’elles montrent ni, pour un lien, où il mène.</li><li>Le même handicap porte plusieurs noms selon la fiche : « physique » ou « orthopédique », « mental » ou « intellectuel ». Une personne ne peut pas comparer deux sports.</li><li>La page d’accueil commence par un titre de niveau 3, avant le titre principal.</li></ul>
<h2 {nb}>Une arborescence plus courte</h2>
{tb(('Entrée','Ce qu’on y trouve','Ce qui y entre'),[
('<b>Qui nous sommes</b>','Missions, équipe, gouvernance, membres, documents','Présentation, histoire, commissions, documents officiels'),
('<b>Ce que nous faisons</b>','Développer la pratique, préparer les Jeux, faire connaître','Club inclusif, établissements, La Relève, Semaine Olympique et Paralympique, délégations'),
('<b>Ce qui nous anime</b>','Accès au sport, accessibilité, lutte contre les violences','Règlo’Sport, guides, enjeux aujourd’hui dispersés dans les articles'),
('<b>Actualités et agenda</b>','Articles par sujet et région, dates à venir','Plus de 1 200 articles, triés avec vous avant le transfert'),
('<b>Partout</b>','Recherche, votre région, parasports, « Vous êtes »','Vos sites dédiés restent où ils sont. Le site y mène au bon moment')],('22%','38%','40%'))}
<h2>Deux parcours commentés</h2>
<h3>Un club veut accueillir sa première personne en situation de handicap</h3>
<p>Il choisit « Un club » sur la première page. Quatre étapes l’attendent. Il indique sa région et lit le nom de son référent : il a un interlocuteur en moins d’une minute. Ensuite viennent la formation Club inclusif, les deux fiches d’accueil et les aides. Il coche, il revient, il imprime la liste pour son bureau.</p>
<h3>Une mairie veut engager tous ses clubs</h3>
<p>Elle cherche « subvention mairie » ou choisit « Une collectivité ». Le parcours commence par le référent, qui connaît déjà les clubs du territoire. Puis viennent une session Club inclusif, le guide écrit avec les élus, et l’outil pour des événements accessibles. Aujourd’hui, ces ressources se trouvent dans plusieurs menus et sur trois sites.</p>
<div class="g4"><figure><img src="m1.jpg"><figcaption>Les quatre entrées</figcaption></figure><figure><img src="m2.jpg"><figcaption>Le parcours d’un club</figcaption></figure><figure><img src="m3.jpg"><figcaption>La version facile à lire</figcaption></figure><figure><img src="m4.jpg"><figcaption>Le confort de lecture</figcaption></figure></div>
<h2 {nb}>Pour votre équipe</h2>
<figure style="width:84%"><img src="desk.jpg"><figcaption>Trois points bloqueraient des lecteurs. L’écran dit lesquels, et comment les corriger.</figcaption></figure>
<h2>Accessibilité : la méthode</h2>
<ul><li>Les pages du projet ont passé un contrôle automatique WCAG 2.2 AA, sur ordinateur et téléphone, et avec un texte deux fois plus grand. Ce contrôle ne trouve qu’une partie des problèmes.</li><li>Un audit RGAA complet par une personne formée et indépendante, une première fois sur la maquette, une seconde avant l’ouverture. L’objectif est 100 %, et la déclaration dit le taux réel.</li><li>Des essais avec des personnes aveugles, sourdes, à mobilité réduite ou avec un handicap intellectuel, payées pour ce travail, à trois moments.</li><li>Un guide de rédaction d’une page, et des règles que l’outil vérifie lui-même.</li></ul>
<h2 {nb}>Calendrier</h2>
{tb(('Quand','Travail','Ce que vous voyez'),[
('<b>20 janvier au 12 février</b>','Entretiens, audit du contenu et du référencement, choix de ce qui reste','Plan du site validé'),
('<b>15 février au 19 mars</b>','Maquettes, premiers essais avec des personnes concernées','Maquettes corrigées'),
('<b>22 mars au 21 mai</b>','Développement. Tri des médias avec l’outil, transfert des articles','Un lien à jour chaque semaine'),
('<b>24 mai au 18 juin</b>','Audit RGAA, essais, corrections, formation de l’équipe en français','Rapport et site complet'),
('<b>1er juillet 2027</b>','Ouverture. Les anciennes adresses mènent aux nouvelles pages','Le nouveau site'),
('<b>Dès octobre 2027</b>','Hébergement en France et maintenance, pendant trois ans','Un compte rendu régulier')],('25%','47%','28%'))}
<h3>Technique et sécurité</h3>
<ul><li>React et une base de données SQL, avec un outil de publication fait pour vous. Nous visons des écrans qu’un enfant de dix ans saurait utiliser.</li><li>Hébergement et sauvegardes en France, données traitées selon le RGPD, sans traceur publicitaire.</li><li>Connexion en deux étapes, droits par personne, mises à jour suivies, sauvegardes testées. Personne ne peut promettre honnêtement qu’un site est inviolable : un plan écrit prévoit le jour où tout va mal.</li><li>Le code, le contenu et les données vous appartiennent.</li></ul>
<h2 {nb}>Qui nous sommes</h2>
{tb(None,[('<b>Société</b>','PyTech Digital Private Limited, créée en 2022, Gurugram, Inde. 15 personnes, dont 3 en design, 5 en développement et 3 en test'),('<b>Réalisations</b>','11 applications sur Google Play, 7 sur l’App Store et 20 sites : '+a('https://pytechdigital.com/work','pytechdigital.com/work')),('<b>Équipe</b>','Rajeev Kumar dirige le projet. Raj pour le design, Priya pour le développement, Dheeraj pour les tests')],('22%','78%'))}
{tb(('Projet','Ce que nous avons fait','Ce qui vous sert'),[('<b>USP India</b><br>'+a('https://uspindia.org','uspindia.org'),'Site d’une association','Un site public au service d’une cause'),(f"<b>Farmer Foods</b><br>{a(G+'in.farmerfoods.app','Google Play')}",'Applications client, équipe et administration, portail web, base PostgreSQL','Plusieurs profils, chacun avec ses droits'),(f"<b>Moonlight Neurocare</b><br>{a(G+'com.moonlightneurocare.app','Google Play')}",'Application et site d’un centre de soins','Le soin apporté aux données personnelles')],('27%','42%','31%'))}
<h3>Ce que vous devez savoir</h3>
<p>Nous sommes en Inde, et vous dites préférer un prestataire établi en France. Nous n’avons pas encore réalisé de site audité RGAA. Une offre complète nommerait donc la personne francophone qui suivrait votre projet, l’auditeur RGAA indépendant et l’hébergeur en France. Si vous souhaitez parler à nos clients, nous l’organiserons volontiers dans la suite de nos échanges.</p>
<p>Le projet n’est pas un site officiel. Les rendez-vous marqués « Exemple », Camille, Karim et les chiffres de fréquentation sont inventés. Les photos sont créées avec une IA, et des outils d’IA nous ont aidés à écrire le code et ce document.</p>
<h3>La suite</h3>
<p>Un appel de 20 minutes suffit pour savoir si ce projet va dans le bon sens. Rajeev Kumar, fondateur et directeur général, rajeev@pytechdigital.com, +91 97116 23561. Mudit Square, 24, Institutional Area, Sector 32, Gurugram 122001, Inde.</p></body></html>'''
H=re.sub(r' (?=[?!:;»])(?![^<]*\}|[^<>]*>)','\u00a0',H[:0])+H
H=re.sub(r'(?<=[\w’)]) (?=[?!:;»] )|(?<=«) ','\u00a0',H)
open('/tmp/f/pdf/p.html','w').write(H)
