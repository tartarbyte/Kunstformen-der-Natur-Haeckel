#!/usr/bin/env python3
"""Kunstformen — generatore del sito statico di lettura -> site/.

Produce:
  site/index.html              gallery delle 99 tavole (schede con immagine, titolo, classe)
  site/tavola/NN.html          scheda tavola: facsimile + classificazione + prosa + figure
  site/supplemento/index.html  indice del Supplemento (sezioni + fogli)
  site/supplemento/pNNN.html   pagina del Supplemento (prosa, tabelle, elenco classi)
  site/cerca.html              ricerca client-side su titoli/specie/classificazione
  site/img/tavole/NN.jpg       facsimile tavola dal PDF (1.8x)
  site/img/supp/NNN.jpg        facsimile foglio Supplemento (1.25x)
  site/assets/style.css        stile unico
  site/data/                   copia di voci.jsonl, supplemento.jsonl, stats.json
Uso: .venv/bin/python build_site.py [--skip-img] [--only-img]
"""
import argparse
import html
import json
import re
import shutil
from pathlib import Path

import pymupdf

BASE = Path(__file__).resolve().parent
OUT = BASE / "site"
CORPUS = BASE / "data" / "corpus"
PDFS = {1: BASE / "data/pilot/raw/kunstformenderna01haec.pdf",
        2: BASE / "data/vol2/raw/kunstformenderna02haec.pdf"}

