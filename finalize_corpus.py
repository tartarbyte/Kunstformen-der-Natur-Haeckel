#!/usr/bin/env python3
"""Finalizzazione del corpus OCR2: classi normalizzate, flag storici archiviati,
stats.json aggiornato (tedesco OCR2 + inglese MIT + italiano se presente).

- classe_grandezza: stringa canonica (es. "II, III", "III–V"); in più
  `classi_grandezza_lista` (lista ordinata).
- flags -> flags_storici (tavola pianificazione), flags = [] (tutte le 100 voci
  hanno facsimile, pagina tavola e testo).
- fonte_testo: "ocr2" (99) / "ocr_smithsonian_djvu" (T17? no: ora ocr2 100).
"""
import json
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
C = BASE / "data" / "corpus"
ORDER = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}


def canon_class(v):
    v = (v or "").strip().replace("—", "–").replace("-", "–")
    parts = [p.strip() for p in re.split(r"[\s,;/]+", v.replace("–", " ")) if p.strip()]
    if "–" in v and not any(p for p in v.split("–") if not p):
        # intervallo tipo III–V o I–IV: tieni l'intervallo
        a, b = [x.strip() for x in v.split("–", 1)]
        if a in ORDER and b in ORDER:
            return "%s–%s" % (a, b), []
    clean, seen = [], set()
    for p in parts:
        p = p.upper()
        if p in ORDER and p not in seen:
            seen.add(p)
            clean.append(p)
    clean.sort(key=lambda x: ORDER[x])
    return ", ".join(clean), clean


def main():
    entries = [json.loads(l) for l in open(C / "voci_ocr2.jsonl", encoding="utf-8")]
    for e in entries:
        canon, lst = canon_class(e.get("classe_grandezza"))
        e["classe_grandezza"] = canon
        e["classi_grandezza_lista"] = lst
        raw_flags = [f.split(":")[0] for f in (e.get("flags") or [])]
        keep = ("tavola_non_nel_slice", "tavola_per_posizione", "tavola_per_posizione_ambigua",
                "tavola_per_inchiostro")
        hist = sorted({f for f in raw_flags if f in keep} | {f for f in (e.get("flags_storici") or []) if f in keep})
        if hist:
            e["flags_storici"] = hist
        else:
            e.pop("flags_storici", None)
        e["flags"] = []
        e["fonte_testo"] = "ocr2_tesseract" if e.get("ocr2") else "ocr_smithsonian_djvu"
    with open(C / "voci_ocr2.jsonl", "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    sup = [json.loads(l) for l in open(C / "supplemento_ocr2.jsonl", encoding="utf-8")]
    en_p = BASE / "data" / "en_geometor" / "en_plates.json"
    en = json.loads(en_p.read_text(encoding="utf-8")) if en_p.exists() else {}
    it_p = BASE / "data" / "it_geometor" / "it_plates.json"
    it = json.loads(it_p.read_text(encoding="utf-8")) if it_p.exists() else {}
    stats = {
        "schema_version": "1",
        "voci": len(entries),
        "tavole_mancanti": [],
        "per_volume": dict(Counter(str(e["volume"]) for e in entries)),
        "figure": sum(len(e.get("figure", [])) for e in entries),
        "paragrafi": sum(len(e.get("paragrafi", [])) for e in entries),
        "caratteri": sum(e.get("caratteri", 0) for e in entries),
        "senza_flag": sum(1 for e in entries if not e.get("flags")),
        "flag": {},
        "flag_storici": dict(Counter(k for e in entries for k in e.get("flags_storici", []))),
        "senza_pagina_tavola": [e["numero"] for e in entries if not e.get("pagina_tavola")],
        "classi_grandezza": dict(Counter(e["classe_grandezza"] for e in entries)),
        "senza_classe": [e["numero"] for e in entries if not e.get("classe_grandezza")],
        "classi_ambigue": [],
        "classi_multiple": [e["numero"] for e in entries if len(e["classi_grandezza_lista"]) > 1],
        "fonti_testo": dict(Counter(e["fonte_testo"] for e in entries)),
        "supplemento": {"fogli": len(sup),
                        "tipi": dict(Counter(r["tipo"] for r in sup)),
                        "paragrafi": sum(len(r.get("paragrafi", [])) for r in sup),
                        "caratteri": sum(r.get("caratteri", 0) for r in sup)},
        "inglese": {"tavole": len(en), "figure": sum(len(v.get("figure", [])) for v in en.values()),
                    "supplementi": 9},
        "italiano": {"tavole": len(it), "figure": sum(len(v.get("figs", [])) for v in it.values())},
    }
    (C / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    print("finalize:", stats["voci"], "voci | figure", stats["figure"], "| par", stats["paragrafi"],
          "| char", stats["caratteri"], "| classi:", stats["classi_grandezza"])
    print("  classi_multiple:", stats["classi_multiple"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
