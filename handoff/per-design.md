# Per Claude Design -- la coda

Ogni richiesta per Design entra qui nel momento in cui nasce, mai solo in chat (Marco, 6/11/2026).
All'avvio di ogni sessione `tools/stato.py` conta le voci e dice se in `handoff/design/` c'e' una
consegna nuova.

**Come si usa.** Marco incolla a Design le voci `[data]` e dice «dato»: diventano `[data]`.
Quando la consegna nuova arriva in `handoff/design/`, Claude Code controlla ogni voce `[data]`
sulle tavole: `[fatta vN]` se c'e', di nuovo `[data]` con cio' che manca se no. Le voci fatte
escono alla consegna dopo. Il testo lungo di un brief sta nel suo file accanto (`design-v59.md`).

Consegna controllata: 4cf0475d (v92, 8/12, zip di Marco dall'artefatto «Astrolog v2»), in `handoff/design/` al posto della v84.

**Dal 6/12 (Marco) Design lavora in un artefatto di claude.ai**, non piu' nel progetto Design (che
chiude): la consegna nuova arriva come link a un artefatto, non in `handoff/design/`. Claude Code
la legge con l'azione `read` dell'artefatto, la copia in `handoff/design/` e controlla le voci
`[data]` come sopra. `tools/stato.py` non vede l'artefatto: la consegna la annuncia Marco.

## Da dare

(nessuna)

## Date, da controllare alla consegna

- [data] Niente SharpCap, da nessuna parte, 7/12 (Marco; `piano-della-notte.md`, ADR 0029): (a) in <!-- software-ok -->
  `Piano della notte.dc.html` togliere «Esporta per SharpCap», la riga «Un file di sequenza per <!-- software-ok -->
  SharpCap Pro: parte da solo all'avvio.», i due avvisi (plate solving sul disco, video in SER), lo <!-- software-ok -->
  stato «esportato per SharpCap» e «export per SharpCap» nella linguetta Sistema solare: per ora la <!-- software-ok -->
  linguetta non esporta, come e con che cosa si riprende si decide di nuovo con Marco; (b) gli
  «Eventi di stanotte» sono **solo informazione**: non si trascinano sulla linea del tempo, niente
  blocco ne' lucchetto nel piano; (c) in `componenti/PlannerSolare2` e `componenti/PlannerEventi2`
  togliere ogni sequenza o export per SharpCap. <!-- software-ok -->
  **Manca nella v92 (8/12), tutta**: `Piano della notte.dc.html` 333, 636, 726;
  `componenti/PlannerSolare2.dc.html` 68, 145, 577-578; `componenti/PlannerEventi2.dc.html` 54,
  114, 304-305; `Sistema.dc.html` 339, 346. <!-- software-ok -->

- [data] Planner › Crea, passo 44.3 C4, 7/12 (Marco; `planner.md`, «Crea»): (a) ogni riga di filtro porta,
  oltre a ore e posa, **gain, offset e binning**, partenza da Impostazioni › N.I.N.A., cambiabili
  qui; (b) una spunta **«Frame per le stelle»** apre una riga sotto i filtri con filtri, posa,
  totale, gain, offset, binning propri: camera a colori un filtro (esempio L-Pro, 30 s, 1 h), mono
  R, G, B col totale in parti uguali (1 h: 20 min per canale); (c) una sezione nuova **Impostazioni
  › N.I.N.A.** (Marco 7/12, sera): «dithering ogni N frame» (i frame di fila prima di riscegliere il
  filtro) e una tabella con una riga per camera di Attrezzatura, colonne banda larga e banda stretta,
  ognuna gain, offset, binning di partenza; la chiave per il plugin, da copiare. Filtro
  dell'autofocus e offset di fuoco restano in N.I.N.A. Al telefono le righe non scorrono di lato.
  **Manca nella v92 (8/12), tutta**: nessuna tavola ha gain, offset, binning per riga, «Frame per
  le stelle», ne' la sezione Impostazioni › N.I.N.A.

