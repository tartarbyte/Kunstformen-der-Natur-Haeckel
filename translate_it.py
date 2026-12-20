#!/usr/bin/env python3
"""Traduzione italiana automatica (Gemini flash-lite via GOOGLE_API_KEY in
~/.hermes/.env; fallback deepseek-chat) dei testi inglesi MIT (geometor/haeckel).

Modalità:
  plates      traduce data/en_geometor/en_plates.json -> data/it_geometor/plates/NNN.json
  supplement  traduce data/en_geometor/en/*.rst (preface + 8 sezioni) ->
              data/it_geometor/supplement_*.json (rst tradotto + html/testo come en_extra)
  assemble    unisce i risultati -> data/it_geometor/it_plates.json, it_extra.json

Le strutture sono preservate: per le tavole si traducono solo le stringhe di
un oggetto JSON (cls/paras/figs) con controllo dei conteggi; per il Supplemento
si tokenizza l'RST (righe strutturali invariate, blocchi di testo come stringhe
tradotte) e si verifica che il numero di h2/h3/table/tr/li coincida con l'EN.
Resume: i file già presenti e validi vengono saltati. Uso:
  translate_it.py --mode plates|supplement|assemble [--workers 4] [--limit N]
"""
import argparse
import concurrent.futures as cf
import html as H
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
EN = BASE / "data" / "en_geometor"
IT = BASE / "data" / "it_geometor"
sys.path.insert(0, str(BASE))
import parse_en as PE  # noqa: E402

MODEL = "gemini-flash-lite-latest"


def env_keys():
    e = {}
    for line in open(os.path.expanduser("~/.hermes/.env"), encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            e[k.strip()] = v.strip().strip('"').strip("'")
    return e


KEYS = env_keys()


def strip_tags(s):
    return H.unescape(re.sub(r"<[^>]+>", "", s))


SYS_OBJ = ("Sei un traduttore professionista da inglese a italiano. Traduci in italiano i valori "
           "stringa dell'oggetto JSON che ricevi (testo di storia naturale di Ernst Haeckel, "
           "Kunstformen der Natur). Mantieni invariati: numeri di figura (Fig. 1, Fig. 2a), nomi "
           "latini di specie, autori tra parentesi, numeri e unita di misura, sigle. Riproduci "
           "esattamente la stessa struttura JSON (stesse chiavi, stessi conteggi di elementi); "
           "rispondi SOLO con JSON valido, senza markdown, senza spiegazioni. Stile: prosa "
           "scientifica chiara, fedele, scorrevole.")

SYS_ARR = ("Sei un traduttore professionista da inglese a italiano. Ricevi un array JSON di "
           "stringhe (testo di storia naturale di Ernst Haeckel). Traduci ogni elemento in "
           "italiano mantenendo numeri di figura (Fig. 1), nomi latini di specie, autori, numeri "
           "e sigle. Restituisci SOLO un array JSON di stringhe della stessa lunghezza e nello "
           "stesso ordine, senza markdown.")


def _gemini(system, user, temp=0.15):
    key = KEYS.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GOOGLE_API_KEY mancante")
    body = {"system_instruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": user}]}],
            "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key}",
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.loads(r.read())
    return d["candidates"][0]["content"]["parts"][0]["text"]


