#!/usr/bin/env python3
"""Ri-OCR dei fogli di testo con Tesseract 5 + modello deu_latf (Fraktur).

Strumenti locali (senza sudo): `.tools/tesseract/root/usr/bin/tesseract`
(estratti dai .deb Ubuntu) e `.tools/td/` (traineddata deu_latf da
tessdata_best + deu + eng + configs/tsv). Render del PDF a 300 dpi (grigio).

Output: data/ocr2/raw/vol{v}.pages.jsonl, un record per foglio:
  {volume, seq, pdf_page, kind, larghezza_pt, altezza_pt,
   lines:[{x0,y0,x1,y1,testo}]}   (coordinate in punti, ordinate per y)
Resume: salta i seq già presenti nel file. Uso: ocr_tess.py --volume 1 [--workers 4]
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

BASE = Path(__file__).resolve().parent
PROBE = Path(os.environ.get("TMPDIR", "/tmp")) / "tesseract_probe"


def tools_dir():
    """Preferisce .tools/ nel progetto, altrimenti la probe in scratch."""
    for d in (BASE / ".tools", PROBE):
        if (d / "root/usr/bin/tesseract").exists() and (d / "td/deu_latf.traineddata").exists():
            return d
    raise SystemExit("tesseract locale non trovato (.tools/ o probe scratch)")


def env_for(td):
    root = td / "root"
    e = dict(os.environ)
    e["LD_LIBRARY_PATH"] = str(root / "usr/lib/x86_64-linux-gnu") + ":" + e.get("LD_LIBRARY_PATH", "")
    e["TESSDATA_PREFIX"] = str(td / "td")
    e["OMP_THREAD_LIMIT"] = "1"
    return e


def ocr_lines(ts, env, img, psm=4, scale=1.0):
    r = subprocess.run([str(ts), str(img), "stdout", "-l", "deu_latf_fast", "--psm", str(psm), "tsv"],
                       capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:200])
    lines = {}
    for raw in r.stdout.splitlines():
        f = raw.split("\t")
        if len(f) < 12 or f[0] != "5":
            continue
        try:
            bn, pn, ln = map(int, f[2:5])
            l, t, w, h = map(int, f[6:10])
        except ValueError:
            continue
        d = lines.setdefault((bn, pn, ln), {"x0": 1e9, "y0": 1e9, "x1": 0, "y1": 0, "t": [], "w": []})
        l, t, w, h = l * scale, t * scale, w * scale, h * scale
        d["x0"] = min(d["x0"], l); d["y0"] = min(d["y0"], t)
        d["x1"] = max(d["x1"], l + w); d["y1"] = max(d["y1"], t + h)
        d["t"].append(f[11])
        d["w"].append([round(l, 1), round(l + w, 1), f[11]])
    out = [{"x0": round(d["x0"], 1), "y0": round(d["y0"], 1), "x1": round(d["x1"], 1),
            "y1": round(d["y1"], 1), "testo": " ".join(d["t"]), "words": d["w"]} for d in lines.values()]
    out.sort(key=lambda z: (z["y0"], z["x0"]))
    return out


def work(args):
    seq, pdf_path, pdf_page, kind, v, tmpdir = args
    import pymupdf
    td = tools_dir()
    ts = td / "root/usr/bin/tesseract"
    env = env_for(td)
    doc = pymupdf.open(pdf_path)
    page = doc[pdf_page]
    W, H = page.rect.width, page.rect.height
    pix = page.get_pixmap(matrix=pymupdf.Matrix(300 / 72, 300 / 72), colorspace=pymupdf.csGRAY)
    img = Path(tmpdir) / ("p%04d.png" % seq)
    pix.save(str(img))
    lines = ocr_lines(ts, env, img, psm=4, scale=72 / 300)
    try:
        img.unlink()
    except OSError:
        pass
    return {"volume": v, "seq": seq, "pdf_page": pdf_page, "kind": kind,
            "larghezza_pt": round(W, 1), "altezza_pt": round(H, 1), "lines": lines}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--volume", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pages", default=None, help="pagine.jsonl (default data/{pilot|vol2})")
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--kinds", default="testo,prosa,supplemento,altro,indice")
    a = ap.parse_args()
    v = a.volume
    pages_path = Path(a.pages or (BASE / ("data/pilot/pagine.jsonl" if v == 1 else "data/vol2/pagine.jsonl")))
    pdf_path = Path(a.pdf or (BASE / ("data/pilot/raw/kunstformenderna01haec.pdf" if v == 1
                                       else "data/vol2/raw/kunstformenderna02haec.pdf")))
    out = Path(a.out or (BASE / ("data/ocr2/raw/vol%d.pages.jsonl" % v)))
    out.parent.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(BASE))
    import parse_entries as P
    done = set()
    if out.exists():
        for l in open(out, encoding="utf-8"):
            try:
                done.add(json.loads(l)["seq"])
            except Exception:
                pass
    kinds = set(a.kinds.split(","))
    todo = []
    for l in open(pages_path, encoding="utf-8"):
        p = json.loads(l)
        if p["seq"] in done or p.get("pdf_page") is None:
            continue
        k = P.classify(p)
        if k in kinds:
            todo.append((p["seq"], str(pdf_path), p["pdf_page"], k, v,
                         str(BASE / "data/ocr2/tmp")))
    Path(BASE / "data/ocr2/tmp").mkdir(parents=True, exist_ok=True)
    print("volume", v, "da fare:", len(todo), flush=True)
    n = 0
    with ProcessPoolExecutor(max_workers=a.workers) as ex, open(out, "a", encoding="utf-8") as f:
        for rec in ex.map(work, todo, chunksize=2):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            if n % 20 == 0:
                print("  fatti", n, flush=True)
    print("volume", v, "fatti ora:", n, "totale file:", sum(1 for _ in open(out, encoding="utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