- [data] Planner › Cielo profondo senza carta, passo 44.3 C6, 7/12: la Carta del cielo (cupola, sfera,
  dentro, barra dell'ora, legenda, zoom, «Cosa mostrare», crediti) arriva al passo 45. Fino ad
  allora nel modo Cielo l'app tiene ricerca, Criteri, lista e scheda dell'oggetto sopra un fondo
  senza cielo, e le righe dicono il punto piu' alto della notte invece della pillola «alle {hh}».
  Disegnare lo stato «senza carta» anche per il modo Cielo (desktop e telefono). Nella tavola v84
  anche: (a) «Confronta col campo di, tratteggiato» (Planner 198) sembra una frase mutila; (b)
  `basso.testo` (1067) e' definito ma nessun nodo lo mostra; (c) mancano le parole per: lista in
  preparazione o vecchia, ricerca online senza rete (Sesame `offline`), setup senza campo (camera
  o focale mancanti), seeing senza previsione, oggetto non trovato.
  **Manca nella v92 (8/12), tutta**: lo stato «senza carta» c'e' solo per il Cielo profondo da un
  progetto (v83, `Planner.dc.html` 585-587); (a), (b), (c) come nella v84.

- [data] Dal plugin N.I.N.A., 8/12 (Marco; `docs/piano.json` passi 44.5 e 44.7): (a) nell'Inquadratura
  del Planner, desktop e telefono, il gesto «Usa la rotazione della camera» (risposta di Design
  8/12): mette la rotazione all'ultima misurata dal plate solve della postazione del setup scelto,
  anche a N.I.N.A. spento, e dice da dove viene («158° · misurata l'8 dicembre alle 23:41 su M 81
  · FRA400»); stati: nessuna nota, vecchia (la camera puo' essere stata smontata), setup diverso
  (avvisa, non copia), postazione col rotatore; (b) in Impostazioni › N.I.N.A. (sezione decisa da
  Marco 7/12, non Servizi) le postazioni: nome, ultima volta sentita, chiave vista una volta sola
  poi «…a3f9», «Nuova chiave», «Spegni»; (c) una pagina nuova «Torre di controllo», coi dati che N.I.N.A. 3.2 da' davvero
  (risposta del plugin, 8/12). Una scheda dal vivo per postazione, da 1 a N, una accanto
  all'altra (Mac, iPhone, Apple TV; una postazione sola: la scheda occupa la pagina). Nella
  scheda:
  - **Sequenza**: in corso, ferma, in pausa col perche' (nuvole, sicurezza, attesa
    dell'oggetto); oggetto e blocco del piano, filtro, posa in corso, frame del blocco {n} di {N},
    prossimo cambio, tempo al flip;
  - **Guida**: RMS totale, RA e Dec in ″; il grafico degli errori RA e Dec lungo la notte
    (passi ogni 1-4 s); con PHD2 anche SNR e HFD della stella; «stella persa»;
  - **Frame**: HFR e numero di stelle dell'ultima posa con la linea della notte; mediana
    dell'ADU; l'istogramma dell'ultima posa (100 classi); miniatura da 512 px stirata come
    N.I.N.A.; niente FWHM ne' eccentricita' (N.I.N.A. non li da');
  - **Autofocus**: l'ultimo con la sua curva (punti posizione-HFR, il fit, la posizione
    scelta, R²), temperatura, filtro, durata; i falliti senza il perche' quando N.I.N.A. non lo
    dice; gli autofocus della notte;
  - **Attrezzatura**: camera (temperatura, setpoint, raffreddamento %), montatura
    (parcheggiata, lato del pilastro, inseguimento), focheggiatore, rotatore, tetto o cupola,
    monitor di sicurezza, stazione meteo (nuvole, vento, umidita', rugiada), disco libero;
  - **Ultimo errore**: testo, da N.I.N.A. o dal plugin;
  - «fuori linea da {n} min» quando lo stato non arriva: la scheda resta con l'ultimo stato,
    spenta.
  Un blocco manca se l'attrezzatura non c'e' (senza guida, senza focheggiatore, senza
  raffreddamento, senza ruota, senza cupola, sicurezza o meteo; camera a colori senza filtro):
  disegnare una postazione completa e una con poca attrezzatura. Il diario della notte dagli
  eventi (avvio, cambio d'oggetto, pause, autofocus, guida persa e ripresa, flip, dither, nuvole,
  oggetto saltato, chiusura per sicurezza, errori, fine). Stati: nessuna postazione (come si
  aggiunge), tutte fuori linea, giorno (nessuna notte in corso). Solo lettura, nessun comando.
  **Nella v92 (8/12)**: (a) fatta v89 (`Planner.dc.html` 678-679, «Usa» nella riga «Rotazione
  della camera», scelta di Marco); (b) manca: Impostazioni non ha la sezione N.I.N.A. ne' «Nuova
  chiave»; (c) fatta in parte v92-v92.3 (`Torre di controllo` + `stati`: schede, diario, guida RA
  e Dec, HFR e stelle, pausa col motivo, fuori linea, chiuso, nessuna postazione). Mancano:
  istogramma e mediana dell'ADU; la curva dell'autofocus coi punti, il fit e R²; «Ultimo errore»;
  nell'Attrezzatura lato del pilastro e rugiada; la miniatura da 512 px; «stella persa»; gli stati
  «tutte fuori linea» e «giorno».

- [fatta v84] Impostazioni › Planner, passo 44 C3c, 6/12: (a) la nota di «Luna per oggetto» dice
  «Sotto −5° la Luna non conta.» fisso (`Impostazioni.dc.html` 652), ma l'altezza da cui la Luna
  conta e' la scelta di Impostazioni › Luna (−5°, l'orizzonte, 5°, 10°; partenza l'orizzonte):
  nell'app «Sotto {quella scelta} la Luna non conta.»; (b) l'errore dei due campi della Luna e'
  «Un numero.» (647): nell'app «Un numero da 0 a 180.» per i gradi e «da 1 a 15» per i giorni,
  come le soglie sopra. Da correggere nella tavola.

- [fatta v91] Dashboard › Progetti in corso, passo 44, 6/12: (a) «finestra fino a {mese}» al posto
  di «finestra 6 settimane» (Marco: i mesi buoni hanno la risoluzione del mese); (b) un tipo nuovo,
  «banda larga e stretta», per filtri larghi e stretti insieme; (c) lo stato senza cielo (corpo
  mobile, sito senza fuso): «—» nelle tre celle di stanotte; (d) con due progetti le righe si
  allargano a tutta l'altezza della carta accanto alle prossime notti (`al-dash__griglia-7`
  `flex: 1`): disegnare la carta con pochi progetti. Da mettere nella tavola.

- [fatta v84] Progetti, ordine «Data», passo 44, 6/12: in `Progetti.dc.html` 214 `ordF` torna 0
  per «Data», mentre il commento (210) dice «per data dell'ultima notte». Nell'app ordina per
  ultima notte, la piu' recente in cima: da correggere nella tavola.

- [fatta v83] Archivio › etichetta dei progetti, passo 44, 6/12: i progetti ora esistono (pagina
  Progetti, gruppi In corso, Fermi, Finiti). `archivio.md` vuole la riga dell'Archivio come
  riepilogo di un progetto concluso, ma la tavola v82 non disegna come la carta, l'elenco e la
  finestra dell'oggetto dicono che quel gruppo di frame e' un progetto (in corso o finito), ne'
  il passaggio a Progetti. Da disegnare: l'etichetta sulla carta e nell'elenco, il suo testo, e
  dove porta il clic.
  Aggiunta 6/12, passo 44.1 (Marco): (a) un progetto in corso esce dall'Archivio (solo i frame
  del suo setup; gli altri setup dello stesso oggetto restano) e ci torna quando e' finito:
  l'etichetta quindi vale per i finiti; (b) da disegnare il gesto «E' un progetto in corso» su un
  oggetto dell'Archivio (carta, elenco o finestra dell'oggetto: scegliete voi), che apre il
  Planner (Cielo profondo) gia' compilato dall'archivio: il Planner e' il posto unico per creare
  un progetto (Marco). Cosa manca nel Planner: voce «Planner › Cielo profondo» qui sotto.

