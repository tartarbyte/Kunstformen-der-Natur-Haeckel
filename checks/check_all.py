#!/usr/bin/env python3
"""Check complessivo del progetto Kunstformen: corpus, facsimile, inglese,
sito locale, link, residui italiani e URL campione (se il server è attivo).

Uso: .venv/bin/python checks/check_all.py
Esce con codice 1 se qualche controllo fallisce.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
C = BASE / "data" / "corpus"
SITE = BASE / "site"
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, extra)
    if not cond:
        FAILS.append(name)


def main():
    entries = [json.loads(l) for l in open(C / "voci_ocr2.jsonl", encoding="utf-8")]
    stats = json.loads((C / "stats.json").read_text(encoding="utf-8"))
    nums = sorted(e["numero"] for e in entries)
    check("voci 100 (1..100)", nums == list(range(1, 101)), f"{len(entries)}")
    check("ordine/volume", all(e["volume"] == (1 if e["numero"] <= 50 else 2) for e in entries))
    check("ocr2 100/100", all(e.get("ocr2") for e in entries),
          f"{sum(1 for e in entries if e.get('ocr2'))}/100")
    # eccezioni strutturali note (fonti): T59 solo didascalie (0 prosa),
    # T62/T92 solo prosa (nessuna didascalia "Fig. N." esplicita)
    check("classificazione+sottotitolo su 100", all(e.get("classificazione") and e.get("sottotitolo") for e in entries))
    check("prosa o figure sempre presenti", all(e.get("paragrafi") or e.get("figure") for e in entries))
    check("eccezioni note (T59 0 par; T62/T92 0 fig)",
          {e["numero"] for e in entries if not e["paragrafi"]} == {59}
          and {e["numero"] for e in entries if not e["figure"]} == {62, 92})
    check("nessuna classe vuota", all(e.get("classe_grandezza") for e in entries))
    check("flags vuoti", all(e.get("flags") == [] for e in entries))
    check("pagina_tavola 100/100", all(e.get("pagina_tavola") for e in entries))
    figs = sum(len(e["figure"]) for e in entries)
    pars = sum(len(e["paragrafi"]) for e in entries)
    chars = sum(e["caratteri"] for e in entries)
    check("conteggi = stats", (figs, pars, chars) == (stats["figure"], stats["paragrafi"], stats["caratteri"]),
          f"figure {figs} par {pars} char {chars}")
    check("stats senza italiano", "italiano" not in stats and "occhiuta" not in stats)
    imgs = list((SITE / "img" / "tavole").glob("*.jpg"))
    check("facsimile tavole 100/100", len(imgs) == 100, f"{len(imgs)}")
    supp = [json.loads(l) for l in open(C / "supplemento_ocr2.jsonl", encoding="utf-8")]
    check("supplemento 51 fogli", len(supp) == 51 and all(r.get("ocr2") for r in supp))
    check("supplemento imgs 51", len(list((SITE / "img" / "supp").glob("*.jpg"))) == 51)
    # inglese
    en = json.loads((BASE / "data" / "en_geometor" / "en_plates.json").read_text(encoding="utf-8"))
    check("EN tavole 100 + eccezioni come DE",
          len(en) == 100
          and all(en[str(n)]["classificazione"] for n in range(1, 101))
          and all(en[str(n)]["paragrafi"] or en[str(n)]["figure"] for n in range(1, 101))
          and {int(k) for k, v in en.items() if not v["paragrafi"]} == {59}
          and {int(k) for k, v in en.items() if not v["figure"]} == {62, 92})
    check("EN figure 1103", sum(len(v["figure"]) for v in en.values()) == 1103)
    en_pages = list((SITE / "supplemento" / "en").glob("*.html"))
    check("EN supplemento 9 pagine", len(en_pages) == 9, f"{len(en_pages)}")
    # sito
    tav = sorted((SITE / "tavola").glob("*.html"))
    check("pagine tavola 100", len(tav) == 100)
    all_html = list(SITE.rglob("*.html"))
    with_de = [f for f in tav if 'id="de"' in f.read_text(encoding="utf-8")]
    with_en = [f for f in tav if 'id="en"' in f.read_text(encoding="utf-8")]
    check("DE tab su 100 tavole", len(with_de) == 100)
    check("EN tab su 100 tavole", len(with_en) == 100)
    # residui italiani
    ital = [str(f.relative_to(SITE)) for f in all_html if re.search(r'id="it"|data-l="it"|Italiano|italiano', f.read_text(encoding="utf-8"))]
    check("nessun residuo italiano nel sito", not ital, str(ital[:3]))
    check("nessuna cartella supplemento/it", not (SITE / "supplemento" / "it").exists())
    check("nessun file data/it_* nel sorgente",
          not (BASE / "data" / "it_geometor").exists() and not (BASE / "translate_it.py").exists())
    # banner/crediti/repo/link
    idx = (SITE / "index.html").read_text(encoding="utf-8")
    check("banner + crediti Alessio Tartaro", 'class="banner"' in idx and "Alessio Tartaro" in idx)
    check("badge licenze CC0/MIT/PD", "CC0 1.0" in idx and "MIT" in idx and "pubblico dominio" in idx)
    check("link GitHub in home", "github.com/tartarbyte/Kunstformen-der-Natur-Haeckel" in idx)
    check("link GitHub in tutte le pagine",
          all("github.com/tartarbyte/Kunstformen-der-Natur-Haeckel" in f.read_text(encoding="utf-8")
              for f in all_html))
    check("licenze copiate in site/data",
          all((SITE / "data" / n).exists() for n in ("README-LICENZE.md", "LICENZE.md", "LICENSE_MIT.txt",
                                                     "LICENSE_geometor_haeckel_MIT.txt", "en_plates.json")))
    bad, n = [], 0
    for f in all_html:
        t = f.read_text(encoding="utf-8")
        for m in re.finditer(r'(?:href|src)="([^"#]+)"', t):
            u = m.group(1)
            if u.startswith(("http", "mailto:")) or "${" in u:
                continue
            n += 1
            if not (f.parent / u).resolve().exists():
                bad.append((str(f.relative_to(SITE)), u))
    check("link/asset interni", not bad, f"{n} controllati, {len(bad)} rotti")
    # risposta locale (se il server :8017 è attivo)
    try:
        for p in ("index.html", "tavola/01.html", "tavola/17.html", "tavola/62.html", "tavola/91.html",
                  "supplemento/index.html", "supplemento/p163.html", "supplemento/en/tables.html", "cerca.html"):
            with urllib.request.urlopen("http://127.0.0.1:8017/" + p, timeout=5) as r:
                check("HTTP " + p, r.status == 200)
    except Exception as e:  # noqa: BLE001
        print("-- server locale :8017 non attivo, salto gli URL campione:", type(e).__name__)
    print()
    print("ESITO:", "TUTTO OK" if not FAILS else f"{len(FAILS)} FALLITI: {FAILS}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
