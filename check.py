"""Preview sanity check. Run: python check.py

Controleert, voor iedere door build.py gegenereerde pagina:
  * het bestand bestaat en er staan geen extra/verweesde .html-bestanden
  * ieder relatief href/src/url() verwijst naar een bestaand bestand
  * geen href="#" en geen placeholders
  * noindex,nofollow staat erop
  * geen formulier dat ergens naartoe post (regel 10)
"""
import re
from pathlib import Path

import build

ROOT = Path(__file__).parent
EXTERNAL = re.compile(r"^(?:https?:|mailto:|tel:|data:|javascript:|//|#)")

expected = build.page_paths()
expected += [f"{l}/{p}" for l in build.LANGS for p in expected]
missing = [p for p in expected if not (ROOT / p).exists()]
assert not missing, f"pagina's ontbreken: {missing}"

found = sorted(
    str(p.relative_to(ROOT)).replace("\\", "/")
    for p in ROOT.rglob("*.html")
    if ".claude" not in p.parts
)
assert found == sorted(expected), (
    f"onverwachte html-bestanden: {sorted(set(found) - set(expected))}, "
    f"ontbrekend: {sorted(set(expected) - set(found))}")

dead: list[tuple[str, str]] = []
refs_total = 0


def check_refs(source: Path, text: str, markup: bool = True) -> None:
    """Alle relatieve verwijzingen moeten een bestaand bestand raken."""
    global refs_total
    refs = {m.strip("'\"") for m in re.findall(r"url\(([^)]+)\)", text)}
    if markup:
        refs |= set(re.findall(r'(?:src|href)="([^"]+)"', text))
    for ref in refs:
        if EXTERNAL.match(ref):
            continue
        target = ref.split("#")[0].split("?")[0]
        if not target:
            continue
        refs_total += 1
        path = (ROOT / target.lstrip("/") if target.startswith("/") else source.parent / target).resolve()
        if target.endswith("/"):
            path = path / "index.html"
        if not path.exists():
            dead.append((str(source.relative_to(ROOT)), ref))


for rel_path in expected:
    page = ROOT / rel_path
    markup = page.read_text("utf8")
    assert 'name="robots" content="noindex,nofollow"' in markup, f"noindex mist: {rel_path}"
    assert 'href="#"' not in markup, f"dode #-link: {rel_path}"
    assert 'class="todo"' not in markup, f"placeholder blijft staan: {rel_path}"
    assert "<form" not in markup or "action=" not in markup, f"formulier post: {rel_path}"
    check_refs(page, markup)

for asset in ("assets/site.css", "assets/site.js"):
    file = ROOT / asset
    assert file.exists(), f"{asset} ontbreekt"
    check_refs(file, file.read_text("utf8"), markup=False)

# dvh groeit mee als de mobiele adresbalk inklapt: secties verspringen/zoomen tijdens scrollen.
assert "dvh" not in (ROOT / "assets/site.css").read_text("utf8"), "gebruik svh i.p.v. dvh"
assert (ROOT / "media/hero.mp4").exists(), "media/hero.mp4 ontbreekt (homepage-video)"
assert dead == [], f"dode relatieve links: {dead}"
assert "Disallow: /" in (ROOT / "robots.txt").read_text("utf8")

# SEO: per pagina 1 canonical (eigen URL), 1 h1, unieke title/description, geldige JSON-LD
import html as _h, json as _j
seen_t, seen_d = {}, {}
for rel_path in expected:
    markup = (ROOT / rel_path).read_text("utf8")
    url = build.SITE + rel_path[:-len("index.html")]
    assert markup.count('rel="canonical"') == 1 and f'rel="canonical" href="{url}"' in markup, f"canonical: {rel_path}"
    assert markup.count("<h1") == 1, f"h1-aantal: {rel_path}"
    t = _h.unescape(re.search(r"<title>(.*?)</title>", markup).group(1))
    d = _h.unescape(re.search(r'name="description" content="([^"]*)"', markup).group(1))
    assert len(t) <= (70 if "/" not in rel_path[:3] else 85) and 50 <= len(d) <= (165 if "/" not in rel_path[:3] else 185), f"title/description-lengte: {rel_path} ({len(t)}/{len(d)})"
    assert t not in seen_t, f"dubbele title: {rel_path} = {seen_t.get(t)}"
    assert d not in seen_d, f"dubbele description: {rel_path} = {seen_d.get(d)}"
    seen_t[t], seen_d[d] = rel_path, rel_path
    for blob in re.findall(r'ld\+json">(.*?)</script>', markup, re.S):
        _j.loads(blob.replace("<\\/", "</"))
assert (ROOT / "sitemap.xml").read_text("utf8").count("<loc>") == len(expected), "sitemap mist pagina's"

print(f"ok {len(expected)} pagina's, {refs_total} relatieve verwijzingen, 0 dood")
