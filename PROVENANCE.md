# PROVENANCE.md — Ernst Haeckel, Kunstformen der Natur (Leipzig–Wien, 1899–1904)

Diario del progetto: fonti, robots, decisioni, misure, gate.

## Fase 0-1 — ricognizione fonti e mappa sorgente (2026-12-20)

Obiettivo: ricognizione **read-only** su Internet Archive + mappa sorgente per
`volumes.json`. Nessun file di corpus scaricato (né PDF/JP2/ABBYY/hOCR/djvu.txt
interi; solo `/metadata/<id>`, `/advancedsearch.php`, finestre Range su
`_djvu.txt`/`_scandata.xml`/`_page_numbers.json` e l'endpoint search-inside
della copia). Nessun commit, nessuna pubblicazione. Progetto **privato per
default**; pubblicazione = decisione esplicita del proprietario.
~70 richieste in lettura, ritmo 0,5 req/s: tutte 200/206 tranne 1 timeout
(`gutenberg.org/robots.txt`, host poi non usato).

### robots.txt (verbatim, 2026-12-20, https://archive.org/robots.txt, HTTP 200)
```
Sitemap: https://archive.org/sitemap/sitemap.xml

##############################################
#
# Welcome to the Internet Archive!
#
##############################################

User-agent: *
Disallow: /control/
Disallow: /report/
```
Regola: `/control/` e `/report/` vietati (mai richiesti); `/metadata/`,
`/download/`, `/advancedsearch.php`, search-inside consentiti ai fini delle
letture fatte.

Altri robots.txt letti in ricognizione, **nessuna richiesta successiva** a questi host:
- `https://www.biodiversitylibrary.org/robots.txt` (200): `User-agent: *` →
  `Allow: /`, Content-Signal `search=yes, ai-train=no, use=reference` (le copie
  BHL sono su IA: non serve scaricare da BHL).
- `https://commons.wikimedia.org/robots.txt` (200): blocca crawler nominati
  (MJ12bot, HTTrack, ecc.); nessun download effettuato da Commons.
- `https://www.gutenberg.org/robots.txt`: timeout (host non usato).

### User-Agent e ritmo
- UA: il proprietario ha scelto **senza contatto** (2026-12-20). UA per il
  download/pilota: `KunstformenNaturResearch/0.1 (research; owner declined
  contact email)`. Il contatto di comodo usato nella sola ricognizione
  (`…@users.noreply.github.com`) è ritirato e non va riusato.
- Ritmo 0,5 req/s (intervallo minimo 2,0 s tra richieste; tetto 1 req/s).
- Nessuna rotazione IP/UA, nessun tentativo di superare challenge.
- Stop su 403/429 ripetuti. Non occorso.

### Oggetto e struttura dell'opera
- *Kunstformen der Natur*, Ernst Haeckel (1834–1919): 100 tavole litografiche
  (Adolf Giltsch su disegni di Haeckel) pubblicate in 10 Lieferungen (1899–1904)
  + Supplement-Heft di 51 pp. («Allgemeine Erläuterung und systematische
  Übersicht», con 4 tabelle sistematiche), Lipsia–Vienna, Bibliographisches Institut.
- Edizione collettiva 1904 in 2 volumi: [v.1] Lieferung 1–5 (Tafel 1–50);
  [v.2] Lieferung 6–10 (Tafel 51–100) + Lieferung 11 (Supplemento).
- Ogni tavola ha testo descrittivo: intestazione `Tafel N — Genus.`, blocco di
  classificazione (Stamm → Hauptklasse → Klasse → Ordnung …), prosa, didascalie
  `Fig. n. Specie (Autore).` — verificato nei campioni di `_djvu.txt`.
- Diritti: pubblico dominio (Haeckel morto 1919; edizione 1904). Le copie BHL
  hanno `possible-copyright-status: Public domain…`; le copie UNC non hanno
  campo diritti → PD per data/autore, da registrare nel gate.
- Note fisiche dai metadati IA: «Some plates have transparent overlays» (UNC);
  «some plates have non-blank tissues» (`kunstformenderna00haec`) → veline su
  alcune tavole, da verificare nel pilota.

### Candidati (IA, verificati in questa passata)
| item | biblioteca | impronta / contenuto | img | ppi | OCR strutturato | stato |
|---|---|---|---|---|---|---|
| `kunstformenderna01haec` | UNC Chapel Hill, v.1 | 1904; Tafel 1–50 (Lief. 1–5) | 254 | 350 | **ABBYY GZ** + hOCR + JP2 | ✓ |
| `kunstformenderna02haec` | UNC Chapel Hill, v.2 | 1904; Tafel 51–100 + Supplemento 51 pp. | 338 | 350 | **ABBYY GZ** + hOCR + JP2 | ✓ |
| `KunstformenderN00Haec` | Smithsonian/BHL, volume unico | 1899; copertine originali dei 10 fascicoli inclusi | 600 | 300 | solo hOCR/DjVu XML | ✓ PD-marked |
| `kunstformenderna00haec` | UIUC/BHL, volume unico | 1904; nota: «first 500 pages unnumbered plates interspersed with text pages» | 556 | 300 | solo hOCR/DjVu XML | ✓ PD-marked |
| `Kunstformen-der-Natur-PHAIDRA_o_420516` | Padova, volume unico | 1899–1904 | 554 | n/d | ABBYY GZ | ✓ licenza item CC BY-NC-SA 4.0; OCR Fraktur peggiore |
| `kunstformen-der-natur-ernst-haeckel`, `…-1899`, `haeckel_kunstformen_der_natur`, `Kunstformen-der-Natur-PHAIDRA`… | — | metadati assenti/«image», estratti singoli | — | — | — | ~ scartati (non edizione completa) |

Tutte le copie hanno `jp2.zip` (fonte facsimile) e `page_numbers.json`; il
Supplemento è numerato 1–51 in `page_numbers.json` solo in `02haec`
(48 ancore, leaf 118–165, pagine 4–51 → offset 114).

