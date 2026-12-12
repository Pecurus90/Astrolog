---
description: Ricetta costruire - una funzionalita' nuova dal piano al commit. Una revisione, una verifica delle correzioni, un audit che esegue, controlli.
argument-hint: [cosa vuoi]
---

**Lavoro:** $ARGUMENTS

Regole comuni in ADR 0015 e ADR 0040. Passi:

1. **Ricognizione**: da 2 a 4 `esploratore` in parallelo, ognuno con obiettivo, formato e confini
   scritti (codice e `old/`, decisioni, documentazione esterna, convenzioni con la fonte). Le
   misure sul vero le fa la sessione principale, su copie. Cosa esiste e si riusa.
2. **Domande a Marco** solo di prodotto: a scelta multipla, consigliata in cima.
3. **Piano scritto** solo se il lavoro tocca piu' file o l'approccio e' incerto: se il diff si dice
   in una frase, niente piano. Ogni punto: Contesto / Obiettivo / Fuori perimetro / Prova finale /
   `mode` (`logica` = scrivo io; `meccanico` = `sviluppatore`) e `surface` se cambia lo schermo.
4. **Controllo dell'ordine**, prima del codice: in `docs/catalogo-codice.md` si cercano le parole
   del compito, e la voce (funzione, componente, costante, classe, tipo) che fa gia' cio' che serve si usa;
   `python tools/ordine.py` verde in partenza, e il piano non aggiunge voci al suo elenco.
5. **Un verificatore** a contesto fresco, con tre domande (logica, fattibilita', attacco), solo se
   il piano tocca una convenzione o piu' di un dominio. Piano riscritto coi rilievi.
6. **Se `logica`, costruisco io**: test visti rossi, codice, documenti nello stesso diff (guida
   utente, contratto in `docs/domini/`, ADR, schema). Ogni voce nuova con la sua descrizione,
   poi `python tools/catalogo_codice.py --scrivi`. File nuovi: `git add -N`.
7. **Workflow `costruisci`** con `args: {task, plan, mode, surface, answers}`; il revisore lancia
   `python tools/simili.py` e risponde per ogni simile (`diversa` col perche', o `si usa`). Esiti:
   - `done`: al punto 8.
   - `question`: a Marco come al punto 2, poi si rilancia con la risposta in `answers`.
   - `stopped` (anche `where: similar`, simili senza risposta), `checks_failing`, `failed`: si
     dice a Marco cosa resta aperto e dove. Niente commit.
8. **Riassunto**, cinque righe: apre con *cosa funziona ora e prima no*; poi rilievi corretti,
   rifiutati (col perche'), `parked` e simili con la risposta, elencati una volta.
9. Se `surface`: **Marco guarda la fetta a schermo** prima del commit.
10. **Commit e push automatici**: le risposte `similar` del workflow, una riga per coppia, in
   `tools/simili_risposte.txt` (senza, l'hook `similar-answered` ferma il commit in ogni ricetta);
   `git status`, `git add <file uno per uno>`,
   `git commit -m "feat: <una riga ASCII>"`, `git push origin main`. **Fatto quando la CI su
   GitHub e' verde**: si segue con `gh run watch`; se fallisce, il lavoro non e' chiuso.
11. **Mutanti del diff** (ADR 0054 punto 2): il lavoro `mutanti delle funzioni cambiate` della CI
   e' parte del giro di revisione. Un sopravvissuto si uccide con un test (`test: ...`), o si
   scrive in `tools/mutanti_equivalenti.txt` con l'hash stampato e il perche'. Esclusi per
   regola, senza riga: stringhe di log, funzioni decorate, `# pragma: no mutate`.
