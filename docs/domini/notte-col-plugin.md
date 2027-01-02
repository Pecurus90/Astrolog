# La notte col plugin N.I.N.A. -- contratto

Un documento solo, dal piano all'esecuzione. **Riscritto il 12/12/2026**: il plugin e' ripartito da
zero per decisione di Marco (repository `Astrolog-NINA-plugin`, sua ADR-001 «Il plugin», fasi nel suo PIANO; il vecchio plugin all'etichetta `v2-prima-di-ripartire`). La versione del 9/12
(conferma nel plugin, sorvegliante, pausa meteo, tempi dei passi misurati, battito) sta nella storia
di git (`da4517cc`) ed e' superata dove questo testo tace. Vince su ogni altra casa per **chi fa
cosa** nella notte; la pagina del Piano della notte resta in [`piano-della-notte.md`](piano-della-notte.md),
il Planner in [`planner.md`](planner.md). Come il plugin costruisce la sequenza lo dice solo la sua ADR-001.

**Fonti**: [M] Marco con la data · [T] tavola · [ADR] · [NINA] N.I.N.A. 3.2 · [TS] Target
Scheduler 5.x · [Ded] deduzione. **Chi**: AL = AstroLog · PL = plugin · NI = N.I.N.A. · UT = utente.

## 1. Chi fa cosa

| regola | fonte | chi |
|---|---|---|
| AstroLog e' l'hub: progetti, ore, meteo, setup, siti, archivio, **tutti i calcoli** della notte | [M 9/12] | AL |
| **Il piano lo compone e lo modifica solo AstroLog**; il plugin non lo scrive mai: niente versioni, niente 409, niente conferma | [M 12/12] | AL |
| Il plugin fa una cosa: al clic su «Genera sequenza» (N.I.N.A., scheda Plugin › Astrolog) chiede il piano **una volta** e costruisce una sequenza nativa di N.I.N.A., che l'utente vede, ritocca e avvia | ADR-001 plugin [M 12/12] | PL, UT |
| **Il piano si congela** alla generazione: oggetti, ore e filtri restano quelli. Un cambio fatto dopo in AstroLog arriva a N.I.N.A. solo se l'utente rigenera | ADR-001 «Il piano si congela» [M 12/12] | PL |
| Ore assolute per blocco: un puntamento lungo non sposta il blocco dopo; un blocco senza tempo si salta da solo | ADR-001 | PL |
| Il meteo non cambia il piano: col tetto decide il sensore di sicurezza; un tetto senza sensore il plugin non lo accetta (sua decisione 0013); senza tetto i frame brutti si cancellano | [M 12/12] | PL, UT |
| Gain e offset: quelli predefiniti della camera nel profilo di N.I.N.A. (−1), non di AstroLog | [M 12/12] | NI |
| Dither, autofocus, ricentro: opzioni del plugin coi valori consigliati, non del piano | ADR-001 [M 12/12] | PL |
| Dispositivi, centratura, flip, flat: dal profilo di N.I.N.A.; temperatura e minuti della camera dal piano, un null e' quello del profilo (par. 6) | ADR-001, M 13/12 | NI |
| L'app non comanda l'hardware | ADR 0013 | NI |
| Target Scheduler escluso: resta il metro di paragone | [M 9/12] | -- |
| **Tutto cio' che entra nel piano in un posto solo**: la carta «Piano della notte» in Impostazioni › N.I.N.A., per setup (Marco 21/12, supera «Impostazioni del setup»), tiene avvio e fine, tempi della notte, flip, flat, Sole dei flat al cielo e temperatura della camera, anche quelli che esegue solo il plugin; i tre numeri del flip si leggono dal profilo dopo la prima richiesta (prima si scrivono); un vuoto calcolato si scrive «automatico (valore)». Il dithering resta un'opzione del plugin (ADR-001 del plugin), «Dithering ogni» di AstroLog serve solo al conto | [M 18/12, 21/12] | AL |

## 2. Progetti e ore (solo Deep sky)

Nella Ricerca un oggetto nasce e finisce nella sua notte: niente obiettivo, ore, finito [M 9/12].

| regola | fonte | chi |
|---|---|---|
| Progetto: obiettivo in ore **per filtro**, filtri, setup, posa, binning per riga; «stelle si'/no»; dalla prima scansione o creato nel Planner | [M 9/12], ADR 0052, [`planner.md`](planner.md) | AL, UT |
| **Provvisorie** = frame annunciati dal plugin a ogni light salvata (§8), tenuti in `announced_frames`; le ore per progetto, pannello, filtro e notte in `project_announced`, riscritte a ogni annuncio e con le ore fatte (`spine/announced_hours.py`). Contano solo i frame di un piano (`progetto_id`) e di un progetto aperto. Il filtro e' la riga del progetto che il piano chiama con quel nome della ruota; senza nome, l'unica riga | [M 9/12]; Acquired di [TS] | AL |
| **Confermate** = solo dalla scansione: frame rimasti nei conti | [M 9/12]; Accepted di [TS] | AL |
| Due cifre separate, mai sommate a schermo | [M 9/12] | AL |
| **Margine per gli scarti**: Impostazione in percentuale, una per l'app, su ogni filtro; partenza **25 %** | [M 9/12]; Exposure Throttle 125 % di [TS] | AL, UT |
| **Ore da riprendere** = (obiettivo − confermate) × (1 + margine) − provvisorie delle notti non ancora scansionate, mai sotto zero. Le provvisorie di una notte spariscono quando la scansione la legge: un frame non conta due volte; uno letto che aspetta una risposta in Da confermare resta provvisorio finche' le sue ore non sono di qualcuno. Lo stesso conto nel piano e in Crea (`project_read.to_shoot_s`). Il margine copre proprio le provvisorie, ancora a rischio di scarto | [M 9/12]; throttle di [TS] (Desired × 1,25 − Acquired) | AL |
| Provvisorie mai trovate dalla scansione della loro notte scadono con lei: «non trovate», non contano e si riprendono; se il file torna, la scansione dopo le conferma. L'avviso sparisce da solo quando la scansione legge una notte successiva del progetto (Marco 23/12). La scansione e' «della loro notte» quando la cartella dove stanno i frame di quel setup, di quella notte o di una dopo, e' stata letta fino in fondo da una scansione dell'utente, senza file rimandati perche' appena scritti, dopo l'ultima posa annunciata della notte: una notte ancora da copiare aspetta | [Ded] | AL |
| Righe «stelle» fuori dalle ore del progetto: non hanno obiettivo; un frame annunciato da un blocco `stelle` resta del progetto ma fuori dalle provvisorie e, letto, dalle ore, dalle notti (ultima compresa) e dalle mediane del progetto | [M 9/12, D4] | AL |
| Ore da riprendere a zero: il progetto esce dalle proposte; se la scansione toglie ore torna. «Obiettivo raggiunto. Segnarlo come finito?» solo a ore **confermate**: con le provvisorie «bastano le provvisorie» (Marco 23/12, supera «a ore da riprendere zero») | [M 9/12, 23/12]; [TS] smette al throttle | AL |
| Il finito lo segna **solo l'utente**; alzare l'obiettivo lo riapre | [M 9/12] | UT |
| Abbinamento posa annunciata <-> file, come `_shot` di `pipeline/fingerprint.py`: `DATE-OBS` al millisecondo, `NAXIS1`×`NAXIS2` (se il plugin li dice), `EXPTIME`; senza frazioni nell'header decide il nome del file. La camera non serve: il plugin non la manda, e due camere non aprono la stessa posa nello stesso millisecondo con la stessa misura | [M 9/12] | AL |
| Nessun voto automatico dei frame (il grader di [TS]: «inherently problematic») | [TS] | -- |

## 3. La notte Deep sky: composizione

AstroLog propone e l'utente cambia nella pagina del Piano della notte; il plugin legge [M 12/12].
Regole del piano automatico, conflitti e Luna in [`piano-della-notte.md`](piano-della-notte.md).

| regola | fonte | chi |
|---|---|---|
| Proposte: si chiude stanotte -> ore di posa -> ore da riprendere | [M 19/10]; Percent Complete di [TS] | AL |
| **Ordine**: all'avvio solo gli oggetti gia' fuori dall'orizzonte, fra questi **chi scende prima**; chi resta su cede a chi si libera dopo e scende prima ([`piano-della-notte.md`](piano-della-notte.md) regola 2); ogni blocco vicino al suo transito | [M 9/12, D5 rivista; M 23/12]; Setting Soonest di [TS] | AL |
| Un blocco per oggetto (per **pannello**), due o piu' quando chi ha ceduto riprende: stesso progetto, `id` diversi; mai sotto `min_block_s` («Tempo minimo di ripresa», 60 min) | [M 8/12, 23/12]; Minimum time di [TS] | AL |
| Mosaico: prima il pannello meno avanti; in una notte corta **i pannelli che ci stanno interi**, dal meno avanti; un pannello con piu' ore del suo tratto piu' lungo della notte si riprende su piu' notti, dal tempo minimo, come un campo solo | [M 9/12, D9; M 22/12, Issue #177]; Mosaic Completion di [TS] | AL |
| Filtri **per fasce** della Luna e del crepuscolo, gia' dentro le ore del blocco: il plugin non aggiunge regole | [M 7/12]; ADR 0034 | AL |
| **Frame per giro** di ogni riga: dalle ore da riprendere dei filtri della fascia, ridotte ai minimi interi (a progetto nuovo il rapporto degli obiettivi: L 30 h, R G B 10 h danno L 3 · R 1 · G 1 · B 1; un filtro indietro ne prende di piu'); l'utente le ritocca per quella notte. Il plugin ripete i giri fino alla fine del blocco | [M 12/12]; il filtro piu' indietro di [TS] | AL, UT |
| **Orizzonte**: gli orari del blocco stanno dentro la finestra del sito, bordo basso e bordo alto col margine ([`sito.md`](sito.md), *L'orizzonte*). Un ostacolo a meta' notte chiude il blocco; un secondo blocco se la finestra dopo e' >= `min_block_s` | [M 9/12, 11/12, D8] | AL |
| Zona del flip = conflitto nel piano; il flip lo fa il trigger di N.I.N.A. coi numeri del profilo | [M 7/12]; [NINA] Options › Imaging | AL, NI |
| Piano **statico a blocchi**, la fine del blocco e' un limite rigido | [M 19/10]; hard stop di [TS] | AL, PL |
| **Stelle**: blocchi `tipo: stelle` nel crepuscolo per i progetti con «stelle si'», con righe proprie (frame brevi R, G, B), fuori da `min_block_s`. Il plugin li esegue come un blocco `oggetto`, contenitore «{nome} · stelle» (sua F6) | [M 9/12, D4; 13/12] | AL, PL |
| Flat: nessun blocco; nel piano «flat si'/no» e, senza pannello, `flat_cielo` (par. 6); li fa il plugin a fine notte col numero del profilo | ADR-001, M 18/12 | AL, PL |
| Le ore «non adatte» del meteo si evitano nella composizione finche' c'e' altro posto, non sono un conflitto; dopo la generazione il meteo non tocca il piano; regola in [`piano-della-notte.md`](piano-della-notte.md) regola 6; il piano del plugin non porta il meteo | [M 19/10, 12/12] | AL |
| Nessun oggetto fuori in tutta la notte: niente piano, «Nessun progetto alto piu' di {n} gradi stanotte.» e da che notte il primo torna su | [M 9/12] | AL |
| Notte senza buio (evento mancante): nessun piano | [Ded] | AL |

Ci si scosta da [TS] (dispatch a ogni frame) perche' l'utente vede e cambia la notte prima che
parta [M 9/12]; lo sfasamento lo copre la fine rigida del blocco.

## 4. La notte di Ricerca

Accordo col plugin del 14/12 (sua ADR-002 e PIANO.md §R1; Marco 14/12: «vi parlate voi»). Le
regole di composizione (tipi, fonti, finestre, conflitti, «transito vince sulla campagna» [M 9/12,
D9]) restano in [`piano-della-notte.md`](piano-della-notte.md) *Ricerca*, passo 44.6.

| regola | fonte | chi |
|---|---|---|
| Una notte e' Deep sky **o** Ricerca, mai insieme; **sceglie l'utente in N.I.N.A.** col pulsante «Genera sequenza Deep Sky» o «Genera sequenza Ricerca» | [M 19/10; 14/12] | UT, PL |
| AstroLog tiene **pronti tutti e due i piani** per setup, sito e notte e manda quello chiesto; mai un 422 per il tipo di notte | [M 14/12] | AL |
| Tipi di blocco: `transito`, `minimo`, `variabile`, `campagna`, `supernova`, `neo`, `cometa`; il plugin li accende uno per uno, AstroLog manda solo quelli chiesti: il primo piano della notte mette prima loro e poi gli altri attorno; un piano già salvato non si rifà, e se non ha blocchi dei tipi chiesti che si potrebbero mettere lo dice un avviso (via d'uscita: «Rifai il piano» in Ricerca con quei soli tipi) | ADR-002 plugin | PL, AL |
| **Comete in tutte e due**, sceglie l'utente: nel Deep sky la foto a posa lunga, blocco `oggetto` (piano-della-notte); nella Ricerca `cometa` e' l'astrometria per l'MPC, ripresa come un NEO (sorgente MPC, NEOCP Helper); l'MPC tiene comete e NEO separati. Sempre inseguimento siderale: seguire il nucleo vorrebbe un'altra ADR del plugin | [M 14/12] | AL, UT |
| Nella Ricerca un oggetto non ha progetto (§2): `progetto_id` null | [M 9/12] | AL |
| `guida`: per tipo; `minimo` sì (AAVSO, *Guide to CCD/CMOS Photometry* 2022, 3.1: utile nelle serie); `variabile` sì in una serie o con posa oltre 60 s, no in una visita di pochi frame corti. Nessun campo per numero di frame o cadenza (accordo 25/12) | [Ded] | AL |
| `flip: false` = il blocco non attraversa la zona del flip (pausa prima del meridiano -> massimo dopo), quindi finisce prima di `flip_minuti_max` dopo il meridiano; `flip: true` = la zona sta fuori dal tratto che conta (transito: prima del primo contatto o dopo il quarto), il flip di N.I.N.A. puo' cadere ovunque nel blocco | piano-della-notte *Ricerca* [M 7/12]; ADR-002 | AL |
| Autofocus solo all'inizio del blocco, mai nella serie: lo fa sempre il plugin, quindi niente campo `fuoco.inizio_oggetto` (supera il punto 1 del 44.5.2) | ADR-002 | PL |
| **Oggi si compongono `minimo`, `transito`, `variabile`, `campagna`, `supernova`, `neo` e `cometa`** (passi 44.6.2-44.6.8; `campagna` e `supernova` hanno la forma di `variabile` con una riga per filtro, e una `campagna` da seguire una riga sola fino a `fine`, con la guida (accordo 26/12); `supernova` il plugin la esegue gia', `campagna` con la stessa sequenza, accordo 25/12; regole in [`ricerca.md`](ricerca.md)); sono tutti i tipi di sopra. Senza elenco «Manca l'elenco delle binarie a eclisse: scaricalo in AstroLog, Ricerca.», e una frase simile per gli altri tipi. I frame `minimo` annunciati (`oggetto` = `nome` del blocco) dicono quando la serie copre l'evento: la stella è «già fatta» ed esce dal piano automatico; un `neo` o una `cometa` ripresi per la durata del blocco in due notti vanno in fondo all'elenco, una `variabile` esce finché non torna la sua cadenza (ricerca.md) | [M 24/12] | AL |
| Un minimo non attraversa la zona del flip nemmeno col cambio che lo precede (sta in `preparazione`), se il setup non dice Sì a «Flip al meridiano durante le serie di Ricerca» (`research_flip`, vuoto = No) | piano-della-notte *Il flip nelle serie* [M 7/12] | AL |
| Il piano di Ricerca si fa per ogni setup, anche senza progetti aperti; la tendina del plugin resta quella del §5 | [Ded] | AL |
| **Non mandati, col motivo** (44.5.2, 31/12): cadenza, perche' l'AAVSO la da' in giorni (M 26/12); `mag_v`, facoltativo; dark dei frame a posa misurata: li fa il plugin, o ne da' l'elenco (ADR-006 del plugin, M 1/1). Non controllati: la saturazione delle stelle di confronto e il loro posto nel campo, che si guardano nell'inquadratura | [Ded]; ADR-002 | AL, PL |
| Un oggetto che lascia il NEOCP dopo l'ultimo giro (ogni 6 ore, `research/moving.py`) resta nel piano con `sorgente` `neocp`: NEOCP Helper non lo trova e il plugin salta il blocco | [Ded] | AL, PL |
| `inizio_utc` null in `stanotte/pose` quando N.I.N.A. non lo da' (il frame resta provvisorio); `meta_posa_utc` solo in `stanotte/pose`; `disco_libero_gb` anche di una cartella di rete, null all'avvio e senza risposta | accordo 1/1/2027 | AL, PL |

## 5. Setup, sito, tempi, avvio e fine

| regola | fonte | chi |
|---|---|---|
| **Due piani per setup, sito e notte**, Deep sky e Ricerca (mezzogiorno-mezzogiorno nel fuso del sito); la postazione non c'e' piu' | [M 9/12, D7; 14/12] | AL |
| Senza `night_id` la notte e' quella in corso; **dall'alba** (il Sole sorge al sito) e' la sera che viene, comunque chiuda il setup | [M 2/1/2027] | AL |
| Il setup lo sceglie l'utente **nel plugin**, una tendina per profilo di N.I.N.A.; la tendina legge `GET /api/v1/stanotte/setup` (`id`, `nome`, `sotto` «mono · ruota 7 filtri», «mono · ruota» coi posti non noti [M 21/12], «mono» se nessuno dice della ruota, `colore`, `ruota` (scelta in Attrezzatura o vista nei FITS, Issue #165), `ruota_posti` (null: senza ruota o posti non noti), `filtri` [{`posizione`, `nome`, `filtro` (null: vuoto o ignoto), `da_confermare`, `tinte` [{`scuro`, `chiaro`}]}], la ruota come il profilo l'ha detta l'ultima volta, in sola lettura (22/12); `tinte` = i colori del filtro nell'app in `#rrggbb`, su fondo scuro e chiaro, dalla sua banda (`vocab/filter_tints.py`): una = piena, piu' d'una = strisce oblique in quell'ordine, vuota = grigio [M 31/12]): i setup con un progetto aperto | [M 12/12, D13] | PL, AL |
| La richiesta porta `setup_id` (intero >= 1; 0 nel plugin = nessuno), `sito_id`, `night_id` («AAAA-MM-GG») facoltativi, `notte` (`"deepsky"` | `"ricerca"`, assente = deepsky; `"prova"` e' la prova dei tempi, §8; un altro valore e' 422, Issue #162), `tipi` (solo Ricerca, valori di §4: assente = tutti; vuota = piano senza blocchi con avviso; valore sconosciuto o doppione ignorato con l'avviso «Tipo di Ricerca sconosciuto: {tipo}.», mai 422) e `nina` {`lat`, `lon`, `filtri`, piu' i valori del profilo della riga sotto}; `modo` resta `"auto"`. Senza `setup_id`: l'unico setup con progetti aperti; se sono piu' d'uno, o l'id non e' fra loro, 422 `setup_mancante` con la stessa lista della tendina | accordo col plugin 12/12 | AL, PL |
| Sito: `sito_id`; se no il sito di AstroLog entro 1 km da `nina.lat/lon` (`site_of.site_at`); se no la casa, con un avviso. `lat` = `lon` = 0 vale «non scritto». Un sito senza fuso: 422 `sito_senza_fuso`; una notte passata: 422 `notte_passata` | [Ded] | AL |
| **Valori letti dal profilo di N.I.N.A.**, in `nina` a ogni richiesta, Deep sky compresa, null se mancano: `flip_pausa_prima_min`, `flip_minuti_dopo`, `flip_minuti_max` (minuti, decimali; supera «scritti dall'utente» del 12/12: il profilo e' cio' che esegue il flip), `af_passi_iniziali`, `af_posa_s`, `risoluzione_posa_s`, `guida_assestamento_s`, `pannello` (si'/no: pannello flat nel profilo; decide `flat_cielo`, M 18/12, passo 44.4.5), `camera_temperatura_c`, `camera_raffreddamento_min`, `camera_riscaldamento_min` (21/12), e per la posa della Ricerca (accordo 1/1/2027, passo 46.13.6) `focale_mm`, `rapporto_focale`, `pixel_um`, `camera_bit` (del file), `camera_gain`, `camera_offset` (non letto), `camera_e_adu` (elettroni per ADU del file salvato, null se non e' del guadagno di adesso): valgono dove la scheda in Attrezzatura tace, zero e negativi valgono null. AstroLog tiene gli ultimi per setup (`rig_profile`; il flip in `rig_night`, sopra quello scritto): una chiave assente lascia l'ultimo, un null lo toglie (`pannello` null lo lascia; il flip vale solo intero, tutti e tre i numeri), un tempo negativo vale null, mai un 422; una camera che non si sa se raffredda non ha automatici di raffreddamento e temperatura. **Flip**: in sola lettura appena il plugin lo manda; prima lo scrive l'utente. **Automatici** (vuoto = «automatico (valore)», un numero scritto vince): autofocus (2 × passi + 1) frame, puntamento e centratura 2 frame di risoluzione (uno per vedere, uno per controllare la correzione; [Ded]: la doc di N.I.N.A. non dice quanti), dither = assestamento, raffreddamento e riscaldamento = camera del profilo. Contano i soli frame e attese, non i movimenti: sono il minimo. Temperatura: l'automatico si vede nella carta, nel piano resta null. **Scaricamento del frame** (44.5.5, `spine/download_times.py`): dalle pause fra due frame annunciati di fila (inizio meno fine del frame prima) con stessa notte, progetto, blocco, oggetto, coordinate, filtro e binning, sulle ultime 10 notti del setup; con «Dithering ogni N» le (N - 1) / N pause piu' corte sono senza dither: vale la loro mediana, almeno 10 pause (ADR 0032), il binning piu' lento. Con N = 1 ogni pausa ha un dither: niente automatico [Ded]. Si riscrive a ogni frame e quando cambia N; limite noto: dopo un cambio di N le notti prima si leggono col nuovo, fino a che escono dalle 10. Il tempo misurato vince sull'automatico (§8, *I tempi dei passi*) | [M 14/12] | PL, AL |
| `nina.filtri`: i posti della ruota del profilo, oggetti {`posizione` da 0, `nome`, `offset_fuoco` (non letto)} (plugin 73c5e6a; le stringhe di prima sono 422); `[]` = senza ruota; assente o null = vale l'ultima ruota detta. AstroLog li tiene sul setup e li abbina ai suoi filtri: regole in [`attrezzatura.md`](attrezzatura.md), *I filtri del setup*. Posti da confermare: il piano parte con la proposta e l'avviso «Ruota: conferma in Attrezzatura i posti 5 (Hx), 8 (XYZ).», numero da 1 e nome, perche' N.I.N.A. conta da 0 | accordo 21/12, M 22/12 | PL, AL |
| Un filtro del piano che non e' nella ruota: un avviso, il piano parte lo stesso | [Ded] | AL |
| La prima richiesta della notte compone il piano e lo salva (vuoto e mai toccato dopo la richiesta: la richiesta dopo lo ricompone; svuotato a mano resta vuoto); ogni richiesta segna l'ora («Chiesto dal plugin alle»); un cambio dopo dice «Cambiato dopo la richiesta: rigenera la sequenza.» | [M 12/12, D15] | AL |
| **Avvio** = evento (tramonto, civile, nautico, astronomico) + scarto; **fine** = evento (alba astronomica, nautica, civile, levata) + scarto; per setup | [M 9/12] | AL, UT |
| Evento mancante (estate): si scende all'evento che esiste (astronomico -> nautico -> civile -> tramonto o levata), detto; mai una notte senza fine | [Ded] | AL |
| Nessun oggetto fuori all'avvio: l'avvio slitta a (primo oggetto che sale − avvio) | [M 9/12, D5] | AL |
| Ultimo blocco: finisce 2 min prima di `notte.fine`, per salvare l'ultima immagine | [Ded] | AL |
| Ore sempre ISO col fuso (`Z` o `±hh:mm`): senza fuso il plugin rifiuta il piano | PlanReader del plugin | AL |
| Tempi della notte (avvio, cambio, chiusura, flip, flat): per setup, scritti dall'utente **in secondi** (M 25/12), al plugin i minuti della camera arrotondati in su; vuoto vale il tempo misurato dal plugin (§8, *I tempi dei passi*), se no quello del profilo; senza l'uno ne' l'altro «nessuna convenzione: scegli tu» | [M 9/12; 31/12] | UT, PL |

**La strada** (ADR 0055): ogni computer con N.I.N.A. ha la sua chiave (Impostazioni › N.I.N.A.,
«Computer col plugin»), mandata in `X-AstroLog-Token` su ogni chiamata; apre solo le rotte del
plugin, **da qualunque rete** (M 27/12): nessun rifiuto per l'indirizzo o per http. 401 `token_required`, in JSON: chiave mancante, sbagliata o spenta (sul NAS senza password, da casa, si puo' non mandarla; **con la password la chiave serve**, ADR 0058, e *Accesso* lo dice);
403 `plugin_only` (chiave buona, rotta non del plugin o non ancora fatta: mai un 401, che fermerebbe tutta la coda del plugin); da un indirizzo di Internet le rotte non del plugin sono 403 `outside_home`, con una password impostata 401 `login_required` (mai a una chiave buona). Ogni chiamata data il computer; il piano ne scrive setup e sito.

## 6. Il piano che va al plugin

Una rotta sola, `POST /api/v1/stanotte/piano`, corpo `{"modo": "auto"}` piu' i facoltativi del
§5. Risposta, tutto in una volta (campi letti da `PlanReader.cs:17-49` del plugin):

| campo | cosa |
|---|---|
| `notte.avvio.ora_utc`, `notte.fine.ora_utc` | §5; accanto `evento` e `scarto_min` per chi guarda |
| `notte.tipo` | `"deepsky"` o `"ricerca"`, sempre quello della richiesta; assente = deepsky. Tipo diverso dalla richiesta: il plugin non crea la sequenza |
| `notte.night_id`, `blocchi[].progetto_id` | la notte («AAAA-MM-GG» della sera) e il progetto, sempre presenti, anche nei blocchi `stelle`; il plugin li rimanda in `/pose` e `/stato` (accordo 13/12) |
| `blocchi[]`: `tipo`, `nome`, `ra_deg`, `dec_deg`, `inizio`, `fine` | Deep sky: `tipo` `oggetto` o `stelle`; Ricerca: i tipi di §4, `nome` esatto (NEO e comete: la sigla che l'MPC accetta); `inizio` comprende il cambio (puntamento, centratura, fuoco) |
| `blocchi[].sfocare` | con i tre campi sotto: sì se la stella satura a fuoco prima di 30 s, mai con `flip: true`; di quanto lo decide il plugin (accordo 1/1). `posa_s` non satura nemmeno a fuoco, da 2 s in su; una stella che non regge 2 s resta fuori. Dopo la serie il plugin rimette il fuoco entro 2 minuti dalla `fine`, e il blocco dopo può partire in ritardo di tanto; se lo spostamento non riesce salta il resto del blocco (`istruzione_fallita`) (accordo 2/1/2027) |
| `blocchi[].preparazione`, `blocchi[].posa_max_s`, `blocchi[].picco_pct` | le serie in un solo filtro, sempre presenti: `transito`, `minimo`, `variabile` di un ciclo intero, `campagna` da seguire (accordi 25/12 e 1/1); nelle visite e nei giri di piu' filtri nessuno di questi. `preparazione`: istante da cui il plugin punta, mette a fuoco e misura la posa, il cambio più quattro volte `posa_max_s` prima di `inizio`, mai prima della fine del blocco precedente o del setup pronto né, con `flip: false`, della fine della zona del flip che cade prima del blocco; qui `inizio` è il primo frame, senza il cambio. `posa_max_s` (transiti e minimi: un cinquantesimo della serie, al massimo 5 minuti; le altre: la posa oltre cui i frame voluti non ci stanno) in secondi interi, sopra `posa_s`. `picco_pct` 20-80, sempre 45 (Marco). Se la misura non finisce entro `inizio` vale `posa_s`. `ricentro_arcmin` (1-10) solo se la serie passa le 2 ore e il campo del setup e' noto (46.13.8). Nella preparazione un tempo non scritto vale 180 s (puntamento), 300 (fuoco), 5 (scaricamento), e ogni prova 15 s di risoluzione. Non mandato: `mag_v` |
| `blocchi[].sorgente`, `blocchi[].strisciata_max_px` | solo `neo` e `cometa`, sempre presenti (accordo R4, 24/12): `"neocp"` o `"mpc"`, la pagina dell'MPC dove il plugin rilegge posizione e moto; pixel interi >= 1 che l'oggetto può strisciare su un frame. `guida` true, `flip` false; `ra_deg` e `dec_deg` sono il posto a metà blocco e il plugin li ignora; `posa_s` è già sotto la strisciata. Dal 46.13.8 la strisciata è nei pixel del binning della riga; un oggetto che sta nel campo meno di 30 minuti arriva in due o tre blocchi di fila con lo stesso `nome`, ognuno col suo cambio dentro `inizio` |
| `blocchi[].dither` | solo `neo`, `true` con almeno 11 frame da sommare (46.13.8): un dither a ogni giro, e `pose_per_giro` è 5, o 10 con `posa_s` sotto i 30 s; se no il campo manca |
| `blocchi[].nome` con « template» in coda | `supernova` sparita da un anno: la sua galassia da sola, righe e forma di ogni altra `supernova` (46.13.8). `posa_s` cambia da una riga all'altra, qui e in `campagna` |
| `blocchi[].guida`, `blocchi[].flip` | solo Ricerca, booleani sempre presenti (§4); `limite_guida` nella Ricerca il plugin lo ignora |
| `blocchi[].fasce[]`: `inizio`, `fine`, `righe[]` | sempre almeno una, contigue, in ordine dall'inizio alla fine del blocco; dove cambiano i filtri ammessi (Luna, crepuscolo). **Mai una fascia senza righe**: un tratto dove nessun filtro passa prende le righe della fascia prima (o dopo, all'inizio) e la pagina lo segna in rosso |
| `blocchi[].fasce[].righe[]`: `filtro`, `posa_s`, `binning`, `pose_per_giro` | `filtro` manca solo per un setup senza ruota, dove le righe di una fascia con stessa posa e binning sono una sola, `pose_per_giro` sommate (Marco 13/12); e' il nome del posto che tiene quel filtro (`rig_filters`; prima della prima richiesta, il nome del progetto), carattere per carattere, anche in `flat_cielo.serie[]`; piu' posizioni uguali: la prima; con la camera a colori l'OSC va sulla posizione col suo nome, se no sulla prima che lascia passare tutto il visibile (luminanza, taglio UV/IR, vuota: «L», «UV/IR Cut», «Open»), mai su R, G o B; nessuna: il nome del progetto con l'avviso, e il plugin rifiuta la sequenza [accordo 21/12, Issue #166]; `binning` intero sempre (mancante = 1); `pose_per_giro` intero >= 1, obbligatorio |
| `notte.camera` | sempre presente [M 13/12]: null = camera che non raffredda, o di cui non si sa (niente Cool ne' Warm; nel dubbio l'avviso della camera, M 22/12, Issue #168). Lo dice la scheda in Attrezzatura, se no i file: SET-TEMP = raffredda; ISO, o matrice a colori senza temperatura del sensore, = no; oggetto `temperatura_c` (decimali), `raffreddamento_min`, `riscaldamento_min` (interi >= 0, da `cool_min` e `warm_min` del setup arrotondati in su): un null e' quello del profilo di N.I.N.A.; assente = piano non leggibile. `temperatura_c` quella del setup per la stagione meteorologica della sera (piano-della-notte.md, «Impostazioni › Planner e setup», M 18/12) |
| `notte.limite_guida` | sempre presente (passo 44.5.2.2): null = nessun limite, o `rms_arcsec` (0,5-3, RMS totale) e `punti_minimi` (30). Regola sotto, *Il limite della guida*; nella Ricerca il plugin lo ignora |
| `flat` | si'/no del setup («Flat a fine notte») |
| `flat_cielo` | flat al cielo all'alba (F8 del plugin, Marco 13/12; passo 44.4.5); null = niente: flat no, pannello nel profilo (`nina.pannello`, l'ultimo detto per setup; mai detto = senza), setup senza ruota e `nina.filtri` non vuota (il plugin salta i flat: nessun taglio della fine, avviso della ruota; M 21/12, Issue #163), nessun blocco, o Sole che stanotte non passa per `sole_deg` (avviso «Niente flat al cielo: Sole mai sotto/mai sopra x°» o «Sole a x° prima dell'avvio»), o quel punto di cielo dietro gli ostacoli del sito (avviso). Il plugin lo usa solo con `flat` si' e profilo senza pannello. `sole_deg` (-20 <= x < 0) per setup, vuoto -10 [GOTO, arXiv 2003.06317 par. 4.3.4; M 18/12, supera il -7 non verificabile]; N.I.N.A. lo confronta con l'altezza geometrica del centro del Sole, come AstroLog (WaitForSunAltitude.cs); `altezza_deg` 80 e `azimut_deg` (da nord per est) opposto al Sole quando sale a `sole_deg` [pyobs, arXiv 2203.12642 par. 5.3.2, da Chromey e Hasselbacher 1996]; `serie[]` {`filtro`, `binning`} coi filtri della notte una volta per binning, larghi prima e stretti dopo (ordine dei filtri dell'app), quanti ne stanno fino alla levata a «Flat per filtro» minuti l'uno, almeno uno; senza ruota una voce per binning senza `filtro`; numero di frame e tempi di posa dal profilo. Con `flat_cielo`, `notte.fine` non oltre il Sole a `sole_deg` (avviso «Fine anticipata: flat al cielo, Sole a x°.»). Errori del plugin: «flat_cielo: manca sole_deg» (e gli altri campi), fuori intervallo, «serie è vuota», filtro fuori ruota |
| `avvisi[]` | frasi italiane pronte: piano Deep sky senza blocchi, una frase col motivo principale (M 22/12, Issue #175): nessun buio, «Nessun progetto alto più di {n} gradi stanotte.», «Niente piano: stanotte la Luna è troppo vicina ai progetti per i loro filtri.», «Niente piano: stanotte nessun progetto raggiunge la durata minima sopra l'altezza.», «Niente piano: tolti avvio e puntamento, stanotte non resta abbastanza tempo per nessun progetto.» (M 23/12, Issue #178), «Niente piano: nessun progetto ha ore da riprendere.», svuotato a mano «Il piano di stanotte è vuoto: in AstroLog premi Rifai il piano, poi rigenera la sequenza.»; niente frase in più se lo dicono già i blocchi tolti o i progetti fuori dal piano; evento disceso, tempi del setup mancanti, blocchi tolti (progetto finito), filtro non nella ruota (solo con la ruota), mosaico su un setup senza il suo campo, pianificato come campo unico (dice cosa manca; M 22/12, Issue #167), progetti fuori dal piano o con una riga senza filtro, uno per progetto («M 42 è fuori dal piano: mancano le ore dell'obiettivo.», «M 42 è fuori dal piano: manca l'inquadratura.», «M 42: una riga senza filtro su un setup con ruota, N.I.N.A. userà il filtro montato.»; M 21/12, Issue #169), camera di cui non si sa se raffredda («Non so se ASI2600MM raffredda: il piano non la raffredda. Scrivilo in Attrezzatura.»), setup «Senza ruota», o a colori di cui nessuno dice della ruota, con N.I.N.A. che ne ha una («Il setup scelto in AstroLog non ha ruota portafiltri, N.I.N.A. sì: scegli il setup giusto e rigenera.»; la sequenza si genera lo stesso), sito di casa (anche senza coordinate o a 0, 0), stelle senza posto nel crepuscolo (D4) |

**Il limite della guida** (Marco 14/12 e 31/12; `spine/guide_limit.py`; ricerca del
plugin «perdita accettata» del 14/12). Per setup, nella carta «Piano della notte»:

- **La domanda**: di quanto la guida puo' allargare le stelle rispetto allo stesso frame con la guida
  perfetta. Partenza 30 %, da 5 a 100, ogni setup la cambia [M 31/12, supera il 10 % sulla posa tipica].
- **Il frame a guida perfetta** F0: da ogni frame con stelle misurate e guida annunciata (posa da 60 s,
  non copia ne' scartato) F0² = FWHM² − (1,665 × RMS)²; mediana della notte (da 5 frame), poi delle
  ultime 10 notti (da 3). Ottica, pixel e seeing del posto ci sono gia' dentro: niente diametro ne'
  seeing da scrivere. Il seeing di stanotte non si conosce prima.
- **La soglia**: RMS = F0 × √((1 + perdita)² − 1) / 1,665; mai sotto 1,5 volte la guida di sempre, poi
  fra 0,8″ e 3″; quando vince il minimo la carta lo dice. Un numero scritto a mano vince (0,5-3). Senza notti: null.
- **1,665** = FWHM per RMS totale, errore uguale sui due assi: 2,355 / √2.
- **Prova** (31/12, `rig_guide` rifatto notte per notte su chi viene dopo): 711 frame di 10 notti, log di
  PHD2, Askar 103 a 560 mm. F0 2,04″; al 30 % la soglia e' 1,02″ e ferma il 3,9 % dei frame (tetto 2-5 %),
  al 20 % il 16 %. Dove il modello dice 20-30 % le stelle vere sono piu' larghe del 24 %. Con 15 punti
  invece di 30 si ferma il 7,3 %: oscillazioni dell'inizio che a fine posa rientrano.
- **Per ogni setup**: al simulatore (diffrazione, pixel, seeing da 1,5″ a 4″, guida divisa 68/32 fra gli
  assi) la stessa perdita da' la stessa eccentricita' da 250 a 2032 mm: 0,43 al 20 %, 0,49 al 30 %.
- **Lasciati fuori** dalle note del 14/12: gruppi per filtro e massa d'aria (la perdita e' sul frame com'e'),
  avviso sulle stelle allungate (l'eccentricita' tipica di un setup sottocampionato e' gia' 0,5: griderebbe
  sempre), ripartenza a mano (dieci notti girano da sole; prima si scrive il numero).
- **Limiti noti**: il trigger guarda il totale, non l'asse; un frame fermato non arriva ad AstroLog.

Non ci sono, e il plugin li ignorerebbe: gain, offset, `dither_ogni`, regole di camera, fuoco,
sicurezza, verdetti del meteo, `plan_version`.

## 7. Le sequenze in N.I.N.A.

Solo il plugin: la sua ADR-001 (inizio, un contenitore per blocco,
trigger, fine). Qui non si ripete.

## 8. Cosa torna ad AstroLog

Mai le immagini. I campi stanno nell'accordo del plugin (docs/ACCORDO, `Pose ed eventi`):

| cosa | rotta | serve a |
|---|---|---|
| ogni light salvata | `POST /api/v1/stanotte/pose` | provvisorie (§2), abbinamento; `meta_posa_utc` (DATE-AVG in UTC, formato di `inizio_utc`, null se N.I.N.A. non lo ha) sempre, per i tempi della Ricerca; `blocco` accetta ogni testo (tipi di §6 e futuri): un valore sconosciuto si tiene com'e', **mai un 422 che perde la posa**; cosi' anche in `stato`. Un numero o un'ora che non si legge diventa null, come una posa oltre un giorno; solo senza `id` e' 422. Risposta 200 `{"id", "new"}`: lo stesso `id` di nuovo non cambia niente (`new` falso). Si scrive anche durante una scansione; database occupato = 5xx, il plugin riprova |
| errori e avvisi della notte | `POST /api/v1/stanotte/stato` | tenuti in `night_events`, uno per `id`, e scritti nel log del programma (`astrolog.log`, `event` coi campi) al loro `livello`: `info`, `avviso`, `errore`; un livello che non si conosce e' un avviso; risposta, valori illeggibili e database occupato come per i frame light. A schermo nella Torre di controllo, sotto; poi le notifiche ([`notifiche.md`](notifiche.md), niente Discord) [M 12/12] |

**I tempi dei passi** (passo 44.5.2.3; Marco 31/12, supera il «niente durate» del 12/12; ADR-004 e
ACCORDO del plugin, «Tempi dei passi»). In `/stanotte/stato`, `tipo` `passo_finito`, uno per passo finito bene:

- **Campi**: `passo` (`puntamento` con la centratura, `autofocus`, `cambio_filtro`, `dither`, `flip` senza
  l'attesa prima del meridiano, `unpark`, `park`, `apertura_tetto`, `chiusura_tetto`),
  `inizio_utc`, `durata_s`, `tentativi_fatti`, `distanza_deg` (puntamento), `filtro` e `filtro_da` (cambio filtro), `prova`.
- **Dove**: in `night_steps`, non nel diario ne' nel log; le ultime dieci notti di ogni passo e
  l'ultima prova, anche nel backup. Senza setup, nome o durata non serve: preso e lasciato, mai un 422.
- **Il conto** (`spine/step_times.py`, a ogni arrivo, in `rig_step_times`): un voto per notte, la **media** della
  notte, perche' il piano moltiplica il tempo per le volte; poi il tempo che basta **9 notti su 10**, col secondo in
  su; con meno di dieci la peggiore. Una notte oltre 3 volte quella di mezzo e' un incidente (nuvole) e non conta.
- **Prova** (31/12, dieci notti vere nei log di N.I.N.A., ogni notte prevista da quelle prima): basta 7 notti su 9;
  col 9 su 10 dei singoli passi, 8 su 9, ma i dither (35 s di media, 61 s i lunghi) tolgono 9 minuti a notte
  invece di 2. Un puntamento da 869 s fra altri di 45-95 e' l'incidente.
- **La sequenza di prova** (`prova` vero) vale come una notte finche' le notti vere sono meno di tre.
- **Un puntamento dentro il campo del setup** (la diagonale) e' uno spostamento fra pannelli, non un oggetto.
  Neo e comete: un `puntamento` solo, dal primo movimento alla fine di «Muovi e centra», con la distanza del
  movimento lungo; `durata_s` e' **netta** (accordo 1/1/2027): fuori il cambio filtro e l'autofocus fatti in mezzo, che
  arrivano come passi loro e si conterebbero due volte; dentro il secondo aggiornamento NEOCP. `inizio_utc` piu'
  `durata_s` non e' quindi la fine. Fermata con Stop fra i due movimenti e ripresa: non
  arriva niente. Limite noto: un passo che torna indietro a sequenza in corso lascia l'attesa dentro.
- **Il flip** arriva solo se dentro il flip N.I.N.A. fa ripartire la guida: senza guida collegata, o con la guida
  diretta, resta il numero scritto (banco TT1 del plugin, 31/12).
- **Riscaldamento e flat** non si misurano: vengono a fine notte e non cambiano il piano [M 31/12].
- **La carta**: vuoto = «automatico (84) · dalle tue ultime notti»; scritto e lontano (oltre 2 s e oltre un quarto
  del misurato) = «le tue ultime notti: 84 s» con «Usa». Il numero dell'utente cambia solo col suo clic.

**La prova dei tempi** (passo 44.5.2.4; Marco 31/12; ADR-004 e ACCORDO del plugin; `spine/trial_plan.py`). Col
pulsante del plugin, `POST /stanotte/piano` con `notte: "prova"`: una sequenza breve che misura tutto subito.

- **Risposta**: `notte` {`tipo` `prova`, `night_id` la sera vera, `inizio`, `fine`, `sole_max_deg`, `dither_n` (5),
  `camera` e `limite_guida` null}, `blocchi[]` {`tipo` `prova`, `progetto_id` null, `nome` «Prova 1», `ra_deg`,
  `dec_deg` J2000, `inizio`, `fine`, `flip`}, `flat` falso, `flat_cielo` null, `avvisi[]`. Niente `fasce`. Vale per ogni setup, anche
  senza progetti. Non si salva: i piani della notte e la Torre restano com'erano; il profilo in `nina` si tiene come sempre.
- **Quando**: dal primo minuto col Sole sotto −12° (stelle per la centratura e la guida) [C USNO, crepuscolo nautico],
  mai prima di 5 minuti dalla richiesta; −6° se a −12° non c'e' posto (`sole_max_deg` dice quale). Tutto, park e
  tetto compresi, finisce prima che il Sole torni a quell'altezza.
- **I blocchi**: il primo fa puntamento, autofocus, giro dei filtri, guida e dither; gli altri un puntamento, uno
  corto (circa 30°) e uno lungo (circa 60°), mai sotto 15°. A due ore o piu' dal meridiano, vicino all'equatore celeste.
- **Dove**: tutto il blocco sopra l'altezza minima e dentro i bordi del sito, sotto 80°, lontano dalla Luna come la
  banda stretta; se non c'e' un posto cosi', il piu' lontano.
- **Il flip**: l'ultimo blocco comincia prima del meridiano quanto bastano puntamento, 2 minuti e la pausa; N.I.N.A. gira
  a «Minuti dopo il meridiano», con e senza pausa [NINA, MeridianFlipTrigger.cs 3.2]. Mancano i numeri del flip, o il posto al
  meridiano: tutti `flip` falsi e un avviso.
- **I tempi dei blocchi**: per ogni passo il numero del setup, mai meno di puntamento 180 s, autofocus 300, filtro
  15, dither 45, flip 300, tetto 120, unpark 30, piu' 240 s per la calibrazione della guida. In tutto 28-61 minuti
  con sette filtri (945 richieste simulate il 31/12: 7 siti dal polo all'equatore, 3 orizzonti, 5 mesi, 3 ore, 3
  flip; ogni regola di qui tenuta in ognuna).
- **Niente da fare**: nessun blocco, `inizio` e `fine` null, l'avviso dice se manca il buio o il cielo libero.
- **Gli eventi con `prova` vero** stanno solo nel log («N.I.N.A., prova dei tempi: …»), `new` falso, tranne `passo_finito` (tenuto in `night_steps`, `new` vero): niente diario,
  Torre, notifiche. Resta `nina_chiuso`, un fatto di N.I.N.A. In `/vivo` restano gli apparecchi (camera, montatura, meteo,
  disco, tetto, sicurezza): niente oggetto, posa, guida. Finche' dura, «la sequenza non e' partita» e «fine notte non in ordine» tacciono.

In `pose` anche `guida_rms_ra_arcsec` e `guida_rms_dec_arcsec`, stesse regole del totale (accordo 26/12,
M 26/12): finche' il plugin non li manda si mostra il totale.

**La Torre di controllo** (`/torre-di-controllo`, `spine/tower.py`; tavola v92-v93; passo 44.7.2): una scheda
per setup con la sua ultima notte, il diario, **solo lettura**. Si fa con cio' che il plugin manda gia':

| regola | fonte | chi |
|---|---|---|
| Il piano della scheda e' quello dell'ultima richiesta, scritto com'era in `asked_plans`, uno per notte (blocchi, frame che ci stanno, flip, altezza per tutta la notte): N.I.N.A. esegue quello, anche se dopo in AstroLog cambia | §1, il piano si congela | AL |
| Stati: `ready` (piano di stanotte chiesto, niente partito), `waiting` (prima del prossimo oggetto), `shooting`, `paused` (`non_sicuro` senza un `sicuro` dopo, contati dall'ultimo avvio o fine: a sequenza ferma il plugin non manda `sicuro`), `silent`, `closing` (finito l'ultimo blocco, prima della fine: flat e riscaldamento il plugin non li annuncia), `finished` e `stopped` (`sequenza_finita`, `completata` o no), `unclosed` (notte passata senza fine). Un frame dopo la fine e' una sequenza ripartita | [Ded] | AL |
| `silent` (plugin senza stato dal vivo): nessuna notizia per tre frame, mai prima di 15 minuti (flip, centratura e fuoco non dicono niente). Non e' «fuori linea» | [T] tre invii mancati; [Ded] | AL |
| Avanzamento del blocco: frame annunciati dentro le sue ore, per nome del filtro nella ruota; senza ruota, o in una riga senza filtro (N.I.N.A. usa quello montato, §6), per durata. Se il filtro montato e' anche di un'altra riga con la stessa durata, si riempie prima quella. Se dentro quelle ore l'ultimo frame e' su un altro oggetto, la scheda dice quell'oggetto, senza blocco ne' altezza | [Ded] | AL |
| La Torre segue la notte che finisce dopo l'alba finche' la sequenza non e' finita (flat, riscaldamento, copia), al massimo fino a mezzogiorno; N.I.N.A. aperto al mattino ha la scheda della sera che viene. Le notifiche di quella notte arrivano lo stesso | [M 2/1/2027]; [Ded] | AL |
| Un avviso non ferma la notte; un `tipo` che AstroLog non conosce si legge «altro avviso» o «altro errore» col suo codice | [T] v93.1 | AL |
| Il tondo nella testa c'e' se un computer ha la chiave accesa o se il plugin ha gia' chiamato (NAS); l'anello gira mentre un setup riprende | [M 24/12] | AL |

**Dal vivo** (passo 44.7.3; ADR-003 del plugin, M 26/12; ACCORDO, «Stato dal vivo»). Il plugin manda, senza coda, e vale l'ultimo:

| rotta | corpo | regole |
|---|---|---|
| `POST /api/v1/stanotte/vivo` a ogni cambio, al massimo uno al secondo, e comunque ogni `intervallo_s` (15), con N.I.N.A. aperta e un setup scelto | `setup_id`, `intervallo_s`, `quando_utc`, `night_id`, `progetto_id`, `blocco`, `oggetto`, `ra_deg`, `dec_deg`, `fase` (`in_corso`, `attesa`, `ferma`), `attesa_fine_utc`, `posa` {`inizio_utc`, `posa_s`, `filtro`, `binning`}, `guida` {`fase` (`guida`, `stella_persa`, `calibra`, `ferma`), `rms_arcsec`, `rms_ra_arcsec`, `rms_dec_arcsec`}, `camera` {`temperatura_c`, `raffreddamento_pct`}, `montatura` {`fase` (`parcheggiata`, `in_movimento`, `insegue`, `ferma`), `lato` (`est`, `ovest`)}, `meteo` {`temperatura_c`, `punto_rugiada_c`}, `disco_libero_gb` (GiB), `tetto` (`aperto`, `chiuso`, `in_movimento`, `errore`), `sicuro` | un valore che non si legge e' null, un testo sconosciuto resta com'e', mai 422; un gruppo null = quel dispositivo non c'e'; `posa.posa_s` null = fuoco o centratura. Una riga per setup in `live_status`. Risposta `{"kept"}`, falso se il setup non e' di AstroLog |
| `POST /api/v1/stanotte/miniatura?setup_id=&posa_id=` | JPEG gia' stirato da N.I.N.A. | sotto 2 MB (413), solo JPEG (422); `posa_id` = `id` di `/pose`, che puo' arrivare dopo. Una per setup in `live_pictures` |
| `/stanotte/stato`, due `tipo` in piu' | `messa_a_fuoco` con `fuoco` {`posizione`, `hfr`, `r2`, `filtro`, `temperatura_c`, `punti[]` {`posizione`, `hfr`}}; `nina_chiuso` | come gli altri eventi |
| `/stanotte/stato`, copia dei frame su NAS o disco (ADR-005 del plugin, M 31/12) | `sequenza_finita` prima dell'attesa e della copia, una volta sola, poi `/vivo` `ferma`; `copia_fallita`, livello `errore`, `motivo` di N.I.N.A., al posto di `istruzione_fallita`, col `night_id` della sequenza anche dopo mezzogiorno. Solo per la copia di controllo finale: Robocopy Start e Stop (copia «subito») restano `istruzione_fallita`, o l'avviso dell'inizio, uno per notte, coprirebbe quello della copia che manca davvero (1/1/2027) | N.I.N.A. chiuso durante l'attesa: resta `finished`. La copia fallita sta nel diario col suo nome e ha la sua notifica |
| `/stanotte/pose` | `mediana_adu`; `sfocata` (46.13.7) | il fondo; vero solo se il plugin ha sfocato davvero: quei frame non fanno testo per il setup |
| `/stanotte/stato`, `orologio` a ogni Start (46.13.7) | `orologio` {`errore_s` (computer meno server, positivo = avanti), `precisione_s`, `voto`}, tutti null se non misurato; il campo e' null negli altri eventi; `quando_utc` = fine della misura | si aggancia a setup e notte, mai all'ordine: non riapre una sequenza, non cambia lo stato. Ogni blocco prende l'ultima misura prima del suo inizio, o la prima della notte. Errore piu' precisione oltre 1 s (serie, campagne, supernove), o oltre un decimo di pixel a 0,5"/s (NEO e comete; 0,2 s senza la scala, mai oltre 1 s): «ora non affidabile per {oggetti}» nel diario (`night_clock.py`). `voto` solo a schermo; con `prova` solo nel log |

| regola | fonte | chi |
|---|---|---|
| `offline`: tre invii mancati sull'orologio di AstroLog. Se dopo arrivano ancora frame o eventi, quel plugin non manda piu' lo stato e vale `silent`. Due setup o piu', tutti fuori linea: si dice che e' la rete | ACCORDO; [T] v93 | AL |
| `closed`: `nina_chiuso` senza niente dopo, prima della fine della sequenza; dopo la fine resta `finished`, con l'ora della chiusura. Una chiusura di pomeriggio non apre la scheda della notte dopo, e N.I.N.A. riaperto il giorno dopo non cambia quella di ieri. Un `/vivo` con `quando_utc` non dopo quello di `nina_chiuso`, anche se arriva dopo, non la riapre | [T] v92.3; [Ded]; ACCORDO 27/12 | AL |
| `idle`: nessun piano chiesto e niente partito. `attesa` = `waiting` fino ad `attesa_fine_utc`; `in_corso` con un oggetto = `shooting`; `ferma` dopo un avvio senza fine = `stopped` (N.I.N.A. caduta e riaperta). Una pausa resta quella degli eventi | [Ded] | AL |
| Nel diario entrano i cambi fra due stati della stessa notte, scritti all'arrivo in `night_events`: oggetto nuovo; flip = il `lato` cambia fra due frame della sequenza sullo stesso oggetto (l'oggetto nuovo si dice prima che la montatura si muova: senza una posa in corso il lato non conta, e nemmeno null); stella persa (errore) e guida ripartita, anche dopo una fermata | ACCORDO | AL |
| Secondi della posa in corso: sull'orologio di N.I.N.A. fino allo stato, su quello di AstroLog da li' | [Ded] | AL |
| Rugiada possibile: aria meno punto di rugiada sotto la soglia di Beysens a cielo sereno e senza vento, la stessa del Meteo | [C Beysens 2016, Eq. 25] | AL |
| Gli avvisi ad app chiusa escono da queste schede: [`notifiche.md`](notifiche.md) par. 1 | [Ded] | AL |
| Il disco non basta: i frame ancora in piano, della misura dell'ultimo, a 16 bit, occupano piu' dello spazio libero | [C FITS 4.0, BITPIX 16]; [Ded] | AL |
| Il diario resta: `GET /nights/{id}/diary`, in Notti, «Tutto della notte»; fuori i setup che quella sera avevano il piano di un altro sito | [T] v92 | AL |

L'orizzonte e' tutto di AstroLog: il plugin non ne legge ne' manda niente [M 11/12]: gli orari del piano stanno gia' dentro la finestra.

Ripartenza dopo un crash: messa da parte (Marco 14/12, PIANO.md del plugin): si rigenera il piano
salvato, e i blocchi passati si saltano da soli. Flat: non si mandano, li trova la scansione [M 9/12].

## 9. Cosa non fa nessuno dei due

- Analisi scientifica: curve di luce, tempi dei transiti, astrometria, rapporti ADES e AAVSO [M 7/12].
- Voto automatico dei frame (§2). Ripianificazione durante la notte (§1, §3).
- Eventi fuori dalla notte di N.I.N.A. (ISS, eclissi, occultazioni): solo informazione [M 7/12];
  Sistema solare a video: AstroLog non lo guida, il Planner da' i numeri (Marco, 29/12/2026).
- Gestione dei file di calibrazione: AstroLog non li abbina ne' li tiene.

## 10. Decisioni di Marco

| # | data | domanda | risposta | oggi |
|---|---|---|---|---|
| D1 | 9/12 | Flat e dark | flat col pannello, dark dalla libreria | flat dal plugin col profilo (§3) |
| D2 | 9/12 | Nuvole a meta' notte col sensore | pausa e ripresa | lo fa il plugin col sensore (§1) |
| D3 | 9/12 | Centratura fallita | riprova, poi salta | tentativi del profilo (ADR-001) |
| D4 | 9/12 | Stelle nel crepuscolo | blocchi «stelle» | li compone AstroLog, li esegue il plugin (§3) |
| D5 | 9/12 | Avvio | evento + scarto; prima chi e' gia' fuori e scende prima | valida (§3, §5) |
| D6 | 9/12 | Nuvole senza sensore | decide la previsione, pausa meteo | superata: il meteo non cambia il piano (§1) |
| D7 | 9/12 | Postazione | setup e sito | valida (§5) |
| D8 | 9/12 | Orizzonte | bordo basso e alto | valida (§3, §8) |
| D9 | 9/12 | Mosaico in notte corta; Ricerca | pannelli interi (22/12: su piu' notti quello piu' lungo della notte); il transito vince sulla campagna | valida (§3, §4) |
| D10 | 12/12 | Chi modifica il piano | solo AstroLog; si congela alla generazione | §1 |
| D11 | 12/12 | Frame per giro | dalle ore da riprendere, ritoccabili per la notte (non un rapporto scritto nel progetto: due case) | §3 |
| D12 | 12/12 | Al posto di «Esporta per N.I.N.A.» | «N.I.N.A. legge questo piano col pulsante Genera sequenza del plugin. Se lo cambi dopo, rigenera la sequenza.» | [`piano-della-notte.md`](piano-della-notte.md) |
| D13 | 12/12 | Quale setup legge il plugin | tendina nel plugin, una scelta per profilo di N.I.N.A. | §5 |
| D14 | 12/12 | Flat | si'/no per setup, scritto dall'utente; numero e dark-flat dal profilo | §5, §6 |
| D15 | 12/12 | Cosa sa AstroLog della sequenza | l'ora della richiesta, e se il piano e' cambiato dopo | §5 |
| D16 | 14/12 | Deep sky o Ricerca, chi sceglie | l'utente in N.I.N.A. col pulsante; AstroLog tiene pronti i due piani | §4, §5 |
| D17 | 14/12 | Comete; flip e tempi | comete in tutte e due; flip e valori del profilo dal plugin, durate misurate dopo la Ricerca | §4, §5 |
| D18 | 22/12 | Filtri con nomi diversi fra N.I.N.A. e AstroLog | si abbinano in AstroLog, in Attrezzatura sul setup, con un elenco posto · nome · filtro gia' compilato; il plugin lo mostra in sola lettura | §5 `nina.filtri` |
