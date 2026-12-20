#!/usr/bin/env python3
"""Kunstformen — consolidamento del corpus: v1 + v2 -> data/corpus/voci.jsonl.

Unifica le voci tavola dei due volumi in un unico file ordinato per numero di
tavola, aggancia la classe di grandezza dall'elenco del Supplemento (leaf 121:
`elenco_tavole`), proietta lo schema del record (SCHEMA_VERSION 1), copia il
Supplemento in data/corpus/ e scrive stats.json.
id = numero di tavola (1–100; 17 assente: presente solo nella copia Smithsonian).
"""
import argparse
import collections
import json
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
SCHEMA = "1"
FIG_KEYS = ("numero", "numeri_extra", "etichetta", "famiglia", "riga_cruda", "descrizione")
MISSING = set()


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def fallback_tavole(entries, pagine_path, volume):
    """Aggancia per posizione le pagine `figura` libere alle voci senza
    pagina_tavola (tra ultima pagina di testo e prima della voce successiva)."""
    import parse_entries as P
    pages = {p["seq"]: p for p in load(pagine_path)}
    kinds = {s: P.classify(p) for s, p in pages.items()}
    used = {e["pagina_tavola"]["seq"] for e in entries
            if e.get("pagina_tavola") and e["volume"] == volume}
    figur = sorted(s for s, k in kinds.items() if k == "figura" and s not in used)
    es = sorted([e for e in entries if e["volume"] == volume], key=lambda e: e["numero"])
    out = []
    for e in es:
        if e.get("pagina_tavola") or not e["pagine"]:
            continue
        lo = max(e["pagine"])
        nxt = [x["pagine"][0] for x in es if x["pagine"] and x["pagine"][0] > lo]
        hi = min(nxt) if nxt else 10 ** 6
        cands = [s for s in figur if lo < s < hi]
        if not cands:
            continue
        s = cands[0]
        p = pages[s]
        big = max(p["immagini"], key=lambda i: (i["x1"] - i["x0"]) * (i["y1"] - i["y0"])) \
            if p["immagini"] else None
        e["pagina_tavola"] = {"seq": s, "pdf_page": p["pdf_page"], "bbox": big,
                              "larghezza": p["width"], "altezza": p["height"],
                              "fonte": "posizione"}
        if len(cands) > 1:
            e["flags"].append("tavola_per_posizione_ambigua:%s" % cands)
        else:
            e["flags"].append("tavola_per_posizione")
        figur.remove(s)
        out.append(e["numero"])
    return out


def complete_pdf_pages(entries, pagine_path, volume, pdf_path):
    """Completa `pdf_page` per le pagine-tavola agganciate per posizione:
    (1) assegnazione 1:1 tra ancore mappate se il numero di fogli residui
    coincide con le pagine PDF del buco; (2) altrimenti per le pagine `figura`
    sceglie la pagina PDF con più inchiostro (tavola) tra quelle libere."""
    pages = load(pagine_path)
    anc = sorted((p["seq"], p["pdf_page"]) for p in pages if p["pdf_page"] is not None)
    assigned = dict(anc)
    for (a, pa), (c, pc) in zip(anc, anc[1:]):
        left = [s for s in range(a + 1, c) if s not in assigned]
        free = [q for q in range(pa + 1, pc)]
        if len(left) == len(free):
            for s, q in zip(left, free):
                assigned[s] = q
    todo = [e for e in entries if e["volume"] == volume and e.get("pagina_tavola")
            and e["pagina_tavola"].get("pdf_page") is None
            and e["pagina_tavola"].get("seq") is not None]
    if not todo:
        return 0
    import pymupdf
    doc = pymupdf.open(pdf_path)

    def ink(i):
        px = doc[i].get_pixmap(matrix=pymupdf.Matrix(0.35, 0.35), colorspace=pymupdf.csGRAY)
        s = px.samples
        return sum(1 for b in s if b < 200) / max(1, len(s))

    n = 0
    for e in todo:
        seq = e["pagina_tavola"]["seq"]
        if seq in assigned and assigned[seq] is not None:
            e["pagina_tavola"]["pdf_page"] = assigned[seq]
            e["pdf_pages"].append(assigned[seq])
            n += 1
            continue
        # pagina figura in un buco non uniforme: massimo inchiostro tra le libere
        cand = None
        for (a, pa), (c, pc) in zip(anc, anc[1:]):
            if a < seq < c:
                usedq = set(assigned.get(s) for s in range(a + 1, c))
                cand = [q for q in range(pa + 1, pc) if q not in usedq]
                break
        if cand:
            q = max(cand, key=ink)
            assigned[seq] = q
            e["pagina_tavola"]["pdf_page"] = q
            e["pagina_tavola"]["fonte"] = "inchiostro"
            e["flags"].append("tavola_per_inchiostro")
            e["pdf_pages"].append(q)
            n += 1
    return n


def classi_map(supp_path):
    out = {}
    for r in load(supp_path):
        if r.get("seq") == 121:
            for v in r.get("elenco_tavole", []):
                out[int(v["numero"])] = v["classi"]
    return out