### Verifiche di contenuto
- `01haec`: frontespizio `Kunstformen der Natur. Von Prof. Dr. Ernst Haeckel.
  Erste Sammlung, Fünfzig Illustrationstafeln mit beschreibendem Text.
  Leipzig und Wien. Verlag des Bibliographischen Instituts.` (OCR Fraktur).
  search-inside: `Tafel 1 — Circogonia` (p. 11) → `Tafel 50 — Sporadipus`
  (p. 249); 0 match per «Allgemeine Erläuterung»/«Supplement-heft» → il
  Supplemento non è nel v.1.
- `02haec`: `_djvu.txt` inizia con il **Verzeichnis** annotato `Tafel 81 … 100`
  (Lagena … Callocystis), poi descrizioni 81–100 (p. 9→109), «Allgemeine
  Erläuterung» (p. 115), quindi descrizioni 51–80 (p. 177→333).
  **L'ordine interno del volume è irregolare** (81–100 prima del Supplemento,
  51–80 dopo) → la mappa leaf→tavola va ricavata dal contenuto nel pilota.
- OCR: tedesco Fraktur con errori sistematici (s→f, d→b, es. «Kunfiformen»),
  umlaut presenti (≈80–100 per finestra di 6 KB). Le copie PHAIDRA leggono
  peggio («Crbttung» per «Ordnung»).
- Gli indici search-inside usano un indice di pagina probabilmente 0-based:
  **da allineare a leafNum nel pilota** (stessa copia, verifica per contenuto).

### Prior art e fonti di controllo indice
- `geometor/haeckel` (MIT, ~369 MB): codex digitale della copia Smithsonian
  `KunstformenderN00Haec` con `folio_map.json`/`structure_map.json`, 100
  tavole + 8 sezioni del Supplemento, traduzioni `en/`, SVG geometrici;
  **non** è un corpus OCR fedele del tedesco → solo confronto indice/bbox.
- Indice delle 100 tavole (da verificare, ~): Categoria Commons
  `Kunstformen der Natur`, lista per numero di tavola (madten.com), voce
  Wikipedia (en).

### Decisioni (fase 0-1)
- Primaria **proposta**: coppia UNC `kunstformenderna01haec` +
  `kunstformenderna02haec` (uniche copie con ABBYY GZ, 350 ppi, copertura
  Tafel 1–100 + Supplemento 51 pp.).
- Controllo/backup: `KunstformenderN00Haec` (Smithsonian/BHL, PD dichiarato) e
  `kunstformenderna00haec` (UIUC/BHL); scartate PHAIDRA (licenza item
  CC BY-NC-SA + OCR peggiore) e gli estratti singoli.
- Nessun download di corpus, nessun commit, nessuna pubblicazione: **gate
  fase 0-1 aperto**, in attesa di approvazione della mappa.
- Licenza: privato per default; se il proprietario aprirà il corpus: codice
  MIT, dati CC BY 4.0 (fonte in pubblico dominio).
- Nessun LLM su testo protetto; nessun OCR cloud. (Eventuale normalizzazione
  Fraktur in lettura = regole deterministiche, mai nel testo salvato.)

### Gate fase 0-1 — APPROVATO dal proprietario (2026-12-20)
1. Primaria confermata: `kunstformenderna01haec` + `kunstformenderna02haec`.
2. UA **senza contatto** (nessuna email; il contatto di comodo della
   ricognizione è ritirato).
3. Schema voci e pilota approvati (vol. 1, fogli attorno a Tafel 1).

### Pendenti / da approvare al gate (originale, fase 0-1)
1. Mappa sorgente (`volumes.json`): coppia UNC come primaria.
2. Schema voci proposto: una voce per tavola — `numero`, `titolo` (genere),
   `sottotitolo`, `classificazione` (gerarchia stampata), `testo_integrale`,
   `figure[]` (n, specie, didascalia), `pagine`/`fonte` — più le sezioni del
   Supplemento (saggio + 4 tabelle).
3. Pilota proposto: vol. 1, fogli attorno a Tafel 1 (~leaf 9–24) con manifest
   SQLite resumibile; verifiche: allineamento leaf ↔ PDF ↔ ABBYY, ordine
   irregolare del v.2, veline/overlay, regole di normalizzazione Fraktur.
4. Email di contatto per lo UA (o decisione «senza contatto») prima del primo
   download.

---

## Fase 2 — pilota vol. 1 (2026-12-20)

### Download (vol. 1, `kunstformenderna01haec`)
- `download_pilot.py` (manifest SQLite `data/pilot/manifest.sqlite`, `.part`
  atomico, sha256, 0,5 req/s, UA `KunstformenNaturResearch/0.1 (research;
  owner declined contact email)`). 5 richieste, tutti 200, nessun 403/429.
  Log `logs/download.log`.

| file | byte | sha256 (primi 16) |
|---|---|---|
| `kunstformenderna01haec.pdf` (Text PDF) | 27 008 769 | `cd89a8056ea4c1e2` |
| `kunstformenderna01haec_abbyy.gz` | 5 189 124 | `bcc1260721e69c4a` |
| `kunstformenderna01haec_djvu.txt` | 365 966 | `7dde977a0b8f8ee0` |
| `kunstformenderna01haec_page_numbers.json` | 38 815 | `b27406754e742208` |
| `kunstformenderna01haec_scandata.xml` | 322 479 | `185b5bb7e4aed2b4` |

### Struttura misurata (fase 2, foglio 1–24)
- **leaf ↔ ABBYY**: ABBYY ha 254 `<page>` = 254 leaf (1-based): `seq = leaf =
  abbyy_page`.
- **leaf ↔ PDF**: il Text PDF ha **228** pagine (salta 26 fogli bianchi) → la
  mappa leaf→pdf non è uniforme; in `extract_spans.py` è ricavata per CONTENUTO
  (insieme di parole, soglia 0,75) con cursore. Slice: 4→2, 6→4, 7→5, 8→6, 9→7,
  10→8, 11→9, 12→10, 14→12, 15→13, 18→14, 20→16, 21→17, 22→18, 24→20; fogli
  bianchi/figura = None (il PDF li salta).
- `page_numbers.json`: 228 pagine, **0 ancore** (vol. 1 non paginato) →
  `pagina` = None in tutto il vol. 1.
