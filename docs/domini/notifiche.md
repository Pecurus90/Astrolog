# Notifiche -- contratto

AstroLog avvisa l'utente ad app chiusa, su PC, Mac, NAS, Android e iPhone. Deciso con Marco il
26/12/2026 (passo 44.7.1), dopo quattro pareri indipendenti sull'elenco. Cosa manda il plugin sta in
[`notte-col-plugin.md`](notte-col-plugin.md) par. 8. Costruiti l'invio (par. 3, passo 44.7.1.2) e
gli avvisi di N.I.N.A. (passo 44.7.1.3); gli altri no: lo stato e' in `docs/piano.json`, passi 44.7.1.x.

**Fonti**: [M] Marco · [C] documentazione pubblica · [P] provato · [Ded] deduzione · [T] da tarare.

## 1. Quali notifiche

Un interruttore solo per tutta N.I.N.A.; per le altre uno ciascuna [M]. Il resto (attese, unioni,
cosa parte acceso) e' di Claude.

**N.I.N.A.**, un interruttore:

| avviso | quando | dato |
|---|---|---|
| Sequenza avviata [M] | `sequenza_avviata` | c'e' |
| Sequenza finita [M], con scritto se completa o fermata prima della fine, e il riepilogo: frame, ore, errori | `sequenza_finita` con `esito`; `nina_chiuso` prima della fine conta come fermata. Fermata solo se non riparte entro 5 min [T] | c'e' |
| Guida persa | persa da 60 s [T], mai a sequenza ferma; si riarma dopo 5 min di guida [T] | `star_lost` parte subito: serve l'attesa |
| Errore: istruzione fallita, dispositivo scollegato | una per setup, notte e dispositivo o istruzione: il plugin ripete lo stesso guasto dopo ogni frame riuscito | c'e' |
| Condizioni non sicure, e tornate sicure | `non_sicuro`, `sicuro`, e `sicuro` dello stato dal vivo: gia' non sicuro all'avvio non da' eventi | in parte |
| Tetto in errore, chiuso durante la ripresa, aperto con condizioni non sicure | `tetto`, `sicuro`; la chiusura a fine notte e' normale | solo ultimo stato |
| La sequenza non e' partita | piano chiesto, ora d'inizio passata, nessun avvio | c'e' |
| Fuori linea | a sequenza avviata e non finita, da 5 min [T]; piu' setup insieme = un avviso, la rete | calcolato in lettura |
| N.I.N.A. collegato, nessun frame in arrivo | come `silent`, con lo stato dal vivo fresco | c'e' |
| Disco del PC di ripresa quasi pieno | non basta per i frame da fare; una per notte | calcolato in lettura |
| Copia dei frame su un altro disco fallita | `copia_fallita`, una per notte, anche dopo la fine e dopo mezzogiorno, pure se il setup ha gia' novita' della notte nuova: la copia parte a sequenza finita. Vale 8 ore; non conta fra gli errori del riepilogo, i frame restano sul PC | c'e' |
| Fine notte non in ordine: montatura non parcheggiata, tetto aperto | dopo 15 min [T] dalla fine, finche' N.I.N.A. e' aperta | c'e' |

**Come si decidono** (`notify/nina_alerts.py`, `notify/rounds.py`): ogni 20 secondi [T] un giro guarda le schede
della Torre e il registro dice cosa e' nuovo; la richiesta del plugin non aspetta niente. Regole [Ded]:

- Una sequenza ripartita entro 5 minuti non e' mai stata fermata, e non e' «avviata» di nuovo. N.I.N.A.
  chiusa, o caduta e riaperta, prima della fine conta come fermata, e il testo lo dice.
- **Un guasto spiega gli altri**: con condizioni non sicure o tetto chiuso non si dice la guida persa ne' il
  frame che manca; la guida persa spiega il frame che manca. Non sicuro, tetto e fermata condividono il
  posto sul dispositivo (`tag`): l'ultimo prende il posto di quello prima.
- **Non sicuro** si dice solo a sequenza in corso o in attesa: di giorno non e' una notizia. «Di nuovo
  sicure» solo se si era detto il contrario, e se lo sono da 5 minuti [T]: prima, una nuvola che torna
  lascerebbe sul telefono la parola sbagliata. Un tetto ancora aperto dopo 3 minuti [T] si dice.
- **Tetto chiuso** solo se prima, in quella sequenza, sono arrivati frame, e su un oggetto: chiuso in
  partenza o a fine notte e' normale.
