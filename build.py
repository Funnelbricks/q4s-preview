#!/usr/bin/env python3
"""Bouwt alle pagina's van de Q4S-preview uit data/ + gedeelde onderdelen.

Python 3.11 stdlib only, geen dependencies. Run: python build.py

De homepage index.html IS het ontwerpsysteem: de CSS en JS hieronder zijn er
letterlijk uit overgenomen (SHARED_CSS = originele CSS + extra componenten voor
de binnenpagina's) en worden naar assets/site.css + assets/site.js geschreven,
zodat iedere pagina dezelfde kop, nav, zijknoppen, footer en scripts deelt.
"""
from __future__ import annotations

import hashlib
import html
import os
import shutil
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent
# Q4S_OUT=<map>: live-build voor q4s.nl (echte Turnstile-sleutel, wel indexeren).
OUT = Path(os.environ["Q4S_OUT"]) if os.environ.get("Q4S_OUT") else ROOT
LIVE = OUT != ROOT
ROBOTS_META = "" if LIVE else '<meta name="robots" content="noindex,nofollow">\n'
ANALYTICS = '<script defer src="/_vercel/insights/script.js"></script>' if LIVE else ""
PIMG = "pimg/"
TEAM_URL = "https://www.q4s.nl/team/"

# --------------------------------------------------------------------------
# PHOTOS: pagina -> sectie -> bestand in pimg/ (regel 16).
# Alle foto-toewijzingen staan hier, zodat ze te wisselen zijn zonder de markup
# aan te raken. Binnen een pagina komt een foto nooit twee keer voor
# (_check_photos() bewaakt dat); hero.jpg blijft exclusief voor de homepage.
# --------------------------------------------------------------------------
PHOTOS: dict[str, dict] = {
    "home": {  # ongewijzigd t.o.v. de bestaande index.html
        "hero": "../hero.jpg",
        "sectors": ["petrochemie-1", "offshore-2", "wind-2", "staalbouw-4",
                    "scheepsbouw-1", "lassen-4", "haven-2"],
        "vacancies": ["lassen-3", "petrochemie-2", "staalbouw-3", "offshore-3"],
        "case": "offshore-1",
        "band": "staalbouw-2",
    },
    "vacatures": {
        "hero": "haven-1",
        "steps": "petrochemie-1",
        "band": "wind-1",
        "dark": "scheepsbouw-1",
        # hoverfoto per discipline op de typografische rijen
        "disciplines": {
            "QA/QC": "petrochemie-2",
            "Engineering": "lassen-3",
            "NDO / NDT": "offshore-3",
            "Projectmanagement": "staalbouw-3",
            "Werkvoorbereiding": "staalbouw-4",
            "Project Controls": "haven-3",
            "Fitter": "staalbouw-2",
            "Overig": "scheepsbouw-3",
            "": "petrochemie-3",
        },
        "rows": ["wind-3", "lassen-4", "offshore-1"],
    },
    "diensten": {
        "hero": "scheepsbouw-1",
        "services": [("lassen-4", "Lassen en montage op locatie"),
                     ("haven-2", "Werk in de haven van Rotterdam"),
                     ("petrochemie-1", "Petrochemische installatie"),
                     ("offshore-2", "Offshore werkzaamheden"),
                     ("petrochemie-3", "Leidingwerk in een raffinaderij"),
                     ("staalbouw-2", "Zware staalconstructie in aanbouw")],
        "band": "wind-1",
        "sticky": "offshore-1",
        "rows": ["offshore-3", "wind-2", "lassen-3"],
        "dark": "staalbouw-3",
    },
    "ndt": {
        "hero": "offshore-1",
        "dark": "petrochemie-1",
        "band": "lassen-4",
        "sticky": "staalbouw-3",
        "sectors": ["petrochemie-2", "offshore-2", "petrochemie-3", "wind-1",
                    "scheepsbouw-1", "staalbouw-2"],
        "jobs": ["wind-2", "haven-1", "haven-2", "haven-3", "offshore-3",
                 "wind-3"],
    },
    "onze-aanpak": {
        "hero": "wind-2",
        "sticky": "staalbouw-3",
        "candidate": [("lassen-3", "Lasser met volledige PBM"),
                      ("haven-1", "Haventerrein met kranen"),
                      ("offshore-3", "Offshore installatie"),
                      ("staalbouw-2", "Staalconstructie in aanbouw")],
        "band": "haven-2",
        "rows": ["lassen-4", "offshore-2", "wind-3"],
    },
    "over-ons": {
        "hero": "haven-2",
        "sticky": "petrochemie-1",
        "band": "haven-3",
        "values": [("lassen-4", "Laswerk met de hand"),
                   ("staalbouw-4", "Staalconstructie in de werkplaats"),
                   ("wind-1", "Offshore windturbine"),
                   ("scheepsbouw-1", "Scheepswerf")],
        "rows": ["offshore-2", "wind-2", "lassen-3"],
    },
    "cv-uploaden": {
        "hero": "staalbouw-4",
        "sticky": "wind-1",
        "band": "scheepsbouw-1",
        "rows": ["offshore-3", "wind-2", "haven-2"],
    },
    "contact": {
        "hero": "haven-3",
        "details": "petrochemie-2",
        "duo": ["staalbouw-2", "lassen-4"],
        "band": "wind-1",
    },
    # band en dark staan bewust buiten de artikelfoto's, zodat een artikelpagina
    # (hero + 3 verwante artikelen + band) nooit dezelfde foto twee keer toont
    "nieuws": {
        "hero": "petrochemie-1",
        "dark": "petrochemie-2",
        "band": "haven-2",
        "articles": {"11": "haven-1", "10": "petrochemie-3", "9": "lassen-3",
                     "8": "staalbouw-3", "7": "staalbouw-4", "1": "offshore-3",
                     "2": "wind-1", "3": "staalbouw-2", "4": "haven-3", "5": "wind-2",
                     "6": "lassen-4"},
    },
    # detailpagina per discipline: [hero, fotoband, 3x verwante vacature]
    "vacature": {
        "QA/QC": ["petrochemie-2", "petrochemie-1", "wind-1", "wind-2", "wind-3"],
        "Engineering": ["lassen-3", "lassen-4", "haven-1", "haven-2", "haven-3"],
        "NDO / NDT": ["offshore-3", "offshore-1", "staalbouw-4", "staalbouw-2",
                      "staalbouw-3"],
        "Projectmanagement": ["staalbouw-3", "staalbouw-4", "scheepsbouw-1",
                              "staalbouw-2", "scheepsbouw-3"],
        "Werkvoorbereiding": ["staalbouw-4", "scheepsbouw-1", "petrochemie-1",
                              "petrochemie-2", "petrochemie-3"],
        "Project Controls": ["haven-3", "haven-1", "offshore-1", "offshore-2",
                             "offshore-3"],
        "Fitter": ["lassen-4", "staalbouw-2", "wind-1", "wind-2", "wind-3"],
        "Overig": ["scheepsbouw-3", "scheepsbouw-1", "haven-1", "haven-2", "haven-3"],
        "": ["petrochemie-3", "petrochemie-1", "wind-1", "wind-2", "wind-3"],
    },
}


#: PHOTOS-sleutels waarvan iedere waarde een aparte pagina is (detailpagina's).
VARIANT_PAGES = {"vacature", "artikel"}


def _flatten(value) -> list[str]:
    """Alle fotobestanden in een PHOTOS-tak; (bestand, alt)-paren tellen als bestand."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, tuple):
        return [value[0]]
    if isinstance(value, list):
        return [f for item in value for f in _flatten(item)]
    return [f for inner in value.values() for f in _flatten(inner)]


def _check_photos() -> None:
    """Geen enkele pagina mag dezelfde foto twee keer tonen (regel 16)."""
    groups: list[tuple[str, list[str]]] = []
    for page, sections in PHOTOS.items():
        if page in VARIANT_PAGES:
            groups += [(f"{page}/{k}", _flatten(v)) for k, v in sections.items()]
        else:
            groups.append((page, _flatten(sections)))
    for page, used in groups:
        dupes = {f for f in used if used.count(f) > 1}
        assert not dupes, f"foto twee keer op pagina {page}: {sorted(dupes)}"
        assert "../hero.jpg" not in used or page == "home", \
            f"{page} hergebruikt de homepage-herofoto"


# --------------------------------------------------------------------------
# POSITIONERING (regel 4): nl.json presenteert Q4S soms als QA/QC-/NDT-bureau.
# Die teksten worden hier neutraal herschreven naar technisch personeel in het
# algemeen; QA/QC en NDT blijven staan als één discipline tussen de andere.
# pad -> (originele tekst, nieuwe tekst). De originele tekst wordt gecheckt.
# --------------------------------------------------------------------------
REWRITES: dict[str, tuple[str, str]] = {
    "vacancies.hero.subtitle": (
        "Openstaande posities voor QA/QC inspecteurs, NDT-specialisten en technisch"
        " personeel in Nederland en internationaal.",
        "Openstaande posities en opdrachten voor technische vakmensen: inspecteurs,"
        " engineers, werkvoorbereiders, projectleiders, fitters en NDO/NDT-specialisten,"
        " in Nederland en internationaal."),
    "home.why.body": (
        "Opdrachtgevers kiezen voor Q4S omdat wij waarde toevoegen, geen complexiteit."
        " Wij begrijpen dat elk project uniek is en passen ons daar volledig op aan."
        " Van source inspection tot NDT-consultancy — ons netwerk van"
        " hooggekwalificeerde professionals staat klaar voor uw meest kritieke"
        " opdrachten.",
        "Opdrachtgevers kiezen voor Q4S omdat wij waarde toevoegen, geen complexiteit."
        " Wij begrijpen dat elk project uniek is en passen ons daar volledig op aan."
        " Van uitvoering op locatie tot source inspection en NDT-consultancy — ons"
        " netwerk van hooggekwalificeerde vakmensen staat klaar voor uw meest kritieke"
        " opdrachten."),
    "home.why.items.0.desc": (
        "Jarenlange ervaring in QA/QC, source inspection en technische inspectie in"
        " complexe industriële omgevingen.",
        "Jarenlange ervaring met technisch personeel, uitvoering, inspectie en QA/QC in"
        " complexe industriële omgevingen."),
    "services.items.0.desc": (
        "Gerichte werving van QA/QC professionals, veldinspecteurs en technische"
        " specialisten voor vaste en tijdelijke posities. Wij begrijpen uw eisen en"
        " leveren kandidaten die direct inzetbaar zijn.",
        "Gerichte werving van technische vakmensen, veldinspecteurs en QA/QC"
        " professionals voor vaste en tijdelijke posities. Wij begrijpen uw eisen en"
        " leveren kandidaten die direct inzetbaar zijn."),
    "home.sectors.items.0.desc": (
        "Inspecteurs en QC-engineers voor upstream en downstream projecten wereldwijd.",
        "Vakmensen, engineers en inspecteurs voor upstream- en downstreamprojecten"
        " wereldwijd."),
    "home.sectors.items.1.desc": (
        "NDT-specialisten en kwaliteitsborging voor raffinaderijen en chemische"
        " installaties.",
        "Monteurs, lassers, pijpfitters en NDT-specialisten voor raffinaderijen en"
        " chemische installaties."),
    "home.sectors.items.2.desc": (
        "Gecertificeerde inspecteurs voor offshore constructie en FPSO-projecten.",
        "Gecertificeerde vakmensen en inspecteurs voor offshore constructie en"
        " FPSO-projecten."),
    "home.sectors.items.3.desc": (
        "QA/QC professionals voor fabrieksinstallaties en mechanische engineering.",
        "Monteurs, engineers en QA/QC-professionals voor fabrieksinstallaties en"
        " mechanische engineering."),
    "about.values.items.2.desc": (
        "Diepgaande kennis van QA/QC, inspectie en technische recruitment is onze"
        " kracht.",
        "Diepgaande kennis van de techniek, inspectie, QA/QC en technische recruitment"
        " is onze kracht."),
    "news.ctaBody": (
        "Q4S levert gecertificeerde QA/QC en NDT professionals voor uw kritieke"
        " projecten.",
        "Q4S levert gecertificeerde technische vakmensen, engineers en inspecteurs"
        " voor uw kritieke projecten."),
    "uploadCv.form.disciplines": (
        ["QA/QC Inspector", "NDT Inspector", "Welding Inspector", "Source Inspector",
         "Expeditor", "QC Engineer", "Inspection Coordinator", "Anders"],
        ["Monteur / mechanical fitter", "Lasser", "Pijpfitter",
         "Elektro / instrumentatie", "Engineer", "Werkvoorbereider",
         "Uitvoerder / supervisor", "Projectleider", "QA/QC Inspector",
         "NDT Inspector", "Welding Inspector", "Source Inspector", "Expeditor",
         "QC Engineer", "Inspection Coordinator", "Anders"]),
    "uploadCv.employer.form.sectors": (
        ["Oil & Gas", "Petrochemie", "Offshore", "Industrie", "Infrastructuur",
         "Energie", "Anders"],
        ["Petrochemie", "Offshore olie & gas", "Offshore wind", "Staalbouw",
         "Scheepsbouw", "Haven & infra", "Industrie", "Anders"]),
    "uploadCv.intro": (
        "Bent u een ervaren QA/QC professional, NDT-inspector, veldinspecteur of"
        " technisch specialist? Laat uw gegevens achter en wij nemen contact op zodra"
        " er een passende opdracht beschikbaar is.",
        "Bent u een ervaren technisch vakman of -specialist — monteur, lasser,"
        " pijpfitter, engineer, werkvoorbereider, uitvoerder, projectleider of"
        " inspecteur? Laat uw gegevens achter en wij nemen contact op zodra er een"
        " passende opdracht beschikbaar is."),
}


def _walk(path: str):
    node = NL
    keys = path.split(".")
    for key in keys[:-1]:
        node = node[int(key)] if key.isdigit() else node[key]
    return node, keys[-1]


def _apply_rewrites() -> None:
    for path, (old, new) in REWRITES.items():
        node, key = _walk(path)
        key = int(key) if key.isdigit() else key
        assert node[key] == old, f"nl.json tekst gewijzigd op {path}"
        node[key] = new


def parse_team(src: str) -> list[dict[str, str]]:
    """Leest data/team.ts (TypeScript) met de stdlib: alleen de team-array."""
    body = src.split("team: TeamMember[] = [", 1)[1]
    members = []
    for block in re.finditer(r"\{(.*?)\}", body, re.S):
        fields = dict(re.findall(r'(\w+):\s*"([^"]*)"', block.group(1)))
        if fields.get("name"):
            members.append(fields)
    return members


NL = json.loads((ROOT / "data/nl.json").read_text("utf8"))
DP = json.loads((ROOT / "data/dienstpaginas.json").read_text("utf8"))  # dienstpagina's + NDT-uitleg
VAC = json.loads((ROOT / "data/vacatures.json").read_text("utf8"))
TEAM = parse_team((ROOT / "data/team.ts").read_text("utf8"))
GJIL = next(m for m in TEAM if m["name"] == "Gjil de Jong")
YEAR = date.today().year
MONTHS = ("januari februari maart april mei juni juli augustus september "
          "oktober november december").split()


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def esc(value) -> str:
    return html.escape(str(value), quote=True)


def rel(depth: int) -> str:
    return "../" * depth


#: Alle routes van de preview. Elke interne link loopt via link(), zodat een
#: typefout meteen opvalt en geen enkele pagina nog naar q4s.nl/nl/... wijst.
ROUTES = {"", "vacatures/", "diensten/", "ndt/", "onze-aanpak/", "over-ons/",
          "nieuws/", "contact/", "cv-uploaden/", "privacy/", "cookies/", "algemene-voorwaarden/"}


def link(path: str, depth: int = 0) -> str:
    """Relatief pad naar een previewpagina, gezien vanaf een pagina op diepte depth."""
    base = path.split("#")[0].split("?")[0]
    route = base if base in ROUTES else base.split("/")[0] + "/"
    assert route in ROUTES, f"onbekende route: {path}"
    return (rel(depth) + path) or "./"


def nl_date(stamp: str) -> str:
    """'2026-03-15' / ISO-timestamp -> '15 maart 2026'."""
    y, m, d = stamp[:10].split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def ph(page: str, section: str, depth: int = 0) -> str:
    """Pad naar de foto uit PHOTOS, relatief aan de pagina."""
    return img_src(PHOTOS[page][section], depth)


def img_src(file: str, depth: int = 0) -> str:
    """'lassen-1' -> 'pimg/lassen-1.webp'; '../hero.jpg' -> 'hero.jpg'."""
    if file.startswith("../"):
        return rel(depth) + file[3:]
    return rel(depth) + PIMG + file + ".webp"


# --------------------------------------------------------------------------
# gedeelde onderdelen: nav, zijknoppen, footer, Gjil-blok, CTA, foto-hero
# --------------------------------------------------------------------------
NAVLINKS = [("Diensten", "diensten/"), ("Over ons", "over-ons/"),
            ("Nieuws", "nieuws/"), ("Contact", "contact/")]
MENULINKS = [("Vacatures", "vacatures/")] + NAVLINKS


def nav(depth: int, active: str | None) -> str:
    on = ' class="on"'
    links = "".join(
        f'<a href="{link(href, depth)}"{on if href == active else ""}>{esc(label)}</a>'
        for label, href in NAVLINKS)
    menu = "".join(
        f'<a href="{link(href, depth)}"{on if href == active else ""}>{esc(label)}</a>'
        for label, href in MENULINKS)
    return f"""<nav id="nav"><div class="w">
  <a class="logo" href="{link("", depth)}"><img src="{rel(depth)}assets/q4s-logo.webp" alt="Q4S Project Partners"></a>
  <div class="links">{links}</div>
  <div class="navcta"><a class="vbtn" href="{link("vacatures/", depth)}">{len(VAC)}<i></i>Vacatures</a><details class="lang"><summary aria-label="Taal kiezen"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5c2.6 2.8 3.9 6 3.9 9.5s-1.3 6.7-3.9 9.5M12 2.5C9.4 5.3 8.1 8.5 8.1 12s1.3 6.7 3.9 9.5"/></svg><span>NL</span></summary><div class="langm"><a aria-current="true"><b>NL</b>Nederlands</a><a href="https://www.q4s.nl/en" hreflang="en"><b>EN</b>English</a><a data-de hreflang="de"><b>DE</b>Deutsch</a></div></details><button class="burger" aria-label="Menu" aria-expanded="false" aria-controls="mmenu"><span></span><span></span><span></span></button></div>
</div>
<div class="mmenu" id="mmenu" hidden>{menu}<a class="vbtn" href="{link("cv-uploaden/", depth)}">Upload je CV</a></div></nav>"""


def footer(depth: int) -> str:
    f = NL["footer"]
    nav_links = [(f["links"]["home"], ""), (f["links"]["about"], "over-ons/"),
                 (f["links"]["services"], "diensten/"),
                 (f["links"]["wayWeWork"], "onze-aanpak/"),
                 (f["links"]["vacancies"], "vacatures/"),
                 (f["links"]["ndt"], "ndt/"), (f["links"]["news"], "nieuws/"),
                 (f["links"]["contact"], "contact/")]
    employers = [(f["forEmployers"]["findTalent"], "cv-uploaden/#opdrachtgever"),
                 (f["forEmployers"]["services"], "diensten/"),
                 *((d["name"], d["slug"]) for d in DP["pages"]),
                 (f["forEmployers"]["contact"], "contact/")]
    candidates = [(f["forCandidates"]["vacancies"], "vacatures/"),
                  (f["forCandidates"]["uploadCv"], "cv-uploaden/")]

    def column(title: str, items) -> str:
        rows = "".join(f'<li><a href="{link(href, depth)}">{esc(label)}</a></li>'
                       for label, href in items)
        return f'<div><h3>{esc(title)}</h3><ul>{rows}</ul></div>'

    return f"""<footer><div class="w">
  <div class="ft-news">
    <div class="ft-news-tx">
      <span class="mono">Vacature-alert &amp; nieuwsbrief</span>
      <h2>Nieuwe vacatures direct in je inbox.</h2>
      <p>Als eerste weten wanneer er een project in jouw vak opengaat. Geen spam, afmelden met één klik.</p>
    </div>
    <form class="ft-form" data-preview data-api="newsletter" data-ok="Gelukt! Je staat op de lijst.">
      <div class="ft-row">
        <label class="sr" for="ft-email">E-mailadres</label>
        <input id="ft-email" name="email" type="email" placeholder="jouw@email.nl" autocomplete="email" required>
        <button class="btn o" type="submit">Aanmelden <span class="arr">&rarr;</span></button>
      </div>
      <div class="ft-opts">
        <label><input type="checkbox" name="alerts" checked> Vacature-alerts</label>
        <label><input type="checkbox" name="nieuwsbrief"> Nieuwsbrief (maandelijks)</label>
      </div>
      <div class="ts"><div class="cf-turnstile" data-sitekey="{TURNSTILE_KEY}" data-language="nl" data-theme="dark" data-appearance="interaction-only"></div><p class="verify" hidden role="alert">{esc(NL["contact"]["form"]["verify"])}</p></div>
      {preview_note("https://www.q4s.nl/nl/vacatures")}
    </form>
  </div>
  <div class="ft">
    <div class="ft-brand">
      <img class="ft-logo" src="{rel(depth)}assets/q4s-logo.webp" alt="Q4S Project Partners" loading="lazy">
      <p class="tg">Elk project begint met de juiste mensen.</p>
      <div class="ft-cert">
        <a href="https://www.q4s.nl/SNA_VerklaringVanRegistratie.pdf" target="_blank" rel="noopener" title="SNA-geregistreerd (NEN 4400-1)"><img loading="lazy" src="{rel(depth)}assets/cert/sna-white.webp" alt="SNA-geregistreerd, NEN 4400-1"></a>
        <span title="VCU-gecertificeerd"><img loading="lazy" src="{rel(depth)}assets/cert/vcu-white.webp" alt="VCU-gecertificeerd"></span>
        <span title="ISO 9001:2015, DNV"><img loading="lazy" src="{rel(depth)}assets/cert/dnv-white.webp" alt="ISO 9001:2015 gecertificeerd door DNV"></span>
      </div>
    </div>
    {column(f["links"]["title"], nav_links)}
    {column(f["forEmployers"]["title"], employers)}
    {column(f["forCandidates"]["title"], candidates)}
    <div class="ft-contact"><h3>Contact</h3>
      <a class="big" href="tel:+31857826818">{esc(f["phone"])}</a>
      <a class="big" href="mailto:{esc(f["email"])}">{esc(f["email"])}</a>
      <address>{esc(f["company"])}<br>{esc(f["address"])}</address>
      <div class="ft-soc">
        <a href="https://www.linkedin.com/company/q4s/" target="_blank" rel="noopener" aria-label="Q4S op LinkedIn"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg></a>
        <a href="https://www.instagram.com/q4s.nl/" target="_blank" rel="noopener" aria-label="Q4S op Instagram"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="2" width="20" height="20" rx="5.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="17.6" cy="6.4" r=".6" fill="currentColor"/></svg></a>
      </div>
    </div>
  </div>
  <div class="ft-bot"><span>{esc(f["copyright"].replace("{year}", str(YEAR)))} &middot; {esc(f["kvk"])} &middot; {esc(f["btw"])}</span><div class="ft-legal" role="navigation" aria-label="Juridisch"><a href="{link("privacy/", depth)}">Privacybeleid</a><a href="{link("cookies/", depth)}">Cookiebeleid</a><a href="{link("algemene-voorwaarden/", depth)}">Algemene voorwaarden</a></div><a class="fb" href="https://funnelbricks.vercel.app" target="_blank" rel="noopener"><span>Gemaakt door</span><img src="{rel(depth)}assets/funnelbricks-wit.svg" alt="Funnelbricks"></a></div>
</div></footer>"""


def gjil_block(depth: int, anchor: str = "") -> str:
    """Het Gjil-contactblok van de homepage, letterlijk hergebruikt."""
    ident = f' id="{anchor}"' if anchor else ""
    return f"""<section class="gj"{ident}><div class="gj-in">
  <div class="gj-ph"><img src="{TEAM_URL}{GJIL["photo"]}" alt="Gjil de Jong, Talent &amp; Business Consultant bij Q4S" loading="lazy"></div>
  <div class="gj-tx">
    <h2>Echt contact met Q4S? Praat met Gjil.</h2>
    <p>Of je nu je volgende project zoekt of een specialist nodig hebt: Gjil kent de vakmensen, de opdrachtgevers en de sector. Geen callcenter, gewoon direct.</p>
    <div class="gj-who"><b>{esc(GJIL["name"])}</b><span>{esc(GJIL["role"])}</span></div>
    <div class="gj-btns">
      <a class="btn o" href="https://wa.me/{esc(GJIL["whatsapp"])}" target="_blank" rel="noopener">{WA_SVG}WhatsApp Gjil</a>
      <a class="btn k" href="tel:+{esc(GJIL["whatsapp"])}">{TEL_SVG}Bel {esc(GJIL["phone"])}</a>
      <a class="btn l" href="mailto:{esc(GJIL["email"])}">{esc(GJIL["email"])}</a>
    </div>
  </div>
</div></section>"""


def end_cta(depth: int, left: tuple, right: tuple) -> str:
    def half(item) -> str:
        title, body, label, href = item
        return (f'<a href="{link(href, depth)}"><h2>{esc(title)}</h2><p>{esc(body)}</p>'
                f'<span class="btn">{esc(label)} <span class="arr">&rarr;</span></span></a>')

    return f'<div class="end"><div class="w">{half(left)}<i aria-hidden="true"></i>{half(right)}</div></div>'


def phero(src: str, *, title: str, eyebrow: str = "", sub: str = "",
          meta: list[str] | None = None, alt: str = "") -> str:
    """Full-bleed fotohero met donker verloop en grote h1 links (regel 7)."""
    out = [f'<header class="phero"><img src="{src}" alt="{esc(alt)}" fetchpriority="high"><div class="w">']
    if eyebrow:
        out.append(f'<span class="mono">{esc(eyebrow)}</span>')
    out.append(f"<h1>{title}</h1>")
    if sub:
        out.append(f'<p class="sub">{esc(sub)}</p>')
    if meta:
        cells = "".join(f"<span>{esc(m)}</span>" for m in meta if m)
        out.append(f'<div class="pmeta">{cells}</div>')
    out.append("</div></header>")
    return "".join(out)


def band(src: str, alt: str = "") -> str:
    return f'<div class="band"><img src="{src}" alt="{esc(alt)}" loading="lazy"></div>'


def feature_list(items) -> str:
    rows = "".join(f"<li>{esc(i)}</li>" for i in items)
    return f'<ul class="fl">{rows}</ul>'


def big_list(items, story: bool = False) -> str:
    rows = "".join(f"<li><b>{i + 1:02d}</b><span>{esc(text)}</span></li>"
                   for i, text in enumerate(items))
    attr = " data-story" if story else ""
    return f'<ul class="blist"{attr}>{rows}</ul>'


def photo_tiles(items, depth: int = 0, story: bool = True) -> str:
    """Fototegels met de naam eroverheen; op mobiel een story-slider (regel 8)."""
    cells = "".join(
        f'<div><img src="{img_src(file, depth)}" alt="{esc(name)}" loading="lazy">'
        f"<h3>{esc(name)}</h3></div>" for name, file in items)
    attr = " data-story" if story else ""
    return f'<div class="tiles"{attr}>{cells}</div>'


def desc_list(items, story: bool = False) -> str:
    """Typografische titel+omschrijving-rijen, geen kaders (regel 5)."""
    rows = "".join(f"<li><b>{esc(title)}</b><span>{esc(text)}</span></li>"
                   for title, text in items)
    attr = " data-story" if story else ""
    return f'<ul class="dlist"{attr}>{rows}</ul>'


def num_rows(items, depth: int = 0, photos=None, story: bool = False) -> str:
    """Grote genummerde rijen; items = (nummer, titel, tekst, extra-html)."""
    out = []
    for i, (number, title, text, extra) in enumerate(items):
        pic = ""
        if photos:
            pic = (f'<div class="ph"><img src="{img_src(photos[i][0], depth)}" '
                   f'alt="{esc(photos[i][1])}" loading="lazy"></div>')
        out.append(f'<div class="nrow"><div class="n">{esc(number)}</div>'
                   f'<div><h3>{esc(title)}</h3><p>{esc(text)}</p>{extra}</div>{pic}</div>')
    attr = ' data-story="swipe"' if story else ""
    return f'<div class="nrows"{attr}>{"".join(out)}</div>'


def link_rows(rows, story: bool = True) -> str:
    """Typografische rijen (zoals de vacaturelijst) met zwevende foto."""
    out = []
    for href, kicker, title, meta, src in rows:
        out.append(
            f'<a class="vr" href="{href}"><img src="{src}" alt="" loading="lazy">'
            f'<span class="vd">{esc(kicker)}</span><span class="vt">{esc(title)}</span>'
            f'<span class="vm">{esc(meta)}</span><span class="va">&rarr;</span></a>')
    attr = " data-story" if story else ""
    return (f'<div class="vlist"{attr}>{"".join(out)}</div>'
            '<div class="vfloat" id="vfloat"></div>')


def preview_note(_live_path: str = "") -> str:
    """Statusmelding onder elk formulier (gevuld door site.js na verzenden)."""
    return '<div class="note" hidden role="status"></div>'


# --------------------------------------------------------------------------
# document
# --------------------------------------------------------------------------
SITE = "https://www.q4s.nl/"
ORG_ID = SITE + "#organisatie"
ORG_LD = {"@context": "https://schema.org", "@graph": [
    {"@type": "EmploymentAgency", "@id": ORG_ID, "name": "Q4S", "legalName": "Q4S B.V.",
     "alternateName": "Q4S Project Partners", "url": SITE, "logo": SITE + "assets/q4s-logo-640.webp",
     "image": SITE + "assets/og-q4s.png", "telephone": "+31857826818", "email": "info@q4s.nl",
     "foundingDate": "2015", "vatID": NL["contact"]["details"]["btw"].split(": ")[1],
     "taxID": NL["contact"]["details"]["kvk"].split(": ")[1],
     "description": "Technisch uitzendbureau en detacheringsbureau uit Rotterdam voor petrochemie, "
                    "offshore, staalbouw, scheepsbouw en haven & infra.",
     "address": {"@type": "PostalAddress", "streetAddress": "Driemanssteeweg 412",
                 "postalCode": "3084 CB", "addressLocality": "Rotterdam", "addressCountry": "NL"},
     "geo": {"@type": "GeoCoordinates", "latitude": 51.8628948, "longitude": 4.4697805},
     "areaServed": ["NL", "BE", "DE"], "sameAs": ["https://www.linkedin.com/company/q4s/", "https://www.instagram.com/q4s.nl/"],
     "knowsAbout": ["technisch personeel", "detachering", "werving en selectie", "QA/QC", "NDT",
                    "lassen", "offshore", "petrochemie", "staalbouw", "scheepsbouw"]},
    {"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": "Q4S",
     "inLanguage": ["nl", "en", "de"], "publisher": {"@id": ORG_ID}}]}


def ld_json(data: dict) -> str:
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n")


def seo_head(page: str, markup: str) -> str:
    """canonical + Open Graph/Twitter, afgeleid van title/description van de pagina."""
    url = SITE + page[:-len("index.html")]
    title = re.search(r"<title>(.*?)</title>", markup).group(1)
    desc = re.search(r'<meta name="description" content="([^"]*)"', markup).group(1)
    art = next((a for a in NL["news"]["articles"] if art_path(a) + "index.html" == page), None)
    img = SITE + ("pimg/" + article_photo(art) + ".webp" if art else "assets/og-q4s.png")
    return (f'<link rel="canonical" href="{url}">\n'
            f'<meta property="og:type" content="{"article" if art else "website"}">\n'
            f'<meta property="og:site_name" content="Q4S">\n<meta property="og:locale" content="nl_NL">\n'
            f'<meta property="og:title" content="{title}">\n<meta property="og:description" content="{desc}">\n'
            f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{img}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n'
            f'<link rel="alternate" type="application/rss+xml" title="Q4S nieuws" href="{SITE}nieuws/feed.xml">\n')


def doc(*, depth: int, title: str, description: str, body: str,
        active: str | None = None, body_class: str = "sub",
        head_extra: str = "") -> str:
    r = rel(depth)
    cls = f' class="{body_class}"' if body_class else ""
    if "data-preview" in body:  # Cloudflare Turnstile tegen bots op elk formulier
        ts = (f'<div class="ts"><div class="cf-turnstile" data-sitekey="{TURNSTILE_KEY}" '
              f'data-language="nl" data-theme="light"></div>'
              f'<p class="verify" hidden role="alert">{esc(NL["contact"]["form"]["verify"])}</p></div>')
        body = re.sub(r'(<button class="btn[^"]*" type="submit">)', ts + r"\1", body)
    return f"""<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="only light">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{ROBOTS_META}<link rel="preload" href="{r}assets/fonts/geist.woff2" as="font" type="font/woff2" crossorigin>