- [fatta v83] Planner › Cielo profondo, passo 44.3, 6/12 (Marco): la tavola v82 e' la base; tre
  cose nuove e una vista senza carta. 1) Il Planner aperto da un progetto o da un oggetto
  dell'Archivio («Reinquadra ↗», «Scrivi l'obiettivo», il gesto dell'Archivio) arriva gia'
  compilato: (a) il nome del progetto modificabile nel pannello «Il piano di {oggetto}» (oggi solo
  in Modifica di Progetti); (b) nella parte dei filtri, accanto all'obiettivo di ogni filtro, le ore gia' fatte
  per quel filtro (come `f.fatte` in Modifica), i filtri ripresi senza obiettivo compresi, e i
  filtri aggiunti a mano; (c) l'inquadratura di partenza presa dai frame (centro, rotazione,
  mosaico) mostrata come tale («dai tuoi frame») e confermabile o spostabile; (d) con due setup
  sullo stesso oggetto, quale si sceglie e dove. Caso di prova: NGC 1499 (Nebulosa California),
  ripresa in piu' notti, un setup. 2) Vista senza carta: la carta del cielo (Aladin, Dentro,
  Cupola, Sfera) arriva in un passo successivo, e anche dopo serve quando l'immagine non si
  scarica (niente rete, NAS isolato). Da disegnare uno schema semplice al centro: l'ellisse
  dell'oggetto alla sua scala e col suo angolo, il rettangolo del campo del setup (o i pannelli
  del mosaico con la sovrapposizione), nord in alto ed est a sinistra, la maniglia della
  rotazione, il confronto tratteggiato con un secondo setup; stati entra / se lo ruoti / esce.
  Telefono compreso.