- Tipi di pagina nel slice: bianco 6 (1,3,5,16,17,23), figura 1 (2,
  copertina), altro 3 (4 frontespizio; 13,19 residuo «I»), prosa 5 (6,7
  Vorwort; 11,15,21 continuazione), indice 1 (8 Inhalts-Übersicht), ia 1 (9),
  testo 4 (10,14,20,24 teste Tafel 1–4), tavola 3 (12,18,22).
- Testo di testa pagina: `Tafel N — Titolo.` (OCR: `H£ctfe£`, `£afeC`,
  `^CtfeC`, `^Tafel'`); sulla tavola: due intestazioni (`Haeckel, Kunstformen
  der Natur.` a sx, `Tafel N — Titolo` a dx) + Picture 76% area + didascalia di
  gruppo in basso.
- Layout del testo: prosa a piena larghezza; blocco di classificazione anche su
  due sotto-colonne (foglio 14: `Stamm…` sx / `Hauptklasse…` dx → letto per
  riga, x0 crescente); didascalie in 2 colonne lette in sequenza (sx poi dx,
  poi pagina seguente; la descrizione continua nella colonna successiva).
- `FAM` (famiglia) presente come prima riga dopo la didascalia, OCR
  `Jfamilie ber`/`Jamtltß`/`Jamilte`; `FAM_RE` misurabile.
- Didascalie: varianti OCR `$ig.`/`Jig.`/`#ig.`/`f^tg.`/`fytg.`/`grig.`/`gig.`/
  `33gt.`; voci di elenco senza «Fig.» (`= 2.`, `* 14.`, `7.`) nel
  Verzeichnis delle Tafel 4 (`is_mark` + `ALT_RE`); numeri OCR con
  `l/I -> 1`, `O -> 0`, sottovedute `3a`, gruppi `11 u. 12` → `11u`.

### Risultati parser (`voci.jsonl`, 4 voci; `validate_entries.py`)
| voce | fogli | tavola | figure | paragrafi | classificazione | caratteri (copertura) | flag |
|---|---|---|---|---|---|---|---|
| T1 Circogonia | 10–11 | 12 | 7 (1–6, 3a) | 2 | 2 | 4935 / 4966 (99%) | — |
| T2 Globigerina | 14–15 | 18 | 21 (1–20, 7a) | 1 | 4 | 6445 / 6460 (100%) | — |
| T3 Stentor | 20–21 | 22 | 11 | 1 | 2 | 4744 / 4761 (100%) | figure_mancanti [4,6,10,11,12]; figure_doppie [1] (OCR `4→1`, `6→0`, `11u/12`, `14u/15`) |
| T4 Triceratium | 24 | fuori slice | 22 (1–22) | 1 | 2 | 3081 / 3083 (100%) | tavola_non_nel_slice |

- Copertura caratteri = char di `testo_integrale` / char delle pagine della voce
  (latenza ~1%: spazi e righe di testa/piede non replicate).
- **Flag noti (fase 2)**: numeri di figura illeggibili dall'OCR (T3: 4→1,
  6→0); didascalie di gruppo (`11 u. 12` → una voce `11u`); `figure_doppie`
  atteso su queste; T4: la tavola (leaf 26?) è fuori slice.
- Veline/overlay: non verificate a vista in questa fase (rinvio facsimile).
- `_djvu.txt` non usato dal parser (solo `abbyy.gz` + `pdf` per la mappa).

### Comandi (riproducibili)
```
.venv/bin/python download_pilot.py          # 5 file, 0,5 req/s
.venv/bin/python extract_spans.py --start-leaf 1 --end-leaf 24
.venv/bin/python parse_entries.py data/pilot/pagine.jsonl
.venv/bin/python validate_entries.py
```

### Prossimi passi proposti (gate pilota)
1. Allargare l'estrazione+parser a TUTTO il vol. 1 (254 leaf, già scaricato) e
   misurare il tasso reale di flag (figure mancanti/doppie) su 50 tavole.
2. Se il tasso resta sotto ~10% di tavole con flag: scaricare il vol. 2
   (`kunstformenderna02haec`: abbyy 9,2 MB + pdf 37 MB) e trattare
   l'Supplemento (saggio + 4 tabelle) come sezioni a sé.
3. Affinare le regole `FAM_RE`/`is_mark`/numeri OCR dai casi reali del vol. 1
   prima del giudizio definitivo sul corpus.

---

## Fase 2b — estensione a tutto il vol. 1 (2026-12-20)

Comandi: `extract_spans.py --start-leaf 1 --end-leaf 254` (3,7 s, 254 fogli,
`pdf_page` mappato 153/254: i restanti sono bianchi/figura non presenti nel
Text PDF); `parse_entries.py data/pilot/pagine.jsonl`;
`validate_entries.py`. Log: `logs/extract_vol1.log`, `logs/parse_vol1.log`,
`logs/validate_vol1.log`.

### Esito
- **49 voci** (Tafel 1–50): **T17 assente nella copia UNC** — verificato con
  search-inside «Tafel 17» = 0 match e assenza nel testo ABBYY (tra leaf 82
  «tavola 16» e leaf 84 «T18»). Da colmare con la copia Smithsonian
  `KunstformenderN00Haec` o da segnalare come lacuna della copia.
- Copertura testo: 298 056 / 299 963 caratteri = **99,4%** medio; minimo 93%
  (T28 Toreuma); 517 figure; 119 paragrafi.
- Tipi pagina (254): bianco 82, figura 14, altro 8, prosa 57, indice 1, ia 1,
  testo 49, tavola 42.

### Regole aggiunte in questa passata (misurate sul vol. 1)
1. **Testa**: unire le righe della fascia `y0<100` (ordinate per riga/y poi x) e
   cercare `N — Titolo` con lookbehind non-lettera (`Haeckel, Kunstformen`
   faceva match su «l, Kunstformen» → titolo falso «Kunstformen»); titolo anche
   minuscolo OCR (`fflaphospyris`).
2. **classify**: tavola = Picture totali >25% area OPPURE testa Tafel N +
   Picture + <25 righe (tavole con 11 Picture, es. leaf 154 T31 e leaf 206
   T41); testo = testa + ≥8 righe; resto: `ia`/`indice`/`prosa`(≥10 righe)/altro.
