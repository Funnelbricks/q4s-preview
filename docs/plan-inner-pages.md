# Plan: all inner pages of the Q4S preview in the new style

Repo: `C:/Claude Code/q4s-preview` (static GitHub Pages site, no framework, no npm). Live: https://funnelbricks.github.io/q4s-preview/
The homepage `index.html` IS the design system. Read it fully first (CSS, nav, `.fc` side buttons, sector showcase, `.vlist` rows, `.band`, `.gj` contact block, `.end` CTA, story-slider script `[data-story]`, footer).

## Goal
Every page of q4s.nl rebuilt as a static page in the exact look of `index.html`, so Sem can click through the whole site in the preview.

## Global constraints (binding)
1. **Stdlib only.** One `build.py` (Python 3.11 stdlib) generates every page from shared parts. No npm, no new dependencies, no CDN libraries.
2. Extract the shared `<head>` CSS, nav, `.fc` side buttons, footer and scripts from `index.html` into `build.py` (or `assets/site.css` + `assets/site.js`) so all pages share them. The homepage must keep looking and behaving exactly the same (intro only on the homepage, once per session). Regenerate `index.html` from build.py too, then compare: screenshot before/after must be identical apart from the new footer.
3. **Content = only real Q4S text.** Source: `data/nl.json` (the live site's Dutch texts), `data/team.ts` (team), `data/vacatures.json` (snapshot of the dashboard feed incl. details). Never invent numbers, clients, quotes, promises or people. You may shorten or reorder copy, never add claims.
4. **Positioning ruling:** Q4S recruits technical people in general (monteurs, lassers, pijpfitters, elektro/instrumentatie, engineers, werkvoorbereiders, uitvoerders, projectleiders) for petrochemie, offshore olie & gas, offshore wind, staalbouw, scheepsbouw, haven & infra. Where nl.json frames Q4S as a QA/QC/NDT specialist, rewrite neutrally to technical staff; QA/QC/NDT stays as one discipline among many. The NDT page stays (it is a real service).
5. **No boxed tags/pills anywhere** (no role chips, no keyword chips). Only the vacancy filter row (functional) may use chips.
6. Keep the existing white header and orange side buttons exactly as in index.html. Header links now point to the preview pages (relative), EN keeps pointing to https://www.q4s.nl/en. Active page link orange.
7. Photos: only the files in `pimg/` (+ `hero.jpg`, the team photos via https://www.q4s.nl/team/<name>.jpg, client/cert logos via https://www.q4s.nl/logos/...). Every page gets a photo hero (full-bleed photo, dark gradient, big h1 left, slide-in like the homepage hero but without the intro). Never text over a busy photo without the gradient.
8. Mobile first: every multi-item block becomes a `[data-story]` slider on <=760px (reuse the existing script). No horizontal overflow at 390px.
9. Light-only (`color-scheme: only light`), `noindex,nofollow` meta on every page, `robots.txt` stays Disallow.
10. **Forms are not connected in the preview.** Build them fully (fields, validation `required`, file input for CV), but on submit `preventDefault` and show an inline notice: "Dit is een preview: er is niets verzonden. Gebruik het formulier op q4s.nl." with a link to the matching live page. Never POST anywhere.
11. Square corners, Geist + Geist Mono as in index.html, orange #e8430a only accent.
12. Git: commit per task with `git add <explicit paths>` (never -A), run git from the repo root without `-C`. NEVER push. Repo-local author is already set.
13. Verify per task: `python build.py && python check.py` must pass (extend check.py: every generated page exists, every relative href resolves to a file, no `href="#"`, noindex on every page).

14. **Nav active state (Sem):** the active page link is ONLY orange text. Never a border, outline box or background around a nav link (also no visible focus box on mouse click: use `:focus-visible` with a thin underline only).
15. **Every page = the new layout with MORE information, not a thin copy of the old page (Sem):** each inner page gets at least 5 sections built from the homepage's devices (full-bleed photo hero, big numbered rows, sticky photo + scrolling text, photo band that opens, dark section, typographic lists, Gjil contact block, orange end CTA). Use ALL relevant text in nl.json for that page (every item, step, method, value, FAQ-like text), plus cross-links to related pages and live vacancies from data/vacatures.json filtered to the page's topic (e.g. NDT page shows NDT/QA vacancies). Still never invent facts (rule 3).
16. **Photos (Sem: 'betere afbeeldingen'):** every section that can carry a photo gets one; no page may reuse the homepage hero photo or repeat the same photo twice on one page. Use `pimg/` (see `pimg/bronnen.tsv` for what each file shows: name = sector/topic). Big photos full-bleed or large crops, never small thumbnails in grey cards. Keep EVERY photo assignment in one `PHOTOS` dict at the top of build.py (page -> section -> file) so photos can be swapped later without touching markup; more photos will be added to `pimg/` after this run.

## Pages (file names = clean relative paths, every page `<name>/index.html` so links are `diensten/`)
| Task | Path | Source in nl.json | Content |
|---|---|---|---|
| 1 | build.py + shared parts + `index.html` regenerated + new footer | `footer` | Dark footer: logo, tagline, address, e-mail, phone, KvK, BTW, certifications (SNA pdf link https://www.q4s.nl/SNA_VerklaringVanRegistratie.pdf, VCU, ISO 9001 per footer texts), link columns (voor opdrachtgevers / voor kandidaten), © line. Same footer on every page incl. homepage. |
| 2 | `vacatures/` + `vacatures/<slug>/` (30) | `vacancies` + data/vacatures.json | List page: photo hero, search input + discipline filter row (client-side JS, works on the typographic `.vr` rows like the homepage, hover photo per discipline), result count, open application block. Detail page: hero with title/location/discipline/type/salary, summary, responsibilities, requirements, nice-to-have as clean lists (no pills), sticky apply card on desktop (Solliciteer -> `cv-uploaden/?vacature=<slug>`), Gjil contact block, 3 related vacancies of the same discipline. JSON-LD JobPosting from `jobPosting` if present. |
| 3 | `diensten/` | `services` | Services as large numbered rows/sections with photos from pimg, CTA. |
| 4 | `ndt/` | `ndt` | Intro, methods, expertise, sectors, CTA. |
| 5 | `onze-aanpak/` | `wayWeWork` | Steps for opdrachtgevers and for kandidaten (two tracks, numbered timeline, story slider on mobile). |
| 6 | `over-ons/` | `about` | Story, mission, values, team grid from data/team.ts (photos from q4s.nl/team), client logo strip (reuse homepage marquee). |
| 7 | `nieuws/` + `nieuws/<id>/` | `news.articles` | Article list (featured first article large, rest rows), detail pages rendering the article content (paragraphs; `**x**` lines as h2). |
| 8 | `contact/` | `contact` | Contact details + map link, contact form (not connected, rule 10), split for opdrachtgevers/kandidaten, Gjil block. |
| 9 | `cv-uploaden/` | `uploadCv` | Tabs kandidaat / opdrachtgever (`#opdrachtgever` opens the client tab), CV form with file input + `?vacature=` prefill of the vacancy title, client request form, why-block. Rule 10 applies. |
| 10 | Homepage links | - | Point every homepage link that now goes to https://www.q4s.nl/nl/... to the matching preview page. |

## Done when
- All tasks committed, `python build.py && python check.py` green.
- Final report: commits, pages generated (count), any nl.json text you rewrote for the positioning ruling (list old -> new), anything skipped.
