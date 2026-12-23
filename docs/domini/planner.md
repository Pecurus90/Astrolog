# Il Planner e i Progetti -- contratto

Il **Planner** e' dove si decide una ripresa che non esiste ancora: si cerca un oggetto, si
sceglie il setup, si inquadra, nasce un **progetto**. La pagina **Progetti** mostra i progetti e
a che punto sono, contati dall'archivio. Il Piano della notte, che compone una notte coi
progetti, ha il suo contratto: [`piano-della-notte.md`](piano-della-notte.md). Le parole stanno
in [`glossario.md`](glossario.md): setup (mai corredo), oggetto (mai bersaglio), progetto (mai
piano), Criteri (mai filtri), pannello (mai tessera), ore visibili (mai ore utili), mesi buoni
(mai stagione), Deep sky (mai cielo profondo).

Progetti e' portata (passi 44, 44.1); il Planner Deep sky al passo 44.3, senza Aladin (passo 45).
Le decisioni vengono da ADR 0005, 0006, 0013, 0023 e dalle tavole di Claude Design (Planner e
Progetti v82, DECISIONI v71-v73): la tavola vince sul contratto piu' vecchio (Marco, 27/10), una
decisione di Marco piu' recente sulla tavola. I testi fra «» sono quelli approvati; le proposte
non approvate sono dette tali.

## Cosa chiede l'utente

Le prove nascono col porting, una per riga.

| richiesta | prova |
|---|---|
| Cerco un oggetto per nome in tutto il catalogo; se non c'e', online, con la fonte accanto | `test_planner_search.py`, `test_api_planner_search.py` |
| Restringo con i Criteri e vedo quanto sale stanotte, e se l'ho gia' ripreso | `test_catalog_sky.py`, `test_planner_list.py`, `test_api_planner_list.py` (ADR 0053) |
| Provo un setup che non ho ancora, solo per guardare | `test_sensors.py`, `test_api_planner_frame.py`, *planner-inquadra* |
| Inquadro su un cielo fotografato vero: rotazione, mosaico, campo che entra | schema senza carta: `test_planner_frame.py`, *planner-inquadra*; la carta al passo 45 |
| Creo un progetto con ore per filtro; un doppione non nasce, mi mostra quello che c'e' | `test_planner_create.py`, `test_api_projects.py` (`project_exists`), *planner-pose* |
| Il progetto si aggiorna da solo dopo ogni scansione, anche sul NAS | `test_project_frames.py` |
| Dopo la prima scansione mi chiede una volta quali oggetti ripresi sono finiti; In corso diventa un progetto con le ore fatte, fuori dall'Archivio finche' e' aperto (ADR 0052) | `test_api_project_offers.py`, `test_project_offers.py`, *confermare-progetti-finiti* |
| Simulo pianeti, Luna e Sole col mio setup, e li salvo per il Piano della notte | -- |
| Vedo gli eventi del sito: ISS su Sole e Luna, eclissi, occultazioni lunari | -- |

## Le decisioni

### Il percorso

**Trova, Scegli il setup, Inquadra, Crea, Salva, Segui** (ADR 0023). Il Planner fa i primi cinque,
Progetti l'ultimo. Un progetto = oggetto + setup + inquadratura + ore per filtro; si crea una volta
e vale tutto l'anno. **Un progetto, un setup** (R1, ADR 0033): lo stesso oggetto con due telescopi
fa due progetti, ognuno col suo avanzamento. **Il Planner e' il posto unico per creare e
completare un progetto** (Marco, 6/12/2026), anche da un oggetto dell'archivio; l'archivio chiede
una volta sola, dopo la prima scansione, quali oggetti ripresi sono finiti (ADR 0052). Tre modi in testa,
stesso selettore: **Deep sky · Sistema solare · Eventi**; il setup scelto resta cambiando modo.

### Trova

- Per nome su **tutto il catalogo** dell'app e sugli oggetti aggiunti, non solo l'archivio
  (`spine/planner_search.py`, `GET /planner/search`): sigla in ogni grafia (`m31`, `Messier 31`;
  si mostra la sigla scritta, la principale accanto), sigla che comincia cosi' mentre si scrive,
  nome comune da 3 caratteri (intero, inizio, inizio di parola, dentro); una lettera sbagliata da
  4 caratteri solo se niente altro risponde, mai un aggancio. Prima il riscontro piu' forte, poi
  l'archivio, i noti e i piu' luminosi (tavola v84, `cupola.js`). Se il nome non c'e', Sesame del
  CDS al gesto (`POST /planner/online`), con la fonte accanto; «Vola fin lì» lo aggiunge
  (`POST /planner/added`; fonti online sotto, *Oggetti aggiunti*).