- **Non partita**: 10 minuti [T] dopo l'ora del primo blocco, o dopo la richiesta se e' piu' tardi. Non se
  N.I.N.A. e' stato chiuso: e' una scelta.
- **Fuori linea** non conta il tempo in cui AstroLog era spento o il suo PC dormiva; e nei primi 2 minuti
  [T] dal risveglio non si dice niente: la coda del plugin (ogni 30 s) e il suo stato devono arrivare.
- `live_status` tiene da quando `phase`, `roof` e `safe` sono come sono: l'ultimo stato da solo non lo dice.
- Titolo e testo si tagliano a 120 e 400 caratteri: le parole del plugin possono essere lunghe, e un servizio
  push prende 4096 byte (RFC 8030 7.2).
- **Vale come notizia** 2 ore [T], il riepilogo di fine sequenza e la copia fallita 8: dopo si annota e basta. Chi non passa si
  riprova dopo 30 secondi, poi il doppio, al piu' ogni quarto d'ora [T], finche' vale.
- L'interruttore parte acceso: il si' lo da' gia' il dispositivo. Spento, gli episodi si annotano lo
  stesso: a riaccenderlo non si racconta il passato.

**Le altre**, un interruttore ciascuna:

| sezione | avviso | nota |
|---|---|---|
| Archivio | Scansione finita, coi file nuovi e quanto c'e' da confermare | solo con file nuovi; uno per giro, non per cartella |
| | Scansione fallita o cartella irraggiungibile | al cambio di stato; la cartella dopo 10 minuti [T] e riprovata, che un NAS si sveglia |
| | Frame annunciati e mai trovati | uno per notte, fino a 14 giorni indietro [T] |
| Meteo | Stanotte e' buona, e se poi peggiora | dalle 17 al sito [T] alla fine del buio, una per notte, sito e modello; peggiora = oltre 5 punti [T] sotto il verdetto detto. Nel testo il progetto da riprendere |
| Progetti | Obiettivo raggiunto | una per progetto e obiettivo; chi e' gia' pieno al primo sguardo non e' notizia |
| | Un progetto entra nei suoi mesi buoni | il primo del mese dalle 9 [T], tutti in uno; mai toccando soglie o sito |
| Ricerca | NEO nuovo che puoi riprendere | solo da confermare; sigla NEOCP mai nel testo ne' nel registro: l'MPC chiede di non divulgarla |
| | Un oggetto che segui ha cambiato stato | ripreso negli ultimi 90 giorni [T]: supernova classificata, campagna finita |
| | MPEC sui tuoi oggetti o sulla tua stazione | dalla pagina intera delle ultime cento, ogni 6 ore [T] (`research/circulars.py`); vale 2 giorni [T] dalla sua data |
| | Tue misure confermate o rifiutate | un avviso per controllo, non per misura |
| | Supernova nuova che puoi riprendere | |
| | Cometa nuova che puoi riprendere | nuova = sigla recente, non «entrata fra le 20 piu' luminose» |
| | Campagna AAVSO nuova che puoi seguire | |
| | Transiti e minimi di stanotte | un riassunto la sera, col primo dell'elenco |
| Sistema | Backup fallito | |
| | Chiave di un servizio rifiutata | solo 401 e 403 |
| | Disco di AstroLog quasi pieno | sotto 2 GB, finito sopra 3 [T] |
| | Versione nuova di AstroLog | quando ci saranno i rilasci |

Archivio, meteo, progetti e sistema si guardano ogni 5 minuti [T] (`notify/app_alerts.py`). I guasti in
corso stanno in `troubles`: li scrive chi li trova, e chi passa li toglie.

«Che puoi riprendere» = sta fra le proposte di stanotte di uno dei setup (`spine/night_plan.research`): magnitudine,
altezza, buio e filtri. Si guarda dalle 17 a mezzanotte, mai con stanotte da nuvole; chi e' nuovo aspetta una notte
buona per 7 giorni [T]. «Nuovo» si legge sull'elenco intero (`research_newcomers`), prima del taglio ai piu' luminosi:
il primo elenco e' muto, i percorsi dell'MPC valgono 12 ore [T], e cometa e supernova devono avere anche una sigla recente. Un avviso per tipo e per sera. Senza filtro sarebbero circa 17 NEO
(MPC, 2024), 12 MPEC (MPEC Watch, 2025) e 74 supernove (Bright Supernova, 2025) al giorno. Contati su elenchi veri del 27/12/2026, un rifrattore da 550 mm
in Italia e sette sere: 219 supernove nuove e 9 NEO ancora in elenco fanno 1 avviso ciascuno, piu' un riassunto per sera.

