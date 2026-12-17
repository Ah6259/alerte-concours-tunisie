# -*- coding: utf-8 -*-
"""UNE ADRESSE PAR LANGUE (08/11/2026, plan SEO d'Ahmed, phase 2 point 7 ; copie adaptée de robot/langues.py de l'Immobilier).

Avant : chaque page contenait tout le texte en français ET en arabe (spans data-l, l'autre langue cachée par le style), avec lang="fr".
Google voyait une page « française » à moitié arabe et ne l'indexait pas.
Maintenant, à partir de la page bilingue fabriquée par page() :
  - <chemin> (français) : sans les textes arabes ;
  - ar/<chemin> (arabe) : sans les textes français, lang="ar" dir="rtl", titre (H1 arabe) et description (1er paragraphe arabe) en arabe,
    fichiers (style, scripts, images, données) pris à la racine du site, pages restant dans ar/ ;
  - les deux pages se citent (hreflang fr / ar / x-default = fr) et ont chacune leur canonical ;
  - data-langue-fixe : la langue est celle de l'adresse ; le bouton de langue mène à l'autre adresse (assets/page.js).
"""
import html as H
import re

URL_SITE = "https://concours.clicvia.com/"
NOM_AR = "تنبيه المناظرات تونس"
BALISE = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b([^>]*?)(/?)>", re.S)
VIDES = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


_MOTS_VIDES = {"le", "la", "les", "des", "du", "de", "d’", "d'", "un", "une", "et", "ou", "à", "au", "aux", "en", "par", "pour", "sur", "votre",
               "vos", "son", "sa", "ses", "dans", "avec", "tous", "toutes", "في", "من", "على", "و", "إلى", "عن", "مع"}


def _fin_propre(t):
    """Fin de texte coupé : ni ponctuation pendante, ni parenthèse ouverte, ni petit mot vide (« … par », « … votre »)."""
    for _ in range(6):
        t = t.rstrip(" ,;:—–-·(،|")
        if t.count("(") > t.count(")"):
            t = t[:t.rfind("(")]
            continue
        mots = t.rsplit(" ", 1)
        if len(mots) == 2 and mots[1].lower() in _MOTS_VIDES:
            t = mots[0]
            continue
        break
    return t.rstrip(" ,;:—–-·(،|")


def titre_seo(t, maxi=70, suffixes=(" | Alerte Concours Tunisie", " | " + NOM_AR)):
    """SEO : titre <= maxi caractères (LANGUES.LIENS 10/12/2026 : 60 en français, 70 en arabe, JAMAIS de « … » ; avant : 70 et « … »,
    Bing coupe ou réécrit au-delà de 60). Un ancien titre déjà coupé « … » est repris sans le « … ». Le suffixe « | nom du site » saute
    s'il fait dépasser (le suffixe arabe est gardé et la base coupée) ; puis coupe au dernier séparateur s'il garde les 2/3 de la place,
    sinon au dernier mot entier (sans petit mot vide final)."""
    t = " ".join(str(t).split())
    suffixe = ""
    for sfx in suffixes:
        if t.endswith(sfx):
            t, suffixe = t[:-len(sfx)].rstrip(), sfx
            break
    for e in ("…", "..."):                                    # ancien titre coupé : on garde ce qui précède, sans le « … »
        if e in t:
            t = _fin_propre(t[:t.index(e)])
    if len(t) + len(suffixe) <= maxi:
        return t + suffixe
    suffixe = suffixe if suffixe.endswith(NOM_AR) else ""
    place = maxi - len(suffixe)
    if len(t) > place:
        t = re.sub(r"\s*\(\d+ postes?\)$", "", t)               # « (3 postes) » final : superflu dans un titre trop long
    if len(t) <= place:
        return t + suffixe
    i = max(t.rfind(sep, 0, place + 1) for sep in (" : ", " — ", " (", " – ", " · ", ", ", "، "))   # séparateur le plus à droite
    if i >= max(25, int(place * 0.66)):                        # on garde au moins les 2/3 de la place, sinon coupe au mot
        return _fin_propre(t[:i]) + suffixe
    return _fin_propre(t[:place + 1].rsplit(" ", 1)[0]) + suffixe