CSS = """
:root{--bg:#faf7f0;--fg:#1e1b16;--mut:#6b6457;--line:#d9d2c2;--acc:#7a4b1e;--card:#fffdf8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 Georgia,"Times New Roman",serif}
header.site{display:flex;gap:1rem;align-items:baseline;padding:.7rem 1.2rem;border-bottom:1px solid var(--line);font-family:system-ui,sans-serif;font-size:.9rem}
header.site a{color:var(--acc);text-decoration:none}header.site a.brand{font-weight:700;letter-spacing:.02em;color:var(--fg)}
header.site .sp{flex:1}
main.wrap{max-width:1100px;margin:0 auto;padding:1.2rem}
h1{font-size:1.6rem;margin:.4rem 0 .2rem;font-weight:600}
h1 small{font-size:.65em;color:var(--mut);font-weight:400}
p.sub{color:var(--mut);margin:.1rem 0 .9rem}
.badge{display:inline-block;font:600 .55em/1 system-ui,sans-serif;vertical-align:middle;border:1px solid var(--acc);color:var(--acc);border-radius:4px;padding:.25em .45em;margin-left:.4em}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:.9rem}
a.card{display:flex;flex-direction:column;text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:4px;overflow:hidden}
a.card img{width:100%;aspect-ratio:3/4;object-fit:cover;display:block}
a.card .noimg{aspect-ratio:3/4;display:flex;align-items:center;justify-content:center;color:var(--mut);font-size:.75rem;text-align:center;padding:.4rem}
.cinfo{padding:.35rem .45rem;font-family:system-ui,sans-serif;font-size:.78rem;display:flex;flex-wrap:wrap;gap:.25rem .45rem;align-items:baseline}
.cinfo b{font-weight:700}.cinfo span{color:var(--fg)}.cinfo em{margin-left:auto;font-style:normal;color:var(--acc);border:1px solid var(--acc);border-radius:3px;padding:0 .3em;font-size:.9em}
.back{font-family:system-ui,sans-serif;font-size:.85rem;color:var(--acc);text-decoration:none}
.reading{display:grid;grid-template-columns:minmax(260px,42%) 1fr;gap:1.4rem;margin-top:1rem}
@media(max-width:800px){.reading{grid-template-columns:1fr}}
figure.plate{margin:0;position:sticky;top:.8rem;align-self:start}
figure.plate img{width:100%;border:1px solid var(--line);background:#fff}
figcaption{font-family:system-ui,sans-serif;font-size:.72rem;color:var(--mut);margin-top:.3rem}
.cls{font-size:.93rem;color:#3c3527;border-left:3px solid var(--acc);padding:.35rem .7rem;margin:.2rem 0 1rem;background:#f4eee1}
.text p{margin:.55rem 0;text-align:justify;hyphens:auto}
h2{font-size:1.05rem;margin:1.4rem 0 .4rem;border-bottom:1px solid var(--line);padding-bottom:.15rem}
ul.figs{list-style:none;padding:0;margin:0;font-size:.92rem}
ul.figs li{padding:.35rem 0;border-bottom:1px dotted var(--line)}
ul.figs b{font-family:system-ui,sans-serif;font-size:.82rem;margin-right:.35rem;color:var(--acc)}
ul.figs i{color:var(--mut)}
nav.pager{display:flex;justify-content:space-between;margin:2rem 0 .5rem;font-family:system-ui,sans-serif;font-size:.9rem}
nav.pager a{color:var(--acc);text-decoration:none}
table.toc{border-collapse:collapse;width:100%;font-family:system-ui,sans-serif;font-size:.88rem;margin:1rem 0}
table.toc td,table.toc th{border-bottom:1px solid var(--line);padding:.35rem .4rem;text-align:left;vertical-align:top}
table.toc th{color:var(--mut);font-weight:600}
.leaves a{font-family:system-ui,sans-serif;font-size:.8rem;margin-right:.35rem;color:var(--acc);text-decoration:none}
.tblcols{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:.8rem;font-size:.85rem;font-family:system-ui,sans-serif;margin-top:1rem}
.tblcols .col{border:1px solid var(--line);padding:.4rem .5rem;background:var(--card)}
.tblcols .col h3{font-size:.72rem;color:var(--mut);margin:0 0 .25rem;font-weight:600}
.tblcols .col div{line-height:1.35}
input#q{width:100%;font-size:1.1rem;padding:.6rem .7rem;border:1px solid var(--line);border-radius:4px;background:#fff}
ul#res{list-style:none;padding:0;font-family:system-ui,sans-serif;font-size:.9rem}
ul#res li{padding:.5rem .2rem;border-bottom:1px solid var(--line)}
ul#res a{color:var(--acc);text-decoration:none;font-weight:600}
.note{font-family:system-ui,sans-serif;font-size:.78rem;color:var(--mut)}
footer.foot{margin-top:2.5rem;border-top:1px solid var(--line);padding-top:.6rem;font-family:system-ui,sans-serif;font-size:.75rem;color:var(--mut)}
footer.foot a{color:var(--acc)}
.langtabs{display:inline-flex;gap:0;margin:.4rem 0 .2rem;font-family:system-ui,sans-serif;font-size:.8rem}
.langtabs button{border:1px solid var(--line);background:var(--card);color:var(--fg);padding:.3rem .7rem;cursor:pointer}
.langtabs button:first-child{border-radius:4px 0 0 4px}.langtabs button:last-child{border-radius:0 4px 4px 0;border-left:0}
.langtabs button.on{background:var(--acc);color:#fff;border-color:var(--acc)}
ul.figs.en li{font-size:.88rem;line-height:1.45}
.en-index a{color:var(--acc);text-decoration:none;font-family:system-ui,sans-serif;font-size:.88rem;margin-right:.6rem}
.banner{border:1px solid var(--line);background:var(--card);border-radius:6px;padding:1.1rem 1.3rem 1.2rem;margin:.6rem 0 1.1rem}
.banner h1{margin:.1rem 0 .15rem}
.banner p.sub{margin:.15rem 0 .45rem}
.bmeta{font-family:system-ui,sans-serif;font-size:.8rem;color:var(--mut);margin:0}
.bmeta a{color:var(--acc);text-decoration:none}
.lic{display:inline-block;border:1px solid var(--line);border-radius:3px;padding:0 .35em;font-size:.92em;color:var(--fg);text-decoration:none}
"""

