# Le idee

Idee di Marco e proposte non ancora decise, una per voce, con la data in cui sono nate (ADR 0027).
Un'idea non diventa lavoro finche' Marco non dice di farla: allora va nel [piano](piano.json). A
ogni tappa del piano si rilegge: si fa, resta o si cancella; ferma da tre tappe si cancella.

- **La previsione accanto al meteo vero** (1/10/2026): tenere la previsione di una notte passata
  per misurare quanto ci azzeccava su quel sito, e il seeing previsto per notte (oggi si butta).
- **Dividere i frame di una notte dal fondo cielo** (1/10/2026): scalini, non soglie, fra bande
  larghe e strette; campione i frame che scrivono il filtro; fondo da `measure`, mano che resta.
- **Il cielo dentro l'app senza chiave** (1/10/2026): dato a 30" 2,9 GB, ridotto caselle di 9 km.
- **Il dubbio sull'oggetto, non sul frame** (1/10/2026): un frame sbagliato dentro un oggetto
  lucchettato non fa arrivare domande. Voluto; si riapre con una vista per questo genere di segnale.
- **La relazione parte/adiacenza fra oggetti** (1/10/2026): `NGC 2244` nella Rosetta, `M 110`
  accanto a `M 31`. In `old/` misurata, mai costruita; serve al Planner e alla Carta del cielo.
- **Cosa il cielo ha trovato accanto a un gruppo senza nome** (1/10/2026): negli altri frame della
  stessa notte e dello stesso puntamento; servirebbe un campo `subjects` sul gruppo.
- **Il setup simulato del Planner** (19/10/2026): "e se avessi", l'unico campo derivato e non misurato.
- **Occultazioni di asteroidi nel Planner** (19/10/2026): campagne coi dati IOTA (Occult, <!-- software-ok -->
  OccultWatcher). Gli altri eventi del Sistema solare sono decisi (ADR 0023).
- **Meteo, le aggiunte** (12/10/2026, dal confronto con Astrospheric, Clear Outside, Clear Sky
  Chart, 7Timer, meteoblue): probabilita' di sereno dai membri dell'ensemble (Open-Meteo,
  `cloud_cover`, il numero: nessuna convenzione da' una soglia); previsto contro ripreso (vuole le
  previsioni archiviate); via le carte doppie (*Vento a 200 hPa* = jet stream a 250; *Umidita'* e
  *Temperatura e rugiada* contro la *Condensa*). Fuori: trasparenza, instabilita', aurora, satelliti.
- **Dashboard, le colonne dei progetti** (12/10/2026, dal confronto con Target Scheduler, Voyager,
  Telescopius, SkyTools, TheAstroImagingPlanner): distanza dalla Luna stanotte; ore utili stanotte
  al posto di *sopra 30 gradi*; transito e finestra che si chiude, e con le tre l'ordine *meglio
  stanotte*; ore per filtro e per pannello; qualita' dell'ultima notte (aspetta `measure`).
- **Il seeing di una notte passata** (17/10/2026): nessun servizio pubblico lo archivia. Strade:
  la FWHM dei frame in arcosecondi (`measure`), il seeing vero; archiviare da oggi la previsione;
  `history_days` 1-4 del Package API di Meteoblue, se il pacchetto del seeing lo accetta (non
  verificato); stimarlo da ERA5 con Osborn e Sarazin, solo come "stimato" e solo se Marco lo vuole.
- **Il fuoco e la temperatura** (Marco, 22/10/2026, con `measure`): dalla posizione e dalla
  temperatura del focheggiatore gli step per grado, per notte e setup, come N.I.N.A.; con la
  nitidezza delle stelle, i frame sfocati e se il fuoco ha seguito la temperatura.
- **La durata della posa per filtro** (Marco, 27/10/2026, da The Night Manager): dal fondo cielo
  (`measure`) e dal rumore di lettura per guadagno, la posa piu' corta che lo rende trascurabile,
  metodo di Robin Glover (SharpCap Brain), formula da verificare sulla fonte. <!-- software-ok -->
- **La scheda di un NEO o di una cometa in Ricerca** (Marco, 23/10/2026): toccato l'oggetto, una
  finestra coi dati di MPC o JPL: grandezza, periodo, velocita' anche angolare, distanza; accanto
  il Sistema solare in scala con l'orbita, dove sta ora e dove andra', rispetto alla Terra.
- **Pesi e approvazione dei frame come Image Analysis** (30/10/2026, ADR 0042): le sue espressioni
  di approvazione e di peso con media biweight, Qn e z-score sulla serie, al posto delle nostre
  soglie relative (mediana +- 2,5 Qn); da decidere prima del passo 40.1. <!-- software-ok -->
- **Estinzione assoluta dal catalogo Gaia** (Marco, 4/11/2026): il punto zero di ogni frame dalle
  stelle Gaia, come lo SQM, dice k e le nuvole senza finestre di stelle; su M51 0,40 contro il
  nostro 0,37 (misure.md, Trasparenza). Altri usi: magnitudine limite, colore.
- **Sul telefono un'app, non un sito ristretto** (Marco, 6/11, 29/11, 6/12): PWA installabile, non
  nativa (HTTPS al passo 47); brief a Design in `handoff/per-design.md` a porting desktop finito.
- **Attrezzatura come la tavola v82** (Marco, 14/11/2026): calcolati del modulo a ogni tasto (una
  rotta dalla bozza); «inserito manualmente» sui filtri (`detected` dall'API).
- **Previsione prima della Luna nel giro** (15/11/2026): calendario 6 s prima, il sito nuovo aspetta.
- **Difetti delle tavole gia' portate** (Marco, 1/12/2026): `auditore` sulla logica simulata, `/ripara`.
- **Archivio, «Anche in corso con {setup}»** (tavola v83, da decidere): oggi lo dice Progetti.
- **Selezione dei frame, togliere la pagina** (Marco 1/1/2027: «molto interessante», decide dopo l'audit del 46.14). Dubbio suo: entra nell'elaborazione. Proposta: via pagina, soglie, formule e file spostati; restano le misure; in corso, i frame rovinati segnalati nella notte con Scarta / Tieni e ore aggiornate; finito il progetto, si rilegge la cartella o l'utente scrive le ore usate; forse il registro del programma di stacking (da provare). Audit fatto l'1/1/2027, esiti nella Issue dei difetti della Selezione; la regola delle ore e' il passo 46.13.4, e basta lei a tenerle giuste: resta il si' o no di Marco a togliere la pagina.
- **Pipeline delle calibrazioni** (Marco, 10/12/2026): libreria e abbinamento ai light, mai in ore; `pipeline/card.py` oggi salta, domani smista.
