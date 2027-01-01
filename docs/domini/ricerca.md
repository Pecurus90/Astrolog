# La Ricerca: la sezione e le regole di ogni tipo -- contratto

La sezione Ricerca e il dettaglio di cio' che propone per la notte. Le regole comuni (flip nelle
serie, conflitti, fonti) stanno in
[`piano-della-notte.md`](piano-della-notte.md); cio' che va al plugin in
[`notte-col-plugin.md`](notte-col-plugin.md) par. 4 e 6.

## La sezione, sei schede (Marco, 24/12/2026)

Una voce sua nel menu, separata da Deep sky: Deep sky finisce con una foto, la Ricerca con una
misura confermata. Supera la linguetta nel Piano della notte (19/10) e quella nell'Archivio
(9/12 e 11/12). Le voci partono dal registro di un osservatorio vero, nel nostro stile. Tavola
approvata il 24/12/2026: `handoff/desktop/pagine/Ricerca.dc.html`, dati inventati in
`componenti/dati-ricerca.js`.

| Scheda | Cosa c'e' | Passo |
|---|---|---|
| Panoramica | conteggi, ultime notti, da osservare, novita' dai controlli | 44.6.1 |
| Stanotte | proposte, linea del tempo, altezze, piano per N.I.N.A.; comincia dai minimi | 44.6.3 |
| Oggetti | sigla, tipo, osservazioni, prima e ultima, magnitudine, qualita', stato | 44.6.1 |
| Misure | astrometria, residui, errore dei tempi, curve di luce, file importati (si eliminano) | 44.6.1 |
| Invii | gli enti e i loro controlli, ricevute anche confermate in parte | 44.6.1 |
| Statistiche | per mese, per tipo, da cosa dipende la qualita', il tuo posto fra gli altri, report | 44.6.1 |

Marco, 24/12/2026, sulla tavola:

- **Si accende in Impostazioni, Generale**: un interruttore solo, «Ricerca». Spenta, la voce non
  c'e' e i dati restano.
- **Un filtro solo per tutta la sezione**, stazione (sito) e setup, resta fisso fra le schede e
  vale per il report; Stanotte lavora su un setup alla volta.
- **La finestra di un oggetto**: disegno a sinistra (orbita o curva di luce), spiegazioni a destra
  (dati, passaggi o minimi, qualita'); sotto note, altre sigle, da osservare, priorita',
  archiviato, fuori dalle statistiche. L'orbita si sposta di un mese alla volta. Due sigle dello
  stesso oggetto: si dice cosa succede, poi si unisce.
- **Qualita'**: residui, tempi, misure scartate, confronto con le altre stazioni sugli stessi
  oggetti. I residui delle proprie misure dalle orbite di JPL Horizons, che si lascia chiedere. NEODyS e AstDyS vietano i
  programmi automatici (robots.txt, provato il 26/12/2026): i loro file li puo' importare solo l'utente.
- **Il tuo posto fra gli altri**, dove un conto pubblico c'e': MPEC Watch per stazione (asteroidi e
  comete), totali annuali AAVSO per osservatore (un PDF l'anno). Per ExoClock nessuna classifica
  trovata, per il TNS non ancora cercato. Solo a chi ha scritto il suo codice.
- **Report in PDF**, per esempio mensile: una riga per stazione e il totale. Il modello e' uno;
  titoli, evidenza, carattere e logo li sceglie l'utente, si salva e si importa.

- Siti, orizzonte, camera e focale vengono da siti e setup: qui non si riscrivono. Le soglie
  stanno in Impostazioni; «Importa» e' un pulsante di Misure e Invii, non una scheda.
- Il telescopio e' uno: se la stessa notte ha un piano Deep sky e uno di Ricerca sullo stesso
  setup, tutte e due le pagine lo dicono.

## Cosa si riprende dagli enti (Marco, 24/12/2026)

Prima si riprende da solo cio' che l'utente ha gia' inviato, col suo codice; l'import a mano resta
dove l'ente non lo da'. Il grafico lo disegna AstroLog dai dati, mai un'immagine dell'ente.
Provato il 24/12/2026 su oggetti pubblici.

| Cosa | Fonte | Esito | Si ricostruisce |
|---|---|---|---|
| Variabili, minimi | AAVSO, `vsx.aavso.org` `api.delim` con `obscode` | provato, senza chiave | curva intera, punto per punto |
| Asteroidi, comete | MPC `wamo`, per nome dell'osservatore e stazione o per riga; `get-orb` | provato il 25/12, senza chiave, 0,4 s | stato di ogni misura, MPEC o circolare |
| Orbita, passaggi | JPL SBDB, CAD, Horizons | provato, senza chiave | Sistema solare con la posizione di oggi |
| Esopianeti da AAVSO | Exoplanet Watch (epw.ipac.caltech.edu), risultati in JSON | provato: parametri, istante, `obscode`; i punti rispondono 404 | curva del modello, O-C |
| Esopianeti da ExoClock | `planets_json` | provato; la singola osservazione chiede l'accesso | curva attesa; i punti dal file dell'utente |
| Minimi e transiti da VarAstro (ex ETD, O-C Gateway) | pagine web | nessuna API trovata | file dell'utente |
| Supernove | Bright Supernova, `snimages/snactive.html`, fatta anche per i programmi | letta il 25/12 | posto, tipo, galassia, ultima magnitudine misurata, massimo |

Campagne AAVSO: il Target Tool ha un account suo, separato da AAVSO; chiave in HTTP Basic (utente la
chiave, password `api_token`), 1000 richieste l'ora ([API](https://targettool.aavso.org/TargetTool/api)).

AAVSO ha anche un'API ufficiale con chiave (`docs.aavso.org`); per le campagne si usa il Target Tool, che le dice con
cadenza e filtri.

## Il registro delle misure

Importazione, enti, Oggetti, Misure, residui e Invii: `ricerca-registro.md`.

## Stanotte (passo 44.6.3)

`PaginaRicerca.tsx`, `POST /research/tonight`, `GET /research/binaries/search`; `spine/research_view.py`,
`research_search.py`, `research_done.py`. Aperta, compone e salva il piano automatico come il Piano
della notte. Stazione, setup e notte stanno nell'indirizzo; una notte passata torna a stanotte (anche
nel Piano della notte), un sito eliminato a quello di casa. Ogni setup, anche senza progetti. Prove:
`backend/tests/test_research_tonight.py`, `frontend/tests/pagina-ricerca.test.tsx`.

- **Proposte**: tutte, dieci alla volta. Chi non ci sta dice perche': «Si sovrappone a {nome}» o
  «Manca il tempo del cambio con {nome}». I blocchi hanno il lucchetto: niente trascinamento.
- **Conflitti**: base sotto mezz'ora, flip nel minimo e cambio mancante non diventano mai un blocco
  in rosso, perche' la stella non entra: il perche' lo dice «Aggiungi oggetto».
- **«Aggiungi oggetto»**: il nome comunque scritto («Algol», «beta Per», «U Cep»; nomi propri IAU,
  lettere greche come il GCVS). Libera entra subito; se no il perche' (nessun minimo, non tutto nel
  buio, troppo basso, base, flip, troppo luminosa o debole) e il **prossimo minimo che il setup
  riprende intero**, provato con la notte vera, entro un anno. Un'eclisse di 8 h (U Cep) puo' non
  averne nessuno.
