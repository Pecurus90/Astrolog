# 0030 -- Il metodo della pipeline: un passo alla volta, provato sul vero

**Stato:** in vigore in parte; accettata, 22/10/2026 (Marco). Vale per la pipeline rifatta da zero (`docs/piano.json`).
Senza la vecchia non valgono la porta fra le due, "la vecchia cede gli stadi" e `tools/confronto_frame.py` (mai scritto); "posa" sotto e' il frame (glossario).
Superata in parte da ADR 0040: tappa 5, un revisore, due su diff grandi, scelti dall'agente.
Taglio fatto al passo 40.11 (30/11/2026): il worker vecchio e' tolto, il lavoro dell'utente gira sul thread di Behind; `frame_stages` e `copy_of` restano (perche' in docs/domini/spina.md, "La spina e' un grafo", e spina-normalize.md, "La copia calibrata non raddoppia le ore").

## Contesto

La mappa della parte 1 e' stata decisa prima di guardare i file: il censimento dell'archivio di
Marco ne ha smentito dei pezzi (cartella principale collegata a un altro disco, snapshot di N.I.N.A.
scritto LIGHT, CALSTAT attribuita a SBIG per errore). Tre revisori a contesto fresco hanno trovato
difetti che un revisore solo non vedeva. Rifare da zero rischia di perdere cio' che il codice di
oggi fa gia' bene, e di lasciare Marco senza niente da guardare.

## Decisione

Ogni passo della pipeline nuova segue sette tappe, in ordine:

1. **Una mappa piccola del passo**, verificata sui file veri (corpus e archivio di Marco, sola
   lettura). La mappa generale resta direzione, non contratto.
2. **Le decisioni di Marco**, solo quelle del passo e solo di prodotto (ADR 0040), a scelta multipla.
3. **Test sugli header veri, visti rossi, poi il codice**, in `backend/astrolog/pipeline/`.
4. **Confronto con la pipeline di oggi** sullo stesso archivio: ogni differenza ha un perche' (il
   vecchio sbagliava, o si ripara il nuovo prima del commit). La lista delle differenze e' cio'
   che Marco guarda quando il passo non ha una pagina.
5. **Revisione a contesto fresco**: per un passo del cuore, tre agenti con modelli diversi (due
   progettano prima senza vedere il codice, uno lo attacca), sei quesiti: copre tutti i casi? e'
   snello? decisioni giuste? logica giusta? codice giusto e snello? tutte le variabili? Per un
   passo piccolo un revisore; quale dei due si chiede a Marco. (superata: vedi 0040)
6. **Mappa aggiornata e commit** nello stesso giro: la mappa dice cio' che il codice fa, e la
   mappa grafica mostra a Marco lo stato di ogni mattone (fatto, in corso, da fare).
7. **Si porta solo cio' che si usa**; cio' che resta senza uso, o doppio, si toglie.

Si leggono solo i file di N.I.N.A. e ASIAIR (ADR 0029), di loro tutte le chiavi.

## Conseguenze

- Un errore si vede nel passo che lo crea, non a pipeline finita.
- La pipeline vecchia si cancella a pezzi (Marco, 25/11/2026, passo 40): ogni fetta del 40 toglie
  lo stadio vecchio che sostituisce, dopo il confronto delle risposte API delle pagine contro il tag
  `prima-del-40` su una copia dell'archivio, alla chiusura di ogni fetta; ogni differenza ha un
  perche' scritto. La vecchia intera resta solo nel tag. Il banco (passo 40.2):
  `tools/confronto_pagine.py` costruisce la copia col codice del tag (worktree) e con HEAD,
  esporta le pagine e le confronta; le prove riempiono l'archivio da `backend/tests/porta.py`.
  Una fetta che cambia chi scrive `frames` confronta anche i frame, uno per uno per file, sull'archivio
  di prova intero (`tools/confronto_frame.py`: scansione e normalize, niente solver). Il thread resta quello di `Behind`: e' la
  vecchia che cede gli stadi, mai la nuova che entra nel worker dell'utente.
