# Alerte Concours Tunisie (alerte-concours-tunisie)

## EN TOUT PREMIER (24/11/2026, problème vu par Ahmed)
- La mémoire générale, les « update workflow » et le journal de TOUS les sites sont dans le dépôt PRIVÉ **`Ah6259/projets-ahmed`**
  (le dépôt général), PAS ici. Une session ouverte sur ce seul dépôt ne voit donc pas le dernier travail d'Ahmed (le 24/11, une session
  a répondu « dernier update workflow : 22/11 » alors qu'il y en avait deux le jour même dans projets-ahmed).
- **Au début de CHAQUE session, avant de répondre quoi que ce soit** : si `../projets-ahmed` n'existe pas, le brancher
  (`add_repo` Ah6259/projets-ahmed, puis `git clone --depth 30 https://github.com/Ah6259/projets-ahmed ../projets-ahmed`) ; sinon `git pull` ;
  puis `python3 "debut de session.py" concours` dans `../projets-ahmed` et en résumer le résultat à Ahmed.
- « Dernier workflow / dernière mise à jour » = regarder `git log` de projets-ahmed ET de ce dépôt (toutes branches), jamais un seul.

Fichier lu par Claude Code au début de chaque session. **Dépôt PUBLIC : rien de personnel ni de secret, jamais le nom
d'un site concurrent.** Répondre à Ahmed **en français**, simplement.

## AVANT TOUT : récupérer le travail fait ailleurs
Ahmed travaille depuis le PC ET depuis son téléphone. Toujours `git pull` avant de modifier (sur le PC : « fais git pull
partout »), et commit + push à la fin. Rien ne doit rester seulement sur le PC.
Sur un nouveau PC, avant le premier commit : `git config user.name Ah6259` et
`git config user.email 200752748+Ah6259@users.noreply.github.com`.

