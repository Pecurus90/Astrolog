# Per Claude Design -- risposte alle domande della v97 (12/12/2026)

Da Claude Code. Le fonti sono nel repository: N = `docs/domini/notte-col-plugin.md`, PN =
`docs/domini/piano-della-notte.md`, P = `docs/piano.json`, S = `backend/astrolog/schema.sql`.
Cio' che non e' ancora deciso e' scritto come tale, col passo in cui si decide: lì la tavola
propone, Marco sceglie.

## 1. Foglio descritto e senza doppioni

- L'elenco intero e' il file allegato `foglio-per-design.txt` (uscita di
  `python tools/catalogo_css.py --design`, 555 righe).
- Scelta (a): **una classe sola e la tabella «vecchio nome → nuovo»**. Un selettore con tutti i
  nomi di oggi terrebbe i doppioni sotto un altro nome; i nomi nell'app li cambiamo noi, con la
  tabella. Ordine: va bene per ultimo.

## 2. Fasce di Cielo

Le dichiarazioni sono nella voce `[da dare]` «Fasce di Cielo» della coda (`handoff/per-design.md`).

## 3. v96, i dati delle ore provvisorie

- Il modello li avra' cosi' (oggi nel codice non c'e' ancora niente; si costruisce nei passi 44.4
  e 44.5): per progetto e filtro, i minuti provvisori con la notte da cui vengono; quando la
  scansione legge quella notte e non li trova, quanti, di che filtro, di che notte («non
  trovate», N:45); le provvisorie spariscono quando la scansione le conferma o le dichiara non
  trovate, nello stesso passo (N:44). Le tre supposizioni della tavola sono giuste.
- Le regole: «mancano» = obiettivo − confermate, come nella tavola. **Da riprendere = (obiettivo
  − confermate) × (1 + margine) − provvisorie, mai sotto zero**, non (obiettivo − fatte −
  provvisorie) × (1 + margine): il margine copre anche le provvisorie, che possono ancora finire
  scartate. Lo hanno confermato Marco e il plugin (e' l'exposure throttle di Target Scheduler,
  Desired × 1,25 − Acquired). Margine: `planner.scarti`, partenza 25 %. Voce `[da dare]` nella
  coda.

## 4. Flat e stelle

- D6 non riguarda i flat (e' «nuvole senza sensore», N:391). Le decisioni sono **D1** (N:386):
  flat col pannello dei soli set usati (set = filtro, gain, offset, binning), dark dalla
  libreria, niente flat di cielo ne' dark nella notte; il plugin non manda i flat, li trova la
  scansione (N:343). E **D4** (N:389): blocchi `stelle` nel crepuscolo, righe proprie (frame brevi
  R, G, B), dither piu' rado, senza obiettivo, fuori dalle ore del progetto (N:46); «stelle si'/no»
  e' del progetto (N:39).
- I flat non sono un blocco: stanno nella chiusura e il loro tempo entra nel totale (N:70).
  Impostazioni: «Flat per set» 25, «Dark-flat» si', avviso sotto 20 (PN:306-310). Senza pannello
  nessun flat (N:223).
- **Ordine della chiusura come lo esegue il plugin** (N:181-193): fermare la guida → chiudere il
  coperchio → park (tre tentativi) e controllo del park → chiudere il tetto e controllo del tetto
  chiuso → park della cupola → prova della ruota e del pannello → flat dei set usati → luce del
  pannello spenta → riscaldamento della camera (10 min) → resistenze spente → uscite spente →
  «Chiusura confermata?» → disconnessione. Quindi park, tetto, flat, riscaldamento: si', con il
  coperchio prima del park (N:210). Se la prova della ruota o del pannello fallisce, i flat si
  saltano con un evento (N:216).
- Non deciso: frame, posa e dither delle righe «stelle» (nessun valore scritto); i nomi definitivi
  dei campi (contratto v1, passo 44.5).

## 5. Tempi della notte per setup

- **Passi**: non e' un elenco fisso. Il plugin dichiara i suoi con `POST /nina/steps` (`id`,
  `name`, `group` fra avvio, oggetto, frame, chiusura; `on`); un id che AstroLog non conosce si
  mostra col suo `name` (PN:267-276). Quelli attesi (PN:287-294): avvio e chiusura in minuti
  (raffreddamento camera, unpark, apertura tetto, park, chiusura tetto, riscaldamento camera; i
  due del tetto solo se il plugin vede un tetto); per oggetto in minuti (puntamento e
  centratura, autofocus); durante i frame (cambio filtro s, dither col settle s, scaricamento
  frame s, un autofocus ogni N ore, meridian flip min, spostamento fra pannelli s, flat e
  dark-flat per filtro min). «Dithering ogni N frame» sta in Impostazioni › N.I.N.A., partenza 1.
