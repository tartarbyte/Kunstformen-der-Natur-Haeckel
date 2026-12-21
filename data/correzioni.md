# Correzioni nomi OCR — Kunstformen der Natur

Data: 2026-12-21

Audit completo: 100/100 titoli di tavola confrontati con la fonte.
Fonte di controllo: indice tavole dell'edizione 1899–1904 (Internet Archive djvu / Wikimedia Commons naming / catalogo Antiquariat Wulf, riproduzione 1904).
In caso di divergenza vince il facsimile usato dal sito (UNC/Smithsonian). Nessun nome modernizzato alla tassonomia attuale.

## Correzioni applicate (11)

| Tafel | Prima (OCR) | Dopo (corretto) | Fonte |
|---:|---|---|---|
| 2 | Crlobigerina | Globigerina | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 39 | G-orgonia | Gorgonia | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 46 | Gremmaria | Gemmaria | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 47 | Linmlus | Limulus | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 63 | Dictyopliora | Dictyophora | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 70 | Astropliyton | Astrophyton | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 84 | Navioula | Navicula | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 85 | Oynthia | Cynthia | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 91 | Astrospbaera | Astrosphaera | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 92 | Alsophiia | Alsophila | IA djvu / catalogo Wulf / nome tavola nel facsimile |
| 96 | SabeUa | Sabella | IA djvu / catalogo Wulf / nome tavola nel facsimile |

## Nomi verificati come corretti (nessuna modifica)

Gli altri 89 nomi su 100 sono stati confrontati e non richiedono correzione.
In particolare, confermati corretti (sembrano errori OCR ma sono grafie Haeckel 1899–1904):
Porpema (17), Linantha (18), Carmaris (26), Toreuma (28), Discolabe (37), Sporadipus (50), Strobalia (59), Bassia (77), Callocystis (90), Placocystis (95).

## Dubbi / non toccati

- Nessun dubbio sui 100 nomi di genere/titolo tavola.
- Tafel 85: `riga_testa` originale conteneva "Tafel 55. Cynthia." (numero tavola OCR errato, nome corretto). Il token del nome è stato corretto; la riga resta come da OCR (non è un nome di genere da normalizzare). Segnalato, non toccato oltre il nome.
- Supplemento `elenco_tavole` (foglio 121): corretti anche i token OCR `Gforgonia` (39), `G-emmaria` (46), `Alsoplnla` (92) nei campi strutturati; stessi criteri della tabella principale.
- Nomi di gruppo/classe nelle schede: nessuna correzione automatica applicata (molte forme sono OCR rumoroso ma non sicuro senza facsimile riga-per-riga); da rivedere in un pass dedicato se necessario.

## Campi modificati

Per le 11 voci corrette in `voci_ocr2.jsonl` / `voci.jsonl` (e copie upstream pilot/vol2): `titolo`, `titolo_testo`, token nome in `riga_testa`/OCR header dove presente; aggiunto `nome_ocr` con la forma originale. `titolo_tavola`/`testo_integrale`/blocchi OCR raw non usati come titolo del sito sono stati aggiornati solo dove contenevano il token errato nel nome; la forma originale resta in `nome_ocr` e negli artefatti raw djvu/log (provenance).

## Provenance (non riscritto)

Gli artefatti raw scaricati e i log di parsing storici conservano le stringhe OCR originali per provenienza: `data/pilot/raw/*_djvu.txt`, `data/vol2/raw/*_djvu.txt`, `data/t17/raw/*_djvu.txt`, `logs/*.log`. Le copie strutturate usate dal sito/dataset sono corrette.