- **Criteri**: di catalogo (tipo, dimensione da ... fino a, come `size` min e max di Telescopius;
  costellazione, catalogo, magnitudine, RA, Dec) e del cielo (altezza minima per una durata
  minima, Luna per filtro). Partenza dalle Impostazioni; nel Planner si cambiano per una ricerca
  senza salvarli. «Togli il criterio» / «Togli i criteri»; la parola «filtro» resta ai vetri.
  Le ore di ogni scelta (altezza da 0 a 80° a passi di 5°, verso fra 8 settori di 45° da nord,
  Luna per filtro o «non conta») e i 12 mesi di tutto il
  catalogo li scrive il giro del cielo (`spine/catalog_sky.py`, ~12 s, ADR 0053): la lista li legge.
- **«Gia' ripreso»** (Marco, 19/10/2026): nella riga le ore gia' in archivio («12 h in
  archivio»); Criterio «Archivio»: «Tutti» · «Mai ripresi» · «Gia' ripresi». Nessun altro
  pianificatore conosce l'archivio dell'utente. Archivio vuoto: il Criterio e' spento,
  «Nessun frame in archivio: si riempie con la scansione.» (Marco, 19/10/2026).
- **«Entra nel campo di {setup}»** come Criterio (col mosaico: «del mosaico»), regola
  dell'ellisse (sotto, *I giudizi*). Due setup scelti: l'oggetto deve entrare in tutti e due, e la
  pillola li nomina («di {setup 1} e {setup 2}»). Senza setup e' spenta, e il perche' si legge in
  una riga sotto, non solo al passaggio (sul telefono il passaggio non c'e'): «Spento: scegli un
  setup, serve il suo campo.» (Marco, 19/10/2026, «setup» al posto di «corredo»).
- **Liste** (tavola v82): «Migliori di stanotte» (gli oggetti che rispettano i Criteri) ·
  «Progetti in corso» · «Le mie riprese»; 12 righe, poi «Mostra tutti i {n}» (`limit={n}`).
  `GET /planner/list` (`spine/planner_list.py`) legge le ore scritte: Criteri in AND, versi
  sommati, Luna = la banda di `catalog_sky` (non l'esclusione della tavola), catalogo su ogni
  sigla, un limite chiesto esclude chi non ha il numero. Progetti = In corso di Progetti, ogni
  verso; riprese = posa piu' lunga prima. Soglie cambiate: righe vecchie, `stale`.
- **Ordina**: Ore visibili (partenza) · Altezza · Catalogo · Dimensione · Magnitudine ·
  Luminosita' superficiale · Ora del piu' alto. Ordinare per ore visibili e' un numero, non un
  punteggio d'insieme (tavola v82, che supera la regola del 19/10). A pari numero i noti (nome
  comune o Messier), poi i piu' luminosi; chi non ha il numero va in fondo.
- Riga del risultato: sigla, nome, ore visibili stanotte, «fino a {alt}° alle {ora} · Luna a
  {sep}°», pillola d'altezza; nei progetti la barra e «{fatte} di {obiettivo} · {setup}»; nelle
  riprese «{n} frame · {n} produzioni».

### Il setup

- I setup di Attrezzatura (nome «ottica · camera»), oppure un **setup di prova**: focale,
  apertura, riduttore o barlow (fattore), sensore dalla lista o **sensore personalizzato** (pixel
  in µm, risoluzione in px). **Solo per guardare** (Marco): fascia fissa che dice che per salvare
  un progetto il setup va aggiunto in Attrezzatura; Salva spento, col perche'.
- **Lista dei sensori nostra**: nessun elenco aperto e' riusabile (AstroBin e Telescopius <!-- software-ok -->
  proprietari, Stellarium Oculars 17 reflex). Una riga per geometria, senza marca: nome, pixel, <!-- software-ok -->
  risoluzione, URL del produttore; millimetri calcolati. **Solo sensori di camere astronomiche
  dedicate**, reflex e mirrorless fuori (Marco). `vocab/data/sensors.json`, letto sui produttori
  il 7/12/2026, senza pagina aperta niente riga. Pixel diversi fra produttori (fino al 2%): una
  riga, la cifra piu' piccola; i frame veri del corpus cadono su una riga entro l'1% (test).
- **Uso del sensore** (Marco): Deep sky, Planetario, Solare, anche piu' d'uno, come il produttore
  lo dichiara (citato nel file); «astrofotografia» generica, guida, meteore: «Altri». Selettore
  per uso (`GET /planner/sensors`); nel Sistema solare apre su Planetario (Solare col Sole).
- Accanto: campo, campionamento e rapporto focale come la scheda del setup (ADR 0021). Due setup =
  due rettangoli concentrici, stesso centro e angolo.