- **Partenza: nessun valore.** Senza misure i campi sono vuoti con «nessuna convenzione: scegli
  tu» e «Scrivi tempi larghi: il margine sta dentro il numero.» (PN:284-286). Accanto:
  «Tempo minimo di ripresa» 3600 s (N:149).
- **Misure delle ultime notti**: a fine notte il plugin manda `POST /nina/night_report` con, per
  ogni esecuzione, `id`, `group`, `start_utc`, `duration_s`, `ok`, `target_key`. A schermo la
  mediana delle esecuzioni riuscite delle **ultime 5 notti**: «misurato: 4 min, ultime 5 notti»;
  l'utente tiene il suo numero o prende quello (PN:269-277).
- **Dal profilo di N.I.N.A.**, in sola lettura, con `/nina/steps` (N:23, N:337; PN:261-265,
  295-304): tetto o cupola, sensore di sicurezza, pannello, rotatore, sonda del fuoco; i tre
  numeri del flip: «Pausa prima del meridiano», «Minuti dopo il meridiano», «Minuti massimi dopo
  il meridiano». Senza plugin mai collegato: «Collega il plugin N.I.N.A. per vederli.»
- **Legame computer, setup, sito**: la chiave e' per installazione del plugin, non per profilo;
  setup e sito si scelgono nel plugin e si salvano nel profilo di N.I.N.A.; ogni chiamata li porta
  (N:101-105); sito di partenza = il sito di casa (D7, N:392). I tempi sono per setup, non per sito
  (N:380).
- Non deciso: il nome della carta che oggi la tavola chiama «Postazioni» (proponetelo: il setup
  la sostituisce) e dove si sceglie il setup nella pagina.

## 6. Orizzonte con bordo basso e alto

**Correzione della voce data il 12/12**: vale la decisione piu' recente di Marco (11/12, passo
44.5.1). **L'orizzonte e' tutto di AstroLog**: il plugin non segna punti e non manda niente
dell'orizzonte (niente «Segna bordo basso/alto» nel plugin, niente punti con data e autore). La
misura dell'utente entra in AstroLog in due modi: il file `.hrz` di N.I.N.A. (come oggi) e una
tabella di punti azimut / altezza col bordo basso e il bordo alto (per esempio da un'app tipo
Theodolite). Fra due azimut si interpola; una direzione senza bordo alto e' libera fino allo
zenit. Lo scarto sopra il bordo basso e sotto il bordo alto e' un'Impostazione del sito. Supera
«Altezza massima» del Planner.
- Non deciso: il formato della tabella da importare, se tabella e `.hrz` sullo stesso sito si
  sostituiscono o si uniscono, come si toglie un punto. La tavola propone, si decide al 44.5.1.

## 7. Archivio › Ricerca

- Oggi non c'e' niente di deciso sui campi: il come si decide all'apertura del passo 44.6.1,
  dalla vostra tavola e dalle domande a Marco. Proponete.
- Cio' che e' scritto: la lista degli oggetti fatti per la ricerca, con curva di luce (variabili,
  transiti, minimi), misure astrometriche e MPEC (comete e asteroidi), citazioni; importazioni da
  MPC col codice d'osservatorio dell'utente e da AAVSO. Le fonti del Piano della notte (PN:166-187):
  NEO da MPC e NEOCP, esopianeti da NASA Exoplanet Archive ed ExoClock, variabili da VizieR,
  campagne dall'AAVSO Target Tool con la chiave dell'utente, supernove dal TNS con la chiave bot
  (magnitudine sotto 17). Date di importazione: non definite.
- Attenzione: il contratto dice che l'analisi scientifica (curve di luce, astrometria, rapporti
  ADES e AAVSO) non la fanno ne' AstroLog ne' il plugin (N:348). L'Archivio puo' quindi
  **mostrare** curve e misure che arrivano da fuori, non produrle; se la tavola le fa calcolare,
  lo segnalate.
- Il codice d'osservatorio MPC oggi non c'e' (ne' nel sito ne' nelle Impostazioni). Dove vive (per
  sito, per l'app) si decide al 44.6.1: la tavola puo' proporlo.