NAV = """<header class="site"><a class="brand" href="{p}index.html">Kunstformen der Natur</a><span class="sp"></span>
<a href="{p}index.html">Indice</a> · <a href="{p}supplemento/index.html">Supplemento</a> · <a href="{p}cerca.html">Cerca</a> · <a href="https://github.com/tartarbyte/Kunstformen-der-Natur-Haeckel">GitHub</a></header>"""
FOOT = """<footer class="foot">Ernst Haeckel, <i>Kunstformen der Natur</i> (Leipzig–Wien, Bibliographisches Institut, 1899–1904) — facsimile: Internet Archive, copie UNC Chapel Hill
(<code>kunstformenderna01haec</code>, <code>kunstformenderna02haec</code>) e Smithsonian Libraries/BHL (<code>KunstformenderN00Haec</code>), pubblico dominio;
trascrizione tedesca (OCR Tesseract <code>deu_latf_fast</code>): <b>Alessio Tartaro</b> — codice MIT, dati e trascrizione CC0 1.0;
traduzione inglese: <a href="https://github.com/geometor/haeckel">geometor/haeckel</a>, licenza MIT (© 2026 phiarchitect).
Codice e dataset: <a href="https://github.com/tartarbyte/Kunstformen-der-Natur-Haeckel">github.com/tartarbyte/Kunstformen-der-Natur-Haeckel</a>.</footer>"""


def esc(s):
    return html.escape(s or "", quote=True)


DEFAULT_DESC = "Ernst Haeckel, Kunstformen der Natur (1899–1904): 100 lithographic plates with bilingual German OCR and English text, facsimiles, and Supplement."


def page(title, body, prefix="", lang="de", description=None):
    desc = esc(description or DEFAULT_DESC)
    t = esc(title)
    return ("<!doctype html>\n<html lang=\"%s\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
            "<meta name=\"description\" content=\"%s\">\n"
            "<meta property=\"og:title\" content=\"%s\">\n"
            "<meta property=\"og:description\" content=\"%s\">\n"
            "<meta property=\"og:type\" content=\"website\">\n"
            "<title>%s</title>\n<link rel=\"stylesheet\" href=\"%sassets/style.css\">\n</head>\n"
            "<body>\n%s\n<main class=\"wrap\">\n%s\n</main>\n%s\n</body>\n</html>\n"
            % (esc(lang), desc, t, desc, t, prefix, NAV.format(p=prefix), body, FOOT))


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def do_images(entries, supp):
    made = 0
    (OUT / "img" / "tavole").mkdir(parents=True, exist_ok=True)
    (OUT / "img" / "supp").mkdir(parents=True, exist_ok=True)
    docs = {}
    for e in entries:
        pt = e.get("pagina_tavola")
        dst = OUT / "img" / "tavole" / ("%02d.jpg" % e["numero"])
        if pt and pt.get("img_src") and not (dst.exists() and dst.stat().st_size > 10000):
            src = BASE / pt["img_src"]
            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                made += 1
        if not pt or pt.get("pdf_page") is None:
            continue
        if dst.exists() and dst.stat().st_size > 10000:
            continue
        v = e["volume"]
        if v not in docs:
            docs[v] = pymupdf.open(PDFS[v])
        pix = docs[v][pt["pdf_page"]].get_pixmap(matrix=pymupdf.Matrix(1.8, 1.8))
        dst.write_bytes(pix.tobytes("jpeg", jpg_quality=82))
        made += 1
    if 2 not in docs:
        docs[2] = pymupdf.open(PDFS[2])
    for r in supp:
        dst = OUT / "img" / "supp" / ("%03d.jpg" % r["seq"])
        if dst.exists() and dst.stat().st_size > 10000:
            continue
        pix = docs[2][r["pdf_page"]].get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25))
        dst.write_bytes(pix.tobytes("jpeg", jpg_quality=72))
        made += 1
    return made