### La carta

- Il cielo fotografato (Aladin, mappe, crediti, cache): [`carta.md`](carta.md). **Schema senza
  carta** (Marco, 6/12/2026): finche' Aladin non c'e' (passo 45), e dopo quando l'immagine non
  arriva, al centro uno schema: ellisse dell'oggetto in scala col suo angolo, campo o pannelli del
  mosaico, nord in alto ed est a sinistra, maniglia, secondo setup tratteggiato; forme dal backend.

### La rotazione

- Angolo **dal Nord verso Est**, antiorario: ASCOM («angle from North... counterclockwise»), ASTAP
  («rotate east from north»), CROTA2 (`pipeline_solutions.rotation_deg`); est a sinistra. **0-180°**
  (Marco): girato di 180° copre lo stesso cielo (Calabretta & Greisen 2002, §6.2: «come in pairs
  separated by 180°»); N.I.N.A. sceglie fra angolo e +180 (`CenterAndRotate.cs`), quadrato 0-90°.
- **«Copia»**: «RA hh mm ss · Dec ±g pp ss · rotazione N° da nord verso est»; N.I.N.A. 3.0 salva lo
  stesso angolo (release notes 3.0, «counter-clockwise… East of North»), ASIAIR senza fonte ZWO:
  il verso e' scritto (Marco, 8/12/2026). L'avanzamento non dipende dall'angolo; quello dei frame
  accanto al progetto, modulo 180 (90 sui quadrati), tolleranza 1° (`rotationTolerance = 1.0`,
  `PlateSolveSettings.cs`).

### Il mosaico

Dal Framing Assistant di N.I.N.A. (`FramingAssistantVM.cs`): colonne × righe, partenza 1 × 1;
**sovrapposizione 20% di partenza** (`overlapPercentage = 0.2`), si cambia; pannelli numerati riga
per riga dall'alto a sinistra, «Pannello N»; passo = lato × (1 − sovrapposizione); centro di ogni
pannello sulla sfera (spostamento ruotato, poi proiezione **stereografica** inversa: il Framing
Assistant chiama `Coordinates.Shift` senza tipo, e la partenza e' `ShiftStenographic`; il suo
rettangolo gira orario, 360 − il nostro angolo; riscritta in `spine/project_panels.py`); sotto,
il campo totale. **Obiettivo per pannello**, il totale e' la somma. Il riconoscimento dei mosaici
dai frame resta senza soglia minima (`mosaico.md`).

### Stanotte e l'anno

