#!/usr/bin/env python3
"""Kunstformen — parser del Supplemento (vol. 2, leaf 116–166) -> supplemento.jsonl.

Struttura misurata sul vol. 2 (vedi PROVENANCE.md, fase 2d):
  paratesto      leaf 116–117   frontespizio «Kunstformen der Natur.» + «Die
                                Nachricht vom Verleger …»
  prolegomena    leaf 118–121   pp. 4–7   titolo OCR «~giad?xvovt.» (Προλεγόμενα)
  I              leaf 122–123   pp. 8–9   «I. Die Bauformen …»
  II             leaf 124–126   pp. 10–12 «II. Die Grundformen der Organismen …»
  III            leaf 127–162   pp. 13–48 «III. Die Kunstformen …»
  tabella_1      leaf 163       p. 49     «Erste Tabelle …»
  tabella_2      leaf 164       p. 50     «Zweite Tabelle …»
  tabella_3      leaf 165       p. 51     «Dritte Tabelle …»
  tabella_4      leaf 166       p. 52 (non numerata) «Vierte Tabelle …»
Esclusi: leaf 169–172 (avviso pubblicitario, figure, copertina), leaf 174 (2-up
duplicato), leaf 168/173/175 bianchi.

Regole: due colonne se la colonna destra (centro >= metà pagina) ha >= 5 righe
e nessuna riga larga (> 60% W); lettura colonna sinistra poi destra. Paragrafo
nuovo quando x0 >= margine + 8 pt (margine = x0 modale della colonna). Titolo =
riga centrata corta (<= 60 car.) senza punteggiatura finale, o che inizia con
numero romano / «…tabelle». Dehyphenation in lettura ('-'/'=' + minuscola).
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent

SEZIONI = [
    ("paratesto", 116, 117, "paratesto", "frontespizio e avviso dell'editore"),
    ("prolegomena", 118, 121, "prosa", "~giad?xvovt. (Προλεγόμενα)"),
    ("I", 122, 123, "prosa", "I. Die Bauformen"),
    ("II", 124, 126, "prosa", "II. Die Grundformen der Organismen"),
    ("III", 127, 162, "prosa", "III. Die Kunstformen"),
    ("tabella_1", 163, 163, "tabella", "Erste Tabelle"),
    ("tabella_2", 164, 164, "tabella", "Zweite Tabelle"),
    ("tabella_3", 165, 165, "tabella", "Dritte Tabelle"),
    ("tabella_4", 166, 166, "tabella", "Vierte Tabelle"),
]
HYPH = ("-", "=", "—", "–", "\u00ad")
ROMAN_RE = re.compile(r"^(?:[IVX]{1,4}\.|[^ ]{1,30}\s*[Tt]abelle|\S{0,3}\s*[Tt]abelle|[A-Za-z]\.\s+)")
HEAD_RE = re.compile(r"^(?:[IVX]{1,4}\.\s|.{0,17}[Tt]abelle|.{0,17}[Xx]a[bt]e|l?[A-Z][a-zäöüß]{2,}\.$)")
LIST_RE = re.compile(r"^\d{1,2}\.")
NUMPAGE_RE = re.compile(r"^\d{1,3}$")
ELENCO_RE = re.compile(r"^(\d{1,3})\s*[.,]?\s+(.*?)\s+([0-9A-Za-z/|,\-–—\s]{1,14})$")
SCALA_TR = str.maketrans({"7": "I", "l": "I", "1": "I", "i": "I", "|": "I",
                           "/": "I", "Z": "I", "F": "V", "f": "V"})
SCALA_VALID = re.compile(r"^[IV]+(?:(?:\s*[,\-–—]\s*|\s+)[IV]+)*$")


def sezione_of(seq):
    for sid, a, b, tipo, tit in SEZIONI:
        if a <= seq <= b:
            return sid, tipo, tit
    return None


def dehyphen(rows):
    out = []
    for t in rows:
        if out and out[-1].endswith(HYPH) and t[:1].islower():
            out[-1] = out[-1].rstrip("".join(HYPH)) + t
        else:
            out.append(t)
    return out


def is_heading(r, W, first=False):
    t = r["testo"].strip()
    if not t or len(t) > 90 or NUMPAGE_RE.match(t) or LIST_RE.match(t):
        return False
    if ROMAN_RE.match(t) and len(t) <= 90 and r["y0"] < 400:
        return True
    c = (r["x0"] + r["x1"]) / 2.0
    if first and " " not in t and 4 <= len(t) <= 40 and t[-1] == ".":
        return abs(c - W / 2.0) <= 0.10 * W
    if len(t) > 62 or len(t) < 3:
        return False
    if abs(c - W / 2.0) > 0.10 * W:
        return False
    if (r["x1"] - r["x0"]) > 0.62 * W:
        return False
    if t[-1] in ".,;:!?":
        return False
    return len(t.split()) <= 4


def columns(p):
    rows = [r for r in p["righe"] if r["testo"].strip()]
    W = p["width"]
    mid = W / 2.0
    left = [r for r in rows if (r["x0"] + r["x1"]) / 2.0 < mid]
    right = [r for r in rows if (r["x0"] + r["x1"]) / 2.0 >= mid]
    wide = [r for r in rows if (r["x1"] - r["x0"]) > 0.60 * W]
    if right and len(right) >= 5 and len(left) >= 5 and len(wide) <= 1:
        return [("sx", left), ("dx", right)], 2
    return [("unica", rows)], 1


def parse_page(p):
    W = p["width"]
    cols, ncol = columns(p)
    titoli, paragrafi, flag = [], [], []
    for name, rows in cols:
        rows = sorted(rows, key=lambda r: (round((r["y0"] + r["y1"]) / 2, 1), r["x0"]))
        rows = [r for r in rows if not NUMPAGE_RE.match(r["testo"].strip())]
        if not rows:
            continue
        longs = [r for r in rows if len(r["testo"]) > 25]
        margin = round(collections.Counter(round(r["x0"]) for r in longs).most_common(1)[0][0]) \
            if longs else round(min(r["x0"] for r in rows))
        para = []
        for idx, r in enumerate(rows):
            t = r["testo"].strip()
            if is_heading(r, W, first=(idx == 0 and name == cols[0][0])):
                titoli.append(t)
                if para:
                    paragrafi.append(para)
                    para = []
                continue
            if r["x0"] > margin + 8 and para:
                paragrafi.append(para)
                para = [t]
            else:
                para.append(t)
        if para:
            paragrafi.append(para)
    paras = [" ".join(dehyphen(x)) for x in paragrafi]
    testo = "\n".join(([t for t in titoli] if ncol == 1 else []) + paras)
    allrows = p["righe"]
    if allrows and sum(1 for r in allrows if LIST_RE.match(r["testo"].strip())) >= 0.35 * len(allrows):
        flag.append("elenco")
    return {"titoli": titoli, "paragrafi": paras, "colonne": ncol,
            "testo": testo, "caratteri": len(testo), "flags": flag}


def table_titles(p):
    out = []
    for r in sorted(p["righe"], key=lambda r: r["y0"]):
        t = r["testo"].strip()
        if r["y0"] < 230 and len(t) > 12 and not NUMPAGE_RE.match(t):
            out.append(t)
            if len(out) == 2:
                break
    return out


def cluster_columns(rows, gap=10.0, merge=18.0):
    """Colonne per x0: cluster con gap <= gap, fusi se centri a <= merge pt."""
    rs = [r for r in rows if r["testo"].strip() and (r["x1"] - r["x0"]) < 0.30 * 700]
    clusters = []
    for r in sorted(rs, key=lambda r: r["x0"]):
        if clusters and r["x0"] - clusters[-1]["hi"] <= gap:
            clusters[-1]["xs"].append(r["x0"])
            clusters[-1]["hi"] = r["x0"]
        else:
            clusters.append({"xs": [r["x0"]], "lo": r["x0"], "hi": r["x0"]})
    merged = []
    for c in clusters:
        c["center"] = sum(c["xs"]) / len(c["xs"])
        if merged and c["center"] - merged[-1]["center"] <= merge:
            merged[-1]["xs"].extend(c["xs"])
            merged[-1]["hi"] = c["hi"]
            merged[-1]["center"] = sum(merged[-1]["xs"]) / len(merged[-1]["xs"])
        else:
            merged.append(c)
    out = []
    for i, c in enumerate(merged, 1):
        lo, hi = min(c["xs"]), max(c["xs"])
        members = [r for r in rs if lo - 3 <= r["x0"] <= hi + 3]
        members.sort(key=lambda r: (round((r["y0"] + r["y1"]) / 2, 1), r["x0"]))
        out.append({"col": i, "x0_min": round(lo, 1), "x0_max": round(hi, 1),
                    "n": len(members),
                    "righe": [r["testo"].strip() for r in members]})
    return out


def y_rows(rows, tol=4.0):
    """Righe per fascia y (celle ordinate per x0)."""
    items = sorted((r for r in rows if r["testo"].strip()),
                   key=lambda r: (r["y0"] + r["y1"]) / 2)
    bands = []
    for r in items:
        yc = (r["y0"] + r["y1"]) / 2.0
        if bands and abs(yc - bands[-1]["y"]) <= tol:
            bands[-1]["celle"].append(r)
        else:
            bands.append({"y": yc, "celle": [r]})
    out = []
    for b in bands:
        cells = sorted(b["celle"], key=lambda r: r["x0"])
        out.append({"y": round(b["y"], 1),
                    "celle": [{"x0": round(c["x0"], 1),
                               "testo": c["testo"].strip()} for c in cells]})
    return out


def parse_elenco(p):
    """Leaf 121: elenco 'Tafel N. Titolo  classe (I–V)' in due colonne."""
    found, bad = {}, []
    for r in sorted(p["righe"], key=lambda r: (round((r["y0"] + r["y1"]) / 2 / 4), r["x0"])):
        t = r["testo"].strip()
        if not t:
            continue
        m = ELENCO_RE.match(t)
        if m and 1 <= int(m.group(1)) <= 100 and len(m.group(2)) > 1:
            sc = re.sub(r"\s+", " ", m.group(3).translate(SCALA_TR).strip())
            sc = re.sub(r"\s*([,–—-])\s*", r"\1", sc)
            if SCALA_VALID.match(sc):
                n = int(m.group(1))
                if n not in found:
                    found[n] = {"numero": n, "titolo_ocr": m.group(2).strip(), "classi": sc}
                    continue
        bad.append(t)
    voci = [found[k] for k in sorted(found)]
    mancanti = [n for n in range(1, 101) if n not in found]
    return voci, mancanti, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pagine", nargs="?", default="data/vol2/pagine.jsonl")
    ap.add_argument("--out", default="data/vol2/supplemento.jsonl")
    ap.add_argument("--sezioni-out", default="data/vol2/supplemento_sezioni.json")
    args = ap.parse_args()
    pages = {p["seq"]: p for p in (json.loads(l) for l in open(args.pagine, encoding="utf-8"))}
    recs = []
    for seq in sorted(pages):
        info = sezione_of(seq)
        if not info:
            continue
        sid, tipo, _ = info
        p = pages[seq]
        out = parse_page(p)
        extra = {}
        if tipo == "tabella":
            # tabelle: niente paragrafi, testo grezzo per righe + griglie per x/y
            out["paragrafi"] = []
            out["titoli"] = table_titles(p)
            out["testo"] = "\n".join(r["testo"].strip() for r in p["righe"] if r["testo"].strip())
            out["caratteri"] = len(out["testo"])
            out["flags"] = ["tabella_grezza"]
            extra["colonne_x"] = cluster_columns(p["righe"])
            extra["righe_y"] = y_rows(p["righe"])
        if seq == 121:
            voci, mancanti, _bad = parse_elenco(p)
            extra["elenco_tavole"] = voci
            if mancanti:
                out["flags"].append("elenco_mancanti:%s" % mancanti)
        rec = {
            "volume": 2, "seq": seq, "pagina": p["pagina"], "sezione": sid,
            "tipo": tipo, "titoli": out["titoli"], "colonne": out["colonne"],
            "paragrafi": out["paragrafi"], "testo": out["testo"],
            "caratteri": out["caratteri"], "flags": out["flags"],
        }
        rec.update(extra)
        recs.append(rec)
    with open(args.out, "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    sez = []
    for sid, a, b, tipo, tit in SEZIONI:
        rr = [r for r in recs if r["sezione"] == sid]
        pag = [r["pagina"] for r in rr if r["pagina"]]
        heads = []
        for r in rr:
            for t in r["titoli"]:
                if t not in heads:
                    heads.append(t)
        sez.append({"id": sid, "tipo": tipo, "titolo_note": tit,
                    "leaf_da": a, "leaf_a": b,
                    "pagine": ("%d-%d" % (min(pag), max(pag))) if pag else None,
                    "fogli": len(rr), "paragrafi": sum(len(r["paragrafi"]) for r in rr),
                    "caratteri": sum(r["caratteri"] for r in rr),
                    "titoli_ocr": heads[:6]})
    Path(args.sezioni_out).write_text(json.dumps(sez, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    print("supplemento:", len(recs), "fogli ->", args.out)
    for s in sez:
        print(" %-12s %-8s leaf %d-%d pag %-6s fogli %d par %d char %d | %s" % (
            s["id"], s["tipo"], s["leaf_da"], s["leaf_a"], s["pagine"], s["fogli"],
            s["paragrafi"], s["caratteri"], " / ".join(s["titoli_ocr"][:2])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