def build_gallery(entries):
    cards = []
    for e in entries:
        n = e["numero"]
        img = OUT / "img" / "tavole" / ("%02d.jpg" % n)
        if img.exists():
            med = '<img loading="lazy" src="img/tavole/%02d.jpg" alt="Tafel %d — %s">' % (
                n, n, esc(e["titolo"]))
        else:
            med = '<div class="noimg">tavola non presente<br>nel facsimile UNC</div>'
        cls = ('<em>%s</em>' % esc(e["classe_grandezza"])) if e.get("classe_grandezza") else ""
        cards.append('<a class="card" href="tavola/%02d.html">%s<div class="cinfo"><b>Tafel %d</b>'
                     '<span>%s</span>%s</div></a>' % (n, med, n, esc(e["titolo"]), cls))
    body = ('<div class="banner">'
            '<h1>Kunstformen der Natur <small>Ernst Haeckel, 1899–1904</small></h1>\n'
            '<p class="sub">100 tavole litografiche · testo tedesco (OCR Tesseract) e traduzione inglese (MIT) · Supplemento (51 pp.) · facsimile a colori</p>\n'
            '<p class="bmeta">Progetto, trascrizione OCR e dataset: <a href="https://github.com/tartarbyte">Alessio Tartaro</a> · '
            '<a href="https://github.com/tartarbyte/Kunstformen-der-Natur-Haeckel">codice e dataset su GitHub</a> · '
            '<span class="lic">codice MIT</span> <span class="lic">dati e trascrizione CC0 1.0</span> '
            '<span class="lic">facsimile pubblico dominio</span> '
            '<span class="lic">traduzione EN MIT geometor/haeckel</span></p>\n'
            '</div>\n'
            '<div class="grid">\n' + "\n".join(cards) + "\n</div>\n"
            '<p class="note">Scheda: facsimile della tavola, classificazione stampata, prosa di apertura e '
            'didascalie delle figure, in tedesco (OCR) e inglese. Ricerca in <a href="cerca.html">Cerca</a>. '
            'Dati: <a href="data/voci_ocr2.jsonl">voci_ocr2.jsonl</a>, <a href="data/supplemento_ocr2.jsonl">supplemento_ocr2.jsonl</a>, '
            '<a href="data/en_plates.json">en_plates.json</a> · <a href="data/README-LICENZE.md">licenze</a>.</p>')
    (OUT / "index.html").write_text(page("Kunstformen der Natur — indice delle tavole", body), encoding="utf-8")