Accanto alla carta, per l'oggetto e il sito attivo: **curva d'altezza** della notte (fasce del
cielo, altezza minima, orizzonte del sito, Luna, «adesso»), ore visibili; **periodo migliore**: 12
punti, il 15 di ogni mese, con le ore visibili, i mesi buoni segnati. **Mese buono** = il 15 l'oggetto ha almeno
**3 ore visibili** e almeno i **due terzi** (67%) delle ore del mese migliore (tavola Impostazioni
› Planner): due Impostazioni, nessuna convenzione (N.I.N.A. Sky Atlas «visible for» e
Telescopius lasciano scegliere), legenda «mese buono: da 3 ore, cambia in Impostazioni». Visibili
nel buio astronomico; un progetto di soli filtri stretti conta anche il crepuscolo nautico se
l'Impostazione lo ammette, e allora il Planner conta nel crepuscolo i mesi di quell'oggetto, gli stessi di Progetti (Marco, Issue #141); senza progetto, o con un filtro largo, buio astronomico. Per i progetti li scrive `spine/project_seasons.py` (sito di casa; all'avvio,
a ogni giro del cielo e subito dopo un gesto su siti e soglie); la Luna non sceglie i mesi. Il meteo
non sta qui: rimando «Meteo di stanotte» (Marco). Senza sito: «Nessun sito» · «Aggiungi sito»; sito appena aggiunto, fino al giro del cielo (entro un minuto): «I mesi buoni sono in preparazione: arrivano fra poco.» (`pending`; Marco 23/12, Issue #176).
Scheda dell'oggetto: `GET /planner/object/{key}`, scritta dal giro del cielo; finestra a 3 min.

### Crea

- **Schema suggerito** dal tipo (emissione SHO, planetarie e resti HOO, il resto LRGB); a colori
  niente SHO e HOO, schemi «Nessun filtro» e «Multibanda» (aiuto: «dual band, tri band, quad band»).
- **Filtri** di Attrezzatura usati o scelti per il setup. Colore: nessun filtro, UV/IR, multibanda,
  anti-inquinamento; mono: L, R, G, B, banda singola (dal numero di bande: la matrice di Bayer). Gli
  altri **in «Tutti i filtri»**, chiuso, mai tolti: l'Hα su camera a colori e' un uso reale (Marco).
- **Ore per filtro** (col mosaico «per pannello» e il totale): fatte, provvisorie, non trovate, «mancano» (obiettivo − fatte) e «se ne riprendono», col margine per gli scarti e meno le provvisorie ([`notte-col-plugin.md`](notte-col-plugin.md) §2); frame, totale e notti contano quelle da riprendere; **posa**; **binning** da Impostazioni ›
  N.I.N.A. per camera e banda (a colori una riga; vuoto: come N.I.N.A.), «cambiato per questo progetto»
  se diverso; Modifica non lo tocca. Gain e offset: dal profilo di N.I.N.A., non di qui (Marco, 12/12).
- **Frame per le stelle** (tavola v93.2), interruttore anche in Modifica (`stars_on`): righe fuori da obiettivo e banda, coi nomi veri.
  Colore: il largo del progetto o del setup, se no senza filtro; mono: R, G, B uguali, se no nessuna riga («mancano G, B»: solo le bande assenti, #136); 20 frame per filtro da 30 s, passo 5, binning banda larga.
- **Partenza** (Impostazioni): 10 h coi pesi (LRGB 4:1:1:1, SHO 4:3:3, HOO 1:1) a mezz'ore col resto
  maggiore; posa 120 s larga, 300 s stretta. In corso: le sue righe; un filtro nuovo senza obiettivo, lo scrive l'utente (#141).
  «Nessun filtro» sempre ai colori (`filter` null). `POST /planner/object/{key}/create`. **Priorita'**.
- **Da un progetto o dall'archivio** (Marco, 6/12/2026): nome, ore fatte per filtro (anche senza
  obiettivo), filtri aggiunti, inquadratura dai frame (NGC 1499). Senza progetto, per setup
  (`project_offers`, `found`): frame che contano, notti, centro mediano, rotazione media modulo 180
  (niente se specchiato, senza angolo, fuori). Mosaico confermato: la risposta, griglia dai pannelli.
- **Salva** va in Progetti; stesso oggetto e setup: «Aggiorna il progetto» (v84), POST 409 `project_exists`.

### I giudizi (Marco, 18-19/10/2026)

Un giudizio per riga, come le misure (ADR 0022): parola, segno e colore, mai il colore da solo.
Nessun giudizio d'insieme. Un giudizio solo dove una fonte fissa il confine o Marco lo sceglie.

- **Campionamento Deep sky**: ADR 0021, fra 1/3 e 1/2 del seeing previsto, stesse parole di
  Meteo; senza seeing solo il numero e «Giudizio col seeing previsto: serve la chiave Meteoblue.».
  Seeing = media delle ore visibili dell'oggetto stanotte, come il valore della notte in Meteo
  (#141); con nessuna ora visibile, «nessuna ora visibile: niente seeing per il giudizio». Ora =
  mezz'ora attorno all'istante. La FWHM dei frame sta in Progetti.
- **Campo** (tavola v84:960, `POST /planner/object/{key}/frame`, calcolo sul gesto): «entra nel
  campo» / «entra se lo ruoti» (un altro angolo, stesso centro) / «esce dal campo»: l'ellisse del
  catalogo nel campo o mosaico ruotato; senza angolo cerchio del maggiore, senza dimensione niente.
- **Ore visibili stanotte** contro le ore del progetto: numeri, senza giudizio.
- **Momento migliore**: seeing previsto peggiorato con la massa d'aria, FWHM ∝ X^(3/5) (Roddier
  1981); se il seeing Meteoblue e' gia' riferito all'altezza, non si corregge due volte (da
  verificare al porting). Pillola verde «✓ migliore»; se anche l'ora migliore ha seeing cattivo lo
  dice il seeing, non la pillola.
- **Campionamento planetario**: rapporto focale critico = 2 × pixel / lunghezza d'onda (Nyquist sul
  taglio della diffrazione), lunghezza d'onda del filtro, 400 nm senza filtro o a colori (Marco).
  Sotto «sottocampionato», da li' in su «campionamento pieno»; nessun «sovracampionato» (de
  Hilster, «Optimal focal ratio part 2»: il critico e' un minimo). Stesso confine mono e colore.
  Sotto il critico, il fattore della barlow che lo raggiunge (critico / rapporto del setup).
- **Video al massimo**, solo il numero: Tmax = 3600 · P · s / (π · D) (P rotazione in ore, NASA
  Fact Sheet; s in ″/px; D in ″), un pixel di sfocatura al centro del disco (P. Tanga, lista
  Saturn-ALPO 2003, CMO n. 286). Per difetto: e' un massimo.