<link rel="icon" href="{r}assets/favicon.png?v={hashlib.md5((ROOT / 'assets/favicon.png').read_bytes()).hexdigest()[:8]}" type="image/png">
<link rel="stylesheet" href="{r}assets/site.css?v={hashlib.md5(SHARED_CSS.encode()).hexdigest()[:8]}">
{head_extra}{ANALYTICS}
</head>
<body{cls}>
{nav(depth, active)}
{body}
{footer(depth)}
<script src="{r}assets/site.js?v={hashlib.md5(SHARED_JS.encode()).hexdigest()[:8]}"></script>
</body>
</html>
"""


# --------------------------------------------------------------------------
# homepage: markup letterlijk uit de bestaande index.html, alleen de links
# wijzen nu naar de previewpagina's (taak 10) en de footer is nieuw (taak 1).
# --------------------------------------------------------------------------
def home() -> str:
    p = PHOTOS["home"]
    sector_photos = [img_src(f) for f in p["sectors"]]
    to_vac = link("vacatures/")
    to_emp = link("cv-uploaden/#opdrachtgever")
    body = f"""
<div id="intro" aria-hidden="true">
  <svg class="net"></svg>
  <div class="lg"><img src="assets/q4s-logo-640.webp" alt="" fetchpriority="high"></div>
</div>
HERO_AND_REST
"""
    hero = f"""<header class="hero"><div class="bg"><video id="hv" muted loop playsinline autoplay preload="none" poster="hero.jpg"></video></div><div class="w">
  <h1>Elk project begint met <em>de juiste mensen.</em></h1>
  <div class="routes">
    <a class="route" href="{link("vacatures/")}"><div><span class="mono">Voor vakmensen</span><h3>Ik zoek werk</h3><small>{len(VAC)} open vacatures en opdrachten</small></div><span class="circ"><i>&rarr;</i></span></a>
    <a class="route c" href="{to_emp}"><div><span class="mono">Voor opdrachtgevers</span><h3>Ik zoek personeel</h3><small>Vraag een specialist aan</small></div><span class="circ"><i>&rarr;</i></span></a>
  </div>
</div></header>

<div class="logos"><div class="track" id="track"></div></div>


<section id="vac"><div class="w">
  <div class="head"><h2>Nieuwste vacatures en opdrachten</h2><a class="btn l" href="{to_vac}">Alle {len(VAC)} vacatures <span class="arr">&rarr;</span></a></div>
  <div class="vlist" data-story data-rotate>{"".join(vac_row(job, 0, img_src(PHOTOS["vacatures"]["disciplines"][disc(job)])).replace('<a class="vr"', '<a class="vr" hidden' if n >= 4 else '<a class="vr"', 1) for n, job in enumerate(VAC))}</div><div class="vfloat" id="vfloat"></div>
</div></section>

<section class="dark" id="og"><div class="fade" aria-hidden="true"></div><div class="w">
  <div class="split">
    <h2 style="font-size:clamp(34px,4.4vw,64px)">Specialist nodig op je project? Wij regelen het hele traject.</h2>
    <div><p>Van werving tot detachering en complete projectuitvoering. Jij krijgt een shortlist van gescreende vakmensen, wij doen de rest.</p>
      </div>
  </div>
  <div class="steps">
    <div class="step"><div class="n">Aanvraag</div><h3>Je vertelt wat je zoekt</h3><p>Functie, certificaten, locatie en looptijd. E&eacute;n gesprek is genoeg.</p></div>
    <div class="step"><div class="n">Shortlist</div><h3>Wij leveren kandidaten</h3><p>Gescreend op vakkennis, ervaring en referenties uit ons eigen netwerk.</p></div>
    <div class="step"><div class="n">Op locatie</div><h3>Je specialist start</h3><p>Contract, planning en verloning regelen wij. Jij focust op je project.</p></div>
  </div>
  <div style="margin-top:clamp(56px,6vw,88px)"><a class="btn o" href="{to_emp}">Vraag een specialist aan <span class="arr">&rarr;</span></a></div>
</div></section>

<section><div class="w">
  <div class="head"><h2>Bewezen op de werkvloer</h2></div>
  <div class="bento" data-story>
    <div class="case big"><div class="mono" style="opacity:.8">Case &middot; Document control</div><div><div class="k">4 document controllers in 1 week</div><p style="margin-top:16px;opacity:.85;max-width:44ch">De opdracht: binnen &eacute;&eacute;n week vier document controllers vinden die niet alleen het vak beheersen, maar ook alle vereiste papieren op orde hebben. Na zeven dagen stonden ze er alle vier. Zo snel schakelen we als het erop aankomt.</p></div></div>
    <div class="case ph" style="background-image:url(pimg/wind-1-800.webp)"><blockquote>&ldquo;Drie zeer gekwalificeerde inspecteurs binnen twee weken. Professioneel, snel en betrouwbaar.&rdquo;</blockquote></div>
    <div class="case ph" style="background-image:url(pimg/petrochemie-3-800.webp)"><blockquote>&ldquo;Ook over de grens staan onze mensen op de werkvloer: van Nederland tot in de Duitse petrochemie.&rdquo;</blockquote></div>
  </div>
</div></section>

<section style="padding-top:0"><div class="w">
  <div class="trust">
    <div><b data-n="10">10+</b><span>jaar ervaring</span></div>
    <div><b data-n="800">800+</b><span>plaatsingen</span></div>
    <div><b data-n="150">150+</b><span>opdrachtgevers</span></div>
    <div><b data-n="{len(VAC)}">{len(VAC)}</b><span>open vacatures, live</span></div>
  </div>
</div></section>

<section class="sec">
  <div class="sx" id="sx">
    <div class="sxbg"><img src="{sector_photos[0]}" alt="" class="on" loading="lazy"><img src="{sector_photos[1]}" alt="" class="" loading="lazy"><img src="{sector_photos[2]}" alt="" class="" loading="lazy"><img src="{sector_photos[3]}" alt="" class="" loading="lazy"><img src="{sector_photos[4]}" alt="" class="" loading="lazy"><img src="{sector_photos[5]}" alt="" class="" loading="lazy"><img src="{sector_photos[6]}" alt="" class="" loading="lazy"></div>
    <div class="sxin">
      <div class="sxl"><h2>Waar onze mensen werken.</h2><ol><li data-i="0" class=on><b>01</b><span>Petrochemie</span><em></em></li><li data-i="1"><b>02</b><span>Offshore olie &amp; gas</span><em></em></li><li data-i="2"><b>03</b><span>Offshore wind</span><em></em></li><li data-i="3"><b>04</b><span>Staalbouw</span><em></em></li><li data-i="4"><b>05</b><span>Scheepsbouw</span><em></em></li><li data-i="5"><b>06</b><span>Lassen &amp; montage</span><em></em></li><li data-i="6"><b>07</b><span>Haven &amp; infra</span><em></em></li></ol></div>
      <div class="sxr"><div class="sxi on"><p>Raffinaderijen en chemische sites. Wij leveren de mensen voor onderhoud, turnarounds en nieuwbouw.</p></div><div class="sxi"><p>Op het platform of in de yard: de juiste vakman op de juiste plek.</p></div><div class="sxi"><p>Monopiles, jackets en substations voor de energietransitie.</p></div><div class="sxi"><p>Zware constructies, van werkplaats tot montage op locatie.</p></div><div class="sxi"><p>Van casco tot oplevering op Nederlandse en internationale werven.</p></div><div class="sxi"><p>Vakmensen voor laswerk, pijpleidingen en montage.</p></div><div class="sxi"><p>Kades, kranen, bruggen en installaties in en rond de haven.</p></div><a class="btn o" href="#vac">Bekijk vacatures <span class="arr">&rarr;</span></a></div>
    </div>
  </div>
  <div class="mob story-sec"><div class="st full" data-story data-t="5s"><div class="ms"><img src="{sector_photos[0]}" alt="Petrochemie" loading="lazy"><div class="tx"><span class="mono">Wij zoeken mensen voor</span><h3>Petrochemie</h3><p>Raffinaderijen en chemische sites. Wij leveren de mensen voor onderhoud, turnarounds en nieuwbouw.</p></div><span class="tap l"></span><span class="tap r"></span></div><div class="ms"><img src="{sector_photos[1]}" alt="Offshore olie &amp; gas" loading="lazy"><div class="tx"><span class="mono">Wij zoeken mensen voor</span><h3>Offshore olie &amp; gas</h3><p>Op het platform of in de yard: de juiste vakman op de juiste plek.</p></div><span class="tap l"></span><span class="tap r"></span></div><div class="ms"><img src="{sector_photos[2]}" alt="Offshore wind" loading="lazy"><div class="tx"><span class="mono">Wij zoeken mensen voor</span><h3>Offshore wind</h3><p>Monopiles, jackets en substations voor de energietransitie.</p></div><span class="tap l"></span><span class="tap r"></span></div><div class="ms"><img src="{sector_photos[3]}" alt="Staalbouw" loading="lazy"><div class="tx"><span class="mono">Wij zoeken mensen voor</span><h3>Staalbouw</h3><p>Zware constructies, van werkplaats tot montage op locatie.</p></div><span class="tap l"></span><span class="tap r"></span></div><div class="ms"><img src="{sector_photos[4]}" alt="Scheepsbouw" loading="lazy"><div class="tx"><span class="mono">Wij zoeken mensen voor</span><h3>Scheepsbouw</h3><p>Van casco tot oplevering op Nederlandse en internationale werven.</p></div><span class="tap l"></span><span class="tap r"></span></div><div class="ms"><img src="{sector_photos[5]}" alt="Lassen &amp; montage" loading="lazy"><div class="tx"><span class="mono">Wij zoeken mensen voor</span><h3>Lassen &amp; montage</h3><p>Vakmensen voor laswerk, pijpleidingen en montage.</p></div><span class="tap l"></span><span class="tap r"></span></div><div class="ms"><img src="{sector_photos[6]}" alt="Haven &amp; infra" loading="lazy"><div class="tx"><span class="mono">Wij zoeken mensen voor</span><h3>Haven &amp; infra</h3><p>Kades, kranen, bruggen en installaties in en rond de haven.</p></div><span class="tap l"></span><span class="tap r"></span></div></div></div>
</section>

{gjil_block(0, "contact")}

{end_cta(0,
         ("Op zoek naar je volgende project?",
          "Upload je CV in twee klikken. We bellen je zodra er iets past.",
          "Upload je CV", "cv-uploaden/"),
         ("Specialist nodig?",
          "Vertel wat je zoekt, dan stellen wij een shortlist samen.",
          "Vraag een specialist aan", "cv-uploaden/#opdrachtgever"))}"""
    return doc(depth=0,
               title="Technisch Uitzendbureau & Detachering | Q4S Rotterdam",
               description=NL["seo"]["home"]["description"],
               body=body.replace("HERO_AND_REST", hero),
               body_class="", head_extra=ld_json(ORG_LD))


# --------------------------------------------------------------------------
# taak 2: vacatures
# --------------------------------------------------------------------------
#: volgorde van de disciplinerij (functioneel filter: enige plek met chips, regel 5)
DISCIPLINES = ["QA/QC", "Engineering", "NDO / NDT", "Projectmanagement",
               "Werkvoorbereiding", "Project Controls", "Fitter", "Overig"]


def disc(vacancy: dict) -> str:
    return vacancy.get("disciplineLabel") or ""


def emp_label(vacancy: dict) -> str:
    value = vacancy.get("employmentType") or ""
    return value.capitalize() if value.isupper() else value


def sal_label(vacancy: dict) -> str:
    value = vacancy.get("salary") or ""
    return value[:1].upper() + value[1:]


def vac_meta(vacancy: dict) -> str:
    return " · ".join(x for x in (vacancy["location"], emp_label(vacancy)) if x)


def vac_row(vacancy: dict, depth: int, src: str) -> str:
    haystack = " ".join(filter(None, [
        vacancy["title"], vacancy["location"], disc(vacancy), emp_label(vacancy)])).lower()
    href = link("vacatures/" + vacancy["slug"] + "/", depth)
    return (f'<a class="vr" href="{href}" data-d="{esc(disc(vacancy))}" '
            f'data-q="{esc(haystack)}"><img src="{src}" alt="" loading="lazy">'
            f'<span class="vd">{esc(disc(vacancy) or "Vacature")}</span>'
            f'<span class="vt">{esc(vacancy["title"])}</span>'
            f'<span class="vm">{esc(vac_meta(vacancy))}</span>'
            f'<span class="va">&rarr;</span></a>')


IC = {  # kleine lijn-iconen voor vacature-meta
    "loc": '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "job": '<rect x="3" y="7" width="18" height="13" rx="1"/><path d="M8 7V4h8v3"/>',
    "tag": '<path d="M6 3h12v18l-6-4-6 4z"/>',
    "eur": '<path d="M17 6.5A6 6 0 1 0 17 17.5M4 10h9M4 14h9"/>',
}


def ico(k: str) -> str:
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">{IC[k]}</svg>'


def vac_metas(vacancy: dict) -> str:
    items = [("job", emp_label(vacancy)), ("tag", disc(vacancy)), ("loc", vacancy["location"]), ("eur", sal_label(vacancy))]
    return "".join(f"<li>{ico(k)}{esc(v)}</li>" for k, v in items if v)


def vac_card(vacancy: dict, depth: int) -> str:
    haystack = " ".join(filter(None, [
        vacancy["title"], vacancy["location"], disc(vacancy), emp_label(vacancy)])).lower()
    href = link("vacatures/" + vacancy["slug"] + "/", depth)
    return (f'<a class="vc" href="{href}" data-d="{esc(disc(vacancy))}" data-q="{esc(haystack)}">'
            f'<div class="vc-tx"><h3>{esc(vacancy["title"])}</h3><ul class="vmeta">{vac_metas(vacancy)}</ul>'
            f'<p>{esc(vacancy["summary"])}</p></div>'
            f'<span class="vc-go"><i>&rarr;</i>Bekijk vacature</span></a>')


def vacancies_page() -> str:
    v = NL["vacancies"]
    disc_photo = PHOTOS["vacatures"]["disciplines"]
    rows = "".join(vac_card(job, 1) for job in VAC)

    road = [("Stuur je cv", "Twee minuten werk. Upload je cv, meer hoeven we niet om te beginnen."),
            ("We bellen je", "Geen sollicitatie in pak. Gewoon een goed gesprek over je vak, je certificaten en waar je heen wilt."),
            ("Jouw match", "Wij zoeken het project dat bij jou past. Niet andersom. En je hoort altijd van ons."),
            ("Aan de slag", "Introductie bij de opdrachtgever en je staat op de werkvloer. Contract, planning en verloning regelen wij.")]
    step_rows = "".join(
        f'<li style="--d:{i * 0.18:.2f}s"><span class="rn">{i + 1}</span><h3>{esc(t)}</h3><p>{esc(d)}</p></li>'
        for i, (t, d) in enumerate(road))

    cross = [
        (link("onze-aanpak/", 1), "Onze aanpak", "Zo verloopt een plaatsing",
         "Van kennismaking tot start op locatie", img_src(PHOTOS["vacatures"]["rows"][0], 1)),
        (link("cv-uploaden/", 1), "Inschrijven", "Upload je CV",
         "Ook als je functie er nu niet bij staat", img_src(PHOTOS["vacatures"]["rows"][1], 1)),
        (link("ndt/", 1), "Specialisme", "NDT & inspectie",
         "Gecertificeerde inspecteurs Level II & III", img_src(PHOTOS["vacatures"]["rows"][2], 1)),
    ]

    body = f"""
{phero(img_src(PHOTOS["vacatures"]["hero"], 1),
       eyebrow=v["hero"]["label"], title=esc(v["hero"]["title"]),
       sub=v["hero"]["subtitle"], meta=[f"{len(VAC)} openstaande posities"],
       alt="Vakmensen aan het werk in de haven")}

<section><div class="w">
  <div id="vfilter">
    <div class="vsearch">
      <input type="search" aria-label="{esc(v["search"]["placeholder"])}" placeholder="{esc(v["search"]["placeholder"])}">
      <span class="vcount"><b id="vcount">{len(VAC)}</b> {esc(v["results"])}</span>
    </div>
  </div>
  <div class="vcards" id="vlist">{rows}</div>
  <p class="vempty" id="vempty" hidden>{esc(v["noResults"])}</p>
</div></section>

<section class="dark tight">
  {band(img_src(PHOTOS["vacatures"]["band"], 1), "Werk aan een offshore windproject")}
  <div class="w">
  <div class="roadh">
    <h2>Van cv naar je volgende project. <em>In vier stappen.</em></h2>
    <a class="btn o" href="{link("cv-uploaden/", 1)}">Upload je cv <span class="arr">&rarr;</span></a>
  </div>
  <ol class="road">{step_rows}</ol>
  </div>
</section>

<section><div class="w">
  <div class="head"><h2>Meer weten</h2></div>
  {link_rows(cross)}
</div></section>

<section class="dark ph-bg" style="--bg:url({img_src(PHOTOS["vacatures"]["dark"], 1)})"><div class="w">
  <div class="lead">
    <h2>{esc(v["openApplication"]["title"])}</h2>
    <div><p>{esc(v["openApplication"]["body"])}</p>
      <div class="mt"><a class="btn o" href="{link("cv-uploaden/", 1)}">{esc(v["openApplication"]["button"])} <span class="arr">&rarr;</span></a></div>
    </div>
  </div>
</div></section>

{gjil_block(1)}

{end_cta(1,
         (v["openApplication"]["title"], v["openApplication"]["body"],
          v["openApplication"]["button"], "cv-uploaden/"),
         (NL["home"]["employerCta"]["title"],
          "Vertel wat je zoekt, dan stellen wij een shortlist samen.",
          NL["home"]["employerCta"]["button"], "cv-uploaden/#opdrachtgever"))}"""
    return doc(depth=1, title=NL["seo"]["vacancies"]["title"],
               description=NL["seo"]["vacancies"]["description"],
               body=body, active="vacatures/")


COUNTRIES = {"Nederland": "NL", "Noordzee": "NL", "Duitsland": "DE", "België": "BE"}
PROVINCES = {"Zuid-Holland", "Noord-Holland", "Zeeland", "Noord-Brabant", "Utrecht", "Gelderland",
             "Limburg", "Overijssel", "Flevoland", "Drenthe", "Friesland", "Groningen"}


def job_address(loc: str) -> dict:
    """Vacatureplaats -> PostalAddress: land, provincie en plaats elk in het juiste veld."""
    out = {"@type": "PostalAddress", "addressCountry": COUNTRIES.get(loc, "NL")}
    if loc and loc not in COUNTRIES:
        out["addressRegion" if loc in PROVINCES else "addressLocality"] = loc.removeprefix("Regio ")
    return out


def vacancy_page(vacancy: dict) -> str:
    v = NL["vacancies"]["detail"]
    key = disc(vacancy)
    pics = PHOTOS["vacature"][key]
    others = [j for j in VAC if j["slug"] != vacancy["slug"]]
    related = ([j for j in others if disc(j) == key] + [j for j in others if disc(j) != key])[:5]
    rel_rows = "".join(f'<li><a href="{link("vacatures/" + j["slug"] + "/", 2)}"><span>{esc(j["title"])}</span>'
                       f'<small>{esc(vac_meta(j))}</small><i>&rarr;</i></a></li>' for j in related)

    secs = [("doen", "Wat ga je doen?", f'<p>{esc(vacancy["summary"])}</p>' + feature_list(vacancy["responsibilities"] or [])),
            ("mee", "Wat neem je mee?", feature_list(vacancy["requirements"] or [])),
            ("plus", "Mooi meegenomen", feature_list(vacancy["niceToHave"] or [])),
            ("terug", "Wat krijg je terug?", feature_list([x for x in [
                f'Salaris: {sal_label(vacancy)}' if sal_label(vacancy) else "",
                f'Dienstverband: {emp_label(vacancy)}' if emp_label(vacancy) else ""] if x] + NL["uploadCv"]["why"]["items"])),
            ("waar", "Waar ga je werken?", f'<p>Bij een opdrachtgever in de sector {esc(key.lower() or "techniek")}, regio {esc(vacancy["location"])}. '
                                          'Welke opdrachtgever het is, vertellen we je in het eerste gesprek.</p>')]
    secs = [x for x in secs if x[2] and x[2] != feature_list([])]
    toc = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t, _ in secs)
    body_secs = "".join(f'<section id="{i}"><h2>{esc(t)}</h2>{c}</section>' for i, t, c in secs)

    road = [("Je solliciteert", "We hebben je sollicitatie binnen en lezen je cv dezelfde week."),
            ("Het eerste contact", "Zien we een match, dan bellen we je voor een kort kennismakingsgesprek. Geen match? Dan hoor je dat ook, en houden we je op de hoogte van andere vacatures."),
            ("Voorstel bij de opdrachtgever", "Samen besluiten we of we je voorstellen. Pas met jouw akkoord gaat je profiel naar de opdrachtgever."),
            ("Kennismaking", "We plannen het gesprek met de opdrachtgever en bereiden je erop voor."),
            ("Aan de slag", "Contract, planning en verloning regelen wij. Jij staat op de werkvloer.")]
    tl = "".join(f'<li><b>Stap {n + 1}. {esc(t)}</b><p>{esc(d)}</p></li>' for n, (t, d) in enumerate(road))

    apply_href = link("cv-uploaden/?vacature=" + vacancy["slug"], 2)
    wa_txt = f'Hoi Gjil, ik heb interesse in de vacature {vacancy["title"]}.'
    json_ld = ""
    if vacancy.get("jobPosting"):
        # Geen validThrough: de feed kent geen einddatum, en Google wil hem dan weggelaten hebben.
        # Zolang een vacature in de feed staat, is hij open.
        jp = dict(vacancy["jobPosting"], url=f'{SITE}vacatures/{vacancy["slug"]}/',
                  jobLocation={"@type": "Place", "address": job_address(vacancy["location"])},
                  hiringOrganization={"@type": "Organization", "@id": ORG_ID, "name": "Q4S",
                                      "sameAs": SITE, "logo": SITE + "assets/q4s-logo-640.webp"})
        json_ld = ld_json(jp)

    body = f"""
<header class="vh">
  <div class="w"><div class="vh-c">
    <a class="vh-back" href="{link("vacatures/", 2)}">&larr; Bekijk alle vacatures</a>
    <span class="mono">{esc(key or "Vacature")}</span>
    <h1>{esc(vacancy["title"])}</h1>
    <div class="vh-b">
      <ul class="vmeta">{vac_metas(vacancy)}</ul>
      <div class="vh-btns">
        <a class="btn o" href="{apply_href}">{esc(v["applyNow"])} <span class="arr">&rarr;</span></a>
        <span class="pct"><a class="wa" href="https://wa.me/{esc(GJIL["whatsapp"])}?text={quote(wa_txt)}" target="_blank" rel="noopener" aria-label="WhatsApp Gjil">{WA_SVG}<span class="wa-n">{esc(GJIL["phone"])}</span><span class="wa-s">WhatsApp</span></a>
        <a class="tel" href="tel:+{esc(GJIL["whatsapp"])}" aria-label="Bel Gjil">{TEL_SVG}Bel</a></span>
      </div>
    </div>
  </div></div>
  <div class="vh-ph"><img src="{img_src(pics[0], 2)}" alt="" fetchpriority="high"></div>
</header>

<section class="oo vdx"><div class="w">
  <div class="vd-rec">
    <figure class="vd-ph"><span><img src="{TEAM_URL}{GJIL["photo"]}" alt="{esc(GJIL["name"])}" loading="lazy"></span></figure>
    <div class="vd-tx">
      <span class="mono">Jouw recruiter voor deze vacature</span>
      <p class="vd-q">{esc(vacancy["summary"])}</p>
      <div class="vd-who">
        <div><b>{esc(GJIL["name"])}</b><small>{esc(GJIL["role"])}<i class="sep"> &middot; </i><a href="mailto:{esc(GJIL["email"])}">{esc(GJIL["email"])}</a></small></div>
        <span class="pct"><a class="wa" href="https://wa.me/{esc(GJIL["whatsapp"])}?text={quote(wa_txt)}" target="_blank" rel="noopener" aria-label="WhatsApp Gjil">{WA_SVG}WhatsApp</a><a class="tel" href="tel:+{esc(GJIL["whatsapp"])}" aria-label="Bel Gjil">{TEL_SVG}Bel</a></span>
      </div>
    </div>
  </div>
  <div class="lg-g vd-g">
    <div class="lg-toc" role="navigation" aria-label="Inhoud vacature"><ol>{toc}</ol>
      <a class="btn o" href="{apply_href}">{esc(v["applyNow"])} <span class="arr">&rarr;</span></a></div>
    <div class="prose lg-b">{body_secs}</div>
  </div>
</div></section>

<section class="oo soft"><div class="w vd-tl">
  <div class="oh"><span class="mono">Zo gaat het verder</span><h2>Sollicitatieprocedure</h2></div>
  <ol class="tl">{tl}</ol>
</div></section>

<section class="oo"><div class="w">
  <div class="oh row"><div><span class="mono">Meer werk</span><h2>Gerelateerde vacatures</h2></div><a class="btn l" href="{link("vacatures/", 2)}">{esc(v["allOpenVacancies"])} <span class="arr">&rarr;</span></a></div>
  <ul class="rl">{rel_rows}</ul>
</div></section>

