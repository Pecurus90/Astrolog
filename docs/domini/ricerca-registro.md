# Ricerca, il registro delle misure

Contratto delle schede Oggetti, Misure e Invii: cosa si importa, cosa si chiede agli enti, cosa si mostra. La sezione, le fonti e la
scheda Stanotte stanno in `ricerca.md`.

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
- `get-obs` scartato per lo stato: da' le osservazioni di tutti; serve al confronto con gli altri, piu' sotto.

## Panoramica e segni (passo 44.6.1.6)

`RicercaPanoramica.tsx`; `research/overview.py`; `GET /research/register/overview`, `PUT /news/read`; colonne
`state_at` e `unread` di `register_measures`. Prove: `backend/tests/test_research_overview.py`,
`frontend/tests/ricerca-panoramica.test.tsx`. Regole scelte da Claude il 26/12/2026; i quattro segni sono di Marco (24/12).

- **Segni di un oggetto**, dalla sua finestra, accanto agli appunti e con la stessa vita: **da osservare**; **priorita' alta**, in cima
  a quelli; **archiviato**, via dall'elenco degli oggetti finche' non si chiede; **fuori dalle statistiche**, via dai conti, dalle
  novita' e dalle notti. Due oggetti uniti: vale il si' di uno dei due.
- **Conti** di tutto il registro, non dell'anno: il 1 gennaio sarebbero vuoti. Le MPEC sono circolari diverse, contate una volta.
- **Novita'**: misure confermate o rifiutate, insieme per oggetto e controllo, le ultime 12. L'istante e' quando la parola e'
  cambiata, non quando si e' chiesto; per una stella, quando si e' segnata, e non e' mai nuova: l'ha detto l'utente. Nuova
  finche' non si preme «Segna come lette», che vale per cio' che la pagina mostrava: non per un'altra stazione, ne' per cio'
  che arriva intanto. Vale anche per le piu' vecchie, oltre le 12.
- **Ultime notti**: 10, una riga per stazione. `/ricerca` senza scheda apre Stanotte.

## Statistiche (passo 44.6.1.6)

`RicercaStatistiche.tsx`; `research/statistics.py`; `GET /research/register/statistics`; l'altezza in `register_orbits`. Prove:
`backend/tests/test_research_statistics.py`, `frontend/tests/ricerca-statistiche.test.tsx`. Regole scelte da Claude il 26/12/2026.

- **Un anno alla volta**, in `?anno=`: l'ultimo misurato, se non si sceglie. Per mese accanto all'anno prima, per tipo coi suoi oggetti;
  un anno non finito si confronta con lo stesso periodo di quello prima.
  Chi e' fuori dalle statistiche non c'e' in niente.
- **Da cosa dipende la qualita'**: scarto quadratico medio dei residui per magnitudine, altezza, velocita', notte. Valgono i residui
  giudicati nella scheda Misure. Fasce di uguale numero, ai valori dell'utente: al massimo 4, di almeno 8 misure, i valori uguali insieme; notti: le ultime 6 con
  almeno 3. Migliore e peggiore si dicono solo oltre 2 sigma della loro differenza; se no «non si vede una differenza sicura».
