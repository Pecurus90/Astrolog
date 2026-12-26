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

## Il registro (passo 44.6.1.1)

`research/reports.py` legge i file, `research/designations.py` le sigle impaccate, `research/register.py` li tiene;
`GET`, `POST`, `DELETE /research/register/files`; tabelle `register_*`; prove `backend/tests/test_research_reports.py`,
`test_research_register.py`, `test_research_designations.py`. Regole scelte da Claude il 25/12/2026.

- **Formati**, riconosciuti da soli: 80 colonne dell'MPC, ADES XML e PSV, AAVSO Extended. Una riga che non si legge si conta e
  si mostra. Non si leggono: radar, osservazioni sostituite, seconde righe dei satelliti; date AAVSO in formato EXCEL.
- **La stessa misura** in due file e' una: stessa stazione, stesso oggetto, entro mezzo secondo (le 80 colonne arrotondano il
  giorno a 0,00001), e per una magnitudine sola lo stesso filtro. Vale cio' che dice il file piu' nuovo; tolto quello, torna
  l'altro; tolti tutti, se ne va. Dentro un file solo, due valori diversi nello stesso istante sono due misure.
- **Un oggetto ha piu' nomi**, e comandano gli ufficiali (numero, sigla provvisoria). Il nome dato dall'osservatore si riusa da
  una notte all'altra: vale solo senza un nome ufficiale, per la stessa stazione, nello stesso file (la regola dell'MPC) o nella stessa
  notte, 12 ore. Quando la stessa misura, stesso posto e istante, torna col nome ufficiale, passa a lui: lei sola. Due oggetti gia' separati li unisce solo l'utente
  (44.6.1.3).
- **Pezzi di cometa**: 73P-B e 73P-C sono due oggetti, nei due formati. I satelliti naturali non si tengono: la riga si mostra
  fra le non lette. Una magnitudine AAVSO differenziale (DIF) anche.
- **Ora eliocentrica** (AAVSO, HJD): si tiene com'e' e lo si dice, dista fino a 8 minuti da quella terrestre.
- **Fuori dal backup**: si rifa' dai file, che sono dell'utente.
- **Provato** su un'esportazione vera, solo in locale: 748 righe, tutte lette, 692 misure, 209 oggetti.

## Dagli enti (passo 44.6.1.2)

`research/published.py`, `PUT /sites/{id}/mpc-code`, `GET` e `POST /research/register/check`; tabella `register_checks`,
colonne `state`, `published_in`, `said` di `register_measures`; prove `backend/tests/test_research_published.py`,
`frontend/tests/impostazioni-sito-codice.test.tsx`. Regole scelte da Claude il 25/12/2026.

- **Codice MPC nel sito**, in Impostazioni: senza, AstroLog non chiede niente. Viaggia col backup.
- **WAMO**, ogni giorno e a richiesta: chiede delle misure di quelle stazioni non ancora confermate, 2000 alla volta, col nome
  dell'osservatore come e' scritto nel file (maiuscole comprese) o con la riga a 80 colonne. Manda solo quello, che l'MPC ha
  gia'. Una riga ADES senza quel nome non ha con cosa essere chiesta e resta provvisoria.
- **Confermata** se pubblicata, con la circolare o la MPEC; **rifiutata** se respinta, tolta, doppione, non un pianetino,
  forse artificiale; il resto **provvisoria**, con le parole dell'MPC. Una rifiutata si richiede: puo' cambiare.
- **Di chi e' la risposta**: posto e istante della misura. Finche' non e' pubblicata l'MPC li nasconde: allora vale la data
  d'invio, per le misure dell'ultima notte prima di quell'invio (12 ore, entro 7 giorni), se tutte dicono la stessa cosa e ce
  n'e' una per ogni misura. Nel dubbio la misura resta provvisoria.
- **Inviata due volte**: conta la risposta migliore, confermata poi provvisoria poi rifiutata, perche' la seconda copia e'
  respinta come doppione della prima.
- **Corretta dopo**: la parola dell'MPC vale per il posto di cui l'ha detta. Se il file piu' nuovo ne dice un altro, oltre un
  secondo d'arco, la misura torna provvisoria e si richiede; una risposta senza posto a un nome usato per tutti e due i posti
  non le si da': aspetta la pubblicazione. Se un file cambia la misura mentre l'MPC risponde, la risposta non si scrive.