- **«Gia' fatta»**, i minimi (Marco, 24/12/2026): i frame annunciati di una serie (stesso setup, stella e
  notte) coprono l'evento, errore della previsione compreso, senza un buco sopra un decimo, bordi
  compresi: la stella esce da proposte e piano automatico di ogni setup, anche dai piani gia'
  salvati da quella notte in poi (il posto resta libero, lo riempie «Completa»). Serie interrotta:
  resta. La tengono il piano di quella notte del setup che l'ha ripresa (frame senza setup: i piani
  di quella notte di tutti) e quelli dove l'ha aggiunta l'utente; cercata per nome si puo' rifare, con la data. Conferma e rifiuto dell'ente, che la
  chiudono o la riaprono, arrivano con le schede (44.6.1).
- **Posa**: da 1 s a 30 min, scritta sul blocco per quella notte; vuota torna quella calcolata.
- **I due piani**: l'avviso conta i blocchi salvati dello stesso setup e notte, su qualunque sito, e
  porta alla Ricerca su quella stazione; con la Ricerca spenta il Piano della notte non ne parla.
- **Il blocco salvato** si ritrova per stella e ora, non per numero di ciclo: un elenco nuovo conta
  i cicli da un altro minimo.

## La posa senza frame (passo 46.13.6)

Vale per ogni tipo finche' il setup non ha dieci frame misurati con quel filtro; un setup a colori non ne ha mai (si misurano solo i
mono). `spine/research_formula.py`; prove `backend/tests/test_research_formula.py`.

- **Formula standard** (AAVSO 2022, 3.3): fotoni di una stella di mag 0 nella banda (SVO, filtri Bessell, sistema Vega) × area meno
  l'ostruzione × ottica e filtro (0,9 l'uno) × efficienza × aria; la parte che cade nel pixel centrale (gaussiana); il cielo di periferia.
  Il pixel resta sotto il 65% del tetto, che e' il minore fra convertitore e pozzo pieno, meno il bias. Riscontro: 103 mm f/5,4, ASI2600MM a
  0,25 e-/ADU, V = 9, FWHM 3" danno 6,2 s, come lo script del plugin.