- [data 6/12, da portare dopo le pagine desktop] Telefono come app, 6/12 (Marco: «portarla a
  livello di applicazione stile iPhone / Android»; `docs/idee.md`): oggi alcune pagine sul
  telefono sono la pagina desktop impilata. L'app installata (PWA a tutto schermo) deve sembrare
  un'app, non un sito. 1) Prima le regole, in Sistema: navigazione a pila (elenco, dettaglio con
  «indietro» e gesto dal bordo), barra in basso a 4-5 schede, fogli dal basso al posto di modali
  e menu, testata fissa col titolo grande che si riduce scorrendo, aree sicure (notch, barra
  Home), bersagli da 44 px, liste a righe piene al posto di carte su carte, un'azione principale
  per schermata. 2) Poi ogni pagina con le regole, segnando cosa cambia: nessun dato nuovo, solo
  la forma. 3) Stati: vuoto, caricamento, errore, offline (il server non risponde da fuori casa).
  4) Prima Dashboard, Notti, Progetti, Meteo (le pagine della sera al telescopio), poi il resto.
  5) Icona e schermata d'avvio per l'installazione. Una consegna sola, portata in un passo suo.

- [fatta v91] Strumenti duplicati in *Da confermare*, passo 42.1, 5/12: la domanda vale ora per
  ogni genere (ottiche, montature, ruote portafiltri, focheggiatori, camere di guida), non solo
  per le camere. Nell'app oggi: la prova apre con la riga «Genere» (es. «focheggiatore») sopra
  «Simile a», «Sensore» solo per le camere; la frase della sezione e' «Strumenti dello stesso
  genere con nome quasi uguale (e, per le camere, stesso sensore): possono essere lo stesso
  strumento rilevato da due programmi. L'unione non è reversibile.» (testi di Marco 5/12). Da
  aggiornare: tavola `Da confermare.dc.html` 303 e 318, con un esempio fuori dalle camere.

- [fatta v91] Cerca online in *Da confermare*, passo 41.5, 3/12: la tavola non disegna la scheda
  di un nome che il catalogo non ha, senza cielo. Nell'app oggi, sopra le scelte: il pulsante a
  testo «Cerca online» con la nota «Manda solo il nome al CDS di Strasburgo.»; trovato, le righe
  del Planner («Non è nel catalogo dell'app. Trovato online:», «UGC 12158 · Z 452-45», «galassia
  · RA 22h 42m · Dec +20° 00′», «Sesame · SIMBAD (CDS)») e la scelta «Usa queste coordinate»;
  non trovato, la frase del Planner; «Senza rete: riprova più tardi.». Una voce del catalogo
  trovata online e' una scelta come le altre, con sotto «trovato online come PGC 2557 (Sesame,
  CDS)» (testi di Marco 3/12). Da disegnare: dove sta il blocco, lo stato «sto chiedendo».

- [fatta v91] Orbite di comete e asteroidi, passo 41.4, 2/12: in *Impostazioni* (dove stanno i
  servizi) un interruttore «Orbite di comete e asteroidi», spento di fabbrica (`orbits_auto`).
  Acceso, l'app scarica dal Minor Planet Center (credito obbligatorio a schermo) e riscarica da
  sola ogni mese. Stati da disegnare, da `GET /api/v1/orbits`: mai scaricate; ultimo
  scaricamento riuscito con data, quante comete e quanti asteroidi; ultimo fallito (rete giu',
  servizio che rifiuta, file illeggibile) con la data del prossimo tentativo; «Scarica ora»
  (`POST /api/v1/orbits/refresh`, solo da acceso). Il peso: 95 MB da scaricare, pochi MB tenuti.