def build_plate(entries, nums, en=None):
    en = en or {}
    for i, e in enumerate(entries):
        n = e["numero"]
        pt = e.get("pagina_tavola")
        img = OUT / "img" / "tavole" / ("%02d.jpg" % n)
        if img.exists():
            if pt and pt.get("fonte") == "smithsonian":
                cap = "Facsimile tavola — copia Smithsonian (KunstformenderN00Haec)"
            else:
                cap = "Facsimile tavola — vol. %d, foglio %d%s" % (
                    e["volume"], pt["seq"],
                    "" if pt.get("fonte") is None else " (aggancio per %s)" % esc(pt["fonte"]))
            fig = ('<figure class="plate"><a href="../img/tavole/%02d.jpg"><img src="../img/tavole/%02d.jpg" '
                   'alt="Tafel %d — %s"></a><figcaption>%s</figcaption></figure>'
                   % (n, n, n, esc(e["titolo"]), esc(cap)))
        else:
            fig = ('<figure class="plate"><div class="noimg">Facsimile della tavola non disponibile: '
                   'pagina assente nella copia UNC (Tafel %d).</div></figure>' % n)
        cls = ""
        if e.get("classificazione"):
            cls = '<div class="cls">' + "<br>".join(esc(x) for x in e["classificazione"]) + "</div>"
        paras = "\n".join("<p>%s</p>" % esc(p) for p in e.get("paragrafi", []))
        figs = []
        for f in e.get("figure", []):
            num = "Fig. " + esc(f["numero"])
            if f.get("numeri_extra"):
                num += " (–%s)" % esc(",".join(str(x) for x in f["numeri_extra"]))
            fam = (" <i>%s</i>" % esc(f["famiglia"])) if f.get("famiglia") else ""
            desc = (" — " + esc(f["descrizione"])) if f.get("descrizione") else ""
            figs.append("<li><b>%s</b> %s%s%s</li>" % (num, esc(f["etichetta"]), fam, desc))
        figblock = ('<h2>Figure (%d)</h2>\n<ul class="figs">\n%s\n</ul>' % (len(figs), "\n".join(figs))) if figs else ""
        zb = ""
        for z in e.get("tavola_zur", []):
            zb += ('<p class="note"><a href="../img/tavole/%02d.jpg">Tavola «Zur Tafel %d»</a> '
                   '(foglio %d)</p>' % (n, n, z.get("seq", 0)))
        prev = nums[i - 1] if i > 0 else None
        nxt = nums[i + 1] if i + 1 < len(nums) else None
        pager = '<nav class="pager">%s%s</nav>' % (
            ('<a href="%02d.html">← Tafel %d</a>' % (prev, prev)) if prev else "<span></span>",
            ('<a href="%02d.html">Tafel %d →</a>' % (nxt, nxt)) if nxt else "<span></span>")
        badge = ('<span class="badge">classe %s</span>' % esc(e["classe_grandezza"])) if e.get("classe_grandezza") else ""
        sub = ('<p class="sub">%s</p>' % esc(e["sottotitolo"])) if e.get("sottotitolo") else ""
        pr = e.get("provenienza") or {}
        if pr.get("facsimile"):
            nota = "Facsimile: " + esc(pr["facsimile"])
        elif pr.get("item"):
            nota = "Testo e facsimile dalla copia Smithsonian (%s)." % esc(pr["item"])
        else:
            nota = "Pagine di testo: fogli %s." % ", ".join(str(x) for x in e.get("pagine", []))
        ep = en.get(str(n))
        en_sec = tabs = js = ""
        btns = ['<button class="on" data-l="de">Deutsch (OCR)</button>']
        if ep:
            ecls = ('<div class="cls">%s</div>' % ep["classificazione"]) if ep.get("classificazione") else ""
            eparas = "\n".join("<p>%s</p>" % x for x in ep.get("paragrafi", []))
            efigs = "\n".join("<li><b>%s</b> %s</li>" % (f.get("titolo", ""), f.get("testo", ""))
                              for f in ep.get("figure", []))
            efigblock = (('<h2>Figures (%d)</h2>\n<ul class="figs en">\n%s\n</ul>' % (len(ep["figure"]), efigs))
                         if ep.get("figure") else '<p class="note">No figure captions in the MIT English source for this plate.</p>')
            en_sec = ('<section class="text" id="en" hidden>'
                      '<div class="cls">English text — translation MIT © 2026 phiarchitect, '
                      '<a href="https://github.com/geometor/haeckel">geometor/haeckel</a></div>'
                      '%s%s%s</section>' % (ecls, eparas, efigblock))
            btns.append('<button data-l="en">English (MIT)</button>')
        if en_sec:
            tabs = '<div class="langtabs">%s</div>' % "".join(btns)
            js = ('<script>const B=document.querySelectorAll(".langtabs button");'
                  'function sw(l){["de","en"].forEach(function(k){var s=document.querySelector("#"+k);if(s)s.hidden=(k!==l);});'
                  'B.forEach(b=>b.classList.toggle("on",b.dataset.l===l));}'
                  'B.forEach(b=>b.onclick=()=>sw(b.dataset.l));</script>')
        body = ('<a class="back" href="../index.html">← Indice delle tavole</a>'
                '<h1>Tafel %d — %s %s</h1>%s%s'
                '<div class="reading">%s<section class="text" id="de">%s%s%s%s</section>%s</div>%s%s'
                '<p class="note">Testo tedesco: OCR Tesseract deu_latf sul facsimile, non riletto a mano. %s</p>'
                % (n, esc(e["titolo"]), badge, sub, tabs, fig, cls, paras, figblock, zb, en_sec, pager, js, nota))
        (OUT / "tavola").mkdir(exist_ok=True)
        (OUT / "tavola" / ("%02d.html" % n)).write_text(
            page("Tafel %d — %s — Kunstformen der Natur" % (n, e["titolo"]), body, "../"), encoding="utf-8")


