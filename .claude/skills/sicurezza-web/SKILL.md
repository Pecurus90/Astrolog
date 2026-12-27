---
name: sicurezza-web
description: Usa quando aggiungi un endpoint, chiami un processo esterno (il solver), carichi una risorsa da fuori, tocchi la configurazione del frontend, o lavori con chiavi di servizi esterni.
---

# Sicurezza in ottica web

L'app e' **distribuita** e il repo e' **pubblico**: ogni scorciatoia diventa un problema su
una macchina che non e' la nostra, con un archivio che non e' il nostro.

**Processi esterni.** ASTAP si chiama con `subprocess.run` a **lista di argomenti**, mai
`shell=True`, sempre con `timeout`, e i percorsi dell'utente non passano mai da una
stringa di shell. Le uscite del solver vanno in una cartella nostra (`-o`), **mai accanto
al file dell'utente**: i suoi FITS non si toccano, e' una promessa dell'app. Il contratto
del solver -- quali indizi passare, cosa leggere dopo, il vocabolario del "perche' non
risolto", dove sta il binario sui tre bersagli -- e' di dominio e sta in
`docs/domini/spina.md`.

**Superficie web.** CSP esplicita, niente `innerHTML` per dato dinamico, validazione lato
server su **ogni** endpoint (Pydantic sugli input). Nessuna risorsa da CDN: il frontend si
serve da se'.

**Rete.** Chi entra lo decide un posto solo, `api/access.py`, prima di ogni rotta: questo
computer con la chiave di avvio, il plugin e il telefono abbinato con la loro, ogni altro
dispositivo con nome e password (`docs/adr/0058-nome-e-password-da-un-altro-dispositivo.md`). Una rotta nuova nasce
chiusa: non si apre da sola, si aggiunge a un elenco di `access.py` con la sua prova. Un NAS senza
password e' aperto alla casa (ADR 0002), e anche per questo nessun endpoint puo' fare danni
irreversibili senza conferma: i FITS non si toccano, e cancellare e' sempre un gesto
esplicito.

**Percorsi.** Tutto cio' che l'utente indica (cartelle, file) si risolve e si confina
dentro le radici che ha dichiarato: un `..` in una richiesta non esce mai dall'archivio.

**L'app non parla con nessuno da sola, per costruzione.** Nessuna telemetria, nessun invio
di errori. **Scarica da sola solo cio' che l'utente ha attivato** (Marco, 24/10/2026; ADR
0003): il meteo del sito predefinito e il suo storico, il catalogo stellare al primo avvio,
l'arricchimento online quando lo chiede; il controllo degli aggiornamenti solo se acceso.
Sempre da un indirizzo fisso, mai letto da un dato; il catalogo con checksum verificato
prima dell'uso e dichiarato a schermo, mai in silenzio.

**Licenze dei dati.** Un dato non commerciale **mai nel pacchetto**: ammesso solo scaricato
in cache, col credito accanto (Marco, 24/10/2026; ADR 0003). "Tutti i diritti riservati"
nemmeno in cache (la cache e' una copia, ADR 0023).

**Diagnostica.** Una segnalazione la fa l'utente, a mano, con la pagina
Diagnostica -- il cui testo **non porta percorsi dell'utente ne' coordinate di sito**: si
copia e si incolla in pubblico.

**Una dipendenza nuova entra con tre cose scritte accanto**: il difetto che risolve (se
non lo sai nominare, non serve), la sua licenza (deve stare con la GPL-3 del progetto), e
**una ruota pronta per le quattro architetture** -- Windows x64, Mac Apple Silicon, Linux
amd64, Linux arm64 (Mac Intel fuori, ADR 0043) -- oppure e' Python puro. Una libreria che su
arm64 si compila dal sorgente (e' successo con `photutils` in `old/`) non entra finche' la CI
non l'ha vista installarsi su tutte e quattro. Le versioni sono fissate; le vulnerabilita' le
cerca la CI.

**Segreti.** Chiavi e credenziali vivono in `.env`, si leggono con `os.environ`; gitleaks,
in pre-commit, blocca le righe che ci assomigliano. **Una chiave gia' committata non basta
spostarla: va revocata.** Git la conserva, e il repo e' pubblico.
