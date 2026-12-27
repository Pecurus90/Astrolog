# 0055 -- La strada del plugin: qualunque rete, una chiave per computer

**Stato:** in vigore; il telefono lo corregge ADR 0056; un altro PC e il NAS con la password ADR 0058; accettata, 22/12/2026 (Marco 13/12 e 22/12; passo 44.5);
corretta il 27/12/2026 (Marco: il plugin da qualunque rete; prima solo casa e Tailscale; passo 44.8.1). Corregge ADR 0002 sul
desktop; il NAS e la pagina restano come li'. Contratto: `notte-col-plugin.md` par. 5, 6, 8.

## Contesto

N.I.N.A. gira di solito su un altro PC, e Marco ne ha due; AstroLog sta su un PC, un Mac o un NAS. ADR 0002
faceva ascoltare il desktop solo su `127.0.0.1`: il plugin da un altro PC non arrivava.

## Decisione

- **Il desktop ascolta sulla rete di casa, sempre** (Marco 22/12: niente interruttore): IPv4 e IPv6,
  porta 8765. Al primo avvio Windows chiede il permesso di rete. `ASTROLOG_HOST=127.0.0.1` lo
  richiude su questo PC.
- **Chi entra lo decide un posto solo**, `api/access.py`, prima di servire qualunque cosa:
  - da questo PC, come ADR 0002: la chiave di avvio;
  - le rotte del plugin (`PLUGIN_ROUTES`), **da qualunque indirizzo**, con la chiave di un computer
    (Marco 27/12): da che rete chiama N.I.N.A. lo sceglie chi lo installa (casa, VPN, proxy, porta
    aperta). Senza chiave, o sbagliata o spenta, 401 `token_required` in JSON; mai un rifiuto perche'
    l'indirizzo e' di Internet o perche' e' http: lo si dice in Impostazioni;
  - da un altro PC, il resto no, nemmeno la pagina: porta la chiave di avvio. 403 `plugin_only`,
    anche da questo PC con la chiave di un computer: 401 vuol dire solo chiave mancante, sbagliata o
    spenta, e ferma la coda del plugin;
  - da fuori casa, il resto no: 403 `outside_home`. Casa = indirizzi privati (RFC 1918, 3927, 4193,
    4291) e Tailscale (100.64.0.0/10, fd7a:115c:a1e0::/48).
- **Una chiave per computer con N.I.N.A.** (Marco 22/12; supera la chiave unica del 13/12): 32 byte
  casuali, intera solo quando nasce; nel database l'impronta SHA-256 e gli ultimi quattro caratteri. Si
  spegne o si rifa' senza toccare gli altri. Sta nel backup delle risposte: un database rifatto non
  chiude fuori il plugin. Il ripristino aggiunge solo i computer che mancano: uno gia' presente
  resta com'e', o un file vecchio riaprirebbe una chiave spenta o rifatta. Esporta e Importa non li
  portano, come le chiavi dei servizi (ADR 0017): il file di un altro non apre questa macchina.
- **Sul NAS la chiave non serve** (ADR 0002), ma una sbagliata o spenta e' un 401: se c'e', dice chi
  chiama.
- **Il nome con cui si chiama** (`Host`) si controlla dove una pagina straniera puo' passare dal
  browser (DNS rebinding): da questo PC e sul NAS. `*.ts.net` e' ammesso sul NAS. Un altro PC ha gia'
  mostrato la chiave.

## Conseguenze

- Una rotta nuova del plugin si aggiunge a `PLUGIN_ROUTES`, o da un altro PC e' un 403.
- Su http la chiave viaggia in chiaro: chi ascolta la rete puo' leggerla, e con quella leggere setup
  e piano e mandare frame, eventi e miniature, non vedere l'archivio. Con Tailscale o https e'
  cifrata. Se e' stata letta, *Nuova chiave* la spegne.
- Da Internet la chiave non si indovina (32 byte casuali): niente blocco dopo i tentativi.
- Un PC con un indirizzo IPv6 pubblico in casa entra come gli altri.
- Sul NAS senza password un indirizzo pubblico non apre l'app, ma dietro Docker puo' sembrare di casa:
  prima la password, poi la porta (ADR 0058).

## Fonti

Tailscale: <https://tailscale.com/docs/concepts/tailscale-ip-addresses>,
<https://tailscale.com/kb/1033/ip-and-dns-addresses>, <https://tailscale.com/kb/1081/magicdns>
(lette il 22/12/2026).