{end_cta(2,
         (v["applyTitle"], v["applyBody"], v["applyNow"],
          "cv-uploaden/?vacature=" + vacancy["slug"]),
         (NL["vacancies"]["openApplication"]["title"],
          NL["vacancies"]["openApplication"]["body"],
          NL["vacancies"]["openApplication"]["button"], "cv-uploaden/"))}"""

    title = f'Vacature {vacancy["title"]} in {vacancy["location"]} | Q4S'
    if len(title) > 60 or not vacancy.get("location"):
        title = f'Vacature {vacancy["title"]} | Q4S'
    description = f'{vacancy["summary"][:155].rsplit(" ", 1)[0]}...'
    return doc(depth=2, title=title, description=description, body=body,
               active="vacatures/", head_extra=json_ld)


# --------------------------------------------------------------------------
# taak 3: diensten
# --------------------------------------------------------------------------
def services_page() -> str:
    s = NL["services"]
    why = NL["home"]["why"]
    sectors = NL["home"]["sectors"]
    p = PHOTOS["diensten"]
    names = {d["slug"]: d["name"] for d in DP["pages"]} | {
        "ndt/": NL["ndt"]["hero"]["title"], "onze-aanpak/": NL["wayWeWork"]["hero"]["title"],
        **{art_path(a): a["title"] for a in NL["news"]["articles"]}}
    target = {"recruitment": "diensten/werving-en-selectie/", "detachering": "diensten/detachering/",
              "ndt-consultancy": "ndt/", "qa-qc": "diensten/qa-qc-inspecteur-inhuren/",
              "source-inspection": "nieuws/source-inspection/",
              "projectuitvoering": "onze-aanpak/"}

    def more(key: str) -> str:
        return (f'<a class="btn l" style="margin-top:24px" href="{link(target[key], 1)}">{esc(names[target[key]])} '
                '<span class="arr">&rarr;</span></a>')

    svc = "".join(
        f'<article class="gc"><span class="gn">{i + 1:02d}</span><h3>{esc(it["title"])}</h3>'
        f'<p>{esc(it["desc"])}</p>{feature_list(it["features"])}{more(it["id"])}</article>'
        for i, it in enumerate(s["items"]))
    whys = "".join(f'<div><span class="gn">{i + 1:02d}</span><h3>{esc(it["title"])}</h3><p>{esc(it["desc"])}</p></div>'
                   for i, it in enumerate(why["items"]))
    secs = "".join(f'<div><h3>{esc(it["title"])}</h3><p>{esc(it["desc"])}</p></div>' for it in sectors["items"])

    body = f"""
{phero(img_src(p["hero"], 1), eyebrow=s["hero"]["label"],
       title=esc(s["hero"]["title"]), sub=s["hero"]["subtitle"],
       alt="Scheepsbouw op een Nederlandse werf")}

<section class="oo"><div class="w">
  <div class="oh"><span class="mono">Wat we doen</span><h2>{esc(NL["home"]["services"]["title"])}</h2><p class="oh-p">{esc(s["intro"])}</p></div>
  <div class="gg g2" data-story="swipe">{svc}</div>
</div></section>

<section class="oo soft"><div class="w">
  <div class="oh"><span class="mono">Waarom Q4S</span><h2>{esc(why["title"])}</h2><p class="oh-p">{esc(why["body"])}</p></div>
  <div class="gl g4">{whys}</div>
</div></section>

<section class="oo"><div class="w">
  <div class="oh"><span class="mono">Sectoren</span><h2>{esc(sectors["title"])}</h2><p class="oh-p">Onze mensen werken in de sectoren waar techniek, veiligheid en planning samenkomen.</p></div>
  <div class="gl g3">{secs}</div>
</div></section>

{gjil_block(1)}

{end_cta(1,
         (NL["home"]["employerCta"]["title"], s["cta"]["body"],
          NL["home"]["employerCta"]["button"], "cv-uploaden/#opdrachtgever"),
         (NL["home"]["cvUpload"]["title"],
          "We bellen je zodra er een opdracht past bij jouw vak.",
          NL["home"]["cvUpload"]["button"], "cv-uploaden/"))}"""
    return doc(depth=1, title=NL["seo"]["services"]["title"],
               description=NL["seo"]["services"]["description"],
               body=body, active="diensten/")


def service_detail(d: dict) -> str:
    others = "".join(f'<li><a href="{link(o["slug"], 2)}"><span>{esc(o["name"])}</span><small></small><i>&rarr;</i></a></li>'
                     for o in DP["pages"] if o is not d)
    others += (f'<li><a href="{link("ndt/", 2)}"><span>{esc(NL["ndt"]["hero"]["title"])}</span><small></small><i>&rarr;</i></a></li>')
    body = f"""
{phero(img_src(d["photo"], 2), eyebrow=NL["services"]["hero"]["label"], title=esc(d["name"]), sub=d["sub"], alt="")}

<section><div class="w">
  <div class="aside">
    <div class="prose">{render_article(d["content"])}{faq_block(d["faq"])}</div>
    <div class="card">
      <h3>Hulp nodig bij je project?</h3>
      <p>Vertel wat je zoekt, dan stellen wij een shortlist samen.</p>
      <a class="btn o" href="{link("cv-uploaden/#opdrachtgever", 2)}">{esc(NL["home"]["employerCta"]["button"])} <span class="arr">&rarr;</span></a>
      <a class="btn l" href="{link("contact/", 2)}">{esc(NL["services"]["cta"]["button"])}</a>
    </div>
  </div>
</div></section>

<section class="oo soft"><div class="w">
  <div class="oh"><span class="mono">{esc(NL["services"]["hero"]["label"])}</span><h2>{esc(NL["home"]["services"]["title"])}</h2></div>
  <ul class="rl">{others}</ul>
</div></section>

{gjil_block(2)}

{end_cta(2,
         (NL["home"]["employerCta"]["title"], NL["services"]["cta"]["body"],
          NL["home"]["employerCta"]["button"], "cv-uploaden/#opdrachtgever"),
         (NL["home"]["cvUpload"]["title"], NL["contact"]["forCandidates"]["body"],
          NL["home"]["cvUpload"]["button"], "cv-uploaden/"))}"""
    return doc(depth=2, title=d["title"], description=d["description"], body=body, active="diensten/",
               head_extra=service_ld(d["name"], d["description"], d["slug"], d["faq"],
                                     [("Home", ""), ("Diensten", "diensten/"), (d["name"], d["slug"])]))


# --------------------------------------------------------------------------
# taak 4: NDT
# --------------------------------------------------------------------------
def ndt_page() -> str:
    n = NL["ndt"]
    p = PHOTOS["ndt"]
    methods = "".join(
        f'<article class="gc"><span class="gcode">{esc(m["code"])}</span><h3>{esc(m["title"])}</h3><p>{esc(m["desc"])}</p></article>'
        for m in n["methods"]["items"])
    expertise = "".join(f"<li>{esc(x)}</li>" for x in n["expertise"]["items"])
    sectors = "".join(f"<li>{esc(x if isinstance(x, str) else x.get('title', ''))}</li>" for x in n["sectors"]["items"])
    jobs = [j for j in VAC if disc(j) in ("NDO / NDT", "QA/QC")][:6]
    rows = "".join(vac_row(job, 1, img_src(p["jobs"][i], 1))
                   for i, job in enumerate(jobs))

    body = f"""
{phero(img_src(p["hero"], 1), eyebrow=n["hero"]["label"],
       title=esc(n["hero"]["title"]), sub=n["hero"]["subtitle"],
       alt="Inspectie van een offshore constructie")}

<section class="oo"><div class="w">
  <div class="oh"><span class="mono">Inspectie zonder schade</span><h2>{esc(n["methods"]["title"])}</h2><p class="oh-p">{esc(n["intro"])}</p></div>
  <div class="gg g3" data-story="swipe">{methods}</div>
</div></section>

<section class="oo soft"><div class="w">
  <div class="oo-cols">
    <div class="oh"><span class="mono">Wat we leveren</span><h2>{esc(n["expertise"]["title"])}</h2>
      <p class="oh-p">Gecertificeerde inspecteurs en consultants, ingezet waar kwaliteit aantoonbaar moet zijn.</p>
      <a class="btn l" href="{link("diensten/", 1)}" style="margin-top:28px">{esc(NL["home"]["services"]["learnMore"])} <span class="arr">&rarr;</span></a></div>
    <div><ul class="ck">{expertise}</ul>
      <h3 class="ck-h">{esc(n["sectors"]["title"])}</h3><ul class="tagline">{sectors}</ul></div>
  </div>
</div></section>

<section class="oo"><div class="w">
  <div class="oh row"><div><span class="mono">Vacatures</span><h2>Open NDO- en QA/QC-vacatures</h2></div><a class="btn l" href="{link("vacatures/", 1)}">{esc(NL["vacancies"]["detail"]["allVacanciesBtn"])} <span class="arr">&rarr;</span></a></div>
  <div class="vlist" data-story>{rows}</div><div class="vfloat" id="vfloat"></div>
</div></section>

<section class="oo soft"><div class="w">
  <div class="oh"><span class="mono">NDT in de praktijk</span><h2>Zo kies je de juiste inspecteur</h2></div>
  <div class="prose">{render_article(DP["ndt"]["content"])}{faq_block(DP["ndt"]["faq"])}</div>
</div></section>

{gjil_block(1)}

{end_cta(1,
         (n["cta"]["title"], n["cta"]["body"], n["cta"]["button"], "contact/"),
         (NL["home"]["cvUpload"]["title"],
          "Werk je als NDT- of QA/QC-inspecteur? Laat je gegevens achter.",
          n["cta"]["uploadCv"], "cv-uploaden/"))}"""
    return doc(depth=1, title="NDT-inspecteurs en NDO-personeel inhuren | Q4S",
               description="NDT-inspecteur nodig? Q4S levert gecertificeerde Level II- en III-inspecteurs voor UT, RT, MT, PT en VT in offshore, petrochemie en staalbouw.", body=body, active=None,
               head_extra=service_ld(n["hero"]["title"], n["intro"], "ndt/", DP["ndt"]["faq"],
                                     [("Home", ""), (n["hero"]["title"], "ndt/")]))


# --------------------------------------------------------------------------
# taak 5: onze aanpak
# --------------------------------------------------------------------------
def approach_page() -> str:
    w = NL["wayWeWork"]
    p = PHOTOS["onze-aanpak"]
    employer_steps = num_rows(
        [(s["step"], s["title"], s["desc"], "") for s in w["steps"]], story=True)
    candidate_steps = num_rows(
        [(s["step"], s["title"], s["desc"], "")
         for s in w["forCandidates"]["steps"]], depth=1, photos=p["candidate"])
    cross = [
        (link("diensten/", 1), NL["nav"]["services"], "Wat wij leveren",
         "Werving, detachering, inspectie en projectuitvoering", img_src(p["rows"][0], 1)),
        (link("vacatures/", 1), NL["nav"]["vacancies"], f"{len(VAC)} open posities",
         "Van monteur tot projectleider", img_src(p["rows"][1], 1)),
        (link("cv-uploaden/", 1), NL["nav"]["uploadCv"], "Schrijf je in",
         "Twee klikken, daarna bellen wij", img_src(p["rows"][2], 1)),
    ]

    body = f"""
{phero(img_src(p["hero"], 1), eyebrow="Q4S Aanpak",
       title=esc(w["hero"]["title"]), sub=w["hero"]["subtitle"],
       alt="Offshore windpark in aanbouw")}

<section><div class="w">
  <p class="leadtx">{esc(w["intro"])}</p>
</div></section>

<section class="tight"><div class="w">
  <div class="sticky">
    <div class="ph"><img src="{img_src(p["sticky"], 1)}" alt="Staalconstructie op locatie" loading="lazy"></div>
    <div class="tx">
      <h2>{esc(w["forEmployersLabel"])}</h2>
      <p>{esc(NL["contact"]["forEmployers"]["body"])}</p>
      {employer_steps}
      <a class="btn o" href="{link("cv-uploaden/#opdrachtgever", 1)}">{esc(NL["home"]["employerCta"]["button"])} <span class="arr">&rarr;</span></a>
    </div>
  </div>
</div></section>

<section><div class="w">
  <div class="head"><h2>{esc(w["forCandidates"]["title"])}</h2><a class="btn l" href="{link("vacatures/", 1)}">{esc(NL["nav"]["vacancies"])} <span class="arr">&rarr;</span></a></div>
  {candidate_steps}
</div></section>

<section class="dark tight">
  {band(img_src(p["band"], 1), "Kraanwerk in de haven")}
  <div class="w">
  <div class="lead">
    <h2>{esc(NL["uploadCv"]["employer"]["why"]["title"])}</h2>
    <div><p>{esc(NL["uploadCv"]["employer"]["intro"])}</p></div>
  </div>
  <div class="mt">{big_list(NL["uploadCv"]["employer"]["why"]["items"])}</div>
  </div>
</section>

<section><div class="w">
  <div class="head"><h2>Verder lezen</h2></div>
  {link_rows(cross)}
</div></section>

{gjil_block(1)}

{end_cta(1,
         (w["cta"]["title"], w["cta"]["body"], w["cta"]["contact"], "contact/"),
         (NL["home"]["cvUpload"]["title"],
          "Laat je gegevens achter, dan nemen wij contact op.",
          w["cta"]["uploadCv"], "cv-uploaden/"))}"""
    return doc(depth=1, title=NL["seo"]["wayWeWork"]["title"],
               description=NL["seo"]["wayWeWork"]["description"],
               body=body, active=None)


WA_SVG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.47 14.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.65.07-.3-.15-1.26-.46-2.4-1.48-.89-.79-1.49-1.77-1.66-2.07-.17-.3-.02-.46.13-.61.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.03-.52-.07-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48s1.07 2.88 1.21 3.08c.15.2 2.1 3.2 5.08 4.49.71.31 1.26.49 1.69.63.71.23 1.36.2 1.87.12.57-.09 1.76-.72 2.01-1.41.25-.7.25-1.29.17-1.41-.07-.13-.27-.2-.57-.35zM12.04 21.5h-.01a9.45 9.45 0 0 1-4.82-1.32l-.35-.21-3.58.94.96-3.49-.23-.36a9.43 9.43 0 0 1-1.45-5.03c0-5.22 4.25-9.47 9.48-9.47a9.4 9.4 0 0 1 6.7 2.78 9.41 9.41 0 0 1 2.77 6.7c0 5.23-4.25 9.46-9.47 9.46zm8.06-17.53A11.33 11.33 0 0 0 12.04.63C5.76.63.65 5.74.65 12.02c0 2 .52 3.96 1.52 5.69L.55 23.6l6.04-1.58a11.36 11.36 0 0 0 5.44 1.39h.01c6.28 0 11.39-5.11 11.39-11.39 0-3.04-1.18-5.9-3.33-8.05z"/></svg>'
TEL_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>'


def team_grid() -> str:
    """Teamkaarten uit data/team.ts, foto's van q4s.nl/team."""
    cards = []
    for member in TEAM:
        photo = (f'<img src="{TEAM_URL}{member["photo"]}" alt="{esc(member["name"])}" '
                 f'loading="lazy">') if member.get("photo") else ""
        links = ""
        if member.get("email"):
            links += f'<a href="mailto:{esc(member["email"])}">{esc(member["email"])}</a>'
        if member.get("whatsapp"):
            links += (f'<div class="pct"><a class="wa" href="https://wa.me/{esc(member["whatsapp"])}" target="_blank" rel="noopener" aria-label="WhatsApp {esc(member["name"])}">{WA_SVG}{esc(member["phone"])}</a>'
                      f'<a class="tel" href="tel:+{esc(member["whatsapp"])}" aria-label="Bel {esc(member["name"])}">{TEL_SVG}Bel</a></div>')
        cards.append(f'<div class="p">{photo}<h3>{esc(member["name"])}</h3>'
                     f'<span class="rl">{esc(member["role"])}</span>{links}</div>')
    return f'<div class="pgrid" data-story="swipe">{"".join(cards)}</div>'


# --------------------------------------------------------------------------
# taak 6: over ons
# --------------------------------------------------------------------------
def about_page() -> str:
    a = NL["about"]
    p = PHOTOS["over-ons"]
    story = "".join(f"<p>{esc(par)}</p>" for par in a["story"]["body"].split("\n\n"))
    values = "".join(
        f'<article class="kvp" style="--d:{i * 0.12:.2f}s"><img src="{img_src(f, 1)}" alt="{esc(alt)}" loading="lazy">'
        f'<span class="kvn">{i + 1:02d}</span><div class="kvt"><h3>{esc(item["title"])}</h3><p>{esc(item["desc"])}</p></div></article>'
        for i, (item, (f, alt)) in enumerate(zip(a["values"]["items"], p["values"])))

    body = f"""
{phero(img_src(p["hero"], 1), eyebrow=NL["nav"]["about"],
       title=esc(a["hero"]["title"]), sub=a["hero"]["subtitle"],
       alt="Haven van Rotterdam")}

<section class="oo"><div class="w">
  <div class="oh"><span class="mono">Wie we zijn</span><h2>{esc(a["story"]["title"])}</h2></div>
  <div class="oo-cols"><div class="story-tx">{story}</div>
    <dl class="oo-stats"><div><dt>10+</dt><dd>jaar in de techniek</dd></div><div><dt>800+</dt><dd>plaatsingen</dd></div><div><dt>150+</dt><dd>opdrachtgevers</dd></div></dl>
  </div>
</div></section>

<section class="oo soft"><div class="w">
  <div class="oh"><span class="mono">Waar we naartoe werken</span><h2>{esc(a["mission"]["title"])}</h2></div>
  <div class="oo-mv">
    <div><h3>{esc(a["mission"]["missionLabel"])}</h3><p>{esc(a["mission"]["mission"])}</p></div>
    <div><h3>{esc(a["mission"]["visionLabel"])}</h3><p>{esc(a["mission"]["vision"])}</p></div>
  </div>
</div></section>

<section class="dark kvs"><div class="w">
  <div class="oh"><span class="mono">Waar we voor staan</span><h2>{esc(a["values"]["title"])}</h2></div>
  <div class="kv" data-story>{values}</div>
</div></section>

<section class="oo tm"><div class="w">
  <div class="oh"><span class="mono">Het team</span><h2>{esc(a["teamGrid"]["title"])}</h2></div>
  {team_grid()}
  <a class="btn l tm-c" href="{link("contact/", 1)}">{esc(NL["nav"]["contact"])} <span class="arr">&rarr;</span></a>
</div></section>

<section class="tight">
  <div class="w"><p class="mono cl">{esc(NL["home"]["clients"]["label"])}</p></div>
  <div class="logos"><div class="track" id="track"></div></div>
</section>

{end_cta(1,
         (NL["home"]["employerCta"]["title"], NL["contact"]["forEmployers"]["body"],
          NL["home"]["employerCta"]["button"], "cv-uploaden/#opdrachtgever"),
         (NL["home"]["cvUpload"]["title"], NL["contact"]["forCandidates"]["body"],
          NL["home"]["cvUpload"]["button"], "cv-uploaden/"))}"""
    return doc(depth=1, title=NL["seo"]["about"]["title"],
               description=NL["seo"]["about"]["description"],
               body=body, active="over-ons/")


# --------------------------------------------------------------------------
# taak 7: nieuws
# --------------------------------------------------------------------------
def inline_md(text: str, depth: int = 2) -> str:
    """**vet** wordt <strong>, [anker](/pad) een interne link; de rest ge-escaped."""
    def a(m):
        href = art_href(m.group(2), depth)
        return f'<a href="{href}">{m.group(1)}</a>' if href else m.group(1)
    h = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(text))
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", a, h)


def render_article(content: str, title: str = "") -> str:
    """Alinea's; een regel '**kop**' wordt h2 (behalve de titel zelf), '- ' een lijst."""
    out = []
    for block in content.replace("\r", "").split("\n\n"):
        block = block.strip()
        head = re.match(r"\*\*([^*]+)\*\*(?:\n|$)", block)
        if head:
            if head.group(1) != title:
                out.append(f"<h2>{esc(head.group(1))}</h2>")
            block = block[head.end():].strip()
        if not block:
            continue
        if block.startswith("- "):
            items = "".join(f"<li>{inline_md(line[2:])}</li>"
                            for line in block.split("\n") if line.startswith("- "))
            out.append(f"<ul>{items}</ul>")
        else:
            out.append(f"<p>{inline_md(block)}</p>")
    return "".join(out)


def article_kicker(article: dict) -> str:
    cats = NL["news"]["categories"]
    return " · ".join([nl_date(article["date"]), cats[article["category"]],
                       article["readTime"]])


def article_photo(article: dict) -> str:
    return PHOTOS["nieuws"]["articles"][article["id"]]


def art_path(article: dict) -> str:
    return "nieuws/" + article["slug"] + "/"


# Links in artikeltekst gebruiken nog de routesleutels van de oude Next-site.
ART_LINKS = {"/services": "diensten/", "/vacancies": "vacatures/", "/upload-cv": "cv-uploaden/",
             "/contact": "contact/", "/way-we-work": "onze-aanpak/", "/about": "over-ons/",
             "/ndt": "ndt/", "/detachering": "diensten/detachering/", "/werving": "diensten/werving-en-selectie/",
             "/lassers": "diensten/lassers-inhuren/", "/qaqc": "diensten/qa-qc-inspecteur-inhuren/"}


def art_href(target: str, depth: int) -> str:
    if target.startswith("/news/"):
        hit = [a for a in NL["news"]["articles"] if a["id"] == target[6:]]
        return link(art_path(hit[0]), depth) if hit else ""
    return link(ART_LINKS[target], depth) if target in ART_LINKS else ""


def article_rows(articles, depth: int) -> str:
    rows = [(link(art_path(a), depth), article_kicker(a), a["title"],
             a["excerpt"].split(". ")[0] + ".", img_src(article_photo(a), depth))
            for a in articles]
    return link_rows(rows)


def news_page() -> str:
    n = NL["news"]
    p = PHOTOS["nieuws"]
    first, rest = n["articles"][0], n["articles"][1:]

    body = f"""
{phero(img_src(p["hero"], 1), eyebrow=n["hero"]["label"],
       title=esc(n["hero"]["title"]), sub=n["hero"]["subtitle"],
       alt="Petrochemische installatie bij avond")}

<section class="oo"><div class="w">
  <a class="feat" href="{link(art_path(first), 1)}">
    <img src="{img_src(article_photo(first), 1)}" alt="" loading="lazy">
    <div><span class="mono">{esc(article_kicker(first))}</span>
      <h2>{esc(first["title"])}</h2><p>{esc(first["excerpt"])}</p>
      <span class="go">{esc(n["readMore"])} <span class="arr">&rarr;</span></span></div>
  </a>
</div></section>

<section class="oo soft"><div class="w">
  <div class="oh"><span class="mono">Kennis &amp; nieuws</span><h2>{esc(n["moreArticles"])}</h2></div>
  <div class="gg g3" data-story>{"".join(
      f'<a class="ac" href="{link(art_path(a), 1)}"><div class="ai"><img src="{img_src(article_photo(a), 1)}" alt="" loading="lazy"></div>'
      f'<span class="mono">{esc(article_kicker(a))}</span><h3>{esc(a["title"])}</h3><p>{esc(a["excerpt"])}</p>'
      f'<span class="go">{esc(n["readMore"])} <span class="arr">&rarr;</span></span></a>' for a in rest)}</div>
</div></section>

{gjil_block(1)}

{end_cta(1,
         (NL["home"]["employerCta"]["title"], n["ctaBody"],
          NL["home"]["employerCta"]["button"], "cv-uploaden/#opdrachtgever"),
         (NL["home"]["cvUpload"]["title"], NL["contact"]["forCandidates"]["body"],
          NL["home"]["cvUpload"]["button"], "cv-uploaden/"))}"""
    return doc(depth=1, title=NL["seo"]["news"]["title"],
               description=NL["seo"]["news"]["description"],
               body=body, active="nieuws/")


def faq_block(faq) -> str:
    if not faq:
        return ""
    return f'<h2>{esc(NL["news"]["faqTitle"])}</h2><div class="faq">' + "".join(
        f'<details><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>' for f in faq) + "</div>"


def faq_ld(faq) -> dict:
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faq]}


def crumbs_ld(items) -> dict:
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": nm, "item": SITE + u} for i, (nm, u) in enumerate(items)]}


def service_ld(name: str, description: str, path: str, faq, crumbs) -> str:
    return ld_json({"@context": "https://schema.org", "@graph": [
        {"@type": "Service", "name": name, "description": description, "url": SITE + path,
         "provider": {"@type": "EmploymentAgency", "@id": ORG_ID, "name": "Q4S", "url": SITE},
         "areaServed": ["NL", "BE", "DE"]}, crumbs_ld(crumbs), faq_ld(faq)]})


