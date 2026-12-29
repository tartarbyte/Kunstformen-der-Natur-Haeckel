# QA Findings — Kunstformen der Natur (Haeckel)

- **Date:** 2026-12-29
- **Scope:** `tartarbyte/Kunstformen-der-Natur-Haeckel` (repo + GitHub Pages)
- **Local repo:** `~/kunstformen-progetto`
- **Branch/commit:** `main` @ `25f6976` (clean, up to date with `origin/main`)
- **Live site checked:** https://tartarbyte.github.io/Kunstformen-der-Natur-Haeckel/
- **Verdict:** Mostly healthy. Corpus/site integrity checks pass; GitHub Pages is live. Issues are metadata/docs drift and a non-public Netlify URL.

## Checks Run (real)

| Check | Result |
|---|---|
| Git status / sync | Clean working tree; `main` up to date with `origin/main` |
| Project QA script (`.venv/bin/python checks/check_all.py`) | **TUTTO OK** — 100/100 voci (1–100), 100/100 OCR2, classification/subtitle present, known structural exceptions only (T59 no prose; T62/T92 no figure captions), no empty class, flags empty, 100/100 `pagina_tavola`, stats match corpus (1089 figures, 334 paragraphs, 612,125 chars), no Italian residue, 51/51 supplemento fogli+images, EN 100 plates / 1103 figures / 9 supplement pages, 100 plate HTML pages, DE+EN tabs on 100/100 plates, credits/license badges/GitHub links present, license files copied in `site/data/`, 1863 internal links/assets checked / 0 broken |
| Python syntax (`python3 -m py_compile` on pipeline scripts) | OK (all present scripts compiled; `translate_it.py` intentionally absent) |
| Data sanity (`data/corpus/stats.json` vs corpus) | Matches: 100 voci, 1089 figures, 334 paragraphs, 612,125 chars; EN 100 tavole / 1103 figure blocks; no missing `pagina_tavola`; all flags empty |
| GitHub Pages (HTTP) | `https://tartarbyte.github.io/Kunstformen-der-Natur-Haeckel/` → **200** |
| Live spot-check (plates 01/17/91) | **200**; facsimile image present, DE/EN tabs present, credits/GitHub link present |
| Netlify URL (`https://kunstformen-der-natur-haeckel.netlify.app`) | **401** (SSO/team access gate) — not public |
| GitHub repo metadata (API) | Public, `has_pages=true`, `homepage=null`, topics empty, license detected as MIT, default branch `main` |

## Findings

### P1 — User-facing / metadata
1. **Netlify URL not public (401).** README advertises Netlify as online but notes SSO/401; public visitors cannot access it.  
   *Fix:* disable Netlify visitor access restriction, or demote/remove the Netlify URL from README.
2. **GitHub repo homepage missing.** `homepage` is `null` while Pages is active.  
   *Fix:* set homepage to `https://tartarbyte.github.io/Kunstformen-der-Natur-Haeckel/`.
3. **License metadata ambiguous on GitHub.** GitHub detects only root MIT; actual licensing is mixed (code MIT; data/transcription/site CC0 1.0; EN translation MIT © phiarchitect/geometor/haeckel, third-party). README explains it, but API/badge is incomplete.  
   *Fix:* keep README/license docs prominent; consider a root LICENSE note pointing to `CORPUS-LICENSE.md` and `data/README-LICENZE.md`.

### P2 — Docs / maintenance drift
4. **README stale status line.** States “Fase 4 — … Nessun commit, nessuna pubblicazione.” Obsolete (project published; later phases committed).  
   *Fix:* update status to reflect published state and current phase.
5. **README EN figure-count drift.** README says “100 tavole, 1105 blocchi figura”; actual EN data/stats/check use **1103** figure blocks.  
   *Fix:* align README to 1103 (or document the source of 1105 if intentional).
6. **README structure/pipeline drift.** Notes `translate_it.py` removed (correct) but omits newer phase-7/8 scripts from the structure overview (`apply_ocr2.py`, `apply_ocr2_supp.py`, `finalize_corpus.py`, `ocr_tess.py`, `checks/check_all.py`).  
   *Fix:* refresh the structure section.
7. **CI deploy has no QA gate.** Pages workflow builds/uploads (`build_site.py`) but does not run `checks/check_all.py`.  
   *Fix:* add a QA step before upload/deploy.

### P3 — Minor quality
8. **All generated pages use `lang="de"`.** Includes English supplement pages (`site/supplemento/en/*.html`). Minor accessibility/SEO issue.  
   *Fix:* set appropriate `lang` per page (e.g. `en` for EN supplement pages).
9. **No meta description / social metadata** in generated HTML.  
   *Fix:* add basic description/canonical/Open Graph tags in `build_site.py`.
10. **GitHub topics empty.**  
    *Fix:* add discoverability topics (e.g. `haeckel`, `public-domain`, `ocr`, `digital-humanities`, `biodiversity-heritage-library`, `static-site`).

## Recommended Next Actions (minimal)
1. Fix Netlify public access or remove/demote the Netlify link.
2. Set GitHub repo homepage URL.
3. Update README stale status + EN figure count + structure list.
4. Add `checks/check_all.py` to the Pages workflow.
5. Optional: page-level `lang` for EN pages and basic metadata/topics.

## Notes
- No files were modified during QA; this report was created after explicit user approval.
- Local `site/` exists (57M) but is gitignored (generated artifact).