- **ADC**: sotto 35° «serve il correttore di dispersione atmosferica (ADC)» (M. Lewis, JBAA 131(5),
  2021); sopra nessuna parola.
- **Altezza minima di pianeti, Luna e Sole**: 30°, massa d'aria 2, come «oggetto basso» (ADR 0022).
- **Mercurio e Venere di giorno**: nel momento migliore, giorno dall'altezza del Sole, con
  «A {n}° dal Sole: non cercarlo mai a occhio o col cercatore.» (BAA, guida di Mercurio).
- **Sole**: fascia fissa del filtro solare (AAS): filtro a tutta apertura davanti all'ottica, mai
  da oculare, cercatore coperto. **Hα**: «Hα solo con un telescopio o un filtro Hα dedicato.».
- **Seeing e pianeti**: nessun giudizio; nessuna fonte lega il seeing previsto alla ripresa
  fortunata.

### I consigli (Marco, 19/10/2026)

Sotto un giudizio, una riga tenue senza pillola ne' colore: come arrivarci. Solo dove una fonte
pubblica la pratica; senza giudizio, niente consiglio. Testi approvati:

- Pianeti sottocampionati: «Per il critico: barlow {x}×. Il fattore cresce allontanando il sensore
  dalla barlow.» (M = 1 + x / f della barlow).
- Video al massimo: «Con la derotazione il tempo in tutto arriva a 3-4 volte; il singolo video
  no.» (Sky at Night).
- Pianeti, sempre: «Posa sotto 30 ms, almeno 30 fotogrammi al secondo; area di ripresa stretta
  attorno al disco.» (documentazione di SharpCap). <!-- software-ok -->
- Pianeti bassi o seeing da 2″: «Un filtro IR-pass soffre meno il seeing.» (produttori: fonte
  debole, solo consiglio).
- Deep sky sovracampionato: «Bin 2 × 2 (anche in elaborazione) o un riduttore: con bin 2 × 2,
  {s}″/px.» (ZWO, astronomy.tools).
- Deep sky sottocampionato: «Dithering e drizzle, con molti frame; oppure pixel fino a {p} µm con
  questa focale.» (Fruchter e Hook 1998), {p} = seeing / 2 · focale / 206.265.
- Fuori: regole 3.5 / 5 / 7 × pixel dei forum; gain, istogramma, filtri UV e metano, etalon.

### Il modo Sistema solare