- [fatta v90] Selezione dei frame, passo 40.1 C4, 1/12: (a) il gruppo d'oggetto porta anche offset e
  binning (ADR 0050): linguette «L · offset 30», «L · bin 2» quando un filtro ne ha due, e la riga
  del resoconto uguale; (b) i testi nuovi dei file scelti da Marco 1/12 («c'e' gia' un file con lo
  stesso nome», «"scartate" e' su un altro disco», «il file non e' piu' al suo posto», «il cestino
  e' cambiato: rileggi e conferma di nuovo») e la soglia che tace coi valori tutti uguali; (c) MAD
  diventa Qn (ADR 0039) e l'Altezza parte dalla soglia dell'oggetto (30° esteso, 45° stella), non
  da `<` 30 a valore; (d) la barra dello spostamento senza il nome della cartella lenta. Le
  differenze sono in `handoff/differenze-dalle-tavole.md`, «Selezione dei frame».

- [fatta v84] Giudizi di gruppo, passo 40.9, 29/11: DECISIONI.md:71 dice che SNR basso, fuoco e HFD
  alta "arrivano piu' avanti, con la regola dei 2,5 Qn". Il fuoco no (Marco 29/11, "5% sulle
  migliori"): «fuoco peggiore» = HFD oltre il 5% del 10° percentile della notte, la regola di
  N.I.N.A. (come DECISIONI.md:2138); SNR basso per la notte e per l'oggetto e HFD alta per
  l'oggetto restano a 2,5 Qn. Anche «al limite del setup» (FWHM sotto F; F oltre 3″: non
  giudicabile) e' scritto per frame. Correggere la riga 71; i giudizi si disegnano al porting.

- [fatta v90] Da confermare, domanda del filtro, passo 40.6, 28/11: la strada «Modello da catalogo»
  esce (ADR 0031, Marco 28/11: «Esce ora»), con lei gli stati «Filtri · nessun modello» e
  «Filtri · elenco dei modelli non disponibile» (`Da confermare.dc.html` 124-130, 190;
  `Da confermare stati.dc.html` 53) e il rifiuto «filtro contro le bande». Restano due strade,
  «Filtro esistente» e «Nuovo filtro». Da ridisegnare: la domanda a due strade, quale e' la
  predefinita, desktop e telefono. Anche: `OSC_LP` (anti inquinamento su camera a colori) non
  esce piu' dall'API; la classe `as-filtro--colori-lp` resta nel foglio, senza uso.
- [fatta v91] Attrezzatura, modulo del filtro, passo 39, 25/11: sotto ogni campo «Larghezza (nm)»
  (una per banda; un duo-band ne ha due) i suggerimenti **3 4 5 6 7 8 9 10 12 nm**, cliccabili:
  il clic scrive il numero nel campo, che resta libero (2,5, 3,5, 6,5 sono filtri veri) e vuoto
  vuol dire "non detta". Marco ha scelto campo + suggerimenti. Da disegnare: i suggerimenti, il
  valore scelto, desktop e telefono.
- [fatta v91] Cartelle che si sovrappongono, Primo avvio (passo Cartelle) e Impostazioni (Cartelle
  e scansione), passo 38, 25/11: dopo *Verifica*, una cartella che ne contiene altre gia' in
  elenco mostra l'esito «Contiene una cartella gia' in elenco» / «Contiene cartelle gia' in
  elenco» con le cartelle e i loro frame in una frase e il tasto **Sostituisci** al posto di
  *Aggiungi cartella*; una cartella dentro una gia' in elenco mostra «Gia' dentro una cartella in
  elenco», senza tasto. Oggi e' l'`Avviso` dell'esito, che ha un'azione sola: la schermata scelta
  da Marco aveva anche **Annulla** accanto a Sostituisci, e le cartelle una per riga. Da
  disegnare: l'esito con due azioni e l'elenco delle cartelle, desktop e telefono.
- [fatta v84] Parola «corredo» nei file della consegna (passo 17, 25/11): il glossario dice
  **setup, mai corredo**, e l'app ora lo dice ovunque. Restano nei vostri file: la classe
  `.as-produzioni__corredo` e l'area `corredo` di `.as-produzioni__voce` (`astrolog.css`, che
  nessuna pagina usa piu'), il commento di `consegna/astrolog.css:4279`, `corredi` e `corredoV`
  in `componenti/dati.js` e nelle tavole, e `DECISIONI.md`. Da rinominare alla prossima consegna.
- [fatta v91] Meteo, carta Condensa e cielo della notte (passo 15, 24/11): la soglia non e' piu' 3
  gradi fissi ma una **per ora** (modello di Beysens: nuvole, vento, quota del sito). L'app oggi:
  scarto con un decimale; sotto il valore «sotto la soglia di 4,9 °C dalle 22:00» o «mai sotto
  la soglia, al più 4,9 °C»; con la condensa accesa a destra una **linea tratteggiata «Soglia di
  rugiada»** nel grafico, in legenda e nel lettore dell'ora. Senza quota del sito la nota della
  carta aggiunge «quota del sito non nota: soglia calcolata al livello del mare»: Marco vuole li'
  un **link alle Impostazioni del sito**, che la nota di CardMeteo (solo testo) non permette. Da
  disegnare: la linea della soglia (desktop e telefono) e il link nella carta.
- [fatta v91] Meteo, carta Campionamento (passo 14, 24/11): ogni casella di setup ha ora, dopo la
  pillola del campionamento, una **seconda pillola** «seeing buono / incerto / non adatto» (il
  seeing rispetto al limite del setup, ADR 0039; Marco: per ogni setup) e, sotto la nota «ottimo
  con seeing fra…», una seconda nota «limite del setup 0,7″»; senza apertura dell'ottica la nota
  dice «seeing: manca l'apertura dell'ottica» e la seconda pillola non c'e'. Sul telefono le due
  pillole stanno a destra una sopra l'altra (affiancate stringevano le righe del setup) e il
  limite e' una riga sotto la scala. Da ridisegnare nella
  tavola Meteo (righe 80-83 e 152), desktop e telefono, coi setup veri dei dati simulati.
- [fatta v91] Riquadro della scansione nel menu dell'ingranaggio (Issue #20, 18/11): (a) la catena
  delle fasi -- oggi il riquadro dice solo la fase corrente («Lettura dei file»), il backend sa
  tutte le fasi della corsa (lettura, impronta, cielo, oggetti, notti) con fatto/in corso/da fare;
  serve il disegno di come si vedono insieme, desktop e telefono. (b) La ricevuta dell'ultima corsa
  (file trovati, nuovi, invariati, doppioni, mancanti, saltati, errori, per cartella) e il caso
  «cartella ritirata» (non si segue piu'): dove sta e come si apre. (c) Lo stato «interrotta» non
  c'e' nella tavola: l'app dice la fase dove si e' fermata, poi il giorno e l'ora («Lettura dei
  file · ieri, 07:40»); confermarlo nella tavola.

- [fatta v84] Primo avvio, il guscio (passo 33 B, collaudo 16/11): (a) stato «lettura delle
  impostazioni» a 1440: lo Scheletro (`appSk`, riga 186) esce in due colonne strette affiancate e
  «Leggo le impostazioni…» si taglia; sul telefono e' giusto. L'app lo copia com'e'. (b) La data
  di «Backup trovato» nell'app ha il mese corto («16 nov 2026, 17:37»), come in tutta l'app; la
  tavola «12 ottobre 2026». Allineare la tavola. Dettaglio in `differenze-dalle-tavole.md`,
  «Primo avvio -- il guscio».

- [fatta v84] Impostazioni, Servizi, Scansioni e Backup (passo 33 E, 16/11): (a) le chiavi dei
  servizi stanno nel file delle risposte accanto al database e tornano dopo un database rovinato;
  solo Esporta non le porta (Marco 16/11, ADR 0017): l'intro di Servizi dice «non vanno nel file
  esportato», la nota di Backup «Il file porta le risposte e le impostazioni. Esporta non porta le
  chiavi dei servizi né il percorso di ASTAP; ...»; (b) superata il 23/11: l'app stima il seeing
  dal jet e usa la frase della tavola; (c) «doppioni dello stesso
  file» e' «duplicati» (glossario); (d) la proposta «Ho trovato le tue risposte del ...» sta nel
  Primo avvio, non dentro Backup (la tavola la segna «Al primo avvio»); (e) l'esito di Verifica sta
  sotto la riga della chiave finche' «Ultimo tentativo» non e' vero; Cambia apre il campo con
  Annulla; (f) le regioni delle scansioni hanno bisogno di nomi unici e la barra di un nome (axe).
  Allineare la tavola. Dettaglio in `differenze-dalle-tavole.md`, «Impostazioni -- Servizi,
  Scansioni, Backup».

- [fatta v84] Impostazioni, Cartelle e ASTAP (passo 33 D, collaudo 15/11): (a) un percorso lungo
  senza spazi nei testi di `Avviso` («Stessi file in C:\...», il percorso di ASTAP) spinge la pagina
  di lato sul telefono: serve `overflow-wrap: anywhere` sui testi di `.al-c-avviso__*` e sulla riga
  «Il nuovo percorso di ...» di `.al-imp__cart-pannello`; l'app lo mette inline finche' il foglio
  non lo ha. (b) La classe `al-imp__cart` della tavola (righe 111, 310) non c'e' nel foglio. (c) La
  pillola «5°» della Luna sul telefono e' larga 41 px, sotto i 44. Differenze in
  `differenze-dalle-tavole.md`, «Impostazioni -- Cartelle e scansione, Meteo, ASTAP, Luna».

- [fatta v84] Impostazioni, Siti (passo 33 C, collaudo 15/11): sul telefono le quattro vie del cielo
  e le nove classi di Bortle sono alte 36 px (`.al-imp__riga-18`, tavola 274-275): sotto i 44 px.
  L'app le porta uguali alla tavola finche' il foglio non cambia. Le differenze della sezione in
  `differenze-dalle-tavole.md`, «Impostazioni -- Siti».

- [fatta v90] Attrezzatura, modulo di un pezzo (passo 33 D, Marco 14/11): (a) il bias della camera
  e' uno per offset dei file: un campo per offset «Bias (ADU), offset 50», «Bias (ADU)» se
  l'offset e' uno, «Bias (ADU), senza offset» se i file non lo scrivono; nella scheda «bias 500
  ADU, offset 50». (b) Elimina spento per l'ottica o la camera di un setup senza frame, con «Fa
  parte di {setup}: un setup è fatto della sua ottica e della sua camera.» (la tavola non ha il
  caso). (c) Prima di Salva niente riga «N frame da rielaborare: cambia il cielo dei frame»: il
  numero arriva dopo, ed e' solo quello vero. Dettagli in `differenze-dalle-tavole.md`.

- [fatta v84] Dashboard, dettaglio della Luna (Dashboard 624, Issue #70): la parentesi «(le soglie
  stanno nelle Impostazioni, gruppo Luna)» non e' vera. I gradini 25/65 del calendario vengono
  dalla scala della Luna del Meteo, fissa; le Impostazioni (25% o 4 h senza Luna) decidono solo la
  notte buona per la banda larga, che la Dashboard non mostra. Marco 13/11: l'app scrive «(le
  soglie vengono dalla scala della Luna del Meteo)»; la tavola si allinea.
