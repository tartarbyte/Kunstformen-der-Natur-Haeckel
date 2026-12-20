# Kunstformen der Natur — corpus e sito di lettura

Ernst Haeckel, *Kunstformen der Natur* (Leipzig–Wien, Bibliographisches Institut,
1899–1904; edizione collettiva 1904 in 2 volumi): 100 tavole litografiche con
testo descrittivo per tavola + *Supplement-Heft* (51 pp. di prosa, 4 tabelle
sistematiche, elenco delle classi di grandezza).

Progetto gemello di quelli su GDLI, Traina e Ripa: trascrizione dal facsimile,
struttura per voce, sito di lettura trilingue (tedesco OCR, inglese MIT,
italiano automatico).

> 🌐 **Sito**: GitHub Pages <https://tartarbyte.github.io/Kunstformen-der-Natur-Haeckel/>
> · Netlify <https://kunstformen-der-natur-haeckel.netlify.app>
> 📦 **Dataset**: `data/corpus/voci_ocr2.jsonl`, `supplemento_ocr2.jsonl`,
> `data/en_geometor/en_plates.json`, `data/it_geometor/it_plates.json`
> 📜 **Licenza**: codice MIT · dati CC BY 4.0 · facsimili e testo in pubblico
> dominio · traduzione inglese MIT (© 2026 phiarchitect, geometor/haeckel) ·
> traduzione italiana automatica (non ufficiale)

## Stato

Fase 4 — **corpus consolidato** in `data/corpus/` (100 voci tavola: 99 dalla
copia UNC + T17 «Porpema» dalla copia Smithsonian; Supplemento strutturato) e
**sito di lettura statico** in `site/`. Nessun commit, nessuna pubblicazione.

| numeri | valore |
|---|---|
| voci tavola | 100 (Tafel 1–100; T17 dalla copia Smithsonian) |
| figure (didascalie) | 1089 (`voci_ocr2.jsonl`; 1046 nel vecchio corpus conservato in `voci.jsonl`) |
| paragrafi di prosa | 334 |
| caratteri (`testo_integrale`) | 612 125 |
| voci senza flag | 100 (`flags` vuoti; storici in `flags_storici`: `tavola_non_nel_slice` 26, `tavola_per_posizione` 19, `tavola_per_inchiostro` 4, `_ambigua` 2) |
| voci senza `pagina_tavola` | 0 — facsimile 100/100 (94 UNC + 6 Smithsonian: T4, T17, T23, T70, T78, T91) |
| Supplemento | 51 fogli: 45 prosa, 4 tabelle, 2 paratesto; 209 877 caratteri (OCR2) |

## Testo tedesco (OCR Tesseract) e inglese (MIT) — fase 7

- **Tedesco**: ri-OCR dei fogli di testo dal facsimile con **Tesseract 5.3.4 +
  `deu_latf_fast`** (Fraktur), senza sudo: binari deb Ubuntu estratti in
  `.tools/root`, traineddata in `.tools/td` (+ `configs/tsv`);
  `ocr_tess.py` (output TSV con parole e coordinate in `data/ocr2/raw/`),
  `apply_ocr2.py` (voci → `data/corpus/voci_ocr2.jsonl`; vecchio OCR in
  `ocr_1904`), `apply_ocr2_supp.py` (`supplemento_ocr2.jsonl`), `finalize_corpus.py`.
  100/100 voci da OCR2 (T17 incluso: pagine Smithsonian n=90–91).
- **Inglese**: traduzione **MIT** di `geometor/haeckel` (commit `e85c88f`,
  2026-12-12, © 2026 phiarchitect): `parse_en.py` → `data/en_geometor/en_plates.json`
  (100 tavole, 1105 blocchi figura) e `en_extra.json` (prefazione + 8 sezioni
  Supplemento + 4 tabelle). È l'unica traduzione EN completa open: la Dover
  1974 sostituì il testo, le edizioni moderne sono coperte da copyright.
- **Sito**: ogni scheda tavola ha tab DE/EN/IT (100/100), il Supplemento ha le
  pagine `supplemento/en/*.html` e `supplemento/it/*.html` (9+9), ricerca
  trilingue; link check 1931/0.

## Italiano, QA e deploy (fase 8)