- **Altezza**: dal JPL (quantita' 4 di Horizons), sull'orizzonte della stazione, senza rifrazione; una stazione senza orizzonte non ne ha.
- **Qualita' di un oggetto**, in elenco e finestra, da 3 residui: buona fino a 0,5 secondi d'arco, discreta fino a 1, i due cerchi del
  bersaglio. L'orologio e' fuori da mezzo secondo in su, e oltre 2 sigma.

### Il tuo posto fra gli altri

`RicercaPosto.tsx`; `research/ranking.py`; `GET /research/register/standing`; tabelle `mpec_years`, `mpec_stations`. Prove:
`backend/tests/test_research_ranking.py`. Regole scelte da Claude il 26/12/2026.

- **Fonte**: MPEC Watch, `obs-<anno>.html` (Universita' del Maryland; nessun robots.txt, letta il 26/12): una riga per stazione,
  con paese e numero di MPEC che la nominano. La pagina si scarica intera: il codice dell'utente non esce.
- **Quando**: solo se un sito ha il codice MPC. L'anno in corso una volta al giorno; ogni anno con misure nel registro una volta, e
  ancora fino al 7 gennaio dopo. Una pagina all'ora; se una non si legge, 6 ore, poi tocca prima agli altri anni.
- **Cosa si vede**: i primi due, e ogni stazione dell'utente con chi le sta accanto; a pari MPEC lo stesso posto; senza MPEC,
  nessun posto. Il paese e' quello della stazione piu' nominata.
- **Variabili**: niente. I totali dell'AAVSO stanno su un sito che rifiuta i programmi.

## Il report (passi 44.6.1.8 e 44.6.1.9)

`RicercaReport.tsx`, `RicercaReportDati.ts`; `research/period_report.py`, `research/report_template.py`; `GET /research/report`,
`/periods`, `GET` e `PUT /template`; tabella `report_template`, nel backup. Prove: `backend/tests/test_research_period.py`,
`frontend/tests/ricerca-report.test.tsx`. Regole scelte da Claude il 26/12/2026.

- **Da una notte a un'altra**, comprese; quattro periodi pronti, o un mese fra quelli misurati (Marco 26/12). Conti per stazione e in tutto, qualita' delle posizioni come nelle
  Statistiche, oggetti, MPEC, cosa aspetta l'ente, orologi fuori posto. Chi e' fuori dalle statistiche non c'e'.
- **Rivista per i soci** (Marco 26/12): copertina con quattro numeri e le parole dell'utente, attivita', protagonisti, precisione,
  posto fra le stazioni, stazioni, da sapere, tutti gli oggetti. Ogni parte si toglie; una vuota non ha titolo. `research/report_pages.py`,
  `RicercaReportPagine.tsx`; prove `backend/tests/test_research_pages.py`.
- **Attivita'**: una barra a notte fino a 62 notti, al mese, all'anno oltre i 24 mesi, col tratteggio delle stesse notti un anno prima
  (il 29 febbraio vale 28); oltre le 62 notti, il calendario degli ultimi 3 anni, il tono per quarti delle notti lavorate, o una serie lunga farebbe sbiadire le altre.
- **Protagonisti**: da 1 a 6. Proposti 4: priorita' alta, poi chi e' in una MPEC del periodo, poi i piu' misurati. L'orbita e' al giorno
  dell'ultima misura; senza orbita, la curva del filtro piu' usato. Le frasi sono dati, non giudizi.
- **Parole e protagonisti** sono di un periodo e di una stazione (`report_issues`, `GET` e `PUT /issue`), per nome e nel backup; non nel
  modello, che si da' ad altri.
- **Precisione** solo del periodo; il **posto** e' dell'anno in cui il periodo finisce, scritto sotto.
- **Il PDF lo fa il browser**, dalla sua finestra di stampa: anteprima e carta sono la stessa pagina, senza librerie.
  Sempre chiaro, A4. Il nome del file e' il titolo della pagina.
- **Modello**: nome in testa, due colori, carattere, logo, parti tolte. Si salva da se', una scrittura alla volta e anche chiudendo; «Salva modello» lo scarica in JSON, «Importa modello» lo
  rilegge. Puo' venire da un altro: entrano solo colori `#rrggbb`, tre caratteri, un logo rifatto in PNG di 900 x 300 al massimo.
  Vale anche per un backup: un logo che non si legge resta fuori.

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

## L'orbita (passo 44.6.1.7)

`RicercaOrbita.tsx`, `RicercaOrbitaDati.ts`; `research/elements.py`, `ephemeris/from_above.py`; `GET` e `POST
/research/register/objects/{id}/orbit`; tabella `register_elements`. Prove: `backend/tests/test_research_elements.py`,
`frontend/tests/ricerca-orbita.test.tsx`. Regole scelte da Claude il 26/12/2026.

- **Fonte**: JPL SBDB, per sigla esatta (`des`), di asteroidi e comete col nome ufficiale. Al JPL va solo la sigla. Al massimo 40 a
  giro, una alla volta e mai insieme a Horizons; si rileggono ogni 7 giorni, le sconosciute e le illeggibili ogni giorno; dopo un rifiuto,
  6 ore. Chi non e' mai stata chiesta si chiede anche dalla finestra, con le stesse 6 ore. Non serve il codice MPC di una stazione.
- **Disegno**: dal nord dell'eclittica, in scala; pianeti veri sulle loro orbite vere (DE421), l'oggetto portato dagli elementi al giorno
  con l'attrazione dei pianeti; a due corpi dove DE421 o il passo di un giorno non arrivano: un perielio sotto 0,29 ua
  in mezzo, o piu' di 30 anni dagli elementi. Contro Horizons: 0,0003 ua a 9 ua.
  Il riquadro va da Marte a Giove secondo l'afelio, e oltre se l'oggetto e' piu' lontano. Un passo e' di 30 giorni.
- **Grandezza** mai misurata: dalla luminosita', albedo da 0,25 a 0,05 (JPL CNEOS). Il perielio e' il prossimo.
- La **curva di luce** resta, a un tocco; una stella ha solo quella.

## Misure (passo 44.6.1.4)

`RicercaMisure.tsx`, `RicercaBersaglio.tsx`, `RicercaRegistro.tsx` (cornice comune con Oggetti); `research/by_measure.py`;
`GET /research/register/measures/places`, `/series`, `POST /measures/residuals`. Prove:
`backend/tests/test_research_by_measure.py`, `frontend/tests/ricerca-misure.test.tsx`. Regole scelte da Claude il 26/12/2026.

- **Generi**: Astrometria, Curve di luce, File importati (`?genere=`); oggetto `?misurato=`, anno `?anno=`, stazione `?stazione=`.
- **Bersaglio**: i residui giudicati, cerchi a 0,5 e 1 secondo d'arco; oltre 1 in rosso, oltre 1,6 fermi al bordo.
- **Giudicati**: non i rifiutati dall'MPC, ne' quelli con l'orbita incerta; nella tabella ci sono tutti.
- **Serie di luce**: una per oggetto, notte e filtro, con l'errore mediano. Le ultime 5000 posizioni; CSV di tutte.
- **Pagine**: gli elenchi della Ricerca vanno a pagine di 20 (Marco 26/12, `RicercaSfoglia.tsx`).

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

### Il confronto con gli altri

Marco e un socio del suo osservatorio, 26/12/2026 (chiesto gia' il 24/12): un'orbita sbagliata mette fuori tutti allo stesso modo, e la
misura e' buona lo stesso. `research/others.py`, `ephemeris/stations.py`; tabelle `register_others`, `register_other_asks`,
`observatories`; prove `backend/tests/test_research_others.py`. Il come l'ha scelto Claude.

- **Giudizio**: distanza dagli altri osservatori dove ci sono, se no dall'orbita; vale per voto, bersaglio, Statistiche e report. Chi e'
  confrontato entra nei conti anche con l'orbita incerta. In Misure si leggono tutte e due.
- **Altri**: le misure di tutti dell'oggetto (MPC `get-obs`, formato a 80 colonne: 11 KB per 2023 DW, 1,7 MB per Eros), entro 2 giorni
  dalla propria, di almeno 2 osservatori e 3 misure; il mezzo di ogni osservatorio, poi il mezzo degli osservatori. Per ogni notte
  bastano le 3 misure piu' vicine di ognuno dei 12 osservatori piu' vicini nel tempo: chi misura tutta la notte vale come gli altri. Fuori
  i propri e quelli nello spazio. Una misura corretta da un file nuovo si confronta da capo.
- **Stessa orbita per tutti**: una domanda sola a JPL Horizons, dal centro della Terra; la parallasse di ogni osservatorio la calcola
  AstroLog dai codici MPC. Contro Horizons a 0,08 unita' astronomiche lo scarto massimo e' 0,008 secondi d'arco.
- **Quando**: nel giro orario, 10 oggetti per volta; ogni settimana fino a 90 giorni dalla misura, perche' le misure degli altri arrivano
  tardi. Parte solo il nome ufficiale, mai quello dato dall'osservatore.
- **Provato** il 26/12/2026 su tre misure pubbliche di 2023 DW: 0,19-0,46 secondi d'arco da 33 misure di 11 osservatori.

## Invii (passo 44.6.1.5)

`RicercaInvii.tsx`; `research/sent.py`; `GET /research/register/sent`, `/sent/measures`, `PUT /files/{id}/published`; colonne
`register_measures.submission`, `register_files.published_at`. Prove: `backend/tests/test_research_sent.py`,
`frontend/tests/ricerca-invii.test.tsx`. Regole scelte da Claude il 26/12/2026.

- **Un invio all'MPC** e' cio' che dice WAMO: ogni misura porta il nome del suo invio, con dentro l'ora in cui e' arrivato.
  Niente ricevute da importare. Di una misura inviata due volte vale l'invio della parola tenuta.
- **In parte**: qualche misura confermata, non tutte. Rifiutato solo se lo sono tutte.
- **Non risultano inviate**: le posizioni che l'MPC, chiesto proprio di quelle, non conosce (`unknown_at`). Taciuto per chi non e'
  ancora stato chiesto, chi non ha un nome con cui chiederlo, chi ha un nome che l'MPC conosce da un'altra notte.
- **AAVSO**: un invio e' un file, e «Segna pubblicata» lo dice l'utente. Vale per le misure che stanno in quel file, finche' un
  file segnato le tiene; tolto il file, il segno se ne va con lui e non torna rimettendolo.