- **Le confermate** non si richiedono da sole, ma contano per capire quale notte era in un invio.
- `get-obs` scartato: da' le osservazioni di tutti, Eros supera 31 MB.

## Oggetti (passo 44.6.1.3)

`RicercaOggetti.tsx`, `RicercaOggetto.tsx`, `RicercaCurva.tsx`, `RicercaImporta.tsx`; `research/objects.py`;
`GET /research/register/objects`, `/{id}`, `PUT /{id}/words`, `POST /{id}/join`; tabella `register_notes`. Prove:
`backend/tests/test_research_objects.py`, `frontend/tests/ricerca-oggetti.test.tsx`. Regole scelte da Claude il 26/12/2026.

- **Schede**: `?scheda=oggetti`; una scheda compare quando c'e'. Cambiando scheda la stazione resta; oggetto e anno spariti
  escono dall'indirizzo da soli. La stazione in `?stazione=`, l'oggetto aperto in `?oggetto=`.
- **Notte** di una misura: da mezzogiorno a mezzogiorno nel fuso del sito con quel codice MPC, se no di casa.
- **Stato di un oggetto**: provvisorio finche' una misura lo e'; se no confermato se una lo e'; se no rifiutato.
- **Magnitudine**: la piu' chiara e la piu' debole nel filtro dell'ultima misura che l'ha visto; «piu' debole di» non conta.
- **Appunti e altre sigle** stanno per nome, non per oggetto: restano se i file si tolgono e si rimettono, e vanno nel backup.
  Con il solo nome dell'osservatore stanno sulla prima misura con quel nome, e se il suo file si toglie passano alla prossima: un'altra
  notte quel nome e' di un altro.
- **Unione**, solo a mano e senza ritorno: resta il numero sulla sigla, la sigla sul nome dell'osservatore, a pari quello aperto. La stessa misura nei due
  diventa una, con la parola migliore dell'ente; due misure di un file solo restano due. Mai una stella con un pianetino.
  L'unione non va nel backup, come il registro.
- **Curva**: una per filtro, le ultime 5000 misure; la scala mai sotto 0,2 magnitudini.
- **Provato** con 60.000 misure inventate: l'elenco in 0,4 s, la finestra in 0,03 s.

## Misure (passo 44.6.1.4)

`RicercaMisure.tsx`, `RicercaBersaglio.tsx`, `RicercaRegistro.tsx` (cornice comune con Oggetti); `research/by_measure.py`;
`GET /research/register/measures/places`, `/series`, `POST /measures/residuals`. Prove:
`backend/tests/test_research_by_measure.py`, `frontend/tests/ricerca-misure.test.tsx`. Regole scelte da Claude il 26/12/2026.

- **Generi**: Astrometria, Curve di luce, File importati (`?genere=`); oggetto `?misurato=`, anno `?anno=`, stazione `?stazione=`.
- **Bersaglio**: i residui giudicati, cerchi a 0,5 e 1 secondo d'arco; oltre 1 in rosso, oltre 1,6 fermi al bordo.
- **Giudicati**: non i rifiutati dall'MPC, ne' quelli con l'orbita incerta; nella tabella ci sono tutti.
- **Serie di luce**: una per oggetto, notte e filtro, con l'errore mediano. Le ultime 5000 posizioni; CSV di cio' che si vede.

### Residui

`research/residuals.py`, `research/checks.py`; tabelle `register_orbits`, `register_orbit_asks`; prove
`backend/tests/test_research_residuals.py`. Regole scelte da Claude il 26/12/2026.