- **Da dove i numeri**: la scheda in Attrezzatura, poi i file, poi il profilo di N.I.N.A. (`rig_profile`). Bit, efficienza e pozzo pieno
  anche dal sensore (`vocab/data/sensors.json`, `light`: pagine dei produttori lette l'1/1/2027, 41 sensori), dal nome scritto sulla scheda o,
  senza nome, da pixel e lati entro l'1%; fra sensori uguali di misura vale il caso che satura prima, e niente se di uno non si sa (46.13.6.1).
  Nessun produttore scrive gli elettroni per ADU come numero: si chiedono sempre. La FWHM dai frame del setup in
  qualunque filtro, il bias da quelli che lo dicono.
- **Elettroni per ADU**: come li da' il produttore, un passo del convertitore. Il tetto in elettroni e' passo × 2^bit del convertitore:
  la scala a 16 bit dei file non lo cambia, quindi non serve saperla ne' controllarla. Quelli di N.I.N.A. sono del file: × 2^`camera_bit`.
- **Un numero che manca** vale il caso che satura prima: f/1,9, nessuna ostruzione, efficienza 95%, 512 elettroni (12 bit a guadagno alto), 12
  bit, pozzo pieno al 70% del convertitore, pixel da 9 µm, focale 135 mm, stelle da 2". Il piano e la pagina dicono quali scrivere, solo
  finche' una posa ne dipende.
- **Stelle rosse**: una gigante fredda in R e in I e' piu' luminosa di quanto dice la sua V: 1,0 e 2,4 magnitudini piu' di una
  stella comune (Mamajek, K0V contro 3060 K), 1,2 nei pixel rossi di una camera a colori, 1,6 senza filtro. Conta qualunque tipo fra quelli che l'AAVSO
  scrive («ZAND+SR», «LB», «SR:»). Vale anche coi frame misurati.
- **Sfocatura** (46.13.7): una serie che satura prima di 30 s (AAVSO 2022: serie da 30 s a 5 min) chiede al plugin di sfocare, mai col
  flip (rifa' il fuoco). La posa del piano regge anche a fuoco, da 2 s in su': il plugin sfoca solo se sa di quanto. I frame sfocati
  (`announced_frames.defocused`) non dicono FWHM, portata, guida ne' raffiche tipiche del setup.
- **Troppo luminosa**: satura sotto i 10 s, o sotto i 2 s in una serie che si puo' sfocare. Cercata per nome la pagina lo dice, di ogni tipo; troppo debole e troppo breve hanno la loro frase.
- **Limiti noti**: il confronto si fa sulla stella misurata, non su una stella piu' luminosa nello stesso campo; i numeri presi per difetto
  non coprono un convertitore sotto 512 elettroni, un pozzo sotto il 70% del convertitore, ne' un telescopio oltre 284 mm senza focale.

## NEO e comete, i blocchi (passo 44.6.8)

`spine/research_moving.py`, `spine/research_plan.py`; prove: `backend/tests/test_research_blocks.py`. A
schermo: `RicercaInMoto.tsx`, prove `frontend/tests/ricerca-in-moto.test.tsx`.

- **Posa**: finche' l'oggetto non lascia la scia ammessa (setup, `streak_px`). Vuota: 6" o la larghezza di
  una stella dei frame misurati, la
  minore; mai oltre 5 minuti, o 1 minuto senza frame misurati, ne' oltre la saturazione (di una cometa si conta il centro, 3 magnitudini
  sotto la chioma [T], mai sotto un secondo). Il numero di pixel e' intero, almeno uno.
  Una posa a mano oltre la scia di oggi (setup cambiato, moto riscaricato) scende al massimo di oggi.
- **Durata**: un'ora (MPC: circa un'ora), meno se l'oggetto attraversa prima mezzo campo utile: la parte
  scritta nel setup (`field_pct`), vuota 80% del
  lato corto (NEOCP Helper). Contano il cambio e due deviazioni della sua posizione. Un oggetto che ci sta meno di 30 minuti
  diventa due o tre blocchi di fila col suo nome, ognuno ricentrato (BAA, NEO follow-up 5.3: 30-60 minuti; 46.13.8). Sotto 3 frame per blocco non si propone.
- **Dither** dei NEO (46.13.8): con almeno 11 frame da sommare (MPC, Tycho Tracker: minimo 11, dither «absolutely essential»), ogni 5 frame, o 10 sotto i 30 s; il suo
  tempo e' nel conto. La scia ammessa va al plugin nei pixel del binning.
- **Chi e' troppo debole** resta fuori: tre posizioni nel blocco, ognuna a segnale 5 volte il rumore coi
  frame sommati; senza frame misurati, fino a mag 18.
- **Cielo**: buio della banda larga, altezza minima e bordi del sito, solo le ore date dall'MPC; dalla
  Luna sopra l'orizzonte almeno `research_moon_deg` gradi (20, Impostazione).
