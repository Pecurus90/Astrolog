# 0059 -- Via la Selezione dei frame: l'app non sceglie, non sposta e non cancella

**Stato:** in vigore; 1/1/2027 (Marco: «toglierla del tutto», passi 46.14 e 46.14.1). Supera ADR 0032 (la zona di
selezione), 0050 (i giudizi di gruppo per frame) e 0051 (l'anteprima del frame); di ADR 0039 toglie eccentricita', segnale
basso e soglie relative fra frame: restano le raffiche per setup.

## Contesto

Marco trovava la pagina troppo complessa. Un principiante e un esperto l'hanno usata su 185 frame pubblici (Pellicano, sei
notti), un terzo ha rifatto i loro rilievi (Issue #188): le soglie di partenza ne scartavano 0, anche un frame fuori fuoco.
La scelta dei frame la fanno gia' i programmi di elaborazione: Siril per FWHM, rotondita', fondo, stelle, in percentuale o <!-- software-ok -->
k-sigma, e a mano dal grafico (documentazione di Siril, *Stacking* e *Plot*, letta l'1/1/2027). <!-- software-ok -->

## Decisione

- Via la pagina, le soglie, la formula, le partenze in Impostazioni, Scarta e Tieni, «scartate», Elimina dal disco, il
  cestino, l'anteprima del frame e cio' che si scriveva solo per lei o per nessuno (giudizi, suggerimenti, note di gruppo).
- **L'app apre i FITS in sola lettura**: non li sposta, non li rinomina, non li cancella, nemmeno su richiesta.
- **Le ore restano giuste** con la domanda sui file spariti (`spina-scan.md`, «Un file che sparisce»): chi cancella i
  frame brutti dal disco risponde Si' una volta per oggetto e le ore escono da ogni pagina. Una colonna sola,
  `frames.set_aside` (`gone`), scritta da `spine/gone_frames.py`.
- Le misure dei frame restano in Notti, Archivio e Statistiche.

## Scartato

- **Ridurla** ai frame rovinati della notte con Scarta e Tieni (la proposta di Claude): la stessa regola dentro la singola
  notte, FWHM larga e poche stelle insieme, prendeva 3 frame su 185 e nessun altro. Marco ha scelto di togliere tutto.
- **Tenerla e ripararla**: otto difetti aperti, e doppia i programmi di elaborazione.

## Conseguenze

- Finche' il file c'e', le ore contano anche un frame rovinato.
- La scansione non scrive piu' le immagini dei frame: meno lavoro e meno disco. La cartella `<database>-anteprime-frame`
  di una versione di prima resta sul disco e si puo' cancellare.
