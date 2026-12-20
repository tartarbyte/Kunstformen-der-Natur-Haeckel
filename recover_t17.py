#!/usr/bin/env python3
"""Recupero della Tafel 17 «Porpema» dalla copia Smithsonian (KunstformenderN00Haec).

La copia UNC (primaria) non contiene la Tafel 17. Da qui:
- input: data/t17/t17_testo_grezzo.txt (blocco OCR djvu.txt Smithsonian,
  dal titolo della tavola fino alla testa della pagina tavola);
- input: data/t17/raw/t17_tavola_n92.jpg (facsimile tavola, pagina BookReader
  n=92 della copia Smithsonian, verificato con vision: «Tafel 17. — Porpema.»);
- output: data/t17/voci_t17.jsonl (1 record, schema v1) + copia
  site/img/tavole/17.jpg.
Regole (testo piatto, senza coordinate): titolo = riga 0; sottotitolo = prima
riga non vuota; classificazione = righe seguenti fino alla prima riga vuota;
prosa = blocchi separati da riga vuota prima della prima didascalia; didascalie
= gruppi che iniziano con «Fig. N…» seguiti da una riga «Familie …»
(sottodidascalie «Fig. k.» interne vanno nella descrizione del gruppo);
«S—12» = OCR di «8—12». Dehyphenation stessa regola del corpus.
"""
import json
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
RAW = BASE / "data" / "t17" / "t17_testo_grezzo.txt"
IMG = BASE / "data" / "t17" / "raw" / "t17_tavola_n92.jpg"
OUT = BASE / "data" / "t17" / "voci_t17.jsonl"
HYPH = ("-", "=", "—", "–", "\u00ad")
FIG_RE = re.compile(r"^[-\s]*Fig\.\s*([0-9lIS]{1,2})\s*(?:[—–-]\s*([0-9lIS]{1,2})|u\.\s*([0-9lIS]{1,2}))?\s*[.,]\s*(.*)$")
SUB_RE = re.compile(r"^[-\s]*Fig\.\s*\d")


def dehyphen(rows):
    out = []
    for t in rows:
        if out and out[-1].endswith(HYPH) and t[:1].islower():
            out[-1] = out[-1].rstrip("".join(HYPH)) + t
        else:
            out.append(t)
    return out


def num_from(tok):
    tok = tok.replace("l", "1").replace("I", "1")
    if tok == "S":
        tok = "8"
    return int(tok)


def classi_17():
    p = BASE / "data" / "corpus" / "supplemento.jsonl"
    if not p.exists():
        return None
    for line in open(p, encoding="utf-8"):
        r = json.loads(line)
        if r.get("seq") == 121:
            for v in r.get("elenco_tavole", []):
                if int(v["numero"]) == 17:
                    return v["classi"]
    return None


def main():
    lines = [l.strip() for l in RAW.read_text(encoding="utf-8").split("\n")]
    head = lines[0]
    m = re.match(r"Tafel\s+(\d+)\b[.—–\-\s]+(\S+)", head)
    numero, titolo = int(m.group(1)), m.group(2).strip(".")
    i = 1
    while not lines[i]:
        i += 1
    sub = lines[i].strip().strip("|").strip()
    i += 1
    while i < len(lines) and not lines[i]:
        i += 1
    cls = []
    while i < len(lines) and lines[i].strip():
        cls.append(lines[i].strip().strip("|").strip())
        i += 1
    # prosa: blocchi separati da riga vuota finche' non arriva una didascalia
    paras, cur, figs = [], [], []
    while i < len(lines):
        t = lines[i].strip().strip("|").strip() if lines[i] else ""
        if not t:
            if cur and not figs:
                paras.append(cur)
                cur = []
            i += 1
            continue
        if FIG_RE.match(t):
            break
        cur.append(t)
        i += 1
    if cur:
        paras.append(cur)
    paras = [" ".join(dehyphen(p)) for p in paras]

    # didascalie: gruppi con famiglia; le righe intermedie vanno nel gruppo
    group = None
    while i < len(lines):
        t = lines[i].strip().strip("|").strip() if lines[i] else ""
        i += 1
        if not t:
            continue
        fm = FIG_RE.match(t)
        nxt = next((x.strip() for x in lines[i:] if x.strip()), "")
        is_group = bool(fm) and nxt.lower().startswith("familie")
        if is_group:
            if group:
                figs.append(group)
            n0 = num_from(fm.group(1))
            extra = []
            end = fm.group(2) or fm.group(3)
            if end:
                extra = list(range(n0 + 1, num_from(end) + 1))
            group = {"numero": str(n0), "numeri_extra": extra, "etichetta": fm.group(4).strip(),
                     "riga_cruda": t, "famiglia": None, "descrizione": []}
            continue
        if group is None:
            continue
        if group["famiglia"] is None and t.lower().startswith("familie"):
            group["famiglia"] = t
        else:
            group["descrizione"].append(t)
    if group:
        figs.append(group)
    for f in figs:
        f["descrizione"] = " ".join(dehyphen(f["descrizione"]))

    parts = [head, sub] + cls + paras
    for f in figs:
        parts.append(f["riga_cruda"])
        if f["famiglia"]:
            parts.append(f["famiglia"])
        if f["descrizione"]:
            parts.append(f["descrizione"])
    testo = "\n".join(p for p in parts if p)
    rec = {
        "schema_version": "1", "id": numero, "volume": 1, "numero": numero,
        "titolo": titolo, "titolo_testo": titolo, "titolo_tavola": titolo,
        "riga_testa": head, "sottotitolo": sub, "classificazione": cls,
        "paragrafi": paras, "figure": figs,
        "classe_grandezza": classi_17(),
        "pagine": [], "pdf_pages": [],
        "pagina_tavola": {"seq": None, "pdf_page": None, "fonte": "smithsonian",
                          "n": 92, "file": "img/tavole/17.jpg",
                          "img_src": "data/t17/raw/t17_tavola_n92.jpg"},
        "flags": [],
        "testo_integrale": testo, "caratteri": len(testo),
        "provenienza": {
            "copia": "Smithsonian Libraries / BHL",
            "item": "KunstformenderN00Haec",
            "url": "https://archive.org/details/KunstformenderN00Haec",
            "testo": "KunstformenderN00Haec_djvu.txt",
            "tavola_n": 92,
            "nota": "Tafel 17 assente nella copia UNC; testo e facsimile dalla copia Smithsonian",
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    site_img = BASE / "site" / "img" / "tavole" / "17.jpg"
    site_img.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(IMG, site_img)
    print("T17:", titolo, "| classi", rec["classe_grandezza"], "| par", len(paras),
          "| figure", len(figs), [f["numero"] + ("–" + str(f["numeri_extra"][-1]) if f["numeri_extra"] else "") for f in figs],
          "| char", rec["caratteri"])
    print(" fig1:", figs[0]["etichetta"], "|", figs[0]["famiglia"])
    print(" fig4:", figs[-1]["etichetta"], "|", figs[-1]["famiglia"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
