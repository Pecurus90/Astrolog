# Notifiche -- contratto

AstroLog avvisa l'utente ad app chiusa, su PC, Mac, NAS, Android e iPhone. Deciso con Marco il
26/12/2026 (passo 44.7.1), dopo quattro pareri indipendenti sull'elenco. Cosa manda il plugin sta in
[`notte-col-plugin.md`](notte-col-plugin.md) par. 8. Costruito l'invio (par. 3, passo 44.7.1.2); gli
avvisi no: lo stato e' in `docs/piano.json`, passi 44.7.1.x.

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
| N.I.N.A. collegato, nessun frame in arrivo | come `silent`, con lo stato dal vivo fresco | da costruire |
| Disco del PC di ripresa quasi pieno | non basta per i frame da fare; una per notte | calcolato in lettura |
| Fine notte non in ordine: montatura non parcheggiata, tetto aperto | dopo la fine, finche' N.I.N.A. e' aperta | da costruire |

**Le altre**, un interruttore ciascuna:

| sezione | avviso | nota |
|---|---|---|
| Archivio | Scansione finita, coi file nuovi e quanto c'e' da confermare | solo con file nuovi; uno per giro, non per cartella |
| | Scansione fallita o cartella irraggiungibile | al cambio di stato; il giro automatico oggi lo scrive solo nel log |
| | Frame annunciati e mai trovati | |
| Meteo | Stanotte e' buona, e se poi peggiora | a un'ora fissa, una per notte; peggiora = oltre 5 punti [T] sotto il verdetto detto. Nel testo il progetto da riprendere |
| Progetti | Obiettivo raggiunto | una per progetto e obiettivo |
| | Un progetto entra nei suoi mesi buoni | al cambio di mese, non toccando soglie o sito |
| Ricerca | NEO nuovo che puoi riprendere | sigla NEOCP mai nel testo: l'MPC chiede di non divulgarla |
| | Un oggetto che segui ha cambiato stato | |
| | MPEC sui tuoi oggetti o sulla tua stazione | |
| | Tue misure confermate o rifiutate | un avviso per controllo, non per misura |
| | Supernova nuova che puoi riprendere | |
| | Cometa nuova che puoi riprendere | nuova = sigla recente, non «entrata fra le 20 piu' luminose» |
| | Campagna AAVSO nuova che puoi seguire | |
| | Transiti e minimi di stanotte | un riassunto la sera |
| Sistema | Backup fallito | l'esito oggi non si scrive |
| | Chiave di un servizio rifiutata | solo 401 e 403 |
| | Disco di AstroLog quasi pieno | |
| | Versione nuova di AstroLog | quando ci saranno i rilasci |

«Che puoi riprendere» = magnitudine e altezza dal sito, col buio. Senza filtro sarebbero circa 17 NEO
(MPC, 2024), 12 MPEC (MPEC Watch, 2025) e 74 supernove (Bright Supernova, 2025) al giorno.

**Fuori**, con la scelta di Marco: oggetto nuovo, flip e guida ritrovata (restano nel diario della
Torre), altri avvisi del plugin (non ne manda), frame non risolti, orbite aggiornate.

## 2. Regole di tutti gli avvisi

- **Una volta per episodio**: un registro di cio' che e' gia' stato detto, chiave avviso, soggetto ed
  episodio, scritto con l'invio e tenuto nel backup. Un guasto solo che accende piu' righe (tetto,
  sicurezza, guida, fine) da' un avviso.
- **Primo giro muto**: primo scaricamento, database rifatto o ripristino riempiono il registro e basta.
- **Conta quando e' successo**, non quando arriva: il plugin ha la coda su disco, e un evento di ieri
  non e' una notizia. Scadenza breve (TTL, RFC 8030) per gli avvisi della notte.
- L'invio sta in un lavoro di fondo, mai nella richiesta del plugin.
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
- **Telefono con AstroLog su PC o Mac**: oggi ADR 0055 lo chiude fuori. Si abbina una volta con un
  codice e ha una chiave sua, che si spegne; apre la Torre e le notifiche, non l'archivio [Ded]: ADR
  0055 da aggiornare.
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