- Mercurio, Venere, Marte, Giove, Saturno, Urano, Nettuno, Luna e Sole, col setup vero o di prova.
  In testa il corpo, data e ora (partenza adesso, o stanotte se e' giorno), il sito. Al centro il
  corpo col rettangolo del sensore nelle coordinate del corpo, ruotabile 0-180°.
- **Si salvano in Progetti, senza ore da raggiungere** (Marco, 19/10/2026): «Salva come progetto»,
  campi in [`piano-della-notte.md`](piano-della-notte.md) (*Sistema solare*). AstroLog non guida
  montatura ne' camera, e i video (SER, AVI) non entrano nell'archivio.
- **Immagini**, ognuna col suo credito visibile: Luna HiPS `CDS/P/Moon/LROC-WAC-100m` (pubblico
  dominio, LROC/ASU), zoomabile, nome IAU del cratere al clic (planetary-features del CDS); Sole
  l'immagine del giorno da Helioviewer, SDO HMI luce bianca o GONG Hα, con «Courtesy of NASA/SDO <!-- software-ok -->
  and the AIA, EVE, and HMI science teams» o il ringraziamento NSO; senza rete un disco grigio in
  scala; pianeti una foto per corpo in scala, Hubble OPAL (CC BY 4.0) e NASA, licenza controllata
  sulla pagina, «Foto per la scala: l'aspetto della notte cambia.».
- Diametro apparente = 2 · atan(raggio / distanza) alla data (raggi NASA Planetary Fact Sheet);
  accanto la prossima opposizione (Mercurio e Venere: massima elongazione).
- **Calcoli nostri, senza librerie nuove**: fase, terminatore, colongitudine, librazione e asse
  della Luna (Meeus cap. 53), P, B0, L0 del Sole (cap. 29), anelli di Saturno (cap. 45); test
  contro JPL Horizons (quantita' 10, 13, 14, 15, 17).
- **Mosaico di Luna e Sole**: pannelli fissati sul corpo (come Moon Panorama Maker), «Intero» o
  «Zona»; sulla Luna solo la parte illuminata, e la stima dei pannelli usa lo stesso conto.
  Sovrapposizione 20% di partenza (nessuno standard). Ordine: prima il terminatore («Il
  terminatore cambia in circa 30 minuti: riprendilo per primo.», Omegon). Rotazione della camera
  entro 10° o restano buchi.
- **Una domanda, un giudizio**: «entra intero» si dice sotto «Campo», non sotto il diametro.
- Numeri: diametro in ″ e in px, scala, campo, rapporto del setup e critico del filtro, per Luna e
  Sole «km per pixel» e numero di pannelli.

### Eventi e Macchia Rossa (Marco, 19/10/2026)

Si disegnano ora, si costruiscono dopo il resto del Planner.

- **Macchia Rossa**, con Giove: i passaggi al meridiano centrale nella notte (Sistema II, Meeus
  cap. 43; Project Pluto, circa un minuto), ognuno con una fascia di ±50 minuti sulla curva (Sky &
  Telescope). Longitudine come Impostazione con data e deriva: **91° al 1/6/2026, 1.75° al mese**
  (Sky & Telescope, da JUPOS). Disco di Giove girato al meridiano dell'ora scelta. Nessun
  passaggio alto: «Nessun passaggio con Giove sopra {altezza minima}°.».
- **Meridiano centrale di Marte** (Meeus cap. 42): numero e disco girato; mappa pubblica, licenza
  controllata.
- **Modo Eventi**, per il sito attivo, in lista per data dal piu' vicino; Criteri a pillole «Tutti
  · ISS · Eclissi · Occultazioni»; periodo in tendina, partenza da scegliere col backend:
  - **transiti della ISS su Sole e Luna**: ora al secondo, durata, diametro della ISS, larghezza
    della striscia, distanza dalla linea centrale; giudizio geometrico «sei nella striscia» /
    «fuori di {d} km». Orbita CelesTrak, calcolo SGP4: **dipendenza nuova, si chiede a Marco** al
    porting. Riga sempre: «Orbita del {data}: la previsione si rifa' a ogni orbita nuova.»;
  - **eclissi di Sole e di Luna** dal sito: contatti, grandezza («Grandezza»; «dal sito» solo col
    Sole), altezza, «al massimo, {ora}»; credito «Eclipse Predictions by Fred Espenak, NASA's GSFC»;
  - **occultazioni lunari dei pianeti**: sparizione e ricomparsa, lembo chiaro o scuro.
  - Fuori le occultazioni asteroidali (IOTA: dati loro). Altezza giudicata con l'altezza minima di
    pianeti, Luna e Sole; sul Sole l'avvertenza del filtro.
- Stati (proposte): «Nessun evento visibile da {sito} nei prossimi {n} giorni.»; «Orbita della ISS
  non scaricata: riprova.»; «Serve un sito: gli eventi dipendono da dove sei.».

### Le soglie dell'utente (Marco, 19/10/2026)

Ogni soglia che dipende da dove e come si riprende sta in **Impostazioni › Planner**, col valore
di partenza e la fonte accanto; dove il Planner la usa, una riga dice «da Impostazioni».

| Soglia | Partenza | Fonte |
|---|---|---|
| Altezza minima, Deep sky | 30° | massa d'aria 2 (AAVSO, IRAF) |
| Durata minima sopra l'altezza | 1 h | nessuna convenzione: scegli tu |
| Luna, banda larga (L, RGB, colore) | 120° a Luna piena, meta' a 10 giorni | ACP, Telescopius; W scelto (sotto) |
| Luna, OIII | 90° a Luna piena, meta' a 10 giorni | attribuito a Telescopius |
| Luna, Hα, SII, dual band | 60° a Luna piena, meta' a 7 giorni | Target Scheduler |
| Crepuscolo ammesso | larga: buio astronomico; stretta: buio astronomico o «crepuscolo nautico · Sole sotto -6°» | Target Scheduler |
| Altezza massima | superata dal **bordo alto** del sito (Marco 9/12/2026, passo 44.5.1) | Target Scheduler |
| Mese buono | 3 h visibili il 15 del mese, e 67% del mese migliore | nessuna convenzione: scegli tu |
| Progetto nuovo: ore in tutto, divise fra i filtri | 10 h | nessuna convenzione: scegli tu |
| Progetto nuovo: posa in banda larga / stretta | 120 s / 300 s | nessuna convenzione: dipende da cielo e camera |
| Altezza minima di pianeti, Luna e Sole | 30° | massa d'aria 2 |
| ADC sotto | 35° | BAA, Lewis 2021 |
| Macchia Rossa | 91° (Sistema II) al 1/6/2026, 1.75° al mese | Sky & Telescope, JUPOS |

- **Luna per oggetto**, lorentziana di Target Scheduler: separazione = D / (1 + (giorni dalla piena
  / W)²), D a Luna piena e D/2 a W giorni (`GetMoonAvoidanceLorentzianSeparation`,
  `AstrometryUtils.cs`, ciclo 29.53059 giorni). W = 10 della banda larga ricavato dai numeri
  attribuiti a Telescopius (W = 14 chiederebbe 57° anche a Luna nuova). Conta con la Luna sopra
  l'orizzonte (ADR 0034); niente «relax» di Target Scheduler. Supera la distanza unica di 40°.
  Curva piccola lungo il mese col segno di stanotte; «Piu' la Luna e' piena, piu' l'oggetto deve
  stare lontano.». Pillola «Luna a 74° · servono 45°» per la banda del filtro.
- Restano fisse le regole fisiche: rapporto critico, campionamento, video al massimo, campo.

### L'orizzonte del sito (Marco, 19/10/2026)

Si importa in Impostazioni, uno per sito (`sites.horizon_*`), e si legge come N.I.N.A. [C N.I.N.A.
`CustomHorizon.cs`]: regole, righe saltate (NaN, esponente, fuori da 0-360 o ±90) e codifiche in
`ephemeris/horizon.py` e `spine/site_horizon.py`, coi test. Disegno a 360° (N in alto, E a destra) con la sagoma e l'altezza minima tratteggiata. Caricato, vale ovunque
conta l'altezza: ore visibili, momento migliore, mese buono, carta, Sistema solare, Eventi, Piano
della notte; il minimo per direzione e' il piu' alto fra orizzonte e altezza minima. Meteo no: la
Luna dietro un albero illumina lo stesso. Proposte: «Nessun orizzonte: conta solo l'altezza
minima.», «Il file non si legge: servono almeno due righe azimut altezza.», «con l'orizzonte di
{sito}». **Bordo alto** per direzione (finestra: terrazzo, pompeiana), segnato col telescopio dal
plugin: [`notte-col-plugin.md`](notte-col-plugin.md), passo 44.5.1.
### La pagina Progetti

- Nome: «oggetto · ottica · camera», come la produzione.
- **Gruppi** dai mesi buoni: «In corso» = mese buono adesso; «In attesa» = fuori, «torna buono a
  {mese}», un circumpolare mai; «Fermi» = una corsa intera di mesi buoni cominciata e finita dopo
  l'ultima notte contata (o la creazione) senza frame, «fermo da» quella data; «Finiti» =
  confermati dall'utente. Senza sito di casa solo «In corso» e «Finiti». **Prossima notte** (solo In
  corso): la prima da stanotte, entro un anno, con la durata minima sopra l'altezza minima nel buio
  ammesso; con la Luna a mezzanotte piu' vicina della lorentziana della banda che chiede meno
  distanza fra i filtri del progetto conta solo il buio con la Luna sotto la sua altezza (ADR 0034). Gruppo e
  notte li scrive `spine/project_ahead.py` una volta al giorno e a ogni gesto su siti e soglie. Finito lo propone l'app a obiettivo coperto dalle ore lette, mai dalle provvisorie ([`notte-col-plugin.md`](notte-col-plugin.md) §2, Marco 23/12: «Obiettivo raggiunto. Segnarlo
  come finito?»), lo conferma l'utente; alzare l'obiettivo lo riapre.