- **Residuo**: posto misurato meno quello che l'orbita di JPL Horizons da' per la stazione a quell'istante, in secondi d'arco
  sul cielo (l'ascensione retta per il coseno della declinazione). Il posto dell'orbita sta accanto alla misura.
- **Parte** verso il JPL: numero o sigla ufficiale, codice MPC della stazione, istanti. Solo per le stazioni dell'utente. Un nome
  dato dall'osservatore non parte mai: puo' essere un oggetto da confermare.
- **Quando**: nel giro orario e a richiesta, mai due giri insieme, una domanda alla volta, al piu' 40 per giro e 200 istanti
  l'una; un oggetto al piu' una volta al giorno, salvo finire quello che non sta in un giro; se il JPL non risponde, o due
  risposte di fila non si leggono, sei ore di pausa anche per il pulsante (Fair Use del JPL). Un'orbita giovane si rilegge ogni 30 giorni, fino a 90
  giorni dalla misura.
- **Medie**: scarto quadratico medio delle distanze, medie in AR e Dec, da 3 misure in su. Fuori dove l'orbita e' incerta di
  piu' di 1 secondo d'arco (3 sigma): li' il residuo parla dell'orbita, non della misura.
- **Orologio**: quanto dopo l'ora scritta sono i posti, ai minimi quadrati del residuo lungo il moto sulla velocita'; i lenti non
  pesano. Taciuto se incerto di 1 secondo o piu'.
- **Provato** il 26/12/2026 su sei misure pubbliche di Eros del 1893-94 (stazione 802): da 0,1 a 0,95 secondi d'arco dai residui
  di NEODyS, che usa un'altra orbita.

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

## NEO e comete, i blocchi (passo 44.6.8)

`spine/research_moving.py`, `spine/research_plan.py`; prove: `backend/tests/test_research_blocks.py`. A
schermo: `RicercaInMoto.tsx`, prove `frontend/tests/ricerca-in-moto.test.tsx`.

- **Posa**: finche' l'oggetto non lascia la scia ammessa (setup, `streak_px`). Vuota: 6" o la larghezza di
  una stella dei frame misurati, la
  minore; mai oltre 5 minuti, o 1 minuto senza frame misurati. Il numero di pixel e' intero, almeno uno.
  Una posa a mano oltre la scia di oggi (setup cambiato, moto riscaricato) scende al massimo di oggi.
- **Durata**: un'ora (MPC: circa un'ora), meno se l'oggetto attraversa prima mezzo campo utile: la parte
  scritta nel setup (`field_pct`), vuota 80% del
  lato corto (NEOCP Helper). Contano il cambio e due deviazioni della sua posizione. Un oggetto veloce
  ha un blocco piu' corto, non piu' blocchi. Sotto 3 frame non si propone.
- **Chi e' troppo debole** resta fuori: tre posizioni nel blocco, ognuna a segnale 5 volte il rumore coi
  frame sommati; senza frame misurati, fino a mag 18.
- **Cielo**: buio della banda larga, altezza minima e bordi del sito, solo le ore date dall'MPC; dalla
  Luna sopra l'orizzonte almeno `research_moon_deg` gradi (20, Impostazione).