- **Filtro**: prima quelli trasparenti, poi V, G, R. Nessuna convenzione trovata: conta la luce.
- **Ordine**: prima chi serve misurare (da confermare, o utile per l'MPC), poi chi tramonta prima.
- **Posto**: i minimi tengono la loro ora; ogni oggetto prende l'ora libera in cui e' piu' alto, col
  cambio dai vicini e fuori dalla zona del flip. Si trascina intero. Un blocco salvato resta alla sua
  ora finche' il percorso di oggi lo permette; se un minimo gli cresce sopra, cade l'oggetto.
- **«Gia' ripreso»** (Marco, 24/12/2026): un NEO o una cometa ripresi bene due notti (l'MPC ne chiede due; dopo la prima restano fra chi
  serve misurare, dal giorno dopo) tornano in fondo all'elenco, il piu' vecchio per primo; un NEO esce del tutto quando lascia le liste dell'MPC. Bene: i frame annunciati
  sono almeno tre, senza un buco sopra un decimo piu' il cambio del setup (un veloce e' a pezzi), lunghi nove decimi del blocco che il piano di quella
  notte gli dava; l'ora non conta. Se il moto o il setup di oggi accorciano il blocco, la richiesta del
  plugin salva quello corto, che e' cio' che riprende. Ripreso, il piano di quella notte resta com'e'.
- **A schermo**: i tipi sono spunte nell'indirizzo (`?tipi=`), accesi tutti di partenza; decidono cosa si
  propone e cosa mettono «Rifai» e «Completa» (`kinds`); la spunta tolta non toglie i blocchi, «Rifai» si'. A un tipo
  manca l'elenco o il filtro: lo dice lui, l'altro tiene il suo piano. «Aggiungi oggetto» trova anche i
  NEO e le comete di stanotte, anche con la sigla o il nome soli («2P», «Encke»); fra piu' comete dello
  stesso scopritore, la prima dell'elenco.

## NEO e comete, i dati (passo 44.6.8)

`research/moving.py` scarica, `research/mpc_pages.py` legge; tabella `moving_targets`, una copia per
sito; `GET /research/moving`, `POST /research/moving/refresh`.

- **Tutto dal Minor Planet Center** (Marco, 24/12/2026), le pagine che usa NEOCP Helper: lista NEOCP,
  Planning Aid per i NEO confermati, `AllCometEls.txt` per le comete, `confirmeph2` e `mpeph2` per i percorsi.
  Un giro: una decina di richieste, 8 secondi. Sono pagine per il browser: l'MPC non le garantisce ai
  programmi, quindi una risposta di altra forma e' `bad_answer`, mai una notte vuota.
  Vuoto e' solo cio' che l'MPC dice: ore soppresse, oggetto sotto l'orizzonte, sigla uscita dal NEOCP.
- **Chi**: fino a mag 21 e sopra 20 gradi dal sito (valori dei moduli dell'MPC); i 10 da confermare
  piu' luminosi, i 30 NEO dall'orbita piu' incerta (almeno 1"), le 20 comete piu' luminose. L'MPC
  dice se altre misure sono utili (`wanted`). Fra le comete non entrano le perdute (`D/`). Mai da un
  indirizzo che robots.txt vieta: `/iau/Ephemerides/Comets/`, letto il 26/12/2026.
- **Del sito escono le coordinate a 2 decimali**, circa 1 km, solo verso l'MPC e solo dopo che
  l'utente l'ha chiesto (Marco, 24/12/2026). Il codice osservatorio al loro posto: quando lo schema
  lo avra' (44.6.1).
- **NEOCP: uso personale**, mai ripubblicato: niente sigle vere in repo, test, report.
- **Moto**: l'MPC da' quello di coordinata; AstroLog lo riduce col coseno della declinazione.
- **Un nome che l'MPC non conosce** gli fa rifiutare tutta la lista: si richiede senza quello.
- **Giro**: ogni 6 ore, ogni ora dopo un fallimento; un errore a meta' lascia la copia com'era. Chi
  esce dalle liste esce dalla copia, e il suo numero non passa a un altro: i blocchi salvati cadono.
- **Nome** come lo trova N.I.N.A., almeno tre caratteri: «433», «29P», «2P/Encke», «C/2023 A3»,
  «C/2026 X2-B» per un frammento.

## Gli elenchi interi e gli esopianeti, i dati (passo 44.6.4)

`research/lists.py`, `research/exoplanets.py`, `research/binaries.py`, `research/variables.py`, `research/vizier.py`; tabelle `periodic_stars` e
`research_lists`; `GET /research/lists/{binaries|exoplanets|variables}`, `POST .../refresh`.

- **Una tabella sola** per chi ha un evento periodico: minimi e transiti hanno istante, periodo ed errori
  uguali; il `kind` e' il tipo del blocco. Si scarica quando l'utente lo chiede, poi da solo. Un numero
  non si riusa: il piano salvato nomina la stella con quello.
- **Esopianeti: ExoClock** (`planets_json`, 776 pianeti il 24/12/2026), ogni settimana: le priorita'
  seguono le ultime osservazioni. Fuori chi non ha periodo, durata, profondita' o diametro minimo.
  Istanti in BJD_TDB. Nessuna licenza scritta sulla pagina; credito a Kokori et al. 2025.
- **NASA Exoplanet Archive** (TAP, `pscomppars`; 44.6.10): i pianeti confermati che transitano e che ExoClock non segue, con
  epoca, periodo e i loro errori, non controversi, profondi almeno 3 mmag. Priorita' `unfollowed`, dopo quelle di ExoClock.
  Il telescopio che chiedono e' stimato: potenze di magnitudine, profondita' e durata tarate sull'elenco di ExoClock; sulla
  meta' non usata per la taratura il 90% sta fra 0,77 e 1,52 volte il suo numero (25/12/2026). Oltre un metro restano fuori.
- **Diametro minimo**: per gli altri il numero di ExoClock, non una formula nostra. Quella pubblicata nel 2020
  (ExoClock I, eq. 2) non riproduce i loro valori di oggi: rapporto fra 0,62 e 2,36 (25/12/2026).

## I transiti degli esopianeti (passo 44.6.4)

`spine/research_events.py`, lo stesso calcolo dei minimi; prove `backend/tests/test_research_transits.py`,
`frontend/tests/ricerca-pianeti.test.tsx`.

- **Ora**: dal baricentro in TDB all'UTC della Terra, tempo luce compreso, preso a mezzanotte: scarto da astropy sotto 0,2 s a quell'ora, fino a 3 s ai bordi della notte.
- **Blocco**: tutto il transito piu' due volte l'errore della previsione, con un'ora per lato (ExoClock I,
  4.1) e mai meno di mezz'ora (Conti 3.4). Se le ultime misure lo danno in anticipo o in ritardo (O-C) il
  blocco copre l'ora pubblicata e quella spostata; la riga lo dice da 5 minuti in su.