3. **parse_page**: se non ci sono didascalie (`ycap` None) tutta la pagina è
   prosa (ha corretto T26–T28, T37: copertura da 20–56% a 93–100%).
4. **cap_match**: varianti `gag.`/`fytg.`/`grig.`/`gig.`/`33gt.`; `NUMFIX` con
   `i→1` («1i»→11); range `1—5` e liste `1, 2` espansi in `numeri_extra`;
   riga che inizia con «(» o prosegue in minuscolo NON è didascalia; split di
   righe OCR che fondono due colonne (spazi multipli o ` I ` + marker).
5. **titolo**: resta quello della pagina di testo; quello della tavola in
   `titolo_tavola` (OCR `Lmantha`/`Ilaeckel` non sovrascrive più); «Zur Tafel N»
   → `tavola_zur` senza sostituire `pagina_tavola`.

### Flag (49 voci)
| esito | n | % |
|---|---|---|
| senza flag | 15 | 31% |
| con ≥1 flag | 34 | 69% |
| `figure_mancanti` | 14 | 29% |
| `figure_doppie` | 17 | 35% |
| `tavola_non_nel_slice` | 8 | 16% |

- `figure_mancanti`/`doppie`: numeri di figura illeggibili o ripetuti (OCR
  `4→1`, `6→0`; didascalie di gruppo «Fig. 1, 2» + didascalie singole;
  sottolve `3a/3b`, gruppi `11 u. 12` → `11u`).
- `tavola_non_nel_slice`: pagina tavola senza testa riconosciuta (Picture
  60–98% area, 0 righe) per T4, T12, T20, T22, T23, T33, T43, T49; T4
  sembra proprio assente nel scan (leaf 25 bianco).
- Il tasso di flag (69%) è sopra la soglia ~10% proposta: **non** si passa al
  vol. 2 senza una decisione.

### Pendenti (gate fase 2b)
1. T17: controllare sulla copia Smithsonian e/o dichiarare la lacuna.
2. Ridurre i flag di numerazione figure (lettura dei numeri dalle immagini
   delle tavole o revisione mirata) — 34 tavole da rivedere.
3. 8 tavole senza `pagina_tavola` agganciata: fallback per posizione o
   controllo Smithsonian.

---

## Fase 2c — vol. 2 (Tafel 51–100) e Supplemento (2026-12-20)

Decisione (proprietario: «decidi tu»): **si procede al vol. 2**; i flag di
numerazione figure restano coda di revisione (la copertura testo è 99,4% e la
struttura per tavola è completa), quindi non bloccano. T17: verificato su
search-inside della copia Smithsonian `KunstformenderN00Haec` → **Tafel 17 =
«Porpema» (Nesseltiere/Cnidari)** esiste nella copia Smithsonian (non in UNC).

### Download vol. 2 (`kunstformenderna02haec`, `data/vol2/`)
5 file, ~48 MB (pdf 37,0 MB, abbyy 9,2 MB, djvu.txt 0,65 MB, page_numbers 50 KB,
scandata 327 KB), manifest `data/vol2/manifest.sqlite`, log
`logs/download_vol2.log`. `download_pilot.py` ora accetta `--item` e `--dir`.

### Estrazione (`logs/extract_vol2.log`)
338 fogli; `pagina` stampata 4–51 = leaf 118–165 (48 fogli, offset 114);
`pdf_page` mappato 206/338.

### Struttura del v. 2 (verificata)
- ordine irregolare: Verzeichnis Tafel 81–100 in testa → testo T81–100 →
  frontespizio del Supplemento (leaf 116 «Kunstformen der Natur.») e «Die
  Nachricht vom Verleger» (117) → **Supplemento pp. 1–51** (leaf 118–165) →
  tabelle/illustrazioni del Supplemento (166–173: «Vierte Tabelle:
  Morphologisches System der Organismen. II», 175 righe a 166) → **Tafel
  51–80** (leaf 176–338).
- **foglio 174 anomalo (2-up)**: una sola immagine con due pagine affiancate
  («Tafel 51. Collosphaera…» a sx, «Tafel 56. Calanus…» a dx); contenuto
  **duplicato** rispetto ai fogli regolari (T51 a 176–177, T56 a 202–203):
  scartato dal parser (`cur=None` in quel punto, classificato `prosa`). Da
  verificare se esistono altri fogli 2-up.
- «Zur Tafel 72» (leaf 290) → `tavola_zur` come nel v.1.

### Parser: modifiche
- `--volume` (record `volume=2`); `classify` → «supplemento» se `pagina` non è
  None (48 fogli); `indice`/`ia`/`supplemento` chiudono la voce corrente (`cur=None`).
- `HEAD_RE`: lookbehind `(?![0-9A-Za-z])`, 1–3 cifre (Tafel 100), separatori
  anche `•.*` (T84 «Reifet 84. - • Navicula.»).

### Esito vol. 2
- **50 voci** (Tafel 51–100 completo), 525 figure, 327 827 caratteri;
  48 fogli di Supplemento identificati (dataset separato: fase successiva).
- Flag: 39/50 voci con ≥1 flag (11 clean): `figure_mancanti` 24,
  `figure_doppie` 15, `tavola_non_nel_slice` 18 (T86, 88, 91, 96, 98, 99, 54,
  60, 61, 68, 70, 71, 72, 74, 76, 77, 78, 79).

### Bilancio opera intera (v.1 + v.2)
| | v.1 | v.2 |
|---|---|---|
| voci | 49 (T17 assente in UNC) | 50 |
| figure | 517 | 525 |
| caratteri | 298 056 | 327 827 |
| voci senza flag | 15/49 (31%) | 11/50 (22%) |
| `figure_mancanti` | 14 | 24 |
| `figure_doppie` | 17 | 15 |
| `tavola_non_nel_slice` | 8 | 18 |
| Supplemento | — | 48 fogli identificati, non strutturati |

### Pendenti (gate fase 2c)
1. Supplemento: parsing (saggio + 4 tabelle) come record separati.
2. T17 «Porpema»: eventualmente recuperare i fogli dalla copia Smithsonian.
3. Flag figure: 73 voci da rivedere (34+39) — numerazione figure OCR.
4. 26 tavole senza `pagina_tavola` (8+18) — pagine figura senza testa.
5. Foglio 174 2-up (e simili) da trattare.

---

## Fase 2d — Supplemento strutturato (2026-12-20)

- Script `parse_supplement.py` → `data/vol2/supplemento.jsonl` (1 record per
  foglio, 51 fogli: leaf 116–166) e `data/vol2/supplemento_sezioni.json`
  (indice sezioni); log `logs/parse_supplement.log`.
- Regole: due colonne (destra ≥5 righe, nessuna riga larga) lette sx→dx;
  paragrafo se x0 ≥ margine+8; titoli = righe centrate corte / numerali romani
  / «…tabelle»; numeri di pagina (pure cifre) scartati; dehyphenation.
  Tabelle: `tipo=tabella`, testo grezzo per righe (`tabella_grezza`).

### Sezioni (`supplemento_sezioni.json`)
| id | fogli | pagine | tip. | par. | char | titoli OCR |
|---|---|---|---|---|---|---|
| paratesto | 116–117 | — | paratesto | 2 | 216 | frontespizio + avviso editore |
| prolegomena | 118–121 | 4–7 | prosa | 94 | 9765 | `~giad?xvovt.` (Προλεγόμενα) |
| I | 122–123 | 8–9 | prosa | 6 | 8223 | `I. Mt Baütrf0rmetL` |
| II | 124–126 | 10–12 | prosa | 16 | 13733 | `II. Mt ©nmtifflrmen ber ©rgantemen.` |
| III | 127–162 | 13–48 | prosa | 181 | 164203 | `III. Mt Kunpformen` |
| tabella_1 | 163 | 49 | tabella | 0 | 2642 | `(Srfte Xahtüt…` |
| tabella_2 | 164 | 50 | tabella | 0 | 5202 | `gfocite £aücUe…` |
| tabella_3 | 165 | 51 | tabella | 0 | 5262 | `dritte XabtUt…` |
| tabella_4 | 166 | 52 (non num.) | tabella | 0 | 5096 | `Vierte SaüeUe…` |

- Copertura caratteri Supplemento: 214 342 / 217 152 = **98,7%** (perdita:
  titoli/righe isolate, numeri pagina, unione dehyphen).
- Flag: leaf 121 `elenco` (lista 2 colonne «Bemerkung über die
  Grössenverhältnisse…», letta come paragrafi); 4 tabelle `tabella_grezza`.
- Esclusi dal dataset: leaf 169–171 (avviso pubblicitario, 2 immagini), 172
  (copertina), 174 (2-up duplicato), 168/173/175 bianchi.

### Strutturazione tabelle e indice classi (fase 2d-bis)
- Tabelle 49–52: ogni record `tabella` ora porta `colonne_x` (colonne per
  cluster di x0: gap ≤10 pt, fusione centri ≤18 pt) e `righe_y` (fasce y ±4 pt,
  celle ordinate per x0). Conteggi: leaf 163 → 11 colonne / 67 righe-y
  (271 celle); leaf 164 → 9 / 99 (229); leaf 165 → 9 / 80 (185); leaf 166 →
  6 / 103 (175). Nota: le righe-y attraversano più blocchi di colonne; per
  l'allineamento logico usare `colonne_x` (flusso per colonna).
- Leaf 121 (`elenco_tavole`): l'elenco «Tafel N. Titolo  classe» è stato
  strutturato in **100/100 voci** `{numero, titolo_ocr, classi}` (classi di
  grandezza I–V; `SCALA_TR` normalizza l'OCR 7/1/l/i/|/→I, F→V, Z→I).
  Distribuzione: II 26, I 25, III 22, III,II 10, V 4, II,III 3, I,II 2, IV 2,
  III,IV 2, altri 3; 2 voci con range (`III-V` T15, `I—IV` T35) da verificare
  sull'immagine. Flag `elenco` resta (testo anche come paragrafi).

### Pendenti (gate fase 2d)
1. ~~Tabelle 49–52: strutturare in celle~~ → fatto (colonne_x / righe_y).
2. ~~Leaf 121: elenco classi~~ → fatto (`elenco_tavole` 100/100).
3. Revisione titoli OCR (i titoli di sezione contengono errori Fraktur;
   normalizzazione «in lettura» da definire).
4. Coda aperta dalle fasi precedenti: T17 Smithsonian, flag figure (73 voci),
   26 tavole senza `pagina_tavola`.
5. Verificare 2 classi range (T15, T35) e le 1–2 classi ripetute/ambigue
   (`II,I` T? e `III II` T97) sull'immagine.

---

## Fase 3 — consolidamento corpus (2026-12-20)

- `build_corpus.py` → `data/corpus/voci.jsonl` (99 voci, ordinate per numero,
  `id = numero`; schema_version 1), `supplemento.jsonl` + `supplemento_sezioni.json`
  copiati, `stats.json`. Log `logs/build_corpus.log`.
- `README.md` scritto (stato, fonte, struttura, comandi, schema record, flag).
- Controlli in build: 99 numeri unici = 1–100 − {17}; ogni voce ha
  numero/titolo/testo/pagine/figure; `senza_classe` = [].
- Numeri consolidati: 1042 figure, 273 paragrafi, 625 883 caratteri,
  26/99 voci senza flag (73 con flag: `figure_mancanti` 38, `figure_doppie` 32,
  `tavola_non_nel_slice` 26); `classi_ambigue` [15, 35, 97]; `classi_multiple`
  18 voci; Supplemento 51 fogli / 214 342 caratteri (45 prosa, 4 tabelle, 2
  paratesto, 304 paragrafi).
- Proiezione schema: figure ridotte a `{numero, numeri_extra, etichetta,
  famiglia, riga_cruda, descrizione}` (via `y0`/`colonna`), `classe_grandezza`
  agganciata dall'elenco leaf 121, `tavola_zur` solo se presente.

### Pendenti dopo fase 3
1. Sito di lettura (facsimile + viste tavola/Supplemento + ricerca).
2. QA opzionale: flag figure, 26 `pagina_tavola` nulle, classi ambigue,
   titoli OCR; **T17** «Porpema» dalla copia Smithsonian.
3. Decisione pubblicazione (default privato; se pubblico: repo MIT + dati
   CC BY 4.0 come Traina; aggiungere `.git` + licenze).

---

## Fase 4 — sito di lettura statico (2026-12-20)

- `build_site.py` → `site/` (~46 MB, nessuna dipendenza runtime):
  `index.html` gallery delle 99 tavole (miniatura, titolo, classe);
  `tavola/NN.html` (99) scheda con facsimile 1.8× dal PDF, classificazione,
  prosa, didascalie figura, pager; `supplemento/index.html` +
  `supplemento/pNNN.html` (51) con facsimile 1.25×, tabelle per colonne x,
  elenco classi; `cerca.html` ricerca client-side (titolo/specie/famiglia/
  classificazione); `assets/style.css`; `data/` copia del corpus.
- Facsimile: 94/99 tavole renderizzate (73 da mappa extract + 17 aggancio per
  posizione + 4 per inchiostro); **5 tavole senza facsimile** (T4, T23, T70,
  T78, T91: pagina tavola assente nella copia UNC → placeholder).
- Verifiche: 1761 href/src controllati, 0 rotti (falso positivo: template JS di
  `cerca.html`); pagine servite con `http.server` 127.0.0.1:8017 (200 su
  index, tavola, supplemento, cerca, jpg); anteprima aperta nel pannello
  (`desktop_preview`, lettura del pane non disponibile lato bridge).
- Comandi: `.venv/bin/python build_site.py [--skip-img]`; per navigare:
  `cd site && python3 -m http.server 8017` (in uso: processo in background).

### Pendenti dopo fase 4
1. QA dei flag (figure/`pagina_tavola`/classi) e facsimile mancanti.
2. T17 «Porpema» dalla copia Smithsonian (voce + facsimile).
3. Eventuale deploy (Netlify/GitHub Pages come Traina) + decisione
   pubblicazione (default privato).

---

## Fase 5 — T17 «Porpema» dalla copia Smithsonian (2026-12-20)

- Fonte: `KunstformenderN00Haec` (Smithsonian Libraries/BHL, 600 img, solo
  hOCR): scaricati `metadata.json` e `KunstformenderN00Haec_djvu.txt`
  (930 183 byte, sha256 `e162606c2d4a0983…`) in `data/t17/raw/`.
  Blocco testo T17 in `data/t17/t17_testo_grezzo.txt` (5 084 char, da
  «Tafel 17. — Porpema.» alla testa della pagina tavola).
- Facsimile: probe BookReader `page/n{idx}_w800.jpg` idx 88–99 (12 richieste,
  0,5 req/s); pagina più «inchiostrata» n=92 (ink 0.184). Verificata con
  vision: testa «Tafel 17. — Porpema.» e didascalia «Siphonophorae. —
  Staatsquallen.», 12 figure numerate. Salvata a 1400 px
  (`data/t17/raw/t17_tavola_n92.jpg`) → `site/img/tavole/17.jpg`.
- `recover_t17.py` (testo piatto → record schema v1): titolo Porpema;
  sottotitolo `Siphonophorae. Btaatsywallen,`; classificazione 2 righe;
  2 paragrafi; 4 gruppi figura con `numeri_extra` (1–4 Porpema medusa, 5
  Porpalia prunella, 6–7 Discalia medusina, 8–12 Disconalia gastroblasta;
  `Fig. S—12` = 8–12); `classe_grandezza` II (elenco leaf 121);
  `pagina_tavola.fonte="smithsonian"`, n=92; `provenienza` (item, url, testo,
  nota); `pagine`/`pdf_pages` vuoti (`pagine` = fogli UNC, non applicabili).
- Corpus: `build_corpus.py` include `data/t17/voci_t17.jsonl` → **100 voci**
  (1–100), 1046 figure, 275 paragrafi, 630 802 caratteri, 27 senza flag,
  `tavole_mancanti` [].
- Sito: 100 schede, 95 facsimile tavole (94 UNC + T17 Smithsonian); scheda T17
  con nota «Testo e facsimile dalla copia Smithsonian»; verificato HTTP 200 su
  `tavola/17.html` e `img/tavole/17.jpg` (server :8017).
- Bug risolti in `build_corpus.py` lungo la strada: `fallback_tavole` e
  `complete_pdf_pages` ora saltano le voci con `pagine` vuote / `seq` None.

### Pendenti dopo fase 5
1. 5 tavole senza facsimile (T4, T23, T70, T78, T91: pagina tavola assente in
   UNC; possibilità: recuperarle dalla copia Smithsonian come T17).
2. QA dei flag (figure 38+32, classi ambigue [15,35,97], titoli OCR).
3. Deploy + decisione pubblicazione (default privato).

---

## Fase 6 — facsimile delle 5 tavole mancanti dalla copia Smithsonian (2026-12-20)

- Localizzazione: search-inside su `KunstformenderN00Haec` per «Tafel N» (5
  query) → pagine candidate; probe BookReader `page/n{idx}_w800.jpg` sui
  candidati (30–35, 120–127, 366–373, 410–415, 486–497) con misura d'inchiostro
  e montaggio verificato con vision.
- Esiti verificati (n = indice BookReader della copia Smithsonian):
  T4 → **n 30** (tavola dei diatomei, «Diatomea. — Schalenalgen»);
  T23 → **n 122** («Tafel 23 — Bryozoa», «Moosthiere»);
  T70 → **n 368** («Tafel 70. Astrophyton», «Ophiodea. — Schlangensterne»);
  T78 → **n 412** (cubomeduse, «Cubomedusae. — Würfelquallen»);
  T91 → **n 492** («Tafel 91 — Spumellaria», «Schaumstrahlinge»).
  Scartati: n34 (T5), n126 (T21), n372 (copertina «Achte Lieferung»), n371
  (pubblicità), n370 e n485 (bianchi), n491/490/496 ecc.
- Scaricate a 1400 px in `data/recuperi/raw/tavola_{NN}.jpg` (sha256 in log);
  mappa `data/recuperi/tavole_smithsonian.json`: numero → `{fonte:"smithsonian",
  n, file, img_src}`.
- `build_corpus.py` applica la mappa alle voci senza `pagina_tavola`;
  `build_site.py` copia `img_src` in `site/img/tavole/` se manca.
- Risultato: `senza pagina_tavola` []; facsimile **100/100** (94 UNC + 6
  Smithsonian: T4, T17, T23, T70, T78, T91); gallery senza placeholder `noimg`;
  link check 1787 href/src, 0 rotti.
- Nota: nelle tavole Smithsonian l'intestazione nomina il gruppo
  (Diatomea/Bryozoa/Cubomedusae/Spumellaria/Ophiodea); i titoli del corpus
  restano quelli delle pagine di testo UNC.

### Pendenti dopo fase 6
1. QA dei flag (figure 38+32, classi ambigue [15,35,97], titoli OCR; restano
   flag storici `tavola_non_nel_slice` su 26 voci ormai con facsimile).
2. Deploy + decisione pubblicazione (default privato).

---

## Fase 7 — testo tedesco pulito (Tesseract Fraktur) + traduzione inglese MIT (2026-12-20)

- Ricognizione fonti di testo: Wikisource de/en (nessuna pagina), Gutenberg
  (altre opere), Projekt Gutenberg-DE, Zeno → nessuna trascrizione «ufficiale»
  del testo; Dover 1974 sostituì il testo con note dell'editore → nessuna
  traduzione EN in pubblico dominio. Unica EN completa open:
  `geometor/haeckel` (MIT, commit `e85c88fa`, 2026-12-12).
- Tesseract 5.3.4 locale senza sudo: `.deb` Ubuntu (`tesseract-ocr`,
  `libtesseract5`, `liblept5`, `tesseract-ocr-deu`) estratti con `dpkg-deb -x`
  in `.tools/root` (46 MB), traineddata `deu_latf` (tessdata_best 12,9 MB) e
  `deu_latf_fast` (tessdata_fast 6,4 MB), `deu`, `eng`, `configs/tsv`; test su
  foglio 10: best 49 s/pagina vs fast 4,2 s/pagina, qualità equivalente →
  scelto fast, `OMP_THREAD_LIMIT=1`, 6 worker (265 fogli in ~7 min).
- `ocr_tess.py` → `data/ocr2/raw/vol{1,2}.pages.jsonl` (righe TSV con parole e
  coordinate in punti: 108 fogli v.1, 166 v.2; t17.pages.jsonl non usato).
  `apply_ocr2.py`: segmenti L/R/F per colonne (gap > 9 pt vicino alla mezzeria
  o token `|`, merge per riga TSV), ordine F+L+R su pagine a 2 colonne,
  didascalie `Fig. N` con etichetta su riga separata, sottotitolo/classificazione/
  paragrafi per rientro; normalizzazione ſ→s, NFKC, `--`→—.
  Esito: 99 voci OCR2 (T17 resta lo Smithsonian djvu), figure 1075, paragrafi
  331, caratteri 607 187; rapporto caratteri vs vecchio OCR 0,85–1,08 su tutte
  le voci; vecchio OCR in `ocr_1904`.
- `apply_ocr2_supp.py` → `supplemento_ocr2.jsonl`: 51 fogli, 209 877 caratteri;
  titoli = prime righe (n. titoli vecchi), prosa a paragrafi per colonna,
  tabelle (163–166) in `colonne_x` a riga per riga.
- Inglese: clone sparse di `geometor/haeckel` (`en/` 109 `.rst` + LICENSE +
  README) → `data/en_geometor/`; `parse_en.py` → `en_plates.json` (100 tavole,
  1105 blocchi figura; 62 e 92 senza figure nella fonte EN come nel tedesco) e
  `en_extra.json` (preface, 8 supplementi, 4 tabelle `list-table` → HTML).
- Sito: tab DE/EN per tavola (100/100), 9 pagine `supplemento/en/*.html`,
  ricerca bilingue (campo `e`), footer con attribuzione MIT e fonte OCR;
  verifiche HTTP 200 su 9 URL campione, link 1859/0 rotti; `README` aggiornato.
- Licenze/attribuzione: Tesseract + tessdata Apache-2.0; testo tedesco: OCR
  nostro su facsimile pubblico dominio (non riletto a mano); traduzione EN
  MIT © 2026 phiarchitect (geometor/haeckel), da attribuire.

### Pendenti dopo fase 7
1. T17: ri-OCR con lo stesso motore (pagine Smithsonian n=90–91) e QA layout a
   colonne; residui OCR su parole isolate (es. nomi propri).
2. QA flag e classi ambigue [15,35,97]; deploy + decisione pubblicazione.

---

## Fase 8 — italiano automatico, QA e Netlify (2026-12-20)

- API provate per la traduzione: Xiaomi MiMo 429 «quota exhausted»; crowllm
  grok-4.7:free 503 model_not_found; OpenRouter free (`z-ai/glm-5.3:free` ok ma
  ~50 s per 1,2k char con reasoning, altri 429/400/truncation) → scelto
  **Gemini flash-lite** (`gemini-flash-lite-latest` via `GOOGLE_API_KEY` di
  `~/.hermes/.env`, ~2,5 s/600 char senza reasoning), fallback `deepseek-chat`.
- `translate_it.py` (3 modalità): `plates` = payload JSON {cls, paras, figs}
  per tavola con validazione dei conteggi e file `data/it_geometor/plates/NNN.json`;
  `supplement` = tokenizzatore RST (righe strutturali invariate, literal a
  blocchi, sottolineature dei titoli riallineate, celle `list-table` come
  literal) + verifica conteggi h2/h3/table/tr/li contro l'HTML inglese;
  `assemble` → `data/it_geometor/it_plates.json` (100 tavole, 1103 figure) e
  `it_extra.json` (prefazione + 8 sezioni). Traduzione **automatica non
  ufficiale**, dichiarata nel sito.
- QA: T17 ri-OCR con lo stesso motore (coordinate in px riportate in punti
  scala 720/W: threshold colonne coerenti; 14 gruppi figura, 4 938 char) →
  OCR2 su 100/100 voci. `finalize_corpus.py`: classi di grandezza canoniche
  («III II»→«II, III», «I—IV»→«I–IV»; 18 tavole multiclasse, nessuna
  ambigua/senza classe), `flags` vuoti (storici in `flags_storici`: 26/19/4/2),
  `stats.json`: 1 089 figure, 334 paragrafi, 612 125 char, fonti 100 OCR2,
  italiano 100 tavole / 1 103 figure.
- Sito: tab DE/EN/IT su tutte le tavole, `supplemento/en/*.html` e
  `supplemento/it/*.html` (9+9), ricerca trilingue (campi e/i), link 1931/0.
- Netlify: `netlify.toml`, sito `kunstformen-der-natur-haeckel` creato via CLI
  (`siteId 3ba3ef03-658f-44b0-9dcf-3676f1b373d0`), deploy prod
  `6b281c8c83fc3d532c36f107` con `--dir site --no-build` (il build CLI locale
  fallisce: python del venv Hermes senza pip; in cloud `pip install` ok).
  Il team ha `account_sso_login_context: all`: il sito risponde 401 e
  `updateSite` API non cambia `sso_login_context` (read-only) → serve il
  toggle in UI (il sito Traina ha `non_production`). GitHub Pages resta il
  sito pubblico.

### Pendenti dopo fase 8
1. Netlify: toggle Visitor access/SSO in UI (o scollegare); altrimenti usare
   GitHub Pages.
2. Eventuale rilettura umana della traduzione italiana (ora automatica).

---

## Fase 9 — ritiro italiano, licenza CC0, banner/crediti/link repo, check finale (2026-12-20)

- Verifica versione italiana: esiste solo l'edizione UTET 1900–1901 *Forme
  artistiche della natura* (trad. Daniele Rosa, in-folio, 50 tavole sciolte;
  prima serie), nessuna digitalizzazione open (Internet Archive, Google Books,
  HathiTrust, Internet Culturale, Wikisource, LiberLibre: zero); `z-lib.sk`
  dietro anti-bot DiamWall (HTTP 517/Access Denied da cloud e locale);
  Anna's Archive irraggiungibile e chiuso (notizie dic. 2026). Traduzione
  automatica giudicata scadente dal proprietario → **rimossa**.
- Rimozione: eliminati `translate_it.py`, `data/it_geometor/` (100+2 file),
  `site/supplemento/it/`; `build_site.py` tornato a DE/EN (tab, ricerca,
  Supplemento), `finalize_corpus.py` senza blocco italiano, stats senza voce
  italiano; pulizia automatica della cartella stale in build.
- Licenze: dati/trascrizione/sito da CC BY 4.0 a **CC0 1.0** (dedica nel
  `CORPUS-LICENSE.md`); codice MIT; EN MIT © 2026 phiarchitect invariata;
  nuovo `data/README-LICENZE.md` copiato in `site/data/` con `LICENZE.md`,
  `LICENSE_MIT.txt`, `LICENSE_geometor_haeckel_MIT.txt` e link agli stessi
  dataset (`voci_ocr2.jsonl`, `supplemento_ocr2.jsonl`, `en_plates.json`).
- Banner e crediti: nuovo blocco banner in home (titolo, sottotitolo DE/EN,
  crediti «Alessio Tartaro», badge licenze, link repo GitHub) e footer con
  crediti/licenze/repo; link «GitHub» in header su tutte le pagine; README
  aggiornato con autore, repo, licenze CC0.
- Check complessivo (`checks/check_all.py`): 100/100 voci (1–100), 100
  facsimile, 1 089 figure, 334 paragrafi, 612 125 caratteri, 0 senza classe,
  0 senza pagina tavola; EN 100/100 (1 103 blocchi figura) + 9 pagine
  supplemento/en; 0 riferimenti italiani residui nel sito; link interni 0
  rotti; HTTP 200 su pagine campione (indice, tavole 01/17/62/91, supplemento
  p163, en/tables, cerca).
- Deploy: commit e push su `main`; workflow Pages rieseguito; Netlify
  rideployato (`--no-build`). Pendente: toggle SSO Netlify.

## Fase 10 — Facsimile Tafel 17 / Porpema (2026-12-21)

- Premessa verificata: il Pages live serviva ancora `tavola/17.html` con
  `noimg` «tavola non presente nel facsimile UNC» e `/img/tavole/17.jpg` 404,
  benché il sorgente avesse già `pagina_tavola.fonte=smithsonian`. Causa:
  `build_site.do_images()` legge `pagina_tavola.img_src`, assente sul record
  T17; `site/` è gitignored, quindi i build CI non potevano ricreare l'immagine.
- Fonte: scansione Smithsonian Libraries / BHL, Internet Archive
  `KunstformenderN00Haec` (foglio BookReader 92), titolo BHL DOI
  `10.5962/bhl.title.102214` (verificato via Crossref); pubblico dominio
  (Haeckel † 1919). Pagina assente nella copia UNC usata per le altre tavole.
- File: `data/recuperi/raw/tavola_17.jpg` derivato dall'originale tracciato
  1844×2634 → 1280×1828, 452 943 B, JPEG q82 (stessa larghezza delle tavole
  16/18; nessun upscale, ritaglio o filtro); grezzo sorgente intatto.
- Dati: `pagina_tavola.img_src` e campo `provenienza.facsimile` su T17 in
  `voci.jsonl` e `voci_ocr2.jsonl`; `build_site.py` rende la riga di
  provenienza; aggiornate `CORPUS-LICENSE.md` e `data/README-LICENZE.md`.
  Prosa e didascalie non toccate.
- QA: build da `site/` pulito → 100 tavole + 51 fogli; `checks/check_all.py`
  TUTTO OK; 0 note di assenza nel generato; scheda 17 con `<img>` e
  provenienza, indice con thumbnail; immagine verificata visivamente come
  Tafel 17 — Porpema (Fig. 1–12; non 7 né 26).
- Separato, non toccato: l'OCR DE della 17 resta visibilmente corrotto
  («Desselfiere», «Prdnung») — task di rilettura a parte.