def article_ld(article: dict) -> str:
    """BlogPosting + kruimelpad (+ FAQPage) als één JSON-LD-graph."""
    url = SITE + art_path(article)
    words = len(re.sub(r"[*\[\]()/#-]", " ", article["content"]).split())
    graph = [{"@type": "BlogPosting", "@id": url + "#artikel", "headline": article["title"],
              "description": article.get("metaDescription") or article["excerpt"],
              "image": SITE + "pimg/" + article_photo(article) + ".webp",
              "datePublished": article["date"], "dateModified": article.get("updated") or article["date"],
              "inLanguage": "nl", "wordCount": words, "mainEntityOfPage": url,
              "articleSection": NL["news"]["categories"][article["category"]],
              "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}},
             crumbs_ld([("Home", ""), ("Nieuws", "nieuws/"), (article["title"], art_path(article))])]
    if article.get("faq"):
        graph.append(faq_ld(article["faq"]))
    return ld_json({"@context": "https://schema.org", "@graph": graph})


def article_page(article: dict) -> str:
    n = NL["news"]
    faq_html = faq_block(article.get("faq"))
    p = PHOTOS["nieuws"]
    linked = re.findall(r"\(/news/(\d+)\)", article["content"])
    others = [a for a in n["articles"] if a["id"] != article["id"]]
    related = sorted(others, key=lambda a: (a["id"] not in linked,
                                            a["category"] != article["category"]))[:3]
    cats = n["categories"]

    body = f"""
{phero(img_src(article_photo(article), 2), eyebrow=cats[article["category"]],
       title=esc(article["title"]),
       meta=[n["publishedOn"] + " " + nl_date(article["date"]),
             "Bijgewerkt " + nl_date(article.get("updated") or article["date"]), article["readTime"]],
       alt="")}

<section><div class="w">
  <div class="aside">
    <div class="prose">{render_article(article["content"], article["title"])}{faq_html}</div>
    <div class="card">
      <h3>{esc(n["ctaTitle"])}</h3>
      <p>{esc(n["ctaBody"])}</p>
      <dl><dt>{esc(n["publishedOn"])}</dt><dd>{esc(nl_date(article["date"]))}</dd>
        <dt>Bijgewerkt</dt><dd>{esc(nl_date(article.get("updated") or article["date"]))}</dd>
        <dt>Categorie</dt><dd>{esc(cats[article["category"]])}</dd>
        <dt>Leestijd</dt><dd>{esc(article["readTime"])}</dd></dl>
      <a class="btn o" href="{link("contact/", 2)}">{esc(n["ctaLink"])} <span class="arr">&rarr;</span></a>
      <a class="btn l" href="{link("nieuws/", 2)}">{esc(n["allArticles"])}</a>
    </div>
  </div>
</div></section>

<section class="dark tight">
  {band(img_src(p["band"], 2), "Technisch werk op locatie")}
  <div class="w">
  <div class="lead">
    <h2>{esc(NL["uploadCv"]["why"]["title"])}</h2>
    <div>{big_list(NL["uploadCv"]["why"]["items"])}
      <div class="mt"><a class="btn o" href="{link("cv-uploaden/", 2)}">{esc(NL["home"]["cvUpload"]["button"])} <span class="arr">&rarr;</span></a></div>
    </div>
  </div>
  </div>
</section>

<section><div class="w">
  <div class="head"><h2>{esc(n["moreArticles"])}</h2><a class="btn l" href="{link("nieuws/", 2)}">{esc(n["allArticles"])} <span class="arr">&rarr;</span></a></div>
  {article_rows(related, 2)}
</div></section>

{gjil_block(2)}

{end_cta(2,
         (NL["home"]["employerCta"]["title"], n["ctaBody"],
          NL["home"]["employerCta"]["button"], "cv-uploaden/#opdrachtgever"),
         (NL["home"]["cvUpload"]["title"], NL["contact"]["forCandidates"]["body"],
          NL["home"]["cvUpload"]["button"], "cv-uploaden/"))}"""
    return doc(depth=2, title=f'{article["title"]} | Q4S',
               description=article.get("metaDescription") or article["excerpt"][:158],
               body=body, active="nieuws/", head_extra=article_ld(article))


# --------------------------------------------------------------------------
# taak 8: contact
# --------------------------------------------------------------------------
MAPS = ("https://www.google.com/maps/search/?api=1&amp;"
        "query=Driemanssteeweg+412,+3084+CB+Rotterdam")
MAP_EMBED = ("https://maps.google.com/maps?q=Driemanssteeweg+412,+3084+CB+Rotterdam"
             "&amp;z=15&amp;hl=nl&amp;output=embed")
# ponytail: Cloudflare's officiele test-sitekey (altijd geldig, op elk domein). Voor q4s.nl
# een echte sitekey + secret uit het Cloudflare-dashboard; de server moet het token verifieren.
TURNSTILE_KEY = "0x4AAAAAAD_BIo7urtmRIXaY" if LIVE else "1x00000000000000000000AA"  # publieke sitekey


def field(name: str, label: str, *, kind: str = "text", required: bool = True,
          options=None, note: str = "", full: bool = False,
          attrs: str = "", field_id: str = "") -> str:
    ident = field_id or "f-" + name
    cls = "f full" if full else "f"
    req = " required" if required else ""
    if options is not None:
        inner = "".join(f"<option>{esc(o)}</option>" for o in options)
        control = f'<select id="{ident}" name="{name}"{req}>{inner}</select>'
    elif kind == "textarea":
        control = f'<textarea id="{ident}" name="{name}"{req}></textarea>'
    elif kind == "file":
        return (f'<div class="{cls}"><span class="flab">{esc(label)}</span>'
                f'<label class="drop sm" for="{ident}"><input id="{ident}" name="{name}" type="file" accept=".pdf,.doc,.docx"{req}>'
                f'<span class="drop-i" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 16V4m0 0-5 5m5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg></span>'
                f'<b>Kies een bestand</b><small>of sleep het hierheen{" · " + esc(note) if note else ""}</small><span class="drop-f"></span></label></div>')
    else:
        control = f'<input id="{ident}" name="{name}" type="{kind}"{req}{attrs}>'
    hint = f"<small>{esc(note)}</small>" if note else ""
    return (f'<div class="{cls}"><label for="{ident}">{esc(label)}</label>'
            f"{control}{hint}</div>")


def contact_page() -> str:
    """Strak: geen foto's. Formulier links, gegevens + kaart rechts, direct-lijnen eronder."""
    c = NL["contact"]
    f = c["form"]
    d = c["details"]
    team_rows = "".join(
        f'<div class="cline"><b>{esc(m["name"])}</b><span>{esc(m["role"])}</span>'
        f'<a href="tel:+{esc(m["whatsapp"])}">{esc(m["phone"])}</a>'
        f'<a href="mailto:{esc(m["email"])}">{esc(m["email"])}</a></div>' for m in TEAM)

    body = f"""
<header class="chead"><div class="w">
  <span class="mono">{esc(NL["nav"]["contact"])}</span>
  <h1>{esc(c["hero"]["title"])}</h1>
  <p>{esc(c["hero"]["subtitle"])}</p>
</div></header>

<section class="cmain"><div class="w cgrid">
  <div class="cform">
    <h2>{esc(f["title"])}</h2>
    <form class="form" data-preview data-api="contact" data-ok="Bedankt, je bericht is verstuurd. We nemen zo snel mogelijk contact met je op.">
      {field("naam", f["name"])}
      {field("email", f["email"], kind="email")}
      {field("telefoon", "Telefoonnummer (optioneel)", kind="tel", required=False)}
      {field("bedrijf", "Bedrijf (optioneel)", required=False)}
      {field("onderwerp", f["subject"], options=f["subjects"], full=True)}
      {field("bericht", f["message"], kind="textarea", full=True)}
      <button class="btn o" type="submit">{esc(f["submit"])} <span class="arr">&rarr;</span></button>
      {preview_note("https://www.q4s.nl/nl/contact")}
    </form>
  </div>
  <aside class="cside">
    <h2>{esc(d["title"])}</h2>
    <dl class="cdl">
      <dt>Adres</dt><dd>{esc(d["address"])}</dd>
      <dt>E-mail</dt><dd><a href="mailto:{esc(d["email"])}">{esc(d["email"])}</a></dd>
      <dt>Telefoon</dt><dd><a href="tel:+31857826818">{esc(d["phone"])}</a></dd>
      <dt>KvK</dt><dd>{esc(d["kvk"].split(": ")[1])}</dd>
      <dt>BTW</dt><dd>{esc(d["btw"].split(": ")[1])}</dd>
    </dl>
    <div class="cmap" data-map="{MAP_EMBED}"><button type="button" class="cmap-ok"><b>Kaart laden</b><small>Google Maps plaatst cookies. <a href="{link("cookies/", 1)}">Meer info</a></small></button></div>
    <a class="btn l" href="{MAPS}" target="_blank" rel="noopener">Route plannen <span class="arr">&rarr;</span></a>
  </aside>
</div></section>

<section class="tight"><div class="w">
  <div class="head"><h2>{esc(NL["uploadCv"]["callTitle"])}</h2></div>
  <div class="clines">{team_rows}</div>
</div></section>

{end_cta(1,
         (NL["home"]["employerCta"]["title"], c["forEmployers"]["body"],
          NL["home"]["employerCta"]["button"], "cv-uploaden/#opdrachtgever"),
         (NL["home"]["cvUpload"]["title"], c["forCandidates"]["body"],
          NL["home"]["cvUpload"]["button"], "cv-uploaden/"))}"""
    return doc(depth=1, title=NL["seo"]["contact"]["title"],
               description=NL["seo"]["contact"]["description"],
               body=body, active="contact/")


# --------------------------------------------------------------------------
# taak 9: CV uploaden
# --------------------------------------------------------------------------
def upload_page() -> str:
    u = NL["uploadCv"]
    f = u["form"]
    e = u["employer"]
    ef = e["form"]
    p = PHOTOS["cv-uploaden"]
    chk = lambda name, opts: "".join(
        f'<label class="chip-ck"><input type="checkbox" name="{name}" value="{esc(o)}"><span>{esc(o)}</span></label>' for o in opts)
    steps = ["Over jou", "Je cv"]
    prog = "".join(f'<li{" class=on" if i == 0 else ""}><span>{i + 1}</span>{t}</li>' for i, t in enumerate(steps))
    why_c = "".join(f'<div><span class="gn">{i + 1:02d}</span><p>{esc(x)}</p></div>' for i, x in enumerate(u["why"]["items"]))

    body = f"""
{phero(img_src(p["hero"], 1), eyebrow=u["heroEyebrow"],
       title=esc(u["hero"]["title"]), sub=u["hero"]["subtitle"],
       alt="Lasser aan het werk")}

<section class="oo"><div class="w wz-w">
  <div class="tabs" id="tabs" role="tablist">
    <button type="button" role="tab" aria-selected="true">{esc(u["tabs"]["candidate"])}</button>
    <button type="button" role="tab" aria-selected="false">{esc(u["tabs"]["employer"])}</button>
  </div>

  <div data-pane>
    <div class="oh"><span class="mono">In twee korte stappen</span><h2>{esc(u["candidateTitle"])}</h2><p class="oh-p">Duurt een paar minuten. Hoe beter we je kennen, hoe beter de opdracht die we voor je vinden.</p></div>
    <form class="wz" id="wz" data-preview data-api="submit-cv" novalidate>
      <ol class="wz-prog">{prog}</ol>
      <div class="wz-bar"><i></i></div>

      <fieldset data-step>
        <legend>Over jou</legend>
        <p class="prefill" id="prefill" hidden>{esc(f["applyingFor"])}: <b></b><input id="f-vacature" name="vacature" type="hidden"></p>
        <div class="form">
          {field("voornaam", f["firstName"], attrs=' autocomplete="given-name"')}
          {field("achternaam", f["lastName"], attrs=' autocomplete="family-name"')}
          {field("email", f["email"], kind="email", attrs=' autocomplete="email"')}
          {field("telefoon", f["phone"], kind="tel", attrs=' autocomplete="tel"')}
          {field("woonplaats", "Woonplaats", attrs=' autocomplete="address-level2"')}
          {field("beschikbaarheid", f["availability"], options=["Kies wanneer je kunt starten", "Direct beschikbaar", "Binnen 1 maand", "Binnen 3 maanden", "Later"])}
        </div>
      </fieldset>

      <fieldset data-step hidden>
        <legend>Je cv</legend>
        <label class="drop" for="f-cv"><input id="f-cv" name="cv" type="file" accept=".pdf,.doc,.docx" required>
          <span class="drop-i" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 16V4m0 0-5 5m5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg></span>
          <b>Upload je cv</b><small>Klik om te kiezen of sleep het bestand hierheen · PDF of Word, max. 10 MB</small><span class="drop-f"></span></label>
        <div class="form">
          {field("linkedin", "LinkedIn-profiel (optioneel)", kind="url", required=False)}
          {field("bericht", f["message"], kind="textarea", required=False, full=True)}
        </div>
        <div class="wz-sum" id="wz-sum"></div>
        <label class="wz-ok"><input type="checkbox" name="akkoord" required> Ik geef Q4S toestemming mijn gegevens te bewaren om mij te bemiddelen naar werk.</label>
        <button class="btn o" type="submit">{esc(f["submit"])} <span class="arr">&rarr;</span></button>
      </fieldset>

      <div class="wz-nav"><button type="button" class="btn l" data-prev hidden>&larr; Terug</button><button type="button" class="btn o" data-next>Volgende <span class="arr">&rarr;</span></button></div>

      <div class="wz-done" hidden>
        <span class="mono">Ontvangen</span>
        <h3>Bedankt<span data-name></span>! Zo gaat het verder:</h3>
        <ol><li><b>We lezen je cv</b>en kijken welke projecten bij je vak en wensen passen.</li>
          <li><b>Een recruiter belt je</b>voor een kort kennismakingsgesprek.</li>
          <li><b>Jij beslist</b>welke opdracht je aanneemt.</li></ol>
        <a class="btn l" href="{link("vacatures/", 1)}">Bekijk alvast de vacatures <span class="arr">&rarr;</span></a>
      </div>
      {preview_note("https://www.q4s.nl/nl/cv-uploaden")}
    </form>
  </div>

  <div data-pane id="opdrachtgever" hidden>
    <div class="oh"><span class="mono">Voor opdrachtgevers</span><h2>{esc(e["title"])}</h2><p class="oh-p">{esc(e["intro"])}</p></div>
    <form class="form" data-preview data-api="submit-assignment" data-ok="Bedankt, uw aanvraag is ontvangen. We nemen zo snel mogelijk contact met u op.">
      {field("og-voornaam", ef["firstName"])}
      {field("og-achternaam", ef["lastName"])}
      {field("og-bedrijf", ef["company"])}
      {field("og-email", ef["email"], kind="email")}
      {field("og-telefoon", ef["phone"], kind="tel")}
      {field("og-sector", ef["sector"], options=ef["sectors"])}
      {field("og-aanvraag", ef["request"], kind="textarea", full=True)}
      {field("og-bestand", ef["fileUpload"], kind="file", required=False,
             note=ef["fileUploadDesc"], full=True)}
      <button class="btn o" type="submit">{esc(ef["submit"])} <span class="arr">&rarr;</span></button>
      {preview_note("https://www.q4s.nl/nl/cv-uploaden#opdrachtgever")}
    </form>
  </div>
</div></section>

<section class="oo soft"><div class="w">
  <div class="oh"><span class="mono">Waarom Q4S</span><h2>{esc(u["why"]["title"])}</h2></div>
  <div class="gl g4">{why_c}</div>
</div></section>

{gjil_block(1)}

{end_cta(1,
         (NL["vacancies"]["hero"]["title"],
          "Bekijk alle openstaande posities en opdrachten.",
          NL["vacancies"]["detail"]["allVacanciesBtn"], "vacatures/"),
         (NL["home"]["employerCta"]["title"], e["intro"].split(". ")[0] + ".",
          NL["home"]["employerCta"]["button"], "contact/"))}"""
    return doc(depth=1, title=NL["seo"]["uploadCv"]["title"],
               description=NL["seo"]["uploadCv"]["description"],
               body=body, active=None)


# --------------------------------------------------------------------------
# pagina's
# --------------------------------------------------------------------------
UPDATED = "21 december 2026"
CO = "Q4S B.V., Driemanssteeweg 412, 3084 CB Rotterdam · KvK 69073287 · info@q4s.nl · +31 (0) 85 782 6818"

LEGAL = {
"privacy": ("Privacybeleid", "Hoe Q4S omgaat met je persoonsgegevens: welke gegevens, waarom, hoe lang en wat je rechten zijn.", [
 ("Wie we zijn", ["Q4S B.V. is een technisch uitzend- en detacheringsbureau. Wij zijn verwerkingsverantwoordelijke voor de persoonsgegevens die we via deze website en in onze bemiddeling verwerken.", CO]),
 ("Welke gegevens we verwerken", [
   "<b>Kandidaten:</b> naam, e-mailadres, telefoonnummer, woonplaats, cv, vak, werkervaring, certificaten, beschikbaarheid, werkwensen, LinkedIn-profiel en wat je ons zelf in een bericht vertelt.",
   "<b>Opdrachtgevers:</b> naam, bedrijfsnaam, zakelijke contactgegevens en de inhoud van je aanvraag.",
   "<b>Nieuwsbrief en vacature-alerts:</b> je e-mailadres en je keuzes.",
   "<b>Websitebezoek:</b> geanonimiseerde bezoekstatistieken zonder cookies en technische gegevens die nodig zijn om de site veilig te laten werken (zoals de spamcontrole op formulieren).",
   "We vragen niet om bijzondere persoonsgegevens. Een kopie van je identiteitsbewijs of je BSN verwerken we pas als je bij ons in dienst gaat of via ons gaat werken, omdat de wet dat dan verplicht."]),
 ("Waarom en op welke grondslag", [
   "<b>Bemiddeling naar werk</b>: om je te koppelen aan passende opdrachten en contact met je op te nemen. Grondslag: jouw verzoek en ons gerechtvaardigd belang; voor het langer bewaren van je cv vragen we je toestemming.",
   "<b>Uitzenden en detacheren</b>: arbeids- en opdrachtovereenkomsten, loonadministratie en wettelijke controles. Grondslag: uitvoering van de overeenkomst en wettelijke verplichtingen.",
   "<b>Contact met opdrachtgevers</b>: aanvragen beantwoorden en offertes maken. Grondslag: gerechtvaardigd belang en (pre)contractuele verplichtingen.",
   "<b>Nieuwsbrief en vacature-alerts</b>: alleen met je toestemming. Afmelden kan altijd via de link in elke e-mail."]),
 ("Hoe lang we gegevens bewaren", [
   "Sollicitatie- en inschrijfgegevens bewaren we tot 4 weken na afloop van de procedure. Met jouw toestemming bewaren we je profiel en cv maximaal 2 jaar, zodat we je kunnen benaderen voor nieuwe opdrachten.",
   "Gegevens van medewerkers en opdrachtgevers bewaren we zolang de wet dat voorschrijft, bijvoorbeeld 7 jaar voor de fiscale administratie en 5 jaar na einde dienstverband voor een kopie van het identiteitsbewijs.",
   "Na afloop van de bewaartermijn verwijderen of anonimiseren we je gegevens."]),
 ("Met wie we gegevens delen", [
   "We delen je profiel alleen met een opdrachtgever als jij daar vooraf mee instemt. We verkopen nooit gegevens.",
   "We werken met zorgvuldig gekozen dienstverleners (verwerkers) voor hosting, e-mail, beveiliging en onze kandidatendatabase. Met hen hebben we afspraken gemaakt over beveiliging en geheimhouding. Gegevens worden zoveel mogelijk binnen de Europese Economische Ruimte opgeslagen; waar dat niet zo is, gelden passende waarborgen zoals de standaardcontractbepalingen van de Europese Commissie.",
   "Waar de wet dat verplicht, verstrekken we gegevens aan overheidsinstanties zoals de Belastingdienst."]),
 ("Beveiliging", ["We beveiligen je gegevens met passende technische en organisatorische maatregelen, waaronder versleutelde verbindingen (HTTPS), toegangsbeheer op basis van functie en spambeveiliging op alle formulieren."]),
 ("Jouw rechten", [
   "Je hebt het recht om je gegevens in te zien, te laten corrigeren of verwijderen, de verwerking te laten beperken, bezwaar te maken en je gegevens over te laten dragen. Gegeven toestemming kun je altijd intrekken.",
   "Stuur je verzoek naar <a href=\"mailto:info@q4s.nl\">info@q4s.nl</a>. We reageren binnen een maand.",
   "Ben je niet tevreden over hoe we met je gegevens omgaan? Dan kun je een klacht indienen bij de <a href=\"https://www.autoriteitpersoonsgegevens.nl\" target=\"_blank\" rel=\"noopener\">Autoriteit Persoonsgegevens</a>."]),
 ("Cookies", ["Lees in ons <a href=\"../cookies/\">cookiebeleid</a> welke cookies en vergelijkbare technieken deze website gebruikt."]),
 ("Wijzigingen", [f"We kunnen dit privacybeleid aanpassen. De nieuwste versie staat altijd op deze pagina. Laatst bijgewerkt: {UPDATED}."]),
]),
"cookies": ("Cookiebeleid", "Welke cookies en vergelijkbare technieken q4s.nl gebruikt en hoe je ze beheert.", [
 ("Kort gezegd", ["Deze website plaatst geen tracking- of advertentiecookies. We gebruiken alleen wat nodig is om de site te laten werken en meten bezoeken zonder cookies. Daarom tonen we geen cookiemelding.",
   "Alleen de Google-kaart op de contactpagina plaatst cookies van Google. Die kaart laadt pas als jij daar zelf op klikt."]),
 ("Wat we gebruiken", ["<table class=\"lg-t\"><thead><tr><th>Wat</th><th>Doel</th><th>Soort</th><th>Bewaartijd</th></tr></thead><tbody>"
   "<tr><td>Introductie-animatie (sessionStorage)</td><td>Onthoudt dat je de openingsanimatie al hebt gezien</td><td>Functioneel</td><td>Tot je het tabblad sluit</td></tr>"
   "<tr><td>Kaartkeuze (localStorage)</td><td>Onthoudt dat je de Google-kaart wilt laden</td><td>Functioneel</td><td>Tot je het wist in je browser</td></tr>"
   "<tr><td>Cloudflare Turnstile</td><td>Beschermt formulieren tegen spam en bots</td><td>Functioneel / beveiliging</td><td>Sessie</td></tr>"
   "<tr><td>Vercel Web Analytics</td><td>Anonieme bezoekstatistieken, zonder cookies en zonder persoonsgegevens</td><td>Analytisch (cookieloos)</td><td>n.v.t.</td></tr>"
   "<tr><td>Google Maps (alleen na klik)</td><td>Toont onze locatie op de kaart</td><td>Derde partij</td><td>Volgens <a href=\"https://policies.google.com/technologies/cookies\" target=\"_blank\" rel=\"noopener\">Google</a></td></tr>"
   "</tbody></table>"]),
 ("Externe diensten", ["Onze lettertypen staan op onze eigen server. Daarvoor gaan er geen gegevens naar Google.",
   "Links naar LinkedIn, Instagram en WhatsApp openen de betreffende dienst. Op hun eigen site gelden hun eigen cookieregels."]),
 ("Cookies beheren", ["Je kunt cookies en opgeslagen sitegegevens altijd verwijderen of blokkeren via de instellingen van je browser. De website blijft dan gewoon werken; alleen de kaart vraagt opnieuw om toestemming."]),
 ("Vragen", [f"Neem contact op via <a href=\"mailto:info@q4s.nl\">info@q4s.nl</a>. Zie ook ons <a href=\"../privacy/\">privacybeleid</a>. Laatst bijgewerkt: {UPDATED}."]),
]),
"algemene-voorwaarden": ("Algemene voorwaarden", "De voorwaarden voor het gebruik van q4s.nl en voor de dienstverlening van Q4S B.V.", [
 ("1. Toepasselijkheid", ["Deze voorwaarden gelden voor het gebruik van de website q4s.nl en voor alle offertes, opdrachten en overeenkomsten van Q4S B.V. (KvK 69073287), tenzij schriftelijk anders is afgesproken.",
   "Voor uitzenden, detacheren en werving &amp; selectie gelden daarnaast de leveringsvoorwaarden en tarieven die Q4S met de offerte of opdrachtbevestiging meestuurt. Bij strijdigheid gaan die specifieke afspraken voor.",
   "Algemene voorwaarden van een opdrachtgever zijn niet van toepassing, tenzij Q4S die schriftelijk heeft aanvaard."]),
 ("2. Offertes en opdrachten", ["Alle offertes zijn vrijblijvend en 30 dagen geldig. Een opdracht komt tot stand door schriftelijke bevestiging van Q4S of doordat Q4S met de uitvoering begint.",
   "Q4S spant zich in om geschikte vakmensen te leveren, maar geeft geen garantie op het resultaat van een werving, tenzij uitdrukkelijk anders afgesproken."]),
 ("3. Uitzenden en detacheren", ["Op uitgeleende medewerkers is de toepasselijke cao voor uitzendkrachten van toepassing. De opdrachtgever informeert Q4S tijdig en volledig over de functie, de werkzaamheden, de werktijden en de beloning die volgens de inlenersbeloning geldt.",
   "De opdrachtgever zorgt voor een veilige werkplek, geeft de benodigde veiligheidsinstructies en verstrekt waar nodig de persoonlijke beschermingsmiddelen, zoals de Arbowet voorschrijft. Bedrijfsongevallen meldt de opdrachtgever direct aan Q4S.",
   "Wil de opdrachtgever een via Q4S voorgestelde of ingezette kandidaat binnen 12 maanden zelf in dienst nemen of op een andere manier inzetten, dan is een redelijke vergoeding verschuldigd volgens de opdrachtbevestiging."]),
 ("4. Tarieven en betaling", ["Alle tarieven zijn exclusief btw. Facturen worden betaald binnen de termijn op de factuur, standaard 14 dagen.",
   "Bij te late betaling is de opdrachtgever de wettelijke handelsrente en redelijke incassokosten verschuldigd."]),
 ("5. Aansprakelijkheid", ["De aansprakelijkheid van Q4S is beperkt tot het bedrag dat de verzekering van Q4S in het betreffende geval uitkeert, of, als die niet uitkeert, tot het factuurbedrag van de opdracht over de laatste drie maanden.",
   "Q4S is niet aansprakelijk voor indirecte schade, zoals gevolgschade of gederfde winst, en niet voor schade die een medewerker onder leiding en toezicht van de opdrachtgever veroorzaakt.",
   "Deze beperkingen gelden niet bij opzet of bewuste roekeloosheid van Q4S."]),
 ("6. Geheimhouding en privacy", ["Partijen houden vertrouwelijke informatie van elkaar geheim. Persoonsgegevens verwerkt Q4S volgens de AVG en ons <a href=\"../privacy/\">privacybeleid</a>."]),
 ("7. Gebruik van de website", ["De informatie op q4s.nl is met zorg samengesteld, maar kan onvolledig of verouderd zijn. Vacatures zijn onder voorbehoud en kunnen zonder bericht vervallen.",
   "Teksten, foto's, logo's en vormgeving op deze website zijn eigendom van Q4S of haar licentiegevers en mogen niet zonder toestemming worden overgenomen.",
   "Je mag via de formulieren geen onjuiste gegevens of gegevens van anderen insturen zonder hun toestemming."]),
 ("8. Toepasselijk recht", ["Op deze voorwaarden en alle overeenkomsten is Nederlands recht van toepassing. Geschillen worden voorgelegd aan de bevoegde rechter in het arrondissement Rotterdam.",
   f"Vragen over deze voorwaarden? Mail naar <a href=\"mailto:info@q4s.nl\">info@q4s.nl</a>. Laatst bijgewerkt: {UPDATED}."]),
]),
}


def legal_page(key: str) -> str:
    title, desc, secs = LEGAL[key]
    toc = "".join(f'<li><a href="#s{i}">{esc(h)}</a></li>' for i, (h, _) in enumerate(secs))
    body_secs = "".join(f'<section id="s{i}"><h2>{esc(h)}</h2>' + "".join(
        p if p.startswith("<table") else f"<p>{p}</p>" for p in ps) + "</section>" for i, (h, ps) in enumerate(secs))
    body = f"""
<header class="lg-h"><div class="w"><span class="mono">Juridisch</span><h1>{esc(title)}</h1><p>{esc(desc)}</p><p class="lg-u">Laatst bijgewerkt: {UPDATED}</p></div></header>
<section class="oo lg"><div class="w lg-g">
  <div class="lg-toc" role="navigation" aria-label="Inhoud"><span class="mono">Inhoud</span><ol>{toc}</ol>
    <div class="lg-x">{"".join(f'<a href="{link(k + "/", 1)}"{" aria-current=page" if k == key else ""}>{esc(LEGAL[k][0])}</a>' for k in LEGAL)}</div></div>
  <div class="prose lg-b">{body_secs}</div>
</div></section>
"""
    return doc(depth=1, title=f"{title} | Q4S", description=desc, body=body)


def pages() -> dict[str, str]:
    """pad -> html. Eén bron voor build.py en check.py."""
    out = {"index.html": home(), "vacatures/index.html": vacancies_page(),
           "diensten/index.html": services_page(),
           "ndt/index.html": ndt_page(),
           **{d["slug"] + "index.html": service_detail(d) for d in DP["pages"]},
           "onze-aanpak/index.html": approach_page(),
           "over-ons/index.html": about_page(),
           "nieuws/index.html": news_page(),
           "contact/index.html": contact_page(),
           "cv-uploaden/index.html": upload_page()}
    for k in LEGAL:
        out[k + "/index.html"] = legal_page(k)
    for article in NL["news"]["articles"]:
        out[art_path(article) + "index.html"] = article_page(article)
    for vacancy in VAC:
        out[f'vacatures/{vacancy["slug"]}/index.html'] = vacancy_page(vacancy)
    return out


def page_paths() -> list[str]:
    return sorted(pages())


# --------------------------------------------------------------------------
# assets
# --------------------------------------------------------------------------
def write_assets() -> None:
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "assets/site.css").write_text(SHARED_CSS, "utf8", newline="\n")
    js = SHARED_JS.replace("__VACT__", json.dumps(
        {v["slug"]: v["title"] for v in VAC}, ensure_ascii=False))
    (OUT / "assets/site.js").write_text(js, "utf8", newline="\n")


# --------------------------------------------------------------------------
# Vertalingen: EN/DE-kopie van elke pagina onder /en/ en /de/. Teksten komen uit
# data/i18n/<taal>.json (NL-tekst -> vertaling). Ontbrekende teksten blijven
# Nederlands en komen in data/i18n/todo-<taal>.json om te laten vertalen.
# --------------------------------------------------------------------------
LANGS = {"en": "English", "de": "Deutsch"}
JS_TEXT = ["Maak een keuze", "Kies vacature-alerts of de nieuwsbrief.",
           "Versturen lukte niet. Probeer het opnieuw of mail naar info@q4s.nl.",
           "Naam", "Beschikbaar", "Werkvorm", "Werkgebied"]
_TXT = re.compile(r">([^<>]*[A-Za-zÀ-ÿ][^<>]*)<")
_ATTR = re.compile(r'\b(alt|placeholder|title|aria-label|data-ok)="([^"]*[A-Za-zÀ-ÿ][^"]*)"')
_META = re.compile(r'(<meta (?:name="description"|property="og:(?:title|description)") content=")([^"]*)(")')
_CODE = re.compile(r"<(script|style)\b.*?</\1>", re.S)
_ASSET = re.compile(r'((?:src|href|poster)="|url\()((?:\.\./)*)(assets/|pimg/|media/|hero\.jpg)')


def lang_menu(page: str, cur: str) -> str:
    d = page[:-len("index.html")]
    opts = [("nl", "NL", "Nederlands", d)] + [(l, l.upper(), n, f"{l}/{d}") for l, n in LANGS.items()]
    return '<div class="langm">' + "".join(
        f'<a aria-current="true"><b>{c}</b>{n}</a>' if l == cur else
        f'<a href="/{p}" hreflang="{l}"><b>{c}</b>{n}</a>' for l, c, n, p in opts) + "</div>"


def alternates(page: str) -> str:
    d = page[:-len("index.html")]
    return "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{p}">' for l, p in
                   [("nl", d), ("en", f"en/{d}"), ("de", f"de/{d}"), ("x-default", d)]) + "\n"


OG_LOCALE = {"en": "en_GB", "de": "de_DE"}


def ld_translate(blob: str, tr: dict, lang: str, url: str) -> str:
    """Teksten in JSON-LD die ook zichtbaar op de pagina staan, mee vertalen."""
    def walk(o):
        if isinstance(o, dict):
            return {k: (lang if k == "inLanguage" and v == "nl" else
                        SITE + lang + "/" + v[len(SITE):] if isinstance(v, str) and (v == url or v.startswith(url + "#"))
                        and v != ORG_ID else walk(v))
                    for k, v in o.items()}
        if isinstance(o, list):
            return [walk(x) for x in o]
        if isinstance(o, str) and esc(o.strip()) in tr:
            return html.unescape(tr[esc(o.strip())])
        return o
    return json.dumps(walk(json.loads(blob.replace("<\\/", "</"))), ensure_ascii=False).replace("</", "<\\/")


def translate(markup: str, page: str, lang: str, tr: dict, todo: dict) -> str:
    def t(x: str) -> str:
        k = x.strip()
        if not k or not re.search(r"[A-Za-zÀ-ÿ]{2}", k):
            return x
        if k not in tr:
            todo.setdefault(k, None)
            return x
        return x.replace(k, tr[k])
    code: list[str] = []
    def keep(m):
        code.append(m.group(0))
        return f"\0{len(code) - 1}\0"
    h = _CODE.sub(keep, markup)
    h = _TXT.sub(lambda m: ">" + t(m.group(1)) + "<", h)
    h = _ATTR.sub(lambda m: f'{m.group(1)}="{t(m.group(2))}"', h)
    h = _META.sub(lambda m: m.group(1) + t(m.group(2)) + m.group(3), h)
    h = re.sub("\0(\\d+)\0", lambda m: code[int(m.group(1))], h)
    url = SITE + page[:-len("index.html")]
    h = h.replace(f'rel="canonical" href="{url}"', f'rel="canonical" href="{SITE}{lang}/{url[len(SITE):]}"')
    h = h.replace(f'og:url" content="{url}"', f'og:url" content="{SITE}{lang}/{url[len(SITE):]}"')
    h = h.replace('og:locale" content="nl_NL"', f'og:locale" content="{OG_LOCALE[lang]}"')
    h = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)',
               lambda m: m.group(1) + ld_translate(m.group(2), tr, lang, url) + m.group(3), h, flags=re.S)
    h = _ASSET.sub(lambda m: m.group(1) + "../" + m.group(2) + m.group(3), h)
    h = h.replace("assets/site.js", f"assets/site.{lang}.js")
    h = h.replace('<html lang="nl">', f'<html lang="{lang}">').replace('data-language="nl"', f'data-language="{lang}"')
    h = re.sub(r"(</svg>)<span>NL</span>(</summary>)", rf"\1<span>{lang.upper()}</span>\2", h, count=1)
    return re.sub(r'<div class="langm">.*?</div>', lang_menu(page, lang), h, count=1)


