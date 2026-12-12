# 0053 -- Il cielo del catalogo, scritto dal giro

**Stato:** in vigore; accettata, 8/12/2026 (passo 44.3, C1-C3). Contratto: `planner.md`, "Trova" e "Stanotte
e l'anno"; regola: CLAUDE.md, "Una lettura non calcola".

## Contesto

Il Planner cerca e ordina su **tutto il catalogo** (circa 12 300 oggetti con gli aggiunti), non
sull'archivio: per ogni oggetto servono le ore visibili stanotte per ogni scelta dei Criteri
(altezza, verso, Luna per banda), il punto piu' alto, la culminazione, la Luna, i 12 mesi e i mesi
buoni. Calcolarli alla lettura vuol dire secondi per ogni gesto, e una lettura non calcola. Il
calcolo di un oggetto alla volta (`target_night`, Skyfield) per tutto il catalogo costa minuti.

## Decisione

- **Chi scrive**: `spine/catalog_sky.py`, chiamato dal giro di fondo dell'app ogni minuto
  (`api/app.py`, `_catalog_step`), mai all'avvio ne' dentro un gesto. Riscrive solo cio' che e'
  vecchio: ogni parte porta la sua **base** (versione del calcolo, notte o anno, sito di casa,
  soglie che la toccano, versione del catalogo e oggetti aggiunti); base uguale, niente lavoro.
  Senza sito di casa o senza fuso le tabelle si svuotano.
- **Cosa scrive**: `catalog_sky`, matrici compresse con gli oggetti sull'ultimo asse -- minuti
  visibili per banda della Luna (piu' «non conta») × verso (tutti e 8 settori di 45° da nord) ×
  altezza (0-80° a passi di 5°, piu' quella delle Impostazioni), la traccia a 15 minuti con
  l'orizzonte, la finestra per altezza, i 12 mesi (il 15 di ogni mese, buio astronomico, Luna non
  contata, come `project_seasons`), i mesi buoni e la stagione; `catalog_tonight`, una riga per
  oggetto: punto piu' alto nel buio, culminazione col Sole sotto l'orizzonte, Luna a mezzanotte e
  la regola di ogni banda (ADR 0034).
- **Come**: `ephemeris/many.py`, tutti gli oggetti in un passaggio (una rotazione ICRS -> orizzonte
  per istante, piu' l'aberrazione), entro 1″ da Skyfield `observe(Star).apparent()`; misurato
  0,17″. Il catalogo intero in circa 12 s, 6,5 MB.
- **Chi legge**: lista, ricerca e scheda dell'oggetto (`GET /planner/list`, `/planner/search`,
  `/planner/object/{key}`) leggono e basta: 0,3 s per una lista sul catalogo vero. Con le soglie
  cambiate e le righe non ancora riscritte la risposta lo dice (`stale`) e la pagina rilegge.

## Conseguenze

- Dopo un cambio di sito o di soglie le ore del Planner arrivano entro il giro dopo (un minuto piu'
  il calcolo); la pagina dice «Soglie cambiate: le ore si stanno riscrivendo.».
- Il primo avvio senza cielo scritto: «Il cielo di stanotte è in preparazione».
- Le ore della lista per un oggetto sono quelle di `target_night` sullo stesso oggetto (test
  `test_catalog_sky.py`); un numero calcolato in un modo nuovo alza `VERSION` e riscrive tutto.
- Solo il sito di casa ha il cielo del catalogo: per un altro sito la scheda rimanda a
  Impostazioni › Siti («Un altro sito»), e un oggetto che da casa non sale si salva lo stesso.
