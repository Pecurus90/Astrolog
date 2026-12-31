# Il Piano della notte -- contratto

Il **Piano della notte** decide cosa si fa una notte (o un giorno, per il Sole) e in che ordine;
il plugin N.I.N.A. lo legge col pulsante «Genera sequenza» ([`notte-col-plugin.md`](notte-col-plugin.md),
riscritto il 12/12/2026, vince su questo testo per chi fa cosa). Pagina `/piano-della-notte`, voce nel menu
Altro ([`navigazione.md`](navigazione.md)). I progetti li crea il Planner
([`planner.md`](planner.md)); qui si compongono. Le parole stanno in
[`glossario.md`](glossario.md): «piano», mai «sequenza» (e' la parola di N.I.N.A.); oggetto, mai
bersaglio; setup, mai corredo.

Portata il 21/12/2026 (passo 44.4.2), desktop, Deep sky, dalla consegna v139 (tavola v100+v101):
`/piano-della-notte`; cio' che manca e' in `handoff/differenze-dalle-tavole.md`. Le decisioni vengono da ADR 0013 e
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
| Il plugin legge la notte intera e ne fa la sequenza di N.I.N.A. | -- |
| Con due montature faccio due piani della stessa notte | -- |
| Riprendo Luna, pianeti e Sole a video, coi pannelli calcolati dall'app | -- |
| Metto in fila transiti di esopianeti, NEO, variabili, campagne AAVSO, supernove | minimi: `test_research_events.py` |

## Le decisioni

### Cosa e' (ADR 0013)

- **L'app non comanda l'hardware**: cupola, tetto, parcheggio e sicurezza restano al programma di
  ripresa; tutto passa dalla sequenza che il plugin genera.
- **Il piano interno non dipende dal programma**: N.I.N.A. e' la prima traduzione, le altre si
  aggiungono senza rifare il piano. **Il piano lo modifica solo AstroLog**; alla generazione si
  congela (Marco, 12/12/2026).
- **Un piano per setup e sito** (Marco, 9/12/2026, supera «per postazione»;
  [`notte-col-plugin.md`](notte-col-plugin.md) §5): due setup, due
  piani della stessa notte. Il setup **si sceglie in tendina** (Marco, v26.1), con sotto in piccolo
  «mono · ruota 7 filtri», «a colori · senza ruota» o, posti non noti, «mono · ruota» (Marco, 21/12/2026);
  se nessuno dice della ruota solo «mono» («senza ruota» e' una risposta, 44.4.2.4).
- In testa: «Stanotte» di partenza, pillole per le notti dopo; il sito attivo e il verdetto della
  notte in una riga, col rimando «Meteo ↗».

### Le linguette per tecnica (Marco, 19/10 e 24/12/2026)

**«Deep sky» · «Sistema solare»**; la Ricerca e' una sezione a se' ([`ricerca.md`](ricerca.md)).
Deep sky e Ricerca hanno ognuna il suo piano, sempre pronto per notte e setup: quale si esegue lo
sceglie l'utente in N.I.N.A. col pulsante del plugin (Marco, 14/12/2026, supera «una linguetta per
notte»; [`notte-col-plugin.md`](notte-col-plugin.md) §4). Cambiare linguetta non svuota nulla.

- **Deep sky**: progetti DSO dal Planner e **comete** (posa lunga), per sigla («C/2026 A1»,
  «12P»), posizione da JPL Horizons ricalcolata per ogni blocco; senza rete «Serve la rete per la
  posizione della cometa.». Export per N.I.N.A.
- **Sistema solare**: Luna, pianeti, Sole, a video. Interruttore «Notte · Giorno»: Notte da
  tramonto ad alba, Giorno da alba a tramonto (Sole), con la striscia del Meteo di giorno e la riga
  fissa «Filtro solare sempre davanti all'ottica. Tetto e sicurezza li gestisce N.I.N.A.». Annullato
  (Marco, 29/12/2026): nessuna scaletta dei video, i numeri della ripresa li da' il Planner.
- **Ricerca › Stanotte**: un elenco solo, Criteri «Esopianeti · NEO · Variabili · Campagne AAVSO ·
  Supernove», accesi di partenza; i tipi sono Criteri, non pagine. Export per N.I.N.A.
- Sotto le proposte, **«Eventi di stanotte»** dal modo Eventi del Planner (ISS, eclissi,
  occultazioni lunari): **solo informazione** (Marco, 7/12/2026), fuori dal piano che legge N.I.N.A.:
  niente blocco, niente buco, nessun tipo «evento»; se ne arriva uno, il plugin lo scarta. Un
  oggetto si trascina sulla linea del tempo, o «Aggiungi»: senza ore, il blocco va dove lo
  metterebbe «Completa il piano», gli altri restano fermi; se non va, la pagina dice perche':
  gia' nel piano (`in_plan`), nessun'ora adatta nel tempo libero (`not_up`), tempo libero
  troppo corto (`no_room`). Una proposta e' un progetto: un mosaico chiesto col pannello 0 vale tutti i suoi
  pannelli per «Aggiungi», il primo non ancora nel piano per il trascinamento.
- **Quali eventi**: quelli del sito di casa fra il tramonto e l'alba del piano, senza cio' che capita
  spesso (`eventi.md`); una riga apre l'evento nel Planner. Il piano di un altro sito non ha la carta;
  Ricerca › Stanotte non ce l'ha ancora.

### Le proposte

- Un progetto aperto che nessuna notte puo' riprendere (senza ore d'obiettivo, o senza inquadratura), o
  con una riga senza filtro nel piano di un setup con ruota, lo dice in coda alle proposte e negli avvisi del
  plugin, una frase per progetto (Marco, 21/12/2026, Issue #169): `test_night_left_out.py`.

Gia' calcolate dal sito e dall'orizzonte importato, nell'ordine **si chiude stanotte -> ore di
posa -> ore mancanti** (`ereditato.md` F; Percent Complete di Target Scheduler).

- Deep sky: i progetti alti stanotte. Ogni proposta: nome («oggetto · ottica · camera»), **«4 h di
  posa»** e basta (Marco, 24/10/2026: niente ore visibili accanto; ore di posa di ADR 0034, per
  banda della Luna), il giudizio della Luna per banda, ore mancanti per filtro («Hα 1 h 50 · OIII
  4 h»). «Si chiude» = ultime settimane nei mesi buoni. Ore di posa = i minuti in cui l'oggetto
  puo' riprendere (su, cielo e Luna per le sue righe), ognuno per la trasparenza della sua ora
  (`night_compose.exposure_s`, come le Ore di posa dei progetti in Dashboard); un minuto senza
  previsione le rende ignote: «ore di posa senza previsione». Per l'ordine un minuto ignoto pesa 1
  (44.4.3).
- Sistema solare: i progetti salvati alti stanotte (Luna, pianeti), il Sole di giorno.
- Ricerca: transiti visibili coi margini, minimi delle variabili, NEO osservabili, campagne AAVSO,
  supernove alla portata del setup (ricerca.md).

### Il piano automatico (Marco, 19/10/2026)

**«Completa il piano»** tiene i blocchi messi a mano e riempie il resto; **«Rifai il piano»** da
capo; dopo ognuno «Annulla» torna a prima. Regole fisse, nessuna impostazione, nessuna priorita' a
mano, nessun punteggio. Una riga d'aiuto sotto i pulsanti.

**Deep sky e Ricerca** — «Prima le ore fisse, poi chi scende prima, vicino al suo transito.»
1. Prima gli eventi a ora fissa.
2. Fra chi passa altezza minima (30°, massa d'aria 2: Telescope Live, LCO) e bordo alto, durata
   minima sopra soglia nel buio (Telescopius), crepuscolo e Luna: **chi scende prima** (Setting
   Soonest di Target Scheduler); a pari merito l'ordine delle proposte. **Chi resta su cede** (Marco
   23/12/2026, 44.5.6): il blocco finisce un cambio prima che si liberi un altro progetto che
   scende prima di lui e ha davanti, nel posto libero, almeno la sua durata minima (chi e' gia' su e
   aspetta non conta); se prima di cedere non ci sta il minimo (un pannello che si riprende solo intero: tutto), non parte e si
   aspetta. Finito il giro, chi e' stato interrotto (da un altro o da un blocco a mano) va avanti
   dove nessuno ha preso il posto, poi **riprende** nel posto libero, ogni volta che ci sta, mai
   sotto il minimo: anche piu' blocchi dello stesso oggetto. Non si cede fra pannelli di un
   mosaico, ne' da chi e' all'ultimo mese buono a chi non lo e'. Su 6056 notti simulate: uguali 78%; nelle 360 del difetto
   le ore perse di chi tramonta da 4,37 a 2,07; in media 8 minuti pianificati in meno a notte.
3. Ogni blocco si sposta il piu' vicino possibile al suo transito, se c'e' spazio.
4. Un blocco non scende sotto la durata minima (meno cambi: Target Switch Penalty).
5. Filtri **per fasce** (Marco, 7/12/2026; supera «a blocchi» del 19/10): ogni fascia oraria del
   blocco ammette le righe la cui regola della Luna passa (banda larga senza Luna, stretta con la
   Luna: Brecher, S&T nov. 2017); dentro la fascia il **giro**: «dithering ogni N» frame, poi la
   riga piu' indietro sul suo obiettivo (i rapporti escono dalle ore). Le fasce sono una proposta:
   l'utente le cambia o tiene un filtro solo, con un avviso, mai un blocco. Nessun ordine per altezza.
6. Le ore «non adatte» del meteo si evitano finche' c'e' altro posto: non sono un conflitto
   (scelta nostra: Target Scheduler reagisce solo durante la notte). Dopo la generazione il meteo
   non tocca il piano: col tetto decide il sensore (Marco 12/12, supera la «pausa meteo» del 9/12).
   Non adatta = la parola dell'ora del Meteo, trasparenza sotto 40 (ADR 0034, scritta in
   `weather_view`); incerta non si evita, un'ora senza previsione nemmeno. Due passate: prima tutti
   fuori dalle ore non adatte (anche lo spostamento verso il transito; «chi scende prima» si legge
   sul cielo vero, non sulle ore buone: chi resta su non ruba la finestra a chi tramonta); poi chi e' rimasto senza
   blocco, nel posto libero, anche nelle ore non adatte. Chi ha un blocco
   dalla prima passata non ne prende un altro nelle ore non adatte (44.4.3).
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