EN_LABELS = [("preface", "Preface (1899)"), ("naturformen", "Plasma (Naturformen)"),
             ("grundformen", "Fundamental Forms"), ("protista", "Protista"),
             ("coelenteria", "Coelenteria"), ("coelomaria", "Coelomaria"),
             ("metaphyta", "Metaphyta"), ("nachwort", "Afterword"), ("tables", "Tables I–IV")]


def build_supplement_extra(extra, lang, note):
    if not extra:
        return ""
    d = OUT / "supplemento" / lang
    d.mkdir(parents=True, exist_ok=True)
    for key, label in EN_LABELS:
        src = extra.get("preface") if key == "preface" else (extra.get("supplement") or {}).get(key)
        if not src:
            continue
        body = ('<a class="back" href="../index.html">← Supplemento</a>'
                '<h1>%s</h1><p class="note">%s</p>'
                '<section class="text">%s</section>'
                '<nav class="pager"><a href="../index.html">← Indice del Supplemento</a></nav>' % (esc(label), note, src["html"]))
        (d / ("%s.html" % key)).write_text(page(label + " — Kunstformen der Natur", body, "../../", lang="en"), encoding="utf-8")
    return " ".join('<a href="%s/%s.html">%s</a>' % (lang, k, esc(l)) for k, l in EN_LABELS)


