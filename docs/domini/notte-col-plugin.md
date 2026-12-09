# La notte col plugin N.I.N.A. -- contratto

Un documento solo, dal piano all'esecuzione (Marco, 9/12/2026: basta decidere a pezzi). Scritto con
la chat del plugin N.I.N.A. (repository `Astrolog-NINA-plugin`, sua decisione 0011). Vince su ogni
altra casa per **chi fa cosa** nella notte; la pagina del Piano della notte resta in
[`piano-della-notte.md`](piano-della-notte.md), il Planner in [`planner.md`](planner.md), che
rimandano qui. `SISTEMA.md` del plugin tiene solo come esegue e rimanda qui. Il contratto v1 (nomi
dei campi in inglese, 44.5) si adegua a questo documento, non il contrario.

**Fonti**, accanto a ogni regola: [M] Marco con la data · [T] tavola di Design · [ADR] · [NINA] doc o
sorgente di N.I.N.A. 3.2 · [TS] doc di Target Scheduler 5.x · [U] usanza (forum, template della
comunita') · [Ded] deduzione, da provare. **Chi**: AL = AstroLog · PL = plugin · NI = N.I.N.A. (profilo:
solo hardware) · UT = utente. Dettagli e righe di codice delle fonti del plugin:
`docs/ricerche/2026-12-09-sequenze.md` (sequenze), `2026-12-09-nina-catalogo.md` (ogni voce di
N.I.N.A. coi parametri e i default), `2026-12-09-target-scheduler-prassi.md` (TS).

## 1. Chi fa cosa

| regola | fonte | chi |
|---|---|---|
| AstroLog e' l'hub: progetti, ore, meteo, setup, archivio, **tutti i calcoli** della notte | [M 9/12], 0011 | AL |
| AstroLog governa la sequenza intera: ore d'avvio e fine, temperature, ordine, apertura e chiusura, nuvole e ripresa; il profilo di N.I.N.A. tiene solo l'hardware | [M 9/12] | AL |
| Il plugin esegue cio' che AstroLog ha calcolato e riferisce; non aggiunge regole di pianificazione | 0001, 0010 | PL |
| Il plugin decide da solo solo cio' che sa solo il telescopio: guasti, meteo del momento, filtro che manca, oggetto che non ci sta piu' intero | 0010 | PL |
| L'app non comanda l'hardware: cupola, tetto, park e sicurezza passano dalle istruzioni di N.I.N.A. | ADR 0013 | NI |
| Istruzione di N.I.N.A. dove esiste; una del plugin solo se nessuno fa quella cosa, col perche' scritto | 0002 rivista | PL |
| Ogni numero del piano ha un ripiego nel plugin per un piano che non lo porta | [Ded] robustezza | PL |
| Il plugin legge, AstroLog non spinge; AstroLog spento: cio' che il plugin manda resta in coda su disco | [M 7/12], SISTEMA §4 | PL |
| Il plugin esegue solo la notte confermata, salvata su disco (`notte-confermata.json`, notte da mezzogiorno a mezzogiorno, postazione): AstroLog spento o rete giu', la notte gira lo stesso e dopo un riavvio riprende dal blocco giusto | 0004 | PL |
| Una notte confermata e' Deep sky **o** Ricerca, mai insieme; la sequenza di base mette il contenitore giusto | 0009; [M 19/10] tre linguette | AL, PL |
| Un errore di un'istruzione del plugin e' un errore vero e porta alla chiusura (`SkipToSequenceEndInstructions`), mai `AbortOnError` | 0008 | PL |
| Target Scheduler escluso (troppo complicato): resta il metro di paragone | [M 9/12] | -- |

## 2. Progetti e ore (solo Deep sky)

Nella Ricerca un oggetto nasce e finisce nella sua notte: niente obiettivo, niente ore, niente
finito [M 9/12]. Il resto di questa parte vale solo per il Deep sky.

| regola | fonte | chi |
|---|---|---|
| Progetto: obiettivo in ore **per filtro**, filtri, setup, posa, gain, offset, binning per riga; dalla prima scansione o creato nel Planner | [M 9/12], 0011, ADR 0052, [`planner.md`](planner.md) | AL, UT |
| **Ore provvisorie** = frame annunciati dal plugin a ogni light salvata, subito dopo la notte | [M 9/12]; Acquired di [TS] | AL |
| **Ore confermate** = solo dalla scansione delle cartelle: frame rimasti e non scartati | [M 9/12]; Accepted di [TS] | AL |
| Le due cifre restano separate, mai sommate | [M 9/12] | AL |
| Abbinamento frame annunciato <-> file: impronta di AstroLog `camera|start|LxA|exposure` (camera = `INSTRUME`, inizio = `DATE-OBS` con le frazioni, `NAXIS1`×`NAXIS2`, `EXPTIME`; `pipeline/fingerprint.py`) col nome del file, senza percorso, come aiuto; l'utente non rinomina. Il filtro non e' nell'impronta: le provvisorie per filtro vengono da `filter` e `row` della posa annunciata | [M 9/12] | AL |
| **Margine per gli scarti**: Impostazione in percentuale, uno per tutta l'app, applicato a ogni filtro; partenza **25 %** | [M 9/12] l'Impostazione; 25 % = Exposure Throttle 125 % di [TS], per piano di posa | AL, UT |
| **Quanto manca** prima della scansione: obiettivo × (1 + margine) − provvisorie | [M 9/12]; throttle di [TS] | AL |
| Quanto manca dopo la scansione: obiettivo − confermate; se manca, il progetto torna nelle proposte | [M 9/12] | AL |
| Al tetto del margine il progetto **esce dalle proposte** e la pagina chiede «Segnarlo come finito?» | [M 9/12]; [TS] smette al throttle | AL |
| Il finito lo segna **solo l'utente**; alzare l'obiettivo lo riapre | [M 9/12], [`planner.md`](planner.md) | UT |
| Frame cancellati prima della scansione: le provvisorie restano finche' la scansione non le sostituisce; dopo, contano le confermate | [Ded] dalla regola sopra | AL |
| Nessun voto automatico dei frame (il grader di [TS]: «inherently problematic», parola del suo autore) | [TS] image-grader | -- |

