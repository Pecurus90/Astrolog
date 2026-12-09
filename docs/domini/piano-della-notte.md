# Il Piano della notte -- contratto

Il **Piano della notte** decide cosa si fa una notte (o un giorno, per il Sole), in che ordine, e
lo esporta in un file per il programma che riprende. Pagina `/piano-della-notte`, voce nel menu
Altro ([`navigazione.md`](navigazione.md)). I progetti li crea il Planner
([`planner.md`](planner.md)); qui si compongono. Le parole stanno in
[`glossario.md`](glossario.md): «piano», mai «sequenza» (e' la parola di N.I.N.A.); oggetto, mai
bersaglio; setup, mai corredo.

Non e' portata (24/10/2026): la voce manca da `pagine.tsx`. Le decisioni vengono da ADR 0013 e
dalla tavola approvata da Marco (Piano della notte v30.1 con le correzioni 0ter, riordino v32): il
disegno vince sulla forma, questo contratto su cosa si fa e perche'. I testi fra «» sono quelli
approvati, salvo dove e' detto «proposta».

## Cosa chiede l'utente

Le prove nascono col porting, una per riga.

| richiesta | prova |
|---|---|
| Vedo cosa conviene stanotte fra i miei progetti, con le ore che mancano per filtro | -- |
| Un pulsante riempie la notte con regole scritte e mi dice il perche' di ogni ora | -- |
| Vedo i conflitti in rosso solo per regole vere, e il meteo come striscia | -- |
| Esporto un file per la notte intera e lo apro nel programma di ripresa | -- |
| Con due montature faccio due piani della stessa notte | -- |
| Riprendo Luna, pianeti e Sole a video, coi pannelli calcolati dall'app | -- |
| Metto in fila transiti di esopianeti, NEO, variabili, campagne AAVSO, supernove | -- |

## Le decisioni

### Cosa e' (ADR 0013)

- **L'app non comanda l'hardware**: cupola, tetto, parcheggio e sicurezza restano al programma di
  ripresa; tutto passa dal file esportato.
- **Il piano interno non dipende dal programma**: N.I.N.A. e' la prima traduzione, le altre si
  aggiungono senza rifare il piano. **Un file per la notte intera**.
- **Un piano per setup e sito** (Marco, 9/12/2026, supera «per postazione»; il plugin tiene setup
  e sito nel profilo di N.I.N.A., [`notte-col-plugin.md`](notte-col-plugin.md) §5): due setup, due
  piani della stessa notte. Il setup **si sceglie in tendina** (Marco, v26.1), con sotto in piccolo
  «mono · ruota 7 filtri» o «a colori · senza ruota».
- In testa: «Stanotte» di partenza, pillole per le notti dopo; il sito attivo e il verdetto della
  notte in una riga, col rimando «Meteo ↗».

### Tre linguette per tecnica (Marco, 19/10/2026)

**«Deep sky» · «Sistema solare» · «Ricerca»**, una per notte e setup: deep sky fa solo deep
sky, ricerca solo ricerca. Due setup possono fare due linguette diverse. Cambiare linguetta
con blocchi nel piano chiede «Il piano di stanotte si svuota: cambio?» · «Cambia» / «Annulla».

- **Deep sky**: progetti DSO dal Planner e **comete** (posa lunga), per sigla («C/2026 A1»,
  «12P»), posizione da JPL Horizons ricalcolata per ogni blocco; senza rete «Serve la rete per la
  posizione della cometa.». Export per N.I.N.A.
- **Sistema solare**: Luna, pianeti, Sole, a video. Interruttore «Notte · Giorno»: Notte da
  tramonto ad alba, Giorno da alba a tramonto (Sole), con la striscia del Meteo di giorno e la riga
  fissa «Filtro solare sempre davanti all'ottica. Tetto e sicurezza li gestisce N.I.N.A.». Come e
  con che cosa si riprende: da decidere di nuovo con Marco (7/12/2026, niente export).
- **Ricerca**: un elenco solo, Criteri «Esopianeti · NEO · Variabili · Campagne AAVSO ·
  Supernove», accesi di partenza; i tipi sono Criteri, non pagine. Export per N.I.N.A.
- In tutte, sotto le proposte, **«Eventi di stanotte»** dal modo Eventi del Planner (ISS, eclissi,
  occultazioni lunari): **solo informazione** (Marco, 7/12/2026), fuori dal piano che legge N.I.N.A.:
  niente blocco, niente buco, nessun tipo «evento»; se ne arriva uno, il plugin lo scarta. Un
  oggetto si trascina sulla linea del tempo, o «Aggiungi».

### Le proposte

Gia' calcolate dal sito e dall'orizzonte importato, nell'ordine **si chiude stanotte -> ore di
posa -> ore mancanti** (`ereditato.md` F; Percent Complete di Target Scheduler).

- Deep sky: i progetti alti stanotte. Ogni proposta: nome («oggetto · ottica · camera»), **«4 h di
  posa»** e basta (Marco, 24/10/2026: niente ore visibili accanto; ore di posa di ADR 0034, per
  banda della Luna), il giudizio della Luna per banda, ore mancanti per filtro («Hα 1 h 50 · OIII
  4 h»). «Si chiude» = ultime settimane nei mesi buoni.
- Sistema solare: i progetti salvati alti stanotte (Luna, pianeti), il Sole di giorno.
- Ricerca: transiti visibili coi margini, minimi delle variabili, NEO osservabili, campagne AAVSO,
  supernove sopra la soglia.

### Il piano automatico (Marco, 19/10/2026)

**«Completa il piano»** tiene i blocchi messi a mano e riempie il resto; **«Rifai il piano»** da
capo; dopo ognuno «Annulla» torna a prima. Regole fisse, nessuna impostazione, nessuna priorita' a
mano, nessun punteggio. Una riga d'aiuto sotto i pulsanti.

**Deep sky e Ricerca** — «Prima le ore fisse, poi chi scende prima, vicino al suo transito.»
1. Prima gli eventi a ora fissa.
2. Fra chi passa altezza minima (30°, massa d'aria 2: Telescope Live, LCO) e massima, durata
   minima sopra soglia nel buio (Telescopius), crepuscolo e Luna: **chi scende prima** (Setting
   Soonest di Target Scheduler); a pari merito l'ordine delle proposte.
3. Ogni blocco si sposta il piu' vicino possibile al suo transito, se c'e' spazio.
4. Un blocco non scende sotto la durata minima (meno cambi: Target Switch Penalty).
5. Filtri **per fasce** (Marco, 7/12/2026; supera «a blocchi» del 19/10): ogni fascia oraria del
   blocco ammette le righe la cui regola della Luna passa (banda larga senza Luna, stretta con la
   Luna: Brecher, S&T nov. 2017); dentro la fascia il **giro**: «dithering ogni N» frame, poi la
   riga piu' indietro sul suo obiettivo (i rapporti escono dalle ore). Le fasce sono una proposta:
   l'utente le cambia o tiene un filtro solo, con un avviso, mai un blocco. Nessun ordine per altezza.
6. Le ore «non adatte» del meteo si evitano finche' c'e' altro posto: non sono un conflitto
   (scelta nostra: Target Scheduler reagisce solo durante la notte). Per un setup **senza
   sensore di sicurezza** (lo dichiara il plugin) invece le ore «non adatte» restano vuote: «pausa meteo» col park, e una
   notte tutta non adatta non ha piano (Marco 9/12, D6 di [`notte-col-plugin.md`](notte-col-plugin.md)).
7. Due eventi di ricerca sovrapposti: entra quello che ci sta tutto coi margini, a pari merito il
   piu' alto; l'altro resta fra le proposte con «Si sovrappone a {oggetto}: escluso.».

**Sistema solare** — «Ogni corpo nell'ora col seeing migliore sopra la soglia, vicino al transito.»
1. Fra le ore sopra l'altezza minima, la classe di seeing migliore (quelle di Meteo); a pari merito
   la piu' vicina al transito; senza previsione, al transito. Il seeing previsto non ha verifiche
   pubblicate: e' una preferenza, non un conflitto.
2. Giove: se la Macchia Rossa passa al meridiano centrale con Giove sopra soglia, il blocco si
   centra su di lei (±50 min, S&T).
3. Luna a mosaico: piu' alta possibile, pannelli dal terminatore (Omegon, Sky at Night).

**Il perche' dell'ora**, riga piccola sul blocco messo dal piano: «al transito 01:15» · «seeing
buono 02:00» (al passaggio: «previsione del seeing, non una misura») · «Macchia Rossa al meridiano
23:40» · «prima che scenda: sotto 30° alle 23:10» · «Hα con la Luna, RGB dopo le 01:30» · «Hα dal
crepuscolo nautico, 20:05». Spostato a mano, il blocco perde la riga.

Restano fuori, abitudini senza fonte: ordine dei filtri per altezza, ordine ovest-est; e dalla
documentazione di Target Scheduler: priorita' a mano, punteggi e pesi, grader, ripianificare dopo
ogni posa, Wait Plan, umidita'. Per dopo: cadenza dei filtri, bilanciamento dei pannelli, blocco a
cavallo del flip.

### La linea del tempo

Da tramonto ad alba (Giorno: da alba a tramonto), orizzontale sul desktop.

- **Fasce del cielo** come Meteo; **Luna**: curva sottile, fase in testa, tratteggiata dove conta
  (sopra l'orizzonte, ADR 0034); **Meteo**: striscia sottile del verdetto ora per ora, senza
  previsione «Previsione non disponibile»; nessun buio: «Nessun buio stanotte.».
- **Blocchi**, uno per oggetto: nome, filtri coi tempi («Hα 2 h · OIII 1 h»), curva d'altezza,
  «transita 01:15». Aperto, il **conto**: «Hα 12 × 300 s = 1 h · dither 4 × 34 s · filtro 8 s ·
  autofocus 1 × 3 min → 1 h 05».
- **Mosaico Deep sky**: tutti i pannelli ogni notte, dal piu' indietro, e il primo cambia ogni
  notte (Mosaic Completion di Target Scheduler): «pannelli 3 · 4 · 1 · 2».
- **Meridian flip**: un blocco puo' passare il meridiano e paga il flip (tacca «Flip»). **Zona del
  flip** = da transito − «pausa prima del meridiano» a transito + «minuti massimi dopo il
  meridiano», coi numeri del profilo di N.I.N.A., che il plugin manda (Marco, 7/12/2026; doc
  N.I.N.A. Options › Imaging: il flip cade fra «Minutes after meridian» e «Max. minutes after
  meridian», la pausa ferma l'inseguimento prima): fascia grigia.
- **Avvio** (raffreddamento, unpark, e i passi accesi del setup: «aspetta che sia sicuro ·
  apre il tetto · apre il coperchio»), **cambio** fra due oggetti (puntamento e centratura,
  autofocus), **chiusura** (park, chiude il tetto, flat, riscaldamento): i flat sono una parte
  della chiusura, non un blocco («Flat · Hα OIII · 25 + 25», solo col pannello: Marco 9/12, D1 di
  [`notte-col-plugin.md`](notte-col-plugin.md)), blocchi «stelle» nel crepuscolo per i progetti
  che le chiedono (D4), «pausa meteo» senza sensore (D6), eventi fissi col lucchetto.
- Un pezzo senza tempo scritto non si disegna: «Scrivi i tempi in Impostazioni: {elenco dei
  mancanti}.».

### Sistema solare: progetto, blocco, export (Marco, 19/10/2026)

- **Progetto**, dal Planner («Salva come progetto»), senza ore da raggiungere: corpo; setup (ottica
  · camera, barlow o riduttore); per Luna e Sole mosaico «Intero» o «Zona», pannelli numerati,
  sovrapposizione (20%), ordine (Luna dal terminatore, Sole riga per riga); filtro dalla ruota o
  «Nessun filtro», Sole «Luce bianca · Hα»; ripresa per pannello (per filtro sui pianeti): posa in
  ms e frame, con durata e fps calcolati («2000 frame · 5 ms · circa 40 s»), «Regione» facoltativa.
- **Blocco**: «Luna · mosaico 12 pannelli · 18 min», pannelli come tacche; «Giove · R G B · 3 × 1
  min». Durata = pannelli × (ripresa + spostamento fra pannelli).
- **Puntare senza stelle**: l'app calcola distanza e angolo di ogni pannello dal centro del corpo;
  il programma li applica all'ora della ripresa, inseguendo il corpo. Sul disco niente plate
  solving: i buchi li copre la sovrapposizione. I frame si tengono fuori dalle cartelle
  dell'archivio.
- **Chi esegue il video: da decidere** (Marco, 7/12/2026: tolto l'export per un programma video e
  ADR 0029 su questo punto); come e con che cosa riprendere Luna, pianeti e Sole si decide di nuovo.
- Conflitto del Giorno: «Sole sotto 30° dalle 16:40.».

### Ricerca: i tipi e le fonti

Elenco unico, «Aggiungi oggetto» per nome, ognuno col suo segno:
- **Esopianeta** («WASP-12 b»): ora fissa; blocco da 1 h prima dell'ingresso a 1 h dopo l'uscita,
  base almeno 30 min (D. Conti, *A Guide to TTV Target Observing*, BAA 2022; Swarthmore Transit
  Finder): «transito 22:41-01:12 · base 1 h prima e dopo». Fonti NASA Exoplanet Archive ed
  ExoClock, effemeridi rifinite dai dilettanti (Marco, 7/12/2026).
- **Il flip nelle serie** (transiti, minimi, campagne) lo decide AstroLog, non il plugin (Marco,
  7/12/2026, supera «decide l'utente» e la risposta 6 al plugin). Impostazione del setup
  «Flip al meridiano durante le serie di Ricerca: Si' / No». No: nessuna serie attraversa la zona
  del flip; zona nella sola base o fuori dall'evento di una campagna: la serie si accorcia prima
  della zona (base sotto 30 min: il conflitto della base); zona nell'evento: l'oggetto non entra.
  Si': la zona sta nella base, fuori da ingresso-uscita (minimo: minimo ± durata/2); nell'evento
  l'oggetto non entra, conflitto in rosso.
- **Variabile** («Algol»): binaria a eclisse col minimo a ora fissa («minimo 23:58»), le altre
  blocchi brevi e flessibili. Da VizieR (B/vsx, J/AcA/54/207 Kreiner), non dall'API VSX non
  ufficiale.
- **NEO** («2026 TX»): flessibile, «posizione dal Minor Planet Center, serve la rete». NEOCP solo
  per uso personale, scaricato per l'utente, mai ripubblicato. Posa, durata e centro del blocco
  li calcola AstroLog; strisciata ammessa (px) e quota del sensore stanno nel setup, non nel
  plugin (Marco, 7/12/2026).
- **Campagna AAVSO**: Target Tool API con la chiave dell'utente; stella, filtro, cadenza («ogni 2
  min per 4 h» o «istantanea»), priorita', «ultima: 3 giorni fa», «Alert ↗».
- **Supernova**: Transient Name Server con la chiave bot dell'utente, piu' brillanti di mag 17 (la
  lista di Rochester); nome, magnitudine, galassia ospite, giorni dalla scoperta.
- Senza chiave: «Serve la chiave {AAVSO / TNS} in Impostazioni.». Vuoto: «Nessun oggetto di
  ricerca stanotte. Aggiungine uno per nome.».
- Fuori: occultazioni asteroidali (tempo GPS, nessuna API pubblica), scoperta e segnalazione,
  fotometria (AstroImageJ, software AAVSO), rapporti ADES e AAVSO (né AstroLog né il plugin:
  Marco, 7/12/2026), allarmi in tempo reale. I frame di ricerca si tengono
  fuori dalle cartelle: dentro li paga il solver e finiscono in Da confermare.

### Conflitti in rosso

Solo regole decise, sul blocco e nell'elenco sotto («{n} conflitti»):
- «Si sovrappone a {oggetto}.»;
- «Sotto 30° dalle 03:10.» / «Dietro l'orizzonte dalle 03:10.» / «Sopra 80° dalle 23:40.»;
- «Luna a 38°: in banda larga servono 45°.»;
- «Copre il transito della ISS delle 21:14.»;
- «Base prima del transito sotto 30 min.»;
- «Arrivi al transito con 5 min di margine.» (tempo libero prima di un evento fisso minore di
  puntamento + autofocus + cambio filtro);
- «Il flip cade nella pausa prima del meridiano.»;
- «Il flip cade nel transito: zona 23:40-00:25.» («nel minimo», «nella serie»; Marco, 7/12/2026).
Il meteo non e' un conflitto.

### Totali ed export

«Buio 7 h 40 · pianificato 6 h 10 · avvio, cambi, chiusura e flat 1 h 05 · libero 25 min».
**N.I.N.A. legge il piano** (Marco, 7/12/2026; supera il file esportato): AstroLog e' il planner,
il plugin N.I.N.A. di Marco esegue. Il piano e' salvato per setup, sito e notte, con versioni; il
plugin lo legge (mai push), puo' comporlo con le regole di qui (`deepsky` o `research`) e lo
corregge all'ultimo minuto (righe, fasce, fine del blocco, un filtro solo): ogni scrittura e' una
versione nuova con l'origine, vince l'ultima, 409 sulla versione vecchia; a notte avviata cio'
che N.I.N.A. esegue non si sostituisce. La pagina mostra «letto da N.I.N.A. alle {ora}». I frame
annunciati si abbinano alla scansione per camera, inizio UTC, durata, filtro, dimensioni in pixel
e nome del file (Marco 9/12). **Con il plugin** (Marco 9/12, con la sua decisione 0011): la notte
la propone AstroLog, l'utente la cambia e la conferma nel plugin; le ore dei progetti sono due
cifre separate, provvisorie dai frame annunciati dal plugin subito dopo la notte e confermate solo dalla
scansione; un margine per gli scarti in percentuale (Impostazione) alza le ore da pianificare; il
finito lo segna solo l'utente; tutto questo solo nel Deep sky: un oggetto della Ricerca nasce e
finisce nella sua notte. Ore da riprendere (Marco 9/12, come Target Scheduler; formula in
[`notte-col-plugin.md`](notte-col-plugin.md) §2): a zero il progetto esce dalle proposte con
«Segnarlo come finito?»; se la scansione toglie ore torna nelle proposte. Flat: col
pannello nella chiusura del plugin, dei soli set usati (Marco 9/12, D1). **Chi fa cosa nella notte
col plugin, dal piano all'esecuzione: [`notte-col-plugin.md`](notte-col-plugin.md)**, che vince su
questo paragrafo. Autofocus e offset
di fuoco restano in N.I.N.A. Contratto v1 e ADR da scrivere dopo il passo 44.3 C4b. Gia' fissato
(7/12/2026): il piano porta tutto risolto per la notte (passi dell'automazione accesi, filtri che
vogliono i flat stanotte); transiti e minimi: posa di AstroLog, il plugin la corregge con 2-5 frame
di prova sul picco ADU (metodo ExoPlanets), poi fissa, e rimanda quella usata; comete: punti
(UTC, RA, Dec) ogni 10 min sul blocco, il plugin interpola; cadenza AAVSO: `cadence_s` e fine,
un giro di filtri a ogni tacca, una tacca persa non si recupera; flip: il piano arriva gia' giusto
(«Il flip nelle serie»), il plugin non lo controlla e lascia il flip al trigger di N.I.N.A., niente
`meridian_utc`; una serie che passa comunque il meridiano il plugin la mostra in giallo; eventi del
modo Eventi: fuori dal piano (sopra, «Eventi di stanotte»); cartella dei frame di ricerca:
opzione del plugin (il percorso vive sulla macchina di N.I.N.A.). Chiesto dal plugin (8/12/2026),
rete di sicurezza in N.I.N.A.: `notte.altezza_minima` = l'Impostazione «Altezza minima, Deep sky»
(`planner_alt_deg`); `notte.orizzonte_margine` = 0, perche' AstroLog conta sopra il piu' alto fra
altezza minima e orizzonte del sito, senza margine. Campi opzionali: presenti, nel plugin sono di
sola lettura; assenti, il plugin usa 30° e 0° (CONTRATTO.md del plugin, 8/12/2026). Crepuscolo e Luna per filtro li applica
AstroLog (soglie di [`planner.md`](planner.md), ADR 0034): ogni filtro arriva gia' nelle sue ore, il
plugin non aggiunge regole.

### La Luna

- **Banda larga o stretta per la notte**: la regola della Luna di Meteo (`meteo.md`, ADR 0034): di
  fabbrica la convenzione ING, buona sotto 25%, incerta fino a 65%, contata dall'orizzonte;
  **modificabile in Impostazioni › Luna** e uguale in tutta l'app (Marco, 24/10/2026). Supera i
  gradini 25/50% e la Luna da -5° di ADR 0013. La pillola «banda stretta» e' gialla, non rossa:
  la Luna cambia cosa si riprende, non rovina la notte (Marco, 20/10/2026).
- **Luna per oggetto**: la lorentziana per filtro delle soglie del Planner
  ([`planner.md`](planner.md), *Le soglie dell'utente*); ogni filtro solo nelle ore in cui passa.

### Impostazioni › Planner e setup

- **Soglie** del Planner ([`planner.md`](planner.md)); «Altezza massima» superata dal bordo alto
  del sito (Marco 9/12/2026, passo 44.5.1).
- **Flip, per setup**, accanto ai tempi (Marco, 7/12/2026): «Pausa prima del meridiano» ·
  «Minuti dopo il meridiano» · «Minuti massimi dopo il meridiano» si leggono dal profilo di
  N.I.N.A., li manda il plugin, in sola lettura (una casa sola, 9/12: due copie divergono e il piano
  dice «flip nella base» mentre N.I.N.A. flippa nel transito); «Flip al meridiano durante le serie
  di Ricerca: Si' / No».
- **Tempi della notte, per setup** (Marco, 9/12/2026: supera «per postazione» e «uguali per tutta
  l'app»). **Le voci sono i passi della routine del
  plugin** (Marco, 9/12/2026): il plugin manda l'elenco dei passi che esegue, AstroLog ne fa le
  righe; dopo ogni notte il plugin manda quanto e' durato ogni passo, e AstroLog propone il
  valore misurato accanto al campo («misurato: 4 min, ultime 5 notti»), l'utente lo tiene o lo
  cambia (Marco, 9/12/2026). Forme (plugin, 9/12): `POST /nina/steps` (alla conferma della
  notte e al cambio delle spunte; `id`, `name`, `group` avvio/oggetto/frame/chiusura, `on`; un
  passo e' gruppo + id, `filter_change` e `autofocus` stanno in due gruppi; id sconosciuto
  mostrato col suo `name`); `POST /nina/night_report` a fine notte, in coda se AstroLog e' spento
  (`night_id`, `step_runs` con `id`, `group`, `start_utc`, `duration_s`, `ok`, `target_key` solo
  per oggetto); setup e sito in ogni chiamata. Misurato = mediana delle righe `ok` delle ultime 5
  notti (scelta nostra: la mediana regge un puntamento finito male). Per ogni oggetto della
  Ricerca, visite comprese (Marco, 9/12/2026, accordo col plugin): la preparazione parte a
  `inizio − prep_s`, nella finestra solo la sequenza; `prep_s` = somma dei passi `oggetto`
  accesi (`star_test` solo a ora fissa), mai avvio e chiusura; `seq_s` = il conto del blocco
  (frame, scaricamenti, cambi filtro, dither, autofocus periodici, flip), per una campagna la
  durata di una tacca, sempre <= `cadence_s` (se no l'oggetto non entra, conflitto). Una visita
  in ritardo si fa solo se `fine − inizio dei frame >= seq_s`; senza `seq_s`, oltre 30 s di
  ritardo si salta con un warning. Una campagna in ritardo fa le tacche che ci stanno intere. Senza misure: vuoti, fonte «nessuna convenzione: scegli tu»
  (nessuna fonte da' tempi standard; Target Scheduler non li stima). Il margine sta dentro il
  numero: «Scrivi tempi larghi: il margine sta dentro il numero.».
  - Avvio e chiusura (min): «Raffreddamento della camera» · «Unpark» · «Apertura del tetto» ·
    «Park» · «Chiusura del tetto» · «Riscaldamento della camera» (le due del tetto solo se il
    plugin vede un tetto);
  - Per oggetto (min): «Puntamento e centratura» · «Autofocus»;
  - Durante i frame: «Cambio filtro» (s) · «Dither col settle» (s) (il «Dithering ogni» N frame
    sta in Impostazioni › N.I.N.A., tavola v93; partenza 1 come N.I.N.A.) ·
    «Scaricamento del frame» (s) · «Un autofocus ogni» (ore, stima) · «Meridian flip» (min) ·
    «Spostamento fra pannelli» (s) · «Flat e dark-flat per filtro» (min).
- **Attrezzatura**, per setup, in sola lettura «dal profilo di N.I.N.A.» (Marco 9/12/2026: la vede il
  plugin e la dichiara, supera le spunte Si'/No; passi di N.I.N.A.: Open/Close Dome Shutter, Park
  Dome, Open/Close Flat Panel Cover). Tetto motorizzato senza sensore: la conferma si blocca salvo
  «a mio rischio» ([`notte-col-plugin.md`](notte-col-plugin.md) §3):

| il plugin vede | nel piano |
|---|---|
| tetto o cupola motorizzati | si apre prima dell'unpark; chiusura: park, poi chiude |
| sensore di sicurezza | si apre col sicuro; senza, decide la previsione («pausa meteo») |
| pannello per i flat | si apre il coperchio; la chiusura lo chiude e fa i flat |

- **Flat** solo col pannello, ogni notte, dei soli set usati (filtro + gain + offset + binning), a
  fine notte dopo il park (Marco 9/12, D1 di [`notte-col-plugin.md`](notte-col-plugin.md); supera
  flat di cielo, «Quando» e la loro finestra): «Flat per set» 25 di partenza, avviso sotto 20
  «Sotto 20 flat la calibrazione aggiunge rumore.» (20: Sky at Night, forum; 30-50: High Point);
  «Dark-flat» Si' di partenza, stesso numero. Dark dalla libreria dell'utente. I flat stanno solo
  qui: l'app non gestisce i file di calibrazione.
- **Ricerca**: «Supernove piu' brillanti di» mag 17. Le chiavi AAVSO e TNS stanno in Impostazioni ›
  Servizi, con Meteoblue ([`navigazione.md`](navigazione.md)).
- **Ruota portafiltri**: nessuna opzione, viene dal setup; con la ruota contano i cambi filtro.

### Stati

Senza sito: «Serve un sito: il piano dipende da dove sei.»; nessun progetto: «Nessun progetto
ancora.» · «Apri il Planner»; nessun progetto alto: «Nessun progetto alto piu' di {n} gradi
stanotte.»; nessun pianeta alto: «Nessun pianeta alto piu' di {n} gradi stanotte.»; piano vuoto:
«Trascina qui un progetto.»; valori fuori scala: «Un numero da {min} a {max}.», senza limiti «Un
numero.». Gli altri stati sono quelli della tavola v30.1.

### Telefono

L'**elenco** della v28.4 (Marco): niente linea verticale; proposte in un foglio dal basso, Criteri
in cima, i due pulsanti sotto; bersagli da 44 px.

### L'ordine di costruzione (ADR 0013)

Prima Deep sky (progetti, inquadratura, piano, export N.I.N.A.), gli eventi del modo Eventi come
informazione; poi
esopianeti, variabili e campagne AAVSO (coordinate fisse, conti in locale); poi supernove e
transienti; per ultimi comete e NEO, che chiedono la rete ogni notte.

## Cosa NON fa

Non comanda l'hardware. Non decide durante la notte (niente ripianificazione dopo ogni posa).
Non scarta frame ne' li vota. Non fa fotometria. Non mischia deep sky e ricerca nello stesso piano.
Non usa il «relax» della Luna vicino all'orizzonte di Target Scheduler: nessuna fonte.