- **Filtro**: rosso, poi I o i', poi CBB (Conti 4.5), poi luminanza o trasparente (ExoClock I, 4.1). Verde, blu e V non si usano.
- **Altezza e posa** (46.13.8): la stella sta sopra i 20 gradi per tutto il blocco (ExoClock I, 3.1.2). La posa non passa i due minuti (Exoplanet Watch 3.2, dal
  rapporto del plugin: 30-120 s). La preparazione conta puntamento, fuoco e quattro prove alla posa massima, ognuna con risoluzione (15 s) e scaricamento; un tempo che
  nessuno ha scritto ne' misurato vale quello solito (180, 300 e 5 s).
- **Ricentro** (46.13.8): ogni serie in un filtro oltre due ore (ADR-002 del plugin, scelta 3) si ricentra se deriva di un ventesimo del lato corto, 1-10 primi.
- **Telescopio**: fuori i pianeti che chiedono un diametro maggiore di quello scritto in Attrezzatura.
  Diametro non scritto: il pianeta si propone, prima chi chiede meno, e dice il diametro che serve (la pagina e il plugin dicono di scriverlo); nel
  piano entra solo a mano.
- **Ordine**: priorita' alert e high di ExoClock, poi i minimi delle binarie, poi medium e low; a pari
  priorita' chi ha meno osservazioni recenti, poi il piu' alto. Vale anche per chi prende il posto nel piano.
- **«Gia' ripreso»**: torna in fondo all'elenco con la data, perche' un'effemeride vuole piu' misure nel
  tempo; non esce dai piani.

## Le variabili pulsanti (passo 44.6.5)

`spine/research_visits.py`, `research/variables.py`, `vocab/variables.py`; prove
`backend/tests/test_research_visits.py`, `test_research_variables.py`, `frontend/tests/ricerca-variabili.test.tsx`.
Le regole di questo paragrafo le ha scelte Claude il 25/12/2026: Marco le guarda con le schermate.

- **Fonte**: VSX dell'AAVSO da VizieR B/vsx, ogni mese, con gli stessi specchi del GCVS; VizieR ci mette 14-19 s a
  domanda. 2684 lente e un centinaio e mezzo di veloci il 25/12/2026. Il VSX non da' errori di epoca e periodo.
- **Lente**: Mire (M) e semiregolari (SR, SRA, SRB, SRC), almeno una magnitudine di escursione in V; Cefeidi (DCEP,
  DCEPS, CEP, CWA, CWB, CW) e RV Tauri (RV, RVA, RVB), almeno 0,3 (44.6.10). Massimo fino a mag 11. **Una visita**: 3 frame, 5 minuti o poco piu', a qualunque ora.
- **Ogni quanto** (AAVSO, *Suggested Observing Cadences*, letto negli estratti della ricerca web: il sito rifiuta i
  programmi): Mire sotto 300 giorni ogni 7, fino a 400 ogni 10, oltre ogni 14; semiregolari un trentesimo del
  periodo, fra 5 e 40 giorni; RV Tauri lo stesso, fra 2 e 5. Le Cefeidi nella tabella non ci sono: anche loro un
  trentesimo del periodo, fra 1 e 5 giorni. Conta dall'ultima ripresa dell'utente, su ogni setup.