def write_sitemap(pages_: dict) -> None:
    """sitemap.xml: elke NL-pagina met hreflang-alternatieven en (bij artikelen) lastmod."""
    mod = {art_path(a) + "index.html": a.get("updated") or a["date"] for a in NL["news"]["articles"]}
    rows = []
    for p in sorted(pages_):
        d = p[:-len("index.html")]
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{u}"/>' for l, u in
                       [("nl", d), ("en", f"en/{d}"), ("de", f"de/{d}"), ("x-default", d)])
        lm = f"<lastmod>{mod[p]}</lastmod>" if p in mod else ""
        rows += [f"<url><loc>{SITE}{u}</loc>{lm}{alts}</url>" for u in (d, f"en/{d}", f"de/{d}")]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n", "utf8", newline="\n")


def write_feed() -> None:
    """RSS-feed van het nieuws, zodat Google en lezers nieuwe artikelen snel oppikken."""
    from email.utils import format_datetime
    from datetime import datetime, timezone
    items = "".join(
        f"<item><title>{esc(a['title'])}</title><link>{SITE}{art_path(a)}</link>"
        f"<guid>{SITE}{art_path(a)}</guid><description>{esc(a.get('metaDescription') or a['excerpt'])}</description>"
        f"<pubDate>{format_datetime(datetime.fromisoformat(a['date']).replace(tzinfo=timezone.utc))}</pubDate></item>"
        for a in NL["news"]["articles"])
    (OUT / "nieuws").mkdir(parents=True, exist_ok=True)
    (OUT / "nieuws/feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Q4S nieuws</title>'
        f"<link>{SITE}nieuws/</link><description>Kennis en nieuws over technisch personeel</description>"
        f"<language>nl</language>{items}</channel></rss>\n", "utf8", newline="\n")


def write_llms() -> None:
    """llms.txt: korte, feitelijke samenvatting voor AI-zoekmachines (ChatGPT, Perplexity, Claude)."""
    arts = "\n".join(f"- [{a['title']}]({SITE}{art_path(a)}): {a.get('metaDescription') or a['excerpt']}"
                     for a in NL["news"]["articles"])
    services = "\n".join(f"- [{d['name']}]({SITE}{d['slug']}): {d['description']}" for d in DP["pages"])
    (OUT / "llms.txt").write_text(f"""# Q4S B.V. (Q4S Project Partners)

> Technisch uitzendbureau en detacheringsbureau uit Rotterdam (sinds 2015). Q4S werft en detacheert technische vakmensen: monteurs, lassers, pijpfitters, E&I-monteurs, engineers, werkvoorbereiders, uitvoerders, projectleiders en QA/QC- en NDT-inspecteurs, voor petrochemie, offshore olie & gas, offshore wind, staalbouw, scheepsbouw en haven & infra.

- Adres: Driemanssteeweg 412, 3084 CB Rotterdam, Nederland
- Telefoon: +31 85 782 6818, e-mail: info@q4s.nl
- Certificeringen: SNA (NEN 4400-1), VCU, ISO 9001
- Cijfers: 10+ jaar ervaring, 800+ plaatsingen, 150+ opdrachtgevers
- Werkvormen: loondienst via Q4S, detachering, werving en selectie, zzp-opdrachten
- Talen: Nederlands ({SITE}), Engels ({SITE}en/), Duits ({SITE}de/)

## Belangrijke pagina's
- [Vacatures]({SITE}vacatures/): actuele technische vacatures en opdrachten ({len(VAC)})
- [Diensten]({SITE}diensten/): technisch personeel inhuren, detachering, werving en selectie
{services}
- [Onze aanpak]({SITE}onze-aanpak/)
- [Over Q4S]({SITE}over-ons/)
- [CV uploaden]({SITE}cv-uploaden/)
- [Contact]({SITE}contact/)

## Kennisartikelen
{arts}
""", "utf8", newline="\n")


def write_langs(pages_: dict, js: str) -> None:
    for lang in LANGS:
        f = ROOT / f"data/i18n/{lang}.json"
        tr = json.loads(f.read_text("utf8")) if f.exists() else {}
        todo: dict = {}
        out = {path: translate(markup, path, lang, tr, todo) for path, markup in pages_.items()}
        todo.update({x: None for x in JS_TEXT if x not in tr})
        if LIVE and todo:  # nooit half-Nederlandse EN/DE-pagina's live zetten
            print(f"{lang}: OVERGESLAGEN, {len(todo)} teksten nog niet vertaald")
            continue
        for path, markup in out.items():
            target = OUT / lang / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(responsive(markup), "utf8", newline="\n")
        ljs = js
        for x in JS_TEXT:
            if x in tr:
                ljs = ljs.replace(json.dumps(x, ensure_ascii=False), json.dumps(tr[x], ensure_ascii=False))
            else:
                todo.setdefault(x, None)
        (OUT / f"assets/site.{lang}.js").write_text(ljs, "utf8", newline="\n")
        (ROOT / f"data/i18n/todo-{lang}.json").write_text(
            json.dumps(list(todo), ensure_ascii=False, indent=0), "utf8", newline="\n")
        print(f"{lang}: {len(pages_)} pagina's, {len(todo)} teksten nog niet vertaald")


_PIMG_TAG = re.compile(r'<img src="([^"]*pimg/)([\w-]+)\.webp"([^>]*)>')


def responsive(markup: str) -> str:
    """srcset voor elke pimg-foto. Beeldvullend = 100vw, kaarten en rijen = halve breedte op desktop."""
    def tag(m):
        base, name, rest = m.groups()
        sizes = "100vw" if "fetchpriority" in rest or 'class="' in rest else "(max-width:760px) 100vw, 50vw"
        small = [f"{base}{name}-{w}.webp {w}w" for w in (800, 1200) if (ROOT / f"pimg/{name}-{w}.webp").exists()]
        if not small:
            return m.group(0)
        full = 1280 if name == "staalbouw-4" else 1600
        return f'<img src="{base}{name}.webp" srcset="{", ".join(small)}, {base}{name}.webp {full}w" sizes="{sizes}"{rest}>'
    return _PIMG_TAG.sub(tag, markup)


def prune_vacancies() -> None:
    """Vervallen vacatures verwijderen, zodat ze niet als spookpagina online blijven."""
    slugs = {v["slug"] for v in VAC}
    assert slugs, "lege vacaturelijst: niets opruimen"
    for lang in ("", *LANGS):
        for d in (OUT / lang / "vacatures").glob("*/"):
            if d.name not in slugs:
                shutil.rmtree(d)


def main() -> None:
    if LIVE:  # statische bestanden mee; robots.txt van de preview (Disallow) juist niet
        for d in ("pimg", "media", "assets"):
            shutil.copytree(ROOT / d, OUT / d, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("site*.js", "site.css"))
        shutil.copy2(ROOT / "hero.jpg", OUT / "hero.jpg")
    _check_photos()
    write_assets()
    all_pages = {p: re.sub(r'<div class="langm">.*?</div>', lang_menu(p, "nl"), m, count=1)
                    .replace("</head>", alternates(p) + seo_head(p, m) + "</head>", 1)
                 for p, m in pages().items()}
    write_sitemap(all_pages)
    write_feed()
    write_llms()
    for path, markup in all_pages.items():
        target = OUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(responsive(markup), "utf8", newline="\n")
    prune_vacancies()
    write_langs(all_pages, (OUT / "assets/site.js").read_text("utf8"))
    print(f"ok {len(pages())} pagina's + assets/site.css + assets/site.js")


_apply_rewrites()