- **Italiano**: `translate_it.py` (Gemini flash-lite via `GOOGLE_API_KEY`,
  fallback `deepseek-chat`) traduce dall'inglese MIT 100 tavole
  (`data/it_geometor/it_plates.json`, 1103 figure) e prefazione + 8 sezioni
  Supplemento (`it_extra.json`), con struttura vincolata (JSON per tavola,
  RST tokenizzato per il Supplemento e conteggi h2/h3/table/tr/li verificati).
  È una **traduzione automatica non ufficiale**, dichiarata come tale nel sito.
- **QA**: T17 ri-OCR con lo stesso motore e coordinate riportate in punti;
  classi di grandezza canonicale (es. «II, III», «III–V»), nessuna ambigua;
  `flags` vuoti (storici in `flags_storici`); `stats.json` aggiornato.
- **Deploy**: GitHub Pages via `.github/workflows/pages.yml`; Netlify
  (`netlify.toml`, deploy CLI `netlify deploy --prod --dir=site --no-build`) —
  il sito Netlify è online ma il piano/team applica SSO a tutti i siti nuovi:
  va disattivato in *Project configuration → Access & security → Visitor
  access* oppure si usa GitHub Pages.

## Fonte

- Coppia primaria (Internet Archive): `kunstformenderna01haec` (v.1, Tafel
  1–50) e `kunstformenderna02haec` (v.2, Tafel 51–100 + Supplemento),
  University of North Carolina at Chapel Hill, 350 ppi, ABBYY GZ + PDF.
- Copie di controllo: `KunstformenderN00Haec` (Smithsonian/BHL, ha T17
  «Porpema»), `kunstformenderna00haec` (UIUC/BHL).
- Dettagli, robots verbatim, UA (`KunstformenNaturResearch/0.1 (research;
  owner declined contact email)`), misure e anomalie: `PROVENANCE.md`.

## Struttura del progetto

```
volumes.json            mappa sorgente (2 item, offset, file, indice tavole)
PROVENANCE.md           diario: robots, decisioni, misure, gate (fasi 0-1…3)
download_pilot.py       download 0,5 req/s, manifest SQLite, sha256 (--item --dir)
extract_spans.py        ABBYY -> pagine.jsonl (--volume, --start-leaf, --end-leaf)
parse_entries.py        pagine.jsonl -> voci.jsonl (una voce per tavola)
parse_supplement.py     Supplemento -> supplemento.jsonl + sezioni.json
recover_t17.py          T17 «Porpema» dalla copia Smithsonian -> data/t17/voci_t17.jsonl
validate_entries.py     controlli e copertura per voce
build_corpus.py         v1+v2(+T17) -> data/corpus/ + stats.json (consolidamento)
data/pilot/             vol. 1 (raw, pagine.jsonl, voci.jsonl, manifest)
data/vol2/              vol. 2 + Supplemento (raw, pagine.jsonl, voci.jsonl, …)
data/t17/               T17 «Porpema» (testo + facsimile dalla copia Smithsonian)
data/recuperi/          facsimile Smithsonian per T4,T23,T70,T78,T91 + mappa tavole_smithsonian.json
data/corpus/            OUTPUT: voci.jsonl, supplemento.jsonl, sezioni, stats.json
logs/                   log di ogni passaggio
```

## Sito di lettura (statico, fase 4)

```bash
.venv/bin/python build_site.py            # genera site/ (immagini comprese)
cd site && python3 -m http.server 8017    # poi aprire http://127.0.0.1:8017/
```

`site/`: `index.html` (gallery 99 tavole) · `tavola/NN.html` (facsimile +
classificazione + prosa + figure) · `supplemento/` (indice + 51 fogli con
facsimile e tabelle) · `cerca.html` (ricerca titolo/specie/famiglia) ·
`img/` (94 tavole + 51 fogli) · `data/` (corpus) · `assets/style.css`.
100/100 tavole con facsimile: le 5 pagine-tavola assenti in UNC (T4, T23, T70,
T78, T91) e T17 sono recuperate dalla copia Smithsonian (`data/recuperi/`,
`data/t17/`).

## Comandi