def _deepseek(system, user, temp=0.15):
    key = KEYS.get("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("DEEPSEEK_API_KEY mancante")
    body = {"model": "deepseek-chat", "messages": [{"role": "system", "content": system},
                                                   {"role": "user", "content": user}],
            "temperature": temp, "max_tokens": 8000, "response_format": {"type": "json_object"}}
    req = urllib.request.Request("https://api.deepseek.com/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.loads(r.read())
    return d["choices"][0]["message"]["content"]


def ask_json(system, user, validator, tries=6):
    """Chiama Gemini (poi DeepSeek) finche' la risposta supera validator."""
    last = None
    for i in range(tries):
        fn = _gemini if (i % 3) < 2 else _deepseek
        try:
            txt = fn(system, user)
            obj = json.loads(txt)
            if validator(obj):
                return obj
            last = "validazione fallita"
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {str(e)[:120]}"
        time.sleep(2 + 2 * i)
    raise RuntimeError(f"ask_json fallito: {last}")


# ---------------- tavole ----------------



def translate_plate(n, payload):
    def valid(o):
        return (isinstance(o, dict) and set(o.keys()) == {"cls", "paras", "figs"}
                and isinstance(o["cls"], str) and isinstance(o["paras"], list)
                and isinstance(o["figs"], list)
                and len(o["paras"]) == len(payload["paras"])
                and len(o["figs"]) == len(payload["figs"])
                and all(isinstance(x, str) for x in o["paras"])
                and all(isinstance(f, list) and len(f) == 2 and all(isinstance(y, str) for y in f)
                        for f in o["figs"]))
    out = ask_json(SYS_OBJ, json.dumps(payload, ensure_ascii=False), valid)
    out["numero"] = n
    dst = IT / "plates" / ("%03d.json" % n)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    tmp.replace(dst)
    return n


def mode_plates(workers, limit):
    ep = json.loads((EN / "en_plates.json").read_text(encoding="utf-8"))
    IT.mkdir(parents=True, exist_ok=True)
    (IT / "plates").mkdir(exist_ok=True)
    todo = []
    for k in sorted(ep, key=int):
        n = int(k)
        pl = ep[k]
        src = {"cls": pl.get("classificazione_plain", "") or "",
               "paras": [strip_tags(x) for x in pl.get("paragrafi", [])],
               "figs": []}
        for f in pl.get("figure", []):
            tp = f.get("titolo_plain", "")
            full = f.get("plain", "")
            txt = full[len(tp):].strip() if full.startswith(tp) else strip_tags(f.get("testo", ""))
            src["figs"].append([strip_tags(tp), txt])
        if not src["paras"] and not src["figs"] and not src["cls"]:
            continue
        dst = IT / "plates" / ("%03d.json" % n)
        if dst.exists():
            try:
                ok = json.loads(dst.read_text(encoding="utf-8"))
                if len(ok.get("paras", [])) == len(src["paras"]) and len(ok.get("figs", [])) == len(src["figs"]):
                    continue
            except Exception:  # noqa: BLE001
                pass
        todo.append((n, src))
    if limit:
        todo = todo[:limit]
    print("tavole da tradurre:", len(todo), flush=True)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(translate_plate, n, p): n for n, p in todo}
        for fu in cf.as_completed(futs):
            n = futs[fu]
            try:
                fu.result(); done += 1
                if done % 10 == 0:
                    print("  tradotte", done, flush=True)
            except Exception as e:  # noqa: BLE001
                print("  ERR plate", n, str(e)[:150], flush=True)
    print("fatto plates:", done, flush=True)
    return 0


# ---------------- supplemento ----------------

TBL_PREFIX = re.compile(r"^(\s*(?:\* -|- |\s{2,}- )?)")


def tokenize_rst(txt):
    """RST -> lista di token ('L', prefisso, testo) o ('K', riga).
    I paragrafi (righe piene consecutive) diventano un unico literal su una riga."""
    lines = txt.split("\n")
    toks = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            toks.append(("K", ""))
            i += 1
            continue
        if re.match(r"^[=\-~^+]{3,}$", s):
            toks.append(("K", ln))
            i += 1
            continue
        if s.startswith(".. list-table::"):
            toks.append(("L", ".. list-table:: ", s[len(".. list-table::"):].strip()))
            i += 1
            continue
        if s.startswith(":"):
            toks.append(("K", ln))
            i += 1
            continue
        if ln.startswith((" ", "\t")):
            # blocco indentato (celle list-table o continuazioni): ogni riga un literal col prefisso
            m = re.match(r"^(\s*(?:\* -|-)\s+)(.*)$", ln)
            if m:
                toks.append(("L", m.group(1), m.group(2).strip()))
                i += 1
                # continuazioni indentate senza marcatore
                while i < len(lines) and lines[i].startswith((" ", "\t")) and lines[i].strip() \
                        and not re.match(r"^\s*(?:\* -|-)\s+", lines[i]):
                    toks.append(("L", "     ", lines[i].strip()))
                    i += 1
                continue
            if re.match(r"^\s+(?![-*]\s).+", ln) and not ln.strip().startswith((".. ", ":")):
                toks.append(("L", "     ", s))
                i += 1
                continue
            toks.append(("K", ln))
            i += 1
            continue
        if ln.startswith(("- ", "* ")):
            toks.append(("L", ln[:2], ln[2:].strip()))
            i += 1
            continue
        # paragrafo: righe piene consecutive fino a riga vuota / underline / lista
        buf = [ln.strip()]
        j = i + 1
        while j < len(lines):
            nj = lines[j]
            if not nj.strip() or re.match(r"^[=\-~^+]{3,}$", nj.strip()) or nj.startswith((" ", "\t", "- ", "* ")):
                break
            buf.append(nj.strip())
            j += 1
        toks.append(("L", "", " ".join(buf)))
        i = j
    return toks


def batch_literals(texts, size=36):
    out = []
    for k in range(0, len(texts), size):
        chunk = texts[k:k + size]

        def valid(o, n=len(chunk)):
            return isinstance(o, list) and len(o) == n and all(isinstance(x, str) and x.strip() for x in o)
        res = ask_json(SYS_ARR, json.dumps(chunk, ensure_ascii=False), valid)
        out.extend(res)
    return out


def html_counts(h):
    return {t: len(re.findall(r"<%s[ >]" % t, h)) for t in ("h2", "h3", "table", "tr", "li")}


def translate_supp_file(src_path, dst_path, expected_html):
    toks = tokenize_rst(src_path.read_text(encoding="utf-8"))
    lits = [t[2] for t in toks if t[0] == "L"]
    tr = batch_literals(lits)
    it_ = iter(tr)
    out = []
    for t in toks:
        if t[0] == "K":
            line = t[1]
            if re.match(r"^[=\-~^+]{3,}$", line.strip()) and out and out[-1].strip() \
                    and not re.match(r"^[=\-~^+]{3,}$", out[-1].strip()):
                line = line.strip()[0] * max(3, len(out[-1].strip()))
            out.append(line)
        else:
            out.append(t[1] + next(it_))
    rst_it = "\n".join(out)
    html_it = PE.rst_to_html(rst_it)
    c_en, c_it = html_counts(expected_html), html_counts(html_it)
    if c_en != c_it:
        raise RuntimeError(f"struttura html diversa {src_path.name}: en={c_en} it={c_it}")
    data = {"html": html_it, "text": PE.plain(html_it), "rst": rst_it}
    dst_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return src_path.name


def mode_supplement(workers):
    ex_en = json.loads((EN / "en_extra.json").read_text(encoding="utf-8"))
    IT.mkdir(parents=True, exist_ok=True)
    jobs = [("preface", EN / "en" / "preface.rst", ex_en["preface"]["html"])]
    for name in sorted(ex_en["supplement"]):
        jobs.append((name, EN / "en" / "supplement" / (name + ".rst"), ex_en["supplement"][name]["html"]))
    todo = []
    for name, srcp, exp in jobs:
        dst = IT / ("supplement_%s.json" % name)
        if dst.exists():
            try:
                if html_counts(json.loads(dst.read_text(encoding="utf-8"))["html"]) == html_counts(exp):
                    continue
            except Exception:  # noqa: BLE001
                pass
        todo.append((name, srcp, dst, exp))
    print("supplemento da tradurre:", [t[0] for t in todo], flush=True)
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(translate_supp_file, s, d, e) for _, s, d, e in todo]
        for fu in cf.as_completed(futs):
            try:
                print("  ok", fu.result(), flush=True)
            except Exception as e:  # noqa: BLE001
                print("  ERR supp", str(e)[:200], flush=True)
    return 0


