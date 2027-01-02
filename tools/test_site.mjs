// Test du site Alerte Concours Tunisie (à lancer après « python robot/construire_site.py ») :
//   npm install --no-save --no-package-lock jsdom ; node tools/test_site.mjs
import { readFileSync, existsSync, readdirSync, statSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const lire = f => readFileSync(join(root, f), "utf8");
let ok = 0, ko = 0;
const check = (nom, cond) => { if (cond) ok++; else { ko++; console.log("ÉCHEC " + nom); } };

const D = JSON.parse(lire("donnees/concours.json"));
const GOUVS = ["tunis", "ariana", "ben-arous", "manouba", "nabeul", "zaghouan", "bizerte", "beja", "jendouba", "le-kef", "siliana", "sousse",
  "monastir", "mahdia", "sfax", "kairouan", "kasserine", "sidi-bouzid", "gabes", "medenine", "tataouine", "gafsa", "tozeur", "kebili"];
const pages = ["index.html", "actualites/index.html", "guide-inscription/index.html", "alertes/index.html", "alertes/conditions/index.html", "ministeres/index.html", "a-propos/index.html",
  ...GOUVS.map(g => `gouvernorat/${g}/index.html`), "gouvernorat/national/index.html",
  ...readdirSync(join(root, "metier")).map(m => `metier/${m}/index.html`)];
// 08/11/2026 (plan SEO d'Ahmed, tous les sites) : titre <= 70 caractères et description <= 170 sur chaque page (Google coupe au-delà)
{ const dec = x => x.replace(/&#x27;|&#39;|&apos;/g, "’").replace(/&amp;/g, "&").replace(/&quot;/g, '"'), longs = [];
  for (const p of pages) { const h = lire(p); const t = dec((h.match(/<title>([^<]*)<\/title>/) || [])[1] || ""), d = dec((h.match(/<meta name="description" content="([^"]*)"/) || [])[1] || "");
    if (t.length > 70 || t.length < 10) longs.push(`${p} titre ${t.length}`); if (d.length > 170 || d.length < 40) longs.push(`${p} description ${d.length}`); }
  check("SEO : titre de 10 à 70 caractères et description de 40 à 170 sur chaque page" + (longs.length ? " — " + longs.slice(0, 4).join(" ; ") : ""), longs.length === 0);
  // 08/11/2026 (contrôle en ligne) : deux pages de concours avaient le même titre après la coupe -> le numéro est dans le titre, jamais deux titres identiques
  const vus = new Map(), doubles = [];
  for (const p of [...pages, ...readdirSync(join(root, "concours")).map(n => `concours/${n}/index.html`)]) {
    const ti = dec((lire(p).match(/<title>([^<]*)<\/title>/) || [])[1] || ""); if (vus.has(ti)) doubles.push(`${p} = ${vus.get(ti)}`); vus.set(ti, p); }
  check("SEO : aucun titre en double (pages de concours comprises)" + (doubles.length ? " — " + doubles.slice(0, 3).join(" ; ") : ""), doubles.length === 0); }

// ---- 0. Lieux (règle commune § 11.11, 18/10/2026) : les gouvernorats proposés = les 24 de La Poste + l'exception listée ici
//      (« national » = toute la Tunisie, un groupe et non un gouvernorat), dans les deux sens : toutes présentes, rien d'autre
{ const OFFICIELS = ["ariana", "beja", "ben arous", "bizerte", "gabes", "gafsa", "jendouba", "kairouan", "kasserine", "kebili", "kef", "mahdia",
    "manouba", "medenine", "monastir", "nabeul", "sfax", "sidi bouzid", "siliana", "sousse", "tataouine", "tozeur", "tunis", "zaghouan"];
  const EXCEPTIONS = ["national"];   // relue à la main
  const norm = s => String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/-/g, " ").replace(/^(la|le) /, "").trim();
  const exact = (l, avec) => { const n = l.map(norm), att = [...OFFICIELS, ...avec];
    return n.length === att.length && new Set(n).size === n.length && att.every(o => n.includes(o)) && n.every(x => att.includes(x)); };
  const accL = lire("index.html");
  const m = accL.match(/<select id="f-gouv"[^>]*>([\s\S]*?)<\/select>/);
  const vals = m ? [...m[1].matchAll(/<option value="([^"]*)"/g)].map(o => o[1]).filter(Boolean) : [];
  check("lieux : liste « Gouvernorat » de l'accueil = les 24 gouvernorats officiels + « national », rien d'autre", exact(vals, EXCEPTIONS));
  check("lieux : pages de gouvernorat = les 24 officiels + « national », rien d'autre",
    exact(readdirSync(join(root, "gouvernorat")).filter(n => existsSync(join(root, "gouvernorat", n, "index.html"))), EXCEPTIONS));
  check("lieux : carte de l'accueil = une bulle par gouvernorat officiel, rien d'autre", exact([...accL.matchAll(/class="tn-b[^"]*" data-gouv="([^"]+)"/g)].map(x => x[1]), []));
  check("lieux : chaque concours est rangé dans un gouvernorat officiel ou « national »", D.concours.every(c => OFFICIELS.includes(norm(c.gouvernorat)) || EXCEPTIONS.includes(c.gouvernorat))); }

// ---- 1. Données
check("données : au moins 20 concours lus, chacun avec organisme, grade, métier et gouvernorat", D.concours.length >= 20
  && D.concours.every(c => c.organisme && c.grade && c.metier && c.gouvernorat));
check("données : au moins un concours local (gouvernorat) et un national", D.concours.some(c => c.gouvernorat === "national") && D.concours.some(c => GOUVS.includes(c.gouvernorat)));

// ---- 2. Pages : toutes présentes, propres, FR + AR
check("pages : accueil, 24 gouvernorats + national, métiers, guide, alertes, à propos", pages.every(p => existsSync(join(root, p))) && pages.length >= 38);
for (const p of pages) {
  const h = lire(p);
  const ok1 = /<title>[^<]{10,}<\/title>/.test(h) && /name="description" content="[^"]{30,}"/.test(h) && /rel="canonical" href="https:\/\/concours\.clicvia\.com\//.test(h)
    && h.includes('http-equiv="Content-Security-Policy"') && /content="(noindex, follow, )?noai, noimageai"/.test(h) && !h.includes('data-l="ar"') && h.includes('data-l="fr"') && h.includes("assets/page.js")
    && !/undefined|NaN|\[object/.test(h) && !/<script>(?!\s*$)/.test(h.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, ""));
  // une adresse par langue (08/11/2026) : la page arabe ar/<p>, arabe seul
  const ha = existsSync(join(root, "ar", p)) ? lire("ar/" + p) : "";
  const ok2 = !!ha && ha.includes('<html lang="ar" dir="rtl"') && ha.includes('data-l="ar"') && !ha.includes('data-l="fr"') && !/undefined|NaN|\[object/.test(ha);
  check(`${p} : titre, description, adresse canonique, sécurité, français seul + page arabe ar/ (arabe seul), aucun trou`, ok1 && ok2);
}
const acc = lire("index.html");
check("accueil : formulaire « Votre avis » et lien vers le guide d'inscription", acc.includes('id="avis-form"') && acc.includes('href="guide-inscription/"'));
check("cartes : lien vers le portail officiel (https) pour s'inscrire", (acc.match(/class="officiel" href="https:\/\/www\.concours\.gov\.tn\//g) || []).length >= 10);
check("accueil : toutes les cartes des concours ouverts", (acc.match(/<article class="ao/g) || []).length === D.concours.filter(c => !c.cloture_candidatures || c.cloture_candidatures >= (D.lu_le || "")).length);
// un concours national apparaît dans CHAQUE gouvernorat
const nat = D.concours.find(c => c.gouvernorat === "national" && (!c.cloture_candidatures || c.cloture_candidatures >= D.lu_le));
check("un concours national figure sur la page de chaque gouvernorat (demande d'Ahmed)", !nat || GOUVS.every(g => lire(`gouvernorat/${g}/index.html`).includes(`id="c-${nat.id}"`)));
const loc = D.concours.find(c => c.gouvernorat !== "national" && (!c.cloture_candidatures || c.cloture_candidatures >= D.lu_le));
check("un concours local figure seulement dans son gouvernorat", !loc || (lire(`gouvernorat/${loc.gouvernorat}/index.html`).includes(`id="c-${loc.id}"`)
  && GOUVS.filter(g => g !== loc.gouvernorat).every(g => !lire(`gouvernorat/${g}/index.html`).includes(`id="c-${loc.id}"`))));

// ---- 3. Google, robots, téléphone
// une page par concours (08/10/2026) : chaque concours du tableau officiel, avec grade, organisme, lien officiel, guide, canonique
// § 72 (27/11/2026) : fiche terminée (inscriptions ET concours finis depuis plus de 60 jours) = retirée ; les autres ont leur page
const TERMINE = c => { const b = new Date(Date.parse(D.lu_le || new Date().toISOString().slice(0, 10)) - 58 * 864e5).toISOString().slice(0, 10);
  const lim = c.cloture_candidatures || "", fin = c.cloture_concours || ""; return !!lim && lim < b && (!fin || fin < b); };
const DC = D.concours.filter(c => !TERMINE(c));
const pc = DC.map(c => [c, `concours/${c.id}/index.html`]);
check(`pages des concours : une par concours non terminé (${DC.length} sur ${D.concours.length}), grade + organisme, lien officiel https, guide, adresse canonique`,
  pc.every(([c, f]) => existsSync(join(root, f)) && (h => h.includes(`<link rel="canonical" href="https://concours.clicvia.com/concours/${c.id}/">`)
    && h.includes(c.source === "finances" ? 'class="officiel" href="https://concours.finances.gov.tn/' : 'class="officiel" href="https://www.concours.gov.tn/') && h.includes('href="../../guide-inscription/"')
    && h.includes(c.grade.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;")) && !/undefined|NaN|None/.test(h))(lire(f))));
const cf = D.concours.filter(c => c.source === "finances");
check("2e source (ministère des Finances) : numéros 900000+, classés « national », lien vers concours.finances.gov.tn, source citée dans le pied de page",
  cf.every(c => +c.id >= 900000 && c.gouvernorat === "national" && /^https:\/\/concours\.finances\.gov\.tn\//.test(c.lien)) && acc.includes("concours.finances.gov.tn")
  && D.concours.filter(c => c.source !== "finances").every(c => +c.id < 900000));
check("cartes : le grade mène à la page du concours", D.concours.filter(c => acc.includes(`id="c-${c.id}"`)).every(c => acc.includes(`href="concours/${c.id}/"`)) && acc.includes('href="concours/'));
// carte de la Tunisie (08/10/2026, comme les autres sites) : 24 bulles cliquables sur l'accueil ; sur une page de gouvernorat, la sienne en surbrillance
const bullesAcc = [...acc.matchAll(/<a href="gouvernorat\/([a-z-]+)\/" class="tn-b[^"]*" data-gouv="([a-z-]+)"/g)];
check("carte de la Tunisie EN HAUT (bandeau) de l'accueil et des pages de gouvernorat, avant la liste (règle d'Ahmed)", /<section class="hero">[\s\S]*class="hero-carte"[\s\S]*<\/section>\s*<main/.test(acc) && acc.indexOf('class="hero-carte"') < acc.indexOf('id="liste"')
  && GOUVS.every(g => (h => h.indexOf('class="hero-carte petite"') > 0 && h.indexOf('class="hero-carte petite"') < h.indexOf('id="liste"'))(lire(`gouvernorat/${g}/index.html`))));
check("carte de la Tunisie : 24 gouvernorats sur l'accueil, chaque bulle mène à sa page", bullesAcc.length === 24 && bullesAcc.every(m => m[1] === m[2] && GOUVS.includes(m[1])));
check("carte de la Tunisie : nombres recalculés par le navigateur seulement sur l'accueil (sinon 0 partout sur une page de gouvernorat)", /if \(document\.getElementById\("f-gouv"\)\) document\.querySelectorAll\("\.tn-b\[data-gouv\] text"\)/.test(lire("assets/app.js")));
{ const ouv = D.concours.filter(c => !c.cloture_candidatures || c.cloture_candidatures >= D.lu_le), nNat = ouv.filter(c => c.gouvernorat === "national").length;
  const chiffre = g => +((acc.match(new RegExp(`data-gouv="${g}"><title[^>]*>[^<]*</title>\\s*<circle[^>]*/><text[^>]*>(\\d+)</text>`)) || [])[1] ?? -1);
  check("carte de la Tunisie : chaque bulle = concours du gouvernorat + nationaux (aucun gouvernorat à 0 s'il y a des nationaux), légende claire",
    GOUVS.every(g => chiffre(g) === ouv.filter(c => c.gouvernorat === g).length + nNat) && acc.includes("concours nationaux, ouverts partout")
    && /c\.dataset\.gouv === t\.parentNode\.dataset\.gouv \|\| c\.dataset\.gouv === "national"/.test(lire("assets/app.js"))); }
check("carte de la Tunisie : sur chaque page de gouvernorat, sa bulle est en surbrillance", GOUVS.every(g => new RegExp(`class="tn-b[^"]*actif" data-gouv="${g}"`).test(lire(`gouvernorat/${g}/index.html`))));
// actualités du portail (08/10/2026) : page « actualites/ » + 4 dernières sur l'accueil, chacune avec son lien officiel
const AC = existsSync(join(root, "donnees/actualites.json")) ? JSON.parse(lire("donnees/actualites.json")).actualites : [];
if (AC.length) {
  const pa = lire("actualites/index.html");
  check(`actualités : page avec les ${AC.length} avis, chacun avec son lien officiel https vers SON avis`, (pa.match(/<article class="actu /g) || []).length === AC.length
    && AC.every(x => pa.includes(`href="${x.lien}"`) && /^https:\/\/www\.concours\.gov\.tn\/P1\/index31\.aspx\?id=\d+$/.test(x.lien)));
  check("actualités : résumés courts seulement (300 caractères au plus)", AC.every(x => x.resume.length <= 301));
  check("accueil : les 10 dernières actualités (1 seule montrée au départ, choix 1 · 2 · 5 · 10) + lien vers la page", (acc.match(/<article class="actu /g) || []).length === Math.min(10, AC.length) && /class="actus" data-court="1" data-choix="1,2,5,10"/.test(acc) && acc.includes('href="actualites/"'));
}
const sm = lire("sitemap.xml");
// VIS.3 (27/11/2026) : plan RÉDUIT — pages principales, métiers, gouvernorats d'au moins 3 concours ouverts (+ national), les 40 fiches
// de concours OUVERTS aux plus de postes, dernier rapport du mois ; chaque page avec sa page arabe ; jamais une fiche close ; <= 160 adresses
const indexees = pages.filter(p => !lire(p).includes('content="noindex'));
const locsPlan = [...sm.matchAll(/<loc>https:\/\/concours\.clicvia\.com\/([^<]*)<\/loc>/g)].map(m => m[1]);
const ouvertsT = D.concours.filter(c => !c.cloture_candidatures || c.cloture_candidatures >= D.lu_le);
const nbG = {}; ouvertsT.forEach(c => nbG[c.gouvernorat] = (nbG[c.gouvernorat] || 0) + 1);
const fichesPlan = locsPlan.filter(u => /^concours\/\d+\/$/.test(u));
const fichesFermees = fichesPlan.filter(u => !ouvertsT.some(c => `concours/${c.id}/` === u));
const sansAr = locsPlan.filter(u => !u.startsWith("ar/") && !locsPlan.includes("ar/" + u));
const gouvTrop = locsPlan.filter(u => /^gouvernorat\/[a-z-]+\/$/.test(u) && u !== "gouvernorat/national/" && (nbG[u.split("/")[1]] || 0) < 3);
const rapPlan = locsPlan.filter(u => /^rapports\/\d{4}-\d{2}\/$/.test(u));
check(`plan du site RÉDUIT (VIS.3) : ${locsPlan.length} adresses, ${fichesPlan.length} fiches (concours ouverts seulement, 40 au plus), chaque page avec sa page arabe, gouvernorats d'au moins 3 concours ouverts, un seul rapport du mois`
  + (fichesFermees.length ? " — fiches closes : " + fichesFermees.slice(0, 2).join(", ") : "") + (sansAr.length ? " — sans page arabe : " + sansAr.slice(0, 2).join(", ") : "") + (gouvTrop.length ? " — " + gouvTrop.slice(0, 2).join(", ") : ""),
  locsPlan.length >= 40 && locsPlan.length <= 160 && fichesPlan.length >= 10 && fichesPlan.length <= 40 && !fichesFermees.length && !sansAr.length && !gouvTrop.length && rapPlan.length === 1
  && ["", "a-propos/", "alertes/", "actualites/", "guide-inscription/", "ministeres/", "rapports/", "gouvernorat/national/"].every(u => locsPlan.includes(u))
  && indexees.filter(p => /^metier\//.test(p)).every(p => locsPlan.includes(p.replace(/index\.html$/, ""))));
// ---- UNE ADRESSE PAR LANGUE (08/11/2026, plan SEO d'Ahmed, phase 2 point 7 ; robot/langues.py) ----------
{ const dec = x => x.replace(/&#x27;|&#39;|&apos;/g, "’").replace(/&amp;/g, "&").replace(/&quot;/g, '"');
  const existe = (depuis, rel) => { const c = rel.split("#")[0].split("?")[0]; if (!c) return true; return existsSync(join(root, dirname(depuis), c, c.endsWith("/") ? "index.html" : "")); };
  const pb = [], titres = new Map();
  const concoursPages = D.concours.map(c => `concours/${c.id}/index.html`).filter(f => existsSync(join(root, f))).slice(0, 5);   // 07/12/2026 : fiches EN LIGNE seulement (§ 72 retire les fiches terminées ; les concours des Finances gardés en panne passent en tête)
  for (const p of [...pages, ...concoursPages, "rapports/index.html"]) {
    const ar = "ar/" + p, chemin = p.replace("index.html", "");
    if (!existsSync(join(root, ar))) { pb.push(`${p} : pas de page arabe`); continue; }
    const f = lire(p), a = lire(ar);
    if (!/<html lang="fr" dir="ltr"[^>]*data-langue-fixe="fr"[^>]*data-autre-langue="([^"]*)"/.test(f)) pb.push(`${p} : data-langue-fixe`);
    if (!/<html lang="ar" dir="rtl"[^>]*data-site="[^"]*"[^>]*data-langue-fixe="ar"[^>]*data-autre-langue="([^"]*)"/.test(a)) pb.push(`${ar} : lang / dir / data-langue-fixe`);
    const versAr = (f.match(/data-autre-langue="([^"]*)"/) || [])[1], versFr = (a.match(/data-autre-langue="([^"]*)"/) || [])[1];
    if (!versAr || !existe(p, versAr) || !/ar\//.test(versAr)) pb.push(`${p} : bouton de langue -> ${versAr}`);
    if (!versFr || !existe(ar, versFr) || /ar\//.test(versFr)) pb.push(`${ar} : bouton de langue -> ${versFr}`);
    for (const [page, url] of [[f, "https://concours.clicvia.com/" + chemin], [a, "https://concours.clicvia.com/ar/" + chemin]]) {
      if (!page.includes(`<link rel="canonical" href="${url}">`)) pb.push(`${url} : canonical`);
      if (!page.includes(`<link rel="alternate" hreflang="fr" href="https://concours.clicvia.com/${chemin}">`) || !page.includes(`<link rel="alternate" hreflang="ar" href="https://concours.clicvia.com/ar/${chemin}">`)
          || !page.includes(`<link rel="alternate" hreflang="x-default" href="https://concours.clicvia.com/${chemin}">`)) pb.push(`${url} : hreflang`);
      const t = dec((page.match(/<title>([^<]*)<\/title>/) || [])[1] || ""), dsc = dec((page.match(/name="description" content="([^"]*)"/) || [])[1] || "");
      if (t.length < 10 || t.length > 70) pb.push(`${url} : titre de ${t.length} caractères`);
      if (dsc.length < 30 || dsc.length > 165) pb.push(`${url} : description de ${dsc.length} caractères`);
      if (titres.has(t)) pb.push(`${url} : même titre que ${titres.get(t)}`); titres.set(t, url);
    }
    if (!/[\u0600-\u06FF]/.test((a.match(/<title>([^<]*)<\/title>/) || [])[1] || "")) pb.push(`${ar} : titre pas en arabe`);
    if (/application\/ld\+json/.test(a)) pb.push(`${ar} : données Google françaises laissées sur la page arabe`);
    for (const m of a.matchAll(/\b(?:href|src|poster)="([^"]*)"/g)) { const u = m[1]; if (/^(https?:|mailto:|tel:|data:|#|\?)/.test(u) || /^\//.test(u)) continue; if (!existe(ar, u)) pb.push(`${ar} : ${u} introuvable`); }
  }
  check(`une adresse par langue : chaque page française a sa page arabe ar/ (une langue par page, hreflang, canonical, titres <= 70 uniques et en arabe, liens valides)` + (pb.length ? " — " + pb.slice(0, 5).join(" ; ") : ""), pb.length === 0); }
// LANGUES.LIENS (10/12/2026, même réparation que Documents « BING.FR ») : Bing montrait la page d'une langue aux recherches de l'autre (aucun
// lien <a> lisible SANS script vers l'autre langue, bouton fabriqué par page.js). Sur TOUTES les pages du disque (anciennes fiches comprises) :
// lien <a hreflang rel="alternate"> dans .autre-langue vers chaque autre version du <head>, texte dans la langue de la page,
// <meta http-equiv="content-language"> = <html lang>, titre <= 60 (fr) / 70 (ar) sans « … », description 40-155 ; plan du site avec xhtml:link.
{ const SITE = "https://concours.clicvia.com/", ARABE = /[\u0600-\u06FF]/, pb = [], toutes = [];
  const dec = x => x.replace(/&#x27;|&#39;|&apos;/g, "'").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">");
  (function parcourir(d, rel) { for (const f of readdirSync(d)) { if (["node_modules", ".git", "tools", "robot", "assets", "donnees"].includes(f)) continue;
    const c = join(d, f), r = rel ? rel + "/" + f : f; if (statSync(c).isDirectory()) parcourir(c, r); else if (f === "index.html") toutes.push(r); } })(root, "");
  for (const p of toutes) { const h = lire(p); if (/http-equiv="refresh"/.test(h)) continue;
    const L = (h.match(/<html lang="(fr|ar)"/) || [])[1]; if (!L) { pb.push(p + " : <html lang> fr/ar"); continue; }
    if ((h.match(/<meta http-equiv="content-language" content="([^"]*)">/) || [])[1] !== L) pb.push(p + " : content-language");
    const t = dec((h.match(/<title>([^<]*)<\/title>/) || [])[1] || ""), d = dec((h.match(/<meta name="description" content="([^"]*)">/) || [])[1] || "");
    if (t.length > (L === "ar" ? 70 : 60) || t.length < 10 || /…|\.\.\./.test(t)) pb.push(`${p} : titre ${t.length} « ${t} »`);
    if (d.length > 155 || d.length < 40) pb.push(`${p} : description ${d.length}`);
    const url = SITE + p.replace(/index\.html$/, "");
    for (const [, hl, cible] of h.matchAll(/<link rel="alternate" hreflang="(fr|ar)" href="([^"]*)">/g)) { if (hl === L) continue;
      const liens = [...h.matchAll(/<p class="autre-langue"><a href="([^"]*)" hreflang="([^"]*)" rel="alternate">([^<]*)<\/a><\/p>/g)].filter(m => m[2] === hl);
      if (liens.length !== 1 || new URL(liens[0][1], url).href !== cible || (L === "ar") !== ARABE.test(liens[0][3])) pb.push(`${p} : lien lisible vers la page ${hl}`); } }
  check(`LANGUES.LIENS : ${toutes.length} pages — lien <a hreflang> vers l'autre langue, content-language, titre <= 60/70 sans « … », description 40-155`
    + (pb.length ? ` — ${pb.length} : ` + pb.slice(0, 5).join(" ; ") : ""), toutes.length > 200 && pb.length === 0);
  const blocs = [...sm.matchAll(/<url>([\s\S]*?)<\/url>/g)].map(m => m[1]), mauvais = [];
  for (const b of blocs) { const loc = b.match(/<loc>([^<]*)<\/loc>/)[1], c = loc.slice(SITE.length).replace(/^ar\//, "");
    for (const [hl, u] of [["fr", SITE + c], ["ar", SITE + "ar/" + c], ["x-default", SITE + c]])
      if (!b.includes(`<xhtml:link rel="alternate" hreflang="${hl}" href="${u}"/>`)) { mauvais.push(loc + " " + hl); break; }
    const page = loc.slice(SITE.length) + "index.html"; if (existsSync(join(root, page))) { const h = lire(page);
      for (const [hl, u] of [["fr", SITE + c], ["ar", SITE + "ar/" + c], ["x-default", SITE + c]])
        if (!h.includes(`<link rel="alternate" hreflang="${hl}" href="${u}">`)) { mauvais.push(loc + " : <head> " + hl); break; } } }
  check("LANGUES.LIENS : plan du site avec xmlns:xhtml et, pour chaque adresse, xhtml:link fr / ar / x-default = <head>" + (mauvais.length ? " — " + mauvais.slice(0, 4).join(" | ") : ""),
    /xmlns:xhtml="http:\/\/www\.w3\.org\/1999\/xhtml"/.test(sm) && blocs.length >= 60 && !mauvais.length); }
// 08/11/2026 (robot Tests rouge) : TOUTE page française du site qui annonce une page arabe (hreflang ar) doit l'avoir sur le disque, y compris les
// anciens concours sortis des données (pages jamais refaites) : le robot du soir avait retiré leurs 10 pages arabes (langues.nettoyer), le bouton de
// langue et le hreflang menaient à une page absente. Vu seulement par le visiteur simulé APRÈS l'envoi : ce test le bloque AVANT.
{ const orphelines = []; (function parcourir(d, rel) { for (const f of readdirSync(d)) { if (f === "node_modules" || f === ".git" || f === "ar" || f === "tools") continue;
    const c = join(d, f), r = rel ? rel + "/" + f : f;
    if (statSync(c).isDirectory()) parcourir(c, r); else if (f === "index.html" && /hreflang="ar"/.test(readFileSync(c, "utf8")) && !existsSync(join(root, "ar", r))) orphelines.push(r); } })(root, "");
  check("une adresse par langue : toute page française qui annonce une page arabe l'a bien sur le disque (anciens concours compris)" + (orphelines.length ? " — " + orphelines.slice(0, 5).join(" ; ") : ""), orphelines.length === 0); }
// VS.4 (18/10/2026) : page métier sans concours ouvert -> message utile (alerte, tous les concours), « noindex », hors du plan du site ; jamais « 0 concours ouvert »
{
  const ouvM = D.concours.filter(c => !c.cloture_candidatures || c.cloture_candidatures >= (D.lu_le || ""));
  const metiers = readdirSync(join(root, "metier"));
  const vides = metiers.filter(m => !ouvM.some(c => c.metier === m)), pleins = metiers.filter(m => ouvM.some(c => c.metier === m));
  check(`métiers vides (${vides.join(", ") || "aucun aujourd'hui"}) : noindex, absents du plan du site, message utile avec lien Alertes + tous les concours, pas de « 0 concours »`,
    vides.every(m => { const h = lire(`metier/${m}/index.html`);
      return h.includes('content="noindex, follow, noai, noimageai"') && !sm.includes(`/metier/${m}/</loc>`) && h.includes('id="metier-vide"')
        && h.includes(`id="vide-alertes" href="../../alertes/?metier=${m}#inscription" data-clic="alertes-metier"`) && h.includes('id="vide-tous" href="../../#liste"') && !/>\s*0 concours/.test(h) && !h.includes('id="compte"'); }));
  check("métiers avec des concours ouverts : indexés, dans le plan du site, sans message « aucun »", pleins.length > 0
    && pleins.every(m => { const h = lire(`metier/${m}/index.html`); return h.includes('content="noai, noimageai"') && sm.includes(`/metier/${m}/</loc>`) && !h.includes('id="metier-vide"') && h.includes('id="compte"'); }));
  check("aucune page du site n'annonce « 0 concours ouvert(s) »", pages.every(p => !/>\s*0 concours ouverts?\b/.test(lire(p))));
}
const rb = lire("robots.txt");
check("robots.txt : Google autorisé, robots d'IA refusés, plan du site", /User-agent: Googlebot\nAllow: \//.test(rb) && /User-agent: GPTBot\nDisallow: \//.test(rb) && /User-agent: ClaudeBot\nDisallow: \//.test(rb) && rb.includes("sitemap.xml"));
const man = JSON.parse(lire("manifest.webmanifest"));
check("manifeste : id propre au site, icônes présentes", man.id === "/" && man.icons.every(i => existsSync(join(root, i.src))));
check("image d'aperçu WhatsApp et icônes", existsSync(join(root, "assets/og-image-v2.jpg")) && statSync(join(root, "assets/og-image-v2.jpg")).size < 250 * 1024 && lire("index.html").includes("assets/og-image-v2.jpg") && lire("index.html").includes('og:image:type" content="image/jpeg"')
  && existsSync(join(root, "assets/apple-touch-icon.png")) && existsSync(join(root, "favicon.ico")) && existsSync(join(root, "assets/logo.svg")));
check("service worker propre au site", /const PREFIXE = "alerte-concours-tunisie-"/.test(lire("sw.js")) && (lire("assets/page.js") + lire("assets/moteur-commun.js")).includes('register(BASE_SITE + "sw.js"'));
// jamais le nom d'un site concurrent dans le dépôt public (noms écrits à l'envers ici)
const interdits = ["moc.einisutsruocnoc", "nt.sruocnoceinisut"].map(x => [...x].reverse().join(""));
const tous = []; (function parcourir(d) { for (const f of readdirSync(d)) { const c = join(d, f); if (f === "node_modules" || f === ".git") continue; statSync(c).isDirectory() ? parcourir(c) : /\.(html|js|mjs|py|md|json|txt|xml|css)$/.test(f) && tous.push(c); } })(root);
check("aucun nom de site concurrent dans le dépôt public", tous.every(f => interdits.every(n => !readFileSync(f, "utf8").toLowerCase().includes(n))));

// ---- 4. Comme dans un navigateur : filtres (un concours national reste visible quel que soit le gouvernorat)
let JSDOM = null;
try { ({ JSDOM } = await import("jsdom")); } catch (e) { console.log("(jsdom absent : tests du navigateur ignorés)"); }
if (JSDOM) {
  const html = acc.replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, "");
  const dom = new JSDOM(html, { runScripts: "outside-only", url: "https://concours.clicvia.com/?jour=" + D.lu_le, pretendToBeVisual: true });
  const w = dom.window; w.localStorage.setItem("langue", "fr");
  for (const js of ["assets/page.js", "assets/moteur-commun.js", "assets/son.js", "assets/app.js"]) w.eval(lire(js));
  w.document.dispatchEvent(new w.Event("DOMContentLoaded"));
  await new Promise(r => setTimeout(r, 30));
  const d = w.document, ouvertes = () => [...d.querySelectorAll("#liste .ao")].filter(c => c.dataset.ok === "1");
  check("navigateur : en-tête fabriqué (nom du site, bouton langue)", d.getElementById("entete").textContent.includes("Alerte Concours") && !!d.querySelector(".langue"));
  const total = ouvertes().length;
  // Listes courtes (30/12/2026, Ahmed) : 5 concours au départ, choix 5 · 10 · 20 ; actualités : 1 au départ, puis 2 · 5 · 10
  { const vus = () => [...d.querySelectorAll("#liste .ao")].filter(c => !c.hidden).length, pc = d.getElementById("par-choix");
    const v5 = vus(); d.querySelector('#par-choix [data-par="10"]').click(); const v10 = vus();
    d.getElementById("plus").click(); const v20 = vus(); d.querySelector('#par-choix [data-par="5"]').click(); const vRet = vus();
    check(`listes courtes : ${Math.min(5, total)} concours au départ, « 10 » en montre 10, « Afficher plus » 10 de plus, « 5 » revient à 5`, total <= 5 || (!!pc && !pc.hidden
      && v5 === 5 && v10 === Math.min(10, total) && v20 === Math.min(20, total) && vRet === 5));
    const ac = d.querySelector(".actus[data-court]"), arts = ac ? [...ac.children] : [];
    const avis = () => arts.filter(x => !x.hidden).length, barre = ac && ac.nextElementSibling;
    const v1 = avis(); if (barre && barre.querySelector('[data-par="5"]')) barre.querySelector('[data-par="5"]').click();
    check("listes courtes : actualités de l'accueil, 1 au départ, le choix « 5 » en montre 5", !ac || arts.length <= 1 || (v1 === 1 && barre.classList.contains("par-choix") && avis() === Math.min(5, arts.length))); }
  const g = (loc || {}).gouvernorat || "tunis";
  const fg = d.getElementById("f-gouv"); fg.value = g; fg.dispatchEvent(new w.Event("change"));
  const vis = ouvertes();
  check(`navigateur : filtre gouvernorat « ${g} » → ses concours + les concours nationaux`, vis.length > 0 && vis.length < total && vis.every(c => c.dataset.gouv === g || c.dataset.gouv === "national")
    && (!nat || vis.some(c => c.dataset.gouv === "national")));
  check("navigateur : la carte suit le filtre — le gouvernorat choisi, et lui seul, est entouré sur la carte (règle § 11.11)",
    (a => g === "national" ? a.length === 0 : a.length === 1 && a[0].dataset.gouv === g)([...d.querySelectorAll(".carte-tn .tn-b.actif")]));
  fg.value = ""; fg.dispatchEvent(new w.Event("change"));
  // « Mon diplôme » (08/12/2026) : Baccalauréat = concours Bac ou plus bas seulement ; niveau inconnu jamais montré
  { const fn = d.getElementById("f-niveau"), R = ["base", "secondaire", "bac"];
    fn.value = "bac"; fn.dispatchEvent(new w.Event("change"));
    const vb = ouvertes();
    check("navigateur : filtre « Mon diplôme » = Baccalauréat -> seulement des concours Bac, secondaire ou sans diplôme", vb.length > 0 && vb.length < total && vb.every(c => R.includes(c.dataset.niveau)));
    fn.value = ""; fn.dispatchEvent(new w.Event("change")); }
  const fq = d.getElementById("f-q"); fq.value = "zzzzqqq"; fq.dispatchEvent(new w.Event("input"));
  check("navigateur : recherche sans résultat → message « Aucun concours »", ouvertes().length === 0 && !d.getElementById("vide").hidden);
  // Recherche « au son » (règle commune § 27, 18/10/2026, demande d'Ahmed) : deux écritures d'un même nom = même résultat
  { const S = w.sonRecherche, chercher = t => { fq.value = t; fq.dispatchEvent(new w.Event("input")); return ouvertes().map(c => c.id); };
    const commun = join(root, "..", "projets-ahmed", "outils communs", "recherche-au-son", "son.js");
    check("recherche au son : assets/son.js chargé avant app.js sur toutes les pages (copie identique de l'outil commun quand il est présent)", !!S
      && /assets\/son\.js\?v=[^"]+"><\/script>\s*<script src="[^"]*assets\/app\.js/.test(acc) && (!existsSync(commun) || readFileSync(commun, "utf8") === lire("assets/son.js")));
    const paires = [["Djerba", "Jerba"], ["Kairouan", "Qairouan"], ["Hammamet", "Hamamet"], ["Houmt Souk", "Houmet Essouk"]];
    check("recherche au son : Djerba = Jerba, Kairouan = Qairouan, Hammamet = Hamamet, Houmt Souk = Houmet Essouk (même résultat)",
      paires.every(([a, b]) => chercher(a).join() === chercher(b).join()) &&
      paires.every(([a, b]) => S.trouve(S.cle("Commune de " + a), b) && S.trouve(S.cle("Commune de " + b), a)));
    // une paire tirée des VRAIS concours : un mot d'un titre écrit avec une consonne doublée
    const mots = [...d.querySelectorAll("#liste .ao")].flatMap(c => ((c._q || c.textContent.toLowerCase()).match(/\b[a-z]{6,}\b/g) || []).map(m => [m, c.id]));
    const [mot, id] = mots.find(([m]) => /(?<=[a-z])[aeiou][bcdfglmnprstv][aeiou]/.test(m)) || ["", ""];
    const double = mot.replace(/(?<=[a-z])([aeiou])([bcdfglmnprstv])(?=[aeiou])/, "$1$2$2");
  const triple = mot.replace(/(?<=[a-z])([aeiou])([bcdfglmnprstv])(?=[aeiou])/, "$1$2$2$2");   // lettre triplée (« demisssion ») ; jamais au début du mot : « ettudes » y serait lu comme l'article (« Ettadhamen » = « Tadhamen »)
    const r1 = chercher(mot), r2 = chercher(double);
    check(`recherche au son : « ${mot} » écrit « ${double} » ou « ${triple} » trouve les mêmes concours ; « demisssion » = « Démission »`, !!mot && r2.includes(id) && r2.every(x => r1.includes(x))
    && chercher(triple).join() === r2.join() && S.trouve(S.cle("Démission"), "demisssion"));
    check("recherche au son : une recherche absurde (« zzzzqqq ») ne trouve toujours rien", chercher("zzzzqqq").length === 0);
    chercher(""); }
  { const allees = []; w.allerVers = u => allees.push(u); d.querySelector(".langue").dispatchEvent(new w.Event("click"));
    check("navigateur : bouton langue → ouvre la page arabe ar/ (une adresse par langue) ; la page reste française", /^ar\/(\?jour=[\d-]+)?$/.test(allees[0] || "") && d.documentElement.lang === "fr"); }   // le paramètre ?jour= des tests est gardé
}

// ---- veille des sites des ministères (08/10/2026)
{ const DM = existsSync(join(root, "donnees/ministeres.json")) ? JSON.parse(lire("donnees/ministeres.json")) : { annonces: [] };
  const pm = lire("ministeres/index.html"), nbm = (pm.match(/<li class="annonce-min">/g) || []).length;
  check("page « sites des ministères » : annonces avec lien officiel (https/http), source citée, lien depuis l'accueil et les actualités",
    nbm >= Math.min(1, DM.annonces.length) && [...pm.matchAll(/<li class="annonce-min">(.*?)<\/li>/g)].every(m => /href="https?:\/\//.test(m[1])) && pm.includes("Source : site officiel")
    && acc.includes('href="ministeres/"') && lire("actualites/index.html").includes('href="../ministeres/"') && sm.includes("ministeres/</loc>")); }
// ---- Alertes concours (abonnement Telegram, 08/10/2026) : page, paiement, formulaire, rien de privé dans ce dépôt
// 25/11/2026 (PASS.1, module commun du parcours d'achat) : assets/pass-commun.js = COPIE EXACTE du module de projets-ahmed
// (« outils communs/pass-commun/pass-commun.js », recopié par synchroniser.py) ; assets/pass-reglages.js = ce qui est propre au site.
// dépôt projets-ahmed à côté (cloud : ../projets-ahmed ou ../../projets-ahmed ; PC : le dossier parent « _claude code project ») ; absent sur GitHub
// (variable PROJETS_AHMED : une autre copie du dépôt général, essayée en premier)
const PROJETS = [process.env.PROJETS_AHMED, join(root, "../projets-ahmed"), join(root, "../../projets-ahmed"), join(root, "../.."), "/home/user/projets-ahmed"]
  .filter(Boolean).find(d => existsSync(join(d, "outils communs/pass-commun/pass-commun.js"))) || "";
// vrai verifier() du service d'e-mail (worker.js + sites.json, comme test_worker.mjs) : la demande envoyée doit être ACCEPTÉE
let VERIFIER_EMAIL = null;
if (PROJETS && existsSync(join(PROJETS, "outils communs/email-clients/worker.js"))) {
  const { mkdtempSync, writeFileSync } = await import("node:fs"), { tmpdir } = await import("node:os"), { pathToFileURL } = await import("node:url");
  const ec = join(PROJETS, "outils communs/email-clients"), wk = readFileSync(join(ec, "worker.js"), "utf8").replace("/*SITES_ICI*/ {}", readFileSync(join(ec, "sites.json"), "utf8").trim());
  const f = join(mkdtempSync(join(tmpdir(), "email-")), "worker.mjs"); writeFileSync(f, wk);
  VERIFIER_EMAIL = (await import(pathToFileURL(f).href)).verifier;
}
const PASS_JS = lire("assets/pass-commun.js") + "\n" + lire("assets/pass-reglages.js");
const EMAIL_AUTO_OK = /emailAuto: true,/.test(lire("assets/pass-reglages.js"));
{ const { createHash } = await import("node:crypto");
  const copie = readFileSync(join(root, "assets/pass-commun.js")), emp = createHash("sha256").update(copie).digest("hex");
  const attendue = existsSync(join(root, "assets/pass-commun.empreinte")) ? lire("assets/pass-commun.empreinte").trim() : "";
  check("module commun du Pass : assets/pass-commun.js NON modifié dans le site (empreinte écrite par synchroniser.py)", emp === attendue);
  const original = PROJETS && join(PROJETS, "outils communs/pass-commun/pass-commun.js");
  if (original && existsSync(original))   // dépôt voisin présent (PC, cloud) : la copie doit être celle du module ; absent (GitHub) : contrôle sauté
    check("module commun du Pass : copie identique au module de projets-ahmed (sinon : python3 synchroniser.py)", readFileSync(original).equals(copie)); }
const al = lire("alertes/index.html");
{ // 30/11/2026 (Ahmed : « tous les sites ont la même chose ») : textes communs du parcours d'achat = ceux du module (bloc PARCOURS de
  // assets/pass-commun.js), écrits dans des éléments data-pc ; aucun message WhatsApp ni texte commun écrit à la main (pages et scripts)
  const { verifierSite } = await import((await import("node:url")).pathToFileURL(join(root, "tools/pass_commun_textes.mjs")).href);
  const pb = verifierSite(root);
  check("textes communs du parcours d'achat = module commun (data-pc), aucun écrit à la main" + (pb.length ? " : " + pb.slice(0, 3).join(" | ") : ""), !pb.length); }
{ // 06/12/2026 (étude « Pass sans achat », « plus de confiance ») : formulaire d'achat JUSTE sous le prix (offre), avant « Comment ça marche ? »,
  // « J'ai un code » toujours avant l'offre ; vendeur nommé (Clicvia, clicvia.com) dans l'étape de paiement ; FR et AR
  for (const f of ["alertes/index.html", "ar/alertes/index.html"]) {
    const h = lire(f), iForm = h.indexOf('id="abo-form"'), iOffre = h.search(/<section class="offre-pro" id="offre"/);
    check(`${f} : formulaire d'achat juste sous l'offre (avant « Comment ça marche ? »), « J'ai un code » avant l'offre`,
      iOffre > 0 && iForm > iOffre && h.indexOf('id="code-acces"') < iOffre && h.indexOf('class="etapes"') > iForm
      && !/<section\b/.test(h.slice(h.indexOf("</section>", iOffre), h.lastIndexOf("<section", iForm))));
    check(`${f} : « Comment ça marche ? » compact (§ 66) : replié au départ, titre + nombre d'étapes, détails dedans`,
      /<section class="carte comment-pass" id="comment-pass">\s*<details class="comment-pli"><summary><h2>[\s\S]{0,120}?(?:Comment ça marche|كيف يعمل)[\s\S]{0,80}?<\/h2><span class="comment-n">[\s\S]{0,80}?(?:étapes|خطوات)[\s\S]{0,40}?<\/summary>[\s\S]*?class="etapes"[\s\S]*?<\/details>\s*<\/section>/.test(h));
    check(`${f} : vendeur nommé (Clicvia, clicvia.com) dans l'étape de paiement`, /<p class="paie-vendeur"><span[^>]*data-pc="paieVendeur">[^<]*Clicvia[^<]*clicvia\.com/.test(h));
  }
}

// 20/12/2026 (Ahmed) : « Pas de renouvellement automatique » retiré de la page d'inscription (gardé dans les conditions et « À propos »)
check("alertes : prix 15 DT / 3 mois ou 39 DT / an, plus de « Pas de renouvellement automatique » sur la page d'inscription",
  /15 DT \/ 3 mois/.test(al) && /39 DT \/ an/.test(al) && !/Pas de renouvellement automatique/.test(al) && /class="ruban"/.test(al) === false);
{ // 20/10/2026 (décision d'Ahmed : « Enlève tous les essais gratuits ») : aucune page, aucun script ni le manifeste ne parle d'essai gratuit
  const fichiers = []; (function parcourir(d) { for (const f of readdirSync(d)) { const c = join(d, f); if (f === "node_modules" || f === ".git" || f === "tools") continue;
    statSync(c).isDirectory() ? parcourir(c) : /\.(html|js|json|webmanifest|txt|xml)$/.test(f) && fichiers.push(c); } })(root);
  const ESSAI = /essais? gratuits?|jours? d(?:'|&#x27;|&#39;|’)essai|(?:votre|pendant l(?:'|&#x27;|&#39;|’)|après l(?:'|&#x27;|&#39;|’)|fin de l(?:'|&#x27;|&#39;|’))essai\b|free[ -]trial|trial (?:until|period)|تجربة مجانية|التجربة المجانية|تجربتك|بعد التجربة|نهاية التجربة/i;
  const fautifs = fichiers.filter(c => ESSAI.test(readFileSync(c, "utf8"))).map(c => c.slice(root.length + 1));
  check(`aucune page ne parle d'essai gratuit / free trial / تجربة مجانية (${fichiers.length} fichiers lus)` + (fautifs.length ? " : " + fautifs.slice(0, 5).join(", ") : ""),
    fichiers.length > 100 && !fautifs.length);
  check("formulaire : plus de formule « essai » (3 mois cochés par défaut)", !/value="essai/.test(al) && /name="formule" value="3 mois" checked/.test(al)); }
check("alertes : étape de paiement COMMUNE (30/11/2026, § 74) : D17, izi, Flouci, Wafacash (« Ouvrir › »), « ? » sur D17 et izi, 24 321 390 en case jaune, phrase de confiance, preuve WhatsApp",
  /<ol class="paie-etapes">/.test(al) && /class="paie-confiance"/.test(al) && al.includes("24 321 390") && /href="https:\/\/wa\.me\/21624321390"/.test(al)
  && (al.match(/class="btn-appli" data-app="(d17|izi|flouci|wafacash)"/g) || []).length % 4 === 0 && /data-aide="d17"/.test(al) && /data-aide="izi"/.test(al) && !/data-aide="flouci"/.test(al)
  && ["d17.webp", "izi.webp", "flouci.webp", "wafacash.webp", "transfert2-d17.svg", "transfert2-izi.svg"].every(f => existsSync(join(root, "assets/paiement", f))) && /src="\.\.\/assets\/paiement\/d17\.webp"/.test(al)
  && !/appli-btn|aide-transfert|Transfert rapide/.test(al));
check("alertes : formulaire Formspree (mwlpakqj) : nom, téléphone ET e-mail obligatoires (règle d'Ahmed du 24/11/2026), métiers, gouvernorats (+ « Toute la Tunisie »), concours à suivre, formule, conditions",
  /<form id="abo-form" action="https:\/\/formspree\.io\/f\/mwlpakqj"/.test(al) && /name="nom" required/.test(al) && /name="telephone" required/.test(al)
  && /name="email" required/.test(al) && !/E-mail \(facultatif\)/.test(al)
  && (al.match(/name="metiers"/g) || []).length >= 10 && (al.match(/name="gouvernorats"/g) || []).length === 25 && /id="g-tous"/.test(al)
  && /name="suivis"/.test(al) && (al.match(/name="formule"/g) || []).length === 2 && /href="conditions\/"/.test(al));
check("alertes : module commun du Pass (pass-commun.js) puis réglage du site (pass-reglages.js) sur cette page seulement, ancien abonnement.js retiré",
  /<script src="\.\.\/assets\/pass-commun\.js\?v=[^"]+"><\/script>\s*<script src="\.\.\/assets\/pass-reglages\.js\?v=/.test(al) && !/pass-commun\.js|pass-reglages\.js/.test(acc)
  && !existsSync(join(root, "assets/abonnement.js")) && !/abonnement\.js/.test(al));
{ // 18/10/2026 : le motif du paiement est le CODE PERSONNEL donné à l'inscription (#abo-code) — jamais « votre nom » / « nom de l'entreprise » ailleurs sur la page ou dans les conditions
  const sansBalises = f => lire(f).replace(/<[^>]*>/g, " ");
  const contradictions = [/pour motif (votre nom|le nom)/, /name as reference/, /motif du paiement et facture/];
  check("paiement : motif = code personnel partout (page d'abonnement + conditions), aucune phrase « motif = nom »",
    /id="abo-code"/.test(lire("alertes/index.html")) && /motif[^.]{0,40}code personnel/i.test(sansBalises("alertes/index.html")) && /code personnel/.test(sansBalises("alertes/conditions/index.html")) &&
    ["alertes/index.html", "alertes/conditions/index.html"].every(f => contradictions.every(r => !r.test(sansBalises(f)))));
}
const co = lire("alertes/conditions/index.html");
check("conditions : prix, paiement, arrêt (/stop), données personnelles (e-mail sans « s'il est donné »), non officiel", /15 DT pour 3 mois/.test(co) && !/e-mail s'il est donné/.test(co) && /\/stop/.test(co) && /Données personnelles/.test(co) && /pas officiel/.test(co));
check("accueil + pages : gros bouton doré vers alertes/ (avec le prix)", /class="btn-pro-grand" id="btn-alertes" href="alertes\/"/.test(acc) && /15 DT \/ 3 mois/.test(acc)
  && /class="btn-pro-grand" id="btn-alertes" href="\.\.\/\.\.\/alertes\/\?gouv=tunis#inscription"/.test(lire(`gouvernorat/${GOUVS[0]}/index.html`)));
check("sitemap : alertes/ et alertes/conditions/", sm.includes("alertes/</loc>") && sm.includes("alertes/conditions/</loc>"));
check("aucune donnée d'abonné dans ce dépôt public (abonnes.json, chat_id, jeton Telegram)",
  !existsSync(join(root, "abonnes.json")) && !existsSync(join(root, "donnees/abonnes.json")) && !/chat_id|bot\d{6,}:/.test(al + lire("assets/pass-commun.js") + lire("assets/pass-reglages.js")));
if (JSDOM) {
  const envois = [];
  const dom = new JSDOM(al, { runScripts: "outside-only", url: "https://concours.clicvia.com/alertes/", pretendToBeVisual: true });
  const w = dom.window, d = w.document;
  const emails = [];   // demandes au service d'e-mail automatique (A.17), gardées à part des envois Formspree
  w.fetch = (url, o) => { if (/api-email\.clicvia\.com/.test(url)) emails.push([url, o]); else envois.push([url, o.body]); return Promise.resolve({ ok: true }); };
  w.eval((lire("assets/page.js") + lire("assets/moteur-commun.js"))); w.eval(PASS_JS);
  d.dispatchEvent(new w.Event("DOMContentLoaded"));
  const f = d.getElementById("abo-form"), caseG = v => d.querySelector(`#abo-gouv input[value="${v}"]`);
  const soumettre = async () => { f.dispatchEvent(new w.Event("submit", { cancelable: true })); await new Promise(r => setTimeout(r, 20)); };
  caseG("sfax").checked = true; caseG("sfax").dispatchEvent(new w.Event("change", { bubbles: true }));
  caseG("tous").checked = true; caseG("tous").dispatchEvent(new w.Event("change", { bubbles: true }));
  check("alertes : « Toute la Tunisie » décoche les gouvernorats", caseG("tous").checked && !caseG("sfax").checked);
  f.querySelector('[name="nom"]').value = "Test Candidat"; f.querySelector('[name="telephone"]').value = "24 321 390";
  await soumettre();
  check("alertes : sans e-mail → « Indiquez votre e-mail : vous y recevez votre code et les étapes du paiement. », rien n'est envoyé (e-mail obligatoire ; e-mail automatique en service depuis le 25/11/2026)",
    envois.length === 0 && emails.length === 0 && d.getElementById("abo-status").textContent === "Indiquez votre e-mail : vous y recevez votre code et les étapes du paiement.");
  { // 25/11/2026 : e-mail automatique EN SERVICE -> l'étiquette annonce « vous y recevez votre code et les étapes du paiement »
    const cache = d.querySelector('label[for="abo-email"] [data-email-auto]');
    check("formulaire (FR) : étiquette « E-mail » + promesse « vous y recevez votre code et les étapes du paiement » AFFICHÉE (EMAIL_AUTO = true)",
      cache && !cache.hidden && /vous y recevez votre code et les étapes du paiement/.test(cache.textContent)
      && EMAIL_AUTO_OK); }
  f.querySelector('[name="email"]').value = "candidat@exemple.tn";
  await soumettre();
  // § 87 (14/12/2026) : choix PLIÉS, facultatifs (rien coché = tous) : plus d'erreur « métier », on passe à l'étape suivante (conditions)
  check("§ 87 : sans métier coché → pas d'erreur « métier » (= tous), rien n'est envoyé tant que les conditions manquent", envois.length === 0 && !/métier/.test(d.getElementById("abo-status").textContent)
    && /conditions/.test(d.getElementById("abo-status").textContent));
  check("§ 87 : nom, téléphone, e-mail = 3 premières cases ; choix détaillés dans un <details> FERMÉ ; bouton « Je m'inscris, puis je paie »",
    [...f.querySelectorAll("input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, textarea")].slice(0, 3).map(x => x.name).join() === "nom,telephone,email"
    && f.querySelector("details#abo-choix-pli #abo-metiers") && f.querySelector("details#abo-choix-pli #abo-gouv") && !f.querySelector("details#abo-choix-pli").open
    && f.querySelector("button[type=submit]").textContent.trim() === "Je m'inscris, puis je paie");
  f.querySelector('#abo-metiers input').checked = true; f.querySelector('[name="suivis"]').value = "n° 2390 ; 2412, abc";
  await soumettre();
  check("alertes : conditions non acceptées → rien n'est envoyé", envois.length === 0 && /conditions/.test(d.getElementById("abo-status").textContent));
  d.getElementById("abo-conditions").checked = true;
  await soumettre();
  const corps = envois[0] && envois[0][1];
  check("alertes : envoi à Formspree avec la ligne « pour_activer » (téléphone 8 chiffres, concours suivis nettoyés), puis confirmation",
    envois.length === 1 && /formspree\.io\/f\/mwlpakqj/.test(envois[0][0]) && corps.get("telephone") === "24321390" && corps.get("suivis") === "2390, 2412"
    && /suivis: 2390,2412/.test(corps.get("pour_activer")) && f.hidden && !d.getElementById("apres-abo").hidden
    && /code%3A%20[A-HJ-NP-Z2-9]{6}$/.test(encodeURIComponent(corps.get("pour_activer"))));
  // 14/10/2026 (règle commune § 15 : inscription immédiate ; plus d'essai depuis le 20/10/2026) : code créé sur place, lien Telegram avec les choix, gestes expliqués avant
  const code = d.getElementById("abo-code").textContent, lienTg = d.getElementById("abo-ouvrir-tg").getAttribute("href");
  const mSorted = f.getAttribute("data-metiers").split(","), premier = f.querySelector('#abo-metiers input').value;
  check("inscription immédiate : code de 6 caractères affiché, « Ouvrir Telegram » avec les choix (start=e<CODE>_<métiers>_x), code envoyé à Formspree et dans WhatsApp",
    /^[A-HJ-NP-Z2-9]{6}$/.test(code) && lienTg === `https://t.me/AlerteConcoursTunisieBot?start=e${code}_${w.ESSAI_ALERTES.encoder([premier], mSorted)}_x`
    && lienTg.split("start=")[1].length <= 64 && corps.get("code") === code && /code%20/.test(d.getElementById("abo-preuve-apres").getAttribute("href")));
  check("inscription immédiate : 3 gestes expliqués avant Telegram (DÉMARRER, réponse le matin suivant vers 8 h) ; plus d'« activation sous 24 heures »",
    d.querySelectorAll("#apres-abo .etapes-tg li").length === 3 && /DÉMARRER/.test(d.getElementById("apres-abo").textContent)
    && /le matin suivant, vers 8 h/.test(d.getElementById("apres-abo").textContent) && !/24 heures/.test(al));
  // 25/11/2026 (parcours commun des Pass, règle commune § 70) : page « Dernière étape » + mémoire « pass-commande » (FR puis AR)
  const ap = d.getElementById("apres-abo"), txt = ap.textContent;
  check("dernière étape (FR) : code en gros + « numéro de commande … motif du paiement » + « Vous le recevez aussi par e-mail » AFFICHÉ (e-mail automatique en service, EMAIL_AUTO = true) + motif = le code + filet « oublié le code ? »",
    ap.querySelector(".code-commande #abo-code").textContent === code && /C'est votre numéro de commande : écrivez-le dans le motif du paiement, il nous sert à reconnaître votre paiement\./.test(txt)
    && ap.querySelectorAll("[data-email-auto]").length === 1 && !ap.querySelector("[data-email-auto]").hidden && /Vous le recevez aussi par e-mail/.test(ap.querySelector("[data-email-auto]").textContent) && [...ap.querySelectorAll(".paie-etapes .paie-code")].length === 1 && ap.querySelector(".paie-etapes .paie-code").textContent === code
    && /Vous avez oublié le code dans le motif \? Ce n'est pas grave/.test(txt) && corps.get("pour_activer").endsWith("code: " + code));
  { const e = emails[0], j = e ? JSON.parse(e[1].body) : {};
    check("e-mail automatique (FR) : UNE demande à https://api-email.clicvia.com/inscription (JSON) avec site concours, langue fr, nom, e-mail, CE code, métiers, gouvernorats, formule et lien Telegram",
      emails.length === 1 && e[0] === "https://api-email.clicvia.com/inscription" && e[1].method === "POST" && /application\/json/.test(e[1].headers["Content-Type"])
      && j.site === "concours" && j.langue === "fr" && j.nom === "Test Candidat" && j.email === "candidat@exemple.tn" && j.code === code
      && Array.isArray(j.metiers) && j.metiers.length === 1 && j.gouvernorats.join() === "tous" && j.formule === "3 mois" && j.lien_telegram === lienTg);
    if (VERIFIER_EMAIL) check("e-mail automatique (FR) : la demande envoyée est ACCEPTÉE par le vrai verifier() du service (worker.js + sites.json de projets-ahmed)",
      !!(VERIFIER_EMAIL(j, "https://concours.clicvia.com") || {}).d); }
  check("CSP de la page alertes/ : connect-src autorise https://api-email.clicvia.com (sinon le navigateur bloque l'e-mail automatique)",
    /connect-src[^;]*https:\/\/api-email\.clicvia\.com/.test(al) && /connect-src[^;]*https:\/\/api-email\.clicvia\.com/.test(lire("ar/alertes/index.html")));
  check("dernière étape (FR) : bouton « J'ai payé : envoyer la capture du reçu » pré-rempli « J'ai payé 15 DT, je joins la capture du paiement pour Alerte Concours Tunisie — code <CODE> — 3 mois — <nom>. » (29/11/2026) + phrase « Sans capture… », sans téléphone",
    decodeURIComponent(d.getElementById("abo-preuve-apres").getAttribute("href")) === `https://wa.me/21624321390?text=J'ai payé 15 DT, je joins la capture du paiement pour Alerte Concours Tunisie — code ${code} — 3 mois — Test Candidat.`
      && d.getElementById("abo-preuve-apres").textContent.includes("J'ai payé : envoyer la capture du reçu")
      && d.getElementById("abo-preuve-apres").nextElementSibling.textContent.includes("Sans capture et sans paiement reçu, les alertes ne sont pas activées.")
    && [...d.querySelectorAll("a.btn-wa")].every(a => !/24321390|24 321 390/.test(decodeURIComponent(a.getAttribute("href")).split("text=")[1])));
  const memo = w.localStorage.getItem("pass-commande"), m = JSON.parse(memo || "{}");
  check("mémoire pass-commande : code, formule, date, lien Telegram — rien de personnel (ni nom, ni téléphone, ni e-mail)",
    m.code === code && m.formule === "3 mois" && /^\d{4}-\d{2}-\d{2}$/.test(m.date) && m.tg === lienTg && Object.keys(m).sort().join() === "code,date,formule,tg"
    && !/Test Candidat|24321390|24 321 390|candidat@exemple|exemple\.tn/.test(JSON.stringify(Object.assign({}, w.localStorage))));
  // retour sur la page (nouvelle fenêtre, même mémoire) : bandeau « commande en attente » à la place du formulaire
  const revenir = (page, url, valeur) => { const dd = new JSDOM(page, { runScripts: "outside-only", url, pretendToBeVisual: true });
    if (valeur) dd.window.localStorage.setItem("pass-commande", valeur); dd.window.fetch = () => Promise.resolve({ ok: true });
    dd.window.eval((lire("assets/page.js") + lire("assets/moteur-commun.js"))); dd.window.eval(PASS_JS); dd.window.document.dispatchEvent(new dd.window.Event("DOMContentLoaded")); return dd.window; };
  { const w2 = revenir(al, "https://concours.clicvia.com/alertes/", memo), d2 = w2.document, at = d2.getElementById("abo-attente");
    check("retour sur la page (FR) : bandeau « Votre commande en attente : code … — 3 mois » + 3 étapes du paiement (motif = code) + WhatsApp avec le code + « Ouvrir Telegram » (même lien), formulaire caché",
      !at.hidden && d2.getElementById("abo-form").hidden && /Votre commande en attente :/.test(at.textContent) && at.querySelector("[data-code]").textContent === code
      && decodeURIComponent(at.querySelector("a.btn-wa").getAttribute("href")) === `https://wa.me/21624321390?text=J'ai payé 15 DT, je joins la capture du paiement pour Alerte Concours Tunisie — code ${code} — 3 mois.`
      && at.querySelector("[data-formule]").textContent === "3 mois" && at.querySelectorAll(".paie-etapes li").length === 3 && at.querySelector(".paie-code").textContent === code
      && decodeURIComponent(at.querySelector("a.btn-wa").getAttribute("href")).includes("code " + code) && d2.getElementById("abo-attente-tg").getAttribute("href") === lienTg
      && /oublié le code/.test(at.textContent));
    d2.getElementById("abo-nouvelle").dispatchEvent(new w2.Event("click"));
    check("« Nouvelle commande » : mémoire effacée, bandeau caché, formulaire de nouveau visible", w2.localStorage.getItem("pass-commande") === null && at.hidden && !d2.getElementById("abo-form").hidden); }
  { const vieux = JSON.stringify(Object.assign({}, m, { date: new Date(Date.now() - 61 * 864e5).toISOString().slice(0, 10) }));
    const w3 = revenir(al, "https://concours.clicvia.com/alertes/", vieux), w4 = revenir(al, "https://concours.clicvia.com/alertes/", JSON.stringify(Object.assign({}, m, { code: "abc" })));
    check("mémoire pass-commande : gardée 60 jours (au-delà : effacée, pas de bandeau) ; code au mauvais format ignoré",
      w3.document.getElementById("abo-attente").hidden && w3.localStorage.getItem("pass-commande") === null && !w3.document.getElementById("abo-form").hidden
      && w4.document.getElementById("abo-attente").hidden && w4.localStorage.getItem("pass-commande") === null); }
  { // page arabe : mêmes protections, textes en arabe
    const alAr = lire("ar/alertes/index.html"), envAr = [];
    const dA = new JSDOM(alAr, { runScripts: "outside-only", url: "https://concours.clicvia.com/ar/alertes/", pretendToBeVisual: true }), wA = dA.window, D2 = wA.document;
    const emAr = [];
    wA.fetch = (url, o) => { if (/api-email\.clicvia\.com/.test(url)) emAr.push(JSON.parse(o.body)); else envAr.push(o.body); return Promise.resolve({ ok: true }); };
    wA.eval((lire("assets/page.js") + lire("assets/moteur-commun.js"))); wA.eval(PASS_JS); D2.dispatchEvent(new wA.Event("DOMContentLoaded"));
    const fA = D2.getElementById("abo-form");
    { const cacheA = D2.querySelector('label[for="abo-email"] [data-email-auto]');
      fA.querySelector('[name="nom"]').value = "اختبار"; fA.querySelector('[name="telephone"]').value = "24321390";
      fA.dispatchEvent(new wA.Event("submit", { cancelable: true })); await new Promise(r => setTimeout(r, 20));
      check("formulaire (AR) : promesse « يصلك عليه رمزك وخطوات الدفع » AFFICHÉE ; sans e-mail : « اكتب بريدك الإلكتروني: يصلك عليه رمزك وخطوات الدفع. », rien n'est envoyé",
        cacheA && !cacheA.hidden && /يصلك عليه رمزك وخطوات الدفع/.test(cacheA.textContent)
        && D2.getElementById("abo-status").textContent === "اكتب بريدك الإلكتروني: يصلك عليه رمزك وخطوات الدفع." && envAr.length === 0 && emAr.length === 0); }
    fA.querySelector('[name="nom"]').value = "اختبار"; fA.querySelector('[name="telephone"]').value = "24321390"; fA.querySelector('[name="email"]').value = "a@exemple.tn";
    fA.querySelector('#abo-metiers input').checked = true; fA.querySelector('#abo-gouv input[value="sfax"]').checked = true;
    fA.querySelector('input[name="formule"][value="1 an"]').checked = true; D2.getElementById("abo-conditions").checked = true;
    fA.dispatchEvent(new wA.Event("submit", { cancelable: true })); await new Promise(r => setTimeout(r, 20));
    const cA = D2.getElementById("abo-code").textContent, tA = D2.getElementById("apres-abo").textContent;
    check("dernière étape (AR) : code en gros, « هذا رقم طلبك… » + « يصلك أيضًا… » affiché + filet, WhatsApp « دفعت 39 دينارًا، وأرفق صورة الوصل لـ… — الرمز <CODE> — سنة — <الاسم>. » + «دفعت: أرسل صورة الوصل» + «بدون صورة الوصل…», code envoyé à Formspree",
      /^[A-HJ-NP-Z2-9]{6}$/.test(cA) && tA.includes("هذا رقم طلبك: اكتبه في خانة سبب الدفع، يساعدنا على التعرّف على دفعتك.") && !D2.querySelector("#apres-abo [data-email-auto]").hidden
      && tA.includes("نسيت الرمز في سبب الدفع؟") && decodeURIComponent(D2.getElementById("abo-preuve-apres").getAttribute("href")) === `https://wa.me/21624321390?text=دفعت 39 دينارًا، وأرفق صورة الوصل لـتنبيه المناظرات تونس — الرمز ${cA} — سنة — اختبار.`
      && D2.getElementById("abo-preuve-apres").textContent.includes("دفعت: أرسل صورة الوصل") && tA.includes("بدون صورة الوصل وبدون وصول الدفع، لا تُفعَّل التنبيهات.")
      && envAr.length === 1 && envAr[0].get("code") === cA && envAr[0].get("pour_activer").endsWith("code: " + cA));
    check("e-mail automatique (AR) : demande au service en langue ar, avec CE code, le nom arabe, la formule « 1 an »",
      emAr.length === 1 && emAr[0].langue === "ar" && emAr[0].code === cA && emAr[0].nom === "اختبار" && emAr[0].formule === "1 an" && emAr[0].site === "concours");
    if (VERIFIER_EMAIL) check("e-mail automatique (AR) : demande ACCEPTÉE par le vrai verifier() du service", !!(VERIFIER_EMAIL(emAr[0] || {}, "https://concours.clicvia.com") || {}).d);
    const mA = wA.localStorage.getItem("pass-commande"), wB = revenir(alAr, "https://concours.clicvia.com/ar/alertes/", mA), atB = wB.document.getElementById("abo-attente");
    check("retour sur la page (AR) : bandeau « طلبك في الانتظار » avec le code et « سنة », formulaire caché, rien de personnel dans la mémoire",
      !atB.hidden && /طلبك في الانتظار/.test(atB.textContent) && atB.querySelector("[data-code]").textContent === cA && atB.querySelector("[data-formule]").textContent === "سنة"
      && wB.document.getElementById("abo-form").hidden && !/اختبار|24321390|exemple/.test(mA)); }
  check("inscription immédiate : listes triées du formulaire = cases du formulaire", JSON.stringify([...f.querySelectorAll('#abo-metiers input')].map(x => x.value).sort()) === JSON.stringify(mSorted));
}

// 15/10/2026 (demande d'Ahmed) : « Votre avis » = e-mail obligatoire + confirmation bien visible dans la carte
check("Votre avis : e-mail obligatoire (required, « obligatoire ») et confirmation « Merci ! Votre avis a bien été envoyé » dans la carte",
  /id="avis-email" name="email" autocomplete="email" required/.test(acc) && /obligatoire, pour vous répondre/.test(acc)
  && /avis-merci/.test(lire("assets/avis.js")) && /Merci ! Votre avis a bien été envoyé/.test(lire("assets/avis.js")) && /\[\^\\s@\]\+@/.test(lire("assets/avis.js")));
// ---- Rapports du mois (18/10/2026, règle commune § 25) : chiffres = données du site, mois fini figé, plan du site
{ const H = existsSync(join(root, "donnees/rapports.json")) ? JSON.parse(lire("donnees/rapports.json")).mois : {};
  const mois = Object.keys(H).sort();
  check("rapports : historique présent, au moins le mois des données", mois.length >= 1 && !!H[(D.lu_le || "").slice(0, 7)]);
  const pr = ["rapports/index.html", ...mois.map(m => `rapports/${m}/index.html`)];
  check("rapports : rapports/ et une page par mois, propres (titre, description, canonique, CSP, FR + AR, aucun trou, pas de script en ligne)", pr.every(p => existsSync(join(root, p)) && (h =>
    /<title>[^<]{10,}<\/title>/.test(h) && /name="description" content="[^"]{30,}"/.test(h) && h.includes(`<link rel="canonical" href="https://concours.clicvia.com/${p.replace(/index\.html$/, "")}">`)
    && h.includes('http-equiv="Content-Security-Policy"') && h.includes('data-l="fr"') && !h.includes('data-l="ar"') && existsSync(join(root, "ar", p)) && lire("ar/" + p).includes('data-l="ar"') && !/undefined|NaN|None|\[object/.test(h) && !/ on[a-z]+="/.test(h)
    && !/<script>(?!\s*$)/.test(h.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, "")))(lire(p))));
  check("rapports : JSON-LD Article + FAQ + fil d'Ariane, méthode et « Citer ces chiffres » sur chaque mois", mois.every(m => (h => h.includes('"@type": "Article"') && h.includes('"@type": "FAQPage"')
    && h.includes('"@type": "BreadcrumbList"') && h.includes('id="methode"') && h.includes('id="citer"'))(lire(`rapports/${m}/index.html`))));
  check("rapports : rapports/ et le DERNIER mois dans le plan du site (réduit, VIS.3) avec la date de leurs chiffres", sm.includes("<loc>https://concours.clicvia.com/rapports/</loc>")
    && sm.includes(`<loc>https://concours.clicvia.com/rapports/${mois[mois.length - 1]}/</loc><lastmod>${H[mois[mois.length - 1]].dernier_jour}</lastmod>`));   // VIS.3 : dernier mois seul
  check("rapports : lien dans le pied de page (toutes les pages) et sur l'accueil", (lire("assets/page.js") + lire("assets/moteur-commun.js")).includes('href="${site}rapports/"') && acc.includes('href="rapports/"'));
  check("rapports : 1er mois = « Premier rapport » sans évolution ; mois suivants = évolution", mois.every((m, i) => (h => i === 0 ? h.includes("Premier rapport") && !h.includes('id="evolution"')
    : h.includes('id="evolution"') && !h.includes("Premier rapport"))(lire(`rapports/${m}/index.html`))));
  check("rapports : un mois fini dit « figés » avec sa dernière date ; seul le dernier mois peut être en cours", mois.every((m, i) => (h => H[m].fini
    ? h.includes("figés") && h.includes(`au ${H[m].dernier_jour.split("-").reverse().join("/")}`) && !H[m].vus : i === mois.length - 1 && h.includes("mois en cours"))(lire(`rapports/${m}/index.html`))));
  // chiffres du mois en cours = données du site (même jour) = accueil
  const m = (D.lu_le || "").slice(0, 7), e = H[m];
  if (e && e.dernier_jour === D.lu_le) {
    const ouv = D.concours.filter(c => !c.cloture_candidatures || c.cloture_candidatures >= D.lu_le), somme = cs => cs.reduce((a, c) => a + (c.postes || 0), 0);
    const h = lire(`rapports/${m}/index.html`), nb = id => +((h.match(new RegExp(`id="${id}">([\\d ]+)<`)) || [])[1] || "-1").replace(/ /g, "");
    const fr = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
    check(`rapports : concours ouverts (${ouv.length}) et postes (${somme(ouv)}) = données du site et accueil`, nb("rap-ouverts") === ouv.length && nb("rap-postes") === somme(ouv)
      && acc.includes(`<div class="r-ouverts" id="r-ouverts"><b>${ouv.length}</b>`) && acc.includes(`${fr(somme(ouv))} postes à pourvoir en tout`));
    const nat = ouv.filter(c => c.gouvernorat === "national");
    check("rapports : nationaux / locaux = données", nb("rap-nationaux") === nat.length && nb("rap-locaux") === ouv.length - nat.length);
    const lignesG = [...h.matchAll(/<tr data-gouv="([a-z-]+)" data-n="(\d+)" data-postes="(\d+)">/g)];
    check("rapports : chaque ligne par gouvernorat = concours ouverts de ce gouvernorat (et nationaux), aucun gouvernorat oublié",
      lignesG.every(([, g, n, p]) => (cs => cs.length === +n && somme(cs) === +p)(ouv.filter(c => c.gouvernorat === g)))
      && new Set(lignesG.map(x => x[1])).size === new Set(ouv.map(c => c.gouvernorat)).size);
    const lignesM = [...h.matchAll(/<tr data-metier="([a-z-]+)" data-n="(\d+)" data-postes="(\d+)">/g)];
    check("rapports : chaque ligne par métier = concours ouverts de ce métier", lignesM.length === new Set(ouv.map(c => c.metier)).size
      && lignesM.every(([, mt, n, p]) => (cs => cs.length === +n && somme(cs) === +p)(ouv.filter(c => c.metier === mt))));
    const urg = ouv.filter(c => c.cloture_candidatures && (new Date(c.cloture_candidatures) - new Date(D.lu_le)) / 864e5 < 7).length;
    check("rapports : clôturent sous 7 jours = accueil", nb("rap-semaine") === urg && acc.includes(`<div class="r-urgent" id="r-urgent"><b>${urg}</b>`));
    const orgs = {}; ouv.forEach(c => orgs[c.organisme] = (orgs[c.organisme] || 0) + 1);
    const nOrg = Object.values(orgs).filter(n => n >= 3).length;
    check("rapports : organismes classés seulement avec au moins 3 concours, et seulement s'il y en a au moins 3", nOrg >= 3 ? (h.match(/<tr data-n="\d+"><th scope="row" dir="rtl"/g) || []).length === nOrg : !h.includes('id="organismes"'));
  }
}
// ---- Rapports du mois : UN SEUL bouton « Partager ce rapport » en haut et en bas, signature, aperçu de partage (18/10/2026)
{ const H = existsSync(join(root, "donnees/rapports.json")) ? JSON.parse(lire("donnees/rapports.json")).mois : {};
  const pr = [["rapports/index.html", "rapports/"], ...Object.keys(H).sort().map(m => [`rapports/${m}/index.html`, `rapports/${m}/`])];
  for (const [f, c] of pr) {
    const h = lire(f), url = "https://concours.clicvia.com/" + c;
    const bt = [...h.matchAll(/<button class="rap-partager" type="button" data-partage-rapport data-url="([^"]+)" data-titre="([^"]+)" data-texte="([^"]+)"/g)];
    const iH = h.indexOf("rap-partage-haut"), i1 = h.indexOf("<section", h.indexOf("<main")), iB = h.lastIndexOf("data-partage-rapport"), iC = h.lastIndexOf("</section>", h.indexOf("</main>"));
    check(`${c} : 2 boutons « Partager ce rapport » (haut + bas) avec la bonne adresse`, bt.length === 2 && bt.every(m => m[1] === url) && (h.match(/Partager ce rapport/g) || []).length === 2
      && iH > h.indexOf("<main") && iH < i1 && iB > iC);
    check(`${c} : le texte partagé dit de quel site vient l'article`, bt.every(m => m[3].startsWith(m[2] + " — Rapport du mois d’Alerte Concours Tunisie :") && !/clicvia|https?:/.test(m[3])));
    check(`${c} : plus de phrase d'aide sous le bouton (demande d'Ahmed) et zone « Lien copié »`, (h.match(/le menu de votre téléphone s’ouvre/g) || []).length === 0
      && (h.match(/تُفتح قائمة المشاركة في هاتفك/g) || []).length === 0 && (h.match(/class="rap-partage-ok" role="status"/g) || []).length === 2);
    check(`${c} : aucun bouton séparé Facebook / WhatsApp / LinkedIn`, !/facebook\.com\/sharer|wa\.me\/|api\.whatsapp|linkedin\.com\/share|twitter\.com\/intent/.test(h));
    check(`${c} : signature « Un rapport d’Alerte Concours Tunisie · concours.clicvia.com » sous le titre`, /<\/h1>\s*<p class="rap-signature"><span data-l="fr">Un rapport d’<b>Alerte Concours Tunisie<\/b> · concours\.clicvia\.com<\/span>/.test(h));
    const meta = n => (h.match(new RegExp(`<meta (?:name|property)="${n}" content="([^"]*)"`)) || [])[1] || "";
    check(`${c} : aperçu de partage (description et og:description commencent par le nom du site, og:title, og:image, og:url justes)`,
      meta("description").startsWith("Alerte Concours Tunisie — rapport du mois. ") && meta("og:description") === meta("description") && meta("og:title").length > 10
      && !meta("og:title").includes(" | ") && meta("og:url") === url && (c === "rapports/" ? meta("og:image") === "https://concours.clicvia.com/assets/og-image-v2.jpg" && existsSync(join(root, "assets/og-image-v2.jpg")) : meta("og:image").startsWith(url + "apercu-")));
    // image PROPRE à chaque rapport du mois (18/10/2026, Ahmed : sur Facebook, l'aperçu montrait l'image du site, pas l'article)
    if (c !== "rapports/") {
      const og = meta("og:image").replace("https://concours.clicvia.com/", ""), nom = og.split("/").pop();
      const ld = (h.match(/"@type": "Article"[^\n]*"image": "([^"]+)"/) || [])[1];
      check(`${c} : image d'aperçu propre au rapport (apercu-<empreinte>.jpg dans son dossier, < 250 Ko, JPEG 1200 × 630, aussi dans le JSON-LD Article, une seule)`,
        og === c + nom && /^apercu-[0-9a-f]{8}\.jpg$/.test(nom) && existsSync(join(root, og)) && statSync(join(root, og)).size < 250 * 1024
        && (b => b[0] === 0xFF && b[1] === 0xD8 && (() => { for (let i = 2; i < b.length - 8;) { if (b[i] !== 0xFF) return false; const t = b[i + 1], n = b.readUInt16BE(i + 2);
          if (t >= 0xC0 && t <= 0xC3) return b.readUInt16BE(i + 5) === 630 && b.readUInt16BE(i + 7) === 1200; i += 2 + n; } return false; })())(readFileSync(join(root, og)))
        && ld === meta("og:image") && readdirSync(join(root, c)).filter(f => /^apercu-.*\.jpg$/.test(f)).length === 1
        && meta("og:type") === "article");
    }
  }
  const pj = (lire("assets/page.js") + lire("assets/moteur-commun.js")), css = lire("assets/style.css");
  check("rapports : code du bouton dans page.js (écouteur, navigator.share, copie, message « Lien copié », window.prompt, GoatCounter)", pj.includes('closest("button[data-partage-rapport]")')
    && pj.includes("navigator.share({ title: titre, text: texte, url: url })") && pj.includes("navigator.clipboard.writeText(texte + \" \" + url)") && pj.includes("Lien copié ✓ — collez-le où vous voulez")
    && pj.includes("window.prompt(") && /goatcounter\.count\(\{ path: "partage"/.test(pj) && pj.indexOf("data-partage-rapport") < pj.indexOf(">>> vidéo de présentation"));
  check("rapports : bouton tactile (≥ 44 px de haut) et pas la classe du petit bouton rond .partager", /\.rap-partager\{[^}]*min-height:(4[4-9]|[5-9]\d)px/.test(css) && ![...lire("rapports/index.html").matchAll(/<button class="([^"]*)" type="button" data-partage-rapport/g)].some(m => m[1].split(/\s+/).includes("partager")));
  if (JSDOM) {
    const f = Object.keys(H).length ? `rapports/${Object.keys(H).sort().pop()}/index.html` : "rapports/index.html";
    const essai = async (share, clip) => {
      const dom = new JSDOM(lire(f).replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, ""), { runScripts: "outside-only", url: "https://concours.clicvia.com/" + f.replace(/index\.html$/, ""), pretendToBeVisual: true });
      const w = dom.window, journal = { share: null, clip: null, prompt: null, compte: null };
      w.localStorage.setItem("langue", "fr");
      if (share) Object.defineProperty(w.navigator, "share", { value: o => { journal.share = o; return Promise.resolve(); }, configurable: true });
      if (clip) Object.defineProperty(w.navigator, "clipboard", { value: { writeText: t => { journal.clip = t; return Promise.resolve(); } }, configurable: true });
      w.prompt = (a, b) => { journal.prompt = b; return null; };
      w.goatcounter = { count: o => { journal.compte = o; } };
      w.eval((lire("assets/page.js") + lire("assets/moteur-commun.js"))); w.document.dispatchEvent(new w.Event("DOMContentLoaded"));
      const b = w.document.querySelectorAll("button[data-partage-rapport]")[1];
      b.dispatchEvent(new w.MouseEvent("click", { bubbles: true }));
      await new Promise(r => setTimeout(r, 30));
      return { journal, b, ok: b.parentNode.querySelector(".rap-partage-ok").textContent };
    };
    const t1 = await essai(true, true);
    check("navigateur : rapport → téléphone : menu de partage avec titre, texte « … Rapport du mois d’Alerte Concours Tunisie » et lien ; clic compté", t1.journal.share && t1.journal.share.url === t1.b.dataset.url
      && t1.journal.share.text.includes("Rapport du mois d’Alerte Concours Tunisie") && !t1.journal.clip && t1.journal.compte && t1.journal.compte.path.startsWith("partage/rapports/"));
    const t2 = await essai(false, true);
    check("navigateur : rapport → ordinateur : texte + lien copiés et « Lien copié ✓ » affiché", t2.journal.clip === t2.b.dataset.texte + " " + t2.b.dataset.url && t2.ok.startsWith("Lien copié ✓"));
    const t3 = await essai(false, false);
    check("navigateur : rapport → sans presse-papiers : fenêtre avec le lien", t3.journal.prompt === t3.b.dataset.texte + " " + t3.b.dataset.url);
  }
}
// ---- og:locale lisible par Facebook (18/10/2026) : « fr_TN » / « ar_TN » sont REJETÉS par Facebook (« n'a pas pu être analysée en tant
// que type enum ») et l'aperçu partagé était faux ; valeurs admises : fr_FR, ar_AR, en_US.
{ const pagesLoc = [...sm.matchAll(/<loc>https:\/\/[^/]+\/([^<]*)<\/loc>/g)].map(m => m[1] + "index.html").filter(f => existsSync(join(root, f)));
  const mauvaises = pagesLoc.filter(f => { const h = lire(f); return /_TN"/.test(h) || [...h.matchAll(/property="og:locale(?::alternate)?" content="([^"]+)"/g)].some(m => !["fr_FR", "ar_AR", "en_US"].includes(m[1])); });
  check(`og:locale admis par Facebook (fr_FR / ar_AR / en_US, jamais fr_TN ni ar_TN) sur les ${pagesLoc.length} pages du plan du site`, pagesLoc.length > 3 && mauvaises.length === 0);
  if (mauvaises.length) console.log("   og:locale refusé : " + mauvaises.slice(0, 5).join(", "));
}

// 18/10/2026 (décision d'Ahmed) : motif du paiement = le CODE PERSONNEL, jamais le nom (deux clients peuvent avoir le même nom)
check("paiement : le motif est le code personnel, jamais « nom … (motif du paiement) »",
  !/nom[^<]{0,40}\(motif du paiement\)/.test(lire("alertes/index.html")) && !/motif\s*[:=]\s*(votre )?nom/i.test(lire("alertes/index.html")));
// ---- 25/11/2026 (« Fais 1, 2, 3, 4 et pas de gratuité », Ahmed) : encadré « Ne ratez plus un concours » vers les alertes PAYANTES
//      sur chaque fiche de concours (anciennes comprises), page métier et page gouvernorat, FR + ar/ ; « Me rappeler la date limite » ;
//      cases cochées d'après l'adresse sur alertes/ ; clics comptés dans GoatCounter (événements /alerte-concours-tunisie/clic/<nom>).
{ const enc = h => (h.match(/<!--encadre-alertes-->([\s\S]*?)<!--\/encadre-alertes-->/) || [])[1] || "";
  const lien = h => ((enc(h).match(/id="encadre-btn" href="([^"]*)" data-clic="([a-z-]+)"/) || []).slice(1));
  const jourMs = x => Date.parse(x + "T00:00:00Z"), LU = D.lu_le;
  const attenduFiche = c => "../../alertes/?" + [`metier=${c.metier}`].concat(c.gouvernorat === "national" ? [] : [`gouv=${c.gouvernorat}`]).join("&amp;") + "#inscription";
  const ko1 = [], ko2 = [];
  for (const c of DC) for (const pref of ["", "ar/"]) {
    const f = `${pref}concours/${c.id}/index.html`; if (!existsSync(join(root, f))) { if (!pref) ko1.push(f + " (absente)"); continue; }
    const h = lire(f), e = enc(h), [href, clic] = lien(h);
    const bonTexte = pref ? /لا تفوّت/.test(e) && !/Ne ratez plus/.test(e) : /Ne ratez plus un concours/.test(e) && !/[؀-ۿ]/.test(e);
    if (href !== attenduFiche(c) || clic !== "alertes-fiche" || !bonTexte || !/15.DT \/ 3.mois|⁦15⁩ دينار/.test(e)) ko1.push(f);
    // rappel : seulement si la date limite est à plus de 3 jours (date de construction >= date des données : un jour d'écart toléré)
    const lim = c.cloture_candidatures, reste = lim ? (jourMs(lim) - jourMs(LU)) / 864e5 : null, r = e.match(/<p class="encadre-rappel" data-rappel-limite="([^"]+)"><a class="btn-clair" id="rappel-btn" href="([^"]*)" data-clic="rappel-date">/);
    if (r ? !(reste > 3 && r[1] === lim && r[2] === attenduFiche(c).replace("?", `?suivi=${c.id}&amp;`)) : (reste !== null && reste > 4)) ko2.push(f + (r ? " (rappel en trop)" : " (rappel manquant)"));
  }
  check(`encadré alertes sur chaque fiche du jour (${DC.length}, FR + ar/) : texte de la langue, prix, lien alertes/?metier=…&gouv=… (aucun gouvernorat pour un concours national), clic « alertes-fiche »` + (ko1.length ? " — " + ko1.slice(0, 4).join(", ") : ""), D.concours.length > 0 && !ko1.length);
  check("« Me rappeler la date limite » : présent seulement si l'inscription se termine dans plus de 3 jours, lien alertes/?suivi=<n°>&metier=…, clic « rappel-date »" + (ko2.length ? " — " + ko2.slice(0, 4).join(", ") : ""),
    !ko2.length && D.concours.some(c => c.cloture_candidatures && (jourMs(c.cloture_candidatures) - jourMs(LU)) / 864e5 > 4 ? /id="rappel-btn"/.test(lire(`concours/${c.id}/index.html`)) : false));
  const ids = new Set(D.concours.map(c => String(c.id))), anciennes = readdirSync(join(root, "concours")).filter(n => !ids.has(n) && existsSync(join(root, "concours", n, "index.html")));
  const ko3 = [];
  for (const n of anciennes) for (const pref of ["", "ar/"]) {
    const f = `${pref}concours/${n}/index.html`; if (!existsSync(join(root, f))) continue;
    const h = lire(f), [href, clic] = lien(h);
    if (!/^\.\.\/\.\.\/alertes\/\?metier=[a-z-]+(&amp;gouv=[a-z-]+)?#inscription$/.test(href || "") || clic !== "alertes-fiche" || /id="rappel-btn"/.test(h) || (h.match(/id="encadre-alertes"/g) || []).length !== 1) ko3.push(f);
  }
  check(`encadré alertes aussi sur les ${anciennes.length} anciennes fiches (concours clos, FR + ar/), une seule fois, sans bouton de rappel` + (ko3.length ? " — " + ko3.slice(0, 4).join(", ") : ""), anciennes.length > 0 && !ko3.length);
  const ouvM = D.concours.filter(c => !c.cloture_candidatures || c.cloture_candidatures >= LU);
  const ko4 = [];
  for (const m of readdirSync(join(root, "metier"))) for (const pref of ["", "ar/"]) {
    const f = `${pref}metier/${m}/index.html`, h = lire(f), e = enc(h), [href, clic] = lien(h);
    const compte = (h.match(/id="compte"[^>]*><span>(\d+) concours/) || [])[1];
    if (!compte) { if (e) ko4.push(f + " (encadré sur une page sans liste)"); continue; }
    const n = (pref ? e.match(/⁦(\d+)⁩ مناظرة/) : e.match(/(\d+) concours /)) || [];
    if (n[1] !== compte || href !== `../../alertes/?metier=${m}#inscription` || clic !== "alertes-metier" || !(pref ? /كن أول من يعلم/ : /Soyez prévenu des prochains/).test(e)) ko4.push(f + ` (${n[1]} / ${compte})`);
  }
  for (const g of [...GOUVS, "national"]) for (const pref of ["", "ar/"]) {
    const f = `${pref}gouvernorat/${g}/index.html`, h = lire(f), e = enc(h), [href, clic] = lien(h);
    const compte = (h.match(/id="compte"[^>]*><span>(\d+) concours/) || [])[1];
    if (!compte) { if (e) ko4.push(f + " (encadré sur une page sans liste)"); continue; }
    const n = (pref ? e.match(/⁦(\d+)⁩ مناظرة/) : e.match(/(\d+) concours /)) || [];
    if (n[1] !== compte || href !== (g === "national" ? "../../alertes/#inscription" : `../../alertes/?gouv=${g}#inscription`) || clic !== "alertes-gouvernorat") ko4.push(f + ` (${n[1]} / ${compte})`);
  }
  check("encadré alertes sur les pages métier et gouvernorat (FR + ar/) : « N concours … ouverts. Soyez prévenu des prochains », N = le nombre de la liste de la page, lien alertes/?metier= ou ?gouv=, clic compté" + (ko4.length ? " — " + ko4.slice(0, 4).join(", ") : ""), !ko4.length);
  // compte de la page = vrai nombre de concours ouverts (et pas seulement celui écrit dans la page)
  check("pages métier / gouvernorat : le nombre de l'encadré = le nombre de concours ouverts des données", ["ouvrier", "administratif"].every(m => !existsSync(join(root, `metier/${m}/index.html`)) || !enc(lire(`metier/${m}/index.html`)) || enc(lire(`metier/${m}/index.html`)).includes(`${ouvM.filter(c => c.metier === m).length} concours `)));
  if (JSDOM) {
    // alertes/ : cases cochées d'après l'adresse ; valeurs inconnues ignorées sans erreur ; « tous » exclusif
    const essaiAlertes = (f, q) => {
      const erreurs = [];
      const dom = new JSDOM(lire(f).replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, ""), { runScripts: "outside-only", url: "https://concours.clicvia.com/" + f.replace(/index\.html$/, "") + q, pretendToBeVisual: true });
      const w = dom.window; w.allerVers = () => {}; w.fetch = () => Promise.resolve({ ok: true });
      w.addEventListener("error", e => erreurs.push(e.message));
      try { w.eval((lire("assets/page.js") + lire("assets/moteur-commun.js"))); w.eval(PASS_JS); w.document.dispatchEvent(new w.Event("DOMContentLoaded")); } catch (e) { erreurs.push(String(e)); }
      const d = w.document, coches = n => [...d.querySelectorAll(`input[name="${n}"]:checked`)].map(x => x.value);
      return { m: coches("metiers"), g: coches("gouvernorats"), s: d.querySelector('[name="suivis"]').value, info: !d.getElementById("abo-repris").hidden, erreurs };
    };
    for (const f of ["alertes/index.html", "ar/alertes/index.html"]) {
      const a = essaiAlertes(f, "?suivi=2390&metier=ingenieur&gouv=sfax#inscription");
      check(`${f} : ?metier=ingenieur&gouv=sfax&suivi=2390 → « Ingénieurs » et « Sfax » cochés, 2390 dans « concours à suivre », phrase « vos choix … déjà cochés » affichée`,
        a.m.join() === "ingenieur" && a.g.join() === "sfax" && a.s === "2390" && a.info && !a.erreurs.length);
      const b = essaiAlertes(f, "?metier=zzz,%3Cscript%3E&gouv=atlantide&suivi=abc");
      check(`${f} : paramètres inconnus (métier zzz, gouvernorat atlantide, suivi abc) ignorés sans erreur, rien coché, aucune phrase`, !b.m.length && !b.g.length && b.s === "" && !b.info && !b.erreurs.length);
      const c = essaiAlertes(f, "?gouv=tous,sfax&metier=informatique,securite");
      check(`${f} : ?gouv=tous,sfax → seulement « Toute la Tunisie » ; deux métiers cochés`, c.g.join() === "tous" && c.m.join() === "informatique,securite" && !c.erreurs.length);
      const s = essaiAlertes(f, "");
      check(`${f} : sans paramètre → rien de coché, phrase cachée`, !s.m.length && !s.g.length && !s.info && !s.erreurs.length);
    }
    // CE.FORMULAIRES frein 1 (10/12/2026, oui d'Ahmed) : le GROS bouton doré d'une page de gouvernorat / de métier / d'une fiche ouvre
    // alertes/ avec les choix de la page déjà cochés (comme l'encadré) ; vérifié en suivant VRAIMENT le lien (FR + ar/)
    {
      const dore = h => ((h.match(/id="btn-alertes" href="([^"]*)"/) || [])[1] || "").replace(/&amp;/g, "&");
      const ko = [];
      for (const g of [...GOUVS, "national"]) for (const pref of ["", "ar/"]) {
        const href = dore(lire(`${pref}gouvernorat/${g}/index.html`));
        if (href !== (g === "national" ? "../../alertes/" : `../../alertes/?gouv=${g}#inscription`)) ko.push(`${pref}gouvernorat/${g} (${href})`);
      }
      for (const m of readdirSync(join(root, "metier"))) for (const pref of ["", "ar/"]) {
        const href = dore(lire(`${pref}metier/${m}/index.html`));
        if (href !== `../../alertes/?metier=${m}#inscription`) ko.push(`${pref}metier/${m} (${href})`);
      }
      for (const c of D.concours.filter(c => existsSync(join(root, `concours/${c.id}/index.html`))).slice(0, 40)) {
        const href = dore(lire(`concours/${c.id}/index.html`));
        if (!href.startsWith(`../../alertes/?metier=${c.metier}`) || (c.gouvernorat !== "national" && !href.includes(`gouv=${c.gouvernorat}`))) ko.push(`concours/${c.id} (${href})`);
      }
      check("frein 1 : gros bouton doré des pages gouvernorat / métier / fiche -> alertes/ avec le gouvernorat et le métier de la page déjà cochés (FR + ar/)" + (ko.length ? " — " + ko.slice(0, 4).join(", ") : ""), !ko.length);
      for (const [page, attendu] of [["gouvernorat/sfax/index.html", ["", "sfax"]], ["ar/gouvernorat/sfax/index.html", ["", "sfax"]], ["metier/informatique/index.html", ["informatique", ""]]]) {
        const q = dore(lire(page)).replace(/^\.\.\/\.\.\/alertes\//, "");
        const r = essaiAlertes(page.startsWith("ar/") ? "ar/alertes/index.html" : "alertes/index.html", q);
        check(`frein 1 : clic sur le gros bouton de ${page} -> sur alertes/, « ${attendu.filter(Boolean).join()} » déjà coché et la phrase « vos choix … déjà cochés » affichée`,
          r.m.join() === attendu[0] && r.g.join() === attendu[1] && r.info && !r.erreurs.length);
      }
    }
    // clic compté (faux GoatCounter) ; rien (et aucune erreur) sans GoatCounter
    const fiche = D.concours.find(c => existsSync(join(root, `concours/${c.id}/index.html`)) && /id="rappel-btn"/.test(lire(`concours/${c.id}/index.html`)));
    const essaiClic = (f, avecGc, ident) => {
      const dom = new JSDOM(lire(f).replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, ""), { runScripts: "outside-only", url: "https://concours.clicvia.com/" + f.replace(/index\.html$/, ""), pretendToBeVisual: true });
      const w = dom.window, comptes = [], erreurs = []; w.allerVers = () => {};
      w.addEventListener("error", e => erreurs.push(e.message));
      w.eval((lire("assets/page.js") + lire("assets/moteur-commun.js")));
      if (avecGc) w.goatcounter.count = o => comptes.push(o);
      w.document.dispatchEvent(new w.Event("DOMContentLoaded"));
      const a = w.document.getElementById(ident);
      if (a) { a.addEventListener("click", e => e.preventDefault()); a.dispatchEvent(new w.MouseEvent("click", { bubbles: true, cancelable: true })); }
      return { a, comptes, erreurs };
    };
    for (const [f, ident, nom] of [[fiche && `concours/${fiche.id}/index.html`, "encadre-btn", "alertes-fiche"], [fiche && `ar/concours/${fiche.id}/index.html`, "rappel-btn", "rappel-date"],
      ["metier/ouvrier/index.html", "encadre-btn", "alertes-metier"], ["ar/gouvernorat/sousse/index.html", "encadre-btn", "alertes-gouvernorat"]]) {
      if (!f || !existsSync(join(root, f)) || !/encadre-btn/.test(lire(f))) { check(`clic compté : page d'essai ${f} trouvée`, false); continue; }
      const r = essaiClic(f, true, ident);
      check(`clic compté (faux GoatCounter) sur ${f} #${ident} → événement « /alerte-concours-tunisie/clic/${nom} »`,
        r.comptes.length === 1 && r.comptes[0].path === "/alerte-concours-tunisie/clic/" + nom && r.comptes[0].event === true && !!r.comptes[0].title && !r.erreurs.length);
      const s = essaiClic(f, false, ident);
      check(`sans GoatCounter (bloqué) sur ${f} : aucun compte, aucune erreur`, !s.comptes.length && !s.erreurs.length && !!s.a);
    }
    // « Me rappeler la date limite » caché selon la date du VISITEUR (page vue plus tard que sa construction)
    const date = n => { const x = new Date(Date.now() + n * 864e5); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}-${String(x.getDate()).padStart(2, "0")}`; };
    const vu = n => { const dom = new JSDOM(`<!doctype html><html lang="fr" data-langue-fixe="fr"><body><p class="encadre-rappel" data-rappel-limite="${date(n)}"><a href="#">x</a></p></body></html>`, { runScripts: "outside-only", url: "https://concours.clicvia.com/concours/1/", pretendToBeVisual: true });
      dom.window.allerVers = () => {}; dom.window.eval((lire("assets/page.js") + lire("assets/moteur-commun.js"))); dom.window.document.dispatchEvent(new dom.window.Event("DOMContentLoaded"));
      return !dom.window.document.querySelector(".encadre-rappel").hidden; };
    check("« Me rappeler la date limite » : caché chez le visiteur quand la date limite est à 3 jours ou moins, visible à 10 jours", !vu(2) && !vu(3) && vu(10));
  }
  // pas de gratuité (décision d'Ahmed du 25/11/2026) : aucun encadré ne promet un essai, un canal ou une formule gratuite
  const textes = [...D.concours.map(c => `concours/${c.id}/index.html`), "metier/ouvrier/index.html", "gouvernorat/sousse/index.html"].filter(f => existsSync(join(root, f))).map(f => enc(lire(f))).join(" ");
  check("encadrés : aucune gratuité promise (ni essai, ni canal, ni formule gratuite)", textes.length > 1000 && !/gratuit|offert|essai|مجان/i.test(textes));
}
// ---- 28/11/2026 (audit en ligne, règle commune § 71.2) : CHAQUE lien vers alertes/ (page payante) est compté dans GoatCounter
//      (data-clic = endroit) : toutes les pages fabriquées (anciennes fiches comprises, FR + ar/), sauf alertes/ elle-même ; en-tête et pied de page.js.
{ const htmls = []; (function parcourir(d, rel) { for (const n of readdirSync(d)) { if (["node_modules", ".git", "tools"].includes(n)) continue;
    const c = join(d, n), r = rel + n; if (statSync(c).isDirectory()) { if (r === "alertes" || r === "ar/alertes") continue; parcourir(c, r + "/"); } else if (n.endsWith(".html")) htmls.push(r); } })(root, "");
  const sansClic = [], RE_LIEN = /<a\b[^>]*\bhref=["']((?:\.\.\/)*(?:ar\/)?alertes\/(?:[?#][^"']*)?)["'][^>]*>/g;
  let nLiens = 0;
  for (const f of htmls) for (const m of lire(f).matchAll(RE_LIEN)) { nLiens++; if (!/\bdata-clic=["'][a-z-]+["']/.test(m[0])) sansClic.push(f + " : " + m[0].slice(0, 90)); }
  check(`chaque lien vers alertes/ porte data-clic (${nLiens} liens dans ${htmls.length} pages, anciennes fiches comprises, FR + ar/)` + (sansClic.length ? " — " + sansClic.slice(0, 3).join(" | ") : ""), nLiens > 100 && !sansClic.length);
  const pj = (lire("assets/page.js") + lire("assets/moteur-commun.js")), lienJs = [...pj.matchAll(/<a\b[^>]*href="\$\{site\}alertes\/"[^>]*>/g)].map(m => m[0]);
  check("assets/page.js : bouton « Alertes » du haut et lien du pied de page comptés (alertes-barre, alertes-pied)",
    lienJs.length === 2 && lienJs.every(x => /data-clic="[a-z-]+"/.test(x)) && /data-clic="alertes-barre"/.test(pj) && /data-clic="alertes-pied"/.test(pj));
  const bouton = f => (lire(f).match(/id="btn-alertes"[^>]*data-clic="([a-z-]+)"/) || [])[1];
  const ATTENDU = [["index.html", "alertes-accueil"], ["ar/index.html", "alertes-accueil"], ["actualites/index.html", "alertes-actualites"], ["ministeres/index.html", "alertes-ministeres"],
    ["guide-inscription/index.html", "alertes-guide"], ["ar/guide-inscription/index.html", "alertes-guide"], ["rapports/index.html", "alertes-rapport"], ["metier/ouvrier/index.html", "alertes-entete"],
    ["gouvernorat/sousse/index.html", "alertes-entete"]].filter(([f]) => existsSync(join(root, f)));
  const malNommes = ATTENDU.filter(([f, n]) => bouton(f) !== n).map(([f, n]) => `${f} (${bouton(f)} au lieu de ${n})`);
  check("gros bouton doré : l'endroit du clic est celui de la page (accueil, actualités, ministères, guide, rapports ; alertes-entete sur métiers et gouvernorats)" + (malNommes.length ? " — " + malNommes.join(", ") : ""), ATTENDU.length >= 8 && !malNommes.length);
  check("a-propos/ : « Voir les alertes » compté (alertes-a-propos)", /href="\.\.\/alertes\/" data-clic="alertes-a-propos"/.test(lire("a-propos/index.html")) && /data-clic="alertes-a-propos"/.test(lire("ar/a-propos/index.html")));
  if (JSDOM) {
    const essai = (f, avecGc, sel) => {
      const dom = new JSDOM(lire(f).replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, ""), { runScripts: "outside-only", url: "https://concours.clicvia.com/" + f.replace(/index\.html$/, ""), pretendToBeVisual: true });
      const w = dom.window, comptes = [], erreurs = []; w.allerVers = () => {};
      w.addEventListener("error", e => erreurs.push(e.message));
      w.eval((lire("assets/page.js") + lire("assets/moteur-commun.js")));
      if (avecGc) w.goatcounter.count = o => comptes.push(o);
      w.document.dispatchEvent(new w.Event("DOMContentLoaded"));
      const a = w.document.querySelector(sel);
      if (a) { a.addEventListener("click", e => e.preventDefault()); a.dispatchEvent(new w.MouseEvent("click", { bubbles: true, cancelable: true })); }
      return { a, comptes, erreurs };
    };
    for (const [f, sel, nom] of [["index.html", "#btn-alertes", "alertes-accueil"], ["ar/actualites/index.html", "#btn-alertes", "alertes-actualites"],
      ["rapports/index.html", "#btn-alertes", "alertes-rapport"], ["a-propos/index.html", 'a[data-clic="alertes-a-propos"]', "alertes-a-propos"],
      ["guide-inscription/index.html", "#entete a.entete-pro", "alertes-barre"], ["ministeres/index.html", '#pied a[href$="alertes/"]', "alertes-pied"]]) {
      if (!existsSync(join(root, f))) { check(`clic compté : page d'essai ${f} trouvée`, false); continue; }
      const r = essai(f, true, sel);
      check(`clic compté (faux GoatCounter) sur ${f} ${sel} → « /alerte-concours-tunisie/clic/${nom} »`,
        !!r.a && r.comptes.length === 1 && r.comptes[0].path === "/alerte-concours-tunisie/clic/" + nom && r.comptes[0].event === true && !!r.comptes[0].title && !/^Clic alertes/.test(r.comptes[0].title) && !r.erreurs.length);
      const s = essai(f, false, sel);
      check(`sans GoatCounter sur ${f} ${sel} : aucun compte, aucune erreur, le lien reste`, !!s.a && !s.comptes.length && !s.erreurs.length);
    }
  }
}
// 25/10/2026 (RÈGLE d'Ahmed : « la page Comment fonctionne le site doit être mise à jour chaque fois qu'on modifie le site », règle commune § 44) :
// chaque fonction visible du site (repère dans les pages ou le code) doit être expliquée dans a-propos/ ; nouvelle fonction = une ligne ici + la page
{ const ap = lire("a-propos/index.html"), acc2 = lire("index.html"), js = lire("assets/app.js") + (lire("assets/page.js") + lire("assets/moteur-commun.js"));
  const FONCTIONS = [
    ["liste courte (5 concours, une actualité ; 30/12/2026)", /id="par-choix"/.test(acc2) && /data-court="1"/.test(acc2), /Liste courte<\/b>/],
    ["e-mail de confirmation automatique (A.17, 25/11/2026)", EMAIL_AUTO_OK, /E-mail de confirmation/],
    ["résumé du jour (ouverts, nouveaux, bientôt)", /id="r-nouveaux"/.test(acc2), /Résumé du jour/],
    ["carte de la Tunisie", /class="carte-tn"/.test(acc2), /Carte de la Tunisie/],
    ["inscriptions qui se terminent bientôt", /id="bientot"/.test(acc2), /Inscriptions qui se terminent bientôt/],
    ["recherche (aussi « au son »)", /id="f-q"/.test(acc2) && existsSync(join(root, "assets/son.js")), /Rechercher<\/b>[^<]*écritures proches/],
    ["filtre « Mon diplôme » (niveau d'études, 08/12/2026)", /id="f-niveau"/.test(acc2), /Mon diplôme<\/b>/],
    ["filtres métier / gouvernorat et tri", /id="f-metier"/.test(acc2) && /id="f-gouv"/.test(acc2) && /id="f-tri"/.test(acc2), /Filtres<\/b> par métier et par gouvernorat/],
    ["étiquette « Nouveau »", /\.nouveau/.test(js), /« Nouveau »/],
    ["une page par concours", existsSync(join(root, "concours")), /Une page par concours/],
    ["une page par gouvernorat (nationaux inclus)", existsSync(join(root, "gouvernorat/national/index.html")), /Une page par gouvernorat[\s\S]*nationaux/],
    ["une page par métier", existsSync(join(root, "metier")), /Une page par métier/],
    ["actualités du portail", existsSync(join(root, "actualites/index.html")), /Actualités<\/b>/],
    ["sites des ministères", existsSync(join(root, "ministeres/index.html")), /Sites des ministères/],
    ["guide d'inscription", existsSync(join(root, "guide-inscription/index.html")), /Guide d'inscription|Guide d&#x27;inscription|Guide d’inscription/],
    ["rapports du mois", existsSync(join(root, "rapports/index.html")), /Rapports du mois/],
    ["encadré « Ne ratez plus un concours » vers les alertes (fiches, métiers, gouvernorats)", /id="encadre-alertes"/.test(lire("metier/ouvrier/index.html") + lire("gouvernorat/sousse/index.html")), /« Ne ratez plus un concours »<\/b>[\s\S]*déjà cochés/],
    ["bouton « Me rappeler la date limite » (suivi + rappel 3 jours avant, avec les alertes)", /data-rappel-limite/.test((lire("assets/page.js") + lire("assets/moteur-commun.js"))), /« Me rappeler la date limite »<\/b>[\s\S]*concours à suivre[\s\S]*3.jours avant la date limite/],
    ["clics vers les alertes comptés (GoatCounter, sans savoir qui)", /clic\//.test((lire("assets/page.js") + lire("assets/moteur-commun.js"))), /clics sur les boutons qui mènent aux alertes/],
    ["tous les liens vers les alertes comptés, avec leur endroit (28/11/2026, § 71.2)", /data-clic="alertes-pied"/.test((lire("assets/page.js") + lire("assets/moteur-commun.js"))), /tous les liens vers la page Alertes[\s\S]*gros bouton doré[\s\S]*pied de page[\s\S]*avec l'endroit du clic/],
    ["alertes Telegram payantes (Alertes + Suivi)", existsSync(join(root, "alertes/index.html")), /Payant : Alertes \+ Suivi sur Telegram/],
    ["exemple des alertes du jour (3 derniers concours, freins b, 10/12/2026)", /id="exemples"/.test(lire("alertes/index.html")), /Exemple des alertes<\/b>[\s\S]*3.derniers concours publiés[\s\S]*pas un service gratuit/],
    ["paiement avec le code personnel, sans renouvellement automatique", /abo-code/.test(lire("alertes/index.html") + PASS_JS), /code personnel[\s\S]*Pas de renouvellement automatique/],
    ["commande en attente gardée par le téléphone (code, paiement, WhatsApp, Telegram)", /pass-commande/.test(PASS_JS) && /id="abo-attente"/.test(lire("alertes/index.html")), /Commande en attente<\/b>[\s\S]*numéro de commande[\s\S]*60.jours[\s\S]*Nouvelle commande/],
    ["bouton Partager", /class="partager"/.test(js), /Partager<\/b>/],
    ["français / arabe", /class="langue"/.test(js), /ع \/ Fr/],
    ["votre avis", /id="avis-form"/.test(acc2), /Votre avis<\/b>/],
    ["installation sur le téléphone (service worker)", existsSync(join(root, "sw.js")) && /serviceWorker/.test(js), /Installer le site/],
    ["sources officielles (portail + Finances)", true, /concours\.gov\.tn[\s\S]*concours\.finances\.gov\.tn/],
    ["vos données (GoatCounter, Formspree)", true, /GoatCounter[\s\S]*Formspree/],
    ["mises à jour automatiques", true, /Mises à jour automatiques/],
    ["site indépendant", true, /indépendant et non officiel/]];
  const manque = FONCTIONS.filter(([, sur, re]) => sur && !re.test(ap)).map(([n]) => n);
  check(`page « Comment fonctionne le site ? » à jour : chaque fonction du site y est expliquée (${FONCTIONS.length} fonctions)` + (manque.length ? " — manque : " + manque.join(", ") : ""),
    manque.length === 0);
  check("page « Comment fonctionne le site ? » : titre h1, lien dans le pied de page (page.js) et sur l'accueil",
    /<h1><span data-l="fr">Comment fonctionne le site \?<\/span><\/h1>/.test(ap) && /<h1><span data-l="ar">كيف يعمل الموقع؟<\/span><\/h1>/.test(lire("ar/a-propos/index.html"))
    && /a-propos\/">\$\{T\("Comment fonctionne le site \?"/.test((lire("assets/page.js") + lire("assets/moteur-commun.js"))) && /<a href="a-propos\/">[^<]*Comment fonctionne le site/.test(acc2.replace(/<span data-l="fr">/g, "")));
  check("sitemap : a-propos/ présent", lire("sitemap.xml").includes("https://concours.clicvia.com/a-propos/")); }

// ---- Vidéo de présentation (25/10/2026) : pas de page video/ = aucun lien vers video/ et le bouton « Partager » ne vise jamais
//      une page absente (il partage la page en cours). Le jour où video/index.html existe, « "video": false » doit disparaître de page.js.
{ const aVideo = existsSync(join(root, "video", "index.html")), pj = (lire("assets/page.js") + lire("assets/moteur-commun.js"));
  check("vidéo : réglage de page.js cohérent avec la présence de video/index.html (\"video\": false si et seulement si la page manque)",
    aVideo === !/"video": false/.test(pj));
  if (!aVideo) {
    const htmls = [], tous = d => { for (const n of readdirSync(join(root, d))) { if (["node_modules", ".git"].includes(n)) continue;
      const f = d ? d + "/" + n : n; if (statSync(join(root, f)).isDirectory()) tous(f); else if (n.endsWith(".html") && !f.startsWith("tools/")) htmls.push(f); } };
    tous("");
    const fautifs = htmls.filter(f => /href="[^"]*video\/[^"]*"/.test(lire(f)));
    check("vidéo : aucune page ne contient de lien vers video/ (la page n'existe pas)" + (fautifs.length ? " — " + fautifs.slice(0, 3).join(", ") : ""), fautifs.length === 0);
    if (JSDOM) for (const [f, chemin] of [["index.html", "/"], ["a-propos/index.html", "/a-propos/"]]) {
      const dom = new JSDOM(lire(f).replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, ""), { runScripts: "outside-only", url: "https://concours.clicvia.com" + chemin, pretendToBeVisual: true });
      const w = dom.window, journal = {}; w.localStorage.setItem("langue", "fr");
      Object.defineProperty(w.navigator, "share", { value: o => { journal.share = o; return Promise.resolve(); }, configurable: true });
      w.open = u => { journal.open = u; };
      w.eval(pj); w.document.dispatchEvent(new w.Event("DOMContentLoaded"));
      await new Promise(r => setTimeout(r, 30));
      const liens = [...w.document.querySelectorAll("a[href]")].filter(a => /video\//.test(a.getAttribute("href")));
      check(`navigateur : ${chemin} sans lien « Vidéo de présentation » ni lien vers video/`, liens.length === 0 && !w.document.getElementById("lien-video"));
      const b = w.document.querySelector(".partager"); if (b) b.click();
      await new Promise(r => setTimeout(r, 30));
      check(`navigateur : ${chemin} bouton « Partager » → partage la page en cours (https://concours.clicvia.com${chemin}), jamais video/`,
        !!b && journal.share && journal.share.url === "https://concours.clicvia.com" + chemin && !/video/.test(journal.share.url + " " + journal.share.text) && !journal.open);
    }
  } }
// ---- 17/11/2026 (liste des « 20 points » d'Ahmed, règles communes § 55 et § 58) : page 404 commune + liens Confidentialité / Conditions
{ const h404 = existsSync(join(root, "404.html")) ? lire("404.html") : "", j404 = existsSync(join(root, "404.js")) ? lire("404.js") : "";
  check("page 404 commune à la racine publiée (404.html qui charge /404.js « Recherche de la page »)",
    /<title>Page introuvable — [^<]+<\/title>/.test(h404) && h404.includes('<script src="/404.js"></script>') && j404.includes("Recherche de la page"));
  const FR = ['href="https://clicvia.com/confidentialite/"', ">Confidentialité</a>", 'href="https://clicvia.com/conditions/"', ">Conditions d'utilisation</a>"];
  const AR = ['href="https://clicvia.com/ar/confidentialite/"', ">الخصوصية</a>", 'href="https://clicvia.com/ar/conditions/"', ">شروط الاستعمال</a>"];
  const pied = h => (h.match(/<footer[\s\S]*?<\/footer>/) || [""])[0];
  // pied écrit dans la page (pages refaites chaque jour, français et arabe)
  const sansStatique = pages.filter(p => !FR.every(x => pied(lire(p)).includes(x)) || (existsSync(join(root, "ar", p)) && !AR.every(x => pied(lire("ar/" + p)).includes(x))));
  check("liens « Confidentialité » / « Conditions d'utilisation » écrits dans le pied de chaque page refaite (FR + ar/)" + (sansStatique.length ? " — " + sansStatique.slice(0, 3).join(", ") : ""), !sansStatique.length);
  // pied fabriqué par assets/page.js (toutes les sortes de pages, anciennes pages de concours comprises)
  if (JSDOM) {
    const pj = (lire("assets/page.js") + lire("assets/moteur-commun.js")), dernierConcours = readdirSync(join(root, "concours")).filter(n => existsSync(join(root, "concours", n, "index.html")))[0];
    const sortes = ["index.html", "gouvernorat/tunis/index.html", "metier/" + readdirSync(join(root, "metier"))[0] + "/index.html", `concours/${dernierConcours}/index.html`,
      "actualites/index.html", "ministeres/index.html", "guide-inscription/index.html", "alertes/index.html", "a-propos/index.html", "rapports/index.html"];
    const ko = [];
    for (const p of sortes) for (const [pref, att] of [["", FR], ["ar/", AR]]) {
      if (!existsSync(join(root, pref + p))) continue;
      const dom = new JSDOM(lire(pref + p).replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, ""), { runScripts: "outside-only", url: "https://concours.clicvia.com/" + pref + p.replace(/index\.html$/, ""), pretendToBeVisual: true });
      const w = dom.window; w.allerVers = () => {}; w.eval(pj); w.document.dispatchEvent(new w.Event("DOMContentLoaded"));
      await new Promise(r => setTimeout(r, 20));
      const nav = w.document.querySelector("#pied nav"); if (!nav || !att.every(x => nav.outerHTML.includes(x))) ko.push(pref + p);
    }
    check(`liens « Confidentialité » / « Conditions d'utilisation » dans le pied fabriqué par page.js, chaque sorte de page (FR + ar/)` + (ko.length ? " — " + ko.slice(0, 3).join(", ") : ""), !ko.length);
  }
}

// ---- 25/11/2026 (plan Google B.1 + B.2) : plan du site HONNÊTE.
//      B.2 : <lastmod> = dernier VRAI changement de la page (robot/lastmod.py, mémoire donnees/lastmod.json), jamais « aujourd'hui » partout ;
//      B.1 : fiche de concours périmée (inscriptions closes ET concours fini depuis plus de 60 jours) = en ligne, mais noindex et hors du plan.
{
  const U = "https://concours.clicvia.com/";
  const urls = [...sm.matchAll(/<url><loc>([^<]+)<\/loc>(?:<lastmod>([^<]+)<\/lastmod>)?/g)];
  const jour = new Date().toISOString().slice(0, 10), datesSm = urls.map(m => m[2]);
  check(`plan du site : chaque adresse a sa date (${urls.length} adresses)`, urls.length > 10 && datesSm.every(d => /^\d{4}-\d{2}-\d{2}$/.test(d)));
  // LANGUES.LIENS (10/12/2026) : ce jour-là TOUTES les pages ont vraiment changé (lien vers l'autre langue, content-language) : une seule
  // date permise seulement si c'est un jour de changement général connu (le lendemain, les pages inchangées gardent cette date)
  const CHANGEMENT_GENERAL = ["2026-12-10", "2026-12-17", "2026-12-22"];   // 17/12 : clicvia-ds (§ 91) ; 22/12 : place de theme.js (§ 100) refaite par le robot sur toutes les pages
  check("plan du site : les dates ne sont pas toutes celles du jour, ni toutes identiques (date du dernier vrai changement)",
    (!datesSm.every(d => d === jour) && new Set(datesSm).size > 1) || (new Set(datesSm).size === 1 && CHANGEMENT_GENERAL.includes(datesSm[0])));
  const LMJ = existsSync(join(root, "donnees/lastmod.json")) ? JSON.parse(lire("donnees/lastmod.json")) : {};
  const fichierDe = u => u.replace(U, "") + "index.html";
  const faux = urls.filter(m => !/\/rapports\/(\d{4}-\d{2}\/)?$/.test(m[1]) && (!LMJ[fichierDe(m[1])] || LMJ[fichierDe(m[1])].date !== m[2])).map(m => m[1]);
  check("plan du site : la date de chaque page = celle de donnees/lastmod.json (rapports du mois : date de leurs chiffres)" + (faux.length ? " — " + faux.slice(0, 3).join(", ") : ""), !faux.length);
  const cs = lire("robot/construire_site.py");
  check("robot/construire_site.py : dates fabriquées par robot/lastmod.py (pas « maj or jour » pour tout)", /import lastmod as LM/.test(cs) && !/lastmod>\{rap_dates\.get\(c\) or maj or jour\}/.test(cs));
  const noidx = f => /<meta name="robots" content="[^"]*noindex/.test(lire(f));
  const avecNoindex = urls.filter(m => existsSync(join(root, fichierDe(m[1]))) && noidx(fichierDe(m[1]))).map(m => m[1]);
  check("plan du site : aucune page en noindex" + (avecNoindex.length ? " — " + avecNoindex.slice(0, 3).join(", ") : ""), !avecNoindex.length);
  const jamais = ["index.html", "a-propos/index.html", "guide-inscription/index.html", "actualites/index.html", "rapports/index.html", "alertes/index.html",
    ...GOUVS.map(g => `gouvernorat/${g}/index.html`), "gouvernorat/national/index.html"].flatMap(f => [f, "ar/" + f]).filter(f => !existsSync(join(root, f)) || noidx(f));
  check("accueil, gouvernorats, guide, actualités, alertes, a-propos, rapports : jamais en noindex" + (jamais.length ? " — " + jamais.slice(0, 3).join(", ") : ""), !jamais.length);
  // règle recalculée ici (zone de 2 jours autour de la limite ignorée : le robot construit avec la date du relevé)
  const ref = D.lu_le || jour, recul = n => new Date(Date.parse(ref) - n * 864e5).toISOString().slice(0, 10);
  const iso = s => { const m = (s || "").match(/(\d{2})\/(\d{2})\/(\d{4})/); return m ? `${m[3]}-${m[2]}-${m[1]}` : ""; };
  const ligne = (h, lab) => { const i = h.indexOf(lab); return i < 0 ? null : iso(h.slice(i, i + 400).split("</tr>")[0]); };
  const malRangees = [];
  for (const pref of ["", "ar/"]) for (const n of readdirSync(join(root, pref + "concours"))) {
    const f = `${pref}concours/${n}/index.html`; if (!existsSync(join(root, f))) continue;
    const h = lire(f), lim = ligne(h, pref ? "آخر أجل للترشح" : "Clôture des candidatures") ?? ligne(h, "Clôture des candidatures"), fin = ligne(h, pref ? "ختم المناظرة" : "Clôture du concours") ?? ligne(h, "Clôture du concours");
    if (lim === null) continue;
    const sur = !!lim && lim < recul(61) && (!fin || fin < recul(61)), pasSur = !lim || lim >= recul(59) || (fin && fin >= recul(59));
    if (sur || noidx(f)) malRangees.push(f);
  }
  check(`fiches de concours (§ 72, 27/11/2026) : aucune fiche terminée depuis plus de 60 jours en ligne, aucune fiche en noindex (${readdirSync(join(root, "concours")).length} fiches)`
    + (malRangees.length ? " — " + malRangees.slice(0, 3).join(", ") : ""), !malRangees.length);
  // § 73 (28/11/2026, Ahmed : « une page = une seule langue, y compris les textes CACHÉS ») : sur TOUTES les pages construites (anciennes
  // fiches comprises, FR + ar/) : <title> de la page et des dessins SVG, alt, aria-label, title, placeholder, meta description / og.
  // Page française : aucune lettre arabe (sauf élément lang="ar", bouton de langue, et nom écrit en arabe par la source dans le <title> /
  // la description de la page qui est AFFICHÉ dans la page : grade, organisme d'une fiche) ; page arabe : aucune phrase française ;
  // aucun data-ar-… laissé (robot/langues.py attributs_langue()).
  { const ARABE = /[؀-ۿ]/, PETITS = /^(le|la|les|des|du|de|une|un|pour|avec|sur|dans|ou|et|au|aux|vos|votre|voir|par|est|en)$/i;
    const phraseFr = v => { const t = v.replace(/&[a-z#0-9]+;/gi, " "); if (ARABE.test(t)) return false;
      const m = t.match(/[A-Za-zÀ-ÿ’']{2,}/g) || []; return m.length >= 3 && m.some(w => PETITS.test(w)) && /[a-zàâçéèêëîïôûù]{3}/.test(t); };
    const tout = [], marcher = d => { for (const f of readdirSync(join(root, d), { withFileTypes: true })) {
      if (f.isDirectory()) { if (!/^(node_modules|\.git|assets|donnees|tools|robot|journaux)$/.test(f.name)) marcher(d + f.name + "/"); }
      else if (f.name === "index.html") tout.push(d + f.name); } };
    marcher("");
    const pb = [];
    for (const p of tout) { const h = lire(p); if (/http-equiv="refresh"/.test(h)) continue;
      const ar = /<html lang="ar"/.test(h), sans = h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, "");
      const tete = (sans.match(/<head\b[\s\S]*?<\/head>/) || [""])[0];
      const visible = (sans.match(/<body\b[\s\S]*$/) || [""])[0].replace(/<title\b[\s\S]*?<\/title>/g, " ").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
      const caches = [];
      for (const m of sans.matchAll(/<title\b([^>]*)>([^<]*)<\/title>/g)) if (!/\blang="/.test(m[1])) caches.push([tete.includes(m[0]) ? "titre" : "titre SVG", m[2]]);
      for (const m of sans.matchAll(/<[a-zA-Z][^<>]*>/g)) { const b = m[0];
        if (/\sdata-ar-[a-z-]+=/.test(b)) pb.push(`${p} : data-ar-… laissé`);
        if (/\slang="/.test(b) && !/^<html\b/i.test(b)) continue;
        if (/class="[^"]*\b(?:langue|langue-btn)\b|\shreflang=|data-autre-langue/.test(b)) continue;
        for (const a of b.matchAll(/\s(alt|aria-label|title|placeholder)="([^"]*)"/g)) caches.push([a[1], a[2]]);
        if (/^<meta\b/.test(b) && /(?:name|property)="(?:description|og:title|og:description|og:image:alt|twitter:title|twitter:description)"/.test(b)) {
          const c = b.match(/\scontent="([^"]*)"/); if (c) caches.push(["meta", c[1]]); } }
      for (const [k, v0] of caches) { const v = v0.replace(/“[^”]*”|«[^»]*»/g, " ");
        if (ar ? !phraseFr(v) : !ARABE.test(v)) continue;
        if (!ar && (k === "titre" || k === "meta") && (v.match(/[؀-ۿ][؀-ۿ\s]*[؀-ۿ]/g) || []).every(x => visible.includes(x.trim()))) continue;
        pb.push(`${p} : ${k} « ${v0.slice(0, 50)} »`); break; } }
    check(`une seule langue aussi dans les textes CACHÉS, sur les ${tout.length} pages construites (§ 73)` + (pb.length ? ` — ${pb.length} : ` + pb.slice(0, 5).join(" ; ") : ""), pb.length === 0); }
  // § 72 : aucun lien de nos pages vers une fiche de concours qui n'existe pas (actualités, accueil, organismes)
  const mortes = [];
  const toutes = [...pages, ...["", "ar/"].flatMap(pr => readdirSync(join(root, pr + "concours")).map(n => `${pr}concours/${n}/index.html`).filter(f => existsSync(join(root, f))))];
  for (const p of new Set(toutes)) { const h = lire(p), dir = p.replace(/[^/]*$/, "");
    for (const m of h.matchAll(/href="((?:\.\.\/)*)concours\/(\d+)\/"/g)) {
      const cible = join(root, dir, m[1], `concours/${m[2]}/index.html`);
      if (!existsSync(cible)) { mortes.push(p + " -> concours/" + m[2]); break; } } }
  check("aucun lien vers une fiche de concours retirée, dans toutes les pages et toutes les fiches, même anciennes (§ 72)" + (mortes.length ? " — " + mortes.slice(0, 3).join(", ") : ""), !mortes.length);
  // données inventées : une page inchangée garde sa date (même si sa date de relevé, son ?v= et son compte à rebours changent), une page changée prend la date du jour
  const { execFileSync } = await import("node:child_process");
  const { mkdtempSync, writeFileSync, mkdirSync, rmSync } = await import("node:fs");
  const { tmpdir } = await import("node:os");
  const tmp = mkdtempSync(join(tmpdir(), "lastmod-"));
  try {
    mkdirSync(join(tmp, "a"), { recursive: true }); mkdirSync(join(tmp, "b"), { recursive: true });
    writeFileSync(join(tmp, "a/index.html"), '<p>Mis à jour le 01/11/2026</p><small class="reste">encore 5 jours</small><link href="s.css?v=1">');
    writeFileSync(join(tmp, "b/index.html"), "<p>Concours 12 : 3 postes</p>");
    const py = jr => JSON.parse(execFileSync(process.platform === "win32" ? "python" : "python3", ["-c",
      `import sys,json,re;sys.path.insert(0,${JSON.stringify(join(root, "robot"))});import lastmod;print(json.dumps(lastmod.dates(${JSON.stringify(tmp)},["a/index.html","b/index.html"],"${jr}","m.json",[re.compile(r'<small class="reste">.*?</small>')])))`], { encoding: "utf-8" }));
    const j1 = py("2026-11-01");
    writeFileSync(join(tmp, "a/index.html"), '<p>Mis à jour le 02/11/2026</p><small class="reste">encore 4 jours</small><link href="s.css?v=2">');
    writeFileSync(join(tmp, "b/index.html"), "<p>Concours 12 : 4 postes</p>");
    const j2 = py("2026-11-02");
    check("robot/lastmod.py (données inventées) : page dont seuls la date, le ?v= et le compte à rebours changent = date gardée ; contenu changé = date du jour",
      j1["a/index.html"] === "2026-11-01" && j2["a/index.html"] === "2026-11-01" && j2["b/index.html"] === "2026-11-02");
  } catch (e) { check("robot/lastmod.py (données inventées) : " + e.message, false); }
  finally { rmSync(tmp, { recursive: true, force: true }); }
}
// DESIGN.1 (§ 77, 05/12/2026) : cibles à toucher de 44 px (pied, liens des actualités), noms de la grille jamais coupés par « … »
{ const st = lire("assets/style.css");
  check("DESIGN.1 : liens du pied de page à 44 px à toucher", /footer nav a\{min-height:44px/.test(st));
  check("DESIGN.1 : « Lire l'avis sur le portail officiel » à 44 px à toucher", /\.actu-lien\{min-height:44px/.test(st));
  check("DESIGN.1 : nom de la grille des gouvernorats / métiers sur 2 lignes, jamais coupé par « … »", /\.grille a > span:not\(\.n\):not\(\.ic-p\)\{white-space:normal;text-overflow:clip[^}]*-webkit-line-clamp:2/.test(st));
}
// ---- CE.FORMULAIRES (10/12/2026, oui d'Ahmed) : étapes du formulaire d'alertes comptées dans GoatCounter (test qui BLOQUE l'envoi) :
// « formulaire-alertes-commence@SITE » une seule fois au 1er champ touché, « envoi-alertes-<formule>@SITE » à l'inscription envoyée,
// rien pour un robot (champ piège). Mesure du bilan hebdo du cercle : envois / clics vers les alertes.
{
  const PAGE = "alertes/index.html", SITE = "concours", URL_PAGE = "https://concours.clicvia.com/alertes/";
  const ph = lire(PAGE), pr = lire("assets/pass-reglages.js");
  check(`CE.FORMULAIRES : le module commun compte « formulaire-alertes-commence@${SITE} » et « envoi-alertes-<formule>@${SITE} »`,
    // § 87 (14/12/2026) : compteur remonté dans le module commun (mêmes noms), retiré du réglage du site
    lire("assets/pass-commun.js").includes('compter("formulaire-" + SORTE + "-commence"') && lire("assets/pass-commun.js").includes('compter("envoi-" + SORTE + "-"')
    && !/ceCompter|ceEnvoi/.test(pr) && pr.includes('site: "concours"') && pr.includes('type: "alertes"'));
  check("CE.FORMULAIRES : la page d'alertes charge pass-reglages.js ET le compteur GoatCounter",
    /assets\/pass-reglages\.js\?v=/.test(ph) && /data-goatcounter="https:\/\/prix-eaux-tunisie\.goatcounter\.com\/count"/.test(ph));
  let J = null; try { ({ JSDOM: J } = await import("jsdom")); } catch (e) {}
  if (J) {
    const essai = async robot => {
      const dom = new J(ph.replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, ""), { runScripts: "outside-only", url: URL_PAGE, pretendToBeVisual: true });
      const w = dom.window, d = w.document, comptes = [];
      w.goatcounter = { count: o => comptes.push(o) };
      w.fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      w.eval(lire("assets/pass-commun.js")); w.eval(pr);
      d.dispatchEvent(new w.Event("DOMContentLoaded"));
      const f = d.getElementById("abo-form");
      const valeurs = { nom: "Test Visiteur", telephone: "+216 24 321 390", email: "test@example.com", entreprise: "Test SARL", etablissement: "Université de Tunis", pays: "Tunisie" };
      for (const [n, v] of Object.entries(valeurs)) { const c = f.querySelector(`[name="${n}"]`); if (c) { c.value = v; c.dispatchEvent(new w.Event("input", { bubbles: true })); } }
      for (const n of ["metiers", "gouvernorats", "specialites"]) { const c = f.querySelector(`input[name="${n}"]:not([value="tous"])`); if (c) c.checked = true; }
      const cond = f.querySelector('[name="conditions"]'); if (cond) cond.checked = true;
      if (robot) f.querySelector('[name="_gotcha"]').value = "robot";
      f.dispatchEvent(new w.Event("submit", { cancelable: true }));
      await new Promise(r => setTimeout(r, 30));
      return comptes.filter(o => o.event).map(o => o.path);
    };
    const vrai = await essai(false), faux = await essai(true);
    check(`CE.FORMULAIRES : visiteur -> 1 « commencé » puis 1 « envoyé » (${vrai.join(" | ") || "rien"})`,
      vrai.length === 2 && vrai[0] === `formulaire-alertes-commence@${SITE}` && new RegExp(`^envoi-alertes-[a-z0-9-]+@${SITE}$`).test(vrai[1]));
    check(`CE.FORMULAIRES : robot (champ piège) -> aucun « envoyé » compté (${faux.join(" | ") || "rien"})`, !faux.some(p => p.startsWith("envoi-")));
  }
}
// CE.FORMULAIRES (10/12/2026, oui d'Ahmed) — frein 6 : UN seul chemin dans l'offre (gros bouton « Je m'inscris », puis seulement un LIEN
// « Déjà inscrit ? Payer avec votre code ») ; frein 2 : métiers et gouvernorats en petites cases (puces) sur plusieurs colonnes, 44 px à toucher.
// La hauteur réelle du formulaire au téléphone est vérifiée dans un vrai Chrome par tools/test_formulaire.mjs.
for (const f of ["alertes/index.html", "ar/alertes/index.html"]) {
  if (!existsSync(join(root, f))) continue;
  const offre = (lire(f).match(/<section class="offre-pro" id="offre">([\s\S]*?)<\/section>/) || [])[1] || "";
  // 20/12/2026 (Ahmed) : « Déjà inscrit ? Payer avec votre code » SORTI de l'offre et de l'inscription : petit lien en haut + bloc replié après l'inscription
  const page = lire(f), iIns = page.indexOf('id="inscription"'), iPaie = page.indexOf('id="paiement"');
  check(`${f} : frein 6 — un seul gros bouton dans l'offre (« Je m'inscris »), « Déjà inscrit ? » hors de l'offre et après l'inscription, petit lien en haut`,
    offre.indexOf('class="btn-pro" href="#inscription"') > 0 && (offre.match(/class="btn-pro"/g) || []).length === 1 && !/id="paiement"/.test(offre)
    && iPaie > iIns && iIns > 0 && /<summary class="lien-paiement"/.test(page) && /class="lien-inscrits"><a href="#paiement-ouvrir">/.test(page)
    && /id="paiement-ouvrir"/.test(page) && !/data-pc="donneesForm"/.test(page));
}
{
  const css = lire("assets/style.css");
  check("frein 2 : cases des métiers / gouvernorats en petites puces sur plusieurs colonnes (74 px gouvernorats, 100 px métiers), 44 px à toucher, puce choisie colorée, plus de ligne pleine largeur",
    /\.abo \.cases\{display:grid;grid-template-columns:repeat\(auto-fill,minmax\(var\(--puce,74px\),1fr\)\)/.test(css) && /#abo-metiers \.cases\{--puce:100px\}/.test(css)
    && /\.abo \.cases \.case\{[^}]*min-height:44px/.test(css) && /\.abo \.cases \.case:has\(input:checked\)\{[^}]*background:var\(--bleu\)/.test(css) && !/minmax\(200px/.test(css));
}
{ // FREINS a b (10/12/2026, oui d'Ahmed) : b) « Exemple : les alertes du jour » = les 3 derniers concours publiés (fiches qui existent), partie
  // repliée, texte seulement, aucun bouton d'achat ni accès gratuit ; a) choix « Recevoir mes alertes par » (e-mail) CACHÉ tant que l'envoi est fermé
  for (const f of ["alertes/index.html", "ar/alertes/index.html"]) {
    const h = lire(f), m = h.match(/<details class="comment-pli exemples-alertes masque-si-paiement" id="exemples">([\s\S]*?)<\/details>/);
    const liens = m ? [...m[1].matchAll(/href="\.\.\/concours\/(\d+)\/"/g)].map(x => x[1]) : [];
    check(`${f} : 3 alertes d'exemple du jour dans l'offre (avant « Je m'inscris »), fiches existantes, repliées, sans image`,
      !!m && liens.length === 3 && liens.every(n => existsSync(join(root, (f.startsWith("ar/") ? "ar/" : "") + "concours/" + n + "/index.html")))
      && h.indexOf('id="exemples"') > h.indexOf('id="offre"') && h.indexOf('id="exemples"') < h.indexOf('href="#inscription"') && !/<img|<svg/.test(m[1]));
    check(`${f} : choix « Recevoir mes alertes par » (Telegram / e-mail / les deux) présent, envoi par e-mail OUVERT le 10/12/2026`, (h.match(/name="canal"/g) || []).length >= 3 && /value="email"/.test(h) && /value="telegram"/.test(h));
  }
  check("exemple des alertes : bulle lisible en clair et en sombre (variables du thème)", /\.msg-alerte\{background:var\(--bleu-tres-clair\)[^}]*color:var\(--texte\)/.test(lire("assets/style.css")));
}
{ // 10/12/2026 (Ahmed : « frais de 2 DT : à retirer ») : aucune phrase « Frais de l'application (environ 2 DT) » ni sa version arabe, nulle part
  const frais = /environ 2\s*DT|frais de l.application|معاليم (?:تطبيق|التطبيق)/i;
  const fautifs = ["alertes/index.html", "ar/alertes/index.html", "alertes/conditions/index.html", "ar/alertes/conditions/index.html", "a-propos/index.html", "ar/a-propos/index.html"].filter(f => frais.test(lire(f)));
  check("frais de l'application (2 DT) retirés partout (offre, conditions, à propos)" + (fautifs.length ? " : " + fautifs.join(", ") : ""), !fautifs.length);
}
// T.concours-docs (16/12/2026) : ligne « Pour votre dossier » sur l'accueil FR et AR, liens dans la langue de la page, clics nommés (§ 90)
{
  const fr = readFileSync(join(root, "index.html"), "utf8"), ar = readFileSync(join(root, "ar/index.html"), "utf8");
  const liens = (h, l) => [...((h.match(new RegExp(`<p class="liens-dossier" data-l="${l}">([\\s\\S]*?)</p>`)) || [])[1] || "").matchAll(/<a href="([^"]+)"[^>]*data-lien="([^"]*)"/g)];
  const lf = liens(fr, "fr"), la = liens(ar, "ar");
  check("T.concours-docs : 4 liens « Pour votre dossier » (FR : documents.clicvia.com/fr/…, AR : documents.clicvia.com/… et outils /ar/), data-lien « concours-… » non vides",
    lf.length === 4 && la.length === 4 && lf.every(m => /^https:\/\/(documents\.clicvia\.com\/fr\/|outils\.clicvia\.com\/(?!ar\/))/.test(m[1]) && /^concours-[a-z0-9-]+$/.test(m[2]))
    && la.every(m => /^https:\/\/(documents\.clicvia\.com\/(?!fr\/)|outils\.clicvia\.com\/ar\/)/.test(m[1]) && /^concours-[a-z0-9-]+$/.test(m[2]))
    && /"\/lien-site\/" \+ nom/.test(readFileSync(join(root, "assets/moteur-commun.js"), "utf8")));
}
// § 73 (16/12/2026, robot liens-sites de projets-ahmed) : un lien vers un AUTRE de nos sites = même langue que la page
// (Documents : arabe à la racine, français sous /fr/ ; les autres : arabe sous /ar/ ; annuaires : accueil, gouvernorats, métiers seulement)
{
  const ICI73 = "concours.clicvia.com";
  const AR_SOUS_AR = new Set(["clicvia.com", "immobilier.clicvia.com", "prix-eau.clicvia.com", "hygiene.clicvia.com", "concours.clicvia.com",
    "appels-offres.clicvia.com", "tendances.clicvia.com", "code.clicvia.com", "outils.clicvia.com", "voiture.clicvia.com", "comptes.clicvia.com", "eau.clicvia.com"]);
  const ANNU = new Set(["pros.clicvia.com", "auto-ecoles.clicvia.com", "avocats.clicvia.com", "comptables.clicvia.com", "mariage.clicvia.com", "entreprises.clicvia.com"]);
  const malLangue = (href, l, ici) => {
    let u; try { u = new URL(href); } catch (e) { return false; }
    if (u.host === ici || u.search) return false;
    const p = u.pathname, a = p.startsWith("/ar/"), f = p.startsWith("/fr/");
    if (u.host === "documents.clicvia.com") return l === "ar" ? f : !f;
    if (AR_SOUS_AR.has(u.host) || (ANNU.has(u.host) && /^\/(?:ar\/)?(?:(?:gouvernorat|metier|chiffres)\/.*)?$/.test(p))) return l === "ar" ? !a : a;
    return false;
  };
  const mal73 = [];
  (function voir(d) {
    for (const n of readdirSync(join(root, d))) {
      if (["node_modules", ".git", "tools", "donnees", "data"].includes(n)) continue;
      const p = d ? d + "/" + n : n;
      if (statSync(join(root, p)).isDirectory()) voir(p);
      else if (n.endsWith(".html")) {
        const h = readFileSync(join(root, p), "utf8"), l = ((h.match(/<html\b[^>]*\blang="([a-z]{2})/) || [])[1] || "fr");
        if (l !== "fr" && l !== "ar") continue;
        for (const m of h.matchAll(/<a\b[^>]*?\shref="(https:\/\/[^"]+)"/g)) if (malLangue(m[1], l, ICI73)) mal73.push(`${p} -> ${m[1]}`);
      }
    }
  })("");
  check(`§ 73 : liens vers nos autres sites dans la langue de la page (${mal73.length} : ${mal73.slice(0, 3).join(" ; ")})`, !mal73.length);
}


// ---- clicvia-ds (§ 91, lot 2 du 17/12/2026) : design system COMMUN de tous les sites Clicvia, chargé AVANT style.css (même ?v=),
// <html class="ds">, police hébergée dans le site (aucun Google Fonts sur AUCUNE page du disque, CSP font-src 'self'), page arabe qui
// précharge Noto Kufi Arabic, couleur d'identité --p du site, neutres / ombre / arrondis = jetons, pied signé Clicvia, langue « Fr | ع »
{ const { readFileSync: rf, existsSync: ex, readdirSync: rd, statSync: st } = await import("fs"), { join: jn } = await import("path");
  const acc = rf(jn(root, "index.html"), "utf8"), arP = jn(root, "ar/index.html"), ar = ex(arP) ? rf(arP, "utf8") : "";
  const css = rf(jn(root, "assets/style.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, ""), pjs = rf(jn(root, "assets/page.js"), "utf8");
  const avecGoogle = [];
  (function parcourir(d) { for (const f of rd(d)) { if (["node_modules", ".git", "donnees", "tools", "robot"].includes(f)) continue; const c = jn(d, f);
    if (st(c).isDirectory()) parcourir(c); else if (f.endsWith(".html") && /fonts\.(googleapis|gstatic)\.com/.test(rf(c, "utf8"))) avecGoogle.push(c.slice(root.length + 1)); } })(root);
  check("clicvia-ds (§ 91) : module chargé juste avant style.css (même ?v=), <html class=\"ds\">, CSP font-src 'self', fichiers du module présents",
    /<link rel="stylesheet" href="[^"]*assets\/clicvia-ds\/clicvia-ds\.css\?v=(\w+)">\n<link rel="stylesheet" href="[^"]*assets\/style\.css\?v=\1">/.test(acc)
    && /<html [^>]*class="ds"/.test(acc) && /font-src 'self';/.test(acc) && !/font-src[^;]*gstatic/.test(acc)
    && ["clicvia-ds.css", "fonts/figtree-latin.woff2", "fonts/figtree-latin-ext.woff2", "fonts/noto-kufi-arabic.woff2"].every(f => ex(jn(root, "assets/clicvia-ds", f))));
  check("clicvia-ds (§ 91) : aucune page du disque ne charge Google Fonts (police hébergée dans le site)" + (avecGoogle.length ? " — " + avecGoogle.slice(0, 4).join(" ; ") : ""), avecGoogle.length === 0);
  check("clicvia-ds (§ 91) : la page française précharge Figtree, la page arabe Noto Kufi Arabic",
    /fonts\/figtree-latin\.woff2" as="font"/.test(acc) && (!ar || (/fonts\/noto-kufi-arabic\.woff2" as="font"/.test(ar) && /<html [^>]*class="ds"/.test(ar))));
  check("clicvia-ds (§ 91) : style.css prend les jetons (police, neutres, ombre, arrondis), plus de police écrite en dur",
    !/"Noto Kufi Arabic"|Figtree,/.test(css) && /--bg:var\(--ds-fond\)/.test(css) && /--ombre:var\(--ds-ombre-1\)/.test(css) && /var\(--ds-r\)/.test(css)
    && /\{min-height:var\(--ds-cible\)\}/.test(css));
  check("clicvia-ds (§ 91) : pied signé Clicvia (.ds-pied / .ds-signature) et sélecteur de langue commun (.ds-langues)",
    /class="ds-signature"/.test(pjs) && /class="ds-langues"/.test(pjs) && /<footer id="pied" class="ds-pied">/.test(acc));
  const mod = jn(root, "..", "..", "outils communs", "design-system", "clicvia-ds.css");
  if (ex(mod)) check("clicvia-ds (§ 91) : copie identique au module de projets-ahmed (sinon : python \"outils communs/design-system/synchroniser.py\")",
    rf(mod).equals(rf(jn(root, "assets/clicvia-ds/clicvia-ds.css")))); }
// § 19 : toute cloche d'alerte BOUGE en continu (Ahmed, 16/10/2026, rappelé le 24/12), immobile seulement avec « réduire les animations »
{
  const css = lire("assets/style.css"), fixes = [];
  const voir = (d) => { for (const e of readdirSync(join(root, d), { withFileTypes: true })) {
    if (e.isDirectory()) { if (!/^(\.git|node_modules|tools|robot|donnees|assets)$/.test(e.name)) voir(join(d, e.name)); }
    else if (e.name === "index.html" && /(?<!<span class="cloche-vibre" aria-hidden="true">)🔔/u.test(lire(join(d, e.name)))) fixes.push(join(d, e.name)); } };
  voir(".");
  check(`cloche d'alerte : elle bouge sur toutes les pages (§ 19) ${fixes.slice(0, 3).join(" ")}`, !fixes.length && /\.cloche-vibre\{[^}]*animation:cloche-secoue[^}]*infinite/.test(css)
    && /prefers-reduced-motion:reduce\)\{\.cloche-vibre\{animation:none/.test(css));
}
// 02/01/2027 : toucher « ع » ou « Cette page en arabe » ramenait au français (le choix n'était pas gardé ; les tests ne regardaient que l'adresse)
if (JSDOM) { const J9 = JSDOM, pj = lire("assets/page.js");
  const essai = (choix, clic) => { const w = new J9('<!doctype html><html lang="fr" data-langue-fixe="fr" data-autre-langue="ar/x/" data-racine="" data-site=""><body data-page="x"><header id="entete"></header><p class="autre-langue"><a href="/ar/x/" hreflang="ar">ع</a></p><footer id="pied"></footer></body></html>',
      { url: "https://essai.test/x/", referrer: "https://essai.test/", runScripts: "outside-only" }).window;
    w.allerVers = () => {}; w.matchMedia = w.matchMedia || (() => ({ matches: false, addEventListener() {}, addListener() {} })); w.localStorage.setItem("langue", choix);
    try { w.eval(pj); w.document.dispatchEvent(new w.Event("DOMContentLoaded")); } catch (e) {}
    if (clic) { const a = w.document.querySelector(clic); if (!a) return "pas de lien"; a.addEventListener("click", e => e.preventDefault()); a.dispatchEvent(new w.MouseEvent("click", { bubbles: true, cancelable: true })); w.document.dispatchEvent(new w.Event("DOMContentLoaded")); }
    const r = w.localStorage.getItem("langue"); w.close(); return r; };
  const r = [essai("fr", ".autre-langue a"), essai("fr", ".langue"), essai("ar", "")];
  check("langue : le choix est gardé quand on touche le lien du bas ou le bouton, et une page que l'on quitte ne l'efface pas (" + r.join(", ") + ")", r.every(x => x === "ar")); }
console.log(`\n${ok}/${ok + ko} vérifications réussies` + (ko ? ` — ${ko} ÉCHEC(S) : ne pas publier.` : " — tout est bon."));
process.exit(ko ? 1 : 0);
