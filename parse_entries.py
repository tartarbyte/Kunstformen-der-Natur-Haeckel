#!/usr/bin/env python3
"""Kunstformen pilot parser: pagine.jsonl -> voci.jsonl (una voce per tavola).

Regole misurate sul pilota (leaf 1-24, vol. 1; vedi PROVENANCE.md):
- pagina "tavola": Picture > 25% area + testa 'Tafel N — Titolo'.
- pagina "testo": testa (<100 pt) con 'Tafel N — Titolo' apre la voce (anche
  OCR 'H£ctfe£ 1. - - Circogonia.'); pagina "prosa" (>=10 righe, senza testa)
  = continuazione della voce aperta.
- zona didascalie: dalla prima riga 'Fig.'/'= N.' della colonna sinistra in giu;
  sopra: sottotitolo (riga 0), blocco classificazione, prosa.
- margine = x0 modale delle righe lunghe; paragrafo nuovo se x0 >= margine+8.
- didascalie in 2 colonne (sx: centro < meta pagina) lette in sequenza
  (sx poi dx, poi pagina seguente): la descrizione continua nella colonna
  successiva finche non inizia una nuova didascalia.
- didascalia: variante OCR di 'Fig. N.' (l/I->1, O->0; lettera es. 3a), oppure
  nella zona didascalie voce di elenco '= 2. Specie (Autore).' / '7. Specie'.
- facoltativa 'Familie der ...' (OCR Jfamilie/JTamtlt) come prima riga dopo
  la didascalia.
- dehyphenation in lettura (fine riga '-'/'=' + minuscola).
"""
import argparse
import collections
import json
import re
import sys

NUMFIX = str.maketrans({"l": "1", "I": "1", "|": "1", "O": "0", "i": "1"})
EXTRA_RE = re.compile(r"^([,;]?\s*(?:[—–-]\s*)?(?:\d{1,2}\s*[a-z]?\s*[,;]?\s*)+)[.):]?\s+(?=\S)")
SPLIT_RE = re.compile(r"\s{3,}(?=\S{1,6}\s*\d{1,2}\s*[.,])|\s[I|]\s(?=\S{1,6}\s*\d{1,2})")
HEAD_RE = re.compile(r"(?<![0-9A-Za-z])([0-9lIO]{1,3})\s*[.,]?[\s\-–—•.*]*([A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-]{2,})")
FIG_RE = re.compile(r"^\W*(\S{1,7}?)\s*[.,]?\s*([0-9lIO]{1,2})\s*([a-z])?\s*[.:]?\s*(.*)$")
ALT_RE = re.compile(r"^[^\w\s]{0,2}\s*([0-9lIO]{1,2})\s*([a-z])?\s*[.:]\s+(.*)$")
FAM_RE = re.compile(r"^(?:[JF][A-Za-zÄÖÜäöüß/\.\-]{1,25})\s+(?:ber|bzx|der|btn)\b", re.I)
HYPH = ("-", "=", "—", "–", "\u00ad")


def fixnum(s):
    return s.translate(NUMFIX)


MARK_ALPHA = {"fig", "ig", "tg", "jig", "tfig", "ftg", "gig", "fyig", "grig",
              "fsg", "gt", "fg", "jgt", "tig"}


def is_mark(tok):
    a = re.sub(r"[^a-z]", "", tok.lower())
    if not (len(a) >= 2 and a.endswith("g") and len(a) <= 4
            and set(a) <= set("figtjyrsa")):
        return False
    return a in MARK_ALPHA or re.search(r"[^A-Za-z]", tok) is not None


def page_header(p):
    hs = [r for r in p["righe"] if r["y0"] < 100 and r["testo"].strip()]
    hs.sort(key=lambda r: (round((r["y0"] + r["y1"]) / 2 / 6), r["x0"]))
    return " ".join(r["testo"].strip() for r in hs)


def head_match(p):
    m = HEAD_RE.search(page_header(p))
    if not m:
        return None
    return int(fixnum(m.group(1))), m.group(2).strip(".-")


def cap_match(t, zone=False):
    t = t.strip()
    if t.startswith("("):
        return None
    first = t.split()[0] if t.split() else ""
    m = FIG_RE.match(t)
    if m and is_mark(first):
        n = fixnum(m.group(2))
        sub = m.group(3)
        rest = m.group(4).strip()
        if n.isdigit() and 1 <= int(n) <= 40:
            if sub == "i":
                n, sub = n + "1", None
            if sub == "u":
                sub = None
            extras = []
            dashed = bool(rest[:1] in ("—", "–", "-"))
            em = EXTRA_RE.match(rest)
            if em:
                extras = [int(x) for x in re.findall(r"\d{1,2}", em.group(1))]
                rest = rest[em.end():].strip()
                if dashed and extras and extras[0] > int(n):
                    extras = list(range(int(n) + 1, extras[0] + 1))
            if rest[:1] in (")", ",", ";", ":", "."):
                return None
            if rest and rest[0].islower() and rest[0] != "l":
                return None
            return n + (sub or ""), rest, extras
    if zone:
        m = ALT_RE.match(t)
        if m:
            n = fixnum(m.group(1))
            rest = m.group(3).strip()
            if n.isdigit() and 1 <= int(n) <= 40 and re.match(r"[A-ZÄÖÜ][a-zäöüß]{2,}", rest):
                return n + (m.group(2) or ""), rest, []
    return None