def build_supplement(supp, sezioni, en_links=""):
    (OUT / "supplemento").mkdir(exist_ok=True)
    # indice
    rows = []
    for s in sezioni:
        leaves = [r["seq"] for r in supp if r["sezione"] == s["id"]]
        if not leaves:
            continue
        links = " ".join('<a href="p%03d.html">%d</a>' % (q, q) for q in leaves)
        rows.append('<tr><td><b>%s</b><br><span class="note">%s</span></td><td>%s</td><td>%s</td>'
                    '<td class="leaves"><a href="p%03d.html">pagina iniziale →</a> <span class="note">%s</span></td></tr>'
                    % (esc(s["id"]), esc(s["titolo_note"]), esc(str(s.get("pagine") or "")),
                       esc(s["tipo"]), leaves[0], links))
    body = ('<a class="back" href="../index.html">← Indice delle tavole</a>\n<h1>Supplemento '
            '<small>Allgemeine Erläuterung und systematische Übersicht</small></h1>\n'
            '<p class="sub">51 fogli: Prolegomena (pp. 4–7), sezioni I–III (pp. 8–48), quattro tabelle (pp. 49–52), '
            'indice delle classi di grandezza (foglio 121).</p>\n'
            '<table class="toc"><tr><th>Sezione</th><th>Pagine</th><th>Tipo</th><th>Fogli</th></tr>\n'
            + "\n".join(rows) + "\n</table>"
            + (('<p class="note" style="margin-top:1.2rem"><b>English translation (MIT, geometor/haeckel):</b></p>'
                '<p class="en-index">%s</p>' % en_links) if en_links else ""))
    (OUT / "supplemento" / "index.html").write_text(
        page("Supplemento — Kunstformen der Natur", body, "../"), encoding="utf-8")
    # pagine
    for i, r in enumerate(supp):
        seq = r["seq"]
        img = OUT / "img" / "supp" / ("%03d.jpg" % seq)
        fig = ('<figure class="plate"><a href="../img/supp/%03d.jpg"><img loading="lazy" src="../img/supp/%03d.jpg" '
               'alt="Supplemento, foglio %d"></a><figcaption>Facsimile — vol. 2, foglio %d%s</figcaption></figure>'
               % (seq, seq, seq, seq, (", p. %s" % r["pagina"]) if r.get("pagina") else "")) if img.exists() else ""
        sec = next((s for s in sezioni if s["id"] == r["sezione"]), {})
        title = "Supplemento — %s" % (sec.get("titolo_note") or r["sezione"])
        if r["tipo"] == "tabella":
            cols = r.get("colonne_x", [])
            ch = "\n".join('<div class="col"><h3>col. %d · x %s–%s · %d righe</h3>%s</div>' % (
                c["col"], c["x0_min"], c["x0_max"], c["n"],
                "<br>".join(esc(t) for t in c["righe"])) for c in cols)
            content = ('<h2>Titolo stampato (OCR)</h2><p>%s</p><h2>Tavola — colonne per x</h2>'
                       '<div class="tblcols">%s</div>' % (
                           "<br>".join(esc(t) for t in r.get("titoli", [])), ch))
        elif r.get("elenco_tavole"):
            els = ""
            for v in r["elenco_tavole"]:
                els += "<tr><td>%d</td><td>%s</td><td>%s</td></tr>" % (v["numero"], esc(v["titolo_ocr"]), esc(v["classi"]))
            content = ('<h2>Elenco delle classi di grandezza (Tafel N → I–V)</h2>'
                       '<table class="toc"><tr><th>Tafel</th><th>Titolo (OCR)</th><th>Classe</th></tr>%s</table>'
                       '<h2>Testo</h2>%s' % (els, "\n".join("<p>%s</p>" % esc(p) for p in r.get("paragrafi", []))))
        else:
            content = "\n".join("<p>%s</p>" % esc(p) for p in r.get("paragrafi", []))
            if r.get("titoli"):
                content = ('<h2>%s</h2>' % "<br>".join(esc(t) for t in r["titoli"])) + content
        prevn = supp[i - 1]["seq"] if i > 0 else None
        nxtn = supp[i + 1]["seq"] if i + 1 < len(supp) else None
        pager = '<nav class="pager">%s%s</nav>' % (
            ('<a href="p%03d.html">← foglio %d</a>' % (prevn, prevn)) if prevn else "<span></span>",
            ('<a href="p%03d.html">foglio %d →</a>' % (nxtn, nxtn)) if nxtn else "<span></span>")
        head = ('<a class="back" href="index.html">← Indice del Supplemento</a><h1>%s '
                '<small>foglio %d%s</small></h1>' % (esc(title), seq, (", p. %s" % r["pagina"]) if r.get("pagina") else ""))
        body = head + '<div class="reading">%s<section class="text">%s</section></div>%s' % (fig, content, pager)
        (OUT / "supplemento" / ("p%03d.html" % seq)).write_text(
            page(title + " — Kunstformen der Natur", body, "../"), encoding="utf-8")


