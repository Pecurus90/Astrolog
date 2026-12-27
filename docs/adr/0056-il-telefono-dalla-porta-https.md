# 0056 -- Il telefono entra dalla porta https, si abbina una volta, apre la Torre e le notifiche

**Stato:** in vigore; 27/12/2026 (decisione di Marco del 26/12 in `notifiche.md` par. 3; i dettagli tecnici
sono di Claude; passo 44.7.1.4). Corretta da ADR 0058: con nome e password da fuori si apre tutta l'app. Corregge ADR 0055, che teneva fuori ogni pagina da un altro dispositivo.

## Contesto

Le notifiche push vogliono una pagina aperta da un indirizzo https (MDN, *Secure contexts*). Su PC e Mac AstroLog
parla http, e a chi non e' quel computer risponde solo alle rotte del plugin: il telefono restava fuori. Sul NAS
entra gia', senza chiave (ADR 0002): li' manca solo l'https.

## Decisione

- **L'https lo mette un proxy sullo stesso computer**: Tailscale Serve, o quello dell'utente. AstroLog non tiene
  certificati.
- **Il proxy ha una porta sua**, quella dopo (8766), aperta solo su `127.0.0.1`: chi arriva da li' non e' mai «questo
  computer», anche se il proxy non dice niente (nginx senza configurazione). Occupata da un altro programma, l'app parte
  lo stesso e i telefoni no.
- **Mandato per sbaglio sulla porta dell'app** (8765) lo tradiscono le sue intestazioni, o un nome (`Host`) che non e'
  `localhost`: uno dei due basta (`api/access.py`, `caller`; `home_net.is_proxied`).
- **La pagina che riceve non porta la chiave di avvio** e dice di essere su un telefono: il frontend monta solo
  `AppAbbinata`, non l'app intera.
- **Si abbina una volta** con un codice di 6 cifre mostrato sul computer: vale 10 minuti, una volta sola, e muore dopo
  5 tentativi sbagliati (NIST SP 800-63B-4). Sta solo in memoria.
- **Una chiave per telefono**, come i computer col plugin: 32 byte casuali, nel database l'impronta. Apre
  `PHONE_ROUTES`: la Torre, in sola lettura, e le notifiche **sue**. Tutto il resto e' 403 `phone_only`: archivio,
  impostazioni, documentazione dell'API.
- **Togli** spegne il telefono e con lui le sue notifiche. Sta nel backup, mai nell'esportazione; torna con la chiave
  delle notifiche o non torna.
- **Da Internet niente**: con Tailscale Funnel o la porta aperta sul router l'indirizzo e' pubblico, 403
  `outside_home`.
- **Il plugin** passa anche dal proxy, da Internet compreso (ADR 0055), con la chiave del suo computer.
- **Sul NAS** non cambia niente: il telefono apre tutta l'app.

## Conseguenze

- Una rotta nuova per il telefono si aggiunge a `PHONE_ROUTES`: una prova chiama ogni rotta dell'API con la chiave di
  un telefono, e fuori dall'elenco pretende il 403.
- Un proxy con un nome suo, non `*.ts.net`, va scritto in `ASTROLOG_HOSTS`, anche sul desktop.
- Resta un caso solo: un proxy sulla porta 8765 che si chiama `localhost` e non aggiunge intestazioni e'
  indistinguibile da questo computer. La guida e la carta *Telefoni* danno la 8766.
- La chiave sta nella memoria del browser del telefono: cancellati i dati del sito, si riabbina. Su iPhone si abbina
  dall'app della schermata Home, l'unica che riceve notifiche.

## Fonti

NIST SP 800-63B-4 par. 3.1.3 e 3.2.2; <https://tailscale.com/kb/1312/serve>,
<https://tailscale.com/kb/1153/enabling-https>, <https://tailscale.com/kb/1311/tailscale-funnel> (lette il 27/12/2026);
`uvicorn/middleware/proxy_headers.py` (chi chiama dietro un proxy del loopback);
<https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/>.
