"""Preview sanity check: every local asset exists, no dead '#' links, no placeholders, noindex on. Run: python check.py"""
import os, re

html = open("index.html", encoding="utf8").read()
local = set(re.findall(r'(?:src|href)="(?!https?:|#|\./|mailto:|tel:)([^"]+)"', html)) | set(re.findall(r'url\((?!https?:|#)([^)]+)\)', html)) | {"media/hero.mp4"}
missing = [p for p in local if not os.path.exists(p)]
assert not missing, missing
assert 'href="#"' not in html, "dead # link"
assert 'class="todo"' not in html, "placeholder left"
assert 'name="robots" content="noindex' in html
print("ok", len(local), "local assets")