def classify(p):
    lines, pics = p["righe"], p["immagini"]
    W, H = p["width"], p["height"]
    if not lines and not pics:
        return "bianco"
    hdr = head_match(p)
    area = sum((i["x1"] - i["x0"]) * (i["y1"] - i["y0"]) for i in pics) / (W * H) if pics else 0.0
    if area > 0.25 or (hdr and pics and len(lines) < 25):
        return "tavola" if hdr else "figura"
    if not lines:
        return "bianco"
    if "Digitized by the Internet Archive" in p["testo"]:
        return "ia"
    if p.get("pagina") is not None:
        return "supplemento"
    if hdr and len(lines) >= 8:
        return "testo"
    if any(k in p["testo"] for k in ("Jnljalte", "Inhalts", "ncfjm")):
        return "indice"
    if len(lines) >= 10:
        return "prosa"
    return "altro"


def dehyphen(rows):
    out = []
    for t in rows:
        if out and out[-1].endswith(HYPH) and t[:1].islower():
            out[-1] = out[-1].rstrip("".join(HYPH)) + t
        else:
            out.append(t)
    return out


def body_rows(p):
    return [r for r in p["righe"] if r["y0"] >= 100 and r["testo"].strip()]


def caption_top(rows, W):
    mid = W / 2.0
    ys = [r["y0"] for r in rows if (r["x0"] + r["x1"]) / 2.0 < mid and cap_match(r["testo"])]
    return min(ys) if ys else None


def parse_top(entry, top, W, first):
    """Sottotitolo + classificazione (prima pagina) o prosa (continuazione)."""
    if not top:
        return
    top = sorted(top, key=lambda r: (round((r["y0"] + r["y1"]) / 2 / 6), r["x0"]))
    longs = [r for r in top if len(r["testo"]) > 25]
    margin = round(collections.Counter(round(r["x0"]) for r in longs).most_common(1)[0][0]) \
        if longs else round(min(r["x0"] for r in top))
    rows = top
    if first:
        entry["sottotitolo"] = rows[0]["testo"].strip()
        rows = rows[1:]
        k = 0
        while k < len(rows):
            r = rows[k]
            if k > 0 and r["x0"] > margin + 8 and rows[k - 1]["testo"].rstrip().endswith((".", ")")):
                break
            entry["classificazione"].append(r["testo"].strip())
            k += 1
        rows = rows[k:]
    # paragrafi: righe a piena larghezza; un rientro apre un paragrafo nuovo
    for r in rows:
        t = r["testo"].strip()
        if r["x1"] - r["x0"] < 0.35 * W and entry["paragrafi"]:
            entry["paragrafi"][-1].append(t)
        elif r["x0"] > margin + 8 or not entry["paragrafi"]:
            entry["paragrafi"].append([t])
        else:
            entry["paragrafi"][-1].append(t)


def parse_captions(entry, rows, W):
    mid = W / 2.0
    left = [r for r in rows if (r["x0"] + r["x1"]) / 2.0 < mid]
    right = [r for r in rows if (r["x0"] + r["x1"]) / 2.0 >= mid]
    cur = entry.pop("_fig", None)
    for col, colrows in (("sx", left), ("dx", right)):
        for r in sorted(colrows, key=lambda r: r["y0"]):
            t = r["testo"].strip()
            segs = [s.strip() for s in SPLIT_RE.split(t) if s.strip()] if SPLIT_RE.search(t) else [t]
            for seg in segs:
                hit = cap_match(seg, zone=True)
                if hit:
                    cur = {"numero": hit[0], "etichetta": hit[1], "riga_cruda": seg,
                           "numeri_extra": hit[2], "famiglia": None, "descrizione": [],
                           "colonna": col, "y0": round(r["y0"], 1)}
                    entry["figure"].append(cur)
                    continue
                if cur is None:
                    continue
                if cur["famiglia"] is None and not cur["descrizione"] and FAM_RE.match(seg):
                    cur["famiglia"] = seg
                else:
                    cur["descrizione"].append(seg)
    if cur is not None:
        entry["_fig"] = cur


