#!/usr/bin/env python3
"""Applica l'OCR Tesseract (data/ocr2/raw/vol2.pages.jsonl) al Supplemento.

Input:  data/corpus/supplemento.jsonl (scaffold: sezione, tipo, pagina, colonne,
        titoli, colonne_x, elenco_tavole, ...)
Output: data/corpus/supplemento_ocr2.jsonl
Regole: titoli = prime k righe OCR (k = n. titoli vecchi, <=3); prosa =
paragrafi per rientretto (x0 > margine+9) o cambio colonna/pagina; tabelle =
colonne_x con un'unica colonna di righe (testo per riga, ordine di lettura);
paratesto = righe in blocchi. Campi vecchi conservati in `ocr_1904`.
"""
import json
from pathlib import Path

import apply_ocr2 as A

BASE = Path(__file__).resolve().parent
CORPUS = BASE / "data" / "corpus"


def page_lines(rec):
    segs = A.ordered(rec)
    out = []
    for s in segs:
        t = A.norm(s["t"])
        if not t or not any(ch.isalnum() for ch in t):
            continue
        out.append({"t": t, "x0": s["x0"], "x1": s["x1"], "y0": s["y0"], "k": s["k"]})
    return out


def join_hyph(lines):
    res = []
    for t in lines:
        if res and res[-1].endswith(A.HYPH) and t[:1].islower():
            res[-1] = res[-1].rstrip("".join(A.HYPH)) + t
        else:
            res.append(t)
    return " ".join(res)


def paras_from(segs):
    if not segs:
        return []
    base = {}
    for s in segs:
        base[s["k"]] = min(base.get(s["k"], 1e9), s["x0"])
    paras, cur, prev_k, prev_y = [], [], None, None
    for s in segs:
        new = False
        if cur:
            if s["k"] != prev_k:
                new = True
            elif s["x0"] > base[s["k"]] + 9 and (prev_y is None or s["y0"] - prev_y < 60):
                new = True
        if new:
            paras.append(join_hyph([x["t"] for x in cur]))
            cur = []
        cur.append(s)
        prev_k, prev_y = s["k"], s["y0"]
    if cur:
        paras.append(join_hyph([x["t"] for x in cur]))
    return [p for p in paras if p]


def main():
    old = [json.loads(l) for l in open(CORPUS / "supplemento.jsonl", encoding="utf-8")]
    ocr = {}
    for l in open(BASE / "data/ocr2/raw/vol2.pages.jsonl", encoding="utf-8"):
        r = json.loads(l)
        ocr[r["seq"]] = r
    out = []
    n2 = 0
    for r in old:
        r2 = json.loads(json.dumps(r))
        rec = ocr.get(r["seq"])
        if not rec or r["tipo"] not in ("prosa", "tabella", "paratesto"):
            out.append(r2)
            continue
        r2["ocr_1904"] = {k: r.get(k) for k in ("titoli", "paragrafi", "testo", "caratteri")}
        segs = page_lines(rec)
        k = min(len(r.get("titoli") or []), 3)
        tit = [s["t"] for s in segs[:k]]
        rest = segs[k:]
        if r["tipo"] == "tabella":
            r2["titoli"] = tit
            r2["paragrafi"] = []
            rows = [s["t"] for s in rest]
            r2["colonne_x"] = [{"col": 1, "x0_min": round(min(s["x0"] for s in rest), 1) if rest else 0,
                                "x0_max": round(max(s["x1"] for s in rest), 1) if rest else 0,
                                "n": len(rows), "righe": rows}]
            if not r2["colonne_x"]:
                r2["colonne_x"] = []
        elif r["tipo"] == "paratesto":
            r2["titoli"] = tit
            r2["paragrafi"] = paras_from(rest)
        else:
            r2["titoli"] = tit
            r2["paragrafi"] = paras_from(rest)
        r2["testo"] = "\n".join(x for x in (tit + r2["paragrafi"]) if x) if r["tipo"] != "tabella" else "\n".join(
            x for x in (tit + [s["t"] for s in rest]) if x)
        r2["caratteri"] = len(r2["testo"])
        r2["ocr2"] = True
        out.append(r2)
        n2 += 1
    with open(CORPUS / "supplemento_ocr2.jsonl", "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("supplemento:", len(out), "ocr2", n2,
          "| chars", sum(r["caratteri"] for r in out),
          "| old", sum(r.get("ocr_1904", {}).get("caratteri", r["caratteri"]) for r in out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