def desc_seo(d, maxi=155):
    """Description <= 155 caractères (LANGUES.LIENS 10/12/2026 ; avant 165) : coupée à la fin de la dernière phrase entière, sinon au
    dernier mot entier, sans « … » (un ancien « … » final est retiré s'il reste au moins 40 caractères)."""
    d = " ".join(str(d).split())
    if d.endswith("…") and len(_fin_propre(d[:-1])) >= 40:
        d = _fin_propre(d[:-1]) + "."
    if len(d) <= maxi:
        return d
    coupe = d[:maxi]
    i = max(coupe.rfind(". "), coupe.rfind(" ! "), coupe.rfind(" ? "), coupe.rfind("؟ "), coupe.rfind("۔ "))
    if i >= 60:
        return coupe[:i + 1].strip()
    return _fin_propre(d[:maxi].rsplit(" ", 1)[0]) + "."


def retirer_langue(page, autre):
    """Enlève chaque élément data-l="<autre>" (et tout ce qu'il contient), sauf dans les cartes d'annonces."""
    sortie, i, carte, saut = [], 0, 0, 0   # carte = profondeur des <article> depuis le début d'une carte d'annonce
    for m in BALISE.finditer(page):
        if m.start() < max(i, saut):
            continue
        ferme, nom, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if nom in ("script", "style") and not ferme:          # jamais de balise cherchée dans un script ou un style
            fin = page.find(f"</{nom}", m.end())
            saut = len(page) if fin < 0 else fin
            continue
        if nom == "article":
            if not ferme and (carte or re.search(r'class="annonce\b', attrs)):
                carte += 1
            elif ferme and carte:
                carte -= 1
            continue
        if ferme or carte or f'data-l="{autre}"' not in attrs:
            continue
        sortie.append(page[i:m.start()])
        if nom in VIDES or m.group(4):
            j = m.end()
        else:
            prof, j = 1, m.end()                               # fin de l'élément : même nom de balise, en comptant l'imbrication
            for n in BALISE.finditer(page, m.end()):
                if n.group(2).lower() != nom or n.group(4):
                    continue
                prof += -1 if n.group(1) else 1
                if prof == 0:
                    j = n.end()
                    break
            else:
                j = len(page)
        # un espace à la place de l'élément retiré : deux mots voisins ne se collent pas dans le texte lu (« civil » + « Kairouan »,
        # vu par la recherche au son) ; pas d'espace juste après une balise ouvrante ni juste avant la fermeture d'un titre
        # (<h1><span data-l="ar">…</span></h1> reste propre)
        avant = "".join(sortie)[-80:]
        suite = page[j:j + 4]
        if (suite and not suite[0].isspace() and not re.match(r"</h[1-6]", suite) and not re.match(r"</title", suite)
                and not re.search(r"<[a-zA-Z][^>]*>$", avant) and avant and not avant[-1].isspace()):
            sortie.append(" ")
        i = j
    sortie.append(page[i:])
    return "".join(sortie)


ATTRS_CACHES = ("aria-label", "title", "alt", "placeholder")
_BALISE_AR = re.compile(r"<[a-zA-Z][^<>]*\bdata-ar-(?:aria-label|title|alt|placeholder)=\"[^<>]*>")


def attributs_langue(page, langue):
    """Textes CACHÉS dans la langue de la page (28/11/2026, règle commune § 73, même mécanisme que l'Immobilier) : un attribut écrit
    en français suivi de data-ar-<nom>="…" (ATTR() de construire_site.py) prend la valeur arabe dans la page arabe ; data-ar-<nom> est
    retiré des deux pages."""
    def balise(m):
        b = m.group(0)
        for nom in ATTRS_CACHES:
            v = re.search(rf'\sdata-ar-{nom}="([^"]*)"', b)
            if not v:
                continue
            b = b.replace(v.group(0), "", 1)
            if langue == "ar":
                b = re.sub(rf'(\s{nom}=")[^"]*"', lambda x: x.group(1) + v.group(1) + '"', b, count=1)
        return b
    return _BALISE_AR.sub(balise, page)


