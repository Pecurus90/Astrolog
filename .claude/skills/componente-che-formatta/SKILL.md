---
name: componente-che-formatta
description: Usa quando scrivi o modifichi un componente React, un file TSX o un foglio CSS di pagina. Dice che il componente formatta e basta (niente conti, niente stato derivato), che i tipi delle risposte si generano dall'OpenAPI, come il CSS resta a fonte unica, perche' il layout non porta logica (il mobile arriva alla fine), e la trappola del commento chiuso da una glob.
---

# Un componente formatta, e basta

**I dati arrivano fatti, e tipati.** Il componente riceve dall'API cio' che deve mostrare
e lo formatta: numeri con l'helper a fonte unica, testi con `t()`, date nel fuso del sito.
Il frontend e' **TypeScript** e i tipi delle risposte si **generano** dall'OpenAPI del
backend, mai scritti a mano: un campo che l'API non manda non compila, e una rotta che non
esiste nemmeno. Se un tipo scritto a mano sta per nascere, e' il generatore che va
rilanciato. Se
si trova a fare `Math.`, `.reduce(`, `.toFixed(`, un `.sort(` per decidere un ordine di
merito, o una soglia (`if x > 2`), quel conto va in Python e la rotta lo manda fatto
(vedi `rotta-api`). Il revisore cerca esattamente queste forme.

**Niente stato derivato.** Uno `useState` che tiene una copia trasformata dei dati e' una
seconda verita': si deriva al render da cio' che l'API ha mandato, o lo manda l'API. I
dati dell'API stanno in una cache di query (TanStack Query o equivalente): cosi' "nessuna
copia" e' una proprieta' della struttura, non una regola da ricordare.

**Presentazione si', derivazione no** -- e la differenza va detta, altrimenti la regola si
aggira alla prima tabella. **Ammesso**: ordinare una tabella per la colonna cliccata,
filtrare una lista mentre l'utente scrive, aprire/chiudere, paginare -- riordini di cio'
che l'API ha gia' mandato, senza produrre un numero nuovo. **Vietato**: una media, una
somma, un giudizio, una soglia, un "migliore" -- qualunque valore che non esisteva nella
risposta. Il revisore cerca `.sort(`/`.filter(`: se riordinano, passano; se decidono,
no. Nei `.tsx` la macchina non distingue (44.3.2.2.1): `reduce`, `sort`, `toSorted`,
`Math.max/min` e `x / y.length` sono rossi in ogni componente, e anche il riordino ammesso
sta in un file `*Dati.ts` accanto alla pagina, dove si prova coi test.

**Il layout non porta logica.** Il mobile arriva alla fine come **veste**: se un componente
decide *cosa* mostrare in base alla larghezza, quella decisione andra' rifatta. La
larghezza decide *come* si dispone, mai *cosa* c'e'. Un controllo si sceglie per la
natura delle voci, non per lo schermo: elenco a comparsa se vengono dall'archivio,
segmentato solo per voci poche e fisse.

**La pagina nasce semplice**: struttura, testi e dati veri, senza grafica
-- nessun mock da trascrivere, nessun pack di `old/design/`. Una pagina con una tavola di
Claude Design in `handoff/design/` invece la segue, aspetto e funzioni: ricetta `/porta-tavola`.
La veste **non la mette chi costruisce la pagina**: gliela mette la fetta della veste, coi
mattoni del design system, cosi' due pagine sorelle si somigliano perche' condividono i
mattoni e non perche' sono state copiate dallo stesso mock.

**Il design system e' arrivato, e si usa cosi'.** Il foglio sta in
`frontend/src/stili/consegna/astrolog.css` -- token e componenti (classi `al-*`), tutto in
`@layer` -- ed e' la consegna di Claude Design **portata alla lettera**: non si tocca, e
una correzione torna alla fonte, perche' la versione dopo cancellerebbe la nostra. Le guardie
che lo fanno rispettare le elenca `controlli_veste.tutti()`: una classe `al-*` che i fogli non
hanno e' un rosso, cosi' come un avviso che non passa da `Avviso`; e l'impronta del foglio dice
se qualcuno ci ha messo le mani. `tools/purezza.py frontend` dice ogni classe nuda, stile in
linea, copia e testo fuori dalla tavola.

**Il CSS ha una casa sola.** Il desktop veste solo la consegna. Il telefono, fino al passo 48,
porta anche la copia v58 (`stili/vecchio/consegna.css`) e le sue regole
(`stili/vecchio/telefono.css`), fuori dalla purezza (Marco 20/12). Quando si porta una pagina
da `old/`, si porta **il comportamento**, non il CSS.

**Le macchine dell'ordine** (`tools/ordine.py`, elenco che solo si accorcia, 44.3.2.2.1):
`style=` porta solo proprieta' `--x` (ogni altro stile e' una classe del foglio); nessun
foglio nuovo in `src` e nessun import relativo di un foglio fuori dalla consegna (i caratteri
di `@fontsource` sono pacchetti); una classe di
`app.css` che nessun file scrive e' rossa, cosi' una regola con le stesse dichiarazioni (due
o piu') di un'altra; ogni regola di `app.css` ha il suo commento sopra e entra nel catalogo,
e `tools/simili.py` mostra le 5 regole piu' simili a una nuova; un tipo scritto a mano con i
campi di una classe del backend e' rosso; le funzioni stanno nei limiti di ruff
(complessita' 10, parametri 5, istruzioni 50, profondita' 4).

**La trappola del commento.** In CSS `/* .x-* */` chiude il commento **a meta'** (`*/`
nasce dalla glob), e la regola dopo viene scartata in silenzio. Pre-commit lo prende
(`css-glob-comment`); se un selettore "non funziona" senza motivo, e' il primo posto
dove guardare -- misurando il valore calcolato, non leggendo il sorgente.

**Il formato lo da' Prettier** (`frontend/.prettierrc.json`, controllato al commit): un file nuovo o
rifatto dal porting e' formattato; uno ancora in `frontend/.prettierignore` si toglie da li' quando
lo si rifa', e l'elenco non cresce.

**Ogni testo passa da `t()`** e ogni pagina finita si traduce (`testi-per-pagina`). Ogni
elemento azionabile e' raggiungibile da tastiera e ha un nome: la guardia di
accessibilita' lo pretende.

**Cio' che il CSS non fa lo fa il codice**: il bottone che apre un campo ci porta il fuoco; il
dialogo trattiene il fuoco (anello provato col tabulatore) e Esc lo chiude; le frecce fra le
schede con il `tabindex` che segue l'attiva; `aria-expanded` e `aria-selected` che si ribaltano;
il suggerimento che si apre col dito (su iOS toccare un `button` non da' il fuoco); l'avviso
breve sparisce da solo, quello d'allarme mai; il `viewBox` di un grafico dalla larghezza della
colonna. Un punto di riferimento contiene cio' che dice (il piede non sta nel `<nav>`), un elenco
si annuncia come elenco. Dopo una scrittura si usa la risposta: la si scrive nella cache invece di
rileggere, e cio' che il server decide (`is_default`) si legge da li', non si indovina.

```tsx
// NO - un conto e una soglia nel componente
const mean = frames.reduce((a, f) => a + f.fwhm, 0) / frames.length
{mean > 3 ? 'scarso' : 'buono'}

// SI - la rotta ha gia' deciso, il componente scrive; il tipo viene dall'OpenAPI
{t('quality.' + night.verdict)}   // verdict: "good" | "poor" | "unknown"
```
