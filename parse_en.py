#!/usr/bin/env python3
"""Traduzione inglese MIT (geometor/haeckel) -> JSON strutturato per il sito.

Input:  data/en_geometor/en/{decade_XX/plate_NNN.rst, preface.rst, supplement/*.rst}
Output: data/en_geometor/en_plates.json  {numero: {classificazione, paragrafi, figure}}
        data/en_geometor/en_extra.json   {preface: {html,text}, supplement: {nome: {html,text}}}
Fonte: https://github.com/geometor/haeckel commit e85c88f (2026-12-12), licenza MIT
(copyright (c) 2026 phiarchitect). RST minimale: paragrafi separati da riga vuota;
`**...**` apre un blocco figura; prima riga `*...*` = classificazione; inline
`**grassetto**`, `*corsivo*`, ``codice``.
"""
import html
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
EN = BASE / "data" / "en_geometor" / "en"


def inline(s):
    """Testo RST inline -> HTML (escape + grassetto/corsivo/codice)."""
    s = html.escape(s, quote=False)
    s = re.sub(r"``([^`]+)``", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)([^*]+?)(?<!\s)\*(?!\w|\*)", r"<i>\1</i>", s)
    return s


def plain(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def paras(txt):
    blocks = re.split(r"\n\s*\n+", txt.strip())
    return [" ".join(b.split()) for b in blocks if b.strip()]


def parse_plate(txt):
    txt = re.sub(r"(?m)^\s*-\s+(?=\*\*Fig)", "\n", txt)
    ps = paras(txt)
    cls, prose, figs = "", [], []
    cur = None
    for i, p in enumerate(ps):
        if i == 0 and p.startswith("*") and not p.startswith("**"):
            cls = p.strip().strip("*").strip()
            continue
        m = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", p)
        if m:
            cur = {"titolo": inline(m.group(1).strip()), "testo": inline(m.group(2).strip())}
            figs.append(cur)
            continue
        if cur is not None:
            cur["testo"] = (cur["testo"] + " " + inline(p)).strip()
        else:
            prose.append(inline(p))
    for f in figs:
        f["plain"] = plain(f["titolo"] + " " + f["testo"])
        f["titolo_plain"] = plain(f["titolo"])
    return {"classificazione": inline(cls) if cls else "",
            "classificazione_plain": plain(inline(cls)) if cls else "",
            "paragrafi": prose,
            "figure": figs}


def rst_to_html(txt):
    """Convertitore RST minimale (titoli underline, paragrafi, elenchi, tabelle)."""
    lines = txt.split("\n")
    out, buf, i = [], [], 0

    def flush_par():
        if buf:
            out.append("<p>%s</p>" % inline(" ".join(x.strip() for x in buf if x.strip())))
            buf.clear()

    while i < len(lines):
        ln = lines[i]
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if ln.strip() and re.match(r"^(=+|-+|~+|\^+)$", nxt.strip()) and len(nxt.strip()) >= 3 \
                and len(nxt.strip()) >= len(ln.strip()) - 2:
            flush_par()
            tag = "h2" if nxt.strip()[0] == "=" else "h3"
            out.append("<%s>%s</%s>" % (tag, html.escape(ln.strip()), tag))
            i += 2
            continue
        if not ln.strip():
            flush_par()
            i += 1
            continue
        if ln.lstrip().startswith(("- ", "* ")):
            flush_par()
            items = []
            while i < len(lines) and lines[i].lstrip().startswith(("- ", "* ")):
                items.append("<li>%s</li>" % inline(lines[i].lstrip()[2:].strip()))
                i += 1
            out.append("<ul>%s</ul>" % "".join(items))
            continue
        if ln.lstrip().startswith(".. list-table::"):
            flush_par()
            title = ln.split("::", 1)[1].strip()
            i += 1
            while i < len(lines) and lines[i].lstrip().startswith(":"):
                i += 1
            rows = []
            while i < len(lines):
                s = lines[i]
                if not s.strip():
                    if rows and i + 1 < len(lines) and not lines[i + 1].startswith((" ", "\t")):
                        i += 1
                        break
                    i += 1
                    continue
                if not s.startswith(" "):
                    break
                st = s.strip()
                if st.startswith("* -"):
                    rows.append([st[3:].strip()])
                elif st.startswith("- ") and rows:
                    rows[-1].append(st[2:].strip())
                elif st == "-":
                    rows[-1].append("") if not rows[-1] or len(rows[-1]) else None
                elif rows:
                    rows[-1][-1] = (rows[-1][-1] + " " + st).strip()
                i += 1
            h = ["<h3>%s</h3>" % html.escape(title) if title else ""]
            if rows:
                h.append('<table class="toc">')
                for k, r in enumerate(rows):
                    tag = "th" if k == 0 else "td"
                    h.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (tag, inline(c), tag) for c in r))
                h.append("</table>")
            out.append("".join(h))
            continue
        if ln.startswith("+") and ln.rstrip().endswith("+"):
            # grid table: blocchi consecutivi di +---+ / | ... |
            flush_par()
            tbl = []
            while i < len(lines) and (lines[i].startswith("+") or lines[i].startswith("|")):
                tbl.append(lines[i])
                i += 1
            rows = [r for r in tbl if r.startswith("|") and not set(r) <= set("+-=| ")]
            h = ["<table class='toc'>"]
            for k, r in enumerate(rows):
                cells = [c.strip() for c in r.strip().strip("|").split("|")]
                tag = "th" if k == 0 else "td"
                h.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (tag, inline(c), tag) for c in cells))
            h.append("</table>")
            out.append("".join(h))
            continue
        buf.append(ln)
        i += 1
    flush_par()
    return "\n".join(out)


def main():
    out = {}
    for p in sorted((EN).rglob("plate_*.rst")):
        n = int(re.search(r"plate_(\d+)", p.name).group(1))
        out[n] = parse_plate(p.read_text(encoding="utf-8"))
    (BASE / "data/en_geometor/en_plates.json").write_text(
        json.dumps(out, ensure_ascii=False), encoding="utf-8")
    extra = {"preface": {"html": rst_to_html((EN / "preface.rst").read_text(encoding="utf-8"))},
             "supplement": {}}
    extra["preface"]["text"] = plain(extra["preface"]["html"])
    for p in sorted((EN / "supplement").glob("*.rst")):
        h = rst_to_html(p.read_text(encoding="utf-8"))
        extra["supplement"][p.stem] = {"html": h, "text": plain(h)}
    (BASE / "data/en_geometor/en_extra.json").write_text(
        json.dumps(extra, ensure_ascii=False), encoding="utf-8")
    print("plates", len(out), "figs", sum(len(v["figure"]) for v in out.values()),
          "supp", len(extra["supplement"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
