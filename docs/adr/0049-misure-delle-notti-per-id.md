# 0049 -- Le misure delle notti per id, il ponte per file tolto

**Stato:** in vigore; accettata, 29/11/2026 (passo 40.9). Supera ADR 0045 nel ponte, che lo prevedeva: "il ponte e le
sue tabelle si tolgono con la vecchia".

## Contesto

ADR 0045 legava un frame della spina al frame della nuova passando per cartella e percorso del
file, in una tabella riscritta a ogni giro (`night_measure_frames`). Dal passo 40.4 un frame e' il
frame della nuova (`frames.id` = `pipeline_frames.id`): la tabella ripeteva l'id, e diceva solo
se il frame ha ancora un file presente da cui prendere le misure, o perche' non le avra' mai.

## Decisione

- **Niente ponte.** La tabella `night_measure_frames` esce dallo schema. Un frame presta le misure
  del frame della nuova col suo stesso id finche' ha un file presente non rotto; con soli file
  rotti presenti non sara' misurato finche' il file non cambia (non e' "misura in corso"); senza
  file presenti aspetta. La regola e' un frammento SQL in `night_measures.py` (una casa), che
  scrittore e lettori usano per id, sull'indice dei file per frame: una ricerca per riga, non un
  conto sull'archivio (lo verifica un test sul piano della query).
- **I totali restano scritti.** `night_measures`, `night_measure_groups`, `object_measures`,
  `object_measure_groups`, `camera_offsets`: li riscrive `night_measures.rebuild` alle stesse tre
  porte di ADR 0045 (fine del giro della nuova, fine di `group`, bias di una camera). Le misure
  arrivano dopo il giro di `group`, per questo le porte restano tre. La pagina legge le righe e i
  frame uno per uno, non calcola (ADR 0047, 0048).
- Il resto di ADR 0045 vale: notte, oggetto e filtro della spina; frame contati come la pagina
  Notti; quartili, andamento, tessere.

## Conseguenze

- Le risposte di `GET /nights/{id}/measures` e dell'Archivio sono le stesse di prima: confrontate
  sulla copia di 162 frame del banco del passaggio, contro il database del passo 40.8.
- Una tabella in meno da riscrivere a ogni giro.
