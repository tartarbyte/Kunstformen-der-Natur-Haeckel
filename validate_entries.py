#!/usr/bin/env python3
"""Pilot validation: voci.jsonl controls (schema, copertura, flag)."""
import json
import sys


def main(pagine="data/pilot/pagine.jsonl", voci="data/pilot/voci.jsonl"):
    pages = {p["seq"]: p for p in (json.loads(l) for l in open(pagine, encoding="utf-8"))}
    es = [json.loads(l) for l in open(voci, encoding="utf-8")]
    need = ("id", "tipo", "volume", "numero", "titolo", "pagine", "paragrafi",
            "figure", "classificazione", "testo_integrale", "caratteri")
    errs = []
    print("voci:", len(es))
    for e in es:
        for k in need:
            if k not in e:
                errs.append((e.get("id"), "campo mancante", k))
        src = sum(pages[s]["caratteri"] for s in e["pagine"] if s in pages)
        cov = e["caratteri"] / src if src else 0.0
        nofig = [f["numero"] for f in e["figure"] if not f["numero"].isdigit()]
        print(" T%-2s %-13s pag %-9s fig %2d par %d class %d char %d/%d (%.0f%%) %s%s" % (
            e["numero"], e["titolo"], e["pagine"], len(e["figure"]),
            len(e["paragrafi"]), len(e["classificazione"]), e["caratteri"], src,
            cov * 100, e["flags"],
            (" figure_non_numeriche:%s" % nofig) if nofig else ""))
    print("errori:", errs if errs else "nessuno")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