- **Magnitudine di stanotte**: un intervallo, dalla fase fra massimo e minimo del VSX. Il massimo noto e' vecchio: 29 cicli
  di mediana per le Mire, 57 per le semiregolari (25/12/2026). L'incertezza cresce con la radice dei cicli passati
  (cammino casuale, Percy e Colivas 1999; il 3% di ciclo per ciclo e' una scelta, non una misura), piu' una magnitudine per
  parte. La posa non satura la stella al suo piu' luminoso di stanotte; si propone se si misura dove la mette la fase.
- **Veloci**: Delta Scuti di grande ampiezza (HADS) e SX Phoenicis, fino a mag 13, almeno 0,3 di escursione. **Una
  serie lunga un ciclo intero**, da una a cinque ore: dentro c'e' un massimo a qualunque ora cominci. Almeno 100 punti
  sul ciclo. Tornano dopo 2 anni.
- **Posa**: la serie come i minimi; la visita di pochi frame prende la posa piu' corta con un errore di 0,01 magnitudini
  (manuale CCD dell'AAVSO, 2011: errore circa 1/(S/N)), senza saturare. Chi satura in 10 s, o ha segnale sotto 20 volte il rumore
  nella posa piu' lunga, non si propone. Senza frame misurati: *La posa senza frame*.
- **Ordine**: prima chi l'utente segue gia', il piu' in ritardo sulla sua cadenza; poi chi cambia di piu': una rossa, una Cefeide o RV
  Tauri, una veloce, una RR Lyrae a turno. Un piano prende da solo tutte le seguite e 5 nuove; le altre si aggiungono.
- **Posto**: come NEO e comete: ora libera in cui e' piu' alta, dopo minimi e transiti, fuori dal flip; si trascina.
  La Luna non esclude: la fotometria e' differenziale.
- **«Gia' ripresa»**: una lenta con 3 frame annunciati, una veloce coi nove decimi del suo blocco senza un buco. Esce
  dalle proposte finche' non torna la sua cadenza; cercata per nome dice quando.
- **RR Lyrae** (RRAB, RRC; 44.6.10): il ciclo non sta in una notte, si riprende il **massimo**. L'ora viene da Gaia DR3
  (`vari_rrlyrae`, VizieR I/358), col periodo del VSX finche' Gaia non lo smentisce di tre errori: contro le effemeridi 2027
  della Milwaukee Astronomical Society, 41 stelle, l'errore e' di 23 minuti in mediana e 1,4 ore nel 90% dei casi; col VSX da
  solo 58 minuti e 3,4 ore (25/12/2026). Il blocco copre 1,4 ore per parte, piu' un'ora di salita prima e mezz'ora dopo:
  4 ore e 20. Sceglie il posto prima delle altre variabili e si trascina solo sul posto. Torna dopo 2 anni. Chi Gaia non
  ha resta fuori. Al plugin e' una `variabile` come le altre.

## Il metodo di ripresa lo dice l'ente (passo 44.6.11)

Marco, 26/12/2026, per tutti i tipi: cadenza, durata, filtri e posa sono quelli che chiede l'ente a cui vanno le misure. Una regola
di Claude resta solo dove l'ente non dice niente. Fonti: *letta* = testo aperto, qui o dal plugin (ricerca del 14/12/2026
nel suo repo); *estratto* = solo gli estratti della ricerca web, perche' aavso.org rifiuta i programmi.

| Tipo | Cosa chiede l'ente | Fonte | Cosa fa AstroLog |
|---|---|---|---|
| Minimi | discesa e risalita, un'ora per ramo come minimo; V, o senza filtro se conta il tempo | AAVSO EB, estratto; Guide 2022 2.2, letta | uguale; le EA con 30-60 min di base |
| Transiti | tutto il transito, da 30 a 60 min per lato; filtro rosso | ExoClock I 4.1 e Conti, letti | uguale |
| Mire, semiregolari, RV Tauri | 5-14, 5-40 e 2-5 giorni; almeno 3 frame; mai senza filtro sulle rosse | tabella AAVSO, estratto; Guide 8.2-8.3, letta | uguale; le rosse solo in V, verde o a colori, B, I, R (prima anche in L) |
| Cefeidi | nessuna cadenza trovata | -- | scelta di Claude: un trentesimo del periodo, fra 1 e 5 giorni |
| RR Lyrae, HADS, SX Phe | un massimo ogni qualche anno; circa 100 punti a ciclo | AAVSO SPP, estratto; Guide 8.2, letta | tornano dopo 2 anni (prima 30 giorni); 100 punti a ciclo, mai meno di 50 (prima 50) |
| RR Lyrae con effetto Blazhko | piu' volte a stagione, a tutte le fasi | AAVSO SPP, estratto | non si propongono: il loro massimo non ha un'ora prevedibile |
| Campagne | `obs_cadence` in giorni, anche sotto il giorno; serie dove lo scrive | Target Tool, letto | tre giri, o una serie (sotto) |
| Supernove | nessuna regola trovata | -- | scelta di Claude: 2 e 4 notti (Stahl et al. 2019) |
| NEO, comete | almeno 3 posizioni in circa un'ora, meglio su due notti vicine | MPC, *Reporting Observations*, letta | uguale; ripreso una notte sola resta fra chi serve (prima andava in fondo) |

## Le campagne AAVSO (passo 44.6.6)

`research/campaigns.py`, `spine/research_campaigns.py`; tabelle `campaigns` e `campaign_filters`; `PUT
/research/campaigns-key`; prove `backend/tests/test_research_campaigns.py`, `frontend/tests/ricerca-campagne.test.tsx`.
Le regole le ha scelte Claude il 25/12/2026: Marco le guarda con le schermate.

- **Fonte**: il Target Tool, `GET targets`, con la chiave dell'utente nell'intestazione (HTTP Basic), mai nell'indirizzo.
  Nessuna coordinata inviata: il cielo lo calcola AstroLog. Ogni giorno. 409 nomi il 25/12/2026, 390 in un filtro da
  camera (U, B, V, R, I), 373 stelle; occhio e spettroscopio no.
- **Chiave**: Impostazioni, Servizi; si prova prima di salvarla, tolta porta via l'elenco. Senza, gli altri tipi restano.
- **Viva**: qualcuno l'ha osservata nell'ultimo anno, in un filtro qualunque: 221 su 409.
- **Una stella, una campagna**: 17 il 25/12/2026 stavano sotto due nomi, allo stesso posto. Resta quello di variabile (V452
  Vul, non HD 189733); l'altro sta nella nota e la trova per nome.
- **«not active»** nelle note parla degli avvisi vecchi, scritti dopo quello che vale: si toglie. Resta se lo e' anche il
  primo avviso (b Per, SS Cyg, ASAS J190559-2109.4): l'AAVSO a quelle non da' priorita', quindi stanno gia' dietro.
- **Filtri**: V per nome o il verde, B, R; I e U solo per nome. Ogni blocco della Ricerca dice i filtri col codice del rapporto: TB, TG, TR quelli a colori (AAVSO Guide
  2022 p. 109), CV il trasparente, CBB, SR, SI; B e R senza TB e TR solo se il nome dice Johnson, Bessell o Cousins (`report_code`).
- **Da seguire**: la cadenza sotto il giorno (5 stelle su 390 il 25/12/2026), o la nota che dice «time series», «light curve» o «cadence <10
  min» e non «snapshot». Una serie sola nel primo filtro chiesto che la misura (V, B, I, R, U), con la guida: un ciclo se sta fra una e
  cinque ore, se no 2,4 ore, la cadenza piu' corta del Target Tool. Un ciclo cosi' corto che cento
  punti l'uno non ci stanno resta fuori. Un blocco salvato di tre giri di una stella che ora va seguita esce dal piano. «Gia' ripresa» a nove decimi del blocco senza un buco, come le veloci.
- **Il ritmo nell'avviso**: alcune note dicono solo «see Alert Notice for cadence». aavso.org non si legge da programma: la riga
  riporta la nota e porta all'avviso.
- **Blocco** delle altre: tre giri, un frame per ogni filtro chiesto che la ruota ha, a un'ora qualunque, dopo minimi e transiti. Ogni
  filtro ha la sua posa (46.13.8); a mano, una per tutti. Nessuno dice quant'e' stanotte: non satura al suo massimo, e si
  propone se si misura a meta' fra massimo e minimo.
- **Ordine**: prima le prioritarie, poi chi aspetta da piu' cadenze nel filtro piu' indietro (fino a dieci), poi la piu'
  luminosa. Un piano prende da solo quelle gia' seguite e 5 nuove.
- **Gia' ripresa**, le altre: 3 frame annunciati nello stesso filtro, cioe' tre giri; torna passata la sua cadenza.
- **Cercata per nome**, una stella che e' anche una binaria o un pianeta: risponde prima il suo minimo; se stanotte non si
  riprende si legge perche' e il prossimo, e la campagna, se aspetta, entra al suo posto.
- **La pagina** riporta cio' che l'AAVSO scrive, in inglese, col collegamento all'avviso: solo indirizzi aavso.org.

## Le supernove (passo 44.6.7)

`research/supernovae.py`, `spine/research_supernovae.py`, i giri di frame comuni con le campagne in
`spine/research_rounds.py`; tabella `supernovae`; prove `backend/tests/test_research_supernovae.py`,
`frontend/tests/ricerca-supernove.test.tsx`. Le regole le ha scelte Claude il 25/12/2026: Marco le guarda con le schermate.

- **Fonte**: Bright Supernova di D. Bishop, ogni giorno, 2,6 MB, senza chiave. 8475 oggetti il 25/12/2026, 608 classificati.
  Il TNS, il registro ufficiale, si scarica da ospite (217.852 oggetti) ma da' solo la magnitudine della scoperta: resta il
  collegamento alla scheda. ALeRCE da' le curve di ZTF una alla volta e solo del cielo nord.
- **Chi entra**: i tipi di supernova; chi nessuno ha classificato, solo se sta in una galassia, e lo si dice; non in M31, M33 o nelle
  Nubi, dove una supernova si vedrebbe a occhio e chi e' debole e' una nova. Fuori nove,
  variabili luminose blu, nuclei, e i non classificati che una survey aveva gia' visto da due anni o piu'.
- **Fresca**: misurata da chiunque negli ultimi 30 giorni. La magnitudine e' quella, col suo giorno: mai «stanotte».
  La posa e la portata contano che intanto cala: 1,1 magnitudini in 15 giorni nel primo mese dal massimo (Phillips 1993),
  poi 0,01 al giorno (cobalto 56).
- **Cadenza**: ogni 2 notti fino a 15 giorni dal giorno piu' luminoso, poi ogni 4: scelta nostra, piu' fitta della mediana di Lick, 5,4 giorni (Stahl
  et al. 2019, riletto l'1/1/2027); i 15 giorni sono il dm15 di Phillips 1993.
- **Blocco** (46.13.8): giri in V (o verde), B, R, I, quelli della ruota, a un'ora qualunque, ogni filtro con la sua posa: il B conta fino a 1,1 magnitudini di
  meno nel mese dopo il massimo (Phillips et al. 1999). Il fondo e' doppio, la galassia brillante come un cielo buio (Freeman 1970). Giri da 3 a 16 (Richmond e
  Vietje, JAAVSO 45, 2017: 5-16), quanti ne servono a un errore di 0,03 magnitudini, la sistematica di Stahl 2019; anche i deboli entrano sommando.
- **La galassia da sola** (46.13.8): da togliere ai frame della supernova (Stahl 2019, 3.3: dopo che e' sparita, o da prima dell'esplosione). L'archivio del setup l'ha
  gia' se un frame risolto in quei filtri la tiene nel campo due mesi prima del massimo; se no, un anno dopo l'ultima misura di chiunque e l'ultima ripresa il piano la propone una volta, blocco
  `supernova` col nome `SN ... template`, cinque giri alla posa piu' lunga. Chi l'utente ha seguito resta in tabella quando la pagina non la elenca piu'.
- **Ordine**: chi si segue gia', le classificate, chi e' vicino al massimo, le piu' luminose. Un piano prende le seguite e 5 nuove.
- **Gia' ripresa**: tre giri, come le campagne. La stessa notte il blocco resta nel piano, se la si vuole rifare.
- **Un nome che cambia**: classificata, da «AT» passa a «SN» e porta con se' le notti gia' fatte, anche
  quelle dei frame che il plugin annuncia ancora col nome di prima. Si cerca con qualunque nome.

## I minimi delle binarie a eclisse

Passo 44.6.2, `spine/research_events.py`, `spine/research_exposure.py`, `research/binaries.py`.

- **Fonti**: l'ora dagli elementi di Kreiner aggiornati a Cracovia (`EPHEM.TXT`), non da VizieR
  J/AcA/54/207 fermo al 2004: contro 22 minimi misurati dal 2022 lo scarto mediano e' 13 minuti
  invece di 122. Posto, magnitudini e durata dell'eclisse dal GCVS (VizieR B/gcvs, prima il CDS
  poi gli specchi di Harvard e del Sudafrica). Fuori chi non ha errori noti, magnitudini o, se EA, la durata. Si
  scarica col pulsante della Ricerca, poi da solo ogni mese (Marco, 24/12/2026).
