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

assert (ROOT / "media/hero.mp4").exists(), "media/hero.mp4 ontbreekt (homepage-video)"
assert dead == [], f"dode relatieve links: {dead}"
assert "Disallow: /" in (ROOT / "robots.txt").read_text("utf8")

print(f"ok {len(expected)} pagina's, {refs_total} relatieve verwijzingen, 0 dood")
