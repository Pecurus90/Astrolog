# 0051 -- L'anteprima del frame, scritta da chi misura

**Stato:** superato da ADR 0059 (1/1/2027: via con la Selezione dei frame); accettata, 1/12/2026 (passo 40.1); backend costruito nel C5a, pagina nel C5b. Lato,
formato e spazio misurati e scritti qui sotto.

## Contesto

La Selezione dei frame (`docs/domini/selezione.md`, tavola v36.3 §2) mostra l'immagine del frame:
intera, il centro ingrandito, il mosaico 3 × 3 di centro, angoli e bordi, a schermo intero, e la
riproduce come un blink a 0,1 · 0,3 · 0,5 · 1 · 2 s. Lo stretch e' «uguale per tutti» (partenza)
o «per frame». Un FITS e' lineare: senza stretch e' nero. CLAUDE.md: una lettura non calcola.

## Decisione

- **Le scrive chi misura**: la miniatura nasce nello stesso giro che misura il frame (il FITS e'
  gia' aperto, `pipeline/measure.py`); un frame rimasto senza (errore, disco pieno, cartella
  vuotata, versione nuova) lo riprende lo stadio `pipeline/preview_stage.py`, che rilegge i pixel
  un frame alla volta. Lo stato sta nel DB (`pipeline_previews`, versione propria
  `frame_previews.VERSION`, sganciata da quella della misura): la lettura guarda la riga, mai il
  disco, e serve un file e basta.
- **Due miniature gia' stirate per frame**: per frame e «uguale per tutti». La seconda usa la curva
  del frame di riferimento del gruppo (ADR 0050): quello col fondo piu' vicino alla mediana del
  gruppo (tavola). Lo sceglie `selection/rewrite.py` (`selection/reference.py`), solo fra i frame
  misurati con un'anteprima; il riferimento resta finche' il suo fondo sta entro un Qn dalla
  mediana (sotto 10 frame, nessun margine), cosi' un gruppo che cresce di una notte non si rilegge
  intero. La miniatura la riscrive lo stadio a fine giro, o un lavoro chiesto da Elimina e dalle
  risposte di Da confermare; finche' non e' sulla curva voluta la pagina la dice «non ancora».
- **Autostretch** come lo STF (Marco, 1/12/2026): ombre = mediana − 2,8 MADN, MADN = 1,4826 × MAD,
  fondo bersaglio 0,25, mezzitoni dalla funzione di trasferimento MTF(m, x) = ((m − 1) x) /
  ((2m − 1) x − m); luci a 1. **Un canale, una curva** (canali slegati). Fonte: manuale di Siril, <!-- software-ok -->
  `processing/stretching.html`, `autostretch [-linked] [shadowsclip [targetbg]]`: "with different
  parameters for each channel (unlinked) unless -linked is passed", shadowsclip −2,8 e targetbg
  0,25 per partenza; PixInsight, ScreenTransferFunction, link spento: lo STF automatico per canale <!-- software-ok -->
  "to improve the color balance of screen representations". Prova sulla 12P (Canon 700D, grezzo):
  canali legati, fondo verde-ciano; slegati, fondo grigio neutro. I sorgenti GPL non si copiano.
  Unita': x = ADU / massimo del tipo (BITPIX, BSCALE, BZERO), non DATAMAX: la curva del
  riferimento vale sugli altri frame del gruppo. MAD zero: nessuna curva (MTF a 0,5).
- **Camere a colori**: superpixel 2 × 2 dal pattern Bayer (R, media dei due G, B), lo stesso di
  `pipeline/stars.py` (`_channels`). Pattern e offset dall'header come lo legge gia' la misura.
  Matrice non R G B (CYGM): nessuna anteprima, col perche'.
- **Verso**: ROWORDER 'TOP-DOWN' (lo scrivono N.I.N.A. e PixInsight: copia 41, 87 frame su 87) si <!-- software-ok -->
  mostra com'e'; senza, o 'BOTTOM-UP', dal basso, come lo disegna un visualizzatore FITS.
- **Centro e 3 × 3**: nove ritagli 600 × 400 px al 100 % (del superpixel sui frame a colori: 1200 × 800 pixel del sensore) in un foglio solo 1800 × 1200 (un terzo
  del lato se il frame e' piccolo); il centro e' il ritaglio di mezzo, la pagina lo ingrandisce.
  **Solo con lo stretch per frame** (Marco, 1/12/2026): con quello uguale cambia solo il fondo, che
  l'immagine intera gia' mostra.
- **Blink**: le stesse miniature, in fila; la velocita' la sceglie la pagina.
- **Dove**: cartella `<nome del DB>-anteprime-frame` accanto al database, per impronta del frame e
  versione; mai accanto ai FITS. Si rifanno da sole (principio 3): lo stadio guarda se i file
  delle righe scritte ci sono ancora, e chi li ha persi (cartella svuotata) si rifa'. Sotto 1 GiB
  libero sul volume non si scrive: prima il DB. Pulizia (`frame_previews.sweep`) solo dopo un
  gesto che cancella (il lavoro chiesto da Elimina) e dopo una versione nuova (lo stadio): via i
  file senza riga alla versione corrente o senza un file presente del frame (l'eliminato), le
  versioni vecchie, i `.tmp` rimasti; mai a ogni giro.
- **Senza anteprima, mai**: file compresso (.fz), matrice non R G B, pixel non supportati (come
  le Misure, #141), file illeggibile, file non trovato: la riga lo dice con un codice, la pagina col testo (R3 del passo 40.1).

## Misure (copia 41, 87 frame, 1/12/2026)

- WebP qualita' 80: miniatura a 1200 px di lato lungo 26 KB in media (JPEG 85: 99 KB); foglio 3 × 3
  528 KB. Per frame: tre file, circa 0,58 MB; 0,58 GB ogni 1000 frame.
- Lettura e curva 0,16 s, resa e codifica 0,7 s per frame, sul thread della misura.
- Copia 40 (162 frame; 125 light letti in 5 gruppi, ATR2600M mono e Poseidon-C a colori; i 37 della
  Canon riscritti da un altro programma la scansione li salta): 125 anteprime e 125
  «uguale per tutti» al primo giro, 97 MB (0,78 MB per frame); giro intero 491 s contro i circa
  480 s di prima (passo 40.2).

## Conseguenze

- Un frame misurato prima del C5 prende l'anteprima dallo stadio al primo giro, senza essere
  rimisurato.
- Il riferimento che esce dal margine fa rileggere il gruppo intero per la miniatura «uguale per
  tutti»: un FITS per frame.
- Una radice che contiene la cartella dei dati vedrebbe i WebP: va esclusa dal cammino delle radici
  come fa gia' il Docker (da fare, non in questo passo).
