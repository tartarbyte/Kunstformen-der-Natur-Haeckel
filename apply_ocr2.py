#!/usr/bin/env python3
"""Applica il nuovo OCR (Tesseract deu_latf_fast, data/ocr2/raw/*.pages.jsonl)
alle voci del corpus: riga di testa, sottotitolo, classificazione, paragrafi,
didascalie delle figure, testo_integrale; il vecchio OCR resta in `ocr_1904`.

Para-righe: ogni riga TSV ha words [x0,x1,testo]. I fusi a due colonne (zone
didascalie) hanno parole separate da un grande spazio o da un token '|':
si spezzano in segmenti L/R (colonna sinistra/destra) con gap > 14 pt
(o gap massimo vicino alla mezzeria se la riga attraversa il centro).
Pagina a 2 colonne se >= 2 segmenti R: ordine = F (full) + L + R, altrimenti
solo ordine di y. Dehyphenation e normalizzazione: ſ→s, legature NFKC,
' -- '→' — ', spazi doppi.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
HYPH = ("-", "=", "—", "–", "\u00ad", "¬")
CAP_RE = re.compile(r"^Fig\.\s*(\d+)\s*(?:[—–-]\s*(\d+)|u\.\s*(\d+))?\s*[.,]?\s*(.+)$")
HEAD_RE = re.compile(r"^Tafel\s+(\d+)\b[\s.—–-]*")
ZUR_RE = re.compile(r"^Zur\s+Tafel\s+(\d+)\b")


def norm(s):
    s = s.replace("ſ", "s")
    s = s.replace("¬", "-")
    s = unicodedata.normalize("NFKC", s)
    s = s.replace(" -- ", " — ").replace("--", "—")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def fix_endash(s):
    s = s.replace(" - ", " — ") if " - " in s and False else s
    return s


def segments(page):
    W = page["larghezza_pt"]
    mid = W / 2.0
    out = []
    for li, l in enumerate(page["lines"]):
        raw_ws = l.get("words", [])
        has_bar = any(w[2].strip() == "|" for w in raw_ws)
        ws = [w for w in raw_ws if w[2].strip() and w[2].strip() != "|"]
        if not ws:
            t = (l.get("testo") or "").strip()
            if t and t != "|":
                ws = [[l["x0"], l["x1"], t]]
            else:
                continue
        span = max(w[1] for w in ws) - min(w[0] for w in ws)
        parts = [[ws[0]]]
        for a, b in zip(ws, ws[1:]):
            gap = b[0] - a[1]
            cut = False
            if has_bar and gap > 8:
                cut = True
            elif gap > 9 and span > 0.42 * W:
                c = (a[1] + b[0]) / 2.0
                if mid - 70 < c < mid + 45:
                    cut = True
            if cut:
                parts.append([b])
            else:
                parts[-1].append(b)
        for p in parts:
            x0 = min(w[0] for w in p); x1 = max(w[1] for w in p)
            k = "L" if x1 <= mid + 12 else ("R" if x0 >= mid - 12 else "F")
            out.append({"x0": x0, "x1": x1, "y0": l["y0"], "y1": l["y1"], "k": k,
                        "lid": li, "t": " ".join(str(w[2]) for w in p)})
    return out


def merge_lid(seq):
    """Unisce segmenti consecutivi della stessa riga TSV (split per spazi)."""
    res = []
    for s in seq:
        if res and res[-1].get("lid") == s.get("lid") and abs(res[-1]["y0"] - s["y0"]) < 3:
            res[-1]["t"] = (res[-1]["t"] + " " + s["t"]).strip()
            res[-1]["x1"] = max(res[-1]["x1"], s["x1"])
            res[-1]["x0"] = min(res[-1]["x0"], s["x0"])
        else:
            res.append(dict(s))
    return res


def ordered(page):
    segs = segments(page)
    nR = sum(1 for s in segs if s["k"] == "R")
    if nR >= 2:
        F = sorted([s for s in segs if s["k"] == "F"], key=lambda s: (s["y0"], s["x0"]))
        L = sorted([s for s in segs if s["k"] == "L"], key=lambda s: (s["y0"], s["x0"]))
        R = sorted([s for s in segs if s["k"] == "R"], key=lambda s: (s["y0"], s["x0"]))
        return merge_lid(F) + merge_lid(L) + merge_lid(R)
    return merge_lid(sorted(segs, key=lambda s: (round(s["y0"] / 5), s["x0"])))


def clean_lines(oL):
    out = []
    for s in oL:
        t = norm(s["t"])
        if not t or not re.search(r"\w", t):
            continue
        if len(t) <= 2 and not t.isalpha():
            continue
        out.append({"t": t, "x0": s["x0"], "y0": s["y0"], "k": s["k"]})
    return out


def join_par(lines):
    res = []
    for t in lines:
        t = t.strip()
        if not t:
            continue
        if res and res[-1].endswith(HYPH) and t[:1].islower():
            res[-1] = res[-1].rstrip("".join(HYPH)) + t
        else:
            res.append(t)
    return " ".join(res)


def parse_entry_pages(pages, old):
    """pages: lista di record pagina OCR2 (in ordine di seq) della voce."""
    seq_lines = []  # (page_idx, line)
    for pi, pg in enumerate(pages):
        for s in ordered(pg):
            seq_lines.append((pi, s))
    # header sulla prima pagina
    hdr = None
    head_idx = None
    for i, (pi, s) in enumerate(seq_lines[:8]):
        m = HEAD_RE.match(norm(s["t"]))
        if m:
            hdr = norm(s["t"]); head_idx = i
            break
    if hdr is None:
        for i, (pi, s) in enumerate(seq_lines[:12]):
            m = ZUR_RE.match(norm(s["t"]))
            if m:
                return {"zur": int(m.group(1)), "text": " ".join(norm(x[1]["t"]) for x in seq_lines[i + 1:])}
        hdr = old.get("riga_testa") or ""
        rest = seq_lines
    else:
        rest = seq_lines[head_idx + 1:]
    lines = [norm(s["t"]) for pi, s in rest]
    lines = [t for t in lines if t]
    # trova inizio zona didascalie
    fig_start = None
    for i, t in enumerate(lines):
        if CAP_RE.match(t) and not t.startswith("Fig.") is False:
            if re.match(r"^Fig\.\s*\d{1,2}\b", t):
                # evita falsi positivi tipo "Fig. 3 zeigt..." senza anno? accetta comunque
                fig_start = i
                break
    if fig_start is None:
        prose_lines, cap_lines = lines, []
    else:
        prose_lines, cap_lines = lines[:fig_start], lines[fig_start:]
    # sottotitolo + classificazione dalla parte prosa
    subtitle = old.get("sottotitolo") or ""
    cls = old.get("classificazione") or []
    k0 = 0
    if prose_lines and len(prose_lines[0]) < 90 and not prose_lines[0].endswith((".", ";")) or (
            prose_lines and prose_lines[0].count(".") <= 3 and len(prose_lines[0].split()) <= 8):
        subtitle = prose_lines[0]
        k0 = 1
    # classificazione: righe che finiscono con ). o ) o ; o , oppure contengono '; —'
    if prose_lines and k0 == 0 and prose_lines[0].startswith(("Die ", "Der ", "Das ", "Dieſe")):
        cls_new = cls
        body = prose_lines
    else:
        cls_new = []
        i = k0
        seen = False
        while i < len(prose_lines) and not seen:
            t = prose_lines[i]
            cls_new.append(t)
            i += 1
            if t.endswith(").") or t.endswith(")") or t.endswith(");"):
                seen = True
        body = prose_lines[i:]
        if not seen:
            cls_new = cls
            body = prose_lines[k0:]
    if not cls_new:
        cls_new = cls
    # paragrafi: raggruppa per indentazione (x0 > min+10) o gap verticale
    paragraphs = []
    if body:
        cur = [body[0]]
        for t in body[1:]:
            if t[:1].isupper() and cur and cur[-1].endswith((".", "!", "?", ":", ".”", "(...)")) and re.match(
                    r"^(Die|Der|Das|Dieſe|Diese|Dieſelben|Bei|In|Von|Aus|Für|Sie|Es|Durch|Während|Zwischen|Wie|Nach|Unter|Über|An|Auf|Im|Zum|Zur|Ganz|Man|Nur|Aber|Doch|So|Je|Wir|Ich)\b", t) is None:
                cur.append(t)
            else:
                cur.append(t)
            # nuova paragrafo quando precedente finisce con . o ): e la riga comincia con maiuscola e non è continuazione... (euristica debole)
            if len(cur) > 0 and cur[-1].endswith((".", "!", "?", ":")) and len(" ".join(cur)) > 250 and not cur[-1].endswith((",", "-", "=", "—", ";")):
                paragraphs.append(join_par(cur))
                cur = []
        if cur:
            paragraphs.append(join_par(cur))
    # didascalie
    figs = []
    cur = None
    need_eti = False
    for t in cap_lines:
        m = re.match(r"^Fig\.\s*(\d+)\s*(?:[—–-]\s*(\d+)|u\.\s*(\d+))?\s*[.,]?\s*(.*)$", t)
        if m and not re.match(r"^Fig\.\s*\d+[a-z]\b", t) and (m.group(4).strip() or t.rstrip().endswith((".", ",", "—", "-", ")")) or re.match(r"^Fig\.\s*\d+\s*[—–-]\s*\d+", t)):
            if cur:
                figs.append(cur)
            n0 = int(m.group(1))
            extra = []
            end = m.group(2) or m.group(3)
            if end:
                extra = list(range(n0 + 1, int(end) + 1))
            cur = {"numero": str(n0), "numeri_extra": extra, "etichetta": m.group(4).strip(),
                   "riga_cruda": t, "famiglia": None, "descrizione": []}
            need_eti = not cur["etichetta"]
            continue
        if cur is None:
            continue
        if need_eti and re.match(r"^[A-ZÄÖÜ]", t) and len(t) < 60:
            cur["etichetta"] = t
            need_eti = False
            continue
        if cur["famiglia"] is None and re.match(r"^Familie\b", t):
            cur["famiglia"] = t
        else:
            cur["descrizione"].append(t)
    if cur:
        figs.append(cur)
    for f in figs:
        f["descrizione"] = join_par(f["descrizione"])
    return {"riga_testa": hdr, "sottotitolo": subtitle, "classificazione": cls_new,
            "paragrafi": paragraphs, "figure": figs}


def norm_record(e, ocr_pages):
    old = e
    new = parse_entry_pages(ocr_pages, old)
    if "zur" in new:
        return {"ocr2_zur": new, "changed": False}
    e2 = json.loads(json.dumps(e))
    e2["ocr_1904"] = {k: e.get(k) for k in ("riga_testa", "sottotitolo", "classificazione",
                                             "paragrafi", "figure", "testo_integrale", "caratteri")}
    e2.update(new)
    parts = [new["riga_testa"], new["sottotitolo"]] + list(new["classificazione"]) + list(new["paragrafi"])
    for f in new["figure"]:
        parts.append(f["riga_cruda"])
        if f["famiglia"]:
            parts.append(f["famiglia"])
        if f["descrizione"]:
            parts.append(f["descrizione"])
    testo = "\n".join(x for x in parts if x)
    e2["testo_integrale"] = testo
    e2["caratteri"] = len(testo)
    e2["ocr2"] = True
    return e2


def load_ocr2():
    by = {}
    for f in sorted((BASE / "data/ocr2/raw").glob("*.pages.jsonl")):
        for l in open(f, encoding="utf-8"):
            r = json.loads(l)
            by[(r["volume"], r["seq"])] = r
    return by


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(BASE / "data/corpus/voci.jsonl"))
    ap.add_argument("--out", default=str(BASE / "data/corpus/voci_ocr2.jsonl"))
    a = ap.parse_args()
    ocr = load_ocr2()
    entries = [json.loads(l) for l in open(a.corpus, encoding="utf-8")]
    out = []
    nz = 0
    for e in entries:
        pages = []
        if e["numero"] == 17 and not e.get("pagine"):
            pages = [ocr.get((1, 900)), ocr.get((1, 901))]
            pages = [p for p in pages if p]
        for seq in e.get("pagine", []):
            r = ocr.get((e["volume"], seq))
            if r:
                pages.append(r)
        if not pages:
            out.append(e)
            nz += 1
            print("  senza OCR2:", e["numero"], "seq", e.get("pagine"))
            continue
        e2 = norm_record(e, pages)
        if e2.get("changed") is False:
            e3 = json.loads(json.dumps(e))
            e3["ocr2_zur"] = e2["ocr2_zur"]
            out.append(e3)
        else:
            out.append(e2)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    ch = [e for e in out if e.get("ocr2")]
    print("voci", len(out), "ocr2", len(ch), "senza", nz,
          "| figure", sum(len(e.get("figure", [])) for e in ch),
          "| par", sum(len(e.get("paragrafi", [])) for e in ch),
          "| char", sum(e.get("caratteri", 0) for e in ch))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
