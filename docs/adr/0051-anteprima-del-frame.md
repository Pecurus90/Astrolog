# 0051 -- L'anteprima del frame, scritta da chi misura

**Stato:** accettata, 1/12/2026 (passo 40.1). Si costruisce nel commit C5 del passo; lato, formato
e spazio si misurano sulla copia di 162 frame prima di fissarli, e si scrivono qui.

## Contesto

La Selezione dei frame (`docs/domini/selezione.md`, tavola v36.3 §2) mostra l'immagine del frame:
intera, il centro ingrandito, il mosaico 3 × 3 di centro, angoli e bordi, a schermo intero, e la
riproduce come un blink a 0,1 · 0,3 · 0,5 · 1 · 2 s. Lo stretch e' «uguale per tutti» (partenza)
o «per frame». Un FITS e' lineare: senza stretch e' nero. CLAUDE.md: una lettura non calcola.

## Decisione

- **Le scrive chi misura**: la miniatura nasce nello stesso giro che misura il frame (il FITS e'
  gia' aperto); la lettura serve un file e basta, nessuna statistica, nessuna curva in lettura.
- **Due miniature gia' stirate per frame**: per frame e «uguale per tutti». La seconda usa la curva
  del frame di riferimento del gruppo (ADR 0050): quello col fondo piu' vicino alla mediana del
  gruppo (tavola). Quando il riferimento cambia, chi scrive il gruppo le riscrive.
- **Autostretch**: ombre = mediana − 2,8 MADN, MADN = 1,4826 × MAD, fondo bersaglio 0,25, mezzitoni
  dalla funzione di trasferimento MTF(m, x) = ((m − 1) x) / ((2m − 1) x − m); luci a 1. Fonte:
  Siril `src/filters/mtf.c` (`AS_DEFAULT_SHADOWS_CLIPPING -2.80`, `AS_DEFAULT_TARGET_BACKGROUND <!-- software-ok -->
  0.25`, `MAD_NORM 1.4826`) e KStars `fitsviewer/stretch.cpp`, entrambi GPL: si cita la regola, <!-- software-ok -->
  non si copia il codice. La pagina pubblica dello ScreenTransferFunction di PixInsight (copia <!-- software-ok -->
  archiviata del 2024) da' −1,25 come partenza delle ombre: per il −2,8 non e' la fonte.
- **Camere a colori**: superpixel 2 × 2 dal pattern Bayer (R, media dei due G, B), lo stesso di
  `pipeline/stars.py` (`_channels`) e `pipeline/sqm.py` (`superpixel`); stretch sui tre canali
  legati. Pattern e offset dall'header come lo legge gia' la misura.
- **Centro e 3 × 3** (Siril, Aberration Inspector: "a 3x3 mosaic of the image center, corners and <!-- software-ok -->
  edges"): ritagli al 100 % scritti anche loro, con la stessa curva della miniatura.
- **Blink**: le stesse miniature, in fila; la velocita' la sceglie la pagina.
- **Dove**: file nella cartella dei dati dell'app, per impronta del frame e versione della curva;
  mai accanto ai FITS. Si rifanno da soli: il database e la cache si ricreano (principio 3).

## Conseguenze

- Spazio su disco per frame: due miniature e nove ritagli. Il lato (proposta della tavola 1200 px)
  e il formato (JPEG o WebP) si fissano dopo la misura; finche' non ci sono, la pagina mostra lo
  stato «L'anteprima del frame arriva dopo: per ora le sole misure» (v63 2.6).
- Un frame misurato prima del C5 non ha miniatura: la prende al prossimo giro (una nuova versione
  della misura, come al passo 40.12).
- Il frame che diventa riferimento del gruppo fa riscrivere le miniature «uguale per tutti» del
  gruppo: costo da misurare sul gruppo piu' grande della copia.
