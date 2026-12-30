"""Fabrique les pages d'Alerte Concours Tunisie à partir de donnees/concours.json (robot/lire_concours.py).
  python robot/construire_site.py [--aujourdhui AAAA-MM-JJ]

Pages : accueil (tous les concours ouverts, filtres gouvernorat + métier, compte à rebours), une page par gouvernorat
(24 + « Toute la Tunisie » ; un concours national apparaît dans CHAQUE gouvernorat), une page par métier, guide
« s'inscrire à un concours », alertes (abonnement Telegram) et leurs conditions, à propos et sources ; sitemap, robots.txt, manifeste.
Gabarit, styles et scripts repris d'Alertes appels d'offres Tunisie (même famille de sites)."""
import argparse, datetime as dt, hashlib, html, json, os, re, shutil, sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
sys.path.insert(0, ICI)
import gouvernorats as G      # noqa: E402
import lire_concours as R     # noqa: E402
import lire_actualites as A   # noqa: E402
import rapports as RAP
import langues as LG     # noqa: E402  (une adresse par langue, 08/11/2026)         # noqa: E402
import niveaux as NV           # noqa: E402  niveau d'études déduit du grade (08/12/2026, demande d'un visiteur)
import apercus as AP           # noqa: E402  image d'aperçu propre à chaque rapport (18/10/2026)
sys.path.insert(0, os.path.join(RACINE, "tools"))
import pass_commun_textes as PCT  # noqa: E402  textes COMMUNS du parcours d'achat (30/11/2026) : lus dans assets/pass-commun.js

URL_SITE = "https://concours.clicvia.com/"
URL_PORTAIL = "https://www.concours.gov.tn/"
COMPTEUR = "https://prix-eaux-tunisie.goatcounter.com"
FORMSPREE = "https://formspree.io"
EMAIL_API = "https://api-email.clicvia.com"   # e-mail automatique au client (A.17, 25/11/2026)
CSP = ("default-src 'self'; script-src 'self' https://gc.zgo.at; style-src 'self' 'unsafe-inline'; "
       f"font-src 'self'; img-src 'self' data: {COMPTEUR}; connect-src 'self' {COMPTEUR} {FORMSPREE} {EMAIL_API}; "
       f"form-action 'self' {FORMSPREE}; frame-src 'none'; object-src 'none'; base-uri 'self'")
E = lambda t: html.escape(str(t or ""), quote=True)
ISO = lambda t: "⁦" + str(t) + "⁩"


def _brut(t):
    """Texte sans balises ni marques d'isolement (ISO) : pour un attribut."""
    return html.unescape(re.sub(r"<[^>]+>", "", str(t))).replace("\u2066", "").replace("\u2069", "")


def ATTR(nom, fr, ar):
    """Attribut caché (aria-label, title, alt, placeholder) dans LA langue de la page (28/11/2026, règle commune § 73 : « une page =
    une seule langue, y compris les textes cachés ») : valeur française + data-ar-<nom> ; robot/langues.py met la valeur arabe dans la
    page arabe et retire data-ar-<nom> des deux pages. Jamais « texte français · texte arabe » dans un même attribut."""
    return f'{nom}="{E(fr)}" data-ar-{nom}="{E(_brut(ar))}"'


def TITRE_SVG(fr, ar):
    """<title> d'un dessin SVG (ne peut pas contenir de <span>) : un <title> par langue, l'autre retiré par robot/langues.py."""
    return f'<title data-l="fr">{E(fr)}</title><title data-l="ar">{E(_brut(ar))}</title>'


def sans_arabe_final(d):
    """Description FRANÇAISE (§ 73, 28/11/2026) : les mots-clés arabes ajoutés en fin de phrase (« … مناظرات تونس. ») sont retirés ;
    la page arabe a sa propre description. Les noms écrits en arabe par la source au milieu (grade, organisme), affichés sur la
    page, restent."""
    morceaux = re.split(r"(?<=[.!?])\s+", d.strip())
    while len(morceaux) > 1 and re.search(r"[\u0600-\u06FF]", morceaux[-1]) and not re.search(r"[A-Za-zÀ-ÿ]", morceaux[-1]):
        morceaux.pop()
    return " ".join(morceaux)
METIERS = [(s, fr, ar) for s, fr, ar, _ in R.METIERS] + [R.AUTRE]
M_PAR = {m[0]: m for m in METIERS}
GOUVS = [(s, fr, ar) for s, fr, ar, _ in G.GOUVERNORATS]
G_PAR = {g[0]: g for g in GOUVS}
G_PAR["national"] = G.NATIONAL
MOIS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def L(fr, ar):
    return f'<span data-l="fr">{fr}</span><span data-l="ar">{ar}</span>'


# Textes COMMUNS du parcours d'achat (30/11/2026, Ahmed : « tous les sites ont la même chose ») : bouton de preuve, phrase « Sans capture… »,
# numéro de commande, filet, « Nouvelle commande », étapes du paiement… Ils ne s'écrivent JAMAIS ici : ils viennent du module commun
# (assets/pass-commun.js, bloc PARCOURS) et sont marqués data-pc (le module les réécrit aussi dans la page). Changer un texte = le module.
PARCOURS = PCT.lire(os.path.join(RACINE, "assets", "pass-commun.js"))


# T.concours-docs (16/12/2026, « fais tes idées » d'Ahmed, robot liens-sites) : une ligne discrète vers les modèles gratuits utiles au
# dossier de candidature (documents.clicvia.com : arabe à la racine, français sous fr/) et le calcul du salaire net (outils), dans la
# LANGUE DE LA PAGE (§ 73) ; clics comptés « lien-site/concours-<site>-<page> » (§ 90, assets/page.js).
_DOSSIER = [("documents", "demande-d-emploi/", "Demande d'emploi", "مطلب شغل"),
            ("documents", "lettre-de-motivation/", "Lettre de motivation", "رسالة تحفيز"),
            ("documents", "declaration-sur-l-honneur/", "Déclaration sur l'honneur", "تصريح على الشرف"),
            ("outils", "salaire-net/", "Salaire net du poste", "الأجر الصافي للخطة")]


def _adresse_dossier(site, chemin, langue):
    if site == "documents":
        return f"https://documents.clicvia.com/{'fr/' if langue == 'fr' else ''}{chemin}"
    return f"https://{site}.clicvia.com/{'ar/' if langue == 'ar' else ''}{chemin}"


def liens_dossier():
    def un(langue, debut):
        liens = " · ".join(f'<a href="{_adresse_dossier(s, c, langue)}" rel="noopener" data-lien="concours-{s}-{c.strip("/")}">{fr if langue == "fr" else ar}</a>'
                           for s, c, fr, ar in _DOSSIER)
        return f'<p class="liens-dossier" data-l="{langue}">{debut} {liens}</p>'
    return un("fr", "Pour votre dossier (modèles gratuits) :") + un("ar", "لملفّك (نماذج مجانية):")


LIENS_DOSSIER = liens_dossier()


def PC(cle):
    return PCT.marque(cle, ("fr", "ar"), PARCOURS)


# pages communes de clicvia.com (17/11/2026) dans le pied de page (aussi ajoutées par assets/page.js quand le script tourne)
PIED_COMMUN = L('<a href="https://clicvia.com/confidentialite/" rel="noopener">Confidentialité</a> · '
                '<a href="https://clicvia.com/conditions/" rel="noopener">Conditions d’utilisation</a>'.replace("’", "'"),
                '<a href="https://clicvia.com/ar/confidentialite/" rel="noopener">الخصوصية</a> · '
                '<a href="https://clicvia.com/ar/conditions/" rel="noopener">شروط الاستعمال</a>')


