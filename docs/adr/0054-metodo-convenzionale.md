# 0054 -- Il metodo convenzionale: cancelli come negli studi

**Stato:** in vigore; accettata, 12/12/2026 (Marco: "lavorare come uno studio serio di
programmazione, adottare i metodi convenzionali dove si puo'"; scelta "Cancelli convenzionali").
Supera in parte ADR 0040 (la mutazione bloccante sul punteggio, la Nightly nella regola 2 "prima
il rosso", il congelamento del metodo) e ADR
0001 (mutazione).

## Contesto

La Nightly di mutazione era rossa 21 notti su 30 (Issue #148): il punteggio di tutto il progetto
sotto un riferimento fermava il piano, e "prima il rosso" chiedeva circa 770 mutanti uccisi nella
sola parte `rest`, molti equivalenti (maiuscole SQL, stringhe di log, codice di altri sistemi).
Misure del 12/12/2026: CI del push mediana 14,9 minuti; 688 commit in 30 giorni, `feat` il 17%.
Marco chiede il metodo di chi lo fa per lavoro, con fonti verificate, non opinioni.

## Decisione

1. **La mutazione su tutto il progetto e' un rapporto, non un cancello.** Google, "Practical
   Mutation Testing at Scale" (Petrovic et al., arXiv 2102.11378): il punteggio globale e'
   "neither concrete nor actionable"; i mutanti si mostrano sul codice cambiato, in revisione.
   Stryker tiene `thresholds.break` a null di fabbrica (stryker-mutator.io, configuration);
   mutmut non ha soglia. La Nightly stampa il punteggio contro `tools/mutation_reference.json`
   (`tools/mutation_shards.py`, `report_score`) e resta rossa solo se il lavoro si rompe (una
   parte che non trova i suoi mutanti, un runner perso).
2. **I mutanti contano sul codice cambiato.** Nelle ricette `/costruisci` e `/ripara` il
   sopravvissuto di una funzione toccata e' un rilievo del giro di revisione, con la sua prova;
   gli equivalenti si scrivono e si lasciano. Esclusi per regola (gli "arid" di Google): stringhe
   di log, codice di un sistema su cui la mutazione non gira (`# pragma: no mutate`, precedente
   `pipeline/capacity.py`), decoratori che agiscono all'import.
3. **La CI del push sta sotto 10 minuti.** Fowler, "Continuous Integration" (martinfowler.com,
   2024: la build del commit in dieci minuti, i controlli lenti in una fase dopo); DORA,
   "Continuous integration" (dora.dev). Cio' che non ci sta va alla notte, che riferisce.
4. **"Prima il rosso" vale per la build del push** (Fowler e DORA: una build rotta si ripara per
   prima). Un rapporto della notte entra nel piano come lavoro, non ferma il piano.
5. **Il debito si paga dove si lavora** (Fowler, bliki "TechnicalDebt"): una zona toccata esce
   pulita; i passi di pulizia gia' nel piano restano, in ordine.
6. **Il metodo si rivede una volta al mese coi numeri** (Scrum Guide 2020, retrospettiva): commit
   per tipo, tempi della CI, notti rosse, rilievi per controllo. Un controllo fatto in casa che
   non ha mai preso un difetto vero si propone a Marco per toglierlo. Il congelamento di ADR 0040
   e' scaduto il 21/11/2026 e non si rinnova.
7. **Il metodo cambia solo con una misura o una fonte citata**, scritta qui accanto al punto.

## Conseguenze

- La Issue #148 si chiude: la notte non e' piu' rossa per il punteggio.
- Tempi della CI sotto 10 minuti e mutanti del diff nelle ricette: lavoro del piano, misurato.
  Fatto nel passo 44.3.2.1.2: i test del backend in tre parti (pytest-split), copertura unita
  dopo; il lavoro `mutanti` della CI muta le funzioni cambiate dall'ultimo push verde
  (`tools/mutanti_diff.py`; Marco 12/12: dopo il push, rosso finche' ucciso o scritto equivalente).
- Restano come prima: piano unico, ADR, ricette, revisore, test prima, push su `main` (un team
  piccolissimo lavora sul tronco: trunkbaseddevelopment.com; DORA, "Trunk-based development").
