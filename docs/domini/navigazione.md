# La navigazione -- contratto

Il **telaio** dell'app: la testa con le pagine, Altro, Stanotte, Da confermare, Cerca e
l'ingranaggio; sul telefono la testa e la bolla di vetro. La forma viene dalla tavola congelata
**Telaio v76** di Claude Design (`handoff/design/pagine/componenti/Telaio.dc.html`, con `Menu` e
`DaConfermare`), che vince sui contratti piu' vecchi (Marco, 27/10/2026); qui c'e' **dove va cosa**
e perche'. I nomi vengono da [`glossario.md`](glossario.md). Cio' che la tavola ha e l'app no sta in
`handoff/differenze-dalle-tavole.md`, sezione *Telaio*.

## Cosa chiede l'utente

Le prove del frontend si chiamano col loro titolo; stanno in `frontend/tests/scheletro.test.tsx`
(telaio e scansione), `stanotte.test.tsx`, `ricerca.test.tsx`, `veste.test.tsx` e
`navigazione.test.tsx`.

| richiesta | prova |
|---|---|
| Da qualunque pagina vedo dove sono e dove posso andare | *le pillole stanno nell'ordine di pagine.tsx, e la pagina aperta e' accesa*, *la testa dice la pagina e porta a Da confermare e a Cerca* |
| Le pagine meno usate stanno in Altro, coi loro sottotitoli | *Altro apre le quattro pagine coi loro sottotitoli, col fuoco sulla prima; le frecce girano* |
| Le due pagine per pianificare stanno insieme; la Ricerca la tolgo dal menu se non la uso | *Pianifica sta dopo Dashboard, apre Piano della notte e Planner, ed e' accesa sulle sue pagine*, *spenta in Impostazioni la Ricerca non ha la voce; il suo indirizzo si apre lo stesso*, *l'interruttore Ricerca e' acceso di fabbrica ...* (`impostazioni-generale.test.tsx`) |
| Vedo chi fa i dati e i programmi che l'app usa | *dice chi fa cio' che l'app usa, col collegamento, Cracovia e GCVS compresi* (`impostazioni-generale.test.tsx`) |
| Una voce senza pagina mi dice che arriva, invece di sparire | *una voce senza pagina apre la pagina che dice che sta arrivando* |
| Un indirizzo che non esiste me lo dice e mi riporta alla Dashboard | *lo dice, e porta alla Dashboard* (`navigazione.test.tsx`), *la Carta del cielo non e' piu' una pagina: vive nel Planner* |
| Vedo quante domande aspettano e arrivo alla sezione giusta | *la pillola dice quante domande aspettano e apre le sezioni con Rispondi*, *dalla barra si arriva a Da confermare, e l indirizzo cambia*, *quando il lavoro finisce, il conto si rilegge* |
| Scansiono dall'ingranaggio, e vedo quando e come e' andata l'ultima | *a riposo apre Scansiona con l'ultima scansione, e Tutte le impostazioni*, *l'ultima scansione senza file nuovi e con file non letti lo dice*, *premere Scansiona chiede di leggere TUTTE le cartelle*, *la ricevuta dell'ultima scansione si apre: i totali, le cartelle una per una, la ritirata*, *prima della prima scansione finita non c'e' ricevuta*, `test_the_last_scan_receipt_sums_the_gesture_and_says_each_folder` |
| Mentre lavora vedo a che fase e' arrivata, e dove si e' fermata | *la catena delle fasi: fatto, in corso con la percentuale, da fare (Issue #20)*, *interrotta: la catena dice «ferma qui» col segno «!» dove si e' fermata* |
| Mentre lavora la vedo e la fermo da ogni pagina; interrotta la riprendo, bloccata so perche' | *in corso l'ingranaggio lo dice, e il menu porta fase, barra, file letti e Interrompi anche da un'altra pagina*, *la percentuale della barra e' quella del backend, non un conto suo*, *interrotta: il segno, l'ora, quanto ha letto e Riprendi*, *bloccata: dice perche', porta ai Dettagli e si fa ripartire*, *bloccata da una cartella persa: la colpa va alla cartella solo se la lettura e' caduta* |
| Cio' che non si e' potuto leggere me lo dice in testa alla pagina, e *Dettagli* porta dove si ripara | *le cartelle saltate si dicono, non si buttano*, *una cartella persa mentre la leggeva si dice in testa al corpo*, *Dettagli porta alle Cartelle solo quando il rifiuto e' delle cartelle* |
| La pastiglia mi dice da dove osservo e apre Stanotte; senza sito mi porta ad aggiungerlo | *dice Stanotte e il sito, e apre il pannello*, *senza sito porta ad aggiungerlo* (`stanotte.test.tsx`) |
| In Stanotte vedo il sito, la Luna con la sua frase per la banda larga e il meteo, con l'ora del sito | *dice la notte, il sito col suo cielo, la Luna e il meteo, con l'ora del sito*, *la Luna nel buio ... si dice*, *una Luna che non sorge lo dice a parole*, *un cielo mai dichiarato si legge, non sparisce*, *senza la previsione lo dice; una notte incerta e una senza ore di posa pure*, *un sito col fuso irriconoscibile si legge lo stesso, e dice cosa manca* |
| Sul telefono la bolla e' la pagina; toccata mi da' le cinque schede, Altro le altre | *la bolla chiusa mostra la pagina; toccata apre le cinque schede*, *una pagina fuori dalle cinque e' la sesta scheda*, *Altro apre le sette pagine e la scansione se c'e'; niente modo chiaro* |
| Cio' che apro si chiude con Esc o toccando fuori, e il fuoco torna dov'era | *Esc chiude il menu e riporta il fuoco su Altro; un clic fuori lo chiude*, *Esc chiude Stanotte e il fuoco torna alla pastiglia; un clic fuori la chiude* |
| Il corpo sta nella colonna del telaio; sul telefono resta il contenitore della copia vecchia | *la testa e il corpo stanno nella colonna del telaio v76*, *il corpo del telefono e' il contenitore che la copia vecchia misura* (`veste.test.tsx`) |
| Se fermo e poi riprendo, riprende davvero | `test_resume_after_a_stop_reads_the_files_that_were_left` (`backend/tests/test_api_scan_all.py`) |
| Cerco un oggetto per ogni suo nome, anche quello comune, e vedo quanto ci ho ripreso | `test_an_object_is_found_by_any_of_its_names`, `test_the_search_reads_a_name_as_the_planner_does` (`backend/tests/test_search.py`, come le tre sotto) |
| Cerco una notte per data, come la scrivo, o per l'oggetto ripreso | `test_a_night_is_found_by_date_in_the_common_forms`, `test_what_is_not_one_of_your_dates_finds_no_night`, `test_a_night_is_found_by_the_object_shot_in_it` |
| Trovo la notte di un mosaico col nome che gli ho dato, libero o di catalogo, anche se i suoi pannelli sono altri oggetti | `test_a_night_is_found_by_the_name_given_to_its_mosaic` |
| Cerco un progetto per nome o per oggetto, e vedo a che punto e' | `test_a_project_is_found_by_its_name_or_its_object_with_its_hours`, `test_an_object_says_its_catalog_slug_for_the_planner` |
| Cerco un pezzo, un filtro o un sito per nome | `test_a_piece_and_a_filter_are_found_by_name_with_what_is_known_of_them`, `test_no_filter_is_not_a_filter_you_own`, `test_a_site_is_found_by_name_with_its_nights` |
| Il campo vuoto non trova niente; ogni gruppo dice quanti altri ce ne sono | `test_a_blank_search_finds_nothing_not_everything`, `test_each_group_says_how_many_beyond_the_few_it_shows` |
| Le notti mi dicono perche' ci sono; una data cerca solo per data | `test_nights_found_by_date_say_which_dates_were_read`, `test_a_date_finds_nights_by_date_alone`, `test_nights_found_by_an_object_name_it` |
| Gli esempi dell'aiuto sono miei; con l'archivio vuoto non trovo niente dell'archivio | `test_the_examples_come_from_your_own_archive`, `test_without_gear_or_site_there_is_no_example`, `test_an_empty_archive_finds_nothing_of_the_archive` |
| Cerca sta nella testa (o con Ctrl K) e apre la finestra | *chiusa e' un bottone; toccata apre la finestra col campo col fuoco e dice cosa si cerca*, *il campo vuoto prende gli esempi ...*, *Ctrl K la apre da ogni pagina*, *sul telefono Cerca e' un tondo nella testa, apre la pagina intera e Annulla la chiude* (`ricerca.test.tsx`, come le tre sotto) |
| Scrivo e vedo i trovati per gruppo, con frame e ore, o perche' le ore non ci sono; anche pagine e impostazioni | *mostra i gruppi, ognuno con quante voci ha in tutto, e le notti dicono perche'*, *le notti trovate per data dicono le date lette ...*, *trova le pagine e le voci delle Impostazioni, e le apre*, *un gruppo senza voci non si mostra*, *niente trovato lo dice ...*, *se AstroLog non risponde lo dice, senza righe*, *con l'archivio vuoto ...*, *con la scansione in corso dice la percentuale del backend*, *trova i progetti col loro gruppo ...*, *accanto a un oggetto del catalogo «Planner ↗» ...*, *trova le voci di Generale, l'orizzonte e Meteo apre su ...* |
| Scelgo con le frecce e apro con Invio o col tocco; ogni voce apre la pagina che gia' la mostra | *le frecce scelgono e Invio apre*, *la voce ... apre la pagina che gia' la mostra* |
| Esc o il velo chiudono e il fuoco torna al bottone | *Esc chiude e riporta il fuoco al bottone*, *aperta, il bottone Cerca lo dice; un tocco sul velo la chiude e il fuoco torna*, *un tocco dentro la finestra non la chiude*, *la finestra aperta non ha difetti di accessibilita'* |

## Le decisioni

**Le pagine, in un posto solo** (`frontend/src/pagine.tsx`; Marco, 24/12/2026, tavole `Telaio` e
`Menu`): prima cio' che si usa ogni notte. Sul desktop **pillole** e due menu, con ogni pagina
di un menu col suo sottotitolo: Dashboard, **Pianifica** (Piano della notte e Planner, che da soli
si confondevano), **Ricerca** se accesa in Impostazioni, Generale (`research_on`, accesa di
fabbrica; spenta, l'indirizzo si apre lo stesso; [`ricerca.md`](ricerca.md)), Progetti, Notti,
Meteo; in **Altro** Archivio, Statistiche, Selezione dei frame, Attrezzatura. Un menu e' acceso
quando la pagina aperta e' sua. Da confermare ha la sua pillola, Impostazioni l'ingranaggio. La
**Carta del cielo non e' una pagina**: vive nel Planner (Marco, 10/11/2026). La prima pagina si
chiama **Dashboard** (glossario del disegno). La **Torre di controllo** e' un tondo sempre in
vista nella testa, solo se un computer col plugin e' collegato, con l'anello che gira mentre un
setup riprende (Marco 24/12); accanto a lei Cerca e' la sola lente. I **Crediti** sono una
sezione di Impostazioni: solo cio' che l'app usa gia'.

**Ogni voce si vede, anche senza la sua pagina** (Marco, 7/10/2026): apre una pagina che dice che
sta arrivando (oggi nessuna sul desktop: Statistiche c'e' dal 28/12/2026). I
**rimandi dentro le pagine** invece restano spenti finche' la pagina che aprirebbero non esiste.

**Impostazioni e' una pagina con dentro le sue sezioni** (Marco, 16/9/2026). L'elenco e' `SEZIONI`
in `Impostazioni.tsx`; manca Diagnostica (ADR 0008). **Notifiche** (26/12/2026) sta dopo N.I.N.A., **Accesso** (nome e password da un altro
dispositivo, ADR 0058, Marco 27/12) dopo Notifiche. N.I.N.A. tiene il piano della notte per setup e
le camere (Marco 21/12), Crediti sta in fondo (Marco 24/12). Ogni sezione ha
il suo indirizzo, in parole che l'utente legge (`/impostazioni/cartelle`); il tasto indietro
funziona e il collegamento si manda. **Tutto cio' che il primo avvio chiede sta anche in
Impostazioni** (Marco, 21/10/2026). **Servizi** tiene le chiavi in un posto solo. **Luna**: la
regola della Luna di tutta l'app, ING 25/65% dall'orizzonte, modificabile (`meteo.md`).

**Un foglio solo sul desktop** (Marco, 20/12/2026): portata l'ultima pagina, il foglio vecchio
(`as-`, il v37.3) e le regole dell'app che gli stavano accanto sono tolti; `main.tsx` importa la consegna
(`consegna/astrolog.css`). Il tema salvato veste tutto il telaio, corpo compreso (`Tema`): sul
desktop il corpo e' un `main` nella colonna del telaio, `al-colonna al-spazio-5` come la tavola.
**Il telefono fino al passo 48** tiene la copia vecchia v58 (`stili/vecchio/consegna.css`, ristretta
al suo telaio) e le sue regole (`stili/vecchio/telefono.css`): li' il corpo (`.app-corpo`) e' il
contenitore `telaio` che la copia misura, e rimette i suoi bersagli da 44 px. Una pagina portata
sta sotto `componenti/Pagina` (il suo `Tema` e il formato) e mette le carte direttamente nella
colonna del telaio.

**La testa del desktop** (Telaio, 24/12): il logo, le pillole, Pianifica e Altro; a destra la pastiglia di
Stanotte, Da confermare, Cerca e l'ingranaggio. La pagina non ripete il suo titolo a schermo; per
chi usa un lettore di schermo il corpo porta un titolo nascosto.
- **Da confermare** dice il conto col battito della tavola e apre un pannello: il numero, e le
  sezioni con domande ("1 domanda", "N domande"), ognuna con *Rispondi* che apre la pagina su
  quella sezione (`/da-confermare#ancora`). Conti e sezioni arrivano da `GET /review`
  (`to_confirm`, `sections`). Sulla pagina Da confermare la pillola non c'e'.
- **La scansione** sta nell'ingranaggio, perche' **il lavoro sopravvive alla pagina**. Sul tondo
  un segno: l'anello che gira mentre lavora, "!" ambra interrotta o bloccata, e il nome lo dice
  ("Impostazioni · scansione in corso"). A riposo il menu ha *Scansiona* con l'ultima scansione
  ("ultima scansione {giorno}, {ora} · 214 file nuovi, nessun problema"; con file non letti
  "· 3 file non letti"; "nessun file nuovo"; Marco, 10/11/2026) e *Tutte le impostazioni*; sopra,
  chiusa, la *Ricevuta dell'ultima scansione* (Menu v139, Issue #20): aperta dice i totali del
  gesto (trovati, nuovi, invariati, duplicati, mancanti, saltati, errori) e ogni cartella con
  i suoi conti diversi da zero, la ritirata detta come tale; i conti arrivano da `last_scan`.
  Accesa, al posto di Scansiona c'e' il riquadro: titolo, fase, la catena delle fasi della corsa
  (le fasi del worker in ordine: fatto, in corso con `pct`, ferma qui, da fare), barra (`pct`),
  "file letti X su Y · ancora circa 1 h 20", e il gesto (*Interrompi*, *Riprendi*, *Riprova*);
  bloccata, anche *Dettagli* verso le letture, e il perche': la cartella solo se la lettura e'
  caduta, altrimenti "interrotta da un errore". Il verbo che si manda lo decide il backend
  (`action`). *Riprendi* dopo uno Stop torna a leggere le cartelle rimaste.
- **Cio' che la scansione non ha potuto fare** -- un rifiuto, una cartella caduta mentre la
  leggeva, le cartelle saltate -- e' una **riga di stato in testa al corpo**, con *Dettagli* che
  porta dove si ripara (Marco, 7/10/2026).
- **Cerca** (tavola `Cerca` v139, `Ricerca.tsx`) si apre dal bottone o con Ctrl K (Cmd K sul Mac):
  sul desktop una finestra al centro sopra un velo, sul telefono una pagina intera con *Annulla*.
  Esc, il velo e Annulla chiudono e riportano il fuoco al bottone; Tab gira dentro la finestra.
  Il campo vuoto dice cosa si cerca ("Si cercano"), con gli esempi di progetto, attrezzatura e sito
  presi dal **tuo** archivio (`examples`: il primo progetto della pagina Progetti; il pezzo con piu'
  ore, o il primo per nome se nessuno e' contato; il sito predefinito). La rotta
  (`GET /api/v1/search`) da' cinque gruppi, pochi per gruppo col totale: gli oggetti per nome, una regola sola con le loro notti
  (#141): il nome intero, o il riconoscitore del Planner (sigla in ogni grafia, nome comune,
  refuso di una lettera; "M 3" non e' M 31); le notti **per data** quando il testo e' una data, nelle forme comuni,
  se no per l'oggetto ripreso, col perche' (`why`: "5 giugno e 6 maggio", "con M 31", "con questi
  oggetti"); pezzi e siti per nome; i **progetti** per nome dato, nome dell'oggetto o nome comune, nell'ordine
  di Progetti, col gruppo e le ore sull'obiettivo («in corso · 14 h 20 di 20 h»); aprono Progetti
  sul progetto. Senza frame (`archive_empty`) non trova niente dell'archivio
  e lo dice. **Pagine e voci delle Impostazioni** si cercano nel frontend, perche' i loro nomi
  stanno solo nei testi: una voce delle Impostazioni porta alla sua sezione, solo se l'app la ha.
  Cinque voci per gruppo, poi "5 di N". Una voce dice **chi e'** (chiave, id, genere), non
  l'indirizzo. Un oggetto apre la sua **finestra** sopra la pagina dove sei (`archivio.md`). Una
  riga in testa, la piu' urgente: AstroLog non risponde, "Cerco…" (e niente righe), archivio
  vuoto, scansione in corso con la percentuale del backend. Il campo chiede dopo 250 ms
  dall'ultima lettera, mostra solo le voci del testo scritto, e il fuoco resta nel campo (le
  frecce spostano `aria-activedescendant`; `combobox` sull'input, ARIA 1.2). Accanto a un
  oggetto del catalogo «Planner ↗» apre il Planner sulla sua sigla (`slug`): solo per il mouse,
  perche' un listbox non tiene link; la tastiera ci arriva dalla finestra dell'oggetto.

**Stanotte** (pastiglia v70): la pastiglia dice "Stanotte" e il sito; senza sito "Aggiungi sito"
porta alle Impostazioni. Il pannello: "Stanotte · {giorno della notte}", tre righe -- il **sito**
(Bortle, "il sito predefinito", *Cambia ↗* verso i siti), la **Luna** (quanto e' illuminata e
quando sorge, e sotto la frase per la banda larga), il **meteo** (il verdetto col suo segno e le
ore di posa; sotto il buio e i tratti senza Luna) -- e i gesti *Apri il Meteo ↗* e *Piano della
notte ↗*. La frase della Luna viene dal gradino che il backend ha deciso (`moon_in_dark.level`,
ING 25/65) e da quando sta nel buio (Marco, 10/11/2026): "dopo le {da}", "fino alle {a}", "dalle
{da} alle {a}", "tutta la notte", seguito da "la banda larga è al limite" o, oltre, "consigliata
banda stretta"; sotto la soglia "la Luna non disturba la banda larga"; senza Luna nel buio "col
buio la Luna non c'è". Il sito si cambia nelle Impostazioni: la scelta coi bottoni dentro
Stanotte e' uscita (v70 vince).

**Sul telefono** la testa porta il logo, il titolo della pagina col sito (tocca e apre Stanotte
sotto la testa), Da confermare col conto e Cerca. In basso la **bolla di vetro**: chiusa e' la
pagina; toccata si allarga su Dashboard, Notti, Archivio, Meteo e Altro, e una pagina fuori dalle
cinque e' la sesta; mentre si scorre si richiude. Altro apre Progetti, Statistiche, Planner,
Piano della notte, Selezione dei frame, Attrezzatura e Impostazioni, con la scansione in testa
quando c'e'; il segno della scansione sta anche sulla scheda Altro. Telefono o desktop lo decide
`useFormato()`: `?formato=` prima, poi la finestra sotto i 700 px. I bersagli sono da 44 px.

**Cio' che si apre si chiude come tutto il resto**: un menu alla volta; Esc chiude e riporta il
fuoco a chi l'aveva aperto, toccare fuori chiude, le frecce girano fra le voci di un menu, e un
menu appena aperto porta il fuoco alla sua prima voce. Cambiare pagina chiude tutto.

**Il tema** (Marco, 17/10/2026): modo Chiaro, Scuro, Automatico e cinque accenti, nel primo avvio
e in Impostazioni. Sul desktop il tondo del modo nella testa passa al modo opposto a quello
indossato (con Automatico, smette di seguire il sito) e "Modo automatico" nell'ingranaggio lo
rimette, spento senza sito con la stessa nota (Marco, 19/12/2026: subito, non a pagine finite);
un salvataggio fallito lo dice il nome del tondo. Il telefono li avra' al passo 48. Chiaro, Scuro, Automatico e
gli accenti si salvano da Impostazioni, Generale, e vestono subito tutto il telaio, corpo
compreso (il foglio vecchio e' tolto, Marco 20/12/2026). La lingua scelta li' cambia le parole subito.
**Automatico** (passo 33.5, tavola v82): scuro dal tramonto all'alba del sito predefinito, chiaro di
giorno; tramonto e alba col Sole a -0,833 gradi (USNO), scritti dal giro del calendario della Luna
(`moon_nights.sun_down_from/until`). `GET /settings` dice il modo in vigore (`theme_now`) e
quando cambia; l'app rilegge le impostazioni a quell'ora, e ancora dopo ogni lettura che non
porta il cambio (giro in ritardo, orologi diversi). Senza sito predefinito Automatico non si
sceglie e la nota dice perche' (`theme_site`); finche' il giro non ha scritto la notte vale scuro.

**La Dashboard** (Marco, 15-16/10/2026): il tempo che manca alla scansione si stima dal ritmo
finora della cartella in lettura, si dice "circa" e tace nel primo minuto; "prima scansione"
vuol dire che il gesto legge almeno una cartella mai letta fino in fondo.

## Cosa NON fa

Non decide come le pagine sono fatte dentro: ogni pagina ha il suo contratto. Non calcola niente:
cio' che il telaio mostra -- il conto e le sezioni da confermare, la fase e la percentuale del
lavoro, l'ultima scansione, il sito, la Luna e il suo gradino, il buio -- arriva pronto dall'API.
Non ha ancora il tuo nome, ne' sul telefono il tondo del modo.