def dfr(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def charger(jour):
    d = json.load(open(os.path.join(RACINE, "donnees", "concours.json"), encoding="utf-8"))
    ouverts = [c for c in d["concours"] if not c.get("cloture_candidatures") or c["cloture_candidatures"] >= jour]
    return d, ouverts


ICONE_LIEU = '<svg viewBox="0 0 24 24"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>'
ICONE_LIEN = '<svg viewBox="0 0 24 24"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>'


# Carte de la Tunisie (08/10/2026, demande d'Ahmed : « comme pour les autres sites ») — même dessin qu'Alertes appels
# d'offres : contour simplifié (longitude, latitude) et chef-lieu de chaque gouvernorat ; Grand Tunis un peu écarté.
CONTOUR_TN = [(8.62, 36.94), (9.0, 37.12), (9.2, 37.23), (9.6, 37.33), (9.87, 37.34), (10.05, 37.27), (10.25, 37.18),
              (10.17, 37.0), (10.25, 36.83), (10.33, 36.78), (10.5, 36.7), (10.8, 36.9), (11.0, 37.06), (11.1, 36.87),
              (10.95, 36.65), (10.75, 36.45), (10.58, 36.38), (10.5, 36.08), (10.64, 35.83), (10.83, 35.78), (10.88, 35.66),
              (11.07, 35.5), (11.12, 35.23), (10.95, 34.95), (10.77, 34.73), (10.5, 34.52), (10.07, 34.3), (10.1, 33.88),
              (10.45, 33.6), (10.75, 33.62), (11.12, 33.5), (11.25, 33.3), (11.56, 33.17), (11.48, 32.62), (11.0, 32.35),
              (10.7, 31.98), (10.3, 31.6), (10.15, 31.0), (9.55, 30.23), (9.3, 30.9), (9.05, 31.9), (8.35, 32.5),
              (7.85, 33.2), (7.5, 33.8), (7.75, 34.2), (8.25, 34.65), (8.4, 35.2), (8.3, 35.7), (8.4, 36.0), (8.42, 36.45),
              (8.2, 36.55)]
POSITIONS_TN = {
    "bizerte": (9.62, 37.1), "ariana": (10.08, 37.08), "tunis": (10.55, 36.98), "manouba": (9.72, 36.72),
    "ben-arous": (10.2, 36.6), "nabeul": (10.9, 36.62), "zaghouan": (10.0, 36.2), "beja": (9.08, 36.72),
    "jendouba": (8.72, 36.55), "le-kef": (8.75, 36.1), "siliana": (9.37, 35.95), "kairouan": (9.95, 35.62),
    "sousse": (10.42, 35.9), "monastir": (10.88, 35.62), "mahdia": (10.9, 35.22), "kasserine": (8.85, 35.2),
    "sidi-bouzid": (9.5, 35.0), "sfax": (10.45, 34.8), "gafsa": (8.75, 34.42), "tozeur": (8.13, 33.95),
    "kebili": (8.95, 33.55), "gabes": (9.85, 33.85), "medenine": (10.75, 33.3), "tataouine": (10.15, 32.55),
}


def _proj(lon, lat):
    import math
    return round((lon - 7.3) * 62 * math.cos(math.radians(34)), 1), round((37.5 - lat) * 62, 1)


def carte_tunisie(locaux, racine, actif=""):
    """Une bulle par gouvernorat. Chiffre = concours de SES organismes + concours nationaux (ouverts partout) : demande
    d'Ahmed du 08/10/2026, pour qu'aucun gouvernorat ne paraisse vide. Taille et couleur = concours locaux seulement."""
    dj = _proj(10.9, 33.8)
    contour = "M" + " L".join(f"{x},{y}" for x, y in (_proj(*p) for p in CONTOUR_TN)) + "Z"
    nat = locaux.get("national", 0)
    bulles = []
    for slug, fr, ar in GOUVS:
        x, y = _proj(*POSITIONS_TN[slug])
        n = locaux.get(slug, 0)
        r = round(min(18, 9 + 2.2 * n ** 0.5), 1)
        if slug == actif:
            r = max(r, 12)
        bulles.append(f'<a href="{racine}gouvernorat/{slug}/" class="tn-b{" vide" if not n else ""}{" actif" if slug == actif else ""}" data-gouv="{slug}">'
                      + TITRE_SVG(f"{fr} : {n} + {nat} nationaux", f"{ar}: {n} + {nat} وطنية") + f'<circle cx="{x}" cy="{y}" r="{r}"/>'
                      f'<text x="{x}" y="{y}">{n + nat}</text></a>')
    return (f'<svg class="carte-tn" viewBox="0 0 232 462" role="img" ' + ATTR("aria-label", "Carte de la Tunisie : concours ouverts par gouvernorat, nationaux compris", "خريطة تونس: المناظرات المفتوحة حسب الولاية، مع المناظرات الوطنية") + '>'
            f'<path class="tn-terre" d="{contour}"/><ellipse class="tn-terre" cx="{dj[0]}" cy="{dj[1]}" rx="9" ry="6.5"/>' + "".join(bulles) + "</svg>")


def hero_carte(ouverts, racine, texte, actif=""):
    """Bandeau : texte à gauche, carte de la Tunisie EN HAUT à droite (règle d'Ahmed, comme les annuaires)."""
    locaux = {}
    for c in ouverts:
        locaux[c["gouvernorat"]] = locaux.get(c["gouvernorat"], 0) + 1
    nat = locaux.get("national", 0)
    leg = (L(f"Chiffre = concours du gouvernorat + {nat} concours nationaux, ouverts partout. Bulle pâle : aucun concours local en ce moment. Touchez une bulle.",
             f"الرقم = مناظرات الولاية + {ISO(nat)} مناظرة وطنية مفتوحة في كل مكان. دائرة باهتة: لا مناظرة محلية حاليًا. المس دائرة.") if not actif
           else L(f"Chiffre = concours du gouvernorat + {nat} nationaux. Autres gouvernorats : touchez la carte",
                  f"الرقم = مناظرات الولاية + {ISO(nat)} وطنية. ولايات أخرى: المس الخريطة"))
    return (f'    <div class="hero-grille"><div class="hero-texte">\n{texte}\n    </div>'
            f'<figure class="hero-carte{" petite" if actif else ""}">{carte_tunisie(locaux, racine, actif)}<figcaption>{leg}</figcaption></figure></div>')


TYPES_ACTU = {t[0]: t for t in A.TYPES + [A.AUTRE]}
LIRE_AVIS = L("Lire l'avis sur le portail officiel", "اقرأ البلاغ في البوابة الرسمية")


def charger_actus():
    f = os.path.join(RACINE, "donnees", "actualites.json")
    return json.load(open(f, encoding="utf-8"))["actualites"] if os.path.exists(f) else []


def charger_ministeres():
    """Veille hebdomadaire des sites des ministères (robot/veille_ministeres.py) : (sites de tools/ministeres.json, données)."""
    sites = json.load(open(os.path.join(RACINE, "tools", "ministeres.json"), encoding="utf-8"))["sites"]
    f = os.path.join(RACINE, "donnees", "ministeres.json")
    return sites, (json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {"sites": {}, "annonces": []})


def page_ministeres(v, maj, jour):
    """Page ministeres/ : annonces de concours trouvées sur les sites des ministères, par ministère."""
    sites, d = charger_ministeres()
    lu = d.get("lu_le", "")
    recent = (dt.date.fromisoformat(lu) - dt.timedelta(days=8)).isoformat() if lu else "9999"
    blocs, n_ann, deja = "", 0, set()
    titre_n = lambda t: re.sub(r"[\W_ـ]+", "", A.normal(t) if hasattr(A, "normal") else t).lower()
    for s in sites:
        la = []
        for x in d["annonces"]:
            if x["ministere"] == s["id"] and titre_n(x["titre"]) not in deja and len(la) < 15:
                deja.add(titre_n(x["titre"]))      # même annonce sur deux sites (Intérieur et sa plateforme) : une seule fois
                la.append(x)
        if not la:
            continue
        n_ann += len(la)
        items = ""
        for x in la:
            t = TYPES_ACTU.get(A.type_de(x["titre"]), A.AUTRE)
            neuf = x.get("vu_le") and x["vu_le"] >= recent
            items += (f'<li class="annonce-min"><span class="actu-type">{L(t[1], t[2])}</span>'
                      + (f'<span class="nouveau">{L("Nouveau", "جديد")}</span>' if neuf else "")
                      + f' <a href="{E(x["lien"])}" target="_blank" rel="noopener" dir="auto">{E(x["titre"])}</a></li>')
        blocs += (f'<section class="carte"><h2>{L(E(s["fr"]), s["ar"])}</h2><ul class="liste-annonces">{items}</ul>'
                  f'<p class="note">{L("Source : site officiel", "المصدر: الموقع الرسمي")} <a href="{E(s["url"])}" target="_blank" rel="noopener">{E(s["url"].split("//")[1].strip("/"))}</a></p></section>')
    ok = sum(1 for x in d.get("sites", {}).values() if x.get("statut") == "ok")
    hero = f"""{fil("../", "Sites des ministères", "مواقع الوزارات")}
    <h1>{L("Concours annoncés sur les sites des ministères", "المناظرات المعلنة في مواقع الوزارات")}</h1>
    <p class="intro">{L(f"Chaque semaine, un robot visite les sites officiels de {len(sites)} ministères et relève leurs annonces de concours (ouverture, candidats retenus, convocations, résultats). Dernière visite : {dfr(lu) or '—'}.",
                        f"كل أسبوع، يزور برنامج آلي المواقع الرسمية لـ{ISO(len(sites))} وزارة ويجمع بلاغات المناظرات (فتح، قبول الترشحات، الاستدعاءات، النتائج). آخر زيارة: {ISO(dfr(lu) or '—')}.")}</p>"""
    contenu = f"""<section class="carte"><p class="note">{L(f"{ok} site(s) lus lors de la dernière visite ; les autres ne répondaient pas ou refusent les robots (pas de contournement). Titres repris tels quels avec le lien officiel : lisez toujours l'avis complet sur le site du ministère.",
        f"تمت قراءة {ISO(ok)} موقعًا في آخر زيارة؛ البقية لم تستجب أو ترفض البرامج الآلية (دون تحايل). العناوين كما هي مع الرابط الرسمي: اقرأ دائمًا البلاغ كاملًا في موقع الوزارة.")}</p></section>
{blocs or f'<section class="carte"><p>{L("Première visite des sites des ministères en cours : les annonces apparaîtront ici.", "الزيارة الأولى لمواقع الوزارات جارية: ستظهر البلاغات هنا.")}</p></section>'}
{bouton_alertes("../", "alertes-ministeres")}"""
    return page("ministeres/", "../", "Concours des ministères en Tunisie : annonces sur les sites officiels | Alerte Concours Tunisie",
                f"Annonces de concours publiées sur les sites officiels des ministères tunisiens ({n_ann} annonces), vérifiées chaque semaine : ouverture, convocations, résultats. مناظرات الوزارات.",
                hero, contenu, v, maj)


def actu_html(x, racine):
    t = TYPES_ACTU.get(x["type"], A.AUTRE)
    liens = "".join(f'<a href="{racine}concours/{E(n)}/">{L(f"Concours n° {E(n)}", f"المناظرة عدد {ISO(E(n))}")}</a>'
                    for n in [n for n in x.get("concours", []) if str(n) in FICHES][:6])      # § 72 : jamais de lien vers une fiche retirée
    return (f'<article class="actu actu-{t[0]}"><p class="actu-haut"><span class="actu-type">{L(t[1], t[2])}</span>'
            f'<span class="actu-date">{ISO(dfr(x.get("date")))}</span></p>'
            f'<h3 dir="rtl" lang="ar">{E(x["organisme"])}</h3><p class="actu-resume" dir="rtl" lang="ar">{E(x["resume"])}</p>'
            + (f'<p class="actu-concours">{liens}</p>' if liens else "")
            + f'<a class="actu-lien" href="{E(x["lien"])}" target="_blank" rel="noopener">{LIRE_AVIS}{ICONE_LIEN}</a></article>')


def resultat(c):
    if c.get("source") == "finances":
        return L("sur la plateforme du ministère des Finances", "في منصة وزارة المالية")
    # « اطلاع » (consulter) = résultat publié ; « لم تنشر » (pas encore publié) ou « -- » (rien pour l'instant)
    if "اطلاع" in (c.get("resultat_final") or ""):
        return L("résultats définitifs publiés sur le portail", "النتائج النهائية منشورة في البوابة")
    if "اطلاع" in (c.get("resultat_initial") or ""):
        return L("résultats initiaux publiés sur le portail", "النتائج الأولية منشورة في البوابة")
    return L("pas encore publiés", "لم تنشر بعد")


URL_FINANCES = "https://concours.finances.gov.tn/"


def lien_officiel(c, detail=False):
    """Bouton vers le site officiel où l'on s'inscrit : le portail, ou la plateforme du ministère des Finances (2e source)."""
    if c.get("source") == "finances":
        lien = c.get("lien") if str(c.get("lien") or "").startswith(URL_FINANCES) else URL_FINANCES
        return (f'<a class="officiel" href="{E(lien)}" target="_blank" rel="noopener">'
                + L("Lire l'avis officiel et s'inscrire <small>(concours.finances.gov.tn)</small>", "اقرأ البلاغ الرسمي وترشح <small>(concours.finances.gov.tn)</small>")
                + f'{ICONE_LIEN}</a>')
    t = (L("S'inscrire ou voir le détail sur le portail officiel <small>(concours.gov.tn)</small>", "الترشح أو الاطلاع على التفاصيل في البوابة الرسمية <small>(concours.gov.tn)</small>") if detail
         else L("S'inscrire sur le portail officiel <small>(concours.gov.tn)</small>", "الترشح في البوابة الرسمية <small>(concours.gov.tn)</small>"))
    return f'<a class="officiel" href="{URL_PORTAIL}P1/index5.aspx?id=5" target="_blank" rel="noopener">{t}{ICONE_LIEN}</a>'


def carte(c, racine, jour):
    m, g = M_PAR[c["metier"]], G_PAR[c["gouvernorat"]]
    lim = c.get("cloture_candidatures") or ""
    reste = (dt.date.fromisoformat(lim) - dt.date.fromisoformat(jour)).days if lim else None
    urgent = reste is not None and 0 <= reste < 7
    reste_fr = "voir le portail" if reste is None else "aujourd'hui !" if reste == 0 else "demain !" if reste == 1 else f"dans {reste} jours"
    postes = c.get("postes")
    p_fr = f"{postes} poste{'s' if postes and postes > 1 else ''}" if postes else "voir le portail"
    p_ar = f"{ISO(postes)} {'خطة' if postes == 1 else 'خطط'}" if postes else "انظر البوابة"
    gouv_lien = f'{racine}gouvernorat/{g[0]}/'
    nv = NV.niveau(c.get("grade"))
    nv_html = L(NV.NIVEAUX[nv][0], NV.NIVEAUX[nv][1]) if nv else L("voir l'annonce", "انظر الإعلان")
    return f"""<article class="ao{' urgent' if urgent else ''}" id="c-{E(c['id'])}" data-num="{E(c['id'])}" data-metier="{m[0]}" data-gouv="{g[0]}" data-niveau="{nv or ''}" data-limite="{lim}" data-pub="{E(c.get('vu_le', ''))}">
 <div class="ao-haut"><a class="pastille" href="{racine}metier/{m[0]}/">{L(E(m[1]), m[2])}</a><a class="pastille gouv" href="{gouv_lien}">{ICONE_LIEU}{L(E(g[1]), g[2])}</a><span class="nouveau" hidden>{L("Nouveau", "جديد")}</span><span class="rappel" hidden></span></div>
 <h3 dir="rtl" lang="ar"><a href="{racine}concours/{E(c['id'])}/">{E(c['grade'])}</a></h3>
 <p class="acheteur" dir="rtl" lang="ar">{E(c['organisme'])}</p>
 <div class="ao-infos">
  <div class="limite"><span>{L("Inscription jusqu'au", "آخر أجل للترشح")}</span><b>{L(dfr(lim) or "non indiquée", ISO(dfr(lim)) if lim else "غير مذكور")}</b><small class="reste">{reste_fr}</small></div>
  <div><span>{L("Postes", "عدد الخطط")}</span><b>{L(p_fr, p_ar)}</b></div>
  <div class="niveau"><span>{L("Niveau demandé", "المستوى المطلوب")}</span><b>{nv_html}</b></div>
 </div>
 <p class="ao-type">{L(f"Concours n° {E(c['id'])} · résultats : ", f"المناظرة عدد {ISO(E(c['id']))} · النتائج: ")}{resultat(c)}</p>
 {lien_officiel(c)}
</article>"""


def options(items, tous_fr, tous_ar, compte, total):
    o = [f'<option value="" data-fr="{tous_fr}" data-ar="{tous_ar}">{tous_fr} ({total})</option>']
    for s, fr, ar in items:
        o.append(f'<option value="{s}" data-fr="{E(fr)}" data-ar="{ar}">{E(fr)} ({compte.get(s, 0)})</option>')
    return "\n".join(o)


def comptes(cs):
    cm, cg = {}, {}
    for c in cs:
        cm[c["metier"]] = cm.get(c["metier"], 0) + 1
        cg[c["gouvernorat"]] = cg.get(c["gouvernorat"], 0) + 1
    nat = cg.get("national", 0)
    cg_vis = {s: cg.get(s, 0) + nat for s, _, _ in GOUVS}     # un concours national compte dans chaque gouvernorat
    cg_vis["national"] = nat
    return cm, cg_vis


def filtres(cs, avec_metier=True, avec_gouv=True):
    cm, cg = comptes(cs)
    blocs = [f'<div class="f-q"><label for="f-q">{L("Rechercher", "بحث")}</label>'
             '<input id="f-q" type="search" enterkeyhint="search" autocomplete="off" ' + ATTR("placeholder", "Grade, organisme, ville…", "الخطة، الهيكل، المدينة…") + ' '
             'data-fr="Grade, organisme, ville…" data-ar="الخطة، الهيكل، المدينة…"></div>']
    if avec_metier:
        blocs.append(f'<div><label for="f-metier">{L("Métier", "الاختصاص")}</label><select id="f-metier">'
                     f'{options(METIERS, "Tous les métiers", "كل الاختصاصات", cm, len(cs))}</select></div>')
    if avec_gouv:
        blocs.append(f'<div><label for="f-gouv">{L("Gouvernorat", "الولاية")}</label><select id="f-gouv">'
                     f'{options(GOUVS + [G.NATIONAL], "Tous les gouvernorats", "كل الولايات", cg, len(cs))}</select></div>')
    blocs.append(f'<div class="f-niveau"><label for="f-niveau">{L("Mon diplôme", "شهادتي")}</label><select id="f-niveau">'
                 f'{options_niveau(cs)}</select></div>')
    blocs.append(f'<div class="f-tri"><label for="f-tri">{L("Trier par", "الترتيب حسب")}</label><select id="f-tri">'
                 '<option value="limite" data-fr="Date limite la plus proche" data-ar="أقرب آخر أجل">Date limite la plus proche</option>'
                 '<option value="recent" data-fr="Plus récents d\'abord" data-ar="الأحدث أولاً">Plus récents d\'abord</option></select></div>')
    return f'<section class="carte filtres{"" if avec_metier and avec_gouv else " deux"}">{"".join(blocs)}</section>'


def niveau_fiche(c):
    nv = NV.niveau(c.get("grade"))
    if not nv:
        return L("voir l'annonce officielle", "انظر الإعلان الرسمي")
    fr, ar = NV.NIVEAUX[nv]
    return L(f"{fr} — d'après le grade ; l'annonce officielle fait foi", f"{ar} — حسب الخطة، والإعلان الرسمي هو المرجع")


def options_niveau(cs):
    """08/12/2026 : « Mon diplôme » -> les concours ACCESSIBLES avec ce diplôme (niveau demandé égal ou plus bas ; niveau inconnu = pas montré)."""
    rangs = list(reversed(NV.NIVEAUX))                     # du plus bas au plus haut
    nvs = [NV.niveau(c.get("grade")) for c in cs]
    o = [f'<option value="" data-fr="Tous les niveaux" data-ar="كل المستويات">Tous les niveaux ({len(cs)})</option>']
    for i, code in enumerate(rangs):
        n = sum(1 for x in nvs if x and rangs.index(x) <= i)
        fr, ar = NV.NIVEAUX[code]
        o.append(f'<option value="{code}" data-fr="{E(fr)}" data-ar="{ar}">{E(fr)} ({n})</option>')
    return chr(10).join(o)


def titre70(long, court):
    """SEO (08/11/2026) : Google coupe les titres vers 60-70 caractères -> version courte si la longue dépasse."""
    return long if len(long) <= 70 else court


def liste_html(cs, racine, jour, vide_fr, vide_ar):
    n = len(cs)
    # SEO (08/11/2026) : un h2 au-dessus des cartes (h3) : aucun niveau de titre sauté après le h1
    return f"""<h2 class="titre-section titre-liste">{L("Les concours ouverts", "المناظرات المفتوحة")}</h2>
<p class="compte" id="compte" aria-live="polite"><span>{n} concours ouvert{'s' if n > 1 else ''}</span></p>
<div class="liste" id="liste">
{chr(10).join(carte(c, racine, jour) for c in cs)}
</div>
<button type="button" class="plus" id="plus" hidden>Afficher plus</button>
<p class="par-choix" id="par-choix" hidden><span>{L("Afficher par page :", "عدد المناظرات في الصفحة:")}</span><button type="button" data-par="5" aria-pressed="true">5</button><button type="button" data-par="10" aria-pressed="false">10</button><button type="button" data-par="20" aria-pressed="false">20</button></p>
<p class="carte vide" id="vide"{' hidden' if cs else ''}>{L(vide_fr, vide_ar)}</p>"""


def metier_vide_html(s, fr, ar, ouverts, cm, racine):
    """VS.4 (18/10/2026) : page d'un métier SANS concours ouvert aujourd'hui -> message utile (alerte, tous les concours,
    métiers qui ont des concours ouverts) au lieu de « 0 concours ouvert ». La page est aussi « noindex » et absente du plan du site."""
    autres = sorted([x for x in METIERS if x[0] != s and cm.get(x[0], 0)], key=lambda x: -cm[x[0]])[:4]
    n = len(ouverts)
    liens = "".join(f'<a class="btn" href="{racine}metier/{m}/">{L(E(mfr), mar)} ({cm[m]})</a> ' for m, mfr, mar in autres)
    return f"""<section class="carte metier-vide" id="metier-vide">
<h2>{L(f"Aucun concours « {E(fr)} » ouvert aujourd'hui", f"لا توجد مناظرة «{ar}» مفتوحة اليوم")}</h2>
<p>{L(f"De nouveaux concours sont publiés chaque semaine. Recevez une alerte sur Telegram dès qu'un concours « {E(fr)} » s'ouvre dans votre gouvernorat.",
       f"تُنشر مناظرات جديدة كل أسبوع. تلقَّ تنبيهًا على تيليغرام فور فتح مناظرة «{ar}» في ولايتك.")}</p>
<p><a class="btn" id="vide-alertes" href="{racine}{E(_params(metier=s))}" data-clic="alertes-metier">{L("M'alerter dès qu'un concours s'ouvre", "نبّهني عند فتح مناظرة")}</a>
<a class="btn" id="vide-tous" href="{racine}#liste">{L(f"Voir les {n} concours ouverts (tous les métiers)", f"شاهد {ISO(n)} مناظرة مفتوحة (كل الاختصاصات)")}</a></p>
{f'<p>{L("Métiers qui ont des concours ouverts :", "اختصاصات فيها مناظرات مفتوحة:")}</p><p class="liens-proches">{liens}</p>' if liens else ""}
</section>"""


def grille(items, racine, dossier, compte, ident):
    liens = []
    for s, fr, ar in items:
        n = compte.get(s, 0)
        liens.append(f'<a href="{racine}{dossier}/{s}/"{" class=" + chr(34) + "zero" + chr(34) if not n else ""}><span>{L(E(fr), ar)}</span><span class="n">{n}</span></a>')
    return f'<div class="grille" id="{ident}">{"".join(liens)}</div>'


AVIS = """<section class="carte avis" id="avis" aria-labelledby="avis-titre">
  <h2 id="avis-titre"><span data-l="fr">Votre avis</span><span data-l="ar">رأيك يهمّنا</span></h2>
  <p class="avis-intro"><span data-l="fr">Une remarque, une erreur, une idée ? Écrivez-nous : chaque message est lu.</span><span data-l="ar">ملاحظة، خطأ، فكرة؟ اكتب لنا: كل رسالة تُقرأ.</span></p>
  <form id="avis-form" action="https://formspree.io/f/mwlpakqj" method="POST">
    <fieldset>
      <legend><span data-l="fr">Votre note (facultatif)</span><span data-l="ar">تقييمك (اختياري)</span></legend>
      <div class="avis-notes">
        <label><input type="radio" name="note" value="😀 Très bien"><span class="emoji" aria-hidden="true">😀</span><span class="avis-cache"><span data-l="fr">Très bien</span><span data-l="ar">ممتاز</span></span></label>
        <label><input type="radio" name="note" value="🙂 Bien"><span class="emoji" aria-hidden="true">🙂</span><span class="avis-cache"><span data-l="fr">Bien</span><span data-l="ar">جيد</span></span></label>
        <label><input type="radio" name="note" value="😐 Moyen"><span class="emoji" aria-hidden="true">😐</span><span class="avis-cache"><span data-l="fr">Moyen</span><span data-l="ar">متوسط</span></span></label>
        <label><input type="radio" name="note" value="🙁 Pas bien"><span class="emoji" aria-hidden="true">🙁</span><span class="avis-cache"><span data-l="fr">Pas bien</span><span data-l="ar">سيئ</span></span></label>
      </div>
    </fieldset>
    <label class="avis-etiquette" for="avis-message"><span data-l="fr">Votre message</span><span data-l="ar">رسالتك</span></label>
    <textarea id="avis-message" name="message" required maxlength="1000" rows="4" data-ph-fr="Ce qui vous plaît, ce qui manque, une erreur à corriger…" data-ph-ar="ما يعجبك، ما ينقص، خطأ يجب تصحيحه…"></textarea>
    <span class="avis-compte" id="avis-compte" aria-live="off">0 / 1000</span>
    <label class="avis-etiquette" for="avis-email"><span data-l="fr">Votre e-mail (obligatoire, pour vous répondre)</span><span data-l="ar">بريدك الإلكتروني (إجباري، للرد عليك)</span></label>
    <input type="email" id="avis-email" name="email" autocomplete="email" required maxlength="200" data-ph-fr="nom@example.com" data-ph-ar="nom@example.com">
    <input type="hidden" name="site" value="Alerte Concours Tunisie">
    <input type="hidden" name="page" value="">
    <input type="hidden" name="_subject" value="Avis — Alerte Concours Tunisie">
    <input type="text" name="_gotcha" class="avis-piege" tabindex="-1" autocomplete="off" aria-hidden="true">
    <div class="avis-actions">
      <button type="submit" class="avis-envoyer"><span data-l="fr">Envoyer</span><span data-l="ar">إرسال</span></button>
      <span id="avis-status" role="status" aria-live="polite"></span>
    </div>
    <p class="avis-mention"><span data-l="fr">Votre avis est envoyé au créateur du site. Rien n&#39;est envoyé sans clic sur « Envoyer ».</span><span data-l="ar">يُرسل رأيك إلى صاحب الموقع. لا يُرسل أي شيء دون الضغط على «إرسال».</span></p>
  </form>
</section>"""


def titre_seo(t, maxi=60):
    """SEO : titre français <= 60 caractères sans « … » (LANGUES.LIENS 10/12/2026 : robot/langues.py titre_seo ; avant 70 avec « … »).
    Le suffixe « | Alerte Concours Tunisie » saute s'il fait dépasser, puis coupe propre à un séparateur ou à un mot entier."""
    return LG.titre_seo(t, maxi)


def desc_seo(d, maxi=155):
    """Description <= 155 caractères, sans « … » (LANGUES.LIENS 10/12/2026, robot/langues.py desc_seo ; avant 165)."""
    return LG.desc_seo(d, maxi)


DESC_AR = {}      # description arabe propre à une page (chemin -> texte), lue par robot/langues.py pour la page ar/<chemin> (08/11/2026)


# ---- clicvia-ds (§ 91, lot 2 du 17/12/2026) : design system COMMUN de tous les sites Clicvia (outils communs/design-system/ de
# projets-ahmed, copié TEL QUEL dans assets/clicvia-ds/ par synchroniser.py, jamais modifié ici). Police hébergée dans le site
# (plus de Google Fonts : page + CSP font-src 'self'), module chargé AVANT style.css (même ?v=), <html class="ds">, pied signé Clicvia.
# Une page arabe précharge Noto Kufi Arabic au lieu de Figtree.
def tete_ds(racine, v, police="figtree-latin"):
    return (f'<!-- clicvia-ds (§ 91) : design system commun de tous les sites Clicvia, police hébergée dans le site -->\n'
            f'<link rel="preload" href="{racine}assets/clicvia-ds/fonts/{police}.woff2" as="font" type="font/woff2" crossorigin>\n'
            f'<script defer src="{racine}assets/clicvia-ds/theme.js?v={v}"></script>'   # § 100 : chargé en différé, donc placé avant
            f'<link rel="stylesheet" href="{racine}assets/clicvia-ds/clicvia-ds.css?v={v}">')


def brancher_ds(h):
    """Page DÉJÀ sur le disque (ancienne page jamais refaite) : même en-tête clicvia-ds que les pages du jour (idempotent)."""
    m = re.search(r'<link rel="stylesheet" href="([^"]*)assets/style\.css\?v=([0-9a-f]+)">', h)
    if not m:
        return h
    if "clicvia-ds.css" not in h:
        t = tete_ds(m.group(1), m.group(2), "noto-kufi-arabic" if re.search(r'<html lang="ar"', h) else "figtree-latin")
        h = h.replace(m.group(0), t + "\n" + m.group(0), 1)
    h = re.sub(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">(<link rel="preconnect" href="https://fonts\.gstatic\.com" crossorigin>)?\n?', "", h)
    h = re.sub(r'<link href="https://fonts\.googleapis\.com/css2[^"]*" rel="stylesheet">\n?', "", h)
    h = h.replace(" https://fonts.googleapis.com", "").replace(" https://fonts.gstatic.com", "")
    h = re.sub(r"<html ([^>]*)>", lambda x: x.group(0) if 'class="ds"' in x.group(1) else f'<html {x.group(1)} class="ds">', h, count=1)
    if 'name="color-scheme"' not in h:
        h = re.sub(r'<meta name="theme-color" content="(#[0-9A-Fa-f]{6})">',
                   lambda x: f'<meta name="color-scheme" content="light dark">\n<meta name="theme-color" content="{x.group(1)}" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0A111A" media="(prefers-color-scheme: dark)">', h, count=1)
    return h.replace('<footer id="pied">', '<footer id="pied" class="ds-pied">', 1)


def brancher_ds_disque(racine):
    """Toutes les pages du disque (anciennes pages comprises) : clicvia-ds. Renvoie le nombre de pages changées."""
    n = 0
    for dossier, sous, fichiers in os.walk(racine):
        sous[:] = [x for x in sous if x not in ("node_modules", ".git", "donnees", "tools", "robot")]
        for f in fichiers:
            if f.endswith(".html"):
                c = os.path.join(dossier, f)
                h0 = open(c, encoding="utf-8").read()
                h = brancher_ds(h0)
                if h != h0:
                    open(c, "w", encoding="utf-8", newline="\n").write(h)
                    n += 1
    return n

def page(chemin, racine, titre, description, hero, contenu, v, maj, jsonld="", scripts=(), og_image="assets/og-image-v2.jpg", og_type="website", indexer=True):
    titre, description = titre_seo(titre), desc_seo(sans_arabe_final(description))
    canon = URL_SITE + chemin
    desc_ar = DESC_AR.get(chemin)
    meta_ar = f'\n<meta name="description-ar" content="{E(desc_ar)}">' if desc_ar else ""
    return f"""<!doctype html>
<html lang="fr" dir="ltr" translate="no" data-racine="{racine}" class="ds">
<head>
<meta charset="utf-8">
<meta name="google" content="notranslate">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="robots" content="{'noai, noimageai' if indexer else 'noindex, follow, noai, noimageai'}">
<title>{E(titre)}</title>
<meta name="description" content="{E(description)}">{meta_ar}
<link rel="canonical" href="{canon}">
<link rel="icon" href="{racine}assets/logo.svg" type="image/svg+xml">
<link rel="icon" href="{racine}favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="{racine}assets/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Alerte Concours">
<link rel="manifest" href="{racine}manifest.webmanifest">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#1F6B60" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0A111A" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="{E(titre.split(' | ')[0])}">
<meta property="og:description" content="{E(description)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{URL_SITE}{og_image}">
<meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="fr_FR"><meta property="og:locale:alternate" content="ar_AR">
<meta name="twitter:card" content="summary_large_image">
{tete_ds(racine, v)}
<link rel="stylesheet" href="{racine}assets/style.css?v={v}">
{jsonld}<script src="{racine}assets/page.js?v={v}"></script>
<script src="{racine}assets/moteur-commun.js?v={v}"></script>
<script src="{racine}assets/son.js?v={v}"></script>
<script src="{racine}assets/app.js?v={v}"></script>
<script src="{racine}assets/avis.js?v={v}"></script>
{"".join(f'<script src="{racine}assets/{x}?v={v}"></script>'+chr(10) for x in scripts)}</head>
<body data-maj="{maj}" data-maj-texte="{dfr(maj)}" data-panne="0">
<header class="entete" id="entete"></header>
<section class="hero">
  <div class="wrap">
{hero}
    <span class="maj">{L("Mis à jour le", "تحيين")}&nbsp;{ISO(dfr(maj)) if maj else '—'}</span>
  </div>
</section>
<main class="wrap chevauche">
<div class="alerte-panne" id="alerte-panne" role="status"></div>
{contenu}
</main>
<footer id="pied" class="ds-pied"><div class="wrap"><p>{L("Sources : portail officiel des concours publics (concours.gov.tn) et plateforme des concours du ministère des Finances (concours.finances.gov.tn) · © 2026 Alerte Concours Tunisie — tous droits réservés.", "المصادر: البوابة الرسمية للمناظرات العمومية (concours.gov.tn) ومنصة مناظرات وزارة المالية (concours.finances.gov.tn) · © 2026 تنبيه المناظرات تونس — جميع الحقوق محفوظة.")}</p>
<p>{PIED_COMMUN}</p></div></footer>
<script data-goatcounter="{COMPTEUR}/count" async src="https://gc.zgo.at/count.js"></script>
</body>
</html>
"""


def fil(racine, fr, ar):
    return f'    <p class="fil"><a href="{racine}">{L("Accueil", "الرئيسية")}</a> › {L(fr, ar)}</p>'


GUIDE = [
    ("Créer votre compte", "أنشئ حسابك",
     "Sur www.concours.gov.tn, choisissez « Nouvelle inscription » dans l'espace « Demandeur d'emploi ». Votre identifiant est le numéro de votre carte d'identité nationale (8 chiffres) ; choisissez un mot de passe.",
     "في موقع www.concours.gov.tn، اختر « تسجيل جديد » في « فضاء طالب شغل ». المعرّف هو رقم بطاقة التعريف الوطنية (8 أرقام)، ثم اختر كلمة عبور."),
    ("Compléter votre profil", "أكمل معطياتك",
     "Après la première connexion, remplissez vos informations (diplômes, spécialité, coordonnées) et enregistrez.",
     "بعد أول دخول، عمّر معطياتك (الشهائد، الاختصاص، وسائل الاتصال) ثم سجّلها."),
    ("Trouver le concours", "ابحث عن المناظرة",
     "Cherchez par organisme, nom du concours ou spécialité. Lisez les détails : conditions, pièces demandées et dates. Vous pouvez imprimer les détails.",
     "ابحث حسب الوزارة أو الهيكل أو اسم المناظرة أو الاختصاص. اطّلع على التفاصيل: الشروط والوثائق المطلوبة والآجال. يمكنك طباعة التفاصيل."),
    ("Déposer votre candidature", "قدّم ترشحك",
     "Choisissez « Postuler », vérifiez puis confirmez. Imprimez et gardez votre demande de candidature : vous pouvez la réimprimer plus tard. Certains organismes demandent aussi une inscription sur leur propre site : suivez toujours l'avis officiel.",
     "اختر « الترشح »، تثبّت ثم أكّد. اطبع مطلب الترشح واحتفظ به، ويمكنك إعادة طباعته لاحقًا. بعض الهياكل تطلب أيضًا تسجيلًا في موقعها الخاص: اتبع دائمًا البلاغ الرسمي."),
    ("Suivre les résultats", "تابع النتائج",
     "Les résultats (liste initiale puis définitive) sont publiés sur le portail, dans la ligne du concours.",
     "تُنشر النتائج (القائمة الأولية ثم النهائية) في البوابة، في سطر المناظرة."),
]


# ------------------------------------------------------------ Alertes concours (abonnement Telegram, 08/10/2026)
# Repris d'Alertes appels d'offres (même paiement en 3 étapes, même formulaire Formspree, même robot Telegram privé).
# Les abonnés (nom, téléphone, Telegram) ne sont JAMAIS dans ce dépôt public : dépôt privé « concours-abonnes ».
ABO = {
    "prix_3mois": 15, "prix_an": 39, "rappel_jours": 3,     # plus d'essai gratuit depuis le 20/10/2026 (décision d'Ahmed)
    "numero": "24 321 390",                         # D17, izi, Flouci, Wafacash
    "whatsapp": "21624321390",                      # preuve de paiement
    "paiements": ["D17", "izi", "Flouci", "Wafacash"],
    "formspree": "https://formspree.io/f/mwlpakqj",
    "robot": "AlerteConcoursTunisieBot",            # robot Telegram créé par Ahmed le 08/10/2026 (jeton dans le dépôt privé concours-abonnes)
}
# Bouton « J'ai payé : envoyer la capture du reçu » et phrase « Sans capture… » : textes communs (PC) ; le message WhatsApp (avec le prix, le code,
# la formule et le nom) est écrit par le module commun (assets/pass-commun.js) : le lien de la page n'a pas de texte écrit à la main.
ICONE_CLOCHE = '<svg viewBox="0 0 24 24"><path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.8 1.8H4.2z"/><path d="M10 20.5a2 2 0 0 0 4 0"/></svg>'
ICONE_WA = '<svg viewBox="0 0 24 24"><path d="M4 20l1.3-4A8 8 0 1 1 8.4 19z"/><path d="M9 8.6c0 3.4 2.9 6.4 6.4 6.4l1-1.4-2-1-1 .9c-1-.4-2.1-1.5-2.5-2.5l.9-1-1-2z"/></svg>'
# Étape de paiement COMMUNE (30/11/2026, règle § 74) : D17, izi, Flouci, Wafacash, « ? », cases jaunes… écrite par etape_paiement du module
# commun (assets/pass-commun.js, bloc PAIEMENT) : jamais ici. Seuls le montant et le motif « avant commande » sont propres au site.
PAIEMENT = PCT.lire_paiement(os.path.join(RACINE, "assets", "pass-commun.js"))

def prix_abo():
    m, a = ABO["prix_3mois"], ABO["prix_an"]
    return L(f"{m} DT / 3 mois <small>ou {a} DT / an</small>",
             f"{ISO(m)} دينار / ⁦3⁩ أشهر <small>أو {ISO(a)} دينار / سنة</small>")


def lien_preuve(ident="abo-preuve"):
    url = f"https://wa.me/{ABO['whatsapp']}"
    return (f'<a class="btn-wa" id="{ident}" href="{E(url)}" target="_blank" rel="noopener">{ICONE_WA}'
            + PC("boutonPreuve") + '</a><p class="petit sans-capture">' + PC("sansCaptureAlertes") + "</p>")


def liste_paiements(racine, avec_code=False):
    """Étape de paiement commune (module). avec_code : page d'une commande (le motif = le code, rempli par le module dans data-code)."""
    motif = None if avec_code else L('votre code personnel (donné à l’inscription)', 'رمزك الشخصي (يُعطى عند التسجيل)')
    return PCT.etape_paiement(PARCOURS, PAIEMENT, ("fr", "ar"), racine, prix_abo(), motif)

# Parcours commun des Pass (règle commune § 70, 25/11/2026) : textes de la page « Dernière étape » et du bandeau « commande en attente »
PHRASE_CODE = PC("phraseCode")
# « reçu aussi par e-mail » : montrée seulement si emailAuto: true dans assets/pass-reglages.js (attribut hidden + data-email-auto)
PHRASE_EMAIL = PC("phraseEmail")
FILET = PC("filet")


def texte_telegram(robot):
    if robot:
        lien = f'<a href="https://t.me/{E(robot)}" target="_blank" rel="noopener"><bdi dir="ltr">@{E(robot)}</bdi></a>'
        return L(f"Ouvrez notre robot {lien} dans Telegram et envoyez <b>/start</b> suivi de votre code "
                 "(exemple : <code>/start AB12CD</code>). Le code vous est donné à l'activation.",
                 f"افتح برنامجنا {lien} في تيليغرام وأرسل <b><bdi dir=\"ltr\">/start</bdi></b> متبوعًا برمزك "
                 "(مثال: <code dir=\"ltr\">/start AB12CD</code>). يُعطى لك الرمز عند التفعيل.")
    return L("Le lien Telegram vous est envoyé à l'activation, avec votre code personnel : il suffira d'ouvrir notre robot "
             "et d'envoyer <b>/start</b> suivi de votre code.",
             "يُرسل إليك رابط تيليغرام عند التفعيل مع رمزك الشخصي: يكفي أن تفتح برنامجنا وترسل "
             "<b><bdi dir=\"ltr\">/start</bdi></b> متبوعًا برمزك.")


def bouton_alertes(racine, clic="alertes-entete", **choix):
    """Gros bouton doré (comme Alertes appels d'offres) -> page alertes/ (inscription). Clic compté dans GoatCounter
    (28/11/2026, règle commune § 71.2) : `clic` = endroit (alertes-accueil, alertes-actualites… ; alertes-entete sur les fiches,
    métiers et gouvernorats, qui ont déjà leur encadré compté à part)."""
    titre = L("Alertes concours : votre métier et votre gouvernorat chaque matin sur Telegram", "تنبيهات المناظرات: اختصاصك وولايتك كل صباح على تيليغرام")
    sous = L(f"Suivi des convocations et résultats · {ABO['prix_3mois']} DT / 3 mois",
             f"متابعة الاستدعاءات والنتائج · {ISO(ABO['prix_3mois'])} دينار / ⁦3⁩ أشهر")
    # 10/12/2026 (oui d'Ahmed, frein 1 de CE.FORMULAIRES) : sur une page de gouvernorat, de métier ou une fiche, le gros bouton ouvre
    # alertes/ avec les choix de la page DÉJÀ cochés (comme l'encadré de la page) : choix = metier=…, gouv=… (gouv « national » ignoré).
    cible = _params(**choix) if any(choix.values()) else "alertes/"
    if cible == "alertes/#inscription":
        cible = "alertes/"
    return (f'<a class="btn-pro-grand" id="btn-alertes" href="{racine}{E(cible)}" data-clic="{clic}">{ICONE_CLOCHE}'
            f'<span>{titre}<small>{sous}</small></span></a>')



def _params(**kv):
    """Adresse de la page alertes/ avec les choix déjà cochés (25/11/2026) : seules les vraies clés (métier, gouvernorat, n°) passent."""
    q = []
    if kv.get("suivi") and re.fullmatch(r"\d{1,6}", str(kv["suivi"])):
        q.append(f"suivi={kv['suivi']}")
    if kv.get("metier") in M_PAR:
        q.append(f"metier={kv['metier']}")
    if kv.get("gouv") in G_PAR and kv["gouv"] != "national":     # concours national : pas de gouvernorat (les nationaux sont toujours inclus)
        q.append(f"gouv={kv['gouv']}")
    return "alertes/" + ("?" + "&".join(q) if q else "") + "#inscription"


def encadre_alertes(racine, texte_fr, texte_ar, params, clic, rappel=""):
    """Encadré « 🔔 … » vers les alertes PAYANTES (25/11/2026, demande d'Ahmed, « pas de gratuité ») : fiches de concours, pages
    métier et gouvernorat. Le clic est compté dans GoatCounter par assets/page.js (attribut data-clic). Marqueurs de commentaire :
    les anciennes fiches (plus dans les données) reçoivent le même encadré (ajouter_encadre_anciennes())."""
    prix = L(f"Alertes + Suivi sur Telegram : {ABO['prix_3mois']}\u00a0DT / 3\u00a0mois ou {ABO['prix_an']}\u00a0DT / an.",
             f"التنبيهات + المتابعة على تيليغرام: {ISO(ABO['prix_3mois'])} دينار / {ISO(3)} أشهر أو {ISO(ABO['prix_an'])} دينار / سنة.")
    return (f'<!--encadre-alertes--><section class="carte encadre-alertes" id="encadre-alertes">'
            f'<p class="encadre-texte"><span class="cloche-vibre" aria-hidden="true">🔔</span> {L(texte_fr, texte_ar)}</p>'
            f'<p class="encadre-boutons"><a class="btn" id="encadre-btn" href="{racine}{E(params)}" data-clic="{clic}">{L("Recevoir ces alertes", "تلقَّ هذه التنبيهات")}</a></p>'
            f'<p class="encadre-prix">{prix}</p>{rappel}</section><!--/encadre-alertes-->')


def encadre_fiche(c, jour, racine="../../"):
    """Encadré d'une fiche de concours : métier + gouvernorat du concours ; bouton « Me rappeler la date limite » seulement si
    l'inscription se termine dans PLUS de 3 jours (le rappel part 3 jours avant : jamais une promesse impossible à tenir)."""
    m, g = M_PAR.get(c["metier"], R.AUTRE), G_PAR.get(c["gouvernorat"], G.NATIONAL)
    quoi_fr = f"un concours «\u00a0{E(m[1])}\u00a0»" if m[0] != "autre" else "un concours"
    quoi_ar = f"أي مناظرة «{m[2]}»" if m[0] != "autre" else "أي مناظرة"
    if g[0] == "national":
        fr = f"Ne ratez plus {quoi_fr} : recevez-les chaque matin sur Telegram (les concours nationaux sont toujours compris, quel que soit votre gouvernorat)."
        ar = f"لا تفوّت {quoi_ar}: تصلك كل صباح على تيليغرام (المناظرات الوطنية مضمّنة دائمًا، مهما كانت ولايتك)."
    else:
        fr = f"Ne ratez plus {quoi_fr} à {E(g[1])} : recevez-les chaque matin sur Telegram."
        ar = f"لا تفوّت {quoi_ar} في ولاية {g[2]}: تصلك كل صباح على تيليغرام."
    lim = c.get("cloture_candidatures") or ""
    rappel = ""
    if lim and (dt.date.fromisoformat(lim) - dt.date.fromisoformat(jour)).days > ABO["rappel_jours"]:
        rj = ABO["rappel_jours"]
        rappel = (f'<p class="encadre-rappel" data-rappel-limite="{lim}"><a class="btn-clair" id="rappel-btn" href="{racine}{E(_params(suivi=c["id"], metier=m[0], gouv=g[0]))}" data-clic="rappel-date">'
                  f'{L("Me rappeler la date limite", "ذكّرني بآخر أجل")}</a>'
                  f'<small>{L(f"Avec les alertes : rappel sur Telegram {rj}" + chr(160) + f"jours avant le {dfr(lim)}, puis le suivi de ce concours (convocations, résultats).", f"مع التنبيهات: تذكير على تيليغرام قبل {ISO(dfr(lim))} بـ{ISO(rj)} أيام، ثم متابعة هذه المناظرة (الاستدعاءات، النتائج).")}</small></p>')
    return encadre_alertes(racine, fr, ar, _params(metier=m[0], gouv=g[0]), "alertes-fiche", rappel)


PERIME_JOURS = 60


def fiche_perimee(lim, fin, jour):
    """Plan Google B.1 (25/11/2026) : fiche de concours MAIGRE = inscriptions closes depuis plus de 60 jours ET concours terminé depuis plus
    de 60 jours (ou date de fin inconnue). Elle reste en ligne pour le visiteur, mais en noindex et hors du plan du site. En cas de doute
    (date de clôture inconnue), la fiche reste indexée."""
    borne = (dt.date.fromisoformat(jour) - dt.timedelta(days=PERIME_JOURS)).isoformat()
    return bool(lim) and lim < borne and (not fin or fin < borne)


def _date_apres(h, etiquettes):
    """Date (AAAA-MM-JJ) écrite dans la ligne du tableau d'une fiche qui porte cette étiquette ; "" si vide, None si pas de ligne."""
    for e in etiquettes:
        i = h.find(e)
        if i >= 0:
            m = re.search(r"(\d{2})/(\d{2})/(\d{4})", h[i:i + 400].split("</tr>")[0])
            return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""
    return None


FICHES = set()   # § 72 (27/11/2026) : numéros des fiches de concours EN LIGNE après ce passage (liens des actualités limités à elles)


def perimee_html(h, jour):
    """Fiche déjà écrite : périmée d'après les dates de son tableau (pas de ligne de date = jamais périmée, en cas de doute on garde)."""
    lim = _date_apres(h, ("Clôture des candidatures", "آخر أجل للترشح"))
    fin = _date_apres(h, ("Clôture du concours", "ختم المناظرة"))
    return lim is not None and fiche_perimee(lim, fin, jour)


def fiches_gardees(d, jour):
    """Règle commune § 72 (27/11/2026, Ahmed : « tous les sites doivent gérer de la même manière les pages terminées ») : une fiche
    terminée (inscriptions ET concours finis depuis plus de 60 jours, les résultats sont alors publiés) est RETIRÉE, comme une conférence
    passée : hors du plan du site, aucun lien vers elle ; la page 404 commune guide le visiteur. Renvoie les numéros des fiches gardées."""
    ids = {str(c["id"]) for c in d["concours"]}
    garde = {str(c["id"]) for c in d["concours"] if not fiche_perimee(c.get("cloture_candidatures") or "", c.get("cloture_concours") or "", jour)}
    dossier = os.path.join(RACINE, "concours")
    for num in (os.listdir(dossier) if os.path.isdir(dossier) else []):
        f = os.path.join(dossier, num, "index.html")
        if num not in ids and os.path.exists(f) and not perimee_html(open(f, encoding="utf-8").read(), jour):
            garde.add(num)
    return garde


def retirer_fiches_terminees(garde):
    """Supprime les dossiers concours/<n>/ et ar/concours/<n>/ des fiches terminées (§ 72). Renvoie le nombre de fiches retirées."""
    n = 0
    for pref in ("", "ar/"):
        dossier = os.path.join(RACINE, pref + "concours")
        for num in (os.listdir(dossier) if os.path.isdir(dossier) else []):
            if num not in garde and os.path.isdir(os.path.join(dossier, num)):
                shutil.rmtree(os.path.join(dossier, num), ignore_errors=True)
                n += 1 if not pref else 0
    return n


def delier_fiches_retirees(garde):
    """§ 72 : les anciennes fiches (jamais refaites) gardent des liens « Concours n° … » vers des fiches retirées (visiteur simulé du
    27/11/2026 : 36 liens morts) -> ces liens sont enlevés. Renvoie le nombre de pages corrigées."""
    lien = re.compile(r'<a href="((?:\.\./)*)concours/(\d+)/">(.*?)</a>', re.S)
    n = 0
    for pref in ("", "ar/"):
        dossier = os.path.join(RACINE, pref + "concours")
        for num in (os.listdir(dossier) if os.path.isdir(dossier) else []):
            f = os.path.join(dossier, num, "index.html")
            if not os.path.exists(f):
                continue
            h0 = open(f, encoding="utf-8").read()
            h = lien.sub(lambda m: m.group(0) if m.group(2) in garde else "", h0)
            if h != h0:
                open(f, "w", encoding="utf-8", newline="\n").write(h)
                n += 1
    return n


def noindex_si_perimee(h, jour):
    """Ancienne fiche (plus dans les données) : noindex si elle est périmée d'après les dates de son tableau."""
    lim = _date_apres(h, ("Clôture des candidatures", "آخر أجل للترشح"))
    fin = _date_apres(h, ("Clôture du concours", "ختم المناظرة"))
    if lim is None or not fiche_perimee(lim, fin, jour):
        return h
    return h.replace('<meta name="robots" content="noai, noimageai">', '<meta name="robots" content="noindex, follow, noai, noimageai">', 1)


def caches_anciennes(ids_du_jour):
    """§ 73 (28/11/2026) : anciennes fiches de concours (jamais refaites) dont la description française finissait par un mot-clé arabe
    (« … مناظرة. ») : description et og:description passées par sans_arabe_final(), comme les pages du jour."""
    n = 0
    dossier = os.path.join(RACINE, "concours")
    for num in (os.listdir(dossier) if os.path.isdir(dossier) else []):
        f = os.path.join(dossier, num, "index.html")
        if num in ids_du_jour or not os.path.exists(f):
            continue
        h0 = open(f, encoding="utf-8").read()
        def meta(m):
            return m.group(1) + E(sans_arabe_final(html.unescape(m.group(2)))) + '"'
        h = re.sub(r'(<meta (?:name="description"|property="og:description") content=")([^"]*)"', meta, h0)
        if h != h0:
            open(f, "w", encoding="utf-8", newline="\n").write(h)
            n += 1
    return n


def ajouter_encadre_anciennes(ids_du_jour, jour, v):
    """Anciennes fiches de concours (plus dans les données, jamais refaites) : on y met (ou remplace) le même encadré, d'après le
    métier et le gouvernorat écrits dans leur tableau. Concours clos : jamais de bouton « Me rappeler la date limite »."""
    n = 0
    for pref, garder in (("", "fr"), ("ar/", "ar")):
        dossier = os.path.join(RACINE, pref + "concours")
        for num in (os.listdir(dossier) if os.path.isdir(dossier) else []):
            f = os.path.join(dossier, num, "index.html")
            if num in ids_du_jour or num not in FICHES or not os.path.exists(f):
                continue
            h0 = open(f, encoding="utf-8").read()
            h = noindex_si_perimee(h0, jour)          # 25/11/2026 (plan Google B.1) : vieille fiche périmée = noindex
            # 28/11/2026 (§ 71.2) : gros bouton doré des vieilles fiches compté comme celui des fiches du jour
            h = re.sub(r'(id="btn-alertes" href="\.\./\.\./alertes/")(>)', r'\1 data-clic="alertes-entete"\2', h)
            mm = re.search(r'href="\.\./\.\./metier/([a-z-]+)/"', h)
            mg = re.search(r'href="\.\./\.\./gouvernorat/([a-z-]+)/"', h)
            ancre = '<div class="alerte-panne" id="alerte-panne" role="status"></div>\n'
            if not (mm and mg and mm.group(1) in M_PAR and mg.group(1) in G_PAR and ancre in h):
                if h != h0:
                    open(f, "w", encoding="utf-8", newline="\n").write(h)
                    n += 1
                continue
            # 10/12/2026 (frein 1) : gros bouton doré des vieilles fiches -> alertes/ avec le métier et le gouvernorat déjà cochés
            h = re.sub(r'(id="btn-alertes" href=")\.\./\.\./alertes/[^"]*(")',
                       lambda x: x.group(1) + "../../" + E(_params(metier=mm.group(1), gouv=mg.group(1))) + x.group(2), h)
            bloc = LG.retirer_langue(encadre_fiche({"id": num, "metier": mm.group(1), "gouvernorat": mg.group(1)}, jour), "ar" if garder == "fr" else "fr")
            neuf = re.sub(r"<!--encadre-alertes-->.*?<!--/encadre-alertes-->\n?", "", h, flags=re.S).replace(ancre, ancre + bloc + "\n", 1)
            neuf = re.sub(r"(assets/(?:clicvia-ds/clicvia-ds\.css|style\.css|page\.js|son\.js|app\.js|avis\.js)\?v=)[0-9a-f]+", lambda x: x.group(1) + v, neuf)   # style de l'encadré
            if neuf != h0:
                open(f, "w", encoding="utf-8", newline="\n").write(neuf)
                n += 1
    return n


def encadre_metier(s, fr, ar, n):
    """Page d'un métier : « <N> concours « métier » ouverts » (N = le nombre écrit en haut de la page)."""
    quoi_fr = f"«\u00a0{E(fr)}\u00a0» " if s != "autre" else ""
    quoi_ar = f"«{ar}» " if s != "autre" else ""
    return encadre_alertes("../../", f"{n} concours {quoi_fr}ouvert{'s' if n > 1 else ''}. Soyez prévenu des prochains : chaque matin sur Telegram.",
                           f"{ISO(n)} مناظرة {quoi_ar}مفتوحة. كن أول من يعلم بالمناظرات القادمة: كل صباح على تيليغرام.",
                           _params(metier=s), "alertes-metier")


def encadre_gouv(s, fr, ar, n):
    """Page d'un gouvernorat : « <N> concours ouverts à <gouvernorat> » (N = le nombre de la liste, nationaux compris)."""
    pl = "s" if n > 1 else ""
    if s == "national":
        t_fr = f"{n} concours nationau{'x' if n > 1 else ''} ouvert{pl} à toute la Tunisie. Soyez prévenu des prochains : chaque matin sur Telegram (toujours compris dans les alertes, quel que soit votre gouvernorat)."
        t_ar = f"{ISO(n)} مناظرة وطنية مفتوحة لكل الجمهورية. كن أول من يعلم بالمناظرات القادمة: كل صباح على تيليغرام (مضمّنة دائمًا في التنبيهات، مهما كانت ولايتك)."
    else:
        t_fr = f"{n} concours ouvert{pl} à {E(fr)} (concours nationaux compris). Soyez prévenu des prochains : chaque matin sur Telegram."
        t_ar = f"{ISO(n)} مناظرة مفتوحة في ولاية {ar} (مع المناظرات الوطنية). كن أول من يعلم بالمناظرات القادمة: كل صباح على تيليغرام."
    return encadre_alertes("../../", t_fr, t_ar, _params(gouv=s), "alertes-gouvernorat")


def page_a_propos(v, maj):
    """Page a-propos/ « Comment fonctionne le site ? » (règle commune § 44) : à quoi sert le site, sources, mode d'emploi,
    chaque fonction visible (une ligne), gratuit / payant, vos données, mises à jour, site indépendant."""
    p3, pa, rj = ABO["prix_3mois"], ABO["prix_an"], ABO["rappel_jours"]
    NB = " "
    def li(fr, ar):
        return f"<li>{L(fr, ar)}</li>"
    fonctions = "".join(li(fr, ar) for fr, ar in [
        ("<b>Pour votre dossier</b> : sous le guide d'inscription, des liens vers nos modèles gratuits (demande d'emploi, lettre de motivation, déclaration sur l'honneur) et le calcul du salaire net, dans votre langue.",
         "<b>لملفّك</b>: تحت دليل الترشح، روابط نحو نماذجنا المجانية (مطلب شغل، رسالة تحفيز، تصريح على الشرف) وحساب الأجر الصافي، بلغتك."),
        ("<b>Résumé du jour</b> en haut de l'accueil : concours ouverts, nouveaux concours et inscriptions qui se terminent bientôt.",
         "<b>ملخص اليوم</b> في أعلى الصفحة الرئيسية: المناظرات المفتوحة، المناظرات الجديدة والترشحات التي تنتهي قريبًا."),
        ("<b>Carte de la Tunisie</b> : une bulle par gouvernorat avec le nombre de concours ; touchez une bulle pour voir ses concours.",
         "<b>خريطة تونس</b>: دائرة لكل ولاية مع عدد المناظرات؛ المس دائرة لترى مناظراتها."),
        ("<b>Inscriptions qui se terminent bientôt</b> : les dates limites des 7" + NB + "prochains jours, avec le nombre de jours restants.",
         "<b>ترشحات تنتهي قريبًا</b>: آخر الآجال في الأيام الـ" + ISO(7) + " القادمة، مع عدد الأيام المتبقية."),
        ("<b>Rechercher</b> un grade, un organisme ou une ville : la recherche comprend aussi les écritures proches (Jerba = Djerba).",
         "<b>البحث</b> عن خطة أو هيكل أو مدينة: البحث يفهم أيضًا الكتابات القريبة."),
        ("<b>Liste courte</b> : 5 concours au départ (choix 5, 10 ou 20 par page, « Afficher plus » pour la suite) et une seule actualité sur l'accueil (choix 1, 2, 5 ou 10), pour arriver vite aux gouvernorats et aux métiers.",
         "<b>قائمة قصيرة</b>: ⁦5⁩ مناظرات في البداية (اختيار ⁦5⁩ أو ⁦10⁩ أو ⁦20⁩ في الصفحة، و«عرض المزيد» للبقية) وخبر واحد في الصفحة الرئيسية (اختيار ⁦1⁩ أو ⁦2⁩ أو ⁦5⁩ أو ⁦10⁩)، للوصول بسرعة إلى الولايات والاختصاصات."),
        ("<b>Filtres</b> par métier et par gouvernorat, et <b>tri</b> par date limite.",
         "<b>تصفية</b> حسب الاختصاص والولاية، و<b>ترتيب</b> حسب آخر أجل."),
        ("<b>Mon diplôme</b> : choisissez votre niveau d'études (sans diplôme, secondaire, baccalauréat, bac + 2, licence, mastère / ingénieur) pour voir "
         "les concours ouverts à ce niveau ou plus bas. Le niveau demandé est déduit du grade (catégories A1 à D de la fonction publique, décret n° 99-12) ; "
         "quand il n'est pas sûr, la carte dit « voir l'annonce ». C'est une indication : l'annonce officielle fait foi.",
         "<b>شهادتي</b>: اختر مستواك الدراسي (دون شهادة، ثانوي، باكالوريا، باكالوريا + 2، إجازة، ماجستير / مهندس) لترى "
         "المناظرات المفتوحة لهذا المستوى أو أقل. المستوى المطلوب مستنتج من الخطة (أصناف الوظيفة العمومية من أ1 إلى د، الأمر عدد 99-12)؛ "
         "وعندما لا يكون مؤكدًا تكتب البطاقة « انظر الإعلان ». هذه إشارة فقط: الإعلان الرسمي هو المرجع."),
        ("Étiquette <b>« Nouveau »</b> sur les concours apparus depuis la dernière lecture, et rappel du nombre de jours avant la date limite.",
         "علامة <b>«جديد»</b> على المناظرات الجديدة، وتذكير بعدد الأيام قبل آخر أجل."),
        ("<b>Une page par concours</b> : grade, organisme, nombre de postes, dates, résultats, lien officiel et concours proches.",
         "<b>صفحة لكل مناظرة</b>: الخطة، الهيكل، عدد الخطط، الآجال، النتائج، الرابط الرسمي ومناظرات قريبة."),
        ("<b>Une page par gouvernorat</b> (les 24) : ses concours plus les concours nationaux, ouverts à toute la Tunisie.",
         "<b>صفحة لكل ولاية</b> (الـ" + ISO(24) + "): مناظراتها مع المناظرات الوطنية المفتوحة لكل الجمهورية."),
        ("<b>Une page par métier</b> : ingénieurs, techniciens, santé, enseignement, administration…",
         "<b>صفحة لكل اختصاص</b>: مهندسون، تقنيون، صحة، تعليم، إدارة…"),
        ("<b>Actualités</b> : résultats, convocations, candidatures acceptées et reports publiés sur le portail officiel.",
         "<b>الأخبار</b>: النتائج، الاستدعاءات، قبول الترشحات والتأجيلات المنشورة في البوابة الرسمية."),
        ("<b>Sites des ministères</b> : les concours annoncés sur les sites officiels des ministères, relus chaque semaine.",
         "<b>مواقع الوزارات</b>: المناظرات المعلنة في المواقع الرسمية للوزارات، تُقرأ كل أسبوع."),
        ("<b>Guide d'inscription</b> : les étapes pour s'inscrire sur le portail officiel des concours.",
         "<b>دليل الترشح</b>: مراحل الترشح في البوابة الرسمية للمناظرات."),
        ("<b>Rapports du mois</b> : les concours en chiffres (par métier, par gouvernorat), avec un bouton « Partager ce rapport ».",
         "<b>التقارير الشهرية</b>: المناظرات بالأرقام (حسب الاختصاص والولاية)، مع زر «شارك هذا التقرير»."),
        ("<b>Alertes sur Telegram</b> (payant) : voir plus bas.", "<b>تنبيهات على تيليغرام</b> (بمقابل): انظر أسفله."),
        ("Encadré <b>« Ne ratez plus un concours »</b> sur chaque page de concours, de métier et de gouvernorat : le bouton « Recevoir ces alertes » ouvre la page des alertes (payantes) avec ce métier et ce gouvernorat déjà cochés.",
         "إطار <b>«لا تفوّت أي مناظرة»</b> في كل صفحة مناظرة واختصاص وولاية: زر «تلقَّ هذه التنبيهات» يفتح صفحة التنبيهات (بمقابل) مع هذا الاختصاص وهذه الولاية محدّدين مسبقًا."),
        ("Bouton <b>« Me rappeler la date limite »</b> sur la page d'un concours encore ouvert (plus de 3" + NB + "jours avant la fin) : il ajoute ce concours aux « concours à suivre » des alertes (payantes) ; rappel sur Telegram 3" + NB + "jours avant la date limite, puis le suivi de ses résultats.",
         "زر <b>«ذكّرني بآخر أجل»</b> في صفحة مناظرة ما زالت مفتوحة (أكثر من " + ISO(3) + " أيام قبل النهاية): يضيف هذه المناظرة إلى «المناظرات للمتابعة» في التنبيهات (بمقابل)؛ تذكير على تيليغرام قبل آخر أجل بـ" + ISO(3) + " أيام، ثم متابعة نتائجها."),
        ("Bouton <b>Partager</b> en haut de chaque page (menu de partage du téléphone).",
         "زر <b>شارك</b> في أعلى كل صفحة (قائمة المشاركة في الهاتف)."),
        ("Bouton <b>ع / Fr</b> : chaque page existe en français (son adresse normale) et en arabe (adresse qui commence par <code>ar/</code>) ; le bouton passe de l'une à l'autre.", "زر <b>ع / Fr</b>: كل صفحة موجودة بالفرنسية (عنوانها العادي) وبالعربية (عنوان يبدأ بـ <code>ar/</code>)؛ الزر ينقلك من واحدة إلى الأخرى."),
        ("<b>Votre avis</b> : un petit formulaire pour nous écrire.", "<b>رأيك</b>: استمارة صغيرة لمراسلتنا."),
        ("<b>Installer le site</b> sur l'écran d'accueil du téléphone ; les pages déjà vues s'ouvrent même sans connexion.",
         "<b>تثبيت الموقع</b> على الشاشة الرئيسية للهاتف؛ الصفحات التي زرتها تفتح حتى دون اتصال."),
    ])
    hero = f"""{fil("../", "Comment fonctionne le site ?", "كيف يعمل الموقع؟")}
    <h1>{L("Comment fonctionne le site ?", "كيف يعمل الموقع؟")}</h1>
    <p class="intro">{L("Tout ce que fait Alerte Concours Tunisie, expliqué simplement.", "كل ما يقدمه موقع تنبيه المناظرات، بشرح بسيط.")}</p>"""
    contenu = f"""<section class="carte"><h2>{L("À quoi sert le site ?", "ما فائدة الموقع؟")}</h2>
<p>{L("Il réunit sur une seule page tous les concours publics ouverts en Tunisie, dans les 24" + NB + "gouvernorats. Pour chaque concours : le grade, l'organisme, le nombre de postes, la date limite et le lien officiel pour s'inscrire.",
       "يجمع في صفحة واحدة كل المناظرات العمومية المفتوحة في تونس، في الولايات الـ" + ISO(24) + ". لكل مناظرة: الخطة، الهيكل، عدد الخطط، آخر أجل والرابط الرسمي للترشح.")}</p></section>
<section class="carte"><h2>{L("D'où viennent les concours ?", "من أين تأتي المناظرات؟")}</h2>
<ul>
{li("Le <b>portail officiel des concours publics</b> (www.concours.gov.tn) : son tableau des concours ouverts et ses actualités.", "<b>البوابة الرسمية للمناظرات العمومية</b> (" + ISO("www.concours.gov.tn") + "): جدول المناظرات المفتوحة وأخبارها.")}
{li("La <b>plateforme des concours du ministère des Finances</b> (concours.finances.gov.tn) : ces concours sont nationaux.", "<b>منصة مناظرات وزارة المالية</b> (" + ISO("concours.finances.gov.tn") + "): وهي مناظرات وطنية.")}
{li("Les <b>sites officiels des ministères</b>, relus chaque semaine.", "<b>المواقع الرسمية للوزارات</b>، تُقرأ كل أسبوع.")}
</ul>
<p>{L("Le gouvernorat est déduit du nom de l'organisme (une commune, un hôpital régional…). Un concours d'un ministère ou d'un office national est « national » : il est ouvert à toute la Tunisie et figure dans chaque gouvernorat. Nous donnons les faits publics et le lien officiel, jamais le texte entier de l'avis.",
       "تُستنتج الولاية من اسم الهيكل (بلدية، مستشفى جهوي…). مناظرة الوزارة أو الديوان الوطني «وطنية»: مفتوحة لكل الجمهورية وتظهر في كل ولاية. ننقل المعطيات العامة والرابط الرسمي، وليس نص البلاغ كاملًا.")}</p></section>
<section class="carte"><h2>{L("Comment s'en servir ?", "كيف تستعمله؟")}</h2>
<ol class="etapes">
{li("Choisissez votre <b>métier</b> et votre <b>gouvernorat</b> (ou tapez un mot dans « Rechercher »).", "اختر <b>اختصاصك</b> و<b>ولايتك</b> (أو اكتب كلمة في «بحث»).")}
{li("Regardez la <b>date limite</b> et le nombre de postes de chaque concours.", "انظر إلى <b>آخر أجل</b> وعدد الخطط في كل مناظرة.")}
{li("Touchez le bouton officiel : l'<b>inscription se fait toujours sur le site officiel</b> du concours.", "المس الزر الرسمي: <b>الترشح يتم دائمًا في الموقع الرسمي</b> للمناظرة.")}
</ol></section>
<section class="carte"><h2>{L("Ce que vous trouvez sur le site", "ما تجده في الموقع")}</h2>
<ul>{fonctions}</ul></section>
<section class="carte"><h2>{L("Gratuit et payant", "مجاني وبمقابل")}</h2>
<p>{L("<b>Gratuit</b> : la liste complète des concours, toutes les pages, les actualités, le guide et les rapports du mois. Sans inscription.",
       "<b>مجانًا</b>: القائمة الكاملة للمناظرات، كل الصفحات، الأخبار، الدليل والتقارير الشهرية. دون تسجيل.")}</p>
<p>{L(f"<b>Payant : Alertes + Suivi sur Telegram</b> ({p3}" + NB + f"DT pour 3" + NB + f"mois ou {pa}" + NB + "DT pour 1" + NB + "an). Chaque matin, les nouveaux concours de vos métiers et de vos gouvernorats (concours nationaux compris), un rappel 3" + NB + "jours avant la date limite, et le suivi des concours que vous choisissez (candidatures acceptées, convocations, report, résultats).",
       f"<b>بمقابل: التنبيهات + المتابعة على تيليغرام</b> ({ISO(p3)} دينار لـ" + ISO(3) + f" أشهر أو {ISO(pa)} دينار للسنة). كل صباح، المناظرات الجديدة في اختصاصاتك وولاياتك (مع المناظرات الوطنية)، تذكير قبل آخر أجل بـ" + ISO(3) + " أيام، ومتابعة المناظرات التي تختارها (قبول الترشحات، الاستدعاءات، التأجيل، النتائج).")}</p>
<p>{L("<b>Exemple des alertes</b> : sur la page Alertes, les 3" + NB + "derniers concours publiés, écrits comme ils arrivent chaque matin (mis à jour chaque jour). C'est un aperçu du format, pas un service gratuit : vos alertes ne contiennent que vos métiers et vos gouvernorats.",
       "<b>مثال التنبيهات</b>: في صفحة التنبيهات، آخر " + ISO(3) + " مناظرات منشورة، مكتوبة كما تصلك كل صباح (تحديث يومي). هو عرض لشكل التنبيه فقط وليس خدمة مجانية: تنبيهاتك لا تحتوي إلا على اختصاصاتك وولاياتك.")}</p>
<p>{L(f"Paiement par D17, izi, Flouci ou Wafacash, avec pour motif votre <b>code personnel</b> donné sur la page Alertes. Pas de renouvellement automatique : rappel {rj}" + NB + "jours avant la fin, puis l'alerte s'arrête simplement.",
       f"الدفع عبر ⁨D17⁩ أو ⁨izi⁩ أو ⁨Flouci⁩ أو ⁨Wafacash⁩ مع ذكر <b>رمزك الشخصي</b> المعطى في صفحة التنبيهات. لا تجديد آلي: تذكير قبل النهاية بـ{ISO(rj)} أيام، ثم يتوقف التنبيه ببساطة.")}</p>
<p>{L("<b>Commande en attente</b> : après l'inscription, la page « Dernière étape » montre votre code en gros (c'est votre numéro de commande, à écrire dans le motif du paiement), les 3" + NB + "étapes du paiement et un bouton WhatsApp « J'ai payé : envoyer la capture du reçu » où le prix, le code et votre nom sont déjà écrits (sans capture et sans paiement reçu, les alertes ne sont pas activées). Votre téléphone se souvient de la commande pendant 60" + NB + "jours (seulement le code, la formule et la date, jamais votre nom, téléphone ou e-mail) : en revenant sur la page Alertes, vous retrouvez le code, le paiement, WhatsApp et « Ouvrir Telegram » ; « Nouvelle commande » l'efface. Code oublié dans le motif ? Envoyez quand même la preuve sur WhatsApp, nous retrouvons votre demande. <b>E-mail de confirmation</b> : dans la minute qui suit l'inscription, vous recevez aussi tout cela par e-mail (code, prix, paiement, boutons WhatsApp et Telegram), dans la langue de la page.",
       "<b>طلب في الانتظار</b>: بعد التسجيل، تعرض صفحة «الخطوة الأخيرة» رمزك بخط كبير (هو رقم طلبك، اكتبه في خانة سبب الدفع)، وخطوات الدفع الثلاث وزر واتساب «دفعت: أرسل صورة الوصل» مكتوب فيه المبلغ والرمز واسمك (بدون صورة الوصل وبدون وصول الدفع لا تُفعَّل التنبيهات). يتذكر هاتفك الطلب مدة " + ISO(60) + " يومًا (الرمز والصيغة والتاريخ فقط، لا اسمك ولا هاتفك ولا بريدك أبدًا): عند العودة إلى صفحة التنبيهات تجد الرمز والدفع وواتساب و«افتح تيليغرام»؛ و«طلب جديد» يمحوه. نسيت الرمز في سبب الدفع؟ أرسل الوصل على واتساب وسنجد طلبك. <b>بريد التأكيد</b>: خلال دقيقة من التسجيل يصلك كل هذا أيضًا عبر البريد الإلكتروني (الرمز، الثمن، الدفع، زرّا واتساب وتيليغرام) بلغة الصفحة.")}</p>
<a class="btn" href="../alertes/" data-clic="alertes-a-propos">{L("Voir les alertes", "اطّلع على التنبيهات")}</a></section>
<section class="carte"><h2>{L("Vos données", "بياناتك")}</h2>
<ul>
{li("Pas de compte à créer pour consulter le site. Votre téléphone garde seulement la langue choisie.", "لا حساب لإنشائه لتصفح الموقع. هاتفك يحفظ فقط اللغة المختارة.")}
{li("Statistiques de visite anonymes, sans cookies (GoatCounter) : nous comptons aussi, sans savoir qui vous êtes, les clics sur les boutons qui mènent aux alertes : tous les liens vers la page Alertes, partout où ils sont (encadrés, « Me rappeler la date limite », gros bouton doré, bouton « Alertes » du haut, pied de page), avec l'endroit du clic (accueil, fiche, métier, gouvernorat, actualités, ministères, guide, rapports, cette page).", "إحصائيات زيارات مجهولة، دون ملفات تعريف الارتباط (⁨GoatCounter⁩): نحسب أيضًا، دون معرفة هويتك، النقرات على الأزرار التي تؤدي إلى التنبيهات: كل الروابط نحو صفحة التنبيهات أينما كانت (الإطارات، «ذكّرني بآخر أجل»، الزر الذهبي الكبير، زر «التنبيهات» في الأعلى، أسفل الصفحة)، مع مكان النقرة (الصفحة الرئيسية، المناظرة، الاختصاص، الولاية، الأخبار، الوزارات، الدليل، التقارير، هذه الصفحة).")}
{li("Votre avis et l'inscription aux alertes ne sont envoyés que si vous touchez « Envoyer » (service Formspree). Vos coordonnées servent seulement à l'abonnement : elles ne sont jamais publiées ni vendues. L'e-mail de confirmation part par notre service d'envoi (Resend) ; rien n'est gardé.", "رأيك والتسجيل في التنبيهات لا يُرسلان إلا إذا لمست «أرسل» (خدمة ⁨Formspree⁩). بياناتك تُستعمل للاشتراك فقط: لا تُنشر ولا تُباع أبدًا. بريد التأكيد يُرسل عبر خدمة الإرسال لدينا (⁨Resend⁩)؛ ولا يُحفظ شيء.")}
{li("Les pages « Confidentialité » et « Conditions d'utilisation », communes à tous nos sites, sont en bas de chaque page.", "صفحتا «الخصوصية» و«شروط الاستعمال»، المشتركتان بين كل مواقعنا، في أسفل كل صفحة.")}
</ul></section>
<section class="carte"><h2>{L("Mises à jour automatiques", "تحيين آلي")}</h2>
<p>{L("Chaque jour, un robot relit les sources et refait toutes les pages, sans intervention à la main. La date de la dernière lecture est écrite en bas de chaque page. Si le portail officiel ne répond pas, la dernière liste lue reste affichée et un avertissement apparaît quand elle date de plusieurs jours.",
       "كل يوم، يعيد برنامج آلي قراءة المصادر ويعيد بناء كل الصفحات، دون أي تدخل يدوي. تاريخ آخر قراءة مكتوب أسفل كل صفحة. إذا لم تستجب البوابة الرسمية، تبقى آخر قائمة مقروءة معروضة ويظهر تنبيه عندما يمر عليها عدة أيام.")}</p></section>
<section class="carte"><h2>{L("Un site indépendant", "موقع مستقل")}</h2>
<p>{L("Ce site est indépendant et non officiel. Les informations sont indicatives : seul le portail officiel fait foi, et l'inscription se fait toujours sur le site officiel.",
       "هذا الموقع مستقل وغير رسمي. المعلومات للإرشاد فقط: البوابة الرسمية هي المرجع الوحيد، والترشح يتم دائمًا في الموقع الرسمي.")}</p>
<p>{L('Publié par <b>Clicvia</b> (<a href="https://clicvia.com/" rel="noopener">clicvia.com</a>), qui réunit des services pratiques et gratuits pour la Tunisie. Pour nous écrire : le formulaire « Votre avis » ci-dessous.',
       'ينشره ' + ISO("Clicvia") + ' (<a href="https://clicvia.com/ar/" rel="noopener">clicvia.com</a>)، الذي يجمع خدمات عملية مجانية لتونس. لتكتب لنا: استمارة « رأيك » أسفل هذه الصفحة.')}</p></section>
{AVIS}"""
    return page("a-propos/", "../", "Comment fonctionne le site ? | Alerte Concours Tunisie",
                "Comment fonctionne Alerte Concours Tunisie : d'où viennent les concours (portail officiel, ministère des Finances), comment s'en servir, chaque fonction, gratuit et payant, vos données.",
                hero, contenu, v, maj)

# FREINS a (10/12/2026, « freins a b », oui d'Ahmed) : alertes aussi par E-MAIL (au choix : Telegram, e-mail ou les deux). Envoi par le robot
# du dépôt privé concours-abonnes + Worker email-clients (Resend). Tant qu'Ahmed n'a pas dit « oui » après l'essai (interrupteur
# ALERTES_EMAIL.clients du Worker fermé), le choix reste CACHÉ : rien n'est écrit dans la page. True = le choix « Recevoir mes alertes par »
# apparaît dans le formulaire (champ « canal »), à ouvrir EN MÊME TEMPS que l'interrupteur du Worker.
# Petits logos du titre de la page des alertes (Ahmed, 30/12/2026), dessinés ici (aucun fichier, aucun texte caché).
ICO_TG = ('<svg class="ta-ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="12" fill="#229ED9"/>'
          '<path fill="#fff" d="M5.4 11.6l11.6-4.5c.5-.2 1 .1.8.9l-2 9.3c-.1.6-.5.8-1 .5l-3-2.2-1.5 1.4c-.2.2-.3.3-.6.3l.2-3.1 5.6-5c.2-.2 0-.3-.3-.1l-6.9 4.3-3-.9c-.6-.2-.6-.6.1-.9z"/></svg>')
ICO_MAIL = ('<svg class="ta-ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="1" y="4" width="22" height="16" rx="3" fill="#EA4335"/>'
            '<path d="M3 7l9 6.5L21 7" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


ALERTES_EMAIL = True   # OUVERT le 10/12/2026 (« alertes e-mail oui » d'Ahmed)


def choix_canal():
    """Champ « Recevoir mes alertes par : Telegram / E-mail / Les deux » (seulement quand ALERTES_EMAIL est ouvert)."""
    if not ALERTES_EMAIL:
        return ""
    return f"""<fieldset class="abo-choix" id="abo-canal">
      <legend>{L("Recevoir mes alertes par", "استقبال تنبيهاتي عبر")}</legend>
      <div class="cases">
      <label class="case"><input type="radio" name="canal" value="telegram" checked> <span>Telegram</span></label>
      <label class="case"><input type="radio" name="canal" value="email"> <span>{L("E-mail", "البريد الإلكتروني")}</span></label>
      <label class="case"><input type="radio" name="canal" value="les-deux"> <span>{L("Les deux", "الاثنان")}</span></label>
      </div>
    </fieldset>"""


def exemples_alertes(ouverts, jour):
    """FREINS b (10/12/2026, « freins a b », oui d'Ahmed) : avant de payer, le visiteur voit 3 alertes d'exemple du jour = les 3 derniers
    concours réellement publiés (vu_le le plus récent), écrits comme ils arrivent dans Telegram ou par e-mail. Aperçu du FORMAT, pas un
    service offert (§ 71 : aucune gratuité, les vraies alertes ne contiennent que les choix de l'abonné). Refait à chaque construction
    (chaque matin) ; léger (§ 60 : 3 lignes de texte, aucune image) ; couleurs du site en clair et en sombre (§ 65) ; partie repliée (§ 66)."""
    xs = sorted(ouverts, key=lambda c: (str(c.get("vu_le") or ""), int(c["id"])), reverse=True)[:3]
    if not xs:
        return ""
    jour = max(str(c.get("vu_le") or "") for c in xs) or jour     # date de la dernière publication : la page ne change que s'il y a du nouveau
    items = []
    for c in xs:
        g = G_PAR.get(c.get("gouvernorat"), G_PAR["national"])
        lim = c.get("cloture_candidatures") or ""
        p = c.get("postes")
        p_fr = f" · {p} poste{'s' if p > 1 else ''}" if isinstance(p, int) and p > 0 else ""
        p_ar = f" · {ISO(p)} {'خطة' if p == 1 else 'خطط'}" if isinstance(p, int) and p > 0 else ""
        items.append(f"""<li><b dir="rtl" lang="ar">{E(c['grade'])}</b> — <span dir="rtl" lang="ar">{E(c.get('organisme') or '')}</span>
      <small>{L(E(g[1]) + p_fr + " · limite " + (dfr(lim)[:5] if lim else "voir le portail"), g[2] + p_ar + " · آخر أجل " + (ISO(dfr(lim)[:5]) if lim else "انظر البوابة"))} · <a href="../concours/{E(c['id'])}/">{L(f"Fiche n° {E(c['id'])}", f"البطاقة عدد {ISO(E(c['id']))}")}</a></small></li>""")
    n = len(xs)
    return f"""<details class="comment-pli exemples-alertes masque-si-paiement" id="exemples"><summary><b class="exemples-titre">{L("Voir un exemple : les alertes du jour", "شاهد مثالًا: تنبيهات اليوم")}</b><span class="comment-n">{L(f"{n} alertes", f"{ISO(n)} تنبيهات")}</span></summary>
  <p class="petit">{L(f"Les {n} derniers concours publiés, écrits comme vous les recevez chaque matin (mis à jour le {dfr(jour)}). Vos alertes ne contiennent que VOS métiers et VOS gouvernorats.",
                     f"آخر {ISO(n)} مناظرات منشورة، مكتوبة كما تصلك كل صباح (تحديث {ISO(dfr(jour))}). تنبيهاتك لا تحتوي إلا على اختصاصاتك وولاياتك.")}</p>
  <div class="msg-alerte">
    <p class="msg-titre"><b>{L(f"Vos nouveaux concours — {dfr(jour)} ({n})", f"مناظراتك الجديدة — {ISO(dfr(jour))} ({ISO(n)})")}</b></p>
    <ul>{"".join(items)}</ul>
    <p class="msg-pied">{L("Inscription sur le portail officiel. Seul le portail officiel fait foi.", "الترشح في البوابة الرسمية. البوابة الرسمية وحدها المرجع.")}</p>
  </div>
</details>"""


def pages_alertes(v, maj, ouverts=(), jour=""):
    """Page alertes/ (offre, paiement, inscription) et alertes/conditions/."""
    p3, pa, rj = ABO["prix_3mois"], ABO["prix_an"], ABO["rappel_jours"]
    cases_m = "".join(f'<label class="case"><input type="checkbox" name="metiers" value="{s}"> <span>{L(E(fr), ar)}</span></label>' for s, fr, ar in METIERS)
    cases_g = (f'<label class="case tous"><input type="checkbox" name="gouvernorats" value="tous" id="g-tous"> <span><b>{L("Toute la Tunisie", "كل الولايات")}</b></span></label>'
               + "".join(f'<label class="case"><input type="checkbox" name="gouvernorats" value="{s}"> <span>{L(E(fr), ar)}</span></label>' for s, fr, ar in GOUVS))
    accepte = L('J\'accepte les <a href="conditions/">conditions de l\'abonnement</a>.', 'أوافق على <a href="conditions/">شروط الاشتراك</a>.')
    hero = f"""{fil("../", "Alertes", "التنبيهات")}
    <p class="lien-inscrits"><a href="#paiement-ouvrir">🔑 {L("Déjà inscrit ? Payer avec votre code", "مسجّل من قبل؟ ادفع برمزك")}</a></p>
    <h1 class="titre-alerte"><span class="ta-l1">{L("Alerte concours", "تنبيه المناظرات")}</span>
      <span class="ta-l2">{L("sur", "على")} <span class="ta-mot">{ICO_TG}{L("Telegram", "تيليغرام")}</span> {L("et", "و")} <span class="ta-mot">{ICO_MAIL}{L("e-mail", "البريد الإلكتروني")}</span></span></h1>"""
    # A.VENTES.2 (Ahmed, 19/12/2026 : « oui pour l'idée du Pass Concours ») : la liste de l'offre REPLIÉE (« Ce qui est inclus ») pour que le
    # FORMULAIRE arrive plus haut sur un téléphone (17/12 : 84 clics -> 13 formulaires commencés -> 0 payé ; § 66 parties compactes).
    contenu = f"""<section class="offre-pro" id="offre">
  <p class="prix" id="abo-prix">{prix_abo()}</p>
  <ul class="avantages compacts masque-si-paiement" id="inclus">
    <li>📩 {L("Chaque matin sur Telegram : les nouveaux concours pour vous", "كل صباح على تيليغرام: المناظرات الجديدة التي تهمّك")}</li>
    <li>⏰ {L("Rappel 3 jours avant la date limite", "تذكير قبل آخر أجل بـ⁦3⁩ أيام")}</li>
    <li>📌 {L("Suivi : convocations, reports, résultats", "متابعة: الاستدعاءات، التأجيل، النتائج")}</li>
    <li>🔗 {L("Postes, date limite, lien officiel", "عدد الخطط، آخر أجل، الرابط الرسمي")}</li>
  </ul>
  {exemples_alertes(ouverts, jour)}
  <a class="btn-pro" href="#inscription">{L("Je m'inscris", "أسجّل")}</a>
</section>
<section class="carte abo" id="inscription" aria-labelledby="abo-titre">
  <h2 id="abo-titre">{L("Inscription", "التسجيل")}</h2>
  <div class="abo-attente" id="abo-attente" hidden>
    <p class="attente-titre"><b>{L("Votre commande en attente :", "طلبك في الانتظار:")}</b> {L("code", "الرمز")} <b class="abo-code" data-code dir="ltr"></b> — <span data-formule></span></p>
    <p class="petit">{PHRASE_CODE}</p>
    {liste_paiements("../", avec_code=True)}
    {lien_preuve("abo-preuve-attente")}
    <p class="petit filet">{FILET}</p>
    <p>{L("Pas encore touché <b>DÉMARRER</b> dans Telegram ? Le bouton ci-dessous ouvre notre robot avec vos choix.", "لم تلمس <b>ابدأ</b> في تيليغرام بعد؟ الزر أسفله يفتح برنامجنا باختياراتك.")}</p>
    <a class="btn-telegram" id="abo-attente-tg" data-tg href="https://t.me/{ABO['robot']}" target="_blank" rel="noopener">{L("Ouvrir Telegram", "افتح تيليغرام")}</a>
    <button type="button" class="btn-clair abo-nouvelle" id="abo-nouvelle">{PC("nouvelleCommande")}</button>
  </div>
  <form id="abo-form" action="{ABO['formspree']}" method="POST" novalidate data-robot="{ABO['robot']}"
        data-metiers="{','.join(sorted(s for s, _, _ in METIERS))}" data-gouv="{','.join(sorted(s for s, _, _ in GOUVS))}">
    <p class="avert abo-repris" id="abo-repris" hidden>{L("Vos choix de la page précédente sont déjà cochés plus bas (métier, gouvernorat, concours à suivre) : vérifiez-les, puis remplissez le reste.", "اختياراتك من الصفحة السابقة محدّدة أسفله (الاختصاص، الولاية، المناظرات للمتابعة): تحقّق منها ثم أكمل الباقي.")}</p>
    <label class="abo-etiquette" for="abo-nom">{L("Votre nom et prénom", "اسمك ولقبك")}</label>
    <input id="abo-nom" name="nom" required maxlength="100" autocomplete="name">
    <label class="abo-etiquette" for="abo-tel">{L("Téléphone (8 chiffres)", "الهاتف (⁦8⁩ أرقام)")}</label>
    <input id="abo-tel" name="telephone" required inputmode="tel" pattern="[0-9 ]{{8,11}}" maxlength="11" autocomplete="tel">
    <label class="abo-etiquette" for="abo-email">{L("E-mail", "البريد الإلكتروني")}<span data-email-auto hidden> {PC("promesseEmail")}</span></label>
    <input id="abo-email" type="email" name="email" required maxlength="200" autocomplete="email">
    <details class="abo-plie" id="abo-choix-pli"><summary>{L("Choisir mes métiers, gouvernorats et concours à suivre (facultatif : sinon tous)", "اختيار اختصاصاتي وولاياتي والمناظرات للمتابعة (اختياري: وإلا فالكل)")}</summary>
    <fieldset class="abo-choix" id="abo-metiers">
      <legend>{L("Vos métiers (aucun coché = tous)", "اختصاصاتك (بدون اختيار = الكل)")}</legend>
      <div class="cases">{cases_m}</div>
    </fieldset>
    <fieldset class="abo-choix" id="abo-gouv">
      <legend>{L("Vos gouvernorats (aucun coché = toute la Tunisie ; les concours nationaux sont toujours inclus)", "ولاياتك (بدون اختيار = كل الولايات؛ المناظرات الوطنية مضمّنة دائمًا)")}</legend>
      <div class="cases">{cases_g}</div>
    </fieldset>
    <label class="abo-etiquette" for="abo-suivis">{L("Concours à suivre (facultatif) : leurs numéros, séparés par des virgules", "مناظرات للمتابعة (اختياري): أرقامها مفصولة بفواصل")}</label>
    <input id="abo-suivis" name="suivis" maxlength="120" inputmode="numeric" placeholder="2390, 2412">
    </details>
    {choix_canal()}
    <fieldset class="abo-choix" id="abo-formule">
      <legend>{L("Votre formule", "صيغتك")}</legend>
      <label class="case"><input type="radio" name="formule" value="3 mois" checked> <span>{L(f"3 mois ({p3} DT)", f"⁦3⁩ أشهر ({ISO(p3)} دينار)")}</span></label>
      <label class="case"><input type="radio" name="formule" value="1 an"> <span>{L(f"1 an ({pa} DT)", f"سنة ({ISO(pa)} دينار)")}</span></label>
    </fieldset>
    <label class="case"><input type="checkbox" name="conditions" value="oui" required id="abo-conditions"> <span>{accepte}</span></label>
    <input type="hidden" name="site" value="Alerte Concours Tunisie">
    <input type="hidden" name="page" value="">
    <input type="hidden" name="_subject" value="Abonnement Alertes concours — Alerte Concours Tunisie">
    <input type="text" name="_gotcha" class="abo-piege" tabindex="-1" autocomplete="off" aria-hidden="true">
    <button type="submit" class="btn-pro">{PC("boutonCommande")}</button>
    <p id="abo-status" role="status" aria-live="polite"></p>
  </form>
  <div class="apres-abo" id="apres-abo" hidden>
    <h3>{L("Dernière étape : payez, puis ouvrez Telegram", "الخطوة الأخيرة: ادفع ثم افتح تيليغرام")}</h3>
    <div class="code-commande">
      <b class="abo-code" id="abo-code" data-code dir="ltr"></b>
      <p>{PHRASE_CODE}</p>
      <p class="petit" data-email-auto hidden>{PHRASE_EMAIL}</p>
    </div>
    <h3>{L("Paiement", "الدفع")}</h3>
    {liste_paiements("../", avec_code=True)}
    {lien_preuve("abo-preuve-apres")}
    <p class="petit filet">{FILET}</p>
    <h3>{L("Ensuite : ouvrez Telegram", "بعد ذلك: افتح تيليغرام")}</h3>
    <ol class="etapes-tg">
      <li>{L("Touchez « Ouvrir Telegram » : l'application s'ouvre sur notre robot.", "المس « افتح تيليغرام »: يفتح التطبيق على برنامجنا.")}</li>
      <li>{L("Touchez <b>DÉMARRER</b> en bas de l'écran. Rien d'autre à écrire : vos choix sont déjà dans le lien.", "المس <b>ابدأ</b> أسفل الشاشة. لا شيء آخر تكتبه: اختياراتك موجودة في الرابط.")}</li>
      <li>{L("Le robot vous répond <b>le matin suivant, vers 8 h</b>. Vos concours arrivent chaque matin dès réception de votre paiement (ci-dessous). Vous pouvez fermer Telegram en attendant.", "يجيبك البرنامج <b>في الصباح الموالي، حوالي الساعة ⁦8⁩</b>. تصلك مناظراتك كل صباح فور استلام دفعك (أسفله). يمكنك غلق تيليغرام في الأثناء.")}</li>
    </ol>
    <a class="btn-telegram" id="abo-ouvrir-tg" data-tg href="https://t.me/{ABO['robot']}" target="_blank" rel="noopener">{L("Ouvrir Telegram", "افتح تيليغرام")}</a>
    <p class="petit">{L("Pas Telegram ? Il s'installe en une minute (Google Play, App Store), puis revenez toucher le bouton. En attendant, toute la liste des concours reste gratuite sur ce site.", "ليس لديك تيليغرام؟ يُثبَّت في دقيقة (Google Play، App Store)، ثم عد والمس الزر. في الأثناء، قائمة المناظرات كاملة مجانية في هذا الموقع.")}</p>
  </div>
</section>
<section class="carte paiement-inscrits">
  <details class="paiement paiement-deja" id="paiement"><summary class="lien-paiement" id="paiement-lien">{L("Déjà inscrit ? Payer avec votre code", "مسجّل من قبل؟ ادفع برمزك")}</summary>
    <div id="paiement-ouvrir">{liste_paiements("../")}</div>
    {lien_preuve()}
  </details>
</section>
<section class="carte comment-pass" id="comment-pass">
  <details class="comment-pli"><summary><h2>{L("Comment ça marche ?", "كيف يعمل؟")}</h2><span class="comment-n">{L("4 étapes", "⁦4⁩ خطوات")}</span></summary>
  <ol class="etapes" data-l="fr">
    <li>Vous indiquez votre nom, votre téléphone WhatsApp et votre e-mail, puis vous choisissez vos <b>métiers</b> et vos <b>gouvernorats</b> dans le formulaire ci-dessus (et, si vous voulez, les numéros des concours à suivre).</li>
    <li>La page vous donne votre <b>code personnel</b> (votre numéro de commande) et un bouton « Ouvrir Telegram » : touchez <b>DÉMARRER</b> (vos choix sont dans le lien).</li>
    <li>Vous payez par D17, izi, Flouci ou Wafacash, avec pour motif votre code, et envoyez la preuve par WhatsApp : vos alertes commencent dès réception du paiement.</li>
    <li>Chaque matin, vous recevez les nouveaux concours qui vous concernent. Pour suivre un concours de plus, envoyez au robot <b>/suivre</b> et son numéro (exemple : <code>/suivre 2390</code>).</li>
  </ol>
  <ol class="etapes" data-l="ar">
    <li>تكتب اسمك وهاتف واتساب وبريدك الإلكتروني، ثم تختار <b>اختصاصاتك</b> و<b>ولاياتك</b> في الاستمارة أعلاه (وأرقام المناظرات التي تريد متابعتها إن شئت).</li>
    <li>تعطيك الصفحة <b>رمزك الشخصي</b> (رقم طلبك) وزر « افتح تيليغرام »: المس <b>ابدأ</b> (اختياراتك موجودة في الرابط).</li>
    <li>تدفع عبر ⁨D17⁩ أو ⁨izi⁩ أو ⁨Flouci⁩ أو ⁨Wafacash⁩ مع ذكر رمزك، وترسل الإثبات عبر واتساب: تبدأ تنبيهاتك فور استلام الدفع.</li>
    <li>كل صباح، تصلك المناظرات الجديدة التي تهمّك. لمتابعة مناظرة أخرى، أرسل إلى البرنامج <b><bdi dir="ltr">/suivre</bdi></b> ورقمها (مثال: <code dir="ltr">/suivre 2390</code>).</li>
  </ol>
  </details>
</section>
{AVIS}"""
    titre = f"Alertes concours Tunisie sur Telegram : votre métier, votre gouvernorat — {p3} DT / 3 mois | Alerte Concours Tunisie"
    desc = (f"Recevez chaque matin sur Telegram les nouveaux concours publics de votre métier et de votre gouvernorat, et le suivi de vos concours "
            f"(convocations, résultats). {p3} DT / 3 mois ou {pa} DT / an, sans renouvellement automatique.")
    res = {"alertes/": page("alertes/", "../", titre, desc, hero, contenu, v, maj, scripts=("pass-commun.js", "pass-reglages.js"))}

    hero = f"""    <p class="fil"><a href="../../">{L("Accueil", "الرئيسية")}</a> › <a href="../">{L("Alertes", "التنبيهات")}</a> › {L("Conditions", "الشروط")}</p>
    <h1>{L("Conditions de l'abonnement", "شروط الاشتراك")}</h1>
    <p class="intro">{L("Alertes concours : prix, paiement, données personnelles, arrêt.", "تنبيهات المناظرات: السعر، الدفع، المعطيات الشخصية، الإيقاف.")}</p>"""
    num = ABO["numero"]
    sections = [
        ("1. Le service", "1. الخدمة",
         "Alertes concours envoie chaque matin sur Telegram les nouveaux concours publics correspondant aux métiers et aux gouvernorats choisis par l'abonné, ainsi que les concours nationaux de ses métiers, un rappel avant la date limite d'inscription, et les nouvelles (candidatures acceptées, convocations, report, résultats) des concours qu'il suit. La liste des concours reste gratuite et sans inscription sur le site.",
         "ترسل تنبيهات المناظرات كل صباح على تيليغرام المناظرات العمومية الجديدة المطابقة للاختصاصات والولايات التي اختارها المشترك، والمناظرات الوطنية في اختصاصاته، وتذكيرًا قبل آخر أجل للترشح، وأخبار المناظرات التي يتابعها (قبول الترشحات، الاستدعاءات، التأجيل، النتائج). قائمة المناظرات تبقى مجانية ودون تسجيل في الموقع."),
        ("2. Prix", "2. السعر",
         f"{p3} DT pour 3 mois ou {pa} DT pour un an, en dinars tunisiens. Le prix affiché au moment de l'inscription s'applique à toute la période payée.",
         f"{ISO(p3)} دينار لـ⁦3⁩ أشهر أو {ISO(pa)} دينار للسنة. السعر المعروض عند التسجيل يُطبَّق على كامل المدة المدفوعة."),
        ("3. Paiement", "3. الدفع",
         f"Paiement par D17, izi, Flouci ou Wafacash au {num}, avec pour motif le code personnel de l'abonné (donné à l'inscription), puis preuve envoyée par WhatsApp au même numéro. La période payée commence le jour de l'activation, ou après la période déjà payée.",
         f"الدفع عبر ⁨D17⁩ أو ⁨izi⁩ أو ⁨Flouci⁩ أو ⁨Wafacash⁩ على الرقم {ISO(num)} مع ذكر الرمز الشخصي للمشترك (يُعطى عند التسجيل)، ثم إرسال الإثبات عبر واتساب على نفس الرقم. تبدأ المدة المدفوعة يوم التفعيل، أو بعد المدة المدفوعة سابقًا."),
        ("4. Pas de renouvellement automatique", "4. لا تجديد آلي",
         f"Il n'y a aucun renouvellement automatique : un rappel est envoyé {rj} jours avant la fin ; sans nouveau paiement, l'alerte s'arrête simplement à la date de fin.",
         f"لا يوجد أي تجديد آلي: يُرسل تذكير قبل النهاية بـ{ISO(rj)} أيام، ودون دفع جديد يتوقف التنبيه ببساطة في تاريخ النهاية."),
        ("5. Arrêt", "5. الإيقاف",
         "L'abonné peut arrêter les alertes à tout moment, en envoyant /stop au robot Telegram ou en nous écrivant sur WhatsApp. Une période déjà payée n'est pas renouvelée.",
         "يمكن للمشترك إيقاف التنبيهات في أي وقت بإرسال ⁨/stop⁩ إلى برنامج تيليغرام أو بمراسلتنا عبر واتساب. المدة المدفوعة لا تُجدَّد."),
        ("6. Limites", "6. الحدود",
         "Les concours et les nouvelles viennent du portail officiel des concours publics (concours.gov.tn). Le classement par métier et par gouvernorat est automatique et peut se tromper ; une annonce peut manquer si le portail est en panne. Seul le portail officiel fait foi : vérifiez toujours l'avis officiel. Ce site n'est pas officiel et ne s'occupe pas de votre candidature.",
         "المناظرات والأخبار مصدرها البوابة الرسمية للمناظرات العمومية (concours.gov.tn). الترتيب حسب الاختصاص والولاية آلي وقد يخطئ، وقد يغيب إعلان إذا تعطلت البوابة. البوابة الرسمية هي المرجع الوحيد: اطّلع دائمًا على البلاغ الرسمي. هذا الموقع ليس رسميًا ولا يتولى ترشحك."),
        ("7. Données personnelles", "7. المعطيات الشخصية",
         "Nous gardons seulement : nom, téléphone, e-mail, métiers, gouvernorats et concours suivis, dates de l'abonnement et identifiant Telegram. Elles servent uniquement à envoyer les alertes, sont conservées dans un espace privé, ne sont jamais publiées ni vendues, et sont supprimées sur simple demande (WhatsApp). Le formulaire passe par le service Formspree et les alertes par Telegram. Pour vous contacter au sujet de votre abonnement, nous gardons votre nom Telegram et, si vous le partagez, votre numéro. Ils ne sont jamais publiés ni donnés à personne ; envoyez /oublier au robot pour les effacer.",
         "نحتفظ فقط بـ: الاسم، الهاتف، البريد الإلكتروني، الاختصاصات والولايات والمناظرات المتابَعة، تواريخ الاشتراك ومعرّف تيليغرام. تُستعمل فقط لإرسال التنبيهات، وتُحفظ في فضاء خاص، ولا تُنشر ولا تُباع أبدًا، وتُحذف بمجرد الطلب (واتساب). تمر الاستمارة عبر خدمة ⁨Formspree⁩ والتنبيهات عبر تيليغرام. للتواصل معك بخصوص اشتراكك، نحتفظ باسمك على تيليغرام، وبرقمك إن شاركته. لا يُنشران ولا يُعطيان لأي أحد أبدًا؛ أرسل ⁨/oublier⁩ إلى البرنامج لحذفهما."),
        ("8. Contact", "8. الاتصال", f"WhatsApp : {num}.", f"واتساب: {ISO(num)}."),
    ]
    corps = "\n".join(f"  <h2>{L(a, b)}</h2>\n  <p>{L(c, d)}</p>" for a, b, c, d in sections)
    contenu = f"""<section class="carte conditions">
{corps}
  <p><a class="btn-pro" href="../#inscription">{L("Retour à l'inscription", "العودة إلى التسجيل")}</a></p>
</section>"""
    titre = "Conditions de l'abonnement Alertes concours (Telegram) | Alerte Concours Tunisie"
    desc = (f"Conditions d'Alertes concours : {p3} DT / 3 mois ou {pa} DT / an, "
            "pas de renouvellement automatique, paiement D17, izi, Flouci ou Wafacash, données personnelles et arrêt.")
    res["alertes/conditions/"] = page("alertes/conditions/", "../../", titre, desc, hero, contenu, v, maj)
    return res


def ecrire(chemin, contenu):
    f = os.path.join(RACINE, chemin, "index.html") if not chemin.endswith(".html") else os.path.join(RACINE, chemin)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, "w", encoding="utf-8", newline="\n").write(contenu)


PLAN_GOUV_MIN = 3
PLAN_FICHES = 40


def plan_reduit(pages, sans_index, ouverts):
    """Adresses FRANÇAISES gardées dans le plan du site (VIS.3, 27/11/2026) ; voir l'appel dans construire()."""
    par_g = {}
    for c in ouverts:
        par_g[c["gouvernorat"]] = par_g.get(c["gouvernorat"], 0) + 1
    fiches = [f"concours/{c['id']}/" for c in sorted(ouverts, key=lambda c: (-(c.get("postes") or 0), c.get("cloture_candidatures") or "9999", str(c["id"])))]
    fiches = [f for f in fiches if f in pages and f not in sans_index][:PLAN_FICHES]
    mois = sorted(c for c in pages if re.fullmatch(r"rapports/\d{4}-\d{2}/", c))
    garde = []
    for c in pages:
        if c in sans_index:
            continue
        if c.startswith("concours/"):
            ok = c in fiches
        elif c.startswith("gouvernorat/"):
            g = c.split("/")[1]
            ok = g == "national" or par_g.get(g, 0) >= PLAN_GOUV_MIN
        elif re.fullmatch(r"rapports/\d{4}-\d{2}/", c):
            ok = c == mois[-1]
        else:
            ok = True
        if ok:
            garde.append(c)
    return garde


def construire(jour):
    d, ouverts = charger(jour)
    maj = d.get("lu_le", "")
    FICHES.clear(); FICHES.update(fiches_gardees(d, jour))     # § 72 : fiches en ligne après ce passage
    v = hashlib.sha1("".join(open(os.path.join(RACINE, "assets", f), "rb").read().decode("utf-8", "ignore") for f in ("clicvia-ds/clicvia-ds.css", "style.css", "page.js", "moteur-commun.js", "son.js", "app.js", "avis.js", "pass-commun.js", "pass-reglages.js")).encode()).hexdigest()[:8]
    cm, cg = comptes(ouverts)
    urgents = sum(1 for c in ouverts if c.get("cloture_candidatures") and 0 <= (dt.date.fromisoformat(c["cloture_candidatures"]) - dt.date.fromisoformat(jour)).days < 7)
    postes = sum(c.get("postes") or 0 for c in ouverts)
    pages = {}
    sans_index = set()       # pages « noindex » (métier sans concours ouvert) : jamais dans le plan du site
    actus = charger_actus()

    # --- accueil
    # 16/12/2026 TITRES.COURTS (§ 93) : titre en 2 lignes voulues, phrase dessous ≤ 14 mots (<title> SEO inchangé)
    hero = f"""    <h1>{L("Tous les concours publics<br>ouverts en Tunisie", "كل المناظرات العمومية<br>المفتوحة في تونس")}</h1>
    <p class="intro">{L("Date limite, postes et lien officiel, par gouvernorat et métier, chaque jour.",
                         "آخر أجل، عدد الخطط والرابط الرسمي، حسب الولاية والاختصاص. تحيين يومي.")}</p>"""
    faq = [("Où s'inscrire à un concours public en Tunisie ?", "Sur le portail officiel des concours publics, www.concours.gov.tn (identifiant : numéro de carte d'identité). Certains organismes demandent aussi une inscription sur leur propre site."),
           ("Les concours sont-ils classés par gouvernorat ?", "Oui. Chaque concours est classé dans le gouvernorat de l'organisme ; un concours national (ministère, office national) est ouvert à toute la Tunisie et apparaît dans chaque gouvernorat."),
           ("Ce site est-il officiel ?", "Non. C'est un site indépendant et gratuit qui reprend chaque jour la liste officielle ; seul le portail officiel fait foi.")]
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "Alerte Concours Tunisie", "alternateName": "تنبيه المناظرات تونس",
               "url": URL_SITE, "inLanguage": ["fr", "ar"],
               "description": "Tous les concours publics ouverts en Tunisie, par gouvernorat et par métier, avec la date limite et le lien officiel. Mis à jour chaque jour.",
               "publisher": {"@type": "Organization", "name": "Clicvia", "url": "https://clicvia.com/", "sameAs": ["https://www.facebook.com/1327283777142447"]}}
    jsonld = ('<script type="application/ld+json">\n' + json.dumps(site_ld, ensure_ascii=False) + "\n</script>\n"
              + '<script type="application/ld+json">\n' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]}, ensure_ascii=False) + "\n</script>\n")
    contenu = f"""<section class="carte resume" {ATTR("aria-label", "Résumé", "ملخص")}>
  <div class="r-nouveaux" id="r-nouveaux"><b>0</b><span>{L("nouveaux", "جديدة")}</span></div>
  <div class="r-ouverts" id="r-ouverts"><b>{len(ouverts)}</b><span>{L("concours ouverts", "مناظرة مفتوحة")}</span></div>
  <div class="r-urgent" id="r-urgent"><b>{urgents}</b><span>{L("clôturent sous 7 jours", "تنتهي خلال 7 أيام")}</span></div>
</section>
<p class="postes-total">{L(f"{postes} postes à pourvoir en tout", f"{ISO(postes)} خطة للانتداب في المجموع")}</p>
<section class="carte bientot" id="bientot" hidden aria-labelledby="bientot-titre">
  <h2 id="bientot-titre">{L("⏰ Inscriptions qui se terminent bientôt", "⏰ ترشحات تنتهي قريبًا")}</h2>
  <ol class="bientot-liste" id="bientot-liste"></ol>
</section>
{bouton_alertes("", "alertes-accueil")}
{filtres(ouverts)}
{liste_html(ouverts, "", jour, "Aucun concours ouvert pour ce choix. Essayez un autre métier ou tous les gouvernorats.", "لا توجد مناظرة مفتوحة لهذا الاختيار. جرّب اختصاصًا آخر أو كل الولايات.")}
<h2 class="titre-section" id="gouvernorats">{L("Par gouvernorat", "حسب الولاية")}</h2>
<section class="carte">{grille(GOUVS + [G.NATIONAL], "", "gouvernorat", cg, "grille-gouv")}
<p class="note">{L("Les concours nationaux (ministères, offices nationaux) sont ouverts à toute la Tunisie : ils sont comptés dans chaque gouvernorat.", "المناظرات الوطنية (الوزارات والدواوين الوطنية) مفتوحة لكل الجمهورية: تُحتسب في كل ولاية.")}</p></section>
<h2 class="titre-section" id="metiers">{L("Par métier", "حسب الاختصاص")}</h2>
<section class="carte">{grille(METIERS, "", "metier", cm, "grille-metiers")}</section>
{f'<h2 class="titre-section" id="actualites">{L("Dernières actualités des concours", "آخر أخبار المناظرات")}</h2><div class="actus" data-court="1" data-choix="1,2,5,10">{"".join(actu_html(x, "") for x in actus[:10])}</div><p><a class="btn" href="actualites/">{L("Toutes les actualités (résultats, convocations…)", "كل الأخبار (النتائج، الاستدعاءات…)")}</a></p>' if actus else ""}
<p><a class="btn" href="ministeres/">{L("Concours annoncés sur les sites des ministères", "المناظرات المعلنة في مواقع الوزارات")}</a> <a class="btn" href="rapports/">{L("Rapports du mois : les concours en chiffres", "التقارير الشهرية: المناظرات بالأرقام")}</a></p>
<section class="carte"><h2>{L("Comment s'inscrire ?", "كيف تترشح؟")}</h2><p>{L("L'inscription se fait toujours sur le portail officiel. Notre guide explique les étapes une par une.", "الترشح يتم دائمًا في البوابة الرسمية. دليلنا يشرح المراحل واحدة بواحدة.")}</p>
<a class="btn" href="guide-inscription/">{L("Lire le guide d'inscription", "اقرأ دليل الترشح")}</a>
{LIENS_DOSSIER}
<p class="lien-comment"><a href="a-propos/">{L("Comment fonctionne le site ?", "كيف يعمل الموقع؟")}</a></p></section>
{AVIS}"""
    hero = hero_carte(ouverts, "", hero)
    pages[""] = page("", "", f"Concours Tunisie {jour[:4]} : tous les concours ouverts par gouvernorat",   # année du jour (jamais figée)
                     f"{len(ouverts)} concours publics ouverts en Tunisie, dans les 24 gouvernorats : date limite, postes, lien officiel. Mis à jour chaque jour. مناظرات تونس.",
                     hero, contenu, v, maj, jsonld)

    # --- gouvernorats (24 + national)
    for s, fr, ar in GOUVS + [G.NATIONAL]:
        cs = [c for c in ouverts if c["gouvernorat"] == s or (s != "national" and c["gouvernorat"] == "national")]
        locaux = sum(1 for c in cs if c["gouvernorat"] == s)
        titre_fr = f"Concours à {fr}" if s != "national" else "Concours nationaux (toute la Tunisie)"
        titre_ar = f"المناظرات في ولاية {ar}" if s != "national" else "المناظرات الوطنية (كل الجمهورية)"
        DESC_AR[f"gouvernorat/{s}/"] = (f"المناظرات العمومية المفتوحة في ولاية {ar}: {locaux} مناظرة لهياكل الولاية و{len(cs) - locaux} مناظرة وطنية مفتوحة لكل تونس. الاختصاصات، آخر أجل للترشح والرابط الرسمي."
                                         if s != "national" else f"كل المناظرات الوطنية المفتوحة لكل تونس: {len(cs)} مناظرة، حسب الاختصاص، مع آخر أجل للترشح والرابط الرسمي لكل مناظرة.")
        hero = f"""{fil("../../", fr, ar)}
    <h1>{L(titre_fr, titre_ar)}</h1>
    <p class="intro">{L(f"{locaux} concours d'organismes de ce gouvernorat" + (f" + {len(cs) - locaux} concours nationaux ouverts à toute la Tunisie." if s != "national" else "."),
                         f"{ISO(locaux)} مناظرة لهياكل هذه الولاية" + (f" + {ISO(len(cs) - locaux)} مناظرة وطنية مفتوحة لكل الجمهورية." if s != "national" else "."))}</p>"""
        contenu = f"""{bouton_alertes("../../", gouv=s)}
{filtres(cs, avec_gouv=False)}
{encadre_gouv(s, fr, ar, len(cs)) if cs else ""}
{liste_html(cs, "../../", jour, "Aucun concours ouvert pour ce gouvernorat aujourd'hui.", "لا توجد مناظرة مفتوحة في هذه الولاية اليوم.")}
<h2 class="titre-section">{L("Autres gouvernorats", "ولايات أخرى")}</h2>
<section class="carte">{grille([x for x in GOUVS + [G.NATIONAL] if x[0] != s], "../../", "gouvernorat", cg, "grille-gouv")}</section>"""
        if s != "national":
            hero = hero_carte(ouverts, "../../", hero, s)
        pages[f"gouvernorat/{s}/"] = page(f"gouvernorat/{s}/", "../../", titre70(f"{titre_fr} 2026 : {len(cs)} concours ouverts | Alerte Concours Tunisie", f"{titre_fr} 2026 : {len(cs)} concours ouverts"),
                                          f"{titre_fr} : {len(cs)} concours ouverts, date limite, postes et lien officiel. {titre_ar}.", hero, contenu, v, maj)

    # --- métiers
    for s, fr, ar in METIERS:
        cs = [c for c in ouverts if c["metier"] == s]
        autres_m = f"""<h2 class="titre-section">{L("Autres métiers", "اختصاصات أخرى")}</h2>
<section class="carte">{grille([x for x in METIERS if x[0] != s], "../../", "metier", cm, "grille-metiers")}</section>"""
        if not cs:   # VS.4 (18/10/2026) : jamais « 0 concours ouvert » ; message utile, page noindex et hors du plan du site
            hero = f"""{fil("../../", fr, ar)}
    <h1>{L(f"Concours : {fr}", f"مناظرات: {ar}")}</h1>
    <p class="intro">{L(f"Aucun concours de ce métier n'est ouvert aujourd'hui. {len(ouverts)} concours sont ouverts dans d'autres métiers.",
                         f"لا توجد مناظرة مفتوحة في هذا الاختصاص اليوم. {ISO(len(ouverts))} مناظرة مفتوحة في اختصاصات أخرى.")}</p>"""
            contenu = f"""{bouton_alertes("../../", metier=s)}
{metier_vide_html(s, fr, ar, ouverts, cm, "../../")}
{autres_m}"""
            DESC_AR[f"metier/{s}/"] = f"مناظرات {ar} في تونس: لا توجد مناظرة مفتوحة اليوم. اشترك في التنبيهات لتُعلَم عند فتح مناظرة جديدة، أو اطّلع على كل المناظرات المفتوحة."
            pages[f"metier/{s}/"] = page(f"metier/{s}/", "../../", f"Concours {fr} Tunisie 2026 : aucun ouvert aujourd'hui | Alerte Concours Tunisie",
                                         f"Concours {fr.lower()} en Tunisie : aucun ouvert aujourd'hui. Alertes Telegram dès l'ouverture, et tous les concours ouverts. مناظرات {ar}.",
                                         hero, contenu, v, maj, indexer=False)
            sans_index.add(f"metier/{s}/")
            continue
        hero = f"""{fil("../../", fr, ar)}
    <h1>{L(f"Concours : {fr}", f"مناظرات: {ar}")}</h1>
    <p class="intro">{L(f"{len(cs)} concours ouvert{'s' if len(cs) > 1 else ''} dans toute la Tunisie. Filtrez par gouvernorat.", f"{ISO(len(cs))} مناظرة مفتوحة في كل الجمهورية. اختر الولاية.")}</p>"""
        contenu = f"""{bouton_alertes("../../", metier=s)}
{filtres(cs, avec_metier=False)}
{encadre_metier(s, fr, ar, len(cs))}
{liste_html(cs, "../../", jour, "Aucun concours ouvert pour ce métier aujourd'hui. <a href='../../alertes/' data-clic='alertes-metier'>Recevoir une alerte</a> · <a href='../../#liste'>tous les concours ouverts</a>", "لا توجد مناظرة مفتوحة في هذا الاختصاص اليوم. <a href='../../alertes/' data-clic='alertes-metier'>تلقَّ تنبيهًا</a> · <a href='../../#liste'>كل المناظرات المفتوحة</a>")}
{autres_m}"""
        DESC_AR[f"metier/{s}/"] = f"مناظرات {ar} في تونس: {len(cs)} مناظرة مفتوحة، مرتبة حسب الولاية، مع آخر أجل للترشح والرابط الرسمي لكل مناظرة. تنبيهات على تيليغرام عند فتح مناظرة جديدة."
        pages[f"metier/{s}/"] = page(f"metier/{s}/", "../../", f"Concours {fr} Tunisie 2026 : {len(cs)} ouvert{'s' if len(cs) > 1 else ''} | Alerte Concours Tunisie",
                                     f"Concours {fr.lower()} en Tunisie : {len(cs)} ouvert{'s' if len(cs) > 1 else ''}, par gouvernorat, date limite et lien officiel. مناظرات {ar}.", hero, contenu, v, maj)

    # --- une page par concours (08/10/2026, plan Google « une page par recherche ») : tous les concours du tableau officiel,
    # ouverts ou clos (les résultats arrivent après la clôture) ; aucune page vide, toujours le lien officiel.
    tous = d["concours"]
    for c in tous:
        m, g = M_PAR[c["metier"]], G_PAR[c["gouvernorat"]]
        lim, fin = c.get("cloture_candidatures") or "", c.get("cloture_concours") or ""
        ouvert = not lim or lim >= jour
        postes = c.get("postes")
        p_fr = f"{postes} poste{'s' if postes and postes > 1 else ''}" if postes else ""
        if ouvert:
            reste = (dt.date.fromisoformat(lim) - dt.date.fromisoformat(jour)).days if lim else None
            etat = L(f"Inscriptions ouvertes jusqu'au {dfr(lim)}" + (f" ({'aujourd’hui' if reste == 0 else 'demain' if reste == 1 else f'encore {reste} jours'})" if reste is not None else "") if lim else "Inscriptions ouvertes",
                     f"الترشح مفتوح إلى غاية {ISO(dfr(lim))}" if lim else "الترشح مفتوح")
        else:
            etat = L(f"Inscriptions closes depuis le {dfr(lim)}", f"انتهى أجل الترشح في {ISO(dfr(lim))}")
        lignes = [("N° du concours", "عدد المناظرة", ISO(E(c["id"]))), ("Décision", "القرار", f'<span dir="rtl" lang="ar">{E(c.get("decision"))}</span>'),
                  ("Organisme", "الهيكل", f'<span dir="rtl" lang="ar">{E(c["organisme"])}</span>'),
                  ("Grade", "الخطة", f'<span dir="rtl" lang="ar">{E(c["grade"])}</span>'),
                  ("Niveau demandé (indication)", "المستوى المطلوب (للإشارة)", niveau_fiche(c)),
                  ("Postes", "عدد الخطط", L(p_fr or "voir le portail", ISO(postes) if postes else "انظر البوابة")),
                  ("Clôture des candidatures", "آخر أجل للترشح", L(dfr(lim) or "non indiquée", ISO(dfr(lim)) if lim else "غير مذكور")),
                  ("Clôture du concours", "ختم المناظرة", L(dfr(fin) or "non indiquée", ISO(dfr(fin)) if fin else "غير مذكور")),
                  ("Résultats", "النتائج", resultat(c)),
                  ("Gouvernorat", "الولاية", f'<a href="../../gouvernorat/{g[0]}/">{L(E(g[1]), g[2])}</a>'),
                  ("Métier", "الاختصاص", f'<a href="../../metier/{m[0]}/">{L(E(m[1]), m[2])}</a>')]
        table = "".join(f"<tr><th>{L(a, b)}</th><td>{v_}</td></tr>" for a, b, v_ in lignes)
        proches = [x for x in ouverts if x["id"] != c["id"] and (x["metier"] == c["metier"] or x["gouvernorat"] == c["gouvernorat"])][:8]
        autres = "".join(f'<li><a href="../{E(x["id"])}/" dir="rtl" lang="ar">{E(x["grade"])} — {E(x["organisme"])}</a></li>' for x in proches)
        hero = f"""{fil("../../", f"Concours n° {E(c['id'])}", f"المناظرة عدد {ISO(E(c['id']))}")}
    <h1 dir="rtl" lang="ar">{E(c["grade"])}</h1>
    <p class="intro" dir="rtl" lang="ar">{E(c["organisme"])}</p>
    <p class="intro">{etat}</p>"""
        contenu = f"""{encadre_fiche(c, jour)}
<section class="carte"><h2>{L("Le concours", "المناظرة")}</h2>
<table class="fiche-concours">{table}</table>
{lien_officiel(c, detail=True)}
<p class="note">{L("Informations reprises du tableau officiel des concours publics. Seul le portail officiel fait foi : lisez toujours l'avis officiel (conditions, pièces, dates).", "معطيات مأخوذة من الجدول الرسمي للمناظرات العمومية. البوابة الرسمية هي المرجع الوحيد: اطّلع دائمًا على البلاغ الرسمي (الشروط، الوثائق، الآجال).")}</p></section>
<section class="carte"><h2>{L("Comment s'inscrire ?", "كيف تترشح؟")}</h2><p>{L("Sur le portail officiel, avec le numéro de votre carte d'identité. Notre guide explique les étapes une par une.", "في البوابة الرسمية، برقم بطاقة التعريف الوطنية. دليلنا يشرح المراحل واحدة بواحدة.")}</p>
<a class="btn" href="../../guide-inscription/">{L("Lire le guide d'inscription", "اقرأ دليل الترشح")}</a></section>
{bouton_alertes("../../", metier=m[0], gouv=g[0])}
{(lambda la: f'<h2 class="titre-section">{L("Actualités de cet organisme", "أخبار هذا الهيكل")}</h2><div class="actus">{"".join(actu_html(x, "../../") for x in la)}</div>' if la else "")([x for x in actus if c["id"] in x.get("concours", [])][:6])}
{f'<section class="carte"><h2>{L("Autres concours ouverts proches", "مناظرات مفتوحة قريبة")}</h2><ul class="liens-concours">{autres}</ul></section>' if autres else ""}"""
        # SEO (08/11/2026) : le numéro dans le titre -> jamais deux pages de concours avec le même titre après la coupe à 70 caractères
        titre = f"Concours {m[1]} n° {c['id']} : {c['grade']} — {c['organisme']}" + (f" ({p_fr})" if p_fr else "")
        desc = (f"Concours n° {c['id']} : {c['grade']}, {c['organisme']}" + (f", {p_fr}" if p_fr else "")
                + (f". Inscription jusqu'au {dfr(lim)}" if ouvert and lim else f". Inscriptions closes le {dfr(lim)}" if lim else "")
                + ". Lien officiel, guide d'inscription, état des résultats. مناظرة.")
        fil_ld = ('<script type="application/ld+json">\n' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Alerte Concours Tunisie", "item": URL_SITE},
            {"@type": "ListItem", "position": 2, "name": f"Concours {m[1]}", "item": URL_SITE + f"metier/{m[0]}/"},
            {"@type": "ListItem", "position": 3, "name": f"Concours n° {c['id']}", "item": URL_SITE + f"concours/{c['id']}/"}]}, ensure_ascii=False) + "\n</script>\n")
        DESC_AR[f"concours/{c['id']}/"] = (f"المناظرة عدد {c['id']}: {c['grade']}، {c['organisme']}" + (f"، {postes} خطة" if postes else "")
                                             + (f". آخر أجل للترشح {dfr(lim)}" if ouvert and lim else f". انتهى أجل الترشح في {dfr(lim)}" if lim else "")
                                             + ". الرابط الرسمي، دليل الترشح، حالة النتائج.")
        if str(c["id"]) not in FICHES:                # § 72 (27/11/2026) : fiche terminée = retirée (plus de noindex accumulés)
            continue
        perimee = False
        pages[f"concours/{c['id']}/"] = page(f"concours/{c['id']}/", "../../", titre[:150] + " | Alerte Concours Tunisie", desc, hero, contenu, v, maj, fil_ld,
                                             indexer=not perimee)
        if perimee:
            sans_index.add(f"concours/{c['id']}/")

    # --- actualités du portail (08/10/2026) : nouveaux concours, candidatures acceptées, convocations, résultats, reports
    if actus:
        compte_t = {}
        for x in actus: compte_t[x["type"]] = compte_t.get(x["type"], 0) + 1
        puces = "".join(f'<a class="pastille" href="#t-{k}">{L(TYPES_ACTU[k][1], TYPES_ACTU[k][2])} ({n})</a>' for k, n in compte_t.items())
        blocs = ""
        for k in [t[0] for t in A.TYPES + [A.AUTRE]]:
            la = [x for x in actus if x["type"] == k]
            if la:
                blocs += f'<h2 class="titre-section" id="t-{k}">{L(TYPES_ACTU[k][1], TYPES_ACTU[k][2])}</h2><div class="actus">{"".join(actu_html(x, "../") for x in la)}</div>'
        hero = f"""{fil("../", "Actualités", "الأخبار")}
    <h1>{L("Actualités des concours : résultats, convocations, candidatures acceptées", "أخبار المناظرات: النتائج، الاستدعاءات، قبول الترشحات")}</h1>
    <p class="intro">{L(f"Les {len(actus)} derniers avis publiés sur le portail officiel des concours publics, classés par type. Mis à jour chaque jour.", f"آخر {ISO(len(actus))} بلاغًا منشورًا في البوابة الرسمية للمناظرات العمومية، مصنفة حسب النوع. تحيين يومي.")}</p>"""
        contenu = f"""<section class="carte"><p class="puces-actu">{puces} <a class="pastille" href="../ministeres/">{L("Sites des ministères", "مواقع الوزارات")}</a></p>
<p class="note">{L("Résumés des avis officiels. Lisez toujours l'avis complet sur le portail officiel : seul lui fait foi.", "ملخصات للبلاغات الرسمية. اقرأ دائمًا البلاغ كاملًا في البوابة الرسمية: هي المرجع الوحيد.")}</p></section>
{blocs}
{bouton_alertes("../", "alertes-actualites")}"""
        pages["actualites/"] = page("actualites/", "../", "Actualités des concours en Tunisie : résultats, convocations, admis | Alerte Concours Tunisie",
                                    f"Résultats, listes des admis, convocations et nouveaux concours publiés sur le portail officiel des concours publics : {len(actus)} avis, mis à jour chaque jour. نتائج المناظرات.",
                                    hero, contenu, v, maj)

    # --- annonces des sites des ministères (veille hebdomadaire, 08/10/2026)
    pages["ministeres/"] = page_ministeres(v, maj, jour)

    # --- guide d'inscription
    etapes = "".join(f'<li><b>{L(E(tf), ta)}</b><p>{L(E(df), da)}</p></li>' for tf, ta, df, da in GUIDE)
    hero = f"""{fil("../", "S'inscrire à un concours", "كيف تترشح لمناظرة")}
    <h1>{L("Comment s'inscrire à un concours public", "كيف تترشح لمناظرة عمومية")}</h1>
    <p class="intro">{L("Les 5 étapes sur le portail officiel des concours publics, d'après le guide officiel du candidat.", "المراحل الخمس في البوابة الرسمية للمناظرات العمومية، حسب الدليل الرسمي للمترشح.")}</p>"""
    contenu = f"""<section class="carte"><ol class="etapes">{etapes}</ol>
<a class="btn" href="{URL_PORTAIL}" target="_blank" rel="noopener">{L("Ouvrir le portail officiel", "افتح البوابة الرسمية")}</a></section>
{bouton_alertes("../", "alertes-guide")}"""
    pages["guide-inscription/"] = page("guide-inscription/", "../", "S'inscrire à un concours public en Tunisie (concours.gov.tn) : les étapes | Alerte Concours Tunisie",
                                       "Comment s'inscrire à un concours public en Tunisie sur concours.gov.tn : créer son compte, trouver le concours, postuler, suivre les résultats.", hero, contenu, v, maj)

    # --- alertes (abonnement Telegram) et conditions
    pages.update(pages_alertes(v, maj, ouverts, jour))

    # --- « Comment fonctionne le site ? » (règle commune § 44, Ahmed 25/10/2026) : à mettre à jour à CHAQUE modification visible,
    # dans le même envoi ; test FONCTIONS dans tools/test_site.mjs (une fonction du site absente de cette page = test rouge)
    pages["a-propos/"] = page_a_propos(v, maj)

    # --- rapports du mois (18/10/2026, règle commune § 25) : lus dans donnees/rapports.json (robot/rapports.py), jamais recalculés ici
    hist_rap, images = RAP.charger_hist(), AP.disponible()
    rap, rap_dates = RAP.pages(sys.modules[__name__], hist_rap, v, maj, images=images)
    pages.update(rap)
    if images:                                       # une image par rapport ; les anciennes (autres chiffres) sont effacées
        for m in hist_rap.get("mois", {}):
            rel, titre_img, mois_img, chiffre, sous = RAP.apercu(hist_rap, m)
            dossier = os.path.join(RACINE, os.path.dirname(rel))
            for f in (os.listdir(dossier) if os.path.isdir(dossier) else []):
                if f.startswith("apercu-") and f.endswith(".jpg") and f != os.path.basename(rel):
                    os.remove(os.path.join(dossier, f))
            if not os.path.exists(os.path.join(RACINE, rel)):
                AP.fabriquer(os.path.join(RACINE, rel), titre_img, mois_img, chiffre, sous)

    # UNE ADRESSE PAR LANGUE (08/11/2026, robot/langues.py) : <chemin> en français seul, ar/<chemin> en arabe seul, hreflang entre les deux
    LG.MIROIR.clear(); LG.MIROIR.update(pages)
    for chemin, h in pages.items():
        fr, ar = LG.versions(h, chemin)
        ecrire(chemin, fr)
        ecrire("ar/" + chemin, ar)
    brancher_ds_disque(RACINE)               # clicvia-ds (§ 91) : anciennes pages du disque comprises
    LG.nettoyer(RACINE)                      # page arabe sans page française du jour (ancien concours) = retirée
    print(f"fiches de concours terminées retirées (§ 72) : {retirer_fiches_terminees(FICHES)}")
    print(f"pages sans lien vers une fiche retirée (§ 72) : {delier_fiches_retirees(FICHES)} corrigée(s)")
    ajouter_encadre_anciennes({str(c["id"]) for c in d["concours"]}, jour, v)   # 25/11/2026 : encadré des alertes aussi sur les anciennes fiches
    caches_anciennes({str(c["id"]) for c in d["concours"]})   # 28/11/2026 (§ 73) : description française sans mot-clé arabe final
    # LANGUES.LIENS (10/12/2026) : sur TOUTES les pages (anciennes fiches comprises) lien <a hreflang> lisible sans script vers l'autre
    # langue, <meta http-equiv="content-language">, titre <= 60 (fr) / 70 (ar) sans « … », description <= 155 (robot/langues.py)
    print(f"pages mises à niveau (LANGUES.LIENS) : {LG.mettre_a_niveau_tout(RACINE)}")
    # plan du site (25/11/2026, plan Google B.2) : date = dernier VRAI changement de chaque page (robot/lastmod.py, mémoire
    # donnees/lastmod.json : empreinte sans dates ni ?v=), jamais « aujourd'hui » pour tout ; un rapport du mois garde la date de ses chiffres
    import lastmod as LM
    # PLAN DU SITE RÉDUIT (VIS.3 point 2, 27/11/2026 ; « fais l'ordre 3 → 1 → 2 → 4 » d'Ahmed ; règle commune § 72) : Google prenait
    # très peu de pages du domaine ; le plan ne garde que les pages principales, les métiers, les gouvernorats d'au moins
    # PLAN_GOUV_MIN concours ouverts (+ « national »), les PLAN_FICHES fiches de concours OUVERTS qui offrent le plus de postes et le
    # DERNIER rapport du mois ; chaque page avec sa page arabe (tout hreflang pointe vers le plan). Le reste reste EN LIGNE, sans noindex.
    gardees = plan_reduit(pages, sans_index, ouverts)
    adresses = gardees + ["ar/" + c for c in gardees]
    compte_a_rebours = [re.compile(r'<small class="reste">.*?</small>', re.S), re.compile(r'data-panne="\d"'),
                        re.compile(r'<div class="alerte-panne[^"]*" id="alerte-panne"[^>]*>.*?</div>', re.S), re.compile(r"\((?:encore \d+ jours|demain|aujourd’hui)\)")]
    DATES = LM.dates(RACINE, [a + "index.html" for a in adresses], jour, "donnees/lastmod.json", compte_a_rebours)
    open(os.path.join(RACINE, "sitemap.xml"), "w", encoding="utf-8", newline="\n").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "".join(f"  <url><loc>{URL_SITE}{a}</loc><lastmod>{rap_dates.get(a[3:] if a.startswith('ar/') else a) or DATES.get(a + 'index.html') or jour}</lastmod>{LG.alternes_plan(a)}</url>\n" for a in adresses)
        + "</urlset>\n")
    # page vidéo de présentation (02/12/2026) : video/ tirée de la page À propos (mêmes en-tête, pied, CSP, ?v=), hors du plan du site
    # réduit (tools/page_video.json « plan »: false) ; vidéo fabriquée par l'outil vidéos d'Ahmed (assets/video/)
    sys.path.insert(0, os.path.join(RACINE, "tools"))
    from page_video import pages_video
    pages_video(RACINE)
    LG.mettre_a_niveau_tout(RACINE)          # LANGUES.LIENS : pages vidéo (content-language, titre <= 60)
    open(os.path.join(RACINE, "robots.txt"), "w", encoding="utf-8", newline="\n").write(
        "# Assistants IA qui répondent à une question en citant leur source : bienvenus (référencement sur les IA, 13/10/2026)\nUser-agent: OAI-SearchBot\nUser-agent: ChatGPT-User\nUser-agent: PerplexityBot\nUser-agent: Perplexity-User\nUser-agent: Claude-SearchBot\nUser-agent: Claude-User\nUser-agent: MistralAI-User\nUser-agent: DuckAssistBot\nAllow: /\n\n"
        + "# Moteurs de recherche : bienvenus\n" + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in ("Googlebot", "Bingbot", "DuckDuckBot", "YandexBot", "Applebot"))
        + "# Robots d'entraînement d'IA et aspirateurs de sites : interdits\n"
        + "".join(f"User-agent: {b}\nDisallow: /\n\n" for b in ("GPTBot", "CCBot", "ClaudeBot", "Claude-Web", "anthropic-ai", "Google-Extended", "Bytespider",
                                                               "Amazonbot", "Applebot-Extended", "Meta-ExternalAgent", "FacebookBot", "Diffbot", "Omgilibot",
                                                               "omgili", "cohere-ai", "ImagesiftBot", "HTTrack", "WebCopier", "WebZIP", "Offline Explorer",
                                                               "wget", "SiteSnagger"))
        + f"User-agent: *\nAllow: /\n\nSitemap: {URL_SITE}sitemap.xml\n")
    json.dump({"id": "/", "name": "Alerte Concours Tunisie", "short_name": "Alerte Concours",
               "description": "Tous les concours publics ouverts en Tunisie, par gouvernorat et par métier.", "start_url": "./", "scope": "./",
               "display": "standalone", "lang": "fr", "dir": "auto", "theme_color": "#1F6B60", "background_color": "#F3F6F9",
               "icons": [{"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
                         {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
                         {"src": "assets/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]},
              open(os.path.join(RACINE, "manifest.webmanifest"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
    print(f"{len(pages)} pages, {len(ouverts)} concours ouverts, version {v}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--aujourdhui", default=dt.date.today().isoformat())
    construire(ap.parse_args().aujourdhui)