- [fatta v90] Da confermare, porting delle domande (12/11): (a) «Perche' l'app dubita» dice due
  righe, «metodo: plate solving» (o «nome nei file», «nome storico nei file») e «fiducia bassa» o
  «alta» (Marco, 12/11): la fiducia «media» e la frase dopo i due punti non esistono; (b)
  l'aiuto del mosaico dice il nome proposto («Nome proposto dall'app: Sadr. Si cambia.»): il
  backend propone l'oggetto di catalogo al centro, non sempre quello con piu' frame; (c) il campo
  Ottica accanto ad «Altra camera» c'e' solo se la scheda non chiede l'ottica a parte; (d) Frame
  senza data senza sito dichiarato: «La notte comincia la sera di quel giorno.»; (e) gli oggetti
  identificati vengono nell'ordine dell'API, piu' frame prima; (f) errore della tavola, uguale
  nell'app: nella risposta scelta (`al-scelta--risposta`, `aria-checked`) il tondo e la riga
  sotto quasi spariscono, bordo `rgb(31,20,6)` su fondo `rgb(24,24,28)` (si vede in «Resta M 31»).
  Allineare la tavola. Dettaglio in `differenze-dalle-tavole.md`.
- [fatta v90] Attrezzatura, porting del dettaglio del setup (13/11): (a) le schede scrivono i numeri
  col punto («pixel 3.76 µm», `vir`): la virgola, come il resto; (b) una parte scelta a mano sta
  accanto ai pezzi che i file nominano, ognuno coi suoi frame (fuori dalla montatura la scelta vale
  solo dove il file tace); (c) il programma di ripresa non ha «Seleziona»: lo dicono solo i file;
  (d) cio' che manca a un conto e' il primo dato che manca («manca il pixel della camera» anche
  nel rapporto guida/ripresa); (e) nel confronto dei campi l'etichetta e' il `title` dell'API
  (nome, modello o nome senza la marca scritta sul pezzo, senza lista di marche): un nome lungo
  («Askar 103Apo · ATR2600M») esce dal riquadro piccolo e copre la Luna. Disegnare l'etichetta
  lunga su un campo stretto. Allineare la tavola. Dettaglio in `differenze-dalle-tavole.md`.