```bash
uv venv --python /usr/bin/python3 .venv && uv pip install --python .venv/bin/python pymupdf

.venv/bin/python download_pilot.py --item kunstformenderna01haec --dir data/pilot
.venv/bin/python extract_spans.py --volume 1 --start-leaf 1 --end-leaf 254
.venv/bin/python parse_entries.py data/pilot/pagine.jsonl --volume 1 --out data/pilot/voci.jsonl

.venv/bin/python download_pilot.py --item kunstformenderna02haec --dir data/vol2
.venv/bin/python extract_spans.py --volume 2 --abbyy data/vol2/raw/kunstformenderna02haec_abbyy.gz \
    --pdf data/vol2/raw/kunstformenderna02haec.pdf --end-leaf 338 --out data/vol2/pagine.jsonl
.venv/bin/python parse_entries.py data/vol2/pagine.jsonl --volume 2 --out data/vol2/voci.jsonl
.venv/bin/python parse_supplement.py data/vol2/pagine.jsonl

.venv/bin/python build_corpus.py        # data/corpus/voci.jsonl + stats.json
```

## Schema record — `data/corpus/voci.jsonl` (schema_version 1)

Una riga JSON per tavola, ordinata per `numero`; `id` = `numero` di tavola
(1–100; **17 assente**: esiste solo nella copia Smithsonian, «Porpema»).

| campo | tipo | contenuto |
|---|---|---|
| `schema_version` | str | `"1"` |
| `id`, `numero` | int | numero della tavola |
| `volume` | int | 1 (T1–50) o 2 (T51–100) |
| `titolo` | str | titolo OCR dalla pagina di testo (es. `Circogonia`) |
| `titolo_testo`, `titolo_tavola` | str/null | rispettivi titoli delle due pagine |
| `riga_testa` | str | riga di testa OCR della pagina di testo |
| `sottotitolo` | str/null | classe + nome tedesco (es. `Phaeodaria. …`) |
| `classificazione` | [str] | blocco di classificazione stampato (Stamm…Ordnung) |
| `paragrafi` | [str] | prosa di apertura (dehyphenated in lettura) |
| `figure` | [obj] | `{numero, numeri_extra, etichetta, famiglia, riga_cruda, descrizione}` |
| `classe_grandezza` | str/null | classi di grandezza I–V (elenco leaf 121) |
| `pagine` | [int] | leaf (seq) delle pagine di testo della voce |
| `pdf_pages` | [int] | indici 0-based nel Text PDF (blank saltati) |
| `pagina_tavola` | obj/null | `{seq, pdf_page, bbox, larghezza, altezza}` della tavola |
| `tavola_zur` | [obj] | (se presente) tavola «Zur Tafel N» |
| `flags` | [str] | coda di revisione (vedi sotto) |
| `testo_integrale` | str | testo completo della voce (testa → figure) |
| `caratteri` | int | lunghezza di `testo_integrale` |

`data/corpus/supplemento.jsonl` (schema a sé): un record per foglio (51):
`seq`, `pagina`, `sezione` (`paratesto|prolegomena|I|II|III|tabella_1..4`),
`tipo` (`paratesto|prosa|tabella`), `titoli`, `colonne` (1/2),
`paragrafi`, `testo`, `caratteri`, `flags`; per le tabelle `colonne_x`
(flusso per colonna) e `righe_y` (celle per fascia y); per leaf 121
`elenco_tavole` (100 voci `{numero, titolo_ocr, classi}`).
`data/corpus/supplemento_sezioni.json` = indice delle sezioni.

## Flag noti (coda di revisione)

- `figure_mancanti` (38 voci) / `figure_doppie` (32): numeri di figura
  illeggibili o ripetuti dall'OCR (4→1, 6→0, didascalie di gruppo «Fig. 1, 2»,
  sottovoci `3a`, gruppi `11 u. 12` → `11u`).
- `tavola_non_nel_slice` (26 voci ↔ `pagina_tavola` nullo): pagina tavola senza
  testa riconosciuta o assente nel scan.
- `classi_ambigue`: classi con range/spazio (T15, T35, T97); `classi_multiple`:
  tavole con due classi (`I,II`, `III,II`, …).
- OCR Fraktur non normalizzato (s→f, d→b): il testo salvato è grezzo; eventuale
  normalizzazione solo «in lettura», deterministica.
- foglio 2-up duplicato in `data/vol2` (leaf 174, scartato dal parser).

## Fonti di controllo indice tavole

Wikimedia Commons `Category:Kunstformen der Natur`, voce Wikipedia (en),
lista per numero di tavola (madten.com) — non verificate; prior art:
`geometor/haeckel` (MIT, codex della copia Smithsonian, confronto indice).