- **Ordine**: prima chi ha l'ultimo minimo misurato piu' vecchio, dove la misura serve di piu'; a
  pari anno il piu' alto (Marco, 24/12/2026; per i minimi supera la regola 7).
- **Blocco**: mezza eclisse (a contatto un quarto di periodo, almeno 1 h) piu' due volte
  l'errore della previsione; le EA con 30 minuti di base per lato, fino a 60 dove notte, cielo
  e flip lo permettono; mai meno di un'ora per ramo. Intero o niente: non si taglia, non si
  sposta (`fixed_hour`), e un piano salvato segue la previsione di oggi.
- **Cielo**: buio della banda larga, altezza minima e bordi del sito. La Luna non esclude: la
  fotometria e' differenziale, e il fondo sta nel conto del segnale.
- **Filtro**: V (dal nome), poi L, trasparente o a colori, poi G, poi R (AAVSO, *Guide to CCD/CMOS
  Photometry* 2022, p. 22 e 109), solo fra quelli della ruota di N.I.N.A.; a colori
  l'OSC passa dal posto che il plugin userebbe (L, taglio UV/IR, vuoto), anche prima del suo primo frame.
- **Posa**: dal punto zero, FWHM e rumore dei frame misurati del setup con quel filtro (almeno
  10, mono, bin 1): sotto il 65% del tetto (AAVSO 3.3.7), fra 10 e 300 s, almeno 50 frame
  sull'evento; una stella troppo luminosa o con segnale sotto 20 volte il rumore resta fuori.
  Senza frame misurati 60 s al massimo, con un avviso: *La posa senza frame*. **Binning** 2 quando la FWHM misurata e' di 6
  pixel o piu', mai oltre (AAVSO: 2-3 pixel per FWHM); vale per ogni tipo della Ricerca (44.6.10). Niente dither ne' autofocus nella serie.