- [fatta v90] Attrezzatura, porting del treno ottico (14/11): (a) `@keyframes alDraw` (il treno che
  si disegna in 0,9 s) vive solo nell'helmet delle tavole, non in `astrolog.css`: portarlo nel
  foglio coi movimenti nominati (riga 542 e seguenti), col movimento ridotto; (b) nell'app il
  disegno legge lo schema ottico della scheda: un obiettivo fotografico o «altro» si disegna
  rifrattore come uno schema non scritto; se serve un disegno suo, disegnarlo; (c) nomi lunghi
  (driver ASCOM): la tavola spinge la prima pillola fuori dal riquadro a sinistra; l'app (Marco,
  14/11) passa ai numeri con la legenda del telefono anche sul desktop. Disegnare lo stato.
- [fatta v84] Attrezzatura, «Aggiungi strumento» coi tasselli (17/11): (a) coi tasselli in vista la
  tavola disegna anche il contenitore dei blocchi vuoto (`blocchi: []` e' vero per `sc-if`), 18 px
  in piu' prima di Salva; l'app non lo disegna; (b) nel filtro nuovo «Quante bande» non ha
  nessuna pillola scelta mentre una banda e' gia' in vista: l'app sceglie «1». Allineare la tavola.
- [fatta v84] Impostazioni › Selezione dei frame (porting 1/12): (a) Altezza parte dalla soglia
  dell'oggetto (esteso 30°, stella 45°, ADR 0039): campo vuoto con «—», fonte scritta; (b)
  Eccentricita' solo `>` `≥` (v63 2.2) e Altezza dell'oggetto solo `<` `≤`: le altre voci spente;
  (c) «spenta · spenta: cambia con la Luna» ripete; (d) unita' «30 °» con lo spazio; (e) al
  telefono le pillole dei filtri a una lettera sono larghe 24-28 px (sotto 44); (f) manca lo stato
  vuoto (nessun setup con frame); (g) il gruppo porta offset e binning. Allineare la tavola.

## Fatte

Le sette voci del 10/11 (brief archiviato in `handoff/design/docs/archivio/brief-porting-v78.md`)
sono fatte nella v79, portate nell'app l'11/11: fonte del sito fuori dalla pillola, striscia da
176 px, Impostazioni/Primo avvio/Sistema misurate (Sistema non e' una pagina dell'app), calendario
delle Notti sulla riga intera, sito lungo in Tutto della notte e Cerca, icona della scheda
(`frontend/src/icona.svg`, `icona-16.svg`, Issue #56). Gli errori delle tavole restano: in «Da dare».

Le tre voci date il 10/11 sono fatte nella v78, controllate nell'app e sulle tavole il 10/11 (a
700, 760, 860, 960, 1000, 1100, 1280, 1440 e 390 nessuno scorrimento di lato, nemmeno con la barra
vera): pagine fra 700 e 1000 px, sito dal nome lungo, errori della tavola v77 (lo schermo alto 0
di `Riepilogo stati` non ricontrollato: pagina non ancora portata). I resti sono in «Da dare».

Le 14 voci date il 10/11 sono fatte nella v77 (brief archiviato in
`handoff/design/docs/archivio/brief-porting-v76.md`).

- Resta per il porting, non per Design: le etichette degli assi di Statistiche 446 e 449 usano
  `toFixed(1)` col punto; nell'app i numeri li formatta il frontend con la virgola.
- Risposta a Design (v68): le quattro vie del cielo del sito sono quelle dell'app (Dalle misure =
  `frames`, Bortle a mano = `scale`, SQM a mano = `measured`, Dalla mappa = `service`; `sito.md`
  74-76); il servizio e' quello della mappa della luce artificiale.