**Fuori**, con la scelta di Marco: oggetto nuovo, flip e guida ritrovata (restano nel diario della
Torre), altri avvisi del plugin (non ne manda), frame non risolti, orbite aggiornate.

## 2. Regole di tutti gli avvisi

- **Una volta per episodio**: un registro di cio' che e' gia' stato detto, chiave avviso, soggetto ed
  episodio, scritto con l'invio (`notices_said`) e tenuto nel backup, mai nell'esportazione. Un guasto solo che accende piu' righe (tetto,
  sicurezza, guida, fine) da' un avviso.
- **Primo giro muto**: primo scaricamento, database rifatto o ripristino riempiono il registro e basta.
- **Conta quando e' successo**, non quando arriva: il plugin ha la coda su disco, e un evento di ieri
  non e' una notizia. Scadenza breve (TTL, RFC 8030) per gli avvisi della notte.
- L'invio sta in un lavoro di fondo (`push_queue`), mai nella richiesta del plugin.
- Niente posizione del sito nel testo. Il corpo e' cifrato fino al dispositivo (RFC 8291).
- A schermo si dice che ad AstroLog spento non parte niente.

## 3. Come arrivano

Web Push, mandata da AstroLog; servizi di Google, Apple e Mozilla in mezzo, senza account.

- **https** [M]: il browser da' il service worker solo a un indirizzo sicuro, https o `localhost`
  (MDN, *Secure contexts*). Sul PC dove gira basta `localhost`; dagli altri dispositivi serve
  Tailscale con https o un proxy dell'utente. Il nome della macchina finisce nei registri pubblici dei
  certificati (tailscale.com/kb/1153).
- **iPhone**: iOS 16.4, app aggiunta alla schermata Home, manifest `standalone`, permesso chiesto dopo
  un tocco (webkit.org/blog/13878). Una push senza notifica visibile fa revocare il permesso.
- **Android**: Chrome e Firefox. Suono e importanza li comanda il telefono.
- **Telefono con AstroLog su PC o Mac**: si abbina una volta con un codice e ha una chiave sua, che si
  spegne; apre la Torre e le notifiche, non l'archivio (ADR 0056; `api/access.py`, `api/phones.py`,
  `spine/phones.py`, `AppAbbinata.tsx`, `ImpostazioniTelefoni.tsx`). Un dispositivo entrato con la password (ADR
  0058) le riceve come un browser del PC: scollegato, o con la password cambiata da un altro, non piu'. Provato [P] il 27/12/2026 con Chrome a
  misura di telefono e un nome `ts.net` finto: codice, Torre, prova e avviso di N.I.N.A. arrivati.
- **Libreria**: `pywebpush` 2.5.0 (MPL-2.0), con `cryptography` (Apache-2.0 o BSD, ruote per le quattro
  architetture di ADR 0043). `sub` di VAPID senza percorso, scadenza sotto le 24 ore: Apple rifiuta il
  resto.
- **Iscrizione morta**: 404 e 410 la tolgono.
- **Chiave** (`push_key`): P-256, l'unica che VAPID ammette (RFC 8292 3.2); una sola, fatta al primo
  avvio. Con un'altra ogni dispositivo dovrebbe riattivarsi, quindi sta nel backup coi dispositivi
  (`push_devices`): tornano insieme, e solo dove nessuno si e' ancora iscritto. Mai nell'esportazione.
- **Solo servizi noti**: Google, Mozilla, Apple, Microsoft (`notify/devices.py`); un altro indirizzo e'
  un 422, e un rinvio non si segue: chi chiama la rotta non fa chiamare altri host ad AstroLog.
- **Codice**: `astrolog/notify` (chiave, dispositivi, invio, parole nella lingua dell'app),
  `api/notifications.py`, `ImpostazioniNotifiche.tsx`, `notificheDelBrowser.ts`, il service worker in `frontend/public/`.
  L'indirizzo di un dispositivo non esce mai intero: la pagina si riconosce dalla fine.

**Provato il 26/12/2026** [P]: da Python a Chrome 1,2 s, decifrata. A schermo non e' comparsa: Windows
aveva le notifiche di Chrome spente, e `showNotification` riesce lo stesso. L'app non puo' accorgersene:
serve «Manda una prova», con scritto dove guardare. Dall'app (passo 44.7.1.2): da Impostazioni a Chrome
su `localhost` in 0,5 s. Android e iPhone non ancora provati.