def _texte(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", H.unescape(t)).replace("⁦", "").replace("⁩", "").strip()


def textes_arabes(page):
    """Titre et description arabes tirés de la page : le H1 et le premier paragraphe arabe qui suit."""
    h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", page, re.S)
    titre = ""
    if h1 and 'data-l="ar"' in h1.group(1):                    # le H1 entier, sans sa partie française
        titre = _texte(retirer_langue(h1.group(1), "fr"))
    desc = ""
    explicite = re.search(r'<meta name="description-ar" content="([^"]*)">', page)
    if explicite:
        return titre, H.unescape(explicite.group(1))
    debut = h1.end() if h1 else 0
    for m in re.finditer(r'<(p|span|div)\b[^>]*data-l="ar"[^>]*>(.*?)</\1>', page[debut:], re.S):
        t = _texte(m.group(2))
        if len(t) >= 40 and "clicvia.com" not in t and not re.match(r"^[^\w\u0600-\u06FF]", t):
            desc = t
            break
    if desc and len(desc) < 50 and titre:                 # 09/11/2026 (contrôle SEO : « description de 49 caractères » sur ar/rapports/2026-11/) :
        desc = titre + " — " + desc                       # un paragraphe trop court est précédé du titre arabe (>= 50 caractères)
    if len(desc) > 155:
        desc = desc_seo(desc)
    return titre, desc


MIROIR = set()        # chemins des pages fabriquées à ce passage (elles existent en arabe) ; rempli par construire_site.py


def _plus_un_niveau(url, chemin):
    """Adresse relative d'une page arabe (un dossier plus bas) : une page fabriquée à ce passage reste dans ar/ ; tout le reste
    (style, scripts, données, images, anciennes pages de concours plus dans les données, PDF…) est pris à la racine du site."""
    if not url or re.match(r"^([a-z][a-z0-9+.-]*:|//|/|#|\?)", url, re.I):
        return url
    p = url.split("#")[0].split("?")[0]
    if p == "" or p.endswith("/") or p in (".", ".."):
        if _resoudre(chemin, p) in MIROIR:
            return url
    return "../" + url


def _resoudre(chemin, rel):
    parts = [x for x in chemin.split("/")[:-1] if x]        # dossier de la page
    for x in rel.split("/"):
        if x in ("", "."):
            continue
        if x == "..":
            if parts:
                parts.pop()
        else:
            parts.append(x)
    return "/".join(parts) + ("/" if parts and (rel.endswith("/") or rel in ("", ".", "..")) else "")


def _reecrire_liens(page, chemin):
    def attr(m):
        nom, val = m.group(1), m.group(2)
        if nom == "srcset":
            morceaux = [s.strip() for s in val.split(",")]
            val = ", ".join(" ".join([_plus_un_niveau(s.split()[0], chemin)] + s.split()[1:]) for s in morceaux if s)
        else:
            val = _plus_un_niveau(val, chemin)
        return f'{nom}="{val}"'
    # attributs d'adresse hors des scripts JSON-LD (adresses absolues de toute façon)
    return re.sub(r'\b(href|src|srcset|action|poster)="([^"]*)"', attr, page)


def tete_langues(chemin):
    fr, ar = URL_SITE + chemin, URL_SITE + "ar/" + chemin
    return (f'<link rel="alternate" hreflang="fr" href="{fr}">\n<link rel="alternate" hreflang="ar" href="{ar}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{fr}">')


def versions(page, chemin):
    """chemin = dossier de la page ("" pour l'accueil, "metier/sante/"…). Renvoie (page française, page arabe)."""
    titre_ar, desc_ar = textes_arabes(page)
    if not titre_ar:
        titre_ar = re.search(r"<title>(.*?)</title>", page, re.S).group(1).split(" | ")[0]
    if not desc_ar:
        desc_ar = titre_ar
    tete = tete_langues(chemin)
    profondeur = chemin.count("/")
    vers_ar = "../" * profondeur + "ar/" + chemin            # bouton de langue : adresse relative de l'autre version
    vers_fr = "../" * (profondeur + 1) + chemin
    m = re.search(r'<html lang="fr" dir="ltr" translate="no" data-racine="([^"]*)"(?: class="ds")?>', page)
    if not m:
        raise SystemExit(f"ÉCHEC - {chemin or 'accueil'} : balise <html lang=\"fr\" … data-racine> attendue")
    racine = m.group(1)

    page = re.sub(r'\n?<meta name="description-ar" content="[^"]*">', "", page)
    fr = attributs_langue(retirer_langue(page, "ar"), "fr")
    fr = fr.replace('<link rel="canonical"', tete + '\n<link rel="canonical"', 1)
    fr = fr.replace(m.group(0), f'<html lang="fr" dir="ltr" translate="no" data-racine="{racine}" data-langue-fixe="fr" data-autre-langue="{vers_ar}" class="ds">', 1)

    ar = attributs_langue(retirer_langue(page, "fr"), "ar")
    ar = _reecrire_liens(ar, chemin)
    ar = ar.replace(m.group(0), f'<html lang="ar" dir="rtl" translate="no" data-racine="../{racine}" data-site="{racine}" data-langue-fixe="ar" data-autre-langue="{vers_fr}" class="ds">', 1)
    ar = ar.replace('fonts/figtree-latin.woff2" as="font"', 'fonts/noto-kufi-arabic.woff2" as="font"', 1)   # clicvia-ds (§ 91) : police de la page arabe
    url_ar = URL_SITE + "ar/" + chemin
    ar = re.sub(r'<link rel="canonical" href="[^"]*">', lambda x: tete + f'\n<link rel="canonical" href="{url_ar}">', ar, count=1)
    ar = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url_ar}">', ar, count=1)
    ar = ar.replace('<meta property="og:locale" content="fr_FR"><meta property="og:locale:alternate" content="ar_AR">',
                    '<meta property="og:locale" content="ar_AR"><meta property="og:locale:alternate" content="fr_FR">', 1)
    ar = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", ar, flags=re.S)   # données Google écrites en français : pas sur la page arabe
    t = H.escape(titre_seo(f"{titre_ar} | {NOM_AR}"), quote=False)
    ar = re.sub(r"<title>.*?</title>", lambda x: f"<title>{t}</title>", ar, count=1, flags=re.S)
    ar = re.sub(r'<meta property="og:title" content="[^"]*">', lambda x: f'<meta property="og:title" content="{H.escape(titre_ar)}">', ar, count=1)
    desc_ar = desc_seo(desc_ar)
    ar = re.sub(r'<meta name="description" content="[^"]*">', lambda x: f'<meta name="description" content="{H.escape(desc_ar)}">', ar, count=1)
    ar = re.sub(r'<meta property="og:description" content="[^"]*">', lambda x: f'<meta property="og:description" content="{H.escape(desc_ar)}">', ar, count=1)
    ar = ar.replace('<meta name="apple-mobile-web-app-title" content="Alerte Concours">', '<meta name="apple-mobile-web-app-title" content="تنبيه المناظرات">', 1)
    return fr, ar