Da tramonto ad alba (Giorno: da alba a tramonto), orizzontale sul desktop. L'asse e' quello del
grafico della notte dell'app (Meteo, Dashboard: `sun.chart_window`), la striscia ha stanotte e
le notti del Meteo dopo (`MAX_NIGHTS`, sette in tutto); la riga del sito dice il verdetto del
Meteo per la notte (parola, ore di posa, buio: `weather.summary_of`, la lettura di Stanotte),
senza previsione niente.

- **Fasce del cielo** come Meteo; **Luna**: curva sottile, fase in testa, tratteggiata dove conta
  (sopra l'orizzonte, ADR 0034); **Meteo**: striscia sottile del verdetto ora per ora, senza
  previsione «Previsione non disponibile»; nessun buio: «Nessun buio stanotte.». Nell'API:
  `forecast` (`known` · `no_forecast`) e `weather`, tratti di ore con la stessa parola (`go` ·
  `marginal` · `nogo` · `unknown`), da mezzogiorno a mezzogiorno; mai nel piano del plugin.
- **Blocchi**, uno per oggetto (di piu' se riprende, regola 2): nome, filtri coi tempi («Hα 2 h · OIII 1 h»), curva d'altezza,
  «transita 01:15». Aperto, il **conto**: «Hα 12 × 300 s = 1 h · dither 4 × 34 s · filtro 8 s ·
  autofocus 1 × 3 min → 1 h 05».
- **Mosaico Deep sky**: tutti i pannelli ogni notte, dal piu' indietro, e il primo cambia ogni
  notte (Mosaic Completion di Target Scheduler): «pannelli 3 · 4 · 1 · 2».
- **Meridian flip**: un blocco puo' passare il meridiano e paga il flip (tacca «Flip»). **Zona del
  flip** = da transito − «pausa prima del meridiano» a transito + «minuti massimi dopo il
  meridiano», coi numeri del profilo di N.I.N.A., scritti per setup in Impostazioni (Marco, 7/12/2026; doc
  N.I.N.A. Options › Imaging: il flip cade fra «Minutes after meridian» e «Max. minutes after
  meridian», la pausa ferma l'inseguimento prima): fascia grigia. **Quanto costa**: «Meridian
  flip» e' il solo flip; con una pausa si aggiunge l'attesa, una volta sola, dalla pausa ai
  «minuti dopo» (doc N.I.N.A., Automated Meridian Flip: niente frame dalla pausa al flip); senza
  pausa non si aspetta. Il conto del blocco e il conflitto «nella pausa» usano la stessa somma
  (`night_block.flip_lost_s`), anche con «Meridian flip» non scritto; cio' che una fascia corta
  non copre lo paga la fascia dopo, mai frame sotto zero.
- **Avvio** (raffreddamento solo se la camera raffredda, come in `notte.camera`, e cosi' il
  riscaldamento; apertura, unpark), **cambio** fra due oggetti (puntamento e
  centratura, autofocus), **chiusura** (park, chiusura, flat, riscaldamento) coi tempi del setup:
  i flat sono una parte della chiusura, non un blocco; blocchi «stelle» nel crepuscolo per i
  progetti che le chiedono (D4 di [`notte-col-plugin.md`](notte-col-plugin.md)).
- Un pezzo senza tempo scritto non si disegna: «Scrivi i tempi in Impostazioni: {elenco dei
  mancanti}.», nell'ordine di Impostazioni, coi flat («flat e dark-flat per filtro») se il
  setup li fa; «dither ogni» ha un valore di partenza e non manca mai. Avvio e Chiusura dicono
  lo stesso i loro passi, senza ora («Avvio · raffreddamento · apre il tetto · unpark», tavola
  v100 `passi`; l'ordine non lo legge il plugin). Un tempo scritto a zero e' un passo che il
  setup non ha (niente tetto): non si dice. Nell'API: `parts` (avvio, un cambio prima di ogni
  blocco, chiusura coi flat a fine notte se non li fa il cielo all'alba), ognuno coi passi non a
  zero (`min` null se non scritto) e `written` (qualche passo ha minuti: si disegna). I passi e il
  loro ordine sono quelli di `night_compose` (`START_STEPS`, `CHANGE_STEPS`, `CLOSE_STEPS`).
- Una proposta con righe a banda larga dice da quando la Luna le ferma nel buio: «dalle {ora}
  consigliata banda stretta» o «tutta la notte consigliata banda stretta» (tavola v100
  `metr.nota`; la parola e' del glossario: la Luna consiglia, non vieta). Nell'API
  `narrow_from`, `narrow_all_night`; la pillola della Luna ha il segno da `moon_ok` (ogni banda
  abbastanza lontana) e la distanza da `moon_deg`; le bande seguono l'ordine delle righe e la
  stretta si nomina col suo primo filtro («Luna a 52° · Hα sì · larga no», tavola v100
  `lunaPill`; `moon_bands[].filter`). Il conto del blocco aperto somma le sue parti
  (`used_s`) e dice a parte il tempo che resta vuoto (`idle_s`). «Rifai» e «Completa» agiscono se
  `can_compose` (buio e proposte). Il + dei frame per giro si ferma a `rounds_max` (20, tavola
  v100 `giri`); oltre, `bad_rounds`.
- La tendina del setup c'e' anche con un setup solo, ognuno coi blocchi del suo piano salvato di
  quella notte: «FRA400 · 4 blocchi» (tavola v100 `set`; `setups`). Un'azione rifiutata si dice
  in una riga sotto la linea del tempo (quelli di «Aggiungi» sotto la proposta chiesta); «Chiesto dal
  plugin alle» arriva nel fuso del sito, come ogni istante del piano.
- Ogni blocco porta la curva d'altezza dell'oggetto sulla griglia di 5 minuti; la Luna la sua
  curva sull'asse, «conta» sopra il pavimento della regola della Luna (ADR 0034). Ogni proposta
  dice per banda «Luna a {n}°» (la distanza minima mentre la Luna conta) e «servono {n}°».
- Non nella pagina per ora: le comete
  (passo da aprire), il tempo per filtro dell'editor (il tempo di un filtro esce dalle fasce
  della Luna e dai frame per giro, D11: un ± in minuti li contraddirebbe).

### Sistema solare: progetto, blocco, export (Marco, 19/10/2026)

- **Progetto**, dal Planner («Salva come progetto»), senza ore da raggiungere: costruito il
  29/12/2026, campi in [`sistema-solare.md`](sistema-solare.md), *Salvato in Progetti*. **Non ancora**, con
  chi esegue il video (sotto): ripresa per pannello (per filtro sui pianeti), posa in ms e frame, con
  durata e fps calcolati («2000 frame · 5 ms · circa 40 s»), «Regione» facoltativa.
- **Blocco**: «Luna · mosaico 12 pannelli · 18 min», pannelli come tacche; «Giove · R G B · 3 × 1
  min». Durata = pannelli × (ripresa + spostamento fra pannelli).
- **Puntare senza stelle**: l'app calcola distanza e angolo di ogni pannello dal centro del corpo;
  il programma li applica all'ora della ripresa, inseguendo il corpo. Sul disco niente plate
  solving: i buchi li copre la sovrapposizione. I frame si tengono fuori dalle cartelle
  dell'archivio.
- **Nessuna scaletta dei video e nessun programma che li esegue** (Marco, 29/12/2026, ADR 0029):
  questa parte non si costruisce; scala, durata e pannelli stanno nel Planner.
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
- **Variabile** («Algol»): binaria a eclisse col minimo a ora fissa («minimo 23:58», sotto), le
  altre blocchi brevi e flessibili, da VizieR (B/vsx), non dall'API VSX non ufficiale.
- **I minimi**: fonti, ordine, blocco, filtro e posa in [`ricerca.md`](ricerca.md).
- **NEO** («2026 TX»): flessibile, «posizione dal Minor Planet Center, serve la rete». NEOCP solo
  per uso personale, scaricato per l'utente, mai ripubblicato. Posa, durata e centro del blocco
  li calcola AstroLog; strisciata ammessa (px) e quota del sensore stanno nel setup, non nel
  plugin (Marco, 7/12/2026).
- **Campagna AAVSO**: Target Tool API con la chiave dell'utente; stella, filtro, cadenza («ogni 2
  min per 4 h» o «istantanea»), priorita', «ultima: 3 giorni fa», «Alert ↗».
- **Supernova**: la lista di Rochester (Bright Supernova), senza chiave; nome, magnitudine col suo giorno, galassia ospite,
  massimo. Fin dove arriva lo dice il setup, non un limite fisso (Marco, 26/12/2026).
- Senza chiave dell'AAVSO: «Serve la chiave del Target Tool.». Vuoto: «Nessun oggetto di
  ricerca stanotte. Aggiungine uno per nome.».
- Fuori: occultazioni asteroidali (tempo GPS, nessuna API pubblica), scoperta e segnalazione,
  fotometria (AstroImageJ, software AAVSO), rapporti ADES e AAVSO (né AstroLog né il plugin:
  Marco, 7/12/2026), allarmi in tempo reale. I frame di ricerca si tengono
  fuori dalle cartelle: dentro li paga il solver e finiscono in Da confermare.

### Conflitti in rosso

Solo regole decise, sul blocco e nell'elenco sotto («{n} conflitti»):
- «Si sovrappone a {oggetto}.»;
- «Sotto 30° dalle 03:10.» / «Dietro l'orizzonte dalle 03:10.» / «Sopra il bordo alto dalle 21:38.»;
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
**N.I.N.A. legge il piano** (Marco, 7/12/2026; supera il file esportato; 12/12: il plugin
ripartito). Il piano e' salvato per setup, sito e notte; lo modifica solo AstroLog; il plugin lo
chiede una volta al clic su «Genera sequenza» e da li' e' congelato. Al posto di «Esporta per
N.I.N.A.» la riga «N.I.N.A. legge questo piano col pulsante Genera sequenza del plugin. Se lo
cambi dopo, rigenera la sequenza.» (Marco 12/12). Niente «letto da N.I.N.A.»: il plugin non lo
dice; AstroLog sa solo l'ora della richiesta: «Chiesto dal plugin alle 21:12» e, se il piano
cambia dopo, «Cambiato dopo la richiesta: rigenera la sequenza.» (giallo; Marco 12/12).
**La pagina e' il passaggio prima di N.I.N.A.** (Marco 21/12/2026): aperta senza un piano salvato,
compone il piano automatico e lo salva, come la prima richiesta del plugin; un piano automatico
vuoto non si salva, cosi' si ricompone appena c'e' qualcosa da riprendere. Si ritocca in AstroLog,
poi si genera la sequenza; in N.I.N.A. si ritocca solo durante la notte.
«Annulla» torna al piano prima dell'ultimo «Completa» o «Rifai»; un cambio a mano lo chiude. Forma della risposta, frame per giro, ore da riprendere, provvisorie e «Segnarlo come
finito?»: [`notte-col-plugin.md`](notte-col-plugin.md) §2, §3, §6. Crepuscolo e Luna per filtro li
applica AstroLog (soglie di [`planner.md`](planner.md), ADR 0034): ogni filtro arriva gia' nelle sue
ore. Per la Ricerca (44.6): transiti e minimi con posa di AstroLog,
NEO e comete con la sigla dell'MPC (posizione e moto li rilegge il plugin), cadenza AAVSO con `cadence_s` e una tacca persa che
non si recupera, flip gia' giusto nel piano («Il flip nelle serie»).

### La Luna

- **Banda larga o stretta per la notte**: la regola della Luna di Meteo (`meteo.md`, ADR 0034): di
  fabbrica la convenzione ING, buona sotto 25%, incerta fino a 65%, contata dall'orizzonte;
  **modificabile in Impostazioni › Luna** e uguale in tutta l'app (Marco, 24/10/2026). Supera i
  gradini 25/50% e la Luna da -5° di ADR 0013. La pillola «banda stretta» e' gialla, non rossa:
  la Luna cambia cosa si riprende, non rovina la notte (Marco, 20/10/2026).
- **Luna per oggetto**: la lorentziana per filtro delle soglie del Planner
  ([`planner.md`](planner.md), *Le soglie dell'utente*); ogni filtro solo nelle ore in cui passa.
  Nel piano la distanza dalla Luna si legge ogni 5 minuti (le fasce del blocco); l'eta' della Luna
  e la carta della notte della Dashboard restano a mezzanotte.

### Impostazioni › Planner e setup

Le soglie stanno in Impostazioni › Planner; tutto cio' che e' **per setup** (flip, tempi, flat,
flat al cielo, temperatura, avvio e fine, limite della guida: `notte-col-plugin.md` §6) nella carta «Piano della notte» di Impostazioni ›
N.I.N.A. (Marco 21/12, passo 44.4.2.2). Un vuoto calcolato si scrive «automatico (valore)»
(accordo col plugin 14/12).

- **Soglie** del Planner ([`planner.md`](planner.md)); «Altezza massima» superata dal bordo alto
  del sito (Marco 9/12/2026; `sito.md`, *L'orizzonte*).
- **Flip, per setup**, accanto ai tempi (Marco, 7/12/2026): «Pausa prima del meridiano» ·
  «Minuti dopo il meridiano» · «Minuti massimi dopo il meridiano»: gli ultimi mandati dal plugin
  dal profilo di N.I.N.A., in sola lettura (Marco 14/12 e 21/12,
  [`notte-col-plugin.md`](notte-col-plugin.md) §5); prima della prima richiesta li scrive l'utente;
  «Flip al meridiano durante le serie di Ricerca: Si' / No».
- **Tempi della notte, per setup** (Marco, 9/12/2026: supera «per postazione»), scritti
  dall'utente; vuoti, prima il misurato (Marco 31/12, notte-col-plugin.md §8). Senza numeri: vuoti, fonte
  «nessuna convenzione: scegli tu» (nessuna fonte da' tempi standard; Target Scheduler non li
  stima); «Scrivi tempi larghi: il margine sta dentro il numero.». Raffreddamento, riscaldamento,
  puntamento, autofocus e dither lasciati vuoti prendono l'automatico dal profilo di N.I.N.A.
  quando il plugin l'ha mandato, lo scaricamento dai frame annunciati (§5); un altro tempo non scritto vale zero nel piano e la pagina lo dice («Scrivi i tempi in Impostazioni»). Avvio e fine non scritti:
  fine del crepuscolo civile la sera, suo inizio la mattina.
  - Avvio e chiusura (min): «Raffreddamento della camera» · «Unpark» · «Apertura» · «Park» ·
    «Chiusura» · «Riscaldamento della camera» (tetto o coperchio: 0 se non c'e');
  - Per oggetto (min): «Puntamento e centratura» · «Autofocus»;
  - Durante i frame: «Cambio filtro» (s) · «Dither col settle» (s) («Dithering ogni» N frame
    sta nella sezione «Piano della notte» del setup, M 18/12, e serve solo al conto: il dither lo fa il plugin con la sua
    opzione, che l'utente tiene uguale; passo 44.5) · «Scaricamento del frame» (s) ·
    «Un autofocus ogni» (ore, stima) · «Meridian flip» (min) · «Spostamento fra pannelli» (s) ·
    «Flat e dark-flat per filtro» (min). Ricerca: `prep_s` e `seq_s` col passo 44.6.
- **Flat**: nel piano solo si'/no, **per setup**, «Flat a fine notte: Si' / No» nella stessa carta
  (Marco 12/12); con Si' la chiusura conta «Flat per filtro» per ogni filtro della notte. Numero e
  modo dal profilo di N.I.N.A. (ADR-001 del plugin).
- **Flat al cielo all'alba** (passo 44.4.5, Marco 18/12): con Flat si' e senza pannello nel profilo
  di N.I.N.A. (lo dice il plugin in `nina.pannello`, AstroLog tiene l'ultimo per setup; mai detto:
  quello scritto a mano, «Pannello flat» accanto ai flat, passo 44.4.2.4; ne' l'uno ne' l'altro:
  senza pannello). Un campo nella sezione «Piano della notte» del setup, «Sole per i flat al cielo»
  (gradi, da -20 a meno di 0; vuoto: -10, i flat del mattino di GOTO, arXiv 2003.06317 par. 4.3.4).
  La notte finisce non oltre il Sole a quell'altezza («Fine anticipata»); i flat vanno da li' alla
  levata, puntati a 80° opposti al Sole (pyobs, arXiv 2203.12642 par. 5.3.2, da Chromey e
  Hasselbacher 1996), filtri della notte larghi prima e stretti dopo, quanti ne stanno a «Flat per
  filtro» minuti l'uno (almeno uno); con i flat al cielo la chiusura non li conta. Suggerimento
  all'utente per «Flat per filtro»: numero x (posa + 3 s) + fino a un minuto di ricerca.
- **Temperatura della camera, per stagione** (Marco 18/12, passo 44.4.4: «a me della temperatura
  esterna non frega niente»): quattro campi °C nella sezione «Piano della notte» del setup,
  «Inverno» · «Primavera» · «Estate» · «Autunno», vuoti di partenza (vuoto: quella del profilo di
  N.I.N.A.), da -50 a +30 °C contro i refusi (il plugin non controlla il valore; una camera TEC
  scende al massimo di circa 45 °C sotto l'aria, manuale ZWO ASI183 v1.4). Stagioni meteorologiche, mesi interi (NOAA, come ADR 0024): inverno dicembre-febbraio
  e cosi' via, decide la data della sera; a sud dell'equatore si rovesciano. Niente previsione e
  niente controllo del raffreddamento in Attrezzatura: se la camera non ci arriva, N.I.N.A.
  raffredda al massimo. Va nel piano del plugin come `notte.camera.temperatura_c`.
- **Margine per gli scarti**: uno per l'app, chiave `planner_margin_pct`, 25 % come l'Exposure
  Throttle di Target Scheduler (125 %).
  Dark dalla libreria dell'utente; l'app non gestisce i file di calibrazione.
- **Ricerca**: niente limite di magnitudine per le supernove, conta la portata del setup (44.6.7). La chiave AAVSO sta in Impostazioni ›
  Servizi, con Meteoblue ([`navigazione.md`](navigazione.md)).
- **Ruota portafiltri**: nessuna opzione, viene dal setup; con la ruota contano i cambi filtro.

### Stati

Senza sito: «Serve un sito: il piano dipende da dove sei.»; nessun progetto: «Nessun progetto
ancora.» · «Apri il Planner», con la pagina intera (tavola v100): la tendina del setup e la sua
riga restano («FRA400 ▾», «mono · ruota 7 filtri»: `setups` sono allora tutti i setup), niente
salvato, nessun tempo chiesto, `has_projects` e `can_compose` falsi: cielo, Luna, asse, fasce,
verdetto; senza alcun setup la notte si compone senza setup (chiave vuota), `setup_id` null e
`setups` vuoto; un `setup_id` che non ha progetti apre il primo che ne ha (la pagina non riceve
mai `setup_mancante`, il plugin si'); senza proposte, il motivo del piano per il plugin
(`idle`, Issue #178): «Nessun buio stanotte.», «Nessun progetto alto piu' di {n} gradi stanotte.»,
«Nessun progetto fuori dagli ostacoli del sito stanotte.» (alto, ma dietro un bordo),
«Nessun progetto ha ore da riprendere.», «Stanotte nessun progetto raggiunge la durata minima sopra
l'altezza.»; nessun pianeta alto: «Nessun pianeta alto piu' di {n} gradi stanotte.»; piano vuoto:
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