def build_search(entries, en=None):
    en = en or {}
    idx = []
    for e in entries:
        ep = en.get(str(e["numero"])) or {}
        cols = " ".join([e.get("sottotitolo") or "", " ".join(e.get("classificazione", [])),
                         " ".join("%s %s" % (f["etichetta"], f.get("famiglia") or "")
                                  for f in e.get("figure", []))])
        en_plain = ""
        if ep:
            en_plain = " ".join([ep.get("classificazione_plain", ""),
                                 " ".join(re.sub(r"<[^>]+>", "", h) for h in ep.get("paragrafi", [])),
                                 " ".join(f.get("plain", "") for f in ep.get("figure", []))])
        nome_ocr = e.get("nome_ocr") or ""
        idx.append({"n": e["numero"], "t": e["titolo"], "c": e.get("classe_grandezza") or "",
                    "k": cols, "e": en_plain, "nome_ocr": nome_ocr})
    body = ('<a class="back" href="index.html">← Indice</a><h1>Cerca</h1>'
            '<p class="sub">Cerca per titolo, specie, famiglia o classificazione (tedesco OCR).</p>'
            '<input id="q" autofocus placeholder="es. Radiolaria, Circogonia, ostracion…">'
            '<p class="note" id="n"></p><ul id="res"></ul>'
            '<script>const IDX=%s;const q=document.getElementById("q"),res=document.getElementById("res"),nn=document.getElementById("n");'
            'function f(){const s=q.value.toLowerCase().trim();if(!s){res.innerHTML="";nn.textContent="";return;}'
            'const h=IDX.filter(x=>(x.t+" "+x.k+" "+x.c+" "+(x.e||"")+" "+(x.nome_ocr||"")).toLowerCase().includes(s));nn.textContent=h.length+" risultati";'
            'res.innerHTML=h.map(x=>`<li><a href="tavola/${String(x.n).padStart(2,"0")}.html">Tafel ${x.n} — ${x.t}</a> <span class="note">classe ${x.c}</span></li>`).join("");}'
            'q.addEventListener("input",f);</script>') % json.dumps(idx, ensure_ascii=False)
    (OUT / "cerca.html").write_text(page("Cerca — Kunstformen der Natur", body), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-img", action="store_true")
    ap.add_argument("--only-img", action="store_true")
    a = ap.parse_args()
    vpath = CORPUS / "voci_ocr2.jsonl"
    entries = load(vpath if vpath.exists() else CORPUS / "voci.jsonl")
    spath = CORPUS / "supplemento_ocr2.jsonl"
    supp = load(spath if spath.exists() else CORPUS / "supplemento.jsonl")
    en_path = BASE / "data/en_geometor/en_plates.json"
    en = json.loads(en_path.read_text(encoding="utf-8")) if en_path.exists() else {}
    extra_path = BASE / "data/en_geometor/en_extra.json"
    en_extra = json.loads(extra_path.read_text(encoding="utf-8")) if extra_path.exists() else None
    sezioni = json.loads((CORPUS / "supplemento_sezioni.json").read_text(encoding="utf-8"))
    pmap = {p["seq"]: p["pdf_page"] for p in load(BASE / "data/vol2/pagine.jsonl")}
    for r in supp:
        r["pdf_page"] = pmap.get(r["seq"])
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / "data").mkdir(exist_ok=True)
    for f in ("voci.jsonl", "voci_ocr2.jsonl", "supplemento.jsonl", "supplemento_ocr2.jsonl",
              "stats.json", "supplemento_sezioni.json"):
        if (CORPUS / f).exists():
            shutil.copyfile(CORPUS / f, OUT / "data" / f)
    en_src = BASE / "data" / "en_geometor" / "en_plates.json"
    if en_src.exists():
        shutil.copyfile(en_src, OUT / "data" / "en_plates.json")
    for src, name in ((BASE / "data" / "en_geometor" / "LICENSE", "LICENSE_geometor_haeckel_MIT.txt"),
                      (BASE / "LICENSE", "LICENSE_MIT.txt"),
                      (BASE / "CORPUS-LICENSE.md", "LICENZE.md"),
                      (BASE / "data" / "README-LICENZE.md", "README-LICENZE.md")):
        if src.exists():
            shutil.copyfile(src, OUT / "data" / name)
    stale = OUT / "supplemento" / "it"
    if stale.exists():
        shutil.rmtree(stale)
    if not a.skip_img:
        n = do_images(entries, supp)
        print("immagini renderizzate:", n)
    if a.only_img:
        return 0
    nums = [e["numero"] for e in entries]
    build_gallery(entries)
    build_plate(entries, nums, en)
    en_links = build_supplement_extra(en_extra, "en",
                                      'English translation — MIT © 2026 phiarchitect, '
                                      '<a href="https://github.com/geometor/haeckel">geometor/haeckel</a>')
    build_supplement(supp, sezioni, en_links)
    build_search(entries, en)
    print("sito:", OUT, "| tavole", len(entries), "| fogli supplemento", len(supp))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