## Ce que sera le site (décisions d'Ahmed du 08/10/2026)
- **Tous les gouvernorats** : chaque concours est classé par gouvernorat (déduit de l'organisme) et par métier ;
  un concours « national » (ministère, office national…) est ouvert à toute la Tunisie et apparaît sur la page de
  CHAQUE gouvernorat. Pages : accueil (filtres gouvernorat + métier, compte à rebours de la date limite), une page par
  gouvernorat, une par métier, une par concours (lien officiel), guide « s'inscrire sur concours.gov.tn ».
- **Alertes Pro (Telegram)** : choix du métier ET du gouvernorat (national inclus) ; **Suivi** des concours choisis
  (l'état des résultats du tableau officiel change → message). **Entraînement** : QCM écrits par nous.
- **Page `alertes/` OUVERTE (08/10/2026, « fais » d'Ahmed)** : offre + paiement en 3 étapes + formulaire Formspree
  (nom, téléphone, e-mail facultatif, métiers, gouvernorats ou « Toute la Tunisie », numéros de concours à suivre,
  formule 3 mois / 1 an ; plus d'essai depuis le 20/10/2026) + `alertes/conditions/` ; `assets/pass-commun.js` + `assets/pass-reglages.js` (ligne « pour_activer », voir le 25/11/2026 en bas).
  Gros bouton doré `bouton_alertes()` sur toutes les pages. Réglages : `ABO` de construire_site.py (`robot` = **@AlerteConcoursTunisieBot**, créé le 08/10 ;
  son jeton = secret `TELEGRAM_BOT_TOKEN` du dépôt privé, jamais ailleurs). **Abonnés = dépôt PRIVÉ `concours-abonnes`** (jamais ici).
- **Prix** (frais D17 / IZI d'environ 2 DT payés par le client en plus) : Alertes + Suivi 15 DT / 3 mois ou
  39 DT / an ; Entraînement 19 DT / 30 jours ou 29 DT / 90 jours ; Pack complet 49 DT / an.
- Règles communes à tous les sites d'Ahmed : `../../regles communes a tous les sites.md` (paiement en 3 étapes,
  description cachée à l'ouverture du paiement, tests + sabotage + gendarmes, portail + vidéo dès la mise en ligne…).

## Sources (faits publics + lien officiel, jamais le texte entier)
- www.concours.gov.tn, `P1/index5.aspx?id=5` : tableau officiel (ASP.NET, 5 lignes par page, page suivante =
  formulaire caché `__EVENTTARGET=GVConcoursPublic` / `__EVENTARGUMENT=Page$Next`). Pas de robots.txt. Robot lent (2 s).
- À ajouter : actualités du portail (`P1/index31.aspx?id=<n>`) et ANETI (`emploi.nat.tn/fo/Fr/global.php?page=21`,
  détail `page=198&ref=<n>`, robots.txt : tout autorisé).

## Gouvernorats
`robot/gouvernorats.py` : délégations (`delegations_ar.json`, référentiel du Registre national des entreprises) +
387 noms de municipalités et leur wilaya (`municipalites_ar.json`, d'après Wikipédia en arabe « قائمة بلديات تونس »).
Le 08/10/2026 : 143 lignes lues, toutes les municipalités du jour classées ; « national » pour ministères et offices.
Un organisme mal classé → ajouter son lieu, puis un cas dans `tools/test_robot.py`.

## Pages (robot/construire_site.py)
Accueil (résumé, « se terminent bientôt », filtres, liste, gouvernorats, métiers, guide, avis), `gouvernorat/<slug>/`
(24 + `national`), `metier/<slug>/`, **`concours/<n°>/`** (08/10/2026 : une page par concours du tableau, ouvert ou clos :
grade, organisme, postes, dates, résultats, lien officiel, guide, concours proches ; le grade des cartes y mène), `guide-inscription/` (d'après le guide officiel du candidat), `alertes/` (bientôt),
`a-propos/` ; sitemap, robots.txt (IA refusées), manifeste, service worker. Gabarit, styles et scripts repris
d'Alertes appels d'offres (couleur verte #1F6B60) ; `assets/app.js` : filtre gouvernorat = ses concours + les nationaux.
**Actualités du portail** (08/10/2026) : `robot/lire_actualites.py` (liste P1/index15.aspx?id=pub, détail index31 ; 40 la 1re fois,
ensuite les nouvelles, 300 gardées ; résumé ≤ 300 caractères ; types résultats / report / convocation / candidatures / nouveau /
autre ; rattachées aux concours du même organisme) → `donnees/actualites.json` → page `actualites/`, 4 dernières sur l'accueil,
« Actualités de cet organisme » sur la page d'un concours. Panne : ancien fichier gardé, le site n'est pas bloqué.
ANETI (emploi.nat.tn) : REFUSE les connexions depuis GitHub et depuis l'ordinateur de Claude (essai du 08/10/2026 : « connection reset »),
il ne répond qu'aux connexions de Tunisie (PC d'Ahmed).
**RÈGLE SPÉCIFIQUE (Ahmed, 08/10/2026) : l'ANETI est lue DEPUIS LE PC d'Ahmed** (exception à « tout sans PC », comme Otrity) :
tâche Windows « Concours-ANETI » à 12h30 (`tools/installer_aneti_pc.ps1`) → `tools/aneti_pc.py` ne fait QUE télécharger
les pages listées dans `tools/aneti_a_lire.json` (modifiable depuis GitHub, relu à chaque passage ; « suivre » = liens de
détail, 40 au plus, 80 pages/jour au plus, 2 s entre deux) → `donnees/aneti/*.html` + `releve.json` → commit + push.
Tout le tri se fait sur GitHub (concours pour ce site, nouveaux documents pour le site Documents) : rien à changer sur le PC.
Visite normale depuis la Tunisie, robots.txt de l'ANETI : tout autorisé (pas un contournement). PC éteint = l'ANETI manque, le reste tourne.
À faire dès le 1er relevé reçu : écrire la lecture des pages (structure encore inconnue : l'ANETI est fermée au cloud).
**Carte de la Tunisie EN HAUT du bandeau** (08/10/2026, règle d'Ahmed, comme les annuaires) : `carte_tunisie` / `hero_carte`, chiffre de la bulle = concours du gouvernorat + nationaux (demande d'Ahmed 08/10 : aucun gouvernorat à 0), taille/couleur = concours locaux
(+ nationaux indiqués sous la carte) ; accueil et pages de gouvernorat (la sienne en or) ; app.js ne recompte que sur l'accueil.
Construire : `python robot/construire_site.py [--aujourdhui AAAA-MM-JJ]`.
Tests : `python tools/test_robot.py` (72 au 18/10/2026) et `node tools/test_site.mjs` (103 avec jsdom ; dont les pages des concours, sabotage vérifié) — sabotage vérifié le 08/10 (filtre
national cassé → détecté).

## État au 08/10/2026
Fait : robot, classement métier / gouvernorat, pages FR + AR, tests, publication GitHub Pages.
À faire : portail + vidéo, Search Console, vérification du matin et gendarme IA (ajouter ce dépôt à leurs sources),
 Alertes / Suivi (Telegram, paiement 3 étapes), puis Entraînement.

## Autres sources officielles testées depuis GitHub (08/10/2026, demande d'Ahmed : « des concours dans tous les gouvernorats »)
Constat : le portail n'a des concours LOCAUX que dans 9 gouvernorats (Kébili, Nabeul, Tunis, Jendouba, Bizerte, Sousse,
Monastir, Kairouan, Manouba) ; classement vérifié juste. Test par le robot `tester-source.yml` du dépôt prix-eaux-tunisie :
- LISIBLES : concours.finances.gov.tn (tableau clair : grade, spécialité, postes, dates, avis) ; education.gov.tn,
  interieur.gov.tn, mes.tn, cnss.tn (certificat incomplet → `curl -k`) ; pm.gov.tn ; steg.com.tn.
- NON JOIGNABLES : collectivites-locales.gov.tn et santetunisie.rns.tn (adresse introuvable), defense.tn (délai),
  emploi.gov.tn, iort.gov.tn (page vide). BLOQUÉS anti-robot (pas de contournement) : douane.gov.tn, sonede.com.tn.
- Ces sources sont surtout NATIONALES (ministères) : elles ajoutent des concours ouverts à tous, pas des concours locaux.
  Aucune source officielle centrale des communes / hôpitaux régionaux n'est lisible depuis GitHub.
Rien n'est ajouté au site sans l'accord d'Ahmed.
- **AJOUTÉ (08/10/2026, « fais 1 » d'Ahmed) : ministère des Finances** = `robot/lire_finances.py`, appelé par lire_concours.py :
  une ligne par grade, numéros **900000 + 100 × n° de l'annonce + rang** (jamais ceux du portail), gouvernorat « national »,
  `source: "finances"`, `lien` = avis officiel (PDF) ; clos depuis plus de 60 jours = pas repris ; même date limite qu'un concours
  « المالية » du portail = doublon écarté ; panne = concours de la veille gardés (jamais bloquant). Bouton officiel → plateforme
  des Finances (`lien_officiel()` de construire_site.py). Exemple enregistré : `tools/exemples/finances.html` (tests).

## Portail instable (soir du 08/10/2026) — protections ajoutées
- Lecture coupée en cours de route (37 puis 75 lignes au lieu de 143) : une page vide ou coupée est redemandée 3 fois ;
  un concours ENCORE OUVERT absent de la lecture est gardé `JOURS_ABSENT` = 3 jours (champ `lu_le` = dernière lecture).
- Actualités : 5 min au plus, arrêt après 3 échecs de suite ; étape non bloquante dans maj.yml (8 min au plus).
- Les 92 concours ouverts ont été remis le soir même (lecture complète depuis le cloud, historique d'hier conservé).

## Veille hebdomadaire des sites des ministères (08/10/2026, demande d'Ahmed)
- Liste : `tools/ministeres.json` (27 sites officiels ; ajouter une ligne pour un nouveau site, `"actif": false` pour l'écarter).
- Robot : `robot/veille_ministeres.py`, workflow **`veille-ministeres.yml` chaque lundi 5h40** (+ bouton manuel) → `donnees/ministeres.json`
  (`sites` = statut de chaque visite ; `annonces` = titre + lien officiel, `vu_le` vide à la 1re visite d'un site = pas « nouveau »).
  Méthode commune : liens dont le texte parle de concours ; titre ≥ 25 caractères = annonce, lien court (« المناظرات ») = rubrique
  lue aussi (3 au plus) ; concours artistiques / photo / règlements écartés ; certificat incomplet toléré (page publique) ;
  anti-robot = « bloqué », jamais de contournement.
- Page **`ministeres/`** : annonces par ministère (type deviné par `type_de`, « Nouveau » 8 jours), doublons entre sites retirés ;
  liens depuis l'accueil et la page Actualités. 1re visite (depuis le cloud) : 20/27 sites lus, 67 annonces affichées.
- Injoignables le 08/10 depuis le cloud : économie, industrie, domaines, santé, éducation, emploi, jeunesse-sport.
- **Documents officiels** (idée d'Ahmed du 08/10) : le même robot relève les formulaires / imprimés / demandes / attestations
  (`DOC_MOTS`, PDF ou titres longs, + 3 rubriques « Formulaires / نماذج » par site) → liste `documents` de donnees/ministeres.json,
  PROPOSÉE au site Documents (rien publié sans l'accord d'Ahmed). 1er essai : PM, Justice (registre foncier, accès à
  l'information, requête), Finances (certificats et attestations), Éducation, Enseignement supérieur.

- **Adresse depuis le 11/10/2026 : https://concours.clicvia.com/** (domaine clicvia.com d'Ahmed, ligne DNS `CNAME concours → ah6259.github.io` nuage gris, fichier `CNAME`). L'ancienne adresse ah6259.github.io/alerte-concours-tunisie/ redirige seule. Site à la racine « / » : `BASE_SITE` de assets/page.js (sw.js, vidéo) ; GoatCounter garde le préfixe `/alerte-concours-tunisie`. Si l'outil vidéo réécrit le bloc VIDEO_SITE, remettre `"base": BASE_SITE` et l'ORIGINE concours.clicvia.com.

- **Visibilité Google (12/10/2026, règle commune § 8)** : liens vers nos autres sites en `https://<site>.clicvia.com/` (jamais `ah6259.github.io`), lien « Tous nos services » → https://clicvia.com/ dans le pied de page, `robots.txt` avec ligne Sitemap, `sitemap.xml` daté, JSON-LD sur l'accueil, clé IndexNow `377f054ba9c5ed40d6796adc8d87d1e8.txt` à la racine (ne pas supprimer : robot `indexnow` du portail). Contrôle : `node "outils visibilite/controle.mjs"` (dépôt projets-ahmed). Sitemap envoyé dans Search Console par Ahmed le 12/10/2026.

- **Google + Bing (12/10/2026)** : sitemap envoyé par Ahmed dans Google Search Console et dans Bing Webmaster Tools (site clicvia.com/), indexation de l'accueil demandée. Pour un nouveau site : mêmes gestes, voir `nouveau site - procedure.md` § 4 étape 5 (dépôt projets-ahmed).

- **Page Facebook Clicvia (12/10/2026)** : https://www.facebook.com/1327283777142447 — le robot `facebook` du dépôt du portail (`Ah6259.github.io`, `tools/facebook.mjs`, chaque jour 18h05) publie tout seul une page de ce site à son tour (titre, description et image `og:image` lus sur la page : les garder soignés). Ahmed ne publie rien à la main. Détail et dépannage : `nouveau site - procedure.md` § 4 étape 6 (dépôt projets-ahmed).

- **13/10/2026 — aperçu WhatsApp** : image de partage passée de PNG (276 Ko) à JPEG (`assets/og-image-v2.jpg`, 49 Ko) avec `og:image:type/width/height` (règle commune : JPEG de moins de 250 Ko). L'ancien PNG reste pour les anciens liens.

- **Rapports du mois (18/10/2026, demande d'Ahmed, règle commune § 25)** : `rapports/` (liste) et `rapports/AAAA-MM/` (FR + AR), écrits par
  `robot/rapports.py` (étape de maj.yml après les lectures) à partir des seules données GRATUITES (concours.json, actualites.json) :
  en bref, évolution (seulement si le mois précédent existe ; sinon « Premier rapport »), par métier, par gouvernorat, organismes
  (classés seulement avec ≥ 3 concours ouverts et ≥ 3 organismes), ce qui s'est passé dans le mois (nouveaux concours OUVERTS apparus
  après le 08/10/2026 = 1re lecture, inscriptions closes, résultats publiés, avis du portail), méthode, « Citer ces chiffres »,
  JSON-LD Article + FAQ + fil d'Ariane. Historique `donnees/rapports.json` (mois -> premier_jour, dernier_jour, fini, chiffres, vus) :
  le mois des données (`lu_le`) est recalculé à chaque passage, un mois passé devient « fini » au 1er passage du mois suivant et
  n'est plus jamais modifié. construire_site.py ne fait que LIRE cet historique ; plan du site avec lastmod = date des chiffres ;
  lien dans le pied de page (page.js) et sur l'accueil. Tests : test_robot.py (comptages, mois figé, pas de fausse évolution) et
  test_site.mjs (chiffres = concours.json = accueil, sitemap). Pas de sous-pages pour l'instant (données trop maigres par gouvernorat).
  **Partage (18/10/2026, demande d'Ahmed)** : UN SEUL bouton « Partager ce rapport » en haut et en bas de chaque page de rapport
  (`bloc_partage()` de rapports.py, `button[data-partage-rapport]` ; code dans assets/page.js AVANT le bloc vidéo) : menu de partage du
  téléphone, sinon texte + lien copiés (« Lien copié ✓ »), sinon fenêtre ; texte « <titre> — Rapport du mois d’Alerte Concours Tunisie
  (concours.clicvia.com) : » ; signature sous le titre ; meta description qui commence par « Alerte Concours Tunisie — rapport du mois. ».
  Jamais de boutons Facebook / WhatsApp séparés (le téléphone propose déjà tout). Tests dans test_site.mjs et test_robot.py.
  **Image d'aperçu PROPRE à chaque rapport du mois (18/10/2026, Ahmed : Facebook montrait l'image du site)** : `robot/apercus.py` (Pillow,
  polices DejaVu dans `robot/polices/`, modèle d'Immobilier Tunisie) dessine `rapports/AAAA-MM/apercu-<empreinte 8>.jpg` 1200 × 630
  (concours ouverts · postes, nationaux · locaux, date des chiffres) ; nom = empreinte du contenu (Facebook reprend la nouvelle image quand
  les chiffres changent), anciennes images effacées ; og:image + `image` du JSON-LD Article ; sans Pillow : og-image-v2.jpg. maj.yml installe pillow.

## Visiteur simulé (18/10/2026, règle générale)
- `python tools/visiteur_simule.py` (outil COMMUN, copie identique dans chaque site : ne pas le modifier ici) : liens/images morts, puis Chromium à 390 px (page trop large, image cassée, « NaN/undefined », page vide) + scénarios `tools/scenarios-visiteur.json` (recherche, filtres, résultat affiché, groupes « croissant »). Lancé par tests.yml. Nouvelle recherche, nouveau filtre ou nouveau formulaire → ajouter un scénario.

- **18/10/2026 (VS.4, « Fais » d'Ahmed)** : page d'un métier SANS concours ouvert (ex. metier/sante/) → plus de « 0 concours ouvert » :
  `metier_vide_html()` de construire_site.py (message, bouton « M'alerter dès qu'un concours s'ouvre », lien « Voir les N concours ouverts »,
  métiers qui en ont) ; la page est `noindex, follow` (paramètre `indexer=False` de `page()`) et retirée du plan du site (`sans_index`) ;
  elle y revient seule dès qu'un concours de ce métier s'ouvre. Tests : test_robot.py + test_site.mjs ; scénario Santé lit `p.intro`.

## Code personnel des alertes (18/10/2026, contrôle commun « case du code »)
- Ce site n'a AUCUNE case où le visiteur tape un code : `alertes/` CRÉE le code (6 caractères, module commun `assets/pass-commun.js` réglé par `assets/pass-reglages.js`), l'affiche
  (`#abo-code`) et le met dans le lien Telegram ; rien dans localStorage. Plus d'essai gratuit depuis le 20/10/2026.
- Corrigé : les conditions disaient « motif = nom et prénom de l'abonné » alors que la page dit « Motif : votre code personnel »
  -> « code personnel de l'abonné (donné à l'inscription) » (test dans test_site.mjs).

- **Lieux officiels (18/10/2026, règle commune § 11.11)** : test_site.mjs vérifie dans les deux sens que la liste « Gouvernorat », les pages et la carte = les 24 gouvernorats de La Poste + l'exception « national » (un groupe, jamais un gouvernorat) ; la carte de l'accueil entoure le gouvernorat choisi dans le filtre (app.js).
- 18/10/2026 (Ahmed) : motif du paiement = le code personnel uniquement (plus « ou votre nom »).

- **Recherche « au son » (18/10/2026, règle commune § 27)** : la case « Rechercher » utilise `assets/son.js` (outil commun de projets-ahmed, copié TEL QUEL, chargé avant app.js, compté dans le `?v=`) : Djerba = Jerba, Kairouan = Qairouan, Hammamet = Hamamet (l'ancienne recherche « mot contenu » reste valable en plus). Test dans test_site.mjs (paires + mot réel avec consonne doublée + « zzzzqqq » = 0).

- **19/10/2026 — Visiteur simulé : contrôle des ESPACES (règle commune § 29)** : nouvelle copie commune installée, 0 anomalie, aucun défaut d'espace sur ce site.

- **20/10/2026 — PLUS D'ESSAI GRATUIT** (Ahmed : « Enlève tous les essais gratuits ») : aucune mention d'essai sur le site (bouton doré,
  page `alertes/`, conditions renumérotées 1-8, titres, descriptions, llms.txt) ; formule 3 mois (cochée) ou 1 an ; le code reste créé
  sur la page, le robot privé le met « en attente » jusqu'au paiement. Les ~130 anciennes pages de concours (plus dans les données)
  ont été corrigées à la main. Test : « aucune page ne parle d'essai gratuit » dans test_site.mjs.

- **RÈGLE D'AHMED (25/10/2026, règle commune § 44) : la page « Comment fonctionne le site ? » (`a-propos/`, `page_a_propos()` de
  robot/construire_site.py, FR + AR) est mise à jour à CHAQUE modification visible du site, dans le même envoi** : à quoi sert le site,
  sources, mode d'emploi, une ligne par fonction visible, gratuit / payant (Alertes + Suivi), vos données, mises à jour, site indépendant.
  Lien « Comment fonctionne le site ? » dans le pied de page (page.js) et sur l'accueil (carte « Comment s'inscrire ? »).
  Test `FONCTIONS` dans tools/test_site.mjs (repère dans le site -> phrase attendue dans la page) : une fonction absente = test rouge.
  Nouvelle fonction = une ligne dans `FONCTIONS` + son explication dans `page_a_propos()`.

- **08/11/2026 — plan SEO d'Ahmed appliqué à ce site (phase 2, contrôle commun `outils visibilite/controle_seo.mjs` de projets-ahmed ;
  plan : `consignes des taches/seo-concours.md`)** : `titre_seo()` / `desc_seo()` dans `page()` (titre <= 70 caractères : le suffixe
  « | Alerte Concours Tunisie » saute s'il dépasse, puis coupe à un séparateur ; description <= 165, coupée en fin de phrase) ; les 315
  anciennes pages `concours/<n°>/` (plus dans les données, jamais refaites) corrigées une fois ; h2 « Les concours ouverts » au-dessus de la
  liste (plus de saut h1 -> h3) ; test « SEO : titre de 10 à 70 caractères et description de 40 à 170 ». Reste (phase 2 point 7) : une
  adresse par langue (les pages mêlent français et arabe sous lang="fr"), méthode de robot/langues.py de l'immobilier.
- **08/11/2026 (contrôle SEO en ligne)** : deux pages de concours du même métier avaient le même titre court (« Concours Ouvriers et agents ») :
  le numéro est maintenant dans le titre (`Concours <métier> n° <id> : …`), `titre_seo()` ne coupe à un séparateur que s'il reste au moins
  38 caractères, les 403 anciennes pages de concours retitrées une fois ; test « SEO : aucun titre en double (pages de concours comprises) ».
- **08/11/2026 — UNE ADRESSE PAR LANGUE (plan SEO d'Ahmed, phase 2 point 7, « suivant » d'Ahmed ; méthode de l'Immobilier)** : `robot/langues.py`
  (copie adaptée de l'Immobilier) : chaque page fabriquée par `page()` est écrite deux fois par `construire()` : `<chemin>/` en français seul
  (lang="fr", data-langue-fixe="fr", data-autre-langue) et `ar/<chemin>/` en arabe seul (lang="ar" dir="rtl", titre = H1 arabe + « | تنبيه
  المناظرات تونس », description = 1er paragraphe arabe, canonical et og:url ar/, données Google françaises retirées, fichiers pris à la racine :
  data-racine un niveau plus bas, data-site = dossier des pages), hreflang fr / ar / x-default sur les deux ; `LG.MIROIR` = pages du jour
  (les liens vers une page qui n'existe pas en arabe — ancien concours plus dans les données — repartent à la racine) ; `LG.nettoyer()`
  retire les pages ar/ sans page du jour. Plan du site : pages FR + AR indexables. Pied statique de `page()` en deux langues.
  `assets/page.js` : langue de l'adresse (data-langue-fixe), bouton de langue = autre adresse (crochet `window.allerVers` pour les tests),
  ancien lien `?lang=ar` renvoyé, langue gardée renvoyée seulement en venant du site (jamais robot, Google, lien partagé, cadre) ; liens des
  pages de l'en-tête / du pied = `${site}` (`window.racinePages()`), fichiers = `${racine}`. Tests : chaque page FR sans arabe + sa page
  ar/ sans français, bloc « une adresse par langue » (hreflang, canonical, titres arabes <= 70 uniques, liens valides), bouton de langue ;
  2 scénarios du visiteur simulé sur ar/. Page a-propos : ligne « ع / Fr » mise à jour. 157 vérifications, visiteur simulé 0 anomalie.

- **08/11/2026 (soir) — robot Tests rouge après le relevé de 19h** : 10 concours sortis des données ; `LG.nettoyer()` retirait leur page arabe
  (hors des pages du jour) alors que leur page FRANÇAISE reste sur le disque (ancien concours, jamais refaite) : bouton de langue et hreflang
  vers une page absente (vu par le visiteur simulé seulement). Corrigé : une page arabe n'est retirée QUE si la page française a disparu du
  disque ; les 10 pages restaurées depuis l'historique git ; test « toute page française qui annonce une page arabe l'a sur le disque »
  (toutes les pages du site, anciens concours compris ; sabotage rejoué : attrapé) dans test_site.mjs, donc bloquant dans maj.yml AVANT l'envoi.
  Même correction dans Appels d'offres (langues.py copié).
- 09/11/2026 (contrôle SEO commun : « description de 49 caractères » sur ar/rapports/2026-11/) : `textes_arabes()` de robot/langues.py met le
  titre arabe devant un premier paragraphe trop court (< 50 caractères) ; le contrôle SEO du matin le vérifie sur toutes les pages.
- **21/11/2026 — mode sombre lisible (capture d'Ahmed)** : sur `alertes/`, les étapes du paiement (`ol.paie-etapes`) gardaient un fond clair
  fixe (#EEF3F8) sous un texte devenu clair, et `var(--p)` n'existait pas (rond numéroté et liens D17 / IZI sans couleur). Fin de `assets/style.css` :
  `--p`, `--p-clair`, `--p-tres-clair` (= couleurs du site, claires ou sombres) et `--p-sur` (chiffre du rond) définis ; en sombre, texte foncé
  (#0D141D) sur `.btn`, `.btn-publier`, `.btn-video-site`, `.avis-envoyer`, `.rappel.fort` (J-1 / J-2). Contrôle de contraste (sombre ET clair) : 0 texte sous 3.
- **21/11/2026 — mode CLAIR plus lisible (accord d'Ahmed : « foncer un peu »)** : bloc clair `:root` de `assets/style.css` : `--rouge` #C2412F -> #B23A29
  (dates limites « demain ! »), `--or` #B7791F -> #8F5D14 (J-4, « Convocation »), boutons WhatsApp #1F9D55 -> #15803D. Contrôle `mode_sombre.mjs --clair --seuil 4.5` : 0 ; sombre : 0.
- **21/11/2026 — source des Finances retirée de l'alarme (décision d'Ahmed, point A.10 : « le site doit tourner sans le PC »)** : la
  plateforme des Finances ne répond plus depuis le 21/10/2026 et mettait `maj` en rouge depuis le 20/11. `RETIREES` de
  `tools/sources_en_panne.py` : elle est encore essayée à chaque passage (ses concours reviennent seuls), mais sa panne ne met plus le robot
  en rouge ; tableau et actualités du portail toujours surveillés. Test dans tools/test_robot.py (85).

## 21/11/2026 (nuit) — Google + IA (demande d'Ahmed : « que Google et les IA indexent nos sites »)
- État Search Console (21/11) : accueil et actualites/ « Discovered - currently not indexed » (Google ne les a pas encore visités) ; aucune requête.
- Accueil : JSON-LD WebSite (nom FR/AR, éditeur `Organization` Clicvia + page Facebook) à côté de la FAQ (retiré de la page arabe par
  langues.py, comme avant) ; année du titre = année du jour (`jour[:4]`, plus jamais « 2026 » figé).
- robots.txt (fabriqué par construire_site.py) : même liste que les autres sites (DuckDuckBot, YandexBot, Applebot permis ; Claude-Web,
  FacebookBot, ImagesiftBot, HTTrack, wget… refusés ; un bloc par robot : le test lit « User-agent: GPTBot\nDisallow: / »).
- `llms.txt` réécrit à la main SANS chiffre (l'ancien, de l'outil commun du 13/10, disait « 64 concours » et listait des concours clos).
- « Comment fonctionne le site ? » (FR + AR) : « Publié par Clicvia… pour nous écrire : Votre avis » (carte « Un site indépendant »).

## 25/11/2026 — PASS.1 : parcours d'achat par le MODULE COMMUN (règle commune § 70.8, 1er site migré, ordre d'Ahmed)
- `assets/abonnement.js` est SUPPRIMÉ. La page `alertes/` (FR + ar/) charge `assets/pass-commun.js` (COPIE EXACTE du module
  `outils communs/pass-commun/pass-commun.js` de projets-ahmed : **ne jamais la modifier ici**) puis `assets/pass-reglages.js` (ce qui
  est propre au site : nom, formules 3 mois / 1 an, code 6 caractères sans O/0/I/1, métiers, gouvernorats, concours suivis, lien Telegram,
  ligne `pour_activer`, champs de l'e-mail, « Toute la Tunisie » ; `emailAuto: true`). `assets/pass-commun.empreinte` = empreinte écrite
  par `synchroniser.py` ; test_site.mjs échoue si la copie est modifiée (et, si projets-ahmed est à côté, si elle diffère du module) et
  vérifie que la demande d'e-mail est ACCEPTÉE par le vrai `verifier()` du service.
- Améliorer le parcours : modifier le module dans projets-ahmed, `python3 "outils communs/pass-commun/synchroniser.py"`, tests, envoyer
  CHAQUE site (LISEZMOI.md du module). Rien n'a changé pour le visiteur (comparaison avant / après : mêmes textes, même code, même Formspree,
  même WhatsApp, même mémoire ; demande d'e-mail identique, clés dans un autre ordre).

## 25/11/2026 : encadrés vers les alertes + clics comptés ; PAS de gratuité (ni essai, ni canal gratuit) — « Fais 1, 2, 3, 4 et pas de gratuité » d'Ahmed
- Constat : les visiteurs arrivent par les fiches `concours/<n°>/`, les pages `metier/` et `gouvernorat/`, mais vont peu jusqu'à `alertes/` (payante).
- **Encadré « 🔔 Ne ratez plus un concours « <métier> » à <gouvernorat> : recevez-les chaque matin sur Telegram. »** (`encadre_fiche()` de
  construire_site.py) juste sous la date limite (1re carte sous le bandeau) de CHAQUE fiche, FR + ar/ ; bouton « Recevoir ces alertes » ->
  `alertes/?metier=<clé>&gouv=<clé>#inscription` (concours national : pas de gouvernorat, les nationaux sont toujours inclus) ; prix écrit
  (15 DT / 3 mois ou 39 DT / an). Les ~414 ANCIENNES fiches (plus dans les données) reçoivent le même encadré à chaque construction
  (`ajouter_encadre_anciennes()`, métier et gouvernorat lus dans leur tableau, entre les marqueurs `<!--encadre-alertes-->`, ?v= remis à jour).
- **Pages métier et gouvernorat** : « <N> concours « <métier> » ouverts. Soyez prévenu des prochains : chaque matin sur Telegram. » au-dessus de
  la liste (N = nombre de la liste de la page ; `encadre_metier()` / `encadre_gouv()`) ; page métier vide : bouton « M'alerter » -> `?metier=`.
- **« Me rappeler la date limite »** sur une fiche dont l'inscription se termine dans PLUS de 3 jours (le robot privé `concours-abonnes` rappelle
  3 jours avant la date limite les concours SUIVIS, puis leurs résultats) -> `alertes/?suivi=<n°>&metier=…&gouv=…` ; caché par page.js selon la
  date du visiteur (`data-rappel-limite`) quand il reste 3 jours ou moins.
- **alertes/** : `assets/pass-reglages.js` (crochet `brancher`, module commun NON modifié) coche les métiers / gouvernorats de l'adresse, ajoute le
  n° aux « concours à suivre », montre « Vos choix de la page précédente sont déjà cochés… » (`#abo-repris`) ; valeur inconnue = ignorée.
- **Clics comptés** (page.js, lien `data-clic`) : événements GoatCounter `/alerte-concours-tunisie/clic/alertes-fiche`, `…/clic/alertes-metier`,
  `…/clic/alertes-gouvernorat`, `…/clic/rappel-date` (rien si GoatCounter est bloqué). Dans GoatCounter : chercher « clic/ ».
- Tests : bloc « 25/11/2026 » de test_site.mjs (23 vérifications, chaque sabotage attrapé) + 2 dans test_robot.py ; page « Comment fonctionne
  le site ? » (FR + AR) : 3 lignes (encadré, rappel, clics comptés) et FONCTIONS. Corrigé en passant : en-têtes du tableau d'une fiche
  illisibles en mode sombre (couleur écrite en dur -> `var(--doux)`).

## 25/11/2026 — plan Google (chute d'octobre, fiche `memoire claude/chute-google-octobre-2026.md` de projets-ahmed)
- **B.2 lastmod honnête** : `robot/lastmod.py` (appelé par construire_site.py) : date d'une page = dernier VRAI changement (empreinte du HTML
  sans dates, ?v= ni compte à rebours « encore N jours / demain », mémoire `donnees/lastmod.json`, page inconnue = date retrouvée dans git) ;
  les rapports du mois gardent la date de leurs chiffres. (Le 25/11, 240 pages sur 246 datées du jour : vrai changement, l'encadré des alertes.)
- **B.1 fiches périmées** : `fiche_perimee()` = inscriptions closes ET concours fini depuis plus de 60 jours -> page en ligne mais
  `noindex, follow`, hors du plan du site (fiches du jour ET anciennes fiches, via `noindex_si_perimee()` dans `ajouter_encadre_anciennes()`).
  Le 25/11 : 265 fiches françaises + 73 arabes en noindex ; plan du site 250 -> 246 adresses. Date inconnue = fiche gardée indexée.
- Tests (test_site.mjs, vérifiés par sabotage) : dates pas toutes du jour, date = donnees/lastmod.json, aucune page noindex dans le plan,
  accueil / gouvernorats / guide… jamais noindex, règle des 60 jours recalculée, lastmod.py avec données inventées.
- (suite 25/11) `robot/lastmod.py` version 2 (même fichier que dans Appels d'offres) : l'heure du relevé (« 16:42 ») et le bandeau de panne
  (`data-panne`, `#alerte-panne`) n'entrent plus dans l'empreinte ; `VERSION` changée = mémoire refaite depuis git (jamais « aujourd'hui »).

## 28/11/2026 — TOUS les liens vers alertes/ comptés (audit en ligne, règle commune § 71.2, « fais tout » d'Ahmed)
- L'audit avait trouvé des liens vers la page payante `alertes/` non comptés : gros bouton doré `bouton_alertes()`, bouton « Alertes » du
  haut et lien du pied de page (injectés par assets/page.js), « Voir les alertes » de a-propos/. Rien de nouveau à l'écran (ni encadré, ni gratuité, ni prix changé).
- Endroits (événements GoatCounter `/alerte-concours-tunisie/clic/<endroit>`, titres dans `titres` de page.js) : gros bouton doré =
  `alertes-accueil`, `alertes-actualites`, `alertes-ministeres`, `alertes-guide`, `alertes-rapport` (rapports.py) selon la page, et
  `alertes-entete` sur les fiches, métiers et gouvernorats (qui ont déjà leur encadré compté à part) ; `alertes-a-propos` (« Voir les alertes ») ;
  `alertes-barre` (bouton « Alertes » du haut) ; `alertes-pied` (pied de page) ; lien « Recevoir une alerte » d'une liste vide = `alertes-metier`.
  `bouton_alertes(racine, clic)` ; les ANCIENNES fiches reçoivent `data-clic="alertes-entete"` sur leur bouton doré dans `ajouter_encadre_anciennes()`.
  Les liens de la page alertes/ vers elle-même ne sont pas comptés.
- « Comment fonctionne le site ? » (FR + AR, « Vos données ») : liste des endroits comptés ; ligne ajoutée dans FONCTIONS.
- Tests (test_site.mjs, bloc « 28/11/2026 ») : chaque lien vers alertes/ de chaque page fabriquée (anciennes fiches comprises, FR + ar/, hors
  alertes/) porte data-clic ; page.js (haut + pied) ; endroit du bouton doré par page ; clic avec faux GoatCounter = 1 événement, rien sans lui.
  Sabotages attrapés (data-clic retiré du guide, du pied de page.js, d'une ancienne fiche ; la construction suivante remet celui de l'ancienne fiche).
  226 vérifications, test_robot 89, visiteur simulé ANOMALIES 0.

## 29/11/2026 — une page = une seule langue, y compris les textes CACHÉS (règle commune § 73, « corrige maintenant » d'Ahmed ; modèle : Immobilier)
- Défauts vus par `controle_seo.mjs` : carte SVG des pages FRANÇAISES avec `<title>Tunis : 3 + 24 nationaux · تونس: 3 + 24 وطنية</title>` ;
  descriptions françaises finissant par un mot-clé arabe (« … مناظرات تونس. », « … مناظرة. ») ; pages `ar/` avec des textes cachés français
  (aria-label de la carte « Carte de la Tunisie… », « Voir comment faire » et alt D17 / IZI du paiement d'`alertes/`, placeholder de la recherche, « Résumé »).
- Mécanisme (robot/construire_site.py) : `ATTR(nom, fr, ar)` -> `nom="FR" data-ar-nom="AR"` (aria-label, title, alt, placeholder ; nommé
  ATTR car `A` est déjà le module lire_actualites) ; `TITRE_SVG(fr, ar)` = un `<title data-l>` par langue ; `robot/langues.py`
  `attributs_langue()` (appelée par `versions()`) met la valeur arabe dans la page arabe et retire `data-ar-…` des deux pages.
  `sans_arabe_final()` (dans `page()`) retire les mots-clés arabes en FIN de description française ; les noms écrits en arabe par la source
  au milieu (grade, organisme d'une fiche), affichés sur la page, restent (exception voulue, aussi dans le contrôle commun).
  Anciennes fiches jamais refaites : `caches_anciennes()` (appelée après `ajouter_encadre_anciennes()`) corrige leur description et og:description.
- **Tout nouvel attribut caché avec du texte = ATTR() (ou TITRE_SVG dans un SVG), jamais « FR · AR ».**
- Test « une seule langue aussi dans les textes CACHÉS » de tools/test_site.mjs (les 462 pages construites, FR + ar/, anciennes fiches comprises),
  vérifié par 4 sabotages (titre SVG bilingue, aria-label français sur ar/, mot-clé arabe final d'une ancienne fiche, data-ar-… laissé).

## 30/11/2026 — textes COMMUNS du parcours d'achat (Ahmed : « tous les sites ont la même chose ; on modifie à UN endroit »)
- Bouton « J'ai payé : envoyer la capture du reçu », phrase « Sans capture… », numéro de commande, « Vous le recevez aussi par e-mail », filet « code oublié »,
  « Nouvelle commande », étapes du paiement D17 / IZI et message WhatsApp : écrits UNE fois dans le bloc `PARCOURS` du module commun
  (`outils communs/pass-commun/pass-commun.js` de projets-ahmed, copie `assets/pass-commun.js`). Ici : seulement des éléments `data-pc="<clé>"` dont le
  texte est écrit à la construction (`tools/pass_commun_textes.py|.mjs`, COPIES du module : ne pas les modifier ici) et réécrit par le module ; bouton de
  preuve `href="https://wa.me/21624321390"` sans message (le module l'écrit). **Modifier un de ces textes = le module, puis `synchroniser.py`,
  reconstruire, tests, envoyer** (robot `pass-commun.yml`). Le test du site (`verifierSite`) refuse un texte commun écrit à la main ou différent du module.

## 30/11/2026 — Étape de paiement : nouveau modèle (module commun, règle § 74)
- L'étape de paiement des Pass / Alertes est maintenant ÉCRITE PAR LE MODULE COMMUN (bloc `PAIEMENT` de `assets/pass-commun.js`, copie du module de
  projets-ahmed) : 4 applications sur une ligne (D17, izi, Flouci, Wafacash, logo complet + « Ouvrir › », Google Play ; App Store sur iPhone),
  « ? » jaune animé sur D17 et izi (écran de transfert de CETTE application : `assets/paiement/transfert2-d17.svg` / `transfert2-izi.svg`,
  vérifiés sur les captures d'Ahmed du 30/11), « Faites un transfert : » puis « Numéro : [24 321 390] » et « Montant : [prix] » en cases jaunes
  sur deux lignes, « Motif : [CODE] (n° de commande) », nouvelle phrase de confiance (4 applications). Après une commande, le montant devient
  celui de la formule choisie. Plus de « ? » sous le montant, ni « Sur iPhone : … », ni « Dans D17 : Transfert d'argent… ».
- Balisage : `etape_paiement` / `etapePaiement` de `tools/pass_commun_textes.py|.mjs` (COPIES du module) ; ici seulement le MONTANT et le MOTIF
  « avant commande » propres au site. Style : bloc `/*PAIEMENT-COMMUN-DEBUT*/ … /*PAIEMENT-COMMUN-FIN*/` à la fin de `assets/style.css` ; images :
  `assets/paiement/` (logos WebP, PNG de l'e-mail `email-*.png`, écrans) — tous recopiés par `synchroniser.py` : NE JAMAIS LES MODIFIER ICI.
- Garde-fou : le test du site (`verifierSite`) refuse une étape écrite à la main ou différente du module, un style ou un logo différent du module.
  Améliorer l'étape = le module (projets-ahmed), puis `synchroniser.py`, reconstruire, tests, envoyer (robot `pass-commun.yml`).

## 05/12/2026 — DESIGN.1 (§ 77 : amélioration de voiture.clicvia.com faite sur tous les sites)
- Bloc « DESIGN.1 » de fin d'assets/style.css : liens du pied de page et « Lire l'avis sur le portail officiel » à 44 px à toucher (21-22 px avant) ;
  noms de la grille des gouvernorats / métiers sur 2 lignes au plus, jamais coupés par « … » (« Toute la Tunisie »). Test « DESIGN.1 » de
  tools/test_site.mjs (vérifié par sabotage). Contrôle `audit_accueils.mjs` (projets-ahmed) : 0 défaut à 390 et 1280 px.

## 06/12/2026 — « Plus de confiance » sur les alertes payantes (étude « Pass sans achat » d'Ahmed ; EN LIGNE le 06/12/2026, tests verts)
- Vendeur nommé dans l'étape de paiement (module commun 2026-12-06b, texte `paieVendeur` : « Vendu par Clicvia (clicvia.com), éditeur de sites web en Tunisie »).
- alertes/ : formulaire d'inscription juste sous l'offre (`page_abonnement` de construire_site.py ; « Comment ça marche ? » après, et dit « ci-dessus »).
  À 390 px : formulaire à 1 130 px au lieu de 1 788 (FR), 1 050 au lieu de 1 536 (AR). Tests « juste sous l'offre » et « vendeur nommé » (FR + AR).
- « Comment ça marche ? » COMPACT (règle commune § 66.6, Ahmed 06/12/2026) : `section.comment-pass` > `details.comment-pli` replié, titre + pastille « N étapes » ;
  style en fin d'assets/style.css (avant PAIEMENT-COMMUN) ; test « compact (§ 66) » (vérifié par sabotage).

## 08/12/2026 — filtre « Mon diplôme » (niveau d'études ; avis d'un visiteur : « tous les concours niveau Bac », « oui » d'Ahmed)
- `robot/niveaux.py` : niveau demandé déduit du GRADE (catégories A1 mastère/ingénieur, A2 licence, A3 bac+2, B bac, C secondaire, D base ; décret 99-12 + 2003-2338) ;
  catégorie écrite dans l'annonce (« صنف أ2 ») d'abord ; grade incertain (تقني أول، متفقد، محلل أول…) = None -> « voir l'annonce », jamais deviné. `python robot/niveaux.py` = tableau de contrôle.
- Carte : `data-niveau` + case « Niveau demandé » ; fiche : ligne « Niveau demandé (indication) … l'annonce officielle fait foi » ; filtre `#f-niveau` « Mon diplôme » (accueil,
  métier, gouvernorat) = concours de ce niveau OU PLUS BAS (app.js `accessible`), niveau inconnu jamais montré ; `?niveau=bac` dans l'adresse. a-propos + FONCTIONS ; tests
  test_robot.py (grades, comptes) et test_site.mjs (filtre dans le navigateur, sabotage vu). Grade nouveau mal classé -> une ligne dans `GRADES` + un cas dans test_robot.py.

## 10/12/2026 — CE.FORMULAIRES freins 1, 2, 6 (oui d'Ahmed) : inscription plus courte et plus claire au téléphone
- Frein 1 : `bouton_alertes(racine, clic, metier=…, gouv=…)` : gros bouton doré des pages gouvernorat / métier / fiche (anciennes fiches comprises,
  `ajouter_encadre_anciennes()`) -> `alertes/?gouv=…` / `?metier=…#inscription`, choix déjà cochés (pass-reglages.js).
- Frein 2 : bloc « CE.FORMULAIRES » d'assets/style.css : métiers (3 par ligne) et gouvernorats (4 par ligne) en petites cases de 44 px, case cachée,
  puce choisie colorée + ✓. « Envoyer » à 1,46 écran sous le début de l'inscription (2,06 avant).
- Frein 6 : dans l'offre UN seul gros bouton « Je m'inscris » ; paiement des inscrits = lien `summary.lien-paiement` « Déjà inscrit ? Payer avec votre code ».
- Tests qui bloquent : test_site.mjs (« frein 1/2/6 ») + `tools/test_formulaire.mjs` (vrai Chrome 390 × 844, lancé par tests.yml ; copie identique dans Appels d'offres).

## 10/12/2026 — FREINS a b (« freins a b », oui d'Ahmed) + frais de 2 DT retirés
- **b) Exemple des alertes** : dans l'offre de la page des alertes, avant « Je m'inscris », partie repliée « Voir un exemple : les alertes du jour »
  = les 3 derniers concours / appels d'offres réellement publiés, écrits comme ils arrivent chaque matin (`exemples_alertes()` de construire_site.py,
  refait à chaque construction, date = dernière publication). Aperçu du FORMAT, pas de gratuité (§ 71). CSS `.msg-alerte` (variables du thème,
  clair + sombre). Tests qui bloquent dans tools/test_site.mjs (3 liens vers des pages qui existent, avant « Je m'inscris », sans image).
- **a) Alertes par e-mail** (Telegram, e-mail ou les deux) : `ALERTES_EMAIL = False` dans construire_site.py -> le choix « Recevoir mes alertes par »
  (champ `canal`) reste CACHÉ (test : aucun `name="canal"`). À passer à True EN MÊME TEMPS que l'interrupteur `ALERTES_EMAIL.clients` du Worker
  email-clients, après le « oui » d'Ahmed à l'essai (§ 80.3). Envoi : robot du dépôt privé des abonnés (module commun `alertes_email.py`),
  désinscription en 1 clic, carnet `memoire.json` « email ». Détail : projets-ahmed/outils communs/email-clients/LISEZMOI.md.
- Ahmed (10/12) : phrase « Frais de l'application (environ 2 DT) en plus » RETIRÉE (offre + conditions, FR + AR) ; test qui bloque (jamais remise).

## 10/12/2026 — LANGUES.LIENS (Bing montrait une langue pour les recherches de l'autre ; même réparation que Documents « BING.FR »)
- Cause : le <head> était juste (hreflang, canonical, lang) mais aucune page n'avait de lien <a> lisible SANS script vers l'autre langue
  (bouton fabriqué par assets/page.js) ; ni `<meta http-equiv="content-language">`, ni xhtml:link dans le plan ; titres jusqu'à 70 avec « … ».
- Réparation (générateur) : `robot/langues.py` `mettre_a_niveau_tout()` passe sur TOUTES les pages du disque (anciennes fiches comprises) :
  content-language = <html lang>, `<p class="autre-langue"><a href hreflang rel="alternate">` à la fin du <main> (texte dans la langue de la
  page ; la page vidéo ne le garde pas), titre ≤ 60 (fr) / 70 (ar) sans « … » (`titre_seo`), description ≤ 155 (`desc_seo`) ;
  plan du site avec xmlns:xhtml + xhtml:link fr / ar / x-default (`alternes_plan`). Style `.autre-langue` (44 px) dans assets/style.css.
- Test qui bloque (test_site.mjs « LANGUES.LIENS », vérifié par sabotage) ; jour de changement général 2026-12-10 permis pour les dates du plan.
  Contrôle en ligne : `python "outils visibilite/liens_langues.py" concours --pages 4` (projets-ahmed) -> « LIENS LANGUES : OK ».
- **19/12/2026 — A.VENTES.2 (« oui » d'Ahmed)** : sur `alertes/` (FR + ar/), la liste des 5 avantages est REPLIÉE (« Ce qui est inclus · 5 points », `details#inclus`, construire_site.py) : le formulaire « Inscription » arrive dans le 1er écran du téléphone (avant : ~2 écrans plus bas). Rappel 24 h des commandes non payées : règle commune § 95 (Worker email-clients).
- **24/12/2026 — cloche d'alerte (§ 19, Ahmed : « la cloche de l'alerte doit bouger, dans tous les sites »)** : la cloche secoue EN CONTINU (`cloche-secoue`, 2,6 s, sans fin ; immobile seulement avec « réduire les animations ») ; test qui bloque dans tools/test_site.mjs.
- **30/12/2026 — titre de la page des alertes (capture d'Ahmed)** : paragraphe sous le titre SUPPRIMÉ, titre de la carte « Alertes + Suivi » aussi (l'offre le dit déjà) ; titre sur 2 lignes « Alerte concours » / « sur [logo] Telegram et [logo] e-mail » (`ICO_TG`, `ICO_MAIL` de construire_site.py, SVG dessinés, aria-hidden ; style `.titre-alerte`). Ne pas remettre de phrase sous le titre.
- **30/12/2026 — LISTE COURTE (Ahmed : « on liste beaucoup de concours, il faut tout passer pour arriver aux gouvernorats »)** : accueil, métiers, gouvernorats : 5 concours au départ (`let PAR_PAGE = 5` d'assets/app.js), choix « Afficher par page : 5 · 10 · 20 » (`#par-choix`), « Afficher plus » ajoute ce nombre ; actualités de l'accueil : 10 écrites, 1 montrée, choix 1 · 2 · 5 · 10 (`data-court` / `data-choix`, `plier()` d'app.js, générique). Règle commune des moteurs d'alertes (Concours, Appels d'offres, Conférences). Test « listes courtes » de test_site.mjs (vérifié par sabotage) + FONCTIONS.
- **30/12/2026 — MOTEUR COMMUN DES ALERTES (« fais le dossier commun » d'Ahmed)** : robot/lastmod.py, robot/apercus.py, tools/page_video.py (et tools/test_formulaire.mjs pour Concours / AO) sont des COPIES du module `outils communs/moteur-alertes/` de projets-ahmed : NE JAMAIS LES MODIFIER ICI (module puis `synchroniser.py`). Propre au site : robot/reglages_moteur.py (nom, adresse, couleurs de l'aperçu). Test qui bloque : `python tools/test_moteur_commun.py` (tests.yml, empreinte tools/moteur-alertes.empreinte). Étape 2 à venir : app.js / page.js.
- **30/12/2026 — MOTEUR COMMUN, étape 2** : `assets/moteur-commun.js` (COPIE du module, jamais modifiée ici) = installation sur le téléphone, clics `data-clic` (§ 71.2), liens `data-lien` (§ 90, `<préfixe>/lien-site/<nom>`), « Me rappeler la date limite », listes courtes `data-court` (§ 108). Chargé juste après page.js, compté dans le `?v=`. Ici seulement `window.MOTEUR_ALERTES` (préfixe GoatCounter + titres des clics) dans page.js. lastmod VERSION 4 : les balises `<script src>` n'entrent plus dans l'empreinte (ajouter un script ne date plus toutes les pages du jour).
- **02/01/2027 — langue (§ 110)** : toucher « ع » ou « Cette page en arabe » ramenait le visiteur à l'ancienne langue : le choix n'était pas gardé. Il est gardé au toucher de tout lien `a[hreflang]` (début d'assets/page.js), et une page que l'on quitte (`partie`) ne le réécrit plus. Test « langue : le choix est gardé » de test_site.mjs (vérifié par sabotage).