## 3. La notte Deep sky: composizione

AstroLog propone la notte, l'utente la cambia e la conferma nel plugin, il plugin esegue
[M 9/12; T «Stanotte NINA v2», «Compone AstroLog»]. Le regole del piano automatico, delle proposte,
della Luna e dei conflitti stanno in [`piano-della-notte.md`](piano-della-notte.md) (*Il piano
automatico*, *Conflitti in rosso*, *La Luna*); qui il riassunto e cio' che il plugin ne riceve.

| regola | fonte | chi |
|---|---|---|
| Proposte: si chiude stanotte -> ore di posa -> ore mancanti (col margine) | [M 19/10]; Percent Complete di [TS] | AL |
| Prima gli eventi a ora fissa, poi chi scende prima, ogni blocco vicino al suo transito | [M 19/10]; Setting Soonest di [TS] | AL |
| Un blocco per oggetto (per **pannello** del mosaico), mai sotto `min_block_s` | Target Switch Penalty / Minimum time di [TS] | AL |
| Mosaico: tutti i pannelli ogni notte, **prima il meno avanti** | [M 9/12]; Mosaic Completion di [TS] | AL |
| Filtri per fasce della Luna: ogni filtro solo nelle ore in cui la sua regola passa; dentro la fascia il giro dalla riga piu' indietro | [M 7/12]; ADR 0034; Brecher S&T 2017 | AL |
| Altezza minima e orizzonte del sito: il piano arriva gia' dentro; la rete di sicurezza in N.I.N.A. e' `notte.altezza_minima` (l'Impostazione «Altezza minima, Deep sky», ripiego 30°) e `notte.orizzonte_margine` (margine sull'orizzonte, sempre 0°) | [M 8/12] | AL, NI |
| Zona del flip = conflitto nel piano; nel Deep sky il flip lo fa il trigger di N.I.N.A. coi numeri del profilo, uguali a quelli della postazione | [M 7/12]; [NINA] Options › Imaging | AL, NI |
| Piano **statico a blocchi** con la fine del blocco come limite rigido; il plugin non ripianifica dopo ogni posa | [M 19/10]; «hard stop time» di [TS] | AL, PL |
| **Stelle** (frame brevi R, G, B): il progetto dice «stelle si'/no»; con si' AstroLog mette blocchi «stelle» nel crepuscolo, il plugin li esegue come gli altri | [M 9/12, D4]; «stelle si' o no» in 0011; le sequenze «con stelle» di Marco | AL |
| Flat: nessun blocco nel piano; li fa la chiusura del plugin (§7.2), il loro tempo entra nel totale «avvio, cambi, chiusura e flat» | [M 9/12, D1] | AL, PL |
| Il verdetto del Meteo ora per ora viaggia nel piano: decide pausa o chiusura quando arrivano le nuvole (§7.2) | [M 9/12, D2] | AL |
| Postazione senza sensore di sicurezza: blocchi solo nelle ore non `nogo`, «pausa meteo» col park nei tratti `nogo`, notte tutta `nogo` senza piano (supera, per lei, «le ore non adatte si evitano finche' c'e' altro posto») | [M 9/12, D6] | AL |

Ci si scosta da [TS] (dispatch: decide solo la prossima posa) perche' la Ricerca ha eventi a ora
fissa e perche' l'utente vede e cambia la notte prima che parta [M 9/12]; lo sfasamento che [TS]
teme lo copre la fine rigida del blocco.

## 4. La notte di Ricerca: composizione

| regola | fonte | chi |
|---|---|---|
| Non si programma in anticipo: la sera, nella pagina del plugin, l'utente sceglie i tipi (NEO, esopianeti, variabili, campagne, supernove, in ogni combinazione) e puo' aggiungere oggetti a mano | [M 9/12], 0011 | UT |
| «Compila la notte»: il plugin chiede, il **backend** di AstroLog compone (fonti, effemeridi, visibilita', tempi della postazione), il plugin mostra, l'utente conferma | accordo a tre 9/12 | AL |
| Limite: backend spento, niente Ricerca; le fonti esterne in cache | 0011 | AL |
| Tipi, fonti, finestre e conflitti: [`piano-della-notte.md`](piano-della-notte.md) *Ricerca: i tipi e le fonti*; posa, filtri, binning, numero di frame e cadenza con le formule verificate l'8/12 (passo 44.6) | [M 7/12, 8/12] | AL |
| Ogni oggetto: `inizio`, `fine`, `fissa`, `prep_s`, `seq_s`, filtri con posa, numero di frame, gain, offset, binning; effemeride per NEO; `cadenza_s` per le campagne (per una campagna `seq_s` e' **una tacca**, sempre <= `cadenza_s`, se no l'oggetto non entra) | piano-della-notte *Tempi della notte*; contratto-v1 del plugin | AL |
| Un oggetto si fa **intero o si salta** (0010): ogni oggetto con `fissa` e' intero se copre tutta la finestra, con 30 s di tolleranza sull'inizio (eccezione: la campagna a ora fissa, che va a tacche); una visita parte in ritardo solo se `fine − inizio dei frame >= seq_s`, e senza `seq_s` oltre 30 s di ritardo si salta con un `warning`; una campagna in ritardo fa le tacche che ci stanno intere | 0010 (8/12, 9/12); `ConfirmedNight.StartGrace` | PL |
| Il controllo si ripete dopo la preparazione vera, prima della prima posa | 0010 | PL |
| Un oggetto che finirebbe dopo l'inizio della preparazione di un oggetto a ora fissa successivo si salta | 0010 | PL |
| Un oggetto saltato dopo un riavvio che ha gia' frame resta «finito», non «saltato» | 0010 | PL |
| Prima di un inizio o di una tacca la montatura insegue senza fermarsi solo per l'ultimo minuto, una posa e 2 min di ricentro e guida, mai per tutta la preparazione; se il ricentro sfora l'inizio, il controllo prima della prima posa salta la visita o passa alla tacca dopo | 0010 (regola tecnica 9/12); `SequencerHelpers.ReleaseTime` 2 min, `LongWait` 60 s | PL |
| Il flip nelle serie lo decide AstroLog (Si'/No della postazione) | [M 7/12] | AL |
| Transiti e minimi: posa di AstroLog, il plugin la corregge con 2-5 frame di prova sul picco ADU, poi la fissa e rimanda `star_test` | [M 7/12]; metodo ExoPlanets | PL |
| Comete: blocco Deep sky con effemeride (punti UTC, RA, Dec ogni 10 min), il plugin interpola | [M 7/12] | AL, PL |
| Variabili veloci (cataclismiche, RR Lyrae): tipo «serie» come i transiti, ora fissa e serie continua | [Ded] D11 del plugin: il periodo e' di ore, una visita non lo segue | AL |

## 5. Tempi della postazione, avvio e fine

| regola | fonte | chi |
|---|---|---|
| Tempi **per postazione**; le voci sono i passi della routine che il plugin esegue (`POST /nina/steps`) | [M 9/12] | AL, PL |
| Dopo ogni notte il plugin manda le durate (`POST /nina/night_report`); AstroLog mostra «misurato: 4 min, ultime 5 notti» accanto al campo; nel piano vale il numero dell'utente | [M 9/12] | AL, UT |
| Misurato = mediana delle righe `ok` delle ultime 5 notti; le righe `ok: false` restano fuori | accordo fra le sessioni 9/12 (contratto-v1): la mediana regge un passo finito male | AL |
| `prep_s` = somma dei passi «oggetto» accesi (`star_test` solo a ora fissa); `seq_s` = il conto del blocco (frame, scaricamenti, cambi filtro, dither, autofocus periodici, flip), per una campagna una tacca | [M 9/12] | AL |
| **Avvio** = evento del cielo scelto per postazione (tramonto, crepuscolo civile, nautico, astronomico) + scarto in minuti (es. nautico −20, Marco oggi astronomico −45) | [M 9/12] | AL, UT |
| **Fine** = evento (alba astronomica, nautica, civile, levata) + scarto | [M 9/12] | AL, UT |
| L'ora la calcola AstroLog sul sito della postazione e va nel piano come ora (`notte.avvio`, `notte.fine` con `ora`, `evento`, `scarto_min`); N.I.N.A. aspetta con Wait for time sorgente «Time» | [NINA] sorgenti del cielo: calcolano sul profilo, falliscono dove l'evento manca, Sunrise esce subito in 3.0 (Bitbucket #1299) | AL, NI |
| **Vince l'evento + scarto** (D5); il piano parte dagli oggetti gia' sopra l'altezza minima e l'orizzonte del sito a quell'ora, i piu' alti per primi; se a quell'ora nessuno e' fuori dall'orizzonte, l'avvio slitta a primo oggetto visibile − routine; fa fede solo `notte.avvio.ora`, `evento` e `scarto_min` servono solo al nome mostrato | [M 9/12, D5]: «va bene evento, o in base all'orizzonte [...] in caso di oggetti piu' alti si parte da quelli» | AL |
| Un oggetto a ora fissa la cui preparazione cade prima dell'avvio non entra: conflitto nel piano, l'avvio non si anticipa | [M 9/12, D5] | AL |
| Ultimo blocco: finisce a `notte.fine.ora` (oggi `buio_fine`); nessun blocco va oltre | `ConfirmedNight.StepsFrom` | AL, PL |
| Senza misure: campi vuoti, «nessuna convenzione: scegli tu» (nessuna fonte da' tempi standard; [TS] non li stima) | piano-della-notte | UT |

## 6. Il piano che va al plugin

Salvato per postazione e notte, con versioni [M 7/12]. Lo scrive AstroLog (proposta) o l'utente
dalla pagina del plugin (ordine, righe, fasce, fine di un blocco; `modo` e `modifiche` di
`CONTRATTO.md` del plugin) [SISTEMA §2.3]. Ogni scrittura porta la versione su cui si basa e ne
crea una nuova con l'origine; se la base non e' l'ultima la risposta e' 409, e il plugin rilegge e
mostra all'utente la versione nuova prima di riproporre la sua modifica. A notte avviata cio' che
N.I.N.A. esegue non si sostituisce; la pagina mostra «letto da N.I.N.A. alle {ora}». I frame
riportano la versione eseguita in `plan_version`. Tutto arriva **risolto per la notte**:
passi accesi, filtri nelle loro ore, Luna e crepuscolo gia' applicati [M 7/12].

Campi nuovi o spostati dal plugin (nomi proposti dal plugin; i nomi inglesi definitivi nel
contratto v1, 44.5). Il ripiego e' del plugin, per un piano che non porta il campo.

| campo | cosa | ripiego | stato |
|---|---|---|---|
| `notte.avvio`, `notte.fine` `{ora, evento, scarto_min}` | §5 | nessuna attesa · `buio_fine` | nuovo; `fine` sostituisce `buio_fine` |
| `notte.setup` `{camera_tipo, raffreddata, temperatura_c, ruota, filtri[], focheggiatore, guida}` | attrezzatura dichiarata, accende i moduli | spunte del profilo | nuovo (AL: `INSTRUMENT_FIELDS`, `CameraType`) |
| versione del piano (nome nel v1) | base della scrittura, 409 | -- | nuovo; i frame la riportano in `plan_version` |
| `notte.regole.camera` `{temperatura_c, raffredda_min, riscalda_min}` | avvio e chiusura | −10 °C · 5 · 10 | dal plugin |
| `notte.regole.fuoco` `{inizio_oggetto, delta_temp_c, hfr_pct, hfr_campioni}` | autofocus (§7.3): temperatura con la sonda, HFR senza (HFR spento con la sonda) | si' · 1 °C · HFR spento (oggi `FocusHfrPercent` = 0, 0005) | dal plugin |
| `blocchi[].tempi.dither_ogni` | trigger Dither after exposures, per blocco | 3 oggi (`FallbackFramesPerRound`); **proposta P2**: 1 | esiste nel v0, letto dalla pagina del plugin; AL lo scrive da `dither_every` |
| `bersagli[].prep_s`, `.seq_s`, `.fissa`, `.cadenza_s` | Ricerca (§4) | 300 s · senza: solo il tempo dei frame e 30 s di tolleranza · -- · 120 s | `prep_s`, `fissa`, `cadenza_s` nel v0; `seq_s` nuovo |
| `notte.regole.ricentro` `{arcmin, ogni_pose}` | Center after drift | 2′ · 1 | dal plugin, `ogni_pose` nuovo |
| `notte.regole.guida` `{ricalibra}` | Start guiding `ForceCalibration` | no | nuovo |
| `notte.regole.flat` `{pannello, quanti, dark_flat}` | flat col pannello dei set usati (D1) | si' se c'e' il pannello · 25 · si' (oggi `FlatFrames`, `DarkFlats`) | dal plugin |
| `notte.verdetti[]` `{ora_utc, verdetto}` | verdetto `go`/`marginal`/`nogo` di [`meteo.md`](meteo.md) per ogni ora fino alla fine (D2, D6); `nogo` comprende la pioggia | senza: pausa e ripresa | nuovo; nome diverso da `notte.meteo[]` del v0 (`{ora, cielo}`), che resta |
| `notte.regole.sicurezza` `{riapri_dopo_min}` | D2 | 5 | nuovo |
| `notte.regole.centratura` `{riprova_min}` | D3: riprova dopo, poi salta | 5 | nuovo |
| `notte.regole.flip.durante_serie` | flip nelle serie della Ricerca | si' | deciso [M 7/12] |
| `righe[].binning` | posa Deep sky | 1 | AL lo ha in `project_goals` |
| v0 `bersagli[].filtri[]` `{filtro, posa_s, pose}`; v1 `{filter, exposure_s, frames, gain, offset, binning}` | posa della Ricerca | gain, offset del profilo · 1 | v1 concordato, non arrivato |
| `notte.altezza_minima`, `notte.orizzonte_margine`, `min_block_s` | rete di sicurezza, blocco minimo | 30° · 0° · 3600 s | esistono |

Opzioni del plugin che spariscono: i numeri (`CoolTemperature`, `CoolMinutes`, `WarmMinutes`,
`FocusEachTarget`, `FocusTempDelta`, `FocusHfrPercent`, `DriftArcmin`, `FlatFrames`, `DarkFlats`,
`FallbackExposureS`, `FallbackFramesPerRound`) restano solo come ripiego; `HasCooledCamera`,
`HasFilterWheel`, `HasFocuser`, `HasGuider` vengono dal setup di AstroLog con il controllo del
profilo; `HasMeridianFlip`, `FocusOnFilterChange`, `UseHorizon` si leggono da N.I.N.A. Restano
opzioni del plugin solo le cose locali: rotatore, cupola, monitor di sicurezza, pannello dei flat
(AstroLog non ha questi strumenti), cartella della Ricerca, mappa dei filtri, prova sulla stella
(`TestFrames`, `PeakShare`, `SaturationAdu`), soglie di «segui l'oggetto» e del controllo nuvole,
uscite dello switch, archivio, chiave; `MinShootMinutes` resta in sola lettura.

## 7. Le sequenze in N.I.N.A.

Il plugin le costruisce («Crea sequenza di base»); chi ha la sua sequenza ci trascina il
contenitore «Astrolog: notte» o «Astrolog: ricerca». Parametri, default e righe di codice di ogni
voce: catalogo del plugin. Sigle: **N** istruzione di N.I.N.A. · **Nostra** del plugin, col
perche' · CoE continua · Alla-fine vai alla chiusura · ×3 tre tentativi.

### 7.1 Regole per ogni passo

- **Solo l'attrezzatura dichiarata nel setup e collegata in N.I.N.A.**: una voce che non passa la
  validazione apre la checklist con Annulla e la notte resta ferma (`Sequencer.cs:98-124`) [NINA].
- Gli spazi dell'utente («Prima di ogni oggetto», «Dopo ogni giro», «Dopo ogni oggetto») prendono
  il posto dei passi del plugin dello stesso spazio. Flip, dither, ricentro e trigger di fuoco si
  aggiungono **solo se la sequenza dell'utente non li ha gia'** (oggi solo flip e dither: si
  estende).
- Connect e anticondensa sempre (dove c'e' l'attrezzatura: niente interruttore, quindi niente
  `anticondensa` nel piano); Disconnect a fine notte acceso di partenza, spegnibile [U] le
  sequenze di Marco e della comunita' (proposta P10).

### 7.2 Avvio e chiusura (uguali per Deep sky e Ricerca)

```
Start      Connect per dispositivo · Wait for time (notte.avvio.ora) · Dew heater · Cool camera
Targets    «Notte, fino alla fine»: Loop until time (notte.fine.ora) + Astrolog: finche' c'e' da fare
             «Acquisizione» (Loop while safe): Open shutter · Unpark · Tracking · Dome sync ·
                                               Open cover · Astrolog: notte | ricerca
             «Non sicuro» (Loop while unsafe): Stop guiding · Close cover · Park · Park dome ·
                                               Astrolog: controllo del park · Close shutter ·
                                               Astrolog: la notte e' ancora buona? · Wait 60 s
End        Connect · Stop guiding · Close cover · Park · Park dome · Close shutter ·
           prova della ruota · flat e dark-flat col pannello · luce spenta · Warm · Dew off · Disconnect
```

**Senza monitor di sicurezza** Loop while safe non si usa: per N.I.N.A. un sensore assente e' «non
sicuro» e il tetto non si aprirebbe mai (`SafetyMonitorCondition.cs:94`). Open shutter, Unpark,
Tracking, Dome sync e Open cover vanno nell'avvio e i due gruppi spariscono.

| passo | perche' / fonte | se fallisce |
|---|---|---|
| Connect, uno per dispositivo | riprende anche un pezzo caduto [U] Marco, Patriot | avvio: camera e montatura ×3 Alla-fine, gli altri ×3 CoE; in testa alla chiusura tutti ×3 CoE (Alla-fine salterebbe la chiusura) |
| Cool camera **dopo** l'attesa | si raffredda di notte [U] Marco, Patriot Astro, astrotaca; oggi il plugin lo fa prima | CoE, evento ad AL |
| Open shutter, Unpark, Open cover | ottica chiusa = notte inutile | ×3 Alla-fine |
| Loop until time sulla notte intera | chiude all'alba anche se il tetto non si e' mai aperto [U] AstroBin 130521 | -- |
| Astrolog: finche' c'e' da fare (Nostra) | nessuna condizione nativa sa che il piano e' finito | -- |
| Acquisizione / Non sicuro | schema di [TS] e del template `DOME_SAFETY_STARTUP_PA` [NINA]; le condizioni si controllano ogni 5 s e interrompono la posa; sensore scollegato = non sicuro | vedi sotto (D2) |
| Close cover **prima** del park | ottica coperta anche se il park fallisce [Ded]; Marco oggi lo fa gia' | ×3 CoE |
| Park, Close shutter (anche nel gruppo «Non sicuro») | **se il park fallisce il tetto non si chiude mai**: lo garantisce solo `RefuseUnsafeShutterMove` acceso nel profilo (spento: il plugin avvisa) | park 2-3 tentativi |
| Astrolog: controllo del park (Nostra), dopo il park in chiusura e in «Non sicuro» | nessuna istruzione di N.I.N.A. si accorge del park fallito ne' manda un evento | park fallito: evento urgente «parcheggio fallito, tetto aperto» (0008) |
| Flat col pannello (D1) | prova della ruota (se fallisce, niente flat), poi per ogni **set usato** stanotte (filtro + gain + offset + binning) Trained flat exposure × 25 + Trained dark flat; luce spenta [M 9/12, D1]; set per filtro, gain, offset, binning come [TS] flats | set senza tempo addestrato: saltato; CoE |
| Warm camera | 10 min [U] Marco | ×2 CoE |

Niente flat di cielo e niente dark nella notte: dark dalla libreria dell'utente [M 9/12, D1].
Senza pannello la chiusura non fa flat.

**Nuvole a meta' notte** [M 9/12, D2: «se la notte mette nuvolo si chiude dal momento che arrivano
le prime nuvole»]. **Con il monitor di sicurezza**, al primo «non sicuro» il gruppo «Non sicuro»
chiude e parcheggia; poi «Astrolog: la notte e' ancora buona?» (Nostra: nessuna istruzione di
N.I.N.A. legge il meteo) guarda `notte.verdetti[]`: se da adesso a `notte.fine` ogni ora e' `nogo`,
la notte va alla chiusura e finisce; se resta almeno un'ora `go` o `marginal`, il gruppo continua.
Senza previsione: pausa e ripresa. Loop while unsafe esce al primo istante sicuro, quindi i
«`riapri_dopo_min` di sicuro» sono un'attesa in testa ad «Acquisizione», interrotta da Loop while
safe e saltata alla prima apertura (in alternativa il ritardo nel driver del monitor) [Ded, da
provare al banco]. A chiudere e' sempre il sensore; la previsione decide solo se aspettare.

**Senza monitor di sicurezza** [M 9/12, D6: «guarda il meteo dell'app [...] senza sensori meteo le
nuvole sono ambigue»] decide la previsione, gia' nel piano: AstroLog mette i blocchi solo nelle ore
non `nogo` (la pioggia e' `nogo`, [`meteo.md`](meteo.md)); un tratto `nogo` in mezzo alla notte
diventa un blocco «pausa meteo» (park, tetto chiuso, riapertura alla prima ora buona: es. riprese
fino alle 2, pausa, di nuovo dalle 4); una notte tutta `nogo` non parte. Il controllo nuvole del
plugin (§7.3) non chiude: col tetto chiuso non ci sono frame per vedere le stelle tornare.

Avvisi «sessione avviata/conclusa»: li da' AstroLog dagli eventi del plugin, non istruzioni.

### 7.3 Deep sky: un blocco per oggetto

**Trigger del blocco**:

| trigger | fonte, numeri | chi |
|---|---|---|
| Meridian flip (se l'utente non ne ha) | [NINA], numeri nel profilo = quelli della postazione | NI |
| Astrolog: controllo del lato (Nostra) | il flip di 3.2 dice «riuscito» anche quando fallisce: lato sbagliato = evento e chiusura; driver che non sa il lato = solo avviso (0008) | PL |
| Center after drift + Restore guiding | 2′ ogni posa [U] 1-3′; default [NINA] 10′; insieme come consiglia [NINA] triggers | NI |
| Dither after exposures | `blocchi[].tempi.dither_ogni`; default [NINA] 1 | NI |
| AF after temperature change | **con la sonda**: 1 °C [U] 1-2 °C | NI |
| AF after HFR increase | **senza la sonda**: 10 % su 10 frame [U] 7-10 % su 5-10 (proposta P1; oggi spento); «ogni N frame / minuti» sconsigliato [NINA] | NI |
| Reconnect (focheggiatore, guida, ruota; camera al download fallito) | [U] Marco, comunita' | NI |
| Astrolog: controllo nuvole (Nostra) | nessuna voce di N.I.N.A. legge le stelle | PL |
| Astrolog: controllo del tetto (Nostra) | nessuno guarda il tetto durante la notte | PL |
| Astrolog: pronto per la posa (Nostra) | Switch filter rende il filtro vecchio senza errore; anche il disco (§7.6) | PL |

**Passi del blocco**:

| # | passo | fonte, parametri | se fallisce |
|---|---|---|---|
| 1 | Astrolog: attendi l'inizio (Nostra: ora del blocco, montatura ferma oltre 1 min) | `inizio`, `fine`, `min_block_s` | blocco sotto `min_block_s`: saltato (0010) |
| 2 | Attendi l'oggetto, al massimo fino al cambio: Stop guiding, tracking fermo, Wait for altitude, Wait until above horizon (N) | `notte.altezza_minima`, `orizzonte_margine`, file `.hrz` | oggetto mai salito: blocco saltato |
| 3 | Centra e riprendi, **una volta, entro la fine** (Nostra: Loop until time scarta il giro intero, `TimeCondition.cs:237-257`) | `fine` | -- |
| 3a | Center (o Center and rotate col rotatore) (N) | `ra_deg`, `dec_deg`, `rotazione_deg`; tentativi e soglia nel profilo | riprova dopo `riprova_min`, poi blocco saltato [M 9/12, D3]: gruppo Center (CoE) · attesa `riprova_min` · Center con Salta-set (gli `Attempts` di N.I.N.A. ripartono subito). Ogni Center fa gia' i tentativi del profilo (10 × 2 min, ~20 min): nella Ricerca si sfora `prep_s` e l'oggetto si salta (0010); nel Deep sky il resto puo' scendere sotto `min_block_s` e il blocco si salta |
| 3b | «Prima di ogni oggetto» dell'utente, altrimenti Run autofocus (N) | `fuoco.inizio_oggetto` | ×2 CoE |
| 3c | Start guiding (N) | `guida.ricalibra` | ×3 CoE, poi Restore guiding |
| 4 | Giro finche' il progetto ne ha bisogno e fino alla fine (Nostre + Altitude, Above horizon) | `obiettivo_s`, `fatto_s`, `fine` | -- |
| 4a | Astrolog: prossimo filtro (Nostra: sceglie dagli obiettivi e dalle fasce; Smart exposure ha il filtro fisso) | `righe[]`: filtro, posa, gain, offset, binning, frame per giro, fasce | Alla-fine (ruota che non torna) |
| 4b | Loop N × Take exposure LIGHT (N) | dal passo 4a | CoE; download fallito: riconnessione |
| 4c, 5 | «Dopo ogni giro», «Dopo ogni oggetto» dell'utente | -- | -- |
| -- | Cometa: Astrolog: posizione di adesso + trigger Astrolog: segui l'oggetto (Nostre: effemeride di AL) | punti ogni 10 min, soglia 2′ del plugin | -- |

**Fine del blocco**: nessuna posa parte se finirebbe dopo `fine`; il blocco e il rapporto aspettano
l'ultima immagine salvata ([TS] `WaitForAllImagesSaved`, ~80 s) [M 9/12]. Il contenitore interrotto
(pausa, riavvio) salta i blocchi finiti e rifa' quello interrotto con le regole della 0010 [Ded, da
provare al banco].

### 7.4 Ricerca: un blocco per oggetto

**Preparazione**, da `inizio − prep_s`: attendi l'inizio · posizione di adesso (con effemeride) ·
Center (riprova, poi salta, come il Deep sky [M 9/12, D3]; oggi CoE: frame fuori campo) · Astrolog: cambia filtro e
controlla (Nostra: Switch filter non segnala il filtro rimasto) · Run autofocus e Start guiding
secondo le regole. La montatura insegue senza fermarsi solo nell'ultimo tratto (§4: ultimo minuto,
una posa e 2 min). Trigger: flip (se l'utente non ne ha), controllo del lato, riconnessioni,
controllo del tetto, pronto per la posa; niente Center after drift, controllo nuvole, trigger di
fuoco o dither. Nelle serie niente dither, autofocus ne' cambi filtro.

| tipo | dopo la preparazione | guida | dither | trigger dell'utente | flip |
|---|---|---|---|---|---|
| transito, minimo, variabile veloce | «Serie fotometrica» (Nostra, spegne i trigger dell'utente): posa dalla stella · attendi l'inizio · Take exposure fino a `fine` | si' | no | spenti | `flip.durante_serie` |
| NEO | una volta entro la fine · attendi l'inizio · Loop N × Take exposure · segui l'oggetto | si' | si', con la guida | accesi | trigger |
| campagna AAVSO | una volta entro la fine · per tacca: per filtro cambia e controlla + Loop N × Take exposure · attendi la prossima tacca (Nostra, cadenza di AL) | **si'** (dura ore) [Ded] | no | accesi | trigger |
| variabile, supernova | una volta entro la fine · per filtro cambia e controlla + Loop N × Take exposure | no (visita breve) | no | accesi | trigger |

Il contenitore «Astrolog: ricerca» sposta le immagini nella cartella della Ricerca (opzione del
plugin) e la rimette dopo l'ultima immagine: i frame della Ricerca non finiscono nella cartella del
Deep sky ne' nell'archivio, dove li pagherebbe il solver e finirebbero in Da confermare
([`piano-della-notte.md`](piano-della-notte.md) *Ricerca: i tipi e le fonti*; `ResearchFolderWarning`).

### 7.5 Avvio automatico

L'utente preme Start in N.I.N.A., oggi e nel v1. La guida dell'utente spiega l'avvio con
l'Utilita' di pianificazione di Windows (`NINA.exe -s file.json -r`, salta la checklist): per chi
lo usa la regola 7.1 conta ancora di piu' [NINA].

### 7.6 Disco pieno

Nessuna istruzione nativa e 3.2 non segnala un salvataggio fallito [NINA #239]. Il plugin controlla
prima dell'avvio e in «pronto per la posa»: avviso sotto la stima della notte (frame del piano ×
dimensione di un frame), chiusura sotto una soglia minima [Ded].

## 8. Cosa torna ad AstroLog

Mai le immagini. Il plugin manda, con la coda su disco se AstroLog e' spento:

| cosa | rotta (nome nel v1) | quando | serve a |
|---|---|---|---|
| ogni light salvata: `v`, `id` (uuid: una posa rimandata dalla coda non conta due volte), `type: "LIGHT"` (come `IMAGETYP`; `kind` del v1 si toglie: flat e dark-flat non si mandano), `start_utc` (`DATE-OBS`), `mid_utc`, `exposure_s`, `filter`, `row`, `gain`, `offset`, `binning`, `hfr_px`, `stars`, `guide_rms_arcsec`, `camera` (`INSTRUME`), `width_px`, `height_px`, `file_name` (senza percorso; nel v1 oggi `file`, da allineare), `target_key`, `block_id`, `plan_version` | `/nina/exposures` | a ogni light | ore provvisorie per filtro (`filter`, `row`), abbinamento alla scansione |
| rotazione dopo un platesolve | `/nina/rotation` | primo solve dell'oggetto | «Rotazione della camera» con «Usa» nel Planner |
| eventi: avvio, cambio, saltato e perche', `warning` con `code` facoltativo (codice ignoto = «altro avviso»; oggetti in ritardo o saltati senza `seq_s`), errori, `flip_done`/`flip_failed`, fine | `/nina/events` | quando succede | diario, avvisi, Torre (44.7) |
| `star_test`: evento con prove, flusso, fondo, `e_per_adu`, `channel` e la posa scelta, per transiti e minimi | `/nina/events`, `type: "star_test"` | dopo la prova | ZP della Ricerca (44.6) |
| passi accesi | `/nina/steps` | alla conferma e al cambio delle spunte | righe dei tempi (§5) |
| durate dei passi | `/nina/night_report` | dopo la chiusura | misurato (§5) |
| stato dal vivo, miniatura | `/nina/status`, `/nina/thumbnail` | piu' avanti | Torre (44.7) |

Flat: non si mandano, neanche della Ricerca: li trova la scansione [M 9/12].

## 9. Cosa non fa nessuno dei due

- Analisi scientifica: curve di luce, tempi dei transiti, astrometria, rapporti ADES e AAVSO
  (AstroImageJ, VPhot, Astrometrica leggono i FITS) [M 7/12].
- Voto automatico dei frame (§2). Ripianificazione dopo ogni posa (§3).
- Eventi fuori dalla notte di N.I.N.A.: ISS, eclissi, occultazioni restano «Eventi di stanotte»,
  solo informazione [M 7/12]; Sistema solare a video: da decidere di nuovo con Marco (7/12/2026).
- Gestione dei file di calibrazione: AstroLog non li abbina ne' li tiene; i flat della chiusura li
  trova la scansione.

## 10. Dove ci si scosta e dove si torna alla convenzione

| punto | oggi | convenzione | qui |
|---|---|---|---|
| raffreddamento | plugin: prima dell'attesa | dopo l'attesa [U] Patriot, astrotaca, Marco | si torna |
| coperchio | plugin: dopo il park | -- ([Ded]) | prima del park, come Marco |
| dither | plugin: ripiego 3, istruzione dopo ogni giro | trigger, default 1 [NINA] | si torna: trigger, `dither_ogni` dal piano; ripiego 1 (P2) |
| ricentro e fuoco | trigger sempre, anche doppi | aggiunti se l'utente non li ha [NINA] triggers | si torna |
| ore fatte | -- | Acquired / Accepted, throttle 125 % [TS] | provvisorie / confermate, margine 25 % |
| progetto finito | -- | automatico al 100 % [TS] | esce dalle proposte, lo segna l'utente [M 9/12]: piu' prudente |
| composizione | -- | dispatch a ogni posa [TS] | piano statico a blocchi (§3) [M 19/10] |
| avvio e fine | sorgenti del cielo di N.I.N.A. (Marco) | sorgenti native con `MinutesOffset` [NINA] | ora calcolata da AL, sorgente «Time» (§5): un calcolo solo, sul sito |
| flat per set | filtri del piano a gain/offset del profilo | set = filtro + gain + offset + binning (+ rotazione) [TS] flats | per set usati davvero (D1) |

## 11. Proposte di Claude, mostrate a Marco il 9/12/2026

Soglie, metodo e ordine interno li decide Claude (CLAUDE.md, principio 2); qui sono in elenco
perche' Marco le veda e possa cambiarle: valgono finche' non lo fa. Numero fra parentesi = la
domanda della ricerca del plugin che chiudono.
- P1 Autofocus: temperatura 1 °C con la sonda, HFR 10 % su 10 senza (doc di N.I.N.A., numeri
  dalla comunita'; oggi HFR spento) (5).
- P2 Dither: ripiego del plugin da 3 a 1, uguale all'Impostazione di AstroLog e a N.I.N.A.
- P3 Margine **25 %** di partenza, uno per tutta l'app, applicato a ogni filtro: l'Exposure
  Throttle di [TS] e' per piano di posa; chi vuole il 20 % lo scrive in Impostazioni.
- P4 Disco pieno: controllo prima e durante, dentro «pronto per la posa» (§7.6) (7).
- P5 Avvio con Start a mano; avvio pianificato di Windows solo nella guida (§7.5) (8).
- P6 Guida accesa nelle campagne AAVSO, spenta nelle visite brevi (§7.4) (10).
- P7 Variabili veloci: tipo «serie» come i transiti (§4) (11).
- P8 Le scelte dell'utente stanno in Impostazioni di AstroLog per postazione e viaggiano nel
  piano; il plugin tiene il ripiego (Marco 9/12: AstroLog governa la sequenza) (12).
- P9 Frame cancellati prima della scansione: provvisorie fino alla scansione (§2).
- P10 Connect e anticondensa sempre; Disconnect acceso di partenza (13).
- P11 Nuvole (D2): si chiude solo se ogni ora rimasta e' `nogo`; `marginal` tiene la pausa,
  perche' il verdetto incerto puo' aprirsi; riapertura dopo 5 min di sicuro.

## 12. Domande a Marco (un giro solo, 9/12/2026)

| # | domanda | risposta di Marco |
|---|---|---|
| D1 | Flat e dark nella chiusura | flat col pannello dei soli set usati, dark dalla libreria (§7.2) |
| D2 | Nuvole a meta' notte | conta il meteo di AstroLog: notte nuvolosa da li' in poi, si chiude alle prime nuvole; altrimenti pausa e ripresa (§7.2) |
| D3 | Centratura fallita | riprova dopo 5 min, poi salta il blocco (§7.3) |
| D4 | Stelle nel crepuscolo | blocchi «stelle» di AstroLog per i progetti con «stelle si'» (§3) |
| D6 | Nuvole senza sensore di sicurezza | decide la previsione: riprese solo nelle ore non `nogo`, pausa col park in mezzo, notte tutta `nogo` non parte (§7.2) |
| D5 | Avvio della routine: evento + scarto o primo oggetto − routine (9) | vince l'evento; si parte dagli oggetti gia' fuori dall'orizzonte, i piu' alti per primi (§5) |

Restano al banco del plugin (0002): fine del blocco nativa (Loop until time) o nostra; ExoPlanets e
Star Sentinel; pausa e ripresa (§7.3) col contenitore interrotto.
