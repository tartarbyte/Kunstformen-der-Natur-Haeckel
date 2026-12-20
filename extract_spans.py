#!/usr/bin/env python3
"""Kunstformen pilot extractor: ABBYY XML -> JSONL lines (pagine.jsonl).

Pilot slice: leaves 1-24 of kunstformenderna01haec (vol. 1).
Each record = one leaf (seq = ABBYY/scandata leaf, 1-based):
  volume, seq, pagina (None; solo Supplemento), pdf_page (0-based, None se il
  foglio non e nel Text PDF), abbyy_page, width/height (pt),
  righe: [{testo, bold, italic, bold_ratio, x0, y0, x1, y1, baseline, size,
          font, conf, suspicious, blocco, span[{testo,font,size,bold,italic,x0}]}],
  immagini: [{x0,y0,x1,y1}], blocchi: {tipo: n}, testo, caratteri.
Coords from ABBYY px to PDF points (72/resolution). testo never normalised.
"""
import argparse
import collections
import gzip
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parent
NS = "{http://www.abbyy.com/FineReader_xml/FineReader6-schema-v1.xml}"


def load_offsets(volumes_path, volume=1):
    cfg = json.loads(Path(volumes_path).read_text(encoding="utf-8"))
    v = next((x for x in cfg["volumi"] if x.get("volume") == volume), None)
    return (v or {}).get("offset", [])


def printed_page(leaf, offsets):
    for seg in offsets:
        if seg["leaf_da"] <= leaf <= seg["leaf_a"]:
            return leaf - seg["offset"]
    return None


def parse_line(line, k):
    runs, text_parts = [], []
    bold_chars = italic_chars = nchars = suspicious = 0
    sizes, fonts, confs = collections.Counter(), collections.Counter(), []
    fmts = line.findall(NS + "formatting") or [line]
    for fmt in fmts:
        try:
            fs = float((fmt.get("fs") or "0").rstrip("."))
        except ValueError:
            fs = 0.0
        ff = fmt.get("ff") or ""
        b = fmt.get("bold") == "true"
        it = fmt.get("italic") == "true"
        chars = fmt.findall(NS + "charParams")
        t = "".join((c.text or "") for c in chars)
        if not t:
            continue
        for c in chars:
            if c.get("suspicious") == "true":
                suspicious += 1
            cc = c.get("charConfidence")
            if cc is not None:
                try:
                    confs.append(int(cc))
                except ValueError:
                    pass
        n = len(t)
        nchars += n
        if b:
            bold_chars += n
        if it:
            italic_chars += n
        sizes[round(fs, 1)] += n
        if ff:
            fonts[ff] += n
        text_parts.append(t)
        runs.append({
            "testo": t, "font": ff, "size": round(fs, 1), "bold": b, "italic": it,
            "x0": round(float(chars[0].get("l") or fmt.get("l") or 0) * k, 2),
        })
    text = "".join(text_parts).strip()
    if not text:
        return None
    return {
        "testo": text,
        "bold": bool(nchars and bold_chars >= 0.5 * nchars),
        "italic": bool(nchars and italic_chars >= 0.5 * nchars),
        "bold_ratio": round(bold_chars / nchars, 3) if nchars else 0.0,
        "x0": round(float(line.get("l") or 0) * k, 2),
        "y0": round(float(line.get("t") or 0) * k, 2),
        "x1": round(float(line.get("r") or 0) * k, 2),
        "y1": round(float(line.get("b") or 0) * k, 2),
        "baseline": round(float(line.get("baseline") or 0) * k, 2),
        "size": sizes.most_common(1)[0][0] if sizes else 0.0,
        "font": fonts.most_common(1)[0][0] if fonts else "",
        "conf": round(sum(confs) / len(confs), 1) if confs else None,
        "suspicious": suspicious,
        "span": runs,
    }