def proj(e, classi):
    fig = [{k: x.get(k) for k in FIG_KEYS} for x in e.get("figure", [])]
    rec = {
        "schema_version": SCHEMA,
        "id": e["numero"],
        "volume": e["volume"],
        "numero": e["numero"],
        "titolo": e["titolo"],
        "titolo_testo": e.get("titolo_testo"),
        "titolo_tavola": e.get("titolo_tavola"),
        "riga_testa": e.get("riga_testa"),
        "sottotitolo": e.get("sottotitolo"),
        "classificazione": e.get("classificazione", []),
        "paragrafi": e.get("paragrafi", []),
        "figure": fig,
        "classe_grandezza": classi,
        "pagine": e.get("pagine", []),
        "pdf_pages": e.get("pdf_pages", []),
        "pagina_tavola": e.get("pagina_tavola"),
        "flags": list(e.get("flags", [])),
        "testo_integrale": e.get("testo_integrale", ""),
        "caratteri": e.get("caratteri", 0),
    }
    if e.get("tavola_zur"):
        rec["tavola_zur"] = e["tavola_zur"]
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", default="data/pilot/voci.jsonl")
    ap.add_argument("--vol2", default="data/vol2/voci.jsonl")
    ap.add_argument("--t17", default="data/t17/voci_t17.jsonl")
    ap.add_argument("--pilot-pagine", default="data/pilot/pagine.jsonl")
    ap.add_argument("--vol2-pagine", default="data/vol2/pagine.jsonl")
    ap.add_argument("--supp", default="data/vol2/supplemento.jsonl")
    ap.add_argument("--sezioni", default="data/vol2/supplemento_sezioni.json")
    ap.add_argument("--out", default="data/corpus")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cmap = classi_map(a.supp)
    extra_src = load(a.t17) if Path(a.t17).exists() else []
    entries = sorted(load(a.pilot) + load(a.vol2) + extra_src, key=lambda e: e["numero"])
    recf = BASE / "data" / "recuperi" / "tavole_smithsonian.json"
    if recf.exists():
        rec = json.loads(recf.read_text(encoding="utf-8"))
        for e in entries:
            if not e.get("pagina_tavola") and str(e["numero"]) in rec:
                e["pagina_tavola"] = rec[str(e["numero"])]
    auto = fallback_tavole(entries, a.pilot_pagine, 1) + fallback_tavole(entries, a.vol2_pagine, 2)
    print("pagina_tavola per posizione:", auto)
    f1 = complete_pdf_pages(entries, a.pilot_pagine, 1, "data/pilot/raw/kunstformenderna01haec.pdf")
    f2 = complete_pdf_pages(entries, a.vol2_pagine, 2, "data/vol2/raw/kunstformenderna02haec.pdf")
    print("pdf_page completati:", f1 + f2)
    nums = [e["numero"] for e in entries]
    errs = []
    if len(nums) != len(set(nums)):
        errs.append("numeri duplicati")
    if set(nums) != set(range(1, 101)) - MISSING:
        errs.append("numeri inattesi: %s" % sorted(set(range(1, 101)) ^ (set(nums) | MISSING)))
    for e in entries:
        for k in ("numero", "titolo", "testo_integrale", "pagine", "figure"):
            if k not in e:
                errs.append("T%s campo mancante %s" % (e.get("numero"), k))
        if not e.get("testo_integrale"):
            errs.append("T%s testo vuoto" % e.get("numero"))
    if errs:
        print("ERRORI:", errs)
        raise SystemExit(1)

    recs = [proj(e, cmap.get(e["numero"])) for e in entries]
    with open(out / "voci.jsonl", "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    shutil.copyfile(a.supp, out / "supplemento.jsonl")
    shutil.copyfile(a.sezioni, out / "supplemento_sezioni.json")
    supp = load(a.supp)

    flags = collections.Counter()
    clean = 0
    for r in recs:
        if not r["flags"]:
            clean += 1
        for fl in r["flags"]:
            flags[fl.split(":")[0]] += 1
    classi = collections.Counter(r["classe_grandezza"] for r in recs)
    data = {
        "schema_version": SCHEMA,
        "voci": len(recs),
        "tavole_mancanti": sorted(MISSING),
        "per_volume": {str(v): sum(1 for r in recs if r["volume"] == v) for v in (1, 2)},
        "figure": sum(len(r["figure"]) for r in recs),
        "paragrafi": sum(len(r["paragrafi"]) for r in recs),
        "caratteri": sum(r["caratteri"] for r in recs),
        "senza_flag": clean,
        "flag": dict(flags),
        "senza_pagina_tavola": [r["numero"] for r in recs if not r["pagina_tavola"]],
        "classi_grandezza": dict(classi),
        "senza_classe": [r["numero"] for r in recs if not r["classe_grandezza"]],
        "classi_ambigue": sorted(n for n, c in cmap.items() if c and (re.search(r"[-—]", c) or " " in c)),
        "classi_multiple": sorted(n for n, c in cmap.items() if c and "," in c),
        "supplemento": {
            "fogli": len(supp),
            "prosa": sum(1 for r in supp if r["tipo"] == "prosa"),
            "tabelle": sum(1 for r in supp if r["tipo"] == "tabella"),
            "paratesto": sum(1 for r in supp if r["tipo"] == "paratesto"),
            "caratteri": sum(r["caratteri"] for r in supp),
            "paragrafi": sum(len(r["paragrafi"]) for r in supp),
        },
    }
    (out / "stats.json").write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    print("corpus:", len(recs), "voci ->", out / "voci.jsonl")
    print(" figure %d | paragrafi %d | caratteri %d | senza flag %d" % (
        data["figure"], data["paragrafi"], data["caratteri"], clean))
    print(" flags:", data["flag"])
    print(" senza pagina_tavola:", len(data["senza_pagina_tavola"]),
          data["senza_pagina_tavola"])
    print(" senza classe:", data["senza_classe"], "| classi ambigue:", data["classi_ambigue"])
    print(" supplemento:", data["supplemento"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