- Costo: tre revisioni per passo del cuore (ordine di ore, non giorni). (superata: vedi 0040)
- **Identita' della posa** (Marco, 22/10/2026, secondo audit): camera, inizio UTC normalizzato,
  dimensioni e durata dall'header (`pipeline/fingerprint.py`); i pixel solo se ne manca uno, o se
  l'inizio non ha la frazione di secondo (frame brevi nello stesso secondo; archivio: mai). Un
  `.fits` e la sua copia fpack sono la stessa posa (con la frazione); ogni file si apre una volta.
  Rischi accettati: due camere gemelle sincronizzate al millisecondo; senza frazione, la copia
  fpack conta come seconda posa. Sull'archivio di prova: stessi 15.226 frame.
- **Scheda della posa** (Marco, 25/11/2026, passo 36, scelta a schermo): fra i file di una posa
  vale quello presente visto per primo (`arrived_scan_id`, poi l'ordine di lettura del giro); un
  `.fz` solo senza file semplice (fpack copia l'header). La scrive la scansione in
  `pipeline_frames.card_file_id` (`pipeline/frame_card.py`), a ogni lotto e alla chiusura dopo
  gli spostamenti: lo spostato tiene scheda, misura, soluzione e SQM; un file che lascia la posa
  (sparito, riscritto) la passa alla copia e la posa si rimisura (cielo e SQM in cascata: sito,
  ora, esposizione erano della scheda vecchia); la soluzione resta, dipende dai pixel. Misura e
  solve leggono prima il file della scheda; una copia solo se quello non si legge, e i fatti sono
  della copia letta. Bias e offset contano i frame per scheda, non i file. Costo accettato: una
  copia in un'altra radice puo' essere misurata prima della scheda (Issue #108).
- **Cartella nascosta dopo** (Marco, 22/10/2026, secondo audit): non si cammina e i suoi frame non
  si giudicano, come una cartella che non risponde; la vecchia li dava "non trovati". Il cestino
  resta "sparito": un file cestinato cambia percorso. Un FITS nascosto (punto, attributo) resta
  fuori come le cartelle, detto nella ricevuta (Marco, 23/10/2026, quinto audit).
- **Altro disco sotto la radice** (Marco, 22/10/2026, audit 4): stessa lettera o rimontaggio con
  un altro volume: si giudica sempre e la ricevuta lo segna (`volume_changed`). Il disco sbagliato
  mostra i frame spariti, che tornano col disco giusto; mai una radice muta per sempre.
- **Coda del float32**: la pipeline nuova la toglie solo se il numero e' un float32
  (`pipeline/values.py`, `_without_float32_tail`); la vecchia arrotondava a 7 cifre (uscita al
  passo 40.4). Differenza voluta: un double vero resta com'e'.
- **Dietro le quinte** (Marco, 26/10/2026, passo 24): dopo ogni scansione dell'app la nuova legge
  e risolve le stesse cartelle (`pipeline/run.py` `Behind`, un thread suo, mai il worker
  dell'utente), mai a schermo; lo Stop e la chiusura uccidono i suoi ASTAP e fermano la lettura
  fra due lotti. Una porta sola fra le due, dichiarata nel contratto di import.
- **Il cielo del sito, senza porte nuove** (Marco, 5/11/2026, passo 27: "voglio sia pulito"): la
  regola "a quale sito va un posto" sta sotto tutte e due (`site_of.py`, strato suo sopra il fondo); le
  scritture della vecchia che la cambiano (siti, risposte sulle coordinate, backup) chiedono il
  ricalcolo a `Behind.refresh_sky` dalla porta che c'e'; la pagina legge `site_sky_measures`
  come ogni tabella. E' il primo dato della nuova che arriva a schermo, e oggi tace (passo 40).
- **Astropy fuori dalla nuova, una porta** (Marco, 4/11/2026, passo 26.54): header, pixel e
  coordinate si fanno senza astropy (lettore nostro, erfa); Luna e Sole sul frame vengono dalle
  effemeridi dell'app (`ephemeris/frames.py`), una chiamata per sito: una casa sola per la Luna.
  Misura sulle 205 copie del banco (4/11/2026): valori identici ad astropy (10424 chiavi, pixel
  al bit, metriche uguali; precessione entro 1e-10"); header 0,09 ms contro 0,29, precessione
  0,02 ms contro 0,61; pixel 103 ms contro 58 (piu' lenti, al 26.57). Compressi: zero file.