def mode_assemble():
    ep = json.loads((EN / "en_plates.json").read_text(encoding="utf-8"))
    out = {}
    for k in ep:
        p = IT / "plates" / ("%03d.json" % int(k))
        if p.exists():
            out[k] = json.loads(p.read_text(encoding="utf-8"))
    (IT / "it_plates.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    extra = {}
    pf = IT / "supplement_preface.json"
    if pf.exists():
        d = json.loads(pf.read_text(encoding="utf-8"))
        extra["preface"] = {"html": d["html"], "text": d["text"]}
    extra["supplement"] = {}
    for p in sorted(IT.glob("supplement_*.json")):
        name = p.stem[len("supplement_"):]
        if name == "preface":
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        extra["supplement"][name] = {"html": d["html"], "text": d["text"]}
    (IT / "it_extra.json").write_text(json.dumps(extra, ensure_ascii=False), encoding="utf-8")
    print("assemble: plates", len(out), "supp", list(extra["supplement"]),
          "figs", sum(len(v.get("figs", [])) for v in out.values()))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["plates", "supplement", "assemble"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.mode == "plates":
        return mode_plates(a.workers, a.limit)
    if a.mode == "supplement":
        return mode_supplement(a.workers)
    return mode_assemble()


if __name__ == "__main__":
    raise SystemExit(main())