- **Filtro**: prima quelli trasparenti, poi V, G, R. Nessuna convenzione trovata: conta la luce.
- **Ordine**: prima chi serve misurare (da confermare, o utile per l'MPC), poi chi tramonta prima.
- **Posto**: i minimi tengono la loro ora; ogni oggetto prende l'ora libera in cui e' piu' alto, col
  cambio dai vicini e fuori dalla zona del flip. Si trascina intero. Un blocco salvato resta alla sua
  ora finche' il percorso di oggi lo permette; se un minimo gli cresce sopra, cade l'oggetto.
- **«Gia' ripreso»** (Marco, 24/12/2026): un NEO o una cometa ripresi bene tornano, in fondo all'elenco, il
  piu' vecchio per primo; un NEO esce del tutto quando lascia le liste dell'MPC. Bene: i frame annunciati
  sono almeno tre, senza un buco sopra un decimo, lunghi nove decimi del blocco che il piano di quella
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
  Planning Aid per i NEO confermati, comete osservabili, `confirmeph2` e `mpeph2` per i percorsi.
  Un giro: una decina di richieste, 8 secondi. Sono pagine per il browser: l'MPC non le garantisce ai
  programmi, quindi una risposta di altra forma e' `bad_answer`, mai una notte vuota.
  Vuoto e' solo cio' che l'MPC dice: ore soppresse, oggetto sotto l'orizzonte, sigla uscita dal NEOCP.
- **Chi**: fino a mag 21 e sopra 20 gradi dal sito (valori dei moduli dell'MPC); i 10 da confermare
  piu' luminosi, i 30 NEO dall'orbita piu' incerta (almeno 1"), le 20 comete piu' luminose. L'MPC
  dice se altre misure sono utili (`wanted`).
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
- **Filtro**: rosso, poi luminanza o trasparente (ExoClock I, 4.1). Verde, blu e V non si usano.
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

- **Fonte**: VSX dell'AAVSO da VizieR B/vsx, ogni mese, con lo stesso specchio del GCVS; VizieR ci mette 14-19 s a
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
  serie lunga un ciclo intero**, da una a cinque ore: dentro c'e' un massimo a qualunque ora cominci. Almeno 50 punti
  sul ciclo. Tornano dopo 30 giorni: nessuna tabella lo dice.
- **Posa**: la serie come i minimi; la visita di pochi frame prende la posa piu' corta con un errore di 0,01 magnitudini
  (manuale CCD dell'AAVSO, 2011: errore circa 1/(S/N)), senza saturare. Senza frame misurati il setup vale un telescopio da 10 cm sotto un cielo di periferia: chi li'
  satura in 10 s, o ha segnale sotto 20 volte il rumore in un minuto, non si propone.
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
  4 ore e 20. Sceglie il posto prima delle altre variabili e si trascina solo sul posto. Torna dopo 30 giorni. Chi Gaia non
  ha resta fuori. Al plugin e' una `variabile` come le altre.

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
- **Filtri**: V per nome o il verde, B, R; I e U solo per nome (i filtri a colori valgono TB, TG, TR, AAVSO Guide 2022 p. 109).
- **Blocco**: tre giri, un frame per ogni filtro chiesto che la ruota ha, a un'ora qualunque, dopo minimi e transiti. Posa
  una per tutti, la piu' corta fra i filtri, come le visite alle variabili, per una stella a meta' fra massimo e minimo: nessuno dice quant'e' stanotte.
- **Ordine**: prima le prioritarie, poi chi aspetta da piu' cadenze nel filtro piu' indietro (fino a dieci), poi la piu'
  luminosa. Un piano prende da solo quelle gia' seguite e 5 nuove.
- **Gia' ripresa**: 3 frame annunciati nello stesso filtro, cioe' tre giri; torna passata la sua cadenza.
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
- **Cadenza**: ogni 2 notti fino a 15 giorni dal giorno piu' luminoso, poi ogni 4 (Stahl et al. 2019, Lick: 1-2 vicino al
  massimo, 2-4 dopo; i 15 giorni sono il dm15 di Phillips 1993).
- **Blocco**: tre giri in V (o verde), B, R, I, quelli della ruota, come le campagne; a un'ora qualunque.
- **Ordine**: chi si segue gia', le classificate, chi e' vicino al massimo, le piu' luminose. Un piano prende le seguite e 5 nuove.
- **Gia' ripresa**: tre giri, come le campagne. La stessa notte il blocco resta nel piano, se la si vuole rifare.
- **Un nome che cambia**: classificata, da «AT» passa a «SN» e porta con se' le notti gia' fatte, anche
  quelle dei frame che il plugin annuncia ancora col nome di prima. Si cerca con qualunque nome.

## I minimi delle binarie a eclisse

Passo 44.6.2, `spine/research_events.py`, `spine/research_exposure.py`, `research/binaries.py`.

- **Fonti**: l'ora dagli elementi di Kreiner aggiornati a Cracovia (`EPHEM.TXT`), non da VizieR
  J/AcA/54/207 fermo al 2004: contro 22 minimi misurati dal 2022 lo scarto mediano e' 13 minuti
  invece di 122. Posto, magnitudini e durata dell'eclisse dal GCVS (VizieR B/gcvs, prima il CDS
  poi lo specchio di Harvard). Fuori chi non ha errori noti, magnitudini o, se EA, la durata. Si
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
  Senza frame misurati 60 s al massimo, con un avviso. **Binning** 2 quando la FWHM misurata e' di 6
  pixel o piu', mai oltre (AAVSO: 2-3 pixel per FWHM); vale per ogni tipo della Ricerca (44.6.10). Niente dither ne' autofocus nella serie.