# --------------------------------------------------------------------------
# SHARED_CSS = de complete CSS uit index.html (ongewijzigd, alleen url()'s zijn
# nu relatief aan assets/) + de componenten voor de binnenpagina's daarachter.
# --------------------------------------------------------------------------
SHARED_CSS = r"""@font-face{font-family:Geist;font-weight:400 800;font-display:swap;src:url(fonts/geist.woff2) format("woff2")}
@font-face{font-family:"Geist Mono";font-weight:500;font-display:swap;src:url(fonts/geist-mono.woff2) format("woff2")}
:root{color-scheme:only light;--o:#e8430a;--o2:#c73508;--ink:#0b0b0c;--ink2:#151517;--g:#6b6b70;--line:#e6e6e8;--soft:#f5f5f4;--pad:clamp(20px,4.5vw,88px)}
*{box-sizing:border-box;margin:0}
body{font-family:Geist,system-ui,sans-serif;color:var(--ink);background:#fff;font-size:17px;line-height:1.6;-webkit-font-smoothing:antialiased;overflow-x:clip}
a{color:inherit;text-decoration:none}
.w{width:calc(100% - 2*var(--pad));margin:0 auto}
h1,h2,h3{letter-spacing:-.035em;line-height:1.02;font-weight:700}
.mono{font-family:"Geist Mono",monospace;font-size:12px;letter-spacing:.08em;text-transform:uppercase}
.btn{display:inline-flex;align-items:center;gap:10px;padding:15px 22px;font-weight:600;font-size:15px;white-space:nowrap;transition:transform .2s,background .2s}
/* Knop-hover overal: kleurvlak schuift van links in, knop komt iets omhoog, pijl schuift door */
.btn,.vbtn{position:relative;overflow:hidden;isolation:isolate;transition:transform .35s cubic-bezier(.16,1,.3,1),box-shadow .35s,color .35s,border-color .35s,background .35s}
.btn:before,.vbtn:before{content:"";position:absolute;inset:0;z-index:-1;background:var(--sweep,var(--ink));transform:scaleX(0);transform-origin:left;transition:transform .45s cubic-bezier(.16,1,.3,1)}
.btn:hover,a:hover>.btn,.vbtn:hover{transform:translateY(-2px);box-shadow:0 14px 28px -14px rgba(0,0,0,.45)}
.btn:hover:before,a:hover>.btn:before,.vbtn:hover:before{transform:scaleX(1)}
.btn .arr{display:inline-block;transition:transform .35s cubic-bezier(.16,1,.3,1)}
.btn:hover .arr,a:hover>.btn .arr{transform:translateX(5px)}
.btn.o,.vbtn{--sweep:var(--ink)}
.btn.k{--sweep:var(--o)}
.dark .btn.o,.sx .btn.o,.phero .btn.o,.hero .btn.o,.case .btn.o{--sweep:#fff}.dark .btn.o:hover,.sx .btn.o:hover,.phero .btn.o:hover,.hero .btn.o:hover,.case .btn.o:hover,.dark a:hover>.btn.o{color:var(--ink)}
.btn.l,.btn:not(.o):not(.k){--sweep:var(--ink)}
.btn.l:hover,.btn:not(.o):not(.k):hover,a:hover>.btn:not(.o):not(.k){color:#fff;border-color:var(--ink)}
@media (prefers-reduced-motion:reduce){.btn,.vbtn,.btn:before,.vbtn:before,.btn .arr{transition:none}}
.btn:active{transform:translateY(1px)}
.btn.o{background:var(--o);color:#fff}
.btn.k{background:var(--ink);color:#fff}
.btn.l{border:1px solid var(--line)}
.arr{transition:transform .25s}a:hover .arr{transform:translateX(4px)}


/* NAV = bestaande Q4S-balk (wit, logo links, links midden, 30 | VACATURES rechts) + zijknoppen */
nav{position:fixed;inset:0 0 auto;z-index:50;height:68px;background:#fff;border-bottom:1px solid #f3f4f6;display:flex;align-items:center;transition:box-shadow .3s}
nav.solid{box-shadow:0 2px 24px rgba(0,0,0,.09)}
nav .w{display:flex;align-items:center;justify-content:space-between;gap:24px;max-width:1280px}
.logo img{height:56px;width:auto;display:block}
.links{display:flex;gap:0;color:var(--ink);font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.links a{padding:8px 16px;transition:color .2s}.links a:hover{color:var(--o)}
.navcta{display:flex;align-items:center;gap:12px}
.vbtn{display:inline-flex;align-items:center;gap:10px;padding:8px 20px;background:var(--o);color:#fff;font-size:12px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;transition:background .2s}
.vbtn i{width:1px;height:14px;background:rgba(255,255,255,.6)}
.lang{position:relative;font-size:12px;font-weight:700;letter-spacing:.12em;color:var(--ink)}
.lang summary{list-style:none;display:flex;align-items:center;gap:7px;padding:8px;cursor:pointer;transition:color .2s}
.lang summary::-webkit-details-marker{display:none}
.lang summary:hover,.lang[open] summary{color:var(--o)}
.langm{position:absolute;right:0;top:calc(100% + 12px);min-width:190px;background:#fff;border:1px solid var(--line);box-shadow:0 18px 40px rgba(0,0,0,.12);padding:6px;display:grid;animation:langin .25s cubic-bezier(.16,1,.3,1)}
@keyframes langin{from{opacity:0;transform:translateY(-6px)}}
.langm a{display:flex;align-items:center;gap:12px;padding:11px 12px;font-size:14px;font-weight:500;letter-spacing:0;text-transform:none;color:var(--ink);cursor:pointer;transition:background .2s}
.langm a b{font:600 11px/1 "Geist Mono",monospace;letter-spacing:.08em;color:var(--g);width:20px}
.langm a:hover{background:var(--soft)}
.langm a[aria-current]{cursor:default}.langm a[aria-current] b{color:var(--o)}
.langm a[aria-current]:after{content:"";margin-left:auto;width:6px;height:6px;background:var(--o)}
.burger{display:none;background:none;border:0;padding:6px;cursor:pointer}
.burger span{display:block;width:20px;height:2px;background:#374151;margin:4px 0}
@media (max-width:1023px){nav{height:56px}.logo img{height:46px}.links,.vbtn{display:none}.burger{display:block}}

/* HERO */
.hero{position:relative;overflow:hidden;overflow:clip;min-height:100svh;display:flex;flex-direction:column;justify-content:flex-end;color:#fff;padding-top:68px}
.hero:before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,.25) 35%,rgba(0,0,0,.88) 78%,#0b0b0c 100%)}
.hero .w{position:relative}
.hero h1{font-size:clamp(44px,6.6vw,112px);max-width:14ch;font-weight:700;margin-bottom:clamp(36px,4vw,56px)}
.hero h1 em{font-style:normal;color:var(--o)}
.hero p.sub{max-width:52ch;margin:24px 0 48px;color:rgba(255,255,255,.78);font-size:clamp(17px,1.3vw,20px)}
.routes{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:rgba(255,255,255,.14);margin-bottom:var(--pad)}
.route{display:flex;justify-content:space-between;align-items:flex-end;gap:24px;padding:28px 32px;background:rgba(11,11,12,.72);backdrop-filter:blur(14px);transition:background .25s}
.route:hover{background:rgba(11,11,12,.9)}
.route.c{background:var(--o)}.route.c:hover{background:var(--o2)}
.route .mono{opacity:.75;display:block;margin-bottom:10px}
.route h3{font-size:clamp(24px,2.3vw,34px)}
.route small{display:block;margin-top:6px;font-size:15px;opacity:.8}
.route .circ{width:54px;height:54px;flex:none;border:1px solid rgba(255,255,255,.4);display:grid;place-items:center}
/* hover: vlak vult van onder, titel schuift op, pijl-cirkel vult en pijl schiet door */
.route{position:relative;overflow:hidden;isolation:isolate}
.route:before{content:"";position:absolute;inset:0;z-index:-1;background:var(--o);transform:scaleY(0);transform-origin:bottom;transition:transform .55s cubic-bezier(.16,1,.3,1)}
.route.c:before{background:var(--ink)}
.route:hover:before{transform:scaleY(1)}
.route h3,.route small,.route .mono{transition:transform .55s cubic-bezier(.16,1,.3,1),opacity .4s}
.route:hover h3{transform:translateX(10px)}
.route:hover small{transform:translateX(10px);opacity:1}
.route:hover .mono{transform:translateX(10px);opacity:1}
.route .circ{overflow:hidden;transition:background .4s,border-color .4s,color .4s,transform .55s cubic-bezier(.16,1,.3,1)!important}
.route:hover .circ{background:#fff;border-color:#fff;color:var(--ink);transform:scale(1.08)!important}
.route .circ i{font-style:normal;display:block;transition:transform .55s cubic-bezier(.16,1,.3,1)}
.route:hover .circ i{transform:rotate(-45deg)}
@media (prefers-reduced-motion:reduce){.route:before,.route h3,.route small,.route .mono,.route .circ{transition:none!important}}

/* LOGOS */
.logos{padding:34px 0;border-bottom:1px solid var(--line);overflow:hidden;mask:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.track{display:flex;align-items:center;gap:72px;width:max-content;animation:mq 50s linear infinite}
.track img{max-width:none;object-fit:contain;filter:grayscale(1);opacity:.7}
@keyframes mq{to{transform:translateX(-50%)}}

section{padding:clamp(80px,10vw,140px) 0}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:32px;margin-bottom:48px}
.head h2{font-size:clamp(34px,4.4vw,64px);max-width:16ch}

/* VACATURES */
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:28px}
.chip{padding:8px 14px;border:1px solid var(--line);font-size:14px;font-weight:500;cursor:pointer}
.chip.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.vgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.vac{display:flex;flex-direction:column;justify-content:space-between;min-height:250px;padding:26px;background:var(--soft);transition:background .25s,transform .25s}
.vac:hover{background:#ededeb;transform:translateY(-3px)}
.vac .mono{color:var(--o)}
.vac h3{font-size:23px;margin:14px 0 10px}
.vac .meta{font-size:14px;color:var(--g)}
.vac .go{display:flex;justify-content:space-between;align-items:center;margin-top:24px;font-weight:600;font-size:15px}

/* OPDRACHTGEVERS */
.dark{background:var(--ink);color:#fff}
.steps{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid rgba(255,255,255,.14)}
.step{padding:34px 34px 0 0}
.step+.step{padding-left:34px;border-left:1px solid rgba(255,255,255,.14)}
.step .n{font-size:15px;font-weight:600;color:var(--o)}
.step h3{font-size:28px;margin:16px 0 12px}
.step p{color:rgba(255,255,255,.65);max-width:34ch}
.split{display:grid;grid-template-columns:1.15fr 1fr;gap:clamp(32px,6vw,96px);align-items:end;margin-bottom:72px}
.split p{color:rgba(255,255,255,.7);max-width:46ch}
.disc{display:flex;flex-wrap:wrap;gap:8px;margin-top:28px}
.disc span{border:1px solid rgba(255,255,255,.2);padding:7px 12px;font-size:14px}

/* CASES */
.bento{display:grid;grid-template-columns:1.4fr 1fr;grid-template-rows:auto auto;gap:16px}
.case{padding:34px;background:var(--soft);display:flex;flex-direction:column;justify-content:space-between;min-height:260px;position:relative}
.case.big{grid-row:span 2;background:#000 url(../pimg/offshore-1-1200.webp) center/cover;color:#fff;min-height:540px}
.case.ph{background-color:#000;background-position:center;background-size:cover;color:#fff;justify-content:flex-end;min-height:262px}
.case.ph:before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(5,7,10,.05) 15%,rgba(5,7,10,.88) 80%)}
.case.big:before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.1),rgba(0,0,0,.85))}
.case>*{position:relative}
.case .k{font-size:clamp(40px,4.4vw,64px);font-weight:700;letter-spacing:-.04em;line-height:1}
.case blockquote{font-size:clamp(22px,2vw,28px);font-weight:600;letter-spacing:-.02em;line-height:1.25;max-width:26ch}
.case cite{font-style:normal;font-size:14px;color:var(--g);margin-top:20px;display:block}
.case.big cite{color:rgba(255,255,255,.7)}
.todo{position:absolute;top:14px;right:14px;background:#fff3c4;color:#6b5200;font:600 11px/1 "Geist Mono",monospace;padding:6px 8px;letter-spacing:.04em}

/* TRUST */
.trust{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.trust div{padding:34px 28px;background:#fff}
.trust div+div{border-left:1px solid var(--line)}
.trust b{display:block;font-size:clamp(40px,4vw,60px);letter-spacing:-.04em;line-height:1}
.trust span{color:var(--g);font-size:15px}
.certs{display:flex;gap:16px;margin-top:28px;align-items:center;flex-wrap:wrap}
.certs a{display:flex;align-items:center;gap:14px;background:var(--ink);padding:14px 20px;color:#fff;font-size:14px;font-weight:500}
.certs img{height:28px}

/* TEAM */
.team{display:grid;grid-template-columns:1fr 2fr;gap:clamp(32px,6vw,96px)}
.people{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.p img{width:100%;aspect-ratio:4/5;object-fit:cover;filter:grayscale(.15)}
.p h3{font-size:20px;margin-top:14px}
.p span{color:var(--g);font-size:14px}
.p .wa{display:inline-flex;margin-top:12px;font-weight:600;font-size:14px;gap:8px;border-bottom:2px solid var(--o);padding-bottom:2px}

/* CTA FOOT */
.end{background:var(--o);color:#fff;padding:clamp(80px,9vw,130px) 0}
.end .w{display:grid;grid-template-columns:1fr 1px 1fr;align-items:stretch;max-width:1180px}
.end .w>i{background:rgba(255,255,255,.3)}
.end a{display:grid;grid-row:span 3;grid-template-rows:subgrid;row-gap:0;justify-items:center;align-items:end;text-align:center;padding:clamp(28px,4vw,56px) clamp(20px,4vw,64px)}
.end a>p{align-self:start}
.end a>.btn{align-self:start}
.end .w>i{grid-row:span 3}
.end h2{font-size:clamp(32px,3.4vw,52px);max-width:14ch;text-wrap:balance}
.end p{margin-top:16px;opacity:.88;max-width:34ch;text-wrap:balance}
.end .btn{margin-top:30px;background:#fff;color:var(--ink)}

footer{background:var(--ink);color:rgba(255,255,255,.6);font-size:14px;padding:40px 0}

@media (max-width:1000px){.links{display:none}.vgrid{grid-template-columns:1fr 1fr}.people{grid-template-columns:repeat(3,1fr)}.team{grid-template-columns:1fr}}
@media (max-width:760px){
 .navcta .ghost{display:none}
 .routes,.steps,.split,.bento,.trust,.end .w{grid-template-columns:1fr}
 .end .w>i{height:1px}
 .route{padding:22px}
 .vgrid{grid-template-columns:1fr;}
 .step,.step+.step{padding:26px 0;border-left:0;border-top:1px solid rgba(255,255,255,.14)}
 .case.big{grid-row:auto;min-height:420px}
 .trust div+div{border-left:0;border-top:1px solid var(--line)}
 .people{grid-template-columns:1fr 1fr 1fr;gap:10px}.p h3{font-size:15px}.p span{display:none}
 .end a,.end a+a{padding:36px 0}
 .head{flex-direction:column;align-items:flex-start}
}
@media (prefers-reduced-motion:reduce){.track{animation:none}}

/* SECTOREN: desktop = fotopanelen die openschuiven, mobiel = story-slider */
.sec{padding:0;background:#000;color:#fff}
.sec .intro{padding:clamp(70px,8vw,120px) 0 40px}
.sec .intro h2{font-size:clamp(34px,4.4vw,64px);max-width:18ch}
.sec .intro p{color:rgba(255,255,255,.65);margin-top:16px;max-width:52ch}
.acc{display:flex;height:min(78vh,720px);gap:2px}
.pan{position:relative;flex:1;overflow:hidden;cursor:pointer;transition:flex .9s cubic-bezier(.7,0,.2,1)}
.pan.on{flex:5}
.pan img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scale(1.15);filter:grayscale(.6) brightness(.55);transition:transform 6s ease-out,filter .9s}
.pan.on img{transform:scale(1);filter:none}
.pan:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 40%,rgba(0,0,0,.85))}
.pan .nm{position:absolute;z-index:2;left:50%;bottom:34px;translate:-50% 0;writing-mode:vertical-rl;rotate:180deg;white-space:nowrap;font-weight:600;font-size:20px;letter-spacing:-.02em;transition:opacity .4s}
.pan.on .nm{opacity:0}
.pan .tx{position:absolute;z-index:2;left:clamp(24px,3vw,48px);right:24px;bottom:clamp(24px,3vw,44px);opacity:0;transform:translateY(20px);transition:opacity .5s .35s,transform .7s .35s}
.pan.on .tx{opacity:1;transform:none}
.pan .tx .mono{color:#fff;opacity:.85;border-left:3px solid var(--o);padding-left:8px}
.pan .tx h3{font-size:clamp(36px,4.6vw,76px);margin:10px 0 12px}
.pan .tx p{max-width:44ch;color:rgba(255,255,255,.8)}
.pan .tx .roles{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.pan .tx .roles span{background:rgba(255,255,255,.12);backdrop-filter:blur(8px);padding:6px 11px;font-size:13px}
.pan .bar{position:absolute;z-index:3;left:0;top:0;height:3px;width:100%;background:var(--o);transform:scaleX(0);transform-origin:left}
.pan.on .bar{animation:fill 5s linear forwards}
.acc:hover .pan.on .bar{animation-play-state:paused}
@keyframes fill{to{transform:scaleX(1)}}

/* foto's in vacaturekaarten */
.vac{padding:0;overflow:hidden}
.vac .ph{aspect-ratio:16/10;overflow:hidden;margin-bottom:4px}
.vac .ph img{width:100%;height:100%;object-fit:cover;transition:transform .8s}
.vac:hover .ph img{transform:scale(1.06)}
.vac>div{padding:0 22px}.vac .go{padding:0 22px 22px}
.dark.ph-bg{position:relative;background:#000}
.dark.ph-bg:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.95) 30%,rgba(0,0,0,.6)),var(--bg,none) center/cover}
.dark.ph-bg>.w{position:relative}
.end a{position:relative;overflow:hidden}

/* STORY-SLIDER (alleen mobiel): segmentbalk bovenaan, loopt zelf door, vasthouden = pauze */
.segs{display:none}
@media (max-width:760px){
 .acc{display:none}
 .st{display:flex!important;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;scrollbar-width:none;margin-right:calc(-1*var(--pad));padding-right:var(--pad);background:none!important;border:0!important}
 .st::-webkit-scrollbar{display:none}
 .st>*{flex:0 0 84%;scroll-snap-align:start;min-width:0;border:0!important}
 .st.full{margin:0;padding:0;gap:0}
 .st.full>*{flex-basis:100%}
 .segs{display:flex;gap:5px;margin:0 0 16px}
 .segs i{flex:1;height:3px;background:rgba(127,127,127,.28);overflow:hidden;font-style:normal}
 .segs i:before{content:"";display:block;height:100%;background:var(--o);transform:scaleX(0);transform-origin:left}
 .segs i.done:before{transform:none}
 .segs i.on:before{animation:fill var(--t,4.5s) linear forwards}
 .hold .segs i.on:before{animation-play-state:paused}
 .story-sec{position:relative}
 .story-sec .segs{position:absolute;z-index:4;top:84px;left:20px;right:20px}
 .ms .tx{text-shadow:0 1px 12px rgba(0,0,0,.5)}
 .story-sec .segs i{background:rgba(255,255,255,.3)}
 .ms{position:relative;height:82svh;overflow:hidden;color:#fff}
 .ms img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scale(1.25) translate(3%,2%)}
 .ms.act img{transform:scale(1) translate(0,0);transition:transform 6s ease-out}
 .ms:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35),transparent 30%,transparent 45%,rgba(0,0,0,.9))}
 .ms .tx{position:absolute;z-index:2;left:20px;right:20px;bottom:30px}
 .ms .tx>*{opacity:0;transform:translateY(24px)}
 .ms.act .tx>*{opacity:1;transform:none;transition:opacity .6s,transform .8s cubic-bezier(.22,1,.36,1)}
 .ms.act .tx>*:nth-child(2){transition-delay:.12s}.ms.act .tx>*:nth-child(3){transition-delay:.24s}.ms.act .tx>*:nth-child(4){transition-delay:.36s}
 .ms .mono{color:#fff;opacity:.9;border-left:3px solid var(--o);padding-left:8px}
 .ms h3{font-size:46px;margin:8px 0 10px}
 .ms p{color:rgba(255,255,255,.8);font-size:16px}
 .ms .roles{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
 .ms .roles span{background:rgba(255,255,255,.14);backdrop-filter:blur(8px);padding:5px 10px;font-size:13px}
 .ms .tap{position:absolute;z-index:3;top:0;bottom:0;width:35%}
 .ms .tap.l{left:0}.ms .tap.r{right:0}
 .vac{min-height:0}
 .case.big{min-height:600px}
}
@media (min-width:761px){.mob{display:none}}


/* GJIL contact */
/* Gjil: compacte contactkaart (rond portret + tekst), niet meer schermvullend */
.gj{padding:clamp(56px,7vw,96px) 0;background:var(--soft)}
.gj-in{width:calc(100% - 2*var(--pad));max-width:980px;margin:0 auto;display:grid;grid-template-columns:auto minmax(0,1fr);gap:clamp(24px,4vw,56px);align-items:center;background:#fff;padding:clamp(24px,3.5vw,44px);box-shadow:0 24px 60px -30px rgba(11,11,12,.25);transition:transform .5s cubic-bezier(.16,1,.3,1),box-shadow .5s}
.gj-in:hover{transform:translateY(-4px);box-shadow:0 34px 70px -30px rgba(11,11,12,.32)}
.gj-ph{position:relative;width:clamp(140px,16vw,200px);aspect-ratio:1;border-radius:50%;overflow:hidden;outline:3px solid var(--o);outline-offset:6px}
.gj-ph img{width:100%;height:100%;object-fit:cover;object-position:58% 18%;transform:scale(1.5);transform-origin:58% 22%;transition:transform 1.2s cubic-bezier(.16,1,.3,1)}
.gj-in:hover .gj-ph img{transform:scale(1.58)}
.gj-tx h2{font-size:clamp(26px,2.6vw,38px);max-width:20ch}
.gj-tx p{color:var(--g);margin:12px 0 18px;max-width:52ch;font-size:16px}
.gj-who{border-left:3px solid var(--o);padding-left:12px;margin-bottom:20px}
.gj-who b{display:block;font-size:18px;letter-spacing:-.02em}.gj-who span{color:var(--g);font-size:14px}
.gj-btns{display:flex;flex-wrap:wrap;gap:8px}
.gj-btns .btn{padding:12px 18px;font-size:14px}
.gj-btns .btn.l{background:#fff}
@media (max-width:760px){.gj-in{grid-template-columns:minmax(0,1fr);justify-items:start}.gj-ph{width:120px}.gj-btns .btn{flex:1 1 auto;justify-content:center}}


/* HERO SLIDE-IN: alles start buiten beeld, body.go laat het in volgorde binnenschuiven */
.hero{background:#000}
.hero .bg video{width:100%;height:100%;object-fit:cover;display:block}
.hero .bg{position:absolute;inset:0;background:url(../hero.jpg) center/cover;transform:scale(1.25) translateX(6%);opacity:0;transition:transform 2.2s cubic-bezier(.16,1,.3,1),opacity 1.2s}
.hero:before{z-index:1}.hero .w{z-index:2}
body.go .hero .bg{transform:none;opacity:1}
nav{transform:translateY(-110%);transition:transform .9s cubic-bezier(.16,1,.3,1) .9s,background .3s}
body.go nav{transform:none}
.hero h1{opacity:0;transform:translateX(-70vw);transition:opacity .5s,transform 1s cubic-bezier(.16,1,.3,1)}
body.go .hero h1{opacity:1;transform:none}
.hero .sub{opacity:0;transform:translateX(-60px);transition:opacity .8s .7s,transform 1s cubic-bezier(.16,1,.3,1) .7s}
.route{opacity:0;transition:transform 1s cubic-bezier(.16,1,.3,1),opacity .6s,background .25s}
.route:nth-child(1){transform:translateX(-100vw);transition-delay:.9s,.9s,0s}.route:nth-child(2){transform:translateX(100vw);transition-delay:1.05s,1.05s,0s}
.routes{background:transparent!important;gap:2px}
body.go .hero .sub,body.go .route{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){.hero .bg,nav,.hero h1,.route{transition:none!important}}


/* SECTOR SHOWCASE (desktop) */
.sx{position:relative;height:clamp(540px,calc(100svh - 72px),760px);overflow:hidden;color:#fff}
.sxbg img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transform:scale(1.06);transition:opacity 1.1s cubic-bezier(.4,0,.2,1),transform 8s cubic-bezier(.2,.6,.2,1)}
.sxbg img.on{opacity:1;transform:scale(1)}
.sx:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(5,7,10,.92) 0%,rgba(5,7,10,.7) 34%,rgba(5,7,10,.1) 62%,rgba(5,7,10,.45)),linear-gradient(0deg,rgba(5,7,10,.75),transparent 40%)}
.sxin{position:relative;z-index:2;height:100%;width:calc(100% - 2*var(--pad));margin:0 auto;display:grid;grid-template-columns:1fr minmax(300px,420px);align-items:end;padding:clamp(36px,6vh,72px) 0}
.sxl{align-self:stretch;display:flex;flex-direction:column;justify-content:space-between}
.sxl h2{font-size:clamp(16px,1.2vw,18px);font-weight:500;letter-spacing:.02em;color:rgba(255,255,255,.65)}
.sxl ol{list-style:none;padding:0}
.sxl li{position:relative;display:flex;align-items:baseline;gap:18px;padding:4px 0;cursor:pointer;font-size:clamp(24px,min(2.6vw,4.4vh),44px);font-weight:600;letter-spacing:-.04em;line-height:1.08;color:rgba(255,255,255,.28);transition:color .5s}
.sxl li b{font:500 13px/1 "Geist Mono",monospace;letter-spacing:.06em;color:rgba(255,255,255,.4);width:26px;transform:translateY(-.9em)}
.sxl li span{transition:transform .7s cubic-bezier(.16,1,.3,1),color .4s}
.sxl li span:after{content:"→";display:inline-block;margin-left:.35em;font-weight:400;opacity:0;transform:translateX(-12px);transition:opacity .4s,transform .5s cubic-bezier(.16,1,.3,1)}
.sxl li:hover span:after,.sxl li.on span:after{opacity:1;transform:none}
.sxl li.on span:after{color:var(--o)}
.sxl ol:hover li:not(:hover):not(.on){color:rgba(255,255,255,.18)}
.sxl li:hover{color:rgba(255,255,255,.75)}
.sxl li:hover span{transform:translateX(6px)}
.sxl li.on{color:#fff}.sxl li.on b{color:var(--o)}.sxl li.on span{transform:translateX(10px)}
.sxl li em{position:absolute;left:44px;bottom:2px;height:2px;width:0;background:var(--o)}
.sxl li.on em{animation:grow 6s linear forwards}
.sx:hover li.on em{animation-play-state:paused}
@keyframes grow{to{width:min(260px,40%)}}
.sxr{display:grid;padding:28px;background:rgba(5,7,10,.55);backdrop-filter:blur(14px);border-top:2px solid var(--o)}
.sxi{grid-area:1/1;opacity:0;transform:translateY(10px);transition:opacity .45s,transform .8s cubic-bezier(.16,1,.3,1);pointer-events:none}
.sxi.on{opacity:1;transform:none;transition-delay:.2s}
.sxi p{font-size:19px;line-height:1.5;color:rgba(255,255,255,.88);margin-bottom:18px}
.sxi .roles{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:28px}
.sxi .roles span{border:1px solid rgba(255,255,255,.28);padding:7px 12px;font-size:13px;color:rgba(255,255,255,.9)}
.sxr .btn{grid-row:2;justify-self:start}

/* VACATURES: typografische lijst, foto zweeft mee met de muis */
.vlist{border-top:1px solid var(--ink)}
.vr{position:relative;display:grid;grid-template-columns:200px 1fr 280px 40px;align-items:center;gap:24px;padding:30px 0;border-bottom:1px solid var(--line);transition:padding .4s cubic-bezier(.16,1,.3,1)}
.vr img{display:none}
.vr[hidden]{display:none!important}
.vd{font:500 12px/1 "Geist Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--g)}
.vt{font-size:clamp(24px,2.4vw,38px);font-weight:600;letter-spacing:-.035em;line-height:1.1}
.vm{color:var(--g);font-size:15px}
.va{font-size:22px;justify-self:end;transition:transform .3s,color .3s}
.vr:hover{padding-left:18px}
.vr:hover .vt,.vr:hover .va{color:var(--o)}
.vr:hover .va{transform:translateX(6px)}
.vfloat{position:fixed;z-index:30;left:0;top:0;width:300px;aspect-ratio:4/3;box-shadow:0 30px 60px -20px rgba(5,7,10,.5);pointer-events:none;overflow:hidden;opacity:0;transform:translate(36px,-50%) scale(.85) rotate(-2deg);transition:opacity .3s,transform .4s cubic-bezier(.16,1,.3,1)}
.vfloat.on{opacity:1;transform:translate(36px,-50%) scale(1) rotate(0)}
.vfloat img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .35s}
.vfloat img.on{opacity:1}

/* OPDRACHTGEVERS: cinematische fotoband die opent bij scrollen */
#og{padding-top:0;padding-bottom:clamp(110px,12vw,180px)}
/* zachte wit->zwart overgang vanaf de sectie erboven (ease-curve, geen harde rand) */
.fade{height:clamp(140px,14vw,240px);margin-bottom:clamp(36px,4vw,64px);background:linear-gradient(180deg,#fff 0%,rgba(11,11,12,.04) 12%,rgba(11,11,12,.16) 26%,rgba(11,11,12,.38) 42%,rgba(11,11,12,.64) 60%,rgba(11,11,12,.86) 78%,#0b0b0c 100%),#fff}
#og .steps{margin-top:clamp(56px,6vw,96px)}
#og .step{padding-top:clamp(28px,3vw,44px);padding-bottom:clamp(28px,3vw,44px)}
.band{position:relative;height:clamp(260px,38vw,520px);overflow:hidden;margin-bottom:clamp(70px,8vw,120px);clip-path:inset(0 18% 0 18%);transition:clip-path 1.4s cubic-bezier(.16,1,.3,1)}
.band img{width:100%;height:100%;object-fit:cover;transform:scale(1.15);transition:transform 2.2s cubic-bezier(.16,1,.3,1)}
.band:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,11,12,.15),transparent 40%,#0b0b0c)}
.band.in{clip-path:inset(0 0 0 0)}.band.in img{transform:none}

@media (max-width:760px){
 .sx{display:none}
 .vlist{border:0}
 .chips{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin-right:calc(-1*var(--pad));padding-right:var(--pad)}
 .chips::-webkit-scrollbar{display:none}
 .chip{flex:none;white-space:nowrap}
 .vr{isolation:isolate;display:flex!important;flex-direction:column;justify-content:flex-end;align-items:flex-start;gap:8px;min-height:440px;padding:22px!important;color:#fff;border:0;overflow:hidden}
 .vr img{display:block;position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2}
 .vr:before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(180deg,transparent 35%,rgba(5,7,10,.9))}
 .vr .vd,.vr .vm{color:rgba(255,255,255,.75)}.vr .vt{font-size:28px}.vr .va{display:none}
 .vfloat{display:none}
 .band{clip-path:none;margin-bottom:56px}
}
@media (prefers-reduced-motion:reduce){.band{clip-path:none}.sxbg img{transition:opacity .3s}}

.mmenu{position:absolute;top:100%;left:0;right:0;background:#fff;border-top:1px solid #f3f4f6;box-shadow:0 20px 40px rgba(0,0,0,.12);padding:8px var(--pad) 24px;display:flex;flex-direction:column}
.mmenu[hidden]{display:none}
.mmenu a{padding:14px 0;border-bottom:1px solid #f3f4f6;font-size:14px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.mmenu a.vbtn{display:flex;justify-content:center;margin-top:18px;border:0;color:#fff;padding:14px}

/* CONTACT: strak, zonder foto's */
/* menubalk: weg bij omlaag scrollen, terug bij omhoog */
nav,body.go nav{transition:transform .6s cubic-bezier(.22,1,.36,1),box-shadow .3s}
nav.up,body.go nav.up{transform:translateY(-100%);box-shadow:none}
@media (prefers-reduced-motion:reduce){nav,body.go nav{transition:none}}
.chead{padding:calc(68px + clamp(56px,7vw,110px)) 0 clamp(36px,4vw,56px);border-bottom:1px solid var(--line)}
.chead .mono{color:var(--o)}
.chead h1{font-size:clamp(48px,7vw,112px);margin:14px 0 16px}
.chead p{color:var(--g);max-width:52ch;font-size:clamp(17px,1.3vw,20px)}
.cmain{padding:clamp(48px,6vw,96px) 0}
.cgrid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:clamp(40px,6vw,110px);align-items:start}
.cgrid h2{font-size:clamp(26px,2.4vw,36px);margin-bottom:26px}
.cside .cdl{margin-top:0}
.cmap{position:relative;aspect-ratio:4/3;background:var(--soft);margin:4px 0 22px;overflow:hidden}
.cmap iframe{position:absolute;inset:0;width:100%;height:100%;border:0;filter:grayscale(1) contrast(1.05);transition:filter .5s}
.cmap:hover iframe{filter:none}
.ts{grid-column:1/-1;min-height:65px}
.verify{color:#b42318;font-size:14px;margin-top:8px}.verify[hidden]{display:none}
.clines{border-top:1px solid var(--ink)}
.cline{display:grid;grid-template-columns:1.1fr 1.3fr 1fr 1.4fr;gap:20px;align-items:baseline;padding:22px 0;border-bottom:1px solid var(--line)}
.cline b{font-size:20px;letter-spacing:-.02em}.cline span{color:var(--g)}
.cline a{font-weight:500;transition:color .2s}.cline a:hover{color:var(--o)}
@media (max-width:900px){.cgrid{grid-template-columns:1fr}.cline{grid-template-columns:1fr;gap:4px}}
/* INTRO */
#intro{position:fixed;inset:0;z-index:100;background:#000;display:grid;place-items:center;overflow:hidden;clip-path:inset(0 0 0 0);transition:clip-path .6s cubic-bezier(.76,0,.24,1),visibility .6s}
#intro.out{clip-path:inset(0 0 100% 0);visibility:hidden}
#intro.out .lg{transition:opacity .45s,transform .9s cubic-bezier(.76,0,.24,1);opacity:0;transform:translateY(-40px)}
#intro .net{position:absolute;inset:0;width:100%;height:100%}
#intro .net line{fill:none;stroke:rgba(255,255,255,.45);stroke-width:1;stroke-dasharray:var(--L) var(--L);stroke-dashoffset:var(--L);animation:zip var(--t) cubic-bezier(.65,0,.35,1) var(--d) both}
#intro .net line.o{stroke:var(--o);stroke-width:1.4}
@keyframes zip{to{stroke-dashoffset:calc(var(--L) * -1)}}
#intro .lg{position:relative;width:clamp(170px,26vw,320px);animation:lgIn .6s cubic-bezier(.22,1,.36,1) both,lgGrow 2.4s ease-out both}
#intro .lg img{width:100%;display:block;filter:invert(1)}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes fadeIn{from{opacity:0}}
@keyframes lgIn{from{opacity:0;transform:scale(.92)}}
@keyframes lgGrow{to{scale:1.1}}
@media (prefers-reduced-motion:reduce){#intro{display:none}}


/* ====================================================================== */
/* BINNENPAGINA'S — zelfde taal als hierboven, geen enkele tag/pill       */
/* ====================================================================== */

/* actieve navlink: alleen oranje tekst, nooit een kader (regel 14) */
.links a.on,.mmenu a.on{color:var(--o)}
a:focus,button:focus{outline:none}
a:focus-visible,button:focus-visible{outline:none;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
.links a:focus-visible,.mmenu a:focus-visible{color:var(--o)}

/* binnenpagina's hebben geen intro: de nav staat er meteen */
body.sub nav{transform:none;transition:box-shadow .3s}

/* FOOTER (zelfde op elke pagina) */
footer{padding:0 0 28px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
/* nieuwsbrief / vacature-alert */
.ft-news{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:clamp(28px,5vw,80px);align-items:center;padding:clamp(56px,7vw,96px) 0;border-bottom:1px solid rgba(255,255,255,.12)}
.ft-news .mono{color:var(--o)}
.ft-news h2{color:#fff;font-size:clamp(30px,3.4vw,52px);margin:14px 0 14px;max-width:16ch}
.ft-news p{max-width:44ch}
.ft-row{display:grid;grid-template-columns:minmax(0,1fr) auto;border:1px solid rgba(255,255,255,.22);transition:border-color .3s}
.ft-row:focus-within{border-color:var(--o)}
.ft-row input,.ft-row select{font:inherit;font-size:16px;color:#fff;background:transparent;border:0;padding:18px 18px;min-width:0;outline:none}
.ft-row select{border-left:1px solid rgba(255,255,255,.22);color:rgba(255,255,255,.75);cursor:pointer}
.ft-row select option{color:var(--ink)}
.ft-row input::placeholder{color:rgba(255,255,255,.4)}
.ft-row .btn{border-radius:0}
.ft-opts{display:flex;gap:24px;flex-wrap:wrap;margin-top:16px;font-size:14px}
.ft-opts label{display:inline-flex;align-items:center;gap:9px;cursor:pointer;color:rgba(255,255,255,.75)}
.ft-opts input{accent-color:var(--o);width:16px;height:16px}
.ft-form .ts{margin-top:14px;min-height:0}
.ft-form .note{margin-top:14px;background:rgba(255,255,255,.06);color:#fff}
/* kolommen */
.ft{display:grid;grid-template-columns:minmax(0,1.5fr) repeat(3,minmax(0,.9fr)) minmax(0,1.3fr);gap:clamp(24px,3.5vw,56px);padding-top:clamp(48px,6vw,80px)}
.ft-logo{height:54px;width:auto;display:block;margin-bottom:20px;filter:invert(1)}
.ft .tg{color:#fff;font-size:19px;font-weight:600;letter-spacing:-.025em;margin-bottom:28px;max-width:18ch;line-height:1.3}
.ft address{font-style:normal;line-height:1.7;margin-top:14px}
.ft a{transition:color .2s}
.ft a:hover,.ft-cert a:hover{color:#fff}
.ft h3{font:500 11px/1 "Geist Mono",monospace;letter-spacing:.1em;text-transform:uppercase;color:rgba(255,255,255,.45);margin-bottom:20px}
.ft ul{list-style:none;padding:0;margin:0;display:grid;gap:11px}
.ft ul a{position:relative}
.ft ul a:after{content:"";position:absolute;left:0;bottom:-3px;height:1px;width:100%;background:var(--o);transform:scaleX(0);transform-origin:left;transition:transform .35s cubic-bezier(.16,1,.3,1)}
.ft ul a:hover:after{transform:scaleX(1)}
.ft-contact .big{display:block;color:#fff;font-size:clamp(17px,1.4vw,21px);font-weight:600;letter-spacing:-.02em;margin-bottom:6px}
.ft-contact .big:hover{color:var(--o)}
.ft-li{display:inline-flex;gap:8px;margin-top:16px;color:#fff;font-weight:500}
.ft-soc{display:flex;gap:10px;margin-top:22px}
.ft-soc a{display:grid;place-items:center;width:42px;height:42px;border:1px solid rgba(255,255,255,.2);color:#fff;transition:background .25s,border-color .25s,color .25s,transform .25s}
.ft-soc a:hover{background:var(--o);border-color:var(--o);transform:translateY(-2px)}
.ft-soc svg{width:19px;height:19px}
.ft-cert{display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.ft-cert a{display:inline-flex}
.ft-cert img{height:38px;width:auto;opacity:.75;transition:opacity .2s}.ft-cert a:hover img{opacity:1}
.fb{display:inline-flex;align-items:center;gap:12px;color:rgba(255,255,255,.5)}.fb img{height:20px;width:auto}.fb:hover{color:#fff}
.ft-bot{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-top:clamp(48px,6vw,80px);padding-top:22px;border-top:1px solid rgba(255,255,255,.1);font-size:13px;color:rgba(255,255,255,.45)}
@media (max-width:1100px){.ft{grid-template-columns:repeat(3,minmax(0,1fr))}.ft-brand,.ft-contact{grid-column:span 3}.ft-contact{order:-1}}
@media (max-width:760px){.ft-news{grid-template-columns:minmax(0,1fr)}.ft-row{grid-template-columns:minmax(0,1fr)}.ft-row select{border-left:0;border-top:1px solid rgba(255,255,255,.22)}.ft-row .btn{justify-content:center}
 .ft{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.ft-brand,.ft-contact{grid-column:1/-1}}
@media (max-width:900px){.ft{grid-template-columns:1fr 1fr}}
@media (max-width:560px){.ft{grid-template-columns:1fr}}

/* FOTO-HERO (regel 7) */
.phero{position:relative;overflow:hidden;overflow:clip;background:#000;color:#fff;min-height:min(76svh,740px);display:flex;flex-direction:column;justify-content:flex-end;padding:calc(68px + clamp(70px,11vw,150px)) 0 clamp(44px,6vw,86px)}
.phero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transform:scale(1.14);transition:opacity 1.2s,transform 2.4s cubic-bezier(.16,1,.3,1)}
body.go .phero>img{opacity:1;transform:none}
.phero:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.25) 38%,rgba(0,0,0,.82) 82%,#0b0b0c 100%)}
.phero .w{position:relative;z-index:2}
.phero .mono{display:block;color:#fff;opacity:.9;border-left:3px solid var(--o);padding-left:10px}
.phero h1{font-size:clamp(40px,6.2vw,104px);max-width:15ch;margin-top:18px;overflow-wrap:break-word;opacity:0;transform:translateX(-45vw);transition:opacity .7s .1s,transform 1.1s cubic-bezier(.16,1,.3,1) .1s}
body.go .phero h1{opacity:1;transform:none}
.phero h1 em{font-style:normal;color:var(--o)}
.phero .sub{max-width:54ch;margin-top:24px;color:rgba(255,255,255,.8);font-size:clamp(17px,1.3vw,20px);opacity:0;transform:translateX(-50px);transition:opacity .8s .5s,transform 1s cubic-bezier(.16,1,.3,1) .5s}
body.go .phero .sub{opacity:1;transform:none}
.pmeta{display:flex;flex-wrap:wrap;gap:10px 0;margin-top:28px;font:500 12px/1.4 "Geist Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:rgba(255,255,255,.85);opacity:0;transform:translateX(-40px);transition:opacity .8s .65s,transform 1s cubic-bezier(.16,1,.3,1) .65s}
body.go .phero .pmeta{opacity:1;transform:none}
.pmeta span:not(:last-child):after{content:"\00b7";margin:0 14px;color:var(--o)}
@media (prefers-reduced-motion:reduce){.phero>img,.phero h1,.phero .sub,.pmeta{transition:none!important}}

/* intro-tekst van een pagina */
.lead{display:grid;grid-template-columns:1.1fr 1fr;gap:clamp(28px,6vw,96px);align-items:start}
.lead h2{font-size:clamp(28px,3.4vw,50px);max-width:18ch}
.lead p{color:var(--g);max-width:52ch}
.dark .lead p{color:rgba(255,255,255,.7)}
.lead p+p{margin-top:20px}
.leadtx{font-size:clamp(21px,2.4vw,34px);font-weight:600;letter-spacing:-.028em;line-height:1.3;max-width:34ch}
.dark .leadtx{color:#fff}
@media (max-width:760px){.lead{grid-template-columns:1fr}}

/* GROTE GENUMMERDE RIJEN */
.nrows{border-top:1px solid var(--line)}
.nrow{display:grid;grid-template-columns:76px minmax(0,1fr) minmax(0,420px);gap:clamp(20px,4vw,64px);align-items:start;padding:clamp(34px,5vw,70px) 0;border-bottom:1px solid var(--line)}
.nrow .n{font:500 13px/1 "Geist Mono",monospace;letter-spacing:.08em;color:var(--o);padding-top:12px}
.nrow h3{font-size:clamp(26px,3.2vw,48px);max-width:17ch}
.nrow>div>p{color:var(--g);margin-top:16px;max-width:48ch}
.nrow .ph{overflow:hidden;aspect-ratio:4/3;background:#000}
.nrow .ph img{width:100%;height:100%;object-fit:cover;transition:transform 1.3s cubic-bezier(.16,1,.3,1)}
.nrow:hover .ph img{transform:scale(1.06)}
.nrow .fl{margin-top:24px}
.nrow:not(:has(>.ph)){grid-template-columns:76px minmax(0,1fr)}
.dark .nrows,.dark .nrow{border-color:rgba(255,255,255,.14)}
.dark .nrow>div>p{color:rgba(255,255,255,.68)}
@media (max-width:900px){.nrow{grid-template-columns:56px minmax(0,1fr)}.nrow .ph{grid-column:1/-1;order:-1;margin-bottom:8px;aspect-ratio:16/10}}

/* FEATURE-LIJST: typografisch, geen pills (regel 5) */
.fl{list-style:none;padding:0;margin:0}
.fl li{position:relative;padding:12px 0 12px 28px;border-bottom:1px solid var(--line);font-size:16px}
.fl li:first-child{border-top:1px solid var(--line)}
.fl li:before{content:"";position:absolute;left:0;top:22px;width:14px;height:1px;background:var(--o)}
.dark .fl li{border-color:rgba(255,255,255,.14);color:rgba(255,255,255,.78)}

/* CONTACTGEGEVENS */
.cdl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 clamp(18px,3vw,34px);margin:28px 0 32px}
.cdl dt{font:500 11px/1 "Geist Mono",monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--g);padding:17px 0;border-top:1px solid var(--line)}
.cdl dd{margin:0;font-size:clamp(17px,1.5vw,21px);font-weight:500;padding:14px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}
.cdl dd a:hover{color:var(--o)}
.dark .cdl dt,.dark .cdl dd{border-color:rgba(255,255,255,.14)}
@media (max-width:560px){.cdl{grid-template-columns:1fr}.cdl dt{padding:16px 0 4px}.cdl dd{border-top:0;padding:0 0 16px}}

/* UITGELICHT ARTIKEL */
.feat{position:relative;display:flex;flex-direction:column;justify-content:flex-end;min-height:clamp(420px,52vw,620px);padding:clamp(24px,4vw,56px);color:#fff;background:#000;overflow:hidden}
.feat img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:transform 1.4s cubic-bezier(.16,1,.3,1)}
.feat:hover img{transform:scale(1.05)}
.feat:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.15),rgba(0,0,0,.88))}
.feat>div{position:relative;z-index:2;max-width:48ch}
.feat .mono{display:block;color:#fff;opacity:.85;border-left:3px solid var(--o);padding-left:10px}
.feat h2{font-size:clamp(30px,3.6vw,56px);margin:16px 0 14px}
.feat p{color:rgba(255,255,255,.8)}
.feat .go{display:inline-flex;align-items:center;gap:10px;margin-top:26px;font-weight:600}

/* MISSIE & VISIE */
.mv{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:rgba(255,255,255,.14);margin-top:clamp(32px,4vw,56px)}
.mv>div{background:var(--ink);padding:clamp(22px,3vw,38px) clamp(22px,3vw,38px) clamp(22px,3vw,38px) 0}
.mv>div+div{padding-left:clamp(22px,3vw,38px)}
.mv .mono{display:block;color:var(--o);margin-bottom:14px}
.mv p{font-size:clamp(20px,2vw,29px);font-weight:600;letter-spacing:-.028em;line-height:1.3;color:#fff}
@media (max-width:760px){.mv{grid-template-columns:1fr}.mv>div,.mv>div+div{padding:26px 0}}

/* FOTOTEGELS */
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:2px}
.tiles>div{position:relative;min-height:clamp(240px,26vw,340px);display:flex;align-items:flex-end;padding:clamp(20px,2.4vw,30px);color:#fff;background:#000;overflow:hidden}
.tiles img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(.35) brightness(.85);transition:transform 1.3s cubic-bezier(.16,1,.3,1),filter .7s}
.tiles>div:hover img{transform:scale(1.06);filter:none}
.tiles>div:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 35%,rgba(0,0,0,.85))}
.tiles h3{position:relative;z-index:2;font-size:clamp(21px,2.1vw,30px);max-width:12ch}
@media (max-width:900px){.tiles{grid-template-columns:1fr 1fr}}

/* TITEL + OMSCHRIJVING-RIJEN */
.dlist{list-style:none;padding:0;margin:0;border-top:1px solid var(--line)}
.dlist li{padding:20px 0;border-bottom:1px solid var(--line)}
.dlist b{display:block;font-size:clamp(20px,1.9vw,27px);font-weight:600;letter-spacing:-.03em;line-height:1.2}
.dlist span{display:block;color:var(--g);margin-top:8px;max-width:52ch}
.dark .dlist,.dark .dlist li{border-color:rgba(255,255,255,.14)}
.dark .dlist span{color:rgba(255,255,255,.68)}

/* GROTE TYPOGRAFISCHE LIJST */
.blist{list-style:none;padding:0;margin:0;border-top:1px solid var(--line)}
.blist li{display:grid;grid-template-columns:54px minmax(0,1fr);gap:16px;padding:20px 0;border-bottom:1px solid var(--line);font-size:clamp(19px,1.9vw,27px);font-weight:600;letter-spacing:-.03em;line-height:1.25}
.blist li b{font:500 12px/1 "Geist Mono",monospace;letter-spacing:.08em;color:var(--o);padding-top:9px}
.dark .blist,.dark .blist li{border-color:rgba(255,255,255,.14)}

/* STICKY FOTO + MEELOPENDE TEKST */
.sticky{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:clamp(28px,5vw,80px);align-items:stretch}
/* foto even hoog als de tekst (nooit een losse reuzenfoto), hele sectie in een oogopslag zichtbaar */
.sticky>.ph{position:sticky;top:104px;align-self:start;overflow:hidden;height:min(440px,100%);min-height:260px;background:#000}
.sticky>.ph img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:transform 1.3s cubic-bezier(.16,1,.3,1)}
.sticky:hover>.ph img{transform:scale(1.04)}
.sticky .tx{align-self:center}
/* Vacatures: kaarten + detail */
.vmeta{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:8px 22px;font-size:14px;font-weight:600;color:var(--ink)}
.vmeta li{display:inline-flex;align-items:center;gap:7px}
.vmeta svg{width:16px;height:16px;color:var(--o);flex:none}
.vcards{display:grid;gap:16px}
.vcards .vc[hidden]{display:none}
.vc{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:32px;align-items:center;background:#fff;border:1px solid var(--line);padding:clamp(24px,3vw,40px) clamp(22px,3.4vw,48px);transition:border-color .3s,transform .5s cubic-bezier(.16,1,.3,1),box-shadow .5s}
.vc:hover{border-color:var(--ink);transform:translateY(-3px);box-shadow:0 24px 54px -32px rgba(11,11,12,.32)}
.vc h3{font-size:clamp(22px,2vw,28px);letter-spacing:-.025em;margin-bottom:14px;transition:color .25s}
.vc:hover h3{color:var(--o)}
.vc p{color:var(--g);margin-top:14px;max-width:78ch;line-height:1.6;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.vc-go{display:inline-flex;align-items:center;gap:14px;font-weight:600;font-size:15px;white-space:nowrap}
.vc-go i{display:grid;place-items:center;width:46px;height:46px;border-radius:50%;background:var(--o);color:#fff;font-style:normal;transition:transform .4s cubic-bezier(.16,1,.3,1)}
.vc:hover .vc-go i{transform:translateX(5px)}
.vh{position:relative;padding:clamp(110px,11vw,150px) 0 clamp(90px,10vw,150px)}
.vh-ph{position:absolute;inset:0;overflow:hidden}
.vh-ph img{width:100%;height:100%;object-fit:cover}
.vh-ph:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,11,12,.15),rgba(11,11,12,.45))}
.vh .w{position:relative;z-index:1}
.vh-c{background:#fff;border:1px solid var(--line);box-shadow:0 30px 70px -40px rgba(11,11,12,.35);padding:clamp(26px,3.4vw,48px) clamp(22px,4vw,56px)}
.vh-back{display:inline-block;font-size:14px;font-weight:600;color:var(--g);margin-bottom:18px;transition:color .2s}.vh-back:hover{color:var(--o)}
.vh-c .mono{display:block;color:var(--o);margin-bottom:10px}
.vh h1{font-size:clamp(34px,4.4vw,64px);letter-spacing:-.04em;line-height:1.02}
.vh-b{display:flex;justify-content:space-between;align-items:center;gap:20px 32px;flex-wrap:wrap;margin-top:28px;padding-top:24px;border-top:2px solid var(--ink)}
.vh-btns{display:flex;gap:10px;flex-wrap:wrap;align-items:stretch}
.vh .pct{display:flex;gap:10px;margin:0}.vh .pct a{padding:0 18px;justify-content:center}
.vh .wa-s{display:none}
@media (max-width:860px){.vh .wa-n{display:none}.vh .wa-s{display:inline}.vh .pct{white-space:nowrap}.vh .pct{width:100%}.vh .pct a{flex:1 1 0;min-height:50px}}
.vdx{padding-top:clamp(56px,7vw,96px)}
.vd-rec{position:relative;display:grid;grid-template-columns:auto minmax(0,1fr);gap:clamp(28px,4vw,56px);align-items:center;background:var(--soft);padding:clamp(28px,3.4vw,44px) clamp(24px,4vw,56px);margin:0 0 clamp(48px,6vw,80px);border-left:3px solid var(--o)}
.vd-ph{margin:0;position:relative;padding:0 10px 10px 0}
.vd-ph:before{content:"";position:absolute;inset:10px 0 0 10px;border:2px solid var(--o)}
.vd-ph>span{position:relative;display:block;width:clamp(120px,12vw,160px);aspect-ratio:1;overflow:hidden;border:6px solid #fff;box-shadow:0 18px 40px -22px rgba(11,11,12,.45)}
.vd-ph img{width:100%;height:100%;object-fit:cover;object-position:58% 18%;transform:scale(1.5);transform-origin:58% 18%;transition:transform .8s cubic-bezier(.16,1,.3,1)}
.vd-rec:hover .vd-ph img{transform:scale(1.58)}
.vd-tx .mono{display:block;color:var(--o);margin-bottom:12px}
.vd-q{font-size:clamp(19px,1.7vw,24px);line-height:1.4;font-weight:500;letter-spacing:-.015em;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.vd-who{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px 24px;margin-top:22px;padding-top:18px;border-top:1px solid var(--line)}
.vd-who b{display:block;font-size:16px}
.vd-who small{color:var(--g);font-size:14px}
.vd-who small a:hover{color:var(--o)}
.vd-who .sep{font-style:normal}
.vd-rec .pct{display:flex;gap:8px}
.vd-g .lg-toc ol{background:#fff}
.vd-g .lg-toc .btn{margin-top:24px}
.vd-g .lg-toc li a.on{color:var(--o)}
.vd-tl{max-width:980px}
.tl{list-style:none;padding:0;margin:0;position:relative}
.tl li:not(:last-child):after{content:"";position:absolute;left:7px;top:24px;bottom:2px;border-left:2px dotted var(--o)}
.tl li{position:relative;padding:0 0 34px 44px}
.tl li:last-child{padding-bottom:0}
.tl li:before{content:"";position:absolute;left:0;top:5px;width:16px;height:16px;border-radius:50%;background:var(--o);box-shadow:0 0 0 5px var(--soft)}
.tl b{font-size:19px;letter-spacing:-.015em}
.tl p{color:var(--g);margin-top:6px;max-width:68ch;line-height:1.6}
.rl{list-style:none;padding:0;margin:0;border-top:2px solid var(--ink)}
.rl a{display:grid;grid-template-columns:minmax(0,1fr) auto 30px;gap:20px;align-items:center;padding:20px 0;border-bottom:1px solid var(--line);transition:padding .35s cubic-bezier(.16,1,.3,1)}
.rl span{font-weight:600;font-size:clamp(17px,1.4vw,20px)}
.rl small{color:var(--g);font-size:14px}
.rl i{font-style:normal;text-align:right;transition:transform .35s}
.rl a:hover{padding-left:12px}.rl a:hover span,.rl a:hover i{color:var(--o)}.rl a:hover i{transform:translateX(4px)}
@media (max-width:860px){.vc{grid-template-columns:minmax(0,1fr);gap:20px}.vh-btns{width:100%}.vh-btns .btn{flex:1 1 auto;justify-content:center}
 .vd-rec{grid-template-columns:minmax(0,1fr);gap:22px;padding:26px 20px;justify-items:start}.vd-ph>span{width:110px}.vd-q{font-size:17px;-webkit-line-clamp:4}.vd-who{flex-direction:column;align-items:stretch}.vd-who .sep{display:none}.vd-who small a{display:block;margin-top:2px}.vd-rec .pct a{flex:1 1 0;justify-content:center;padding:13px 14px}.rl a{grid-template-columns:minmax(0,1fr) 24px}.rl small{grid-row:2}}
/* Juridische pagina's */
.lg-h{padding:clamp(130px,14vw,190px) 0 clamp(40px,5vw,64px);border-bottom:1px solid var(--line)}
.lg-h .mono{display:block;color:var(--o);margin-bottom:16px}
.lg-h h1{font-size:clamp(40px,5vw,72px);letter-spacing:-.04em}
.lg-h p{color:var(--g);max-width:60ch;margin-top:16px;font-size:clamp(17px,1.3vw,19px)}
.lg-h .lg-u{font-size:14px;margin-top:10px}
.lg-g{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,8fr);gap:clamp(32px,6vw,96px);align-items:start}
.lg-toc{position:sticky;top:110px}
.lg-toc .mono{display:block;color:var(--g);margin-bottom:14px}
.lg-toc ol{list-style:none;padding:0;margin:0;border-top:1px solid var(--line)}
.lg-toc li a{display:block;padding:10px 0;border-bottom:1px solid var(--line);font-size:15px;color:var(--g);transition:color .2s,padding .3s}
.lg-toc li a:hover{color:var(--ink);padding-left:6px}
.lg-x{display:grid;gap:8px;margin-top:28px;font-size:14px;font-weight:600}
.lg-x a[aria-current]{color:var(--o)}
.lg-b section{scroll-margin-top:110px;padding:0 0 8px}
.oo.lg{padding-top:clamp(48px,6vw,80px)}
.lg-b section+section h2{border-top:1px solid var(--line);padding-top:40px}
.lg-b h2{margin-top:40px}
.lg-b section:first-child h2{margin-top:0}
.lg-b p{font-size:17px;line-height:1.7;color:#3a3a3c}
.lg-b a{color:var(--o);text-decoration:underline;text-underline-offset:3px}
.lg-t{width:100%;border-collapse:collapse;margin-top:22px;font-size:15px}
.lg-t th{text-align:left;font:500 12px/1.2 "Geist Mono",monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--g);padding:0 12px 12px 0;border-bottom:2px solid var(--ink)}
.lg-t td{padding:14px 12px 14px 0;border-bottom:1px solid var(--line);vertical-align:top}
.lg-t td:first-child{font-weight:600}
.ft-legal{display:flex;gap:22px;flex-wrap:wrap}
.gj-btns .btn svg{width:18px;height:18px;flex:none}
.ft-legal a{color:rgba(255,255,255,.6);transition:color .2s}.ft-legal a:hover{color:#fff}
.cmap-ok{width:100%;height:100%;min-height:inherit;display:grid;place-content:center;gap:6px;text-align:center;background:var(--soft) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='40' height='40'%3E%3Cpath d='M40 0H0v40' fill='none' stroke='%23e4e4e2'/%3E%3C/svg%3E");border:0;cursor:pointer;font:inherit;color:var(--ink)}
.cmap-ok b{font-size:17px}.cmap-ok small{color:var(--g)}.cmap-ok:hover b{color:var(--o)}
@media (max-width:860px){.lg-g{grid-template-columns:minmax(0,1fr)}.lg-toc{position:static}.lg-t{display:block;overflow-x:auto}}
/* NDT */
.gcode{display:inline-block;font:600 clamp(30px,2.6vw,40px)/1 Geist,system-ui,sans-serif;letter-spacing:-.04em;color:var(--o);margin-bottom:18px}
.ck{list-style:none;padding:0;margin:0;border-top:1px solid var(--line)}
.ck li{position:relative;padding:16px 0 16px 34px;border-bottom:1px solid var(--line);font-size:17px}
.ck li:before{content:"";position:absolute;left:4px;top:23px;width:12px;height:7px;border-left:2px solid var(--o);border-bottom:2px solid var(--o);transform:rotate(-45deg)}
.ck-h{font:500 12px/1 "Geist Mono",monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--g);margin:40px 0 14px}
.tagline{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 24px;font-size:16px;font-weight:600}
/* CV-wizard */
.wz-w{max-width:900px}
.wz,.wz-done{scroll-margin-top:96px}
.wz fieldset{border:0;padding:0;margin:0;min-width:0;animation:wzin .45s cubic-bezier(.16,1,.3,1)}
@keyframes wzin{from{opacity:0;transform:translateX(18px)}}
.wz legend{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.wz .form{margin-top:0}
.wz-prog{list-style:none;padding:0;margin:0 0 14px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;font-size:14px;font-weight:600;color:var(--g)}
.wz-prog li{display:flex;align-items:center;gap:10px;transition:color .3s}
.wz-prog span{display:grid;place-items:center;width:28px;height:28px;flex:none;border:1.5px solid var(--line);font-size:13px;transition:background .3s,border-color .3s,color .3s}
.wz-prog li.on{color:var(--ink)}.wz-prog li.on span{border-color:var(--o);color:var(--o)}
.wz-prog li.done{color:var(--ink)}.wz-prog li.done span{background:var(--o);border-color:var(--o);color:#fff}
.wz-bar{height:3px;background:var(--line);margin-bottom:clamp(28px,4vw,44px)}
.wz-bar i{display:block;height:100%;width:25%;background:var(--o);transition:width .6s cubic-bezier(.16,1,.3,1)}
.wz-l{font-weight:600;margin:30px 0 12px}.wz-l small{color:var(--g);font-weight:400;margin-left:8px}
.chips-ck{display:flex;flex-wrap:wrap;gap:10px}
.chip-ck input{position:absolute;opacity:0;pointer-events:none}
.chip-ck span{display:inline-flex;align-items:center;gap:8px;padding:11px 16px;border:1px solid var(--line);background:#fff;font-size:15px;cursor:pointer;transition:border-color .2s,background .2s,color .2s}
.chip-ck span:hover{border-color:var(--ink)}
.chip-ck input:checked+span{background:var(--ink);border-color:var(--ink);color:#fff}
.chip-ck input:checked+span:before{content:"✓";color:var(--o);font-weight:700}
.chip-ck input:focus-visible+span{outline:2px solid var(--o);outline-offset:2px}
.drop{display:grid;gap:6px;place-items:center;text-align:center;padding:clamp(34px,5vw,56px) 20px;border:2px dashed var(--line);background:var(--soft);cursor:pointer;margin-bottom:24px;transition:border-color .25s,background .25s}
.drop:hover,.drop.over{border-color:var(--o);background:#fff}
.drop input{position:absolute;opacity:0;width:1px;height:1px}
.drop small{color:var(--g)}
.drop-f{font-weight:600;color:var(--o)}
.drop b{font-size:17px}
.drop-i{display:grid;place-items:center;width:52px;height:52px;background:#fff;border:1px solid var(--line);color:var(--o);margin-bottom:6px;transition:background .25s,color .25s,transform .35s cubic-bezier(.16,1,.3,1)}
.drop-i svg{width:24px;height:24px}
.drop:hover .drop-i,.drop.over .drop-i{background:var(--o);color:#fff;transform:translateY(-3px)}
.drop.sm{padding:26px 20px;margin-bottom:0}
.f label.drop{font:400 16px/1.5 Geist,system-ui,sans-serif;letter-spacing:0;text-transform:none;color:var(--ink);margin:0}
.f label.drop small{font-size:14px;color:var(--g)}
.drop.sm .drop-i{width:44px;height:44px}
.drop:focus-within{outline:2px solid var(--o);outline-offset:2px}
.flab{display:block;font:500 12px/1.2 "Geist Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--g);margin-bottom:10px}
.drop.has{border-style:solid;border-color:var(--o)}
.wz-sum{margin:26px 0 18px;padding:18px 20px;border-left:3px solid var(--o);background:var(--soft);font-size:15px;line-height:1.7}
.wz-sum:empty{display:none}.wz-sum b{display:inline-block;min-width:130px}
.wz-ok{display:flex;gap:12px;align-items:flex-start;font-size:15px;margin:6px 0 22px;cursor:pointer}
.wz-ok input{accent-color:var(--o);width:18px;height:18px;margin-top:3px;flex:none}
.wz-nav{display:flex;justify-content:space-between;gap:12px;margin-top:32px}
.wz-nav [data-next]{margin-left:auto}
.wz-nav [hidden]{display:none}
.wz .ts{margin:4px 0 16px}
.wz-done{animation:wzin .6s cubic-bezier(.16,1,.3,1)}
.wz-done .mono{color:var(--o)}
.wz-done h3{font-size:clamp(26px,2.6vw,36px);margin:12px 0 24px}
.wz-done ol{list-style:none;padding:0;margin:0 0 30px;counter-reset:d;border-top:1px solid var(--line)}
.wz-done li{counter-increment:d;display:grid;grid-template-columns:44px minmax(0,1fr);padding:18px 0;border-bottom:1px solid var(--line);color:var(--g)}
.wz-done li:before{content:counter(d);grid-row:span 2;font-weight:700;color:var(--o)}
.wz-done li b{color:var(--ink);display:block}
.wz.sent fieldset,.wz.sent .wz-nav,.wz.sent .wz-prog,.wz.sent .wz-bar{display:none}

/* Diensten + Nieuws: rustige grids, zelfde kopritme als Over ons */
.oh-p{color:var(--g);max-width:62ch;margin-top:18px;font-size:clamp(17px,1.3vw,19px);line-height:1.6}
.gg{display:grid;gap:clamp(16px,2vw,28px)}
.gg.g2{grid-template-columns:repeat(2,minmax(0,1fr))}
.gg.g3{grid-template-columns:repeat(3,minmax(0,1fr))}
.gc{background:#fff;border:1px solid var(--line);padding:clamp(26px,3vw,40px);transition:border-color .3s,transform .5s cubic-bezier(.16,1,.3,1),box-shadow .5s}
.gc:hover{border-color:var(--ink);transform:translateY(-3px);box-shadow:0 22px 50px -30px rgba(11,11,12,.3)}
.gn{display:block;font:500 13px/1 "Geist Mono",monospace;color:var(--o);letter-spacing:.08em;margin-bottom:18px}
.gc h3,.gl h3{font-size:clamp(21px,1.7vw,26px);letter-spacing:-.025em;margin-bottom:10px}
.gc p,.gl p{color:var(--g);line-height:1.6}
.gc .fl{margin-top:20px}
.gl{display:grid;gap:clamp(24px,3vw,44px) clamp(24px,3vw,48px)}
.gl.g4{grid-template-columns:repeat(4,minmax(0,1fr))}
.gl.g3{grid-template-columns:repeat(3,minmax(0,1fr))}
.gl>div{border-top:2px solid var(--ink);padding-top:22px}
.ac{display:flex;flex-direction:column;background:#fff;border:1px solid var(--line);transition:transform .5s cubic-bezier(.16,1,.3,1),box-shadow .5s}
.ac:hover{transform:translateY(-4px);box-shadow:0 24px 54px -30px rgba(11,11,12,.32)}
.ac .ai{aspect-ratio:16/9;overflow:hidden}
.ac .ai img{width:100%;height:100%;object-fit:cover;transition:transform 1s cubic-bezier(.16,1,.3,1)}
.ac:hover .ai img{transform:scale(1.05)}
.ac .mono{display:block;color:var(--g);margin:22px 24px 10px}
.ac h3{font-size:21px;letter-spacing:-.02em;line-height:1.25;margin:0 24px 10px}
.ac p{color:var(--g);font-size:15px;line-height:1.55;margin:0 24px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.ac .go{margin:auto 24px 24px;padding-top:18px;font-weight:600;font-size:14px;display:inline-flex;gap:8px}
.ac:hover .go{color:var(--o)}
@media (max-width:1000px){.gl.g4{grid-template-columns:repeat(2,minmax(0,1fr))}.gg.g3,.gl.g3{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:700px){.gg.g2,.gg.g3,.gl.g3,.gl.g4{grid-template-columns:minmax(0,1fr)}}
/* Over ons: één ritme. Elke sectie zelfde kop (label + h2), zelfde witruimte, max één foto-moment */
.oo{padding:clamp(72px,9vw,128px) 0}
.oo.soft{background:var(--soft)}
.oh{margin-bottom:clamp(32px,4vw,56px)}
.oh .mono{display:block;color:var(--o);margin-bottom:14px}
.oh h2{font-size:clamp(32px,3.6vw,52px);max-width:20ch}
.dark .oh h2{color:#fff}
.oh.row h2{max-width:none}
.oh.row{display:flex;justify-content:space-between;align-items:end;gap:24px;flex-wrap:wrap}
.oo-cols{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,4fr);gap:clamp(32px,6vw,110px);align-items:start}
.oo-stats{margin:0;display:grid;gap:0;border-top:1px solid var(--line)}
.oo-stats div{padding:22px 0;border-bottom:1px solid var(--line);display:flex;align-items:baseline;gap:18px}
.oo-stats dt{font-size:clamp(36px,3.4vw,52px);font-weight:600;letter-spacing:-.04em;line-height:1;min-width:3.2ch;color:var(--ink)}
.oo-stats dd{margin:0;color:var(--g);font-size:16px}
.oo-mv{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(24px,4vw,64px)}
.oo-mv div{border-top:2px solid var(--ink);padding-top:24px}
.oo-mv h3{font:500 12px/1 "Geist Mono",monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--o);margin-bottom:16px}
.oo-mv p{font-size:clamp(19px,1.6vw,24px);line-height:1.45;font-weight:500;letter-spacing:-.015em;color:var(--ink)}
.kvs{padding:clamp(72px,9vw,128px) 0}
@media (max-width:860px){.oo-cols,.oo-mv{grid-template-columns:minmax(0,1fr)}}
/* Vacatures: kandidatenroute zonder foto, lijn tekent zich bij scrollen, stappen ploppen erin */
.roadh{display:flex;justify-content:space-between;align-items:end;gap:28px;flex-wrap:wrap;margin-bottom:clamp(48px,6vw,88px)}
.roadh h2{font-size:clamp(32px,4vw,58px);color:#fff;max-width:17ch}
.roadh em{font-style:normal;color:var(--o)}
.road{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:clamp(16px,2vw,28px);position:relative}
.road:before,.road:after{content:"";position:absolute;left:0;right:0;top:34px;height:2px;background:rgba(255,255,255,.14)}
.road:after{background:var(--o);transform:scaleX(0);transform-origin:left;transition:transform 1.6s cubic-bezier(.65,0,.35,1) .2s}
.road.in:after{transform:scaleX(1)}
.road li{position:relative;z-index:1;padding:0 4px 0 0;opacity:0;transform:translateY(34px) scale(.96);transition:opacity .6s var(--d),transform .9s cubic-bezier(.34,1.56,.64,1) var(--d)}
.road.in li{opacity:1;transform:none}
.rn{display:grid;place-items:center;width:70px;height:70px;margin-bottom:28px;background:var(--ink);border:2px solid rgba(255,255,255,.25);font:600 28px/1 Geist,system-ui,sans-serif;color:#fff;transition:background .35s,border-color .35s,transform .5s cubic-bezier(.34,1.56,.64,1)}
.road.in li .rn{border-color:var(--o)}
.road h3{font-size:clamp(21px,1.8vw,27px);color:#fff;margin-bottom:10px;transition:color .3s}
.road p{font-size:16px;line-height:1.6;color:rgba(255,255,255,.72);max-width:30ch}
.road li:hover .rn{background:var(--o);transform:rotate(-8deg) scale(1.08)}
.road li:hover h3{color:var(--o)}
@media (max-width:860px){.road{grid-template-columns:minmax(0,1fr);gap:36px;padding-left:0}
 .road:before,.road:after{left:34px;right:auto;top:0;bottom:0;width:2px;height:auto}
 .road:after{transform:scaleY(0);transform-origin:top}.road.in:after{transform:scaleY(1)}
 .road li{display:grid;grid-template-columns:70px minmax(0,1fr);column-gap:20px}.road li .rn{grid-row:span 2;margin:0}}
@media (prefers-reduced-motion:reduce){.road li,.road:after{transition:none;opacity:1;transform:none}}
/* Over ons: kernwaarden = 4 fotopanelen, openen bij hover, rijzen gestaffeld op bij scrollen */
.kvh{display:flex;justify-content:space-between;align-items:end;gap:24px;margin-bottom:clamp(28px,4vw,48px)}
.kvh .mono{color:var(--o);order:2}
.kvh h2{font-size:clamp(34px,4.4vw,64px);color:#fff}
.kv{display:flex;gap:2px;height:clamp(420px,62vh,560px)}
.kvp{position:relative;flex:1;overflow:hidden;background:#000;color:#fff;cursor:default;transition:flex .8s cubic-bezier(.16,1,.3,1);
 clip-path:inset(100% 0 0 0);transition:flex .8s cubic-bezier(.16,1,.3,1),clip-path 1.1s cubic-bezier(.16,1,.3,1) var(--d)}
.kv.in .kvp{clip-path:inset(0 0 0 0)}
.kvp img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:.45;transform:scale(1.12);transition:opacity .7s,transform 1.4s cubic-bezier(.16,1,.3,1)}
.kv.in .kvp img{transform:scale(1)}
.kvp:after{content:"";position:absolute;inset:0;background:linear-gradient(0deg,rgba(5,7,10,.92),rgba(5,7,10,.15) 65%)}
.kvn{position:absolute;z-index:2;top:22px;left:24px;font:500 13px/1 "Geist Mono",monospace;color:var(--o);letter-spacing:.08em}
.kvt{position:absolute;z-index:2;left:24px;right:24px;bottom:26px}
.kvt h3{font-size:clamp(22px,2vw,32px);letter-spacing:-.03em;position:relative;padding-bottom:14px}
.kvt h3:after{content:"";position:absolute;left:0;bottom:0;height:2px;width:32px;background:var(--o);transition:width .7s cubic-bezier(.16,1,.3,1)}
.kvt p{max-width:34ch;font-size:16px;line-height:1.55;color:rgba(255,255,255,.85);margin-top:14px;opacity:0;transform:translateY(14px);max-height:0;transition:opacity .5s,transform .7s cubic-bezier(.16,1,.3,1),max-height .7s}
.kv:hover .kvp{flex:.8}
.kv .kvp:hover{flex:2.2}
.kvp:hover img{opacity:.8;transform:scale(1.04)}
.kvp:hover .kvt p{opacity:1;transform:none;max-height:9em}
.kvp:hover .kvt h3:after{width:100%}
@media (hover:none),(max-width:860px){.kvt p{opacity:1;transform:none;max-height:none}.kvp img{opacity:.6}}
@media (max-width:860px){.kvh{flex-direction:column;align-items:start}.kvh .mono{order:0}.kv{height:auto}.kv .kvp{min-height:440px;flex:0 0 84%}}
@media (prefers-reduced-motion:reduce){.kvp,.kv .kvp{clip-path:none;transition:none}.kvp img{transform:none}}
/* Over ons: alleen tekst, kop links, lopende tekst rechts */
.story{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:clamp(28px,5vw,80px);align-items:start}
.story h2{font-size:clamp(34px,4vw,60px)}
.story-tx p{font-size:clamp(18px,1.4vw,21px);line-height:1.65;color:var(--ink);margin-bottom:1.1em}
.story-tx p:last-child{margin-bottom:0}
@media (max-width:860px){.story{grid-template-columns:minmax(0,1fr);gap:20px}}
.sticky .tx>*+*{margin-top:26px}
.sticky .tx p{color:var(--g)}
.dark .sticky .tx p{color:rgba(255,255,255,.7)}
.sticky .tx h2{font-size:clamp(28px,3.4vw,52px);max-width:16ch}
@media (max-width:860px){.sticky{grid-template-columns:minmax(0,1fr)}.sticky>.ph{position:relative;top:auto;height:auto;min-height:0;aspect-ratio:16/9}}

/* TWEE GROTE FOTOKAARTEN */
.duo{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.duo>*{position:relative;display:flex;flex-direction:column;justify-content:flex-end;min-height:400px;padding:clamp(24px,3vw,38px);color:#fff;background:#000;overflow:hidden}
.duo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:transform 1.3s cubic-bezier(.16,1,.3,1)}
.duo>*:hover img{transform:scale(1.06)}
.duo>*:after{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(5,7,10,.15) 10%,rgba(5,7,10,.88) 62%)}
.duo>*>:not(img){position:relative;z-index:2}
.duo img{z-index:0}
.duo h3{font-size:clamp(26px,2.6vw,38px);margin:12px 0 10px;max-width:14ch}
.duo p{color:rgba(255,255,255,.78);max-width:40ch}
.duo .go{margin-top:22px;font-weight:600;display:inline-flex;gap:10px;align-items:center}
.duo .mono{color:#fff;opacity:.85;border-left:3px solid var(--o);padding-left:9px}
@media (max-width:760px){.duo{grid-template-columns:1fr}}

/* ARTIKELTEKST */
.prose{max-width:70ch}
.prose p{margin-top:22px;font-size:18px}
.prose p:first-child{margin-top:0}
.prose h2{font-size:clamp(24px,2.6vw,36px);margin-top:46px}
.prose a{color:var(--o2);text-decoration:underline;text-underline-offset:3px}
.faq{border-top:1px solid var(--line);margin-top:18px}
.faq details{border-bottom:1px solid var(--line);padding:18px 0}
.faq summary{cursor:pointer;font-weight:600;list-style:none;display:flex;justify-content:space-between;gap:16px}
.faq summary::-webkit-details-marker{display:none}
.faq summary:after{content:"+";color:var(--o);font-size:22px;line-height:1}
.faq details[open] summary:after{content:"\2212"}
.faq details p{margin-top:10px;color:var(--g)}
.prose ul{list-style:none;padding:0;margin-top:24px}
.prose li{position:relative;padding:11px 0 11px 28px;border-bottom:1px solid var(--line)}
.prose li:first-child{border-top:1px solid var(--line)}
.prose li:before{content:"";position:absolute;left:0;top:21px;width:14px;height:1px;background:var(--o)}
.prose strong{font-weight:600}

/* ZIJKAART (vacature, artikel) */
.aside{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:clamp(32px,5vw,80px);align-items:start}
.card{position:sticky;top:96px;background:var(--soft);padding:clamp(24px,3vw,32px)}
.card h3{font-size:24px}
.card p{color:var(--g);font-size:15px;margin-top:12px}
.card .btn{width:100%;justify-content:center;margin-top:8px}
.card .btn+.btn{margin-top:10px}
.card dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:11px 20px;margin:22px 0 24px;font-size:15px}
.card dt{font:500 11px/1.7 "Geist Mono",monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--g)}
.card dd{margin:0;font-weight:500}
@media (max-width:1000px){.aside{grid-template-columns:1fr}.card{position:static}}

/* FORMULIEREN (regel 10: versturen niets) */
.form{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.f{display:flex;flex-direction:column;gap:7px;min-width:0}
.f.full{grid-column:1/-1}
.f label{font:500 11px/1 "Geist Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--g)}
.f input,.f select,.f textarea{font:inherit;font-size:16px;padding:14px 15px;border:1px solid var(--line);background:#fff;border-radius:0;color:inherit;width:100%;max-width:100%}
.f input:focus,.f select:focus,.f textarea:focus{outline:none;border-color:var(--ink)}
.f textarea{min-height:150px;resize:vertical}
.f input[type=file]{background:var(--soft);padding:13px}
.f small{color:var(--g);font-size:13px}
.f input[readonly]{background:var(--soft);color:var(--g)}
.form .btn{grid-column:1/-1;justify-self:start}
.note{grid-column:1/-1;border-left:3px solid var(--o);background:var(--soft);padding:15px 18px;font-size:15px}
.note a{text-decoration:underline;font-weight:600}
.note[hidden]{display:none}
.note.err{border-left-color:#d93025}
.prefill{border-left:3px solid var(--o);padding:13px 16px;background:var(--soft);font-size:15px}
.prefill b{font-weight:600}
.form .prefill{grid-column:1/-1}
.prefill[hidden]{display:none}
@media (max-width:760px){.form{grid-template-columns:1fr}.form .btn{width:100%;justify-content:center}}

/* TABS (geen kaders, alleen een oranje onderstreping) */
.tabs{display:flex;gap:30px;border-bottom:1px solid var(--line);margin-bottom:clamp(32px,4vw,52px)}
.tabs button{background:none;border:0;border-bottom:2px solid transparent;margin-bottom:-1px;padding:0 0 16px;font:600 16px/1 inherit;color:var(--g);cursor:pointer;transition:color .2s}
.tabs button:hover{color:var(--ink)}
#opdrachtgever{scroll-margin-top:110px}
.tabs button[aria-selected=true]{color:var(--ink);border-bottom-color:var(--o)}
[data-pane][hidden]{display:none}

/* ZOEKBALK + TELLER vacaturelijst */
.vsearch{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:16px;align-items:center;margin-bottom:22px}
.vsearch input{font:inherit;font-size:17px;padding:16px 18px;border:1px solid var(--line);background:#fff;width:100%;border-radius:0}
.vsearch input:focus{outline:none;border-color:var(--ink)}
.vcount{font:500 12px/1 "Geist Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--g);white-space:nowrap}
.vcount b{color:var(--o)}
.vr[hidden]{display:none!important}
.vempty{padding:40px 0;color:var(--g)}
.vempty[hidden]{display:none}
@media (max-width:560px){.vsearch{grid-template-columns:1fr}}

/* TEAMKAARTEN */
.pgrid{display:grid;grid-template-columns:repeat(3,minmax(0,280px));gap:clamp(20px,3vw,44px)}
.pgrid .p{overflow:hidden}
.tm .oh{text-align:center}.tm .oh h2{margin-inline:auto;max-width:none;text-wrap:balance}
.tm .pgrid{justify-content:center}
.tm .pgrid .p{text-align:center}
.tm .pgrid .p a.wa{justify-content:center}
.tm .tm-c{display:table;margin:clamp(36px,4vw,56px) auto 0}
.pgrid .p img{aspect-ratio:1;object-position:50% 20%;transition:transform .9s cubic-bezier(.16,1,.3,1),filter .5s}
.pgrid .p:hover img{transform:scale(1.04);filter:none}
.pgrid .p a{display:block;font-size:14px;font-weight:600;margin-top:8px;overflow-wrap:anywhere}
.pgrid .p a.wa{display:inline-flex}
.pgrid .p a:hover{color:var(--o)}
.pct{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap}
.tm .pct{justify-content:center}
.pgrid .p .pct a,.vh .pct a,.vd-rec .pct a{display:inline-flex;align-items:center;gap:8px;margin:0;padding:10px 14px;border:1px solid var(--line);font-size:14px;font-weight:600;transition:background .25s,border-color .25s,color .25s}
.pgrid .p .pct svg,.vh .pct svg,.vd-rec .pct svg{width:17px;height:17px;flex:none}
.pgrid .p .pct .wa svg,.vh .pct .wa svg,.vd-rec .pct .wa svg{color:#25d366}
.pgrid .p .pct .tel,.vh .pct .tel,.vd-rec .pct .tel{background:var(--ink);border-color:var(--ink);color:#fff}
.pgrid .p .pct .wa:hover,.vh .pct .wa:hover,.vd-rec .pct .wa:hover{border-color:#25d366;color:var(--ink)}
.pgrid .p .pct .tel:hover,.vh .pct .tel:hover,.vd-rec .pct .tel:hover{background:var(--o);border-color:var(--o);color:#fff}
.pgrid .p .rl{color:var(--g);font-size:14px;display:block;margin-top:2px}
.dark .pgrid .p .rl{color:rgba(255,255,255,.6)}
@media (max-width:760px){.pgrid{grid-template-columns:minmax(0,1fr)}.pgrid .p img{aspect-ratio:4/3}}

.cl{color:var(--g);margin-bottom:22px;display:block}

/* kleine hulpklassen */
.tight{padding-top:0}
.mt{margin-top:clamp(32px,4vw,56px)}
.dark h2,.dark h3{color:#fff}
.dark .head h2{color:#fff}
.dark .btn.l{border-color:rgba(255,255,255,.3);color:#fff}
.dark .btn.l{--sweep:#fff}.dark .btn.l:hover,.dark a:hover>.btn.l{border-color:#fff;color:var(--ink)}
.dark .vlist{border-top-color:rgba(255,255,255,.3)}
.dark .vr{border-bottom-color:rgba(255,255,255,.14)}
.dark .vm,.dark .vd{color:rgba(255,255,255,.6)}
.quote{font-size:clamp(22px,2.4vw,34px);font-weight:600;letter-spacing:-.025em;line-height:1.3;max-width:28ch}
.quote cite{display:block;font-style:normal;font-size:14px;font-weight:400;color:var(--g);margin-top:20px;letter-spacing:0}
.dark .quote cite{color:rgba(255,255,255,.6)}

/* MOBIEL: rustiger typografie, afwisseling slider/stapel, niets over de tekst */
@media (max-width:760px){
 body{font-size:16px}
 .hero h1{font-size:clamp(34px,10vw,40px)}
 .phero h1{font-size:clamp(30px,9vw,36px)}
 body h2:not(.sr){font-size:clamp(24px,7vw,28px);max-width:none}
 .vh h1{font-size:clamp(28px,8.4vw,34px)}
 .oh-p,.story-tx p,.leadtx,.hero p.sub,.phero .sub,.prose p,.lg-b p,.oo-mv p,.vd-q,.ft-news p{font-size:15.5px;line-height:1.6}
 .gc h3,.gl h3,.ac h3,.vc h3{font-size:19px}
 .gc p,.gl p,.ac p,.vc p,.tl p{font-size:15px}
 .oo,.kvs{padding:56px 0}
 .oh{margin-bottom:28px}
 .oo-stats dt{font-size:34px}
 /* vacaturelijst compact */
 .vc{padding:20px;gap:16px}.vc p{display:none}.vc-go i{width:38px;height:38px}
 /* gestapelde secties */
 .trust{grid-template-columns:1fr 1fr}.trust div{padding:22px 16px}.trust div+div{border-top:0}
 .trust div:nth-child(n+3){border-top:1px solid var(--line)}.trust div:nth-child(even){border-left:1px solid var(--line)}
 .trust b{font-size:34px}
 .gl.g3{grid-template-columns:1fr 1fr;gap:22px 16px}.gl>div{padding-top:14px}
 /* handmatige slider: stippen eronder i.p.v. balkjes */
 .gg.st>.gc,.gg.st>.ac{border:1px solid var(--line)!important}
 .tm .pgrid.st{justify-content:flex-start}
 .segs.dots{justify-content:center;gap:8px;margin:18px 0 0}
 .segs.dots i{flex:0 0 7px;height:7px;border-radius:50%;transition:background .3s,flex-basis .3s}
 .segs.dots i:before{display:none}
 .segs.dots i.on{background:var(--o);flex-basis:22px;border-radius:4px}
 .dark .segs.dots i{background:rgba(255,255,255,.3)}.dark .segs.dots i.on{background:var(--o)}
 /* logo-slider kleiner */
 .logos{padding:18px 0}.track{zoom:.6}
 /* footer */
 .ft-news{padding:44px 0;gap:22px}
 .ft{gap:34px 20px;padding-top:40px}
 .ft-contact{order:-1}.ft-brand{order:9;display:flex;flex-direction:column;align-items:flex-start;padding-top:26px;border-top:1px solid rgba(255,255,255,.1)}
 .ft>div:nth-child(2){grid-row:span 2}
 .ft-contact .big{display:flex;justify-content:space-between;align-items:center;padding:15px 16px;border:1px solid rgba(255,255,255,.18);margin-bottom:8px;font-size:17px}
 .ft-contact .big:after{content:"\2192";color:var(--o)}
 .ft h3{margin-bottom:14px}.ft ul{gap:12px}
 .ft-logo{height:40px;margin-bottom:12px}.ft .tg{font-size:16px;margin-bottom:18px}.ft-cert img{height:30px}
 .ft-bot{flex-direction:column;align-items:flex-start;gap:14px;margin-top:36px}
 .ft-legal{gap:10px 18px}
}
@media (max-width:560px){.ft{grid-template-columns:1fr 1fr}}
"""