def parse_page(entry, p, first):
    rows = body_rows(p)
    if not rows:
        return
    W = p["width"]
    ycap = caption_top(rows, W)
    if ycap is None:
        top = list(rows)
    else:
        top = [r for r in rows if r["y0"] < ycap - 3]
    if first:
        top = [r for r in top if not (r["x0"] > 0.72 * W and (r["x1"] - r["x0"]) < 80)]
    else:
        top = [r for r in top if r["x1"] > 0.58 * W and r["x0"] < 0.45 * W]
    if top:
        parse_top(entry, top, W, first)
    tids = {id(r) for r in top}
    caps = [r for r in rows if id(r) not in tids]
    parse_captions(entry, caps, W)


def new_entry(numero, titolo, line, p, volume=1):
    return {
        "id": None, "tipo": "tavola", "volume": volume, "numero": numero,
        "titolo": titolo, "titolo_testo": titolo,
        "riga_testa": line["testo"].strip(),
        "sottotitolo": None, "classificazione": [], "paragrafi": [],
        "figure": [], "pagine": [p["seq"]], "pdf_pages": [p["pdf_page"]],
        "pagina_tavola": None, "flags": [],
    }


def finish(e):
    e.pop("_fig", None)
    e["paragrafi"] = [" ".join(dehyphen(x)) for x in e["paragrafi"]]
    for f in e["figure"]:
        f["descrizione"] = " ".join(dehyphen(f["descrizione"]))
        f.pop("colonna", None)
    e["pagine"] = sorted(set(e["pagine"]))
    e["pdf_pages"] = sorted({x for x in e["pdf_pages"] if x is not None})
    parts = [e["riga_testa"]]
    if e["sottotitolo"]:
        parts.append(e["sottotitolo"])
    parts += e["classificazione"]
    parts += e["paragrafi"]
    for f in e["figure"]:
        parts.append(f["riga_cruda"])
        if f["famiglia"]:
            parts.append(f["famiglia"])
        if f["descrizione"]:
            parts.append(f["descrizione"])
    e["testo_integrale"] = "\n".join(p for p in parts if p)
    e["caratteri"] = len(e["testo_integrale"])
    nums = []
    for f in e["figure"]:
        n = f["numero"]
        if n.isdigit():
            nums.append(int(n))
        nums += [int(x) for x in f.get("numeri_extra", [])]
    if nums:
        miss = [k for k in range(1, max(nums) + 1) if k not in nums]
        if miss:
            e["flags"].append("figure_mancanti:%s" % miss)
        dup = sorted({k for k in nums if nums.count(k) > 1})
        if dup:
            e["flags"].append("figure_doppie:%s" % dup)
    if not e["pagina_tavola"]:
        e["flags"].append("tavola_non_nel_slice")
    return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pagine", nargs="?", default="data/pilot/pagine.jsonl")
    ap.add_argument("--out", default="data/pilot/voci.jsonl")
    ap.add_argument("--volume", type=int, default=1)
    args = ap.parse_args()
    pages = sorted((json.loads(l) for l in open(args.pagine, encoding="utf-8")),
                   key=lambda p: p["seq"])
    kinds = collections.Counter()
    entries, cur, supp = [], None, []
    for p in pages:
        k = classify(p)
        kinds[k] += 1
        if k == "testo":
            h = head_match(p)
            cur = new_entry(h[0], h[1], {"testo": page_header(p)}, p, args.volume)
            parse_page(cur, p, True)
            entries.append(cur)
        elif k == "prosa" and cur is not None:
            cur["pagine"].append(p["seq"])
            cur["pdf_pages"].append(p["pdf_page"])
            parse_page(cur, p, False)
        elif k == "supplemento":
            supp.append(p["seq"])
            cur = None
        elif k in ("indice", "ia"):
            cur = None
        elif k == "tavola":
            h = head_match(p)
            big = max(p["immagini"], key=lambda i: (i["x1"] - i["x0"]) * (i["y1"] - i["y0"]))
            if cur is not None and h and h[0] == cur["numero"]:
                pl = {"seq": p["seq"], "pdf_page": p["pdf_page"],
                      "bbox": big, "larghezza": p["width"], "altezza": p["height"]}
                if "zur tafel" in page_header(p).lower():
                    cur.setdefault("tavola_zur", []).append(pl)
                else:
                    cur["titolo_tavola"] = h[1]
                    cur["pagina_tavola"] = pl
                cur["pdf_pages"].append(p["pdf_page"])
    for i, e in enumerate(entries, 1):
        e["id"] = i
        finish(e)
    with open(args.out, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print("pagine:", dict(kinds), "voci:", len(entries), "supplemento:", len(supp), "->", args.out)
    for e in entries:
        print(" Tafel %s %s | pag %s | tav %s | par %d | fig %d | class %d | char %d | %s" % (
            e["numero"], e["titolo"], e["pagine"], (e["pagina_tavola"] or {}).get("seq"),
            len(e["paragrafi"]), len(e["figure"]), len(e["classificazione"]),
            e["caratteri"], e["flags"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
