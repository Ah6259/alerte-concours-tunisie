"""Niveau d'études demandé par un concours, déduit de son GRADE (08/12/2026, demande d'un visiteur : « tous les concours niveau Bac »).

Fonction publique tunisienne : chaque grade appartient à une catégorie (décret n° 99-12 du 4 janvier 1999, modifié par le décret
n° 2003-2338 pour A1) et chaque catégorie exige un diplôme minimum :
  A1 mastère / ingénieur · A2 maîtrise / licence · A3 bac + 2 · B baccalauréat · C enseignement secondaire · D niveau de base.
La catégorie écrite dans l'annonce (« صنف أ2 ») passe avant tout. Sinon : le grade connu. Grade inconnu -> None (« voir l'annonce »),
jamais deviné. Le niveau affiché est une INDICATION : l'annonce officielle fait foi (dit sur la page).
"""
import re

NIVEAUX = {          # code -> (fr, ar), du plus haut au plus bas
    "master": ("Mastère / ingénieur (bac + 5)", "ماجستير / مهندس (باكالوريا + 5)"),
    "licence": ("Licence / maîtrise (bac + 3 / 4)", "إجازة / أستاذية (باكالوريا + 3 / 4)"),
    "bac2": ("Bac + 2", "باكالوريا + 2"),
    "bac": ("Baccalauréat", "باكالوريا"),
    "secondaire": ("Niveau secondaire", "مستوى التعليم الثانوي"),
    "base": ("Sans diplôme (niveau de base)", "دون شهادة (مستوى أساسي)"),
}
CATEGORIE = {"أ1": "master", "أ2": "licence", "أ3": "bac2", "ب": "bac", "ج": "secondaire", "د": "base"}

# (motif sur le grade, niveau) : le premier qui correspond gagne ; les plus précis d'abord
GRADES = [
    (r"مهندس\s+أشغال", "licence"),                                   # ingénieur des travaux : A2
    (r"مهندس|معماري|طبيب|صيدلي|متصرف\s+مستشار|متصرف\s+عام|متصرف\s+رئيس", "master"),
    (r"ملحق", "licence"),                                            # attaché (d'inspection…) : A2
    (r"متصرف\s+مساعد|متصرّف\s+مساعد|فني\s+سام|واضع\s+برامج", "bac2"),
    (r"كاتب\s+تصرف|كاتب\s+تصرّف|تقني(?!\s+أول)", "bac"),
    (r"مستكتب", "secondaire"),
    (r"عون\s+استقبال|حارس|حراسة|سائق|عامل|عملة|منظف|نظافة|جنان|كهربائي|رافع", "base"),
    (r"متصرف|متصرّف", "licence"),                                    # administrateur (A2) : APRÈS « مساعد », « مستشار »…
]


def niveau(grade, texte=""):
    """Code de NIVEAUX ou None. `texte` = autres champs de l'annonce (catégorie écrite)."""
    tout = f"{grade or ''} {texte or ''}"
    m = re.search(r"صنف\s*(?:الفرعي\s*)?(أ\s*[123]|ب|ج|د)(?![ء-ي])", tout)
    if m:
        return CATEGORIE[m.group(1).replace(" ", "")]
    g = str(grade or "")
    for motif, code in GRADES:
        if re.search(motif, g):
            return code
    return None


if __name__ == "__main__":                       # tableau de contrôle : python robot/niveaux.py
    import collections, json, pathlib, sys
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.loads((pathlib.Path(__file__).resolve().parent.parent / "donnees" / "concours.json").read_text(encoding="utf-8"))
    c = collections.Counter()
    for x in d["concours"]:
        n = niveau(x.get("grade"))
        c[n] += 1
        print(f"{(NIVEAUX[n][0] if n else '— voir l annonce'):34} | {x.get('grade')}")
    print(dict(c))