# --------------------------------------------------------------------------
# SHARED_JS = de scripts uit index.html, nu defensief (elke pagina laadt ze).
# --------------------------------------------------------------------------
SHARED_JS = r"""// Gedeelde scripts voor alle previewpagina's. Gegenereerd door build.py.
const VACT=__VACT__;

(()=>{const track=document.getElementById("track");if(!track)return;
 const A={"bilfinger":3.81,"smulders":5.28,"damen":4.69,"deme":3.72,"ihc":1.68,"intero":3.54,"J-de-jonge":1.33,"kiwa":2.84,"hollandia":3.51,"one-dyas":1.45,"elia":2.67,"feadship":3.35,"mercon":1.45,"verwater":8.59,"sew":3.15,"spie":2.31,"strukton":4.28,"van-oord":1.48,"im-offshore":2.28,"robust-structures":4.02,"oceanco":6.49,"mercury":3.24};
 const own=new URL("logos/",document.querySelector('script[src*="assets/site"]').src);
 // gelijk visueel oppervlak per logo (bijgesneden bestanden): h = sqrt(opp/ar), begrensd
 const h=Object.entries(A).map(([s,a])=>{const hh=Math.min(58,Math.max(22,Math.sqrt(4200/a)));return `<img src="${own}${s}.webp" alt="${s}" style="height:${hh.toFixed(0)}px;width:${(hh*a).toFixed(0)}px">`}).join("");
 track.innerHTML=h+h.replace(/<img/g,'<img aria-hidden="true"');})();

(()=>{const nav=document.getElementById("nav"),top=document.querySelector(".hero h1,.phero h1");if(!nav||!top)return;
 new IntersectionObserver(([e])=>nav.classList.toggle("solid",!e.isIntersecting),{rootMargin:"-80px 0px 0px 0px"}).observe(top);})();
 (()=>{const n=document.getElementById("nav"),m=document.getElementById("mmenu");if(!n)return;let y=scrollY,t=0;
  addEventListener("scroll",()=>{if(t)return;t=requestAnimationFrame(()=>{t=0;const d=scrollY-y;if(Math.abs(d)<6)return;
   n.classList.toggle("up",d>0&&scrollY>140&&!(m&&!m.hidden));y=scrollY;});},{passive:true});
  n.addEventListener("focusin",()=>n.classList.remove("up"));})();

// Intro: logo + dunne lijnen die knooppunten verbinden en snel door beeld schieten; daarna schuift het scherm omhoog weg. Eén keer per sessie, klik = overslaan.
(()=>{
  const intro=document.getElementById("intro");
  const reveal=()=>requestAnimationFrame(()=>document.body.classList.add("go"));
  if(!intro){reveal();return}
  if(matchMedia("(prefers-reduced-motion: reduce)").matches||sessionStorage.q4sIntro){intro.remove();reveal();return}
  sessionStorage.q4sIntro=1;
  const net=intro.querySelector(".net"),NS="http://www.w3.org/2000/svg";
  // knooppunten rondom het logo; elk punt verbindt met de volgende en soms met een verder punt
  const pts=[[4,18],[22,8],[38,30],[58,6],[80,22],[97,10],[88,48],[96,84],[72,70],[52,94],[30,76],[8,90],[14,52],[44,62],[66,40]];
  const segs=[];pts.forEach((p,k)=>{segs.push([p,pts[(k+1)%pts.length]]);if(k%3==0)segs.push([p,pts[(k+5)%pts.length]])});
  const W=innerWidth/100,H=innerHeight/100;net.setAttribute("viewBox",`0 0 ${innerWidth} ${innerHeight}`);
  segs.forEach(([[a,b],[c,e]],k)=>{const l=document.createElementNS(NS,"line"),x1=a*W,y1=b*H,x2=c*W,y2=e*H;
    Object.entries({x1,y1,x2,y2}).forEach(([n,v])=>l.setAttribute(n,v.toFixed(1)));l.style.setProperty("--L",Math.hypot(x2-x1,y2-y1).toFixed(1)+"px");
    if(k%4==1)l.setAttribute("class","o");
    l.style.setProperty("--d",(k*.02).toFixed(2)+"s");l.style.setProperty("--t",(0.4+(k%3)*.08).toFixed(2)+"s");net.append(l)});
  let done=false;
  const end=()=>{if(done)return;done=true;intro.classList.add("out");reveal();setTimeout(()=>intro.remove(),650)};
  setTimeout(end,900);
  intro.addEventListener("click",end);
})();


// Sectorshowcase: loopt elke 6s door. Hover = na 140ms die sector (geen flikkeren bij langs-scrollen), autoplay pauzeert zolang de muis erin staat
(()=>{const root=document.getElementById("sx");if(!root)return;
 const li=[...root.querySelectorAll("li")],bg=[...root.querySelectorAll(".sxbg img")],inf=[...root.querySelectorAll(".sxi")];
 let cur=0,t=0;
 const set=k=>{if(k===cur)return;cur=k;[li,bg,inf].forEach(l=>l.forEach((e,j)=>e.classList.toggle("on",j===k)))};
 li.forEach((e,k)=>{e.addEventListener("mouseenter",()=>{clearTimeout(t);t=setTimeout(()=>set(k),140)});
   e.addEventListener("mouseleave",()=>clearTimeout(t));
   e.addEventListener("click",()=>{clearTimeout(t);set(k)});
   e.querySelector("em").addEventListener("animationend",()=>set((k+1)%li.length))});})();

// Vacaturelijst: foto zweeft mee met de muis (alleen met muis)
(()=>{const fl=document.getElementById("vfloat");if(!fl||!matchMedia("(hover:hover)").matches)return;
 const rows=[...document.querySelectorAll(".vr")].filter(r=>r.querySelector("img"));
 if(!rows.length)return;
 rows.forEach(r=>{const i=r.querySelector("img").cloneNode();i.sizes="300px";i.loading="eager";fl.append(i)});
 const imgs=[...fl.children];let x=0,y=0,cx=0,cy=0,raf=0;
 const loop=()=>{cx+=(x-cx)*.15;cy+=(y-cy)*.15;fl.style.left=cx+"px";fl.style.top=cy+"px";raf=requestAnimationFrame(loop)};
 rows.forEach((r,k)=>{r.addEventListener("mouseenter",e=>{if(!fl.classList.contains("on")){cx=e.clientX;cy=e.clientY}
   fl.classList.add("on");imgs.forEach((im,j)=>im.classList.toggle("on",j===k));if(!raf)loop()});
   r.addEventListener("mouseleave",()=>{fl.classList.remove("on")})});
 addEventListener("pointermove",e=>{x=e.clientX;y=e.clientY},{passive:true});})();

// Fotoband opent zodra hij in beeld komt
(()=>{const bands=document.querySelectorAll(".band,.kv,.road");if(!bands.length)return;
 const io=new IntersectionObserver((es,o)=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");o.unobserve(e.target)}}),{threshold:.25});
 bands.forEach(b=>io.observe(b));})();

// Cijfers tellen op zodra ze in beeld komen; eindwaarde staat al in de HTML (crawlers, geen JS)
(()=>{const els=[...document.querySelectorAll("[data-n]")];
 if(!els.length||matchMedia("(prefers-reduced-motion: reduce)").matches)return;
 const run=el=>{const n=+el.dataset.n,suf=el.textContent.replace(/[\d.]/g,""),t0=performance.now(),d=1800;
   (function f(t){const p=Math.min((t-t0)/d,1),e=1-Math.pow(1-p,3);el.textContent=Math.round(n*e)+suf;if(p<1)requestAnimationFrame(f)})(t0)};
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){io.unobserve(e.target);run(e.target)}}),{threshold:.6});
 els.forEach(el=>{el.textContent="0"+el.textContent.replace(/[\d.]/g,"");io.observe(el)});})();
// Story-sliders (mobiel): segmentbalk, loopt zelf door, vasthouden = pauze, swipen mag altijd
(()=>{const mq=matchMedia("(max-width:760px)"),still=matchMedia("(prefers-reduced-motion: reduce)").matches;
 // homepage: altijd 4 vacatures, elke 2 dagen een andere set (zelfde set voor iedereen)
 document.querySelectorAll("[data-rotate]").forEach(l=>{const r=[...l.children],n=r.length;if(n<=4)return;
  const start=(Math.floor(Date.now()/1728e5)*4)%n;r.forEach((a,i)=>a.hidden=((i-start+n)%n)>=4);
  r.slice(start).concat(r.slice(0,start)).forEach(a=>l.appendChild(a));});
 document.querySelectorAll("[data-story]").forEach(tr=>{
  const sl=[...tr.children].filter(e=>!e.hidden),segs=document.createElement("div");segs.className="segs";
  if(!sl.length)return;
  const sw=tr.dataset.story==="swipe";
  segs.innerHTML=sl.map(()=>"<i></i>").join("");if(sw){segs.classList.add("dots");tr.after(segs)}else tr.before(segs);
  const box=tr.parentElement,bars=[...segs.children];if(tr.dataset.t)segs.style.setProperty("--t",tr.dataset.t);
  let cur=-1;
  const set=k=>{if(k===cur)return;cur=k;bars.forEach((b,j)=>{b.className=j<k?"done":""});
    void bars[k].offsetWidth;if(!still||sw)bars[k].className="on";sl.forEach((s,j)=>s.classList.toggle("act",j===k))};
  const go=k=>{k=(k+sl.length)%sl.length;tr.scrollTo({left:sl[k].offsetLeft-tr.offsetLeft-parseFloat(getComputedStyle(tr).paddingLeft||0),behavior:"smooth"});set(k)};
  bars.forEach((b,k)=>b.addEventListener("animationend",()=>{if(k===cur&&mq.matches&&!sw)go(k+1)}));
  if(sw)bars.forEach((b,k)=>b.addEventListener("click",()=>go(k)));
  const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)set(sl.indexOf(e.target))}),{root:tr,threshold:.6});
  const on=()=>{tr.classList.toggle("st",mq.matches);if(mq.matches){sl.forEach(s=>io.observe(s));if(cur<0)set(0)}else io.disconnect()};
  mq.addEventListener("change",on);on();
  tr.addEventListener("touchstart",()=>box.classList.add("hold"),{passive:true});
  tr.addEventListener("touchend",()=>box.classList.remove("hold"));
  new IntersectionObserver(([e])=>box.classList.toggle("hold",!e.isIntersecting)).observe(tr);
  tr.querySelectorAll(".tap").forEach(t=>t.addEventListener("click",()=>go(cur+(t.classList.contains("r")?1:-1))));
 });})();

// Turnstile (300 KB) pas laden als een formulier in de buurt komt of focus krijgt.
// Het formulier wordt gevolgd, niet de widget: die kan in een verborgen wizardstap staan.
(()=>{const fs=[...document.querySelectorAll(".cf-turnstile")].map(e=>e.closest("form")||e);if(!fs.length)return;let on=0;
 const go=()=>{if(on++)return;const s=document.createElement("script");s.src="https://challenges.cloudflare.com/turnstile/v0/api.js";s.async=true;document.head.append(s)};
 const io=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)){io.disconnect();go()}},{rootMargin:"1000px"});
 fs.forEach(f=>{io.observe(f);f.addEventListener("focusin",go,{once:true})});})();

addEventListener("load",()=>{const v=document.getElementById("hv");if(!v)return;v.src=new URL("../media/hero.mp4",document.querySelector('script[src*="assets/site"]').src);v.play().catch(()=>{})});

(()=>{const d=document.querySelector("details.lang");if(!d)return;
 d.querySelectorAll("a[hreflang]").forEach(a=>a.addEventListener("click",()=>{try{localStorage.q4sLang=a.hreflang}catch(e){}}));
 document.addEventListener("click",e=>{if(!d.contains(e.target))d.open=false});
 document.addEventListener("keydown",e=>{if(e.key==="Escape")d.open=false});})();
(()=>{const b=document.querySelector(".burger"),m=document.getElementById("mmenu");if(!b||!m)return;
 b.addEventListener("click",()=>{const o=m.hidden;m.hidden=!o;b.setAttribute("aria-expanded",o)});
 m.addEventListener("click",e=>{if(e.target.closest("a")){m.hidden=true;b.setAttribute("aria-expanded","false")}});})();

// Vacaturefilter: zoekveld + disciplinerij werken op de typografische rijen
(()=>{const root=document.getElementById("vfilter");if(!root)return;
 const q=root.querySelector("input"),chips=[...root.querySelectorAll(".chip")],
  rows=[...document.querySelectorAll("#vlist .vr,#vlist .vc")],cnt=document.getElementById("vcount"),
  empty=document.getElementById("vempty");
 let disc="";
 const apply=()=>{const t=q.value.trim().toLowerCase();let n=0;
  rows.forEach(r=>{const ok=(!disc||r.dataset.d===disc)&&(!t||r.dataset.q.includes(t));
   r.hidden=!ok;if(ok)n++});
  cnt.textContent=n;empty.hidden=n>0};
 q.addEventListener("input",apply);
 chips.forEach(c=>c.addEventListener("click",()=>{disc=c.dataset.d||"";
  chips.forEach(x=>x.classList.toggle("on",x===c));apply()}));
 apply();})();

// Tabs kandidaat / opdrachtgever (#opdrachtgever opent de tweede tab)
(()=>{const t=document.getElementById("tabs");if(!t)return;
 const btns=[...t.querySelectorAll("button")],panes=[...document.querySelectorAll("[data-pane]")];
 const go=k=>{btns.forEach((b,j)=>b.setAttribute("aria-selected",j===k));
  panes.forEach((p,j)=>{p.hidden=j!==k})};
 btns.forEach((b,k)=>b.addEventListener("click",()=>{go(k);
  history.replaceState(null,"",k?"#opdrachtgever":location.pathname+location.search)}));
 if(location.hash==="#opdrachtgever"){go(1);const p=document.getElementById("opdrachtgever");
  requestAnimationFrame(()=>{p.scrollIntoView({block:"start"});const i=p.querySelector("input");if(i)i.focus({preventScroll:true})})}else go(0);})();

// ?vacature=<slug> vult de functietitel voor
(()=>{const w=document.getElementById("prefill");if(!w)return;
 const slug=new URLSearchParams(location.search).get("vacature"),title=slug&&VACT[slug];
 if(!title)return;
 w.hidden=false;w.querySelector("b").textContent=title;
 const f=document.getElementById("f-vacature");if(f)f.value=title;})();

// CV-wizard: stap voor stap, valideert per stap, samenvatting, bevestiging
(()=>{const f=document.getElementById("wz");if(!f)return;
 const st=[...f.querySelectorAll("[data-step]")],pr=[...f.querySelectorAll(".wz-prog li")],bar=f.querySelector(".wz-bar i"),
  prev=f.querySelector("[data-prev]"),next=f.querySelector("[data-next]");let k=0;
 const show=(i,init)=>{k=i;st.forEach((s,j)=>s.hidden=j!==i);pr.forEach((p,j)=>p.className=j<i?"done":j===i?"on":"");
  bar.style.width=((i+1)/st.length*100)+"%";prev.hidden=i===0;next.hidden=i===st.length-1;
  if(i===st.length-1)sum();if(!init)f.scrollIntoView({block:"start",behavior:"smooth"});};
 const ok=()=>{for(const el of st[k].querySelectorAll("input,select,textarea")){
   if(el.tagName==="SELECT"&&el.required&&el.selectedIndex===0){el.setCustomValidity("Maak een keuze");}else el.setCustomValidity("");
   if(!el.checkValidity()){el.reportValidity();return false}}return true};
 next.addEventListener("click",()=>{if(ok())show(k+1)});prev.addEventListener("click",()=>show(k-1));
 const val=n=>[...f.querySelectorAll(`[name="${n}"]`)].filter(x=>x.type!=="checkbox"||x.checked).map(x=>x.type==="checkbox"?x.value:x.value).filter(Boolean).join(", ");
 const sum=()=>{const r=[["Naam",val("voornaam")+" "+val("achternaam")],["Contact",val("email")+" · "+val("telefoon")],["Beschikbaar",val("beschikbaarheid")],["Werkvorm",val("werkvorm")],["Werkgebied",val("werkgebied")]];
  f.querySelector("#wz-sum").innerHTML=r.filter(x=>x[1].trim()&&!/^Kies/.test(x[1])).map(([a,b])=>`<b>${a}</b>${b.replace(/</g,"&lt;")}`).join("<br>")};
 f.querySelectorAll("select").forEach(s=>s.required=true);
 f.addEventListener("submit",e=>{e.preventDefault();if(!ok())return;
  const ts=f.querySelector(".cf-turnstile");if(ts&&!(window.turnstile&&turnstile.getResponse(ts)))return;
  const b=f.querySelector("button[type=submit]");b.disabled=true;
  q4sSend(f).then(ok=>{b.disabled=false;if(!ok)return;
  f.querySelector("[data-name]").textContent=val("voornaam")?", "+val("voornaam"):"";
  f.classList.add("sent");f.querySelector(".wz-done").hidden=false;f.scrollIntoView({block:"start",behavior:"smooth"})})});
 show(0,1);})();

// Bestand kiezen: nette dropzone (klik of sleep), toont gekozen bestand
document.querySelectorAll(".drop").forEach(d=>{const fi=d.querySelector("input"),fn=d.querySelector(".drop-f");
 const shown=()=>{const x=fi.files[0];fn.textContent=x?"✓ "+x.name:"";d.classList.toggle("has",!!x)};
 fi.addEventListener("change",shown);["dragenter","dragover"].forEach(t=>d.addEventListener(t,e=>{e.preventDefault();d.classList.add("over")}));
 ["dragleave","drop"].forEach(t=>d.addEventListener(t,()=>d.classList.remove("over")));
 d.addEventListener("drop",e=>{e.preventDefault();if(e.dataTransfer.files.length){fi.files=e.dataTransfer.files;shown()}})});

// Vacature-inhoud: actieve sectie in de inhoudsopgave
(()=>{const ls=[...document.querySelectorAll(".vd-g .lg-toc a[href^='#']")];if(!ls.length)return;
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)ls.forEach(a=>a.classList.toggle("on",a.hash==="#"+e.target.id))}),{rootMargin:"-30% 0px -60% 0px"});
 ls.forEach(a=>{const t=document.querySelector(a.hash);if(t)io.observe(t)})})();

// Google Maps pas laden na klik (cookies van Google), keuze onthouden
document.querySelectorAll("[data-map]").forEach(m=>{const go=()=>{m.innerHTML=`<iframe src="${m.dataset.map}" title="Kaart: Q4S, Driemanssteeweg 412, Rotterdam" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>`;try{localStorage.q4sMap=1}catch(e){}};
 if(localStorage.q4sMap)go();else m.querySelector("button").addEventListener("click",e=>{if(!e.target.closest("a"))go()})});

// Formulieren -> API-routes van q4s.nl (zelfde domein). Veldnamen omzetten.
const Q4S_MAP={"submit-cv":{voornaam:"firstName",achternaam:"lastName",telefoon:"phone",woonplaats:"location",beschikbaarheid:"availability",bericht:"message",vacature:"vacancySlug"},
 "submit-assignment":{"og-voornaam":"firstName","og-achternaam":"lastName","og-bedrijf":"company","og-email":"email","og-telefoon":"phone","og-sector":"sector","og-aanvraag":"request","og-bestand":"file"},
 contact:{naam:"name",onderwerp:"subject",bericht:"message"},newsletter:{nieuwsbrief:"newsletter"}};
async function q4sSend(f){const api=f.dataset.api,map=Q4S_MAP[api]||{},n=f.querySelector(".note");
 const ts=f.querySelector(".cf-turnstile"),tok=ts&&window.turnstile?turnstile.getResponse(ts):"";
 const fd=new FormData();for(const [k,v] of new FormData(f)){if(v instanceof File&&!v.size)continue;fd.append(map[k]||k,v)}
 fd.set("turnstileToken",tok||"");
 if(api==="submit-cv"){fd.set("discipline","Niet opgegeven");const li=fd.get("linkedin");if(li)fd.set("message",(fd.get("message")||"")+"\n\nLinkedIn: "+li)}
 if(api==="contact"){const x=[["Telefoon",fd.get("telefoon")],["Bedrijf",fd.get("bedrijf")]].filter(r=>r[1]).map(r=>r.join(": ")).join("\n");if(x)fd.set("message",fd.get("message")+"\n\n"+x)}
 const json=api==="contact"||api==="newsletter";let ok=false;
 try{const o=Object.fromEntries(fd);if(api==="newsletter"){o.alerts=!!f.querySelector("[name=alerts]:checked");o.newsletter=!!f.querySelector("[name=nieuwsbrief]:checked")}
  const r=await fetch("/api/"+api+"/",{method:"POST",body:json?JSON.stringify(o):fd,headers:json?{"Content-Type":"application/json"}:{}});ok=r.ok}catch(e){}
 if(ts&&window.turnstile)try{turnstile.reset(ts)}catch(e){}
 if(n){n.hidden=!(f.dataset.ok||!ok);n.classList.toggle("err",!ok);n.textContent=ok?(f.dataset.ok||""):"Versturen lukte niet. Probeer het opnieuw of mail naar info@q4s.nl.";if(!n.hidden)n.scrollIntoView({block:"center",behavior:"smooth"})}
 return ok}
document.querySelectorAll("form[data-api]:not(#wz)").forEach(f=>{
 f.addEventListener("submit",async e=>{e.preventDefault();const n=f.querySelector(".note");
  if(f.classList.contains("ft-form")&&!f.querySelector("[name=alerts]:checked,[name=nieuwsbrief]:checked")){n.hidden=false;n.classList.add("err");n.textContent="Kies vacature-alerts of de nieuwsbrief.";return}
  const ts=f.querySelector(".cf-turnstile"),v=f.querySelector(".verify");
  if(ts&&!(window.turnstile&&turnstile.getResponse(ts))){if(v)v.hidden=false;return}
  if(v)v.hidden=true;const b=f.querySelector("button[type=submit]");b.disabled=true;
  if(await q4sSend(f))f.reset();b.disabled=false});
});
"""

if __name__ == "__main__":
    main()