def nettoyer(racine):
    """Retire chaque page arabe ar/<chemin> dont la page française <chemin> n'existe plus (07/11/2026 : un quartier passé
    sous 8 annonces perd sa page française, sa version arabe restait en ligne avec des liens vers une page disparue).
    08/11/2026 (robot Tests rouge) : SEULEMENT si la page française a disparu du disque. Un ancien concours sorti des données garde
    sa page française (jamais refaite) : sa page arabe doit rester aussi, sinon le bouton de langue et le hreflang mènent à une
    page absente (10 pages arabes retirées à tort par le robot du 08/11 au soir, restaurées depuis l'historique git)."""
    import os
    import shutil
    retirees = []
    base = os.path.join(racine, "ar")
    for dossier, sous, fichiers in os.walk(base, topdown=False):
        if "index.html" in fichiers:
            rel = os.path.relpath(dossier, base)
            fr = os.path.join(racine, "index.html") if rel == "." else os.path.join(racine, rel, "index.html")
            if not os.path.exists(fr):
                os.remove(os.path.join(dossier, "index.html"))
                retirees.append(rel)
        if dossier != base and not os.listdir(dossier):
            shutil.rmtree(dossier)
    return retirees


# ---- LANGUES.LIENS (10/12/2026, même réparation que Documents « BING.FR » commit c81712b) ----
# Bing montrait la page d'une langue aux recherches de l'autre : le <head> était juste (hreflang, canonical, lang) mais aucune page n'avait
# de lien <a> lisible SANS script vers l'autre langue (le bouton de langue est fabriqué par assets/page.js), et Bing ne prend hreflang que
# comme indice faible. Passage final sur TOUTES les pages du disque (pages du jour ET anciennes fiches de concours jamais refaites) :
#   1. <meta http-equiv="content-language"> = langue de <html lang> ;
#   2. lien <a href hreflang rel="alternate"> vers chaque autre version citée par les <link rel="alternate" hreflang>, à la fin du <main>
#      (la page vidéo, qui remplace le <main> de la page À propos, ne le garde donc pas) ;
#   3. <title> <= 60 (français) / 70 (arabe) sans « … », description <= 155.
TEXTE_AUTRE = {"ar": "Cette page en arabe", "fr": "هذه الصفحة بالفرنسية"}     # clé = langue VISÉE ; texte écrit dans la langue de la page (§ 73)