def page_record(el, leaf, pagina, pdf_page, abbyy_page, fname, volume=1):
    k = 72.0 / float(el.get("resolution") or 350)
    W = round(float(el.get("width") or 0) * k, 2)
    H = round(float(el.get("height") or 0) * k, 2)
    lines, immagini = [], []
    blocchi = collections.Counter()
    for block in el.findall(NS + "block"):
        bt = block.get("blockType") or "?"
        blocchi[bt] += 1
        if bt == "Picture":
            immagini.append({
                "x0": round(float(block.get("l") or 0) * k, 2),
                "y0": round(float(block.get("t") or 0) * k, 2),
                "x1": round(float(block.get("r") or 0) * k, 2),
                "y1": round(float(block.get("b") or 0) * k, 2),
            })
            continue
        for ln in block.iter(NS + "line"):
            rec = parse_line(ln, k)
            if rec:
                rec["blocco"] = bt
                lines.append(rec)
    lines.sort(key=lambda r: (round((r["y0"] + r["y1"]) / 2, 1), r["x0"]))
    testo = "\n".join(r["testo"] for r in lines)
    return {
        "volume": volume, "seq": leaf, "pagina": pagina, "pdf_page": pdf_page,
        "abbyy_page": abbyy_page, "file": fname, "width": W, "height": H,
        "righe": lines, "immagini": immagini, "blocchi": dict(blocchi),
        "testo": testo, "caratteri": len(testo),
    }


def pdf_texts(pdf_path):
    if not pdf_path or not os.path.exists(pdf_path):
        return []
    import pymupdf
    doc = pymupdf.open(pdf_path)
    return [p.get_text().lower() for p in doc]


def _toks(s):
    return set(re.findall(r"\w+", s.lower()))


def align_pdf(page, texts, cursor):
    """Trova la pagina PDF (0-based) con lo stesso testo (confronto per
    insieme di parole: ordine e spazi del text layer PDF differiscono da
    ABBYY). Cursore scorrevole; fogli senza parole (bianchi) restano None."""
    toks = _toks(page["testo"])
    if len(toks) < 3:
        return None, cursor
    best = None
    for lo, hi in ((max(0, cursor - 2), min(len(texts), cursor + 12)), (0, len(texts))):
        for j in range(lo, hi):
            tt = _toks(texts[j])
            if not tt:
                continue
            ov = len(toks & tt) / len(toks)
            if ov >= 0.75 and (best is None or ov > best[1]):
                best = (j, ov)
        if best:
            break
    if best:
        return best[0], max(cursor, best[0])
    return None, cursor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--abbyy", default="data/pilot/raw/kunstformenderna01haec_abbyy.gz")
    ap.add_argument("--pdf", default="data/pilot/raw/kunstformenderna01haec.pdf")
    ap.add_argument("--volumes", default="volumes.json")
    ap.add_argument("--volume", type=int, default=1)
    ap.add_argument("--start-leaf", type=int, default=1)
    ap.add_argument("--end-leaf", type=int, default=24)
    ap.add_argument("--out", default="data/pilot/pagine.jsonl")
    args = ap.parse_args()

    offsets = load_offsets(args.volumes, args.volume)
    texts = pdf_texts(args.pdf)
    cursor = 0
    n_page = out_n = mapped = 0
    with open(args.out, "w", encoding="utf-8") as fout, gzip.open(args.abbyy, "rb") as gz:
        for ev, el in ET.iterparse(gz, events=("end",)):
            if el.tag != NS + "page":
                continue
            n_page += 1
            leaf = n_page  # ABBYY page 1-based = leaf 1-based (verificato nel pilota)
            if args.start_leaf <= leaf <= args.end_leaf:
                rec = page_record(el, leaf, printed_page(leaf, offsets), None,
                                  n_page, os.path.basename(args.abbyy), args.volume)
                if texts:
                    j, cursor = align_pdf(rec, texts, cursor)
                    rec["pdf_page"] = j
                    mapped += 1 if j is not None else 0
                fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                out_n += 1
                print("leaf %d pdf %s lines %d pics %d chars %d" % (
                    leaf, rec["pdf_page"], len(rec["righe"]), len(rec["immagini"]),
                    rec["caratteri"]), flush=True)
            el.clear()
            if leaf >= args.end_leaf:
                break
    print("pages seen %d, written %d (pdf mapped %d/%d) -> %s" % (
        n_page, out_n, mapped, out_n, args.out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
