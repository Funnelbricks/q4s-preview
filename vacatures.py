"""Vacatures uit het dashboard -> data/vacatures.json.

python vacatures.py          schrijft de nieuwe stand (lijst + details per vacature)
python vacatures.py --check  schrijft niets; print 'gelijk' of wat er afwijkt (voor de cron-monitor)
"""
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

URL = "https://q4s-dashboard-eta.vercel.app/api/public/vacatures"
FILE = Path(__file__).parent / "data/vacatures.json"
# Zonder deze velden is de vacaturepagina leeg; ze zitten alleen in het detail-adres.
DETAIL = {"descriptionHtml", "requirements", "responsibilities", "niceToHave", "jobPosting"}


def get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.load(r)
    assert d.get("ok") is True, f"feed niet ok: {url}"
    return d


def validate(new: list, old: list) -> None:
    assert new and len(new) >= len(old) / 2, f"verdacht weinig vacatures: {len(new)}, was {len(old)}"
    for v in new:
        assert DETAIL <= v.keys(), f"details ontbreken: {v.get('slug')}"


def main() -> None:
    old = json.loads(FILE.read_text("utf8"))
    new = [get(f"{URL}/{v['slug']}")["vacature"] for v in get(URL)["vacatures"]]
    validate(new, old)
    a, b = {v["slug"]: v for v in old}, {v["slug"]: v for v in new}
    if new == old:
        print("gelijk")
        return
    if "--check" in sys.argv:
        print(date.today())  # elke dag andere uitvoer zolang de site achterloopt: mislukte run wordt herhaald
    else:
        FILE.write_text(json.dumps(new, ensure_ascii=False, indent=1), "utf8", newline="\n")
    print("nieuw:", sorted(b.keys() - a.keys()))
    print("weg:", sorted(a.keys() - b.keys()))
    print("gewijzigd:", sorted(k for k in a.keys() & b.keys() if a[k] != b[k]))


if __name__ == "__main__":
    main()