def mettre_a_niveau(h, rel):
    """h = page servie à l'adresse rel (« ar/concours/12/index.html »). Renvoie la page avec 1-2-3 ci-dessus (idempotent)."""
    import posixpath
    m = re.search(r'<html lang="(fr|ar)"', h)
    if not m or 'http-equiv="refresh"' in h:
        return h
    L = m.group(1)
    if 'http-equiv="content-language"' not in h:
        h = h.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta http-equiv="content-language" content="{L}">', 1)
    h = re.sub(r"<title>(.*?)</title>", lambda x: "<title>" + H.escape(titre_seo(H.unescape(x.group(1)), 70 if L == "ar" else 60), quote=False)
               + "</title>", h, count=1, flags=re.S)
    h = re.sub(r'(<meta (?:name="description"|property="og:description") content=")([^"]*)(")',
               lambda x: x.group(1) + H.escape(desc_seo(H.unescape(x.group(2)))) + x.group(3), h)
    dossier = posixpath.dirname(rel) or "."
    for hl, url in re.findall(r'<link rel="alternate" hreflang="(fr|ar)" href="([^"]*)">', h):
        if hl == L or not url.startswith(URL_SITE) or re.search(rf'<a\b[^>]*\shreflang="{hl}"', h):
            continue
        cible = url[len(URL_SITE):].rstrip("/") or "."
        href = posixpath.relpath(cible, dossier)
        href = "./" if href == "." else href.rstrip("/") + "/"
        lien = f'<p class="autre-langue"><a href="{href}" hreflang="{hl}" rel="alternate">{TEXTE_AUTRE[hl]}</a></p>\n'
        i = h.rfind("</main>")
        if i < 0:
            i = h.find('<footer id="pied"')
        if i < 0:
            raise SystemExit(f"ÉCHEC - {rel} : ni </main> ni <footer id=\"pied\"> (lien vers l'autre langue)")
        h = h[:i] + lien + h[i:]
    return h


def mettre_a_niveau_tout(racine):
    """Passe mettre_a_niveau() sur chaque index.html du site (hors outils). Renvoie le nombre de pages modifiées."""
    import os
    n = 0
    for dossier, sous, fichiers in os.walk(racine):
        sous[:] = [x for x in sous if x not in ("node_modules", ".git", "tools", "robot", "assets", "donnees")]
        if "index.html" not in fichiers:
            continue
        f = os.path.join(dossier, "index.html")
        rel = os.path.relpath(f, racine).replace(os.sep, "/")
        h0 = open(f, encoding="utf-8").read()
        h = mettre_a_niveau(h0, rel)
        if h != h0:
            open(f, "w", encoding="utf-8", newline="\n").write(h)
            n += 1
    return n


def alternes_plan(adresse):
    """Liens de langue d'une adresse du plan du site (mêmes adresses que le <head> : fr / ar / x-default = fr)."""
    c = adresse[3:] if adresse.startswith("ar/") else adresse
    return (f'\n    <xhtml:link rel="alternate" hreflang="fr" href="{URL_SITE}{c}"/><xhtml:link rel="alternate" hreflang="ar" href="{URL_SITE}ar/{c}"/>'
            f'<xhtml:link rel="alternate" hreflang="x-default" href="{URL_SITE}{c}"/>\n  ')
