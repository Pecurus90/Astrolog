# 0058 -- Nome e password da un altro dispositivo: tutta l'app anche fuori casa

**Stato:** in vigore; 27/12/2026 (Marco 27/12: login unico, schermate, durata e blocco; i dettagli tecnici sono di
Claude; passo 44.8.2). Corregge ADR 0002 (il NAS senza login, e mai su Internet), ADR 0055 (da un altro PC solo il
plugin; sul NAS la chiave non serve) e ADR 0056 (da Internet niente; dal proxy solo un telefono abbinato).

## Contesto

Da fuori casa si entrava solo con una VPN, e su un desktop solo il plugin e un telefono abbinato. Marco vuole aprire tutta
l'app da un browser qualunque, senza VPN. L'utente resta uno (ADR 0010).

## Decisione

- **Un nome e una password soli**, in *Impostazioni*, *Accesso*. Due persone = due AstroLog.
- **Mai sul computer dove gira.** Da ogni altro dispositivo sempre; sul NAS anche in casa, perche' dietro Docker
  l'indirizzo di chi chiama puo' sembrare di casa. Sul NAS nessuno e' «questo computer».

| Chi chiama | Senza password | Con la password |
|---|---|---|
| questo computer (desktop) | chiave di avvio | uguale |
| un altro PC, o Internet (desktop) | solo il plugin; la pagina dice «chiuso» | si entra |
| dal proxy https (desktop) | telefono abbinato | si entra, o telefono abbinato |
| NAS, da casa | tutto aperto (ADR 0002) | si entra |
| NAS, da un indirizzo di Internet | solo il plugin con la chiave; «chiuso» | si entra |
| il plugin, sul NAS | da casa senza chiave | **con la chiave**, ovunque |

- **La password**: da 15 a 128 caratteri, nessuna regola sui segni, NFC; rifiutata se e' fra le comuni (5 329 voci da
  SecLists, MIT, nel pacchetto come impronte), se e' il nome utente o «astrolog», o pochi segni ripetuti.
- **Sta in `accesso.json`**, accanto al database, permessi 0600: scrypt N=2^14, r=8, p=5, sale di 16 byte. Non nel database,
  che si rifa' (principio 3) e lascerebbe aperto il NAS; non nel backup ne' nell'esportazione. Un file che non si legge chiude,
  non apre.
- **Dimenticata**: sul desktop si reimposta da questo computer, che non chiede la vecchia; sul NAS si cancella `accesso.json`
  e si riavvia.
- **Tentativi**: 5 liberi, poi 30 secondi che raddoppiano fino a un'ora; a 100 di fila il nome e' chiuso, e riapre solo
  una password nuova (Marco). Si contano **per nome scritto, vero o no**: l'attesa non dice chi esiste, e chi non sa il nome non
  fa scattare attese ne' chiusure a chi lo sa. Un errore solo per nome e password, con lo stesso lavoro. La password attuale, chiesta a chi e' gia'
  dentro, ha un conto suo per dispositivo.
- **Una password alla volta**, in coda otto per indirizzo e trentadue in tutto: provarne tante insieme non ferma l'app. Chi e'
  gia' dentro e la cambia ha una fila sua.
- **Mille nomi contati**, poi via i piu' vecchi, quello vero come gli altri; il conto dell'account verso i cento sta a parte e
  non si perde.
- **Il dispositivo** riceve una chiave di 32 byte in un cookie `HttpOnly`, `SameSite=Strict`, su https `__Host-` e
  `Secure`; nel database solo l'impronta. Con *Resta collegato* vale finche' lo si usa almeno una volta ogni 30 giorni (Marco:
  «una volta per dispositivo»; NIST ne suggerisce 30 in tutto); senza, finche' il browser e' aperto, al massimo un giorno.
- **Scollegare** spegne subito il dispositivo e le sue notifiche. Una password nuova scollega tutti gli altri. La prima, sul NAS,
  toglie anche le notifiche di chi entrava senza: ognuno le riaccende dopo essere entrato.
- **Una pagina straniera** non scrive col nostro cookie: ogni scrittura vuole la stessa origine (`Sec-Fetch-Site`, o
  `Origin` uguale a `Host`), se no 403 `foreign_page`.
- **Su http** si avvisa e si lascia entrare (Marco).
- **Il telefono abbinato** resta com'e' (ADR 0056), e da li' si puo' chiedere tutta l'app.

## Conseguenze

- Una rotta nuova e' chiusa da sola: una prova le chiama tutte da ogni provenienza e pretende il 401 `login_required`.
- **Il NAS senza password non promette niente a chi apre la porta sul router**: se Docker mostra il suo indirizzo al posto di
  quello vero, Internet sembra casa. La carta e la guida dicono: prima la password, poi la porta.
- **Un proxy muto sulla porta 8765 del desktop resta indistinguibile da questo computer** (ADR 0056), e ora che da fuori si entra
  pesa di piu': una pagina che scrive lo tradisce col suo `Origin`, una lettura no. Carta e guida danno solo la 8766.
- I cookie non guardano la porta: un altro programma sullo stesso nome del NAS riceve anche il nostro. Il nome porta
  l'`id` dell'account, cosi' due AstroLog non si scavalcano; per separarli davvero serve un nome a testa.
- Chi conosce il nome utente puo' tenere fuori un dispositivo **nuovo**; chi e' gia' dentro e questo computer no.
- Dietro Docker, dove tutti possono avere lo stesso indirizzo, chi tiene aperte una decina di prove insieme occupa la fila:
  un dispositivo nuovo resta fuori **finche' dura**, chi e' gia' dentro no. Un altro numero di posti sposta solo la soglia.
- Il nome vero si puo' scoprire con cento errori su quel nome e altri mille nomi: a quel punto l'ingresso e' gia' chiuso.
- Un dispositivo scaduto da solo (30 giorni senza uso) riceve ancora le notifiche. Sul NAS le perde con una password nuova o
  *Scollega gli altri*; sul PC non si distingue dal browser di casa: si toglie dalla carta *Dispositivi* di Notifiche.
- Una casa con IPv6 pubblico che chiama il NAS a quell'indirizzo passa per Internet: serve la password.
- Fuori: piu' account, secondo fattore, passkey, avviso a ogni nuovo ingresso.

## Fonti

Lette il 27/12/2026: NIST SP 800-63B-4 (<https://pages.nist.gov/800-63-4/sp800-63b.html>) par. 2.1.3 (30 giorni), 3.1.1.2
(password), 3.2.2 (tentativi: al massimo 100, attese «30 seconds up to an hour»), 5.1 (segreti di sessione e cookie); OWASP
*Password Storage* (scrypt), *Authentication* (un errore solo), *Session Management*, *CSRF Prevention*
(<https://cheatsheetseries.owasp.org>); MDN *Set-Cookie* (`Secure` e `__Host-` solo su https); SecLists
(<https://github.com/danielmiessler/SecLists>, MIT).