- **Scheda**: miniatura (da finito, la foto dell'Archivio di oggetto, ottica e camera, `picture`; se no il cielo), anello
  (ore fatte / obiettivo, come la Dashboard; mancano **per filtro**, come Crea, #141; provvisorie e non trovate a parte, mai nell'anello), barre per filtro con
  «{n} di {m} frame» e la posa del piano (nulla se i pannelli discordano), griglia dei pannelli col
  loro avanzamento, ultima notte, prossima notte buona, «fermo da {tempo}», mediane delle misure
  (FWHM ″ e px, eccentricita', SQM, tutti i filtri, sui frame che contano; solo numeri, DECISIONI
  v77 n.11), scritte con le misure delle notti. Notti del progetto come Notti: una riga per sito e
  notte, col tipo di ripresa della sua regola della Luna. Ore a zero: «0 h di 8 h». Sistema solare: al posto della barra «ultima
  volta nel piano: {data}».
- **Azioni** (v139): «Reinquadra ↗» (Planner); senza obiettivo «Scrivi l'obiettivo» apre Modifica col tondo ↗;
  menu «Modifica», «Segna come finito» / «Riapri», «Elimina» («Il progetto sparisce. I frame restano nell'archivio.»).
- **Modifiche** (Marco): ore, filtri e tempi di posa sempre liberi. Inquadratura, griglia o setup su un
  progetto iniziato: «{durata} fatte non conterebbero piu'.» · «Salva lo stesso» /
  «Annulla», contato sui frame veri. Supera «griglia congelata» (`ereditato.md` A).
- **«Reinquadra ↗»** riapre il Planner con inquadratura, griglia, setup e ore com'erano: e' la via
  per rifare l'inquadratura e per dare l'obiettivo a un progetto gia' cominciato (DECISIONI v72).
- Frame senza pannello: «{n} frame senza pannello: non risolti.». Vuoto: «Nessun progetto ancora.»
  · «Apri il Planner». Nessun pulsante «aggiorna».
- Dashboard: «Progetti in corso» resta (↗ apre Progetti, una riga la sua scheda); «Crea un progetto» apre il Planner.

### La carta della Dashboard

Solo i progetti In corso; nessuno, niente carta e le prossime 3 notti prendono la riga. Riga:
anello e barra come Progetti; «{tipo} · {fatte} di {obiettivo} · finestra fino a {mese}»; ore di
posa, transito, distanza dalla Luna. Ordini «Per ore» (ore fatte) e «Meglio stanotte» (ore di posa,
poi transito prima); senza previsione solo «Per ore». Scrive `spine/project_tonight.py`, dopo i
gruppi, e di nuovo a ogni previsione nuova o modello cambiato:

- **Tipo**: «mosaico, {n} pannelli» con piu' pannelli; se no dalle bande dei filtri degli
  obiettivi: «banda larga», «banda stretta», entrambe «banda larga e stretta» (Marco, 6/12);
  senza obiettivi niente.
- **Finestra**: l'ultimo mese buono della stagione in corso (Marco, 6/12: la risoluzione e' il
  mese); sempre buono o senza sito, niente.
- **Ore di posa del progetto**: ora per ora della previsione del modello scelto, la Trasparenza
  (ADR 0034) per i secondi in cui l'oggetto e' visibile dentro l'ora, con la regola della prossima
  notte (buio ammesso dalle bande, altezza minima, Luna). **Non sono le Ore di posa del Meteo**:
  quelle pesano tutto il buio del sito, queste il cielo dell'oggetto; in banda stretta col nautico
  ammesso contano anche il crepuscolo. Un'ora visibile senza nuvole: «?» · «serve la previsione»;
  senza previsione per la notte «?» a ogni riga, anche dove l'oggetto non e' visibile.
- **Transito**: la culminazione col Sole sotto l'orizzonte; di giorno «—».
- **Dalla Luna**: gradi interi a mezzanotte, l'istante della regola della Luna.
- Senza sito, fuso o centro (un corpo mobile): «—» nelle tre celle.

### L'avanzamento

Lo scrive la scansione (anche quella automatica sul NAS), non la lettura. Un frame conta se ha
stesso oggetto, stesso setup e centro risolto dentro il campo del progetto o del pannello; senza
soluzione, o col campo del setup non ancora misurato, conta per nome, senza pannello; un centro
nella striscia comune a due pannelli va al centro piu' vicino. Conta ogni grezzo; le ore escludono
gli scartati (selezione.md, "Le ore"). Lo scrittore e' `spine/project_frames.py`, con l'uso
dell'attrezzatura: tabelle `project_frames` e `project_hours`. Dashboard e Progetti leggono lo
stesso numero. Un'ottica, una camera o un filtro rinominati o uniti portano con se' progetti e
obiettivi; nell'unione vincono quelli del pezzo che resta (#125). Il nome
che il nostro export scrive in `OBJECT` e' quello che l'app riconosce.

### Oggetti aggiunti e fonti online

- **Nell'archivio come oggetti solo DSO e comete** (ADR 0013). Un DSO trovato online si salva, con
  fonte e citazione, in una tabella di **oggetti aggiunti**, non nel catalogo (che si rifa' a ogni
  versione); da li' la scansione lo riconosce. Una cometa si tiene per sigla.
- Fonti a richiesta, in cache, mai dalla scansione (`catalogo.md`): Sesame del CDS per i DSO, JPL
  Horizons e Minor Planet Center per comete e NEO; le altre in `piano-della-notte.md`.

## Cosa NON fa

Non comanda montatura, camera o tetto. Non fa punteggi d'insieme: le liste ordinano per un numero. Non scarica il
cielo per l'uso senza rete. Non salva un progetto su un setup di prova. Non propone progetti
dall'archivio da solo: chiede una volta dopo la prima scansione, poi decide l'utente. Non giudica dove nessuna fonte fissa un confine: mostra il numero. Fuori, idee per
dopo: macchie solari, esposizioni previste col S/N (`ereditato.md` F, parcheggio).

Al porting nascono: le tabelle progetti, pannelli con inquadratura, obiettivi per filtro, oggetti
aggiunti (`schema.sql`); la dipendenza `aladin-lite` 3.8.1; il file dei sensori, con un test che
lo confronta coi frame veri; le chiavi delle soglie in `db/config.py`.
