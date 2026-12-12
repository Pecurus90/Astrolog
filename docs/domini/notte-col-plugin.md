# La notte col plugin N.I.N.A. -- contratto

Un documento solo, dal piano all'esecuzione (Marco, 9/12/2026: basta decidere a pezzi). Scritto con
la chat del plugin N.I.N.A. (repository `Astrolog-NINA-plugin`, sua decisione 0011) e corretto dopo
il controllo del 9/12 sera (ricerche del plugin `2026-12-09-fattibilita-notte.md`,
`2026-12-09-scenari-avversari.md`, domande di `docs/progetti/adeguamento-notte-col-plugin.md`).
Vince su ogni altra casa per **chi fa cosa** nella notte; la pagina del Piano della notte resta in
[`piano-della-notte.md`](piano-della-notte.md), il Planner in [`planner.md`](planner.md), che
rimandano qui. `SISTEMA.md` del plugin tiene solo come esegue. Il contratto v1 (nomi inglesi, 44.5)
si adegua a questo documento; fino ad allora i nomi italiani di qui sono aggiunte al v0.

**Fonti**: [M] Marco con la data · [T] tavola · [ADR] · [NINA] doc o sorgente di N.I.N.A. 3.2 (righe
nelle ricerche del plugin) · [TS] Target Scheduler 5.x · [U] usanza della comunita' · [Ded]
deduzione, da provare al banco. **Chi**: AL = AstroLog · PL = plugin · NI = N.I.N.A. · UT = utente.

## 1. Chi fa cosa

| regola | fonte | chi |
|---|---|---|
| AstroLog e' l'hub: progetti, ore, meteo, setup, siti, archivio, **tutti i calcoli** della notte | [M 9/12], 0011 | AL |
| AstroLog governa la sequenza: ore d'avvio e fine, temperature, ordine, apertura e chiusura, nuvole e ripresa | [M 9/12] | AL |
| Il plugin esegue e riferisce; decide da solo solo cio' che sa solo il telescopio: guasti, meteo del momento, filtro che manca, oggetto che non ci sta piu' intero | 0001, 0010 | PL |
| **L'attrezzatura la vede il plugin** in N.I.N.A. e la dichiara ad AstroLog: tetto o cupola, sensore di sicurezza, pannello, rotatore, sonda del fuoco, numeri del flip del profilo. Una casa sola: AstroLog non li chiede all'utente | [Ded] una casa; 0011 | PL |
| L'app non comanda l'hardware: tetto, park e sicurezza passano dalle istruzioni di N.I.N.A. | ADR 0013 | NI |
| Istruzione di N.I.N.A. dove esiste; una del plugin solo se nessuno la fa, col perche' scritto | 0002 rivista | PL |
| Ogni numero del piano ha un ripiego **prudente** nel plugin, fisso e visibile, non modificabile | [Ded]; scenari A9 | PL |
| Il plugin legge, AstroLog non spinge; AstroLog spento: cio' che il plugin manda resta in coda su disco | [M 7/12] | PL |
| Il plugin esegue solo la notte confermata, salvata su disco col suo setup e la sua sera (`night_id` del piano, mai l'ora della conferma). Rete giu': la notte gira lo stesso; **se N.I.N.A. e la sequenza vengono riavviati** riprende dal blocco giusto | 0004; scenari B3, A6 | PL |
| Una notte confermata e' Deep sky **o** Ricerca, mai insieme | 0009; [M 19/10] | AL, PL |
| Un errore di un'istruzione del plugin porta alla chiusura (`ToClosing`), mai `AbortOnError` | 0008 | PL |
| Target Scheduler escluso (troppo complicato): resta il metro di paragone | [M 9/12] | -- |

## 2. Progetti e ore (solo Deep sky)

Nella Ricerca un oggetto nasce e finisce nella sua notte: niente obiettivo, ore, finito [M 9/12].

| regola | fonte | chi |
|---|---|---|
| Progetto: obiettivo in ore **per filtro**, filtri, setup, posa, gain, offset, binning per riga; «stelle si'/no»; dalla prima scansione o creato nel Planner | [M 9/12], ADR 0052, [`planner.md`](planner.md) | AL, UT |
| **Provvisorie** = frame annunciati dal plugin a ogni light salvata | [M 9/12]; Acquired di [TS] | AL |
| **Confermate** = solo dalla scansione: frame rimasti e non scartati | [M 9/12]; Accepted di [TS] | AL |
| Due cifre separate, mai sommate a schermo | [M 9/12] | AL |
| **Margine per gli scarti**: Impostazione in percentuale, una per l'app, su ogni filtro; partenza **25 %** | [M 9/12]; Exposure Throttle 125 % di [TS] | AL, UT |
| **Ore da riprendere** = (obiettivo − confermate) × (1 + margine) − provvisorie delle notti non ancora scansionate, mai sotto zero. Le provvisorie di una notte spariscono quando la scansione la legge, nello stesso passo in cui conferma i frame: un frame non conta due volte. Non (obiettivo − confermate − provvisorie) × (1 + margine): le provvisorie sono i frame ancora a rischio di scarto, e il margine deve coprire proprio loro | [M 9/12]; [Ded]: il margine copre solo i frame non ancora visti dalla scansione; il plugin 12/12: senza scansione e' il throttle di [TS] (Desired × 1,25 − Acquired) | AL |
| Provvisorie mai trovate dalla scansione della loro notte (frame cancellati, cartella fuori) scadono con lei e la pagina le dice «non trovate» | [Ded] | AL |
| Righe «stelle» fuori dalle ore del progetto: non hanno obiettivo | [M 9/12, D4] | AL |
| Ore da riprendere a zero: il progetto esce dalle proposte e la pagina chiede «Segnarlo come finito?» (lo stesso criterio in `planner.md`); se la scansione toglie ore, torna nelle proposte | [M 9/12]; [TS] smette al throttle | AL |
| Il finito lo segna **solo l'utente**; alzare l'obiettivo lo riapre | [M 9/12] | UT |
| Abbinamento frame annunciato <-> file sui campi di `_shot` (`pipeline/fingerprint.py:81`): camera (`INSTRUME`), `DATE-OBS` con le frazioni, `NAXIS1`×`NAXIS2`, `EXPTIME`; senza frazioni nel file la chiave manca e decide il nome del file (senza percorso). L'impronta SHA-256 del file non c'entra. Il filtro viene da `filter` e `row` del frame annunciato | [M 9/12]; `fingerprint.py` | AL |
| Nessun voto automatico dei frame (il grader di [TS]: «inherently problematic», il suo autore) | [TS] | -- |

## 3. La notte Deep sky: composizione

AstroLog propone, l'utente cambia e conferma nel plugin, il plugin esegue [M 9/12; T «Stanotte NINA
v2»]. Regole del piano automatico, conflitti e Luna in [`piano-della-notte.md`](piano-della-notte.md).

| regola | fonte | chi |
|---|---|---|
| Proposte: si chiude stanotte -> ore utili -> ore da riprendere | [M 19/10]; Percent Complete di [TS] | AL |
| **Ordine**: prima gli eventi a ora fissa; all'avvio solo gli oggetti gia' fuori dall'orizzonte, fra questi **chi scende prima**; ogni blocco vicino al suo transito | [M 9/12, D5 rivista]; Setting Soonest di [TS] | AL |
| Un blocco per oggetto (per **pannello**), mai sotto `min_block_s` | Minimum time di [TS] | AL |
| Mosaico: prima il pannello meno avanti; in una notte corta **i pannelli che ci stanno interi**, dal meno avanti | [M 9/12]; Mosaic Completion di [TS] | AL |
| Filtri per fasce della Luna; dentro la fascia il giro dalla riga piu' indietro | [M 7/12]; ADR 0034 | AL |
| **Orizzonte**: AstroLog calcola l'ora del blocco col `.hrz` del sito (44.2): l'oggetto conta da quando passa max(altezza minima, orizzonte). Un oggetto che a meta' notte passa dietro un ostacolo chiude li' il blocco e riprende con un secondo blocco se la finestra dopo e' >= `min_block_s`; una finestra piu' corta non entra, detto nel piano | [M 9/12]; [NINA] Wait until above horizon | AL |
| Rete in N.I.N.A.: `notte.altezza_minima` (Impostazione «Altezza minima, Deep sky», ripiego 30°) e `orizzonte_margine` 0°; l'orizzonte del profilo deve essere quello di AstroLog: il plugin manda percorso e impronta del `.hrz` alla conferma, AstroLog avvisa se diverso | [M 8/12, 9/12] | AL, PL |
| **Bordo alto** (finestra: terrazzo, pompeiana): il sito ha bordo basso e alto per direzione; AstroLog calcola la finestra, N.I.N.A. non lo sa e basta la fine del blocco (§7.3). Passo 44.5.1 | [M 9/12]; nessuna convenzione pubblica | AL |
| Zona del flip = conflitto nel piano; il flip lo fa il trigger di N.I.N.A. coi numeri del profilo, che il plugin manda | [M 7/12]; [NINA] Options › Imaging | AL, NI |
| Piano **statico a blocchi**, la fine del blocco e' un limite rigido; niente ripianificazione dopo ogni frame | [M 19/10]; hard stop di [TS] | AL, PL |
| **Stelle**: blocchi `tipo: stelle` nel crepuscolo, con righe proprie (frame brevi R, G, B) e `dither_ogni` piu' alto; fuori da `min_block_s`; senza obiettivo: giro sulle righe fino a `fine` | [M 9/12, D4]; scenari C9 | AL |
| Flat: nessun blocco; stanno nella chiusura (§7.2) e il loro tempo nel totale | [M 9/12, D1] | AL, PL |
| **Senza sensore di sicurezza**: decide la previsione: blocchi solo nelle ore non `nogo`, tratti `nogo` = blocchi `tipo: pausa_meteo` col park, notte tutta `nogo` senza piano. Con il sensore AstroLog non mette pause | [M 9/12, D6] | AL |
| **Tetto motorizzato senza sensore**: la conferma e' bloccata, salvo la spunta «Apro il tetto senza sensore a mio rischio» | [M 9/12, D6 rivista]; scenari A1 | PL, UT |
| Nessun oggetto fuori in tutta la notte: niente piano, «Nessun progetto alto piu' di {n} gradi stanotte.» e da che notte il primo torna su (dai 12 mesi del Planner); il plugin non apre e non raffredda | [M 9/12] | AL, PL |
| Notte senza buio (evento mancante): nessun piano, mai «nessuna attesa» | scenari A9 | AL |

Ci si scosta da [TS] (dispatch a ogni frame) perche' la Ricerca ha eventi a ora fissa e l'utente
vede e cambia la notte prima che parta [M 9/12]; lo sfasamento lo copre la fine rigida del blocco.

## 4. La notte di Ricerca: composizione

| regola | fonte | chi |
|---|---|---|
| La sera, nella pagina del plugin, l'utente sceglie i tipi (NEO, esopianeti, variabili, campagne, supernove) e aggiunge oggetti a mano | [M 9/12], 0011 | UT |
| «Compila la notte»: il plugin chiede, il backend di AstroLog compone col setup e il sito del profilo attivo (campo, posa, ZP), il plugin mostra, l'utente conferma. Backend spento: niente Ricerca | accordo a tre 9/12 | AL |
| Tipi, fonti, finestre, conflitti: [`piano-della-notte.md`](piano-della-notte.md) *Ricerca*; posa, filtri, binning, frame, cadenza con le formule dell'8/12 (44.6) | [M 7/12, 8/12] | AL |
| **Transito vince sulla campagna**: l'ora fissa resta, la campagna si accorcia alle tacche che cadono fuori | [M 9/12] | AL |
| Senza sensore: nessun oggetto nelle ore `nogo`; i tratti `nogo` sono `pausa_meteo`, che «Astrolog: ricerca» esegue | [M 9/12, D6] | AL, PL |
| Ogni oggetto: `inizio`, `fine`, `fissa`, `prep_s`, `seq_s`, filtri con posa, frame, gain, offset, binning; effemeride per NEO; `cadenza_s` per le campagne (`seq_s` = **una tacca**, <= `cadenza_s`, se no non entra) | piano-della-notte *Tempi* | AL |
| Un oggetto si fa **intero o si salta**: con `fissa` e' intero se copre la finestra, 30 s di tolleranza sull'inizio; una visita parte in ritardo solo se `fine − inizio dei frame >= seq_s`, senza `seq_s` oltre 30 s si salta con un `warning`; una campagna in ritardo fa le tacche intere. Il controllo si ripete dopo la preparazione vera | 0010; `StartGrace` | PL |
| Un oggetto che finirebbe dopo l'inizio della preparazione di uno a ora fissa successivo si salta; dopo un riavvio, uno che ha gia' frame resta «finito» | 0010 | PL |
| Prima di un inizio la montatura insegue senza fermarsi solo per l'ultimo minuto, un frame e 2 min di ricentro e guida | 0010; `ReleaseTime` | PL |
| Il flip nelle serie lo decide AstroLog (Si'/No del setup) | [M 7/12] | AL |
| Transiti e minimi: posa di AstroLog, il plugin la corregge con 2-5 frame di prova sul picco ADU e rimanda `star_test` | [M 7/12]; ExoPlanets | PL |
| Comete: blocco con effemeride (UTC, RA, Dec ogni 10 min), il plugin interpola; Center after drift spento in quei blocchi (lo sostituisce «segui l'oggetto») | [M 7/12]; [Ded] | AL, PL |
| Variabili veloci (cataclismiche, RR Lyrae): `tipo: variabile_veloce`, eseguita come serie | [Ded] periodo di ore | AL, PL |

## 5. Setup, sito, tempi, avvio e fine

| regola | fonte | chi |
|---|---|---|
| **Setup al posto della postazione**: si sceglie una volta nel plugin fra i setup di AstroLog e si salva nel **profilo di N.I.N.A.** (opzioni del plugin per profilo, `Profile.cs:293`); «Setup: {nome}» in testa alla pagina del plugin | [M 9/12] | PL, UT |
| **Sito** accanto al setup nel profilo, fra i siti di AstroLog, partenza il sito di casa; il piano e' per setup, sito e notte (mezzogiorno-mezzogiorno nel fuso del sito) | [M 9/12] | PL, AL |
| Camera cambiata: avviso, non blocco. Alla prima conferma AstroLog salva sul setup driver, larghezza e altezza in pixel e pixel; poi il plugin confronta (risoluzione solo a camera collegata; focale 0 = sconosciuta). Filtri del piano che mancano nella ruota: blocco, come oggi | [M 9/12]; fattibilita' §5.3 | PL |
| Coordinate del profilo lontane dal sito piu' di 0,5°: avviso prima dell'avvio | scenari B1 | PL |
| La chiave e' per installazione del plugin (cartella dei dati), non per profilo; ogni chiamata porta setup e sito | fattibilita' §5.2 | PL |
| Tempi **per setup**; le voci sono i passi della routine accesi (`POST /nina/steps`, con l'attrezzatura vista e i numeri del flip) | [M 9/12] | AL, PL |
| Dopo ogni notte le durate (`POST /nina/night_report`); «misurato: 4 min, ultime 5 notti» accanto al campo = mediana delle righe `ok`; nel piano vale il numero dell'utente | [M 9/12]; accordo 9/12 | AL, UT |
| `prep_s` = somma dei passi «oggetto» accesi (`star_test` solo a ora fissa); `seq_s` = conto del blocco, per una campagna una tacca; la routine d'avvio comprende il raffreddamento, che parte dopo l'attesa | [M 9/12]; fattibilita' D5 | AL |
| **Avvio** = evento (tramonto, civile, nautico, astronomico) + scarto; **fine** = evento (alba astronomica, nautica, civile, levata) + scarto; per setup | [M 9/12] | AL, UT |
| Evento mancante (estate): si scende all'evento che esiste (astronomico -> nautico -> civile -> tramonto o levata), detto; mai una notte senza fine; il plugin non conferma una notte senza `fine` | scenari A9 | AL, PL |
| `notte.fine` cade prima della levata del Sole, con 10 min di margine: per la sorgente «Time» N.I.N.A. cambia giorno alla levata (`TimeProvider.cs:42-48`) | fattibilita' §1.7 | AL |
| Ore in UTC con il fuso del sito; attese e scadenze le esegue il plugin sulla notte confermata (§7.2), mai ore scritte nella sequenza | scenari B2, C3 | AL, PL |
| **Vince l'evento + scarto** (D5). Nessun oggetto fuori all'avvio: l'avvio slitta a (primo oggetto che sale − routine), la routine all'ultimo | [M 9/12, D5] | AL |
| Un oggetto a ora fissa la cui preparazione cade prima dell'avvio non entra: conflitto, l'avvio non si anticipa | [Ded] dalla D5 | AL |
| Ultimo blocco: finisce 2 min prima di `notte.fine`, per salvare l'ultima immagine (~80 s) prima che la notte si chiuda | fattibilita' §4.6 | AL |
| Senza misure: campi vuoti, «nessuna convenzione: scegli tu» | piano-della-notte | UT |

## 6. Il piano che va al plugin

Salvato per setup, sito e notte, con versioni [M 7/12, 9/12]. Lo scrive AstroLog (proposta) o
l'utente dalla pagina del plugin (ordine, righe, fasce, fine di un blocco) [SISTEMA §2.3]. Ogni
scrittura porta `plan_version` su cui si basa e ne crea una nuova con l'origine; base vecchia = 409,
il plugin rilegge e mostra la versione nuova. **Il 409 vale solo per le scritture del piano**: frame
ed eventi si accettano sempre (scenari C4). A notte avviata cio' che N.I.N.A. esegue non si
sostituisce; la pagina dice «letto da N.I.N.A. alle {ora}» e da quale installazione. Tutto arriva
**risolto per la notte**: passi accesi, filtri nelle loro ore, Luna e crepuscolo applicati.

Campi nuovi o spostati (nomi italiani provvisori, aggiunte al v0; inglesi nel v1, 44.5):

| campo | cosa | ripiego del plugin | stato |
|---|---|---|---|
| `night_id`, `setup_id`, `sito_id` | sera della notte (dal piano), setup e sito | nessuna notte | nuovo; sostituisce `postazione` |
| `notte.avvio`, `notte.fine` `{ora_utc, evento, scarto_min}` | §5; `ora_utc` decide, il resto e' il nome mostrato | nessuna notte (mai «nessuna attesa») | nuovo; `fine` sostituisce `buio_fine` |
| `notte.regole.camera` `{temperatura_c, raffredda_min, riscalda_min}` | avvio e chiusura; la temperatura viene dal setup di AstroLog, casa unica | −10 °C · 5 · 10 | dal plugin |
| `notte.regole.fuoco` `{inizio_oggetto, delta_temp_c, hfr_pct, hfr_campioni, hfr_ogni_min}` | autofocus §7.3 | si' · 1 °C · 10 % · 10 · 30 | dal plugin |
| `blocchi[].tipo` | `oggetto`, `stelle`, `pausa_meteo` | `oggetto` | nuovo |
| `blocchi[].righe[]` | solo per `stelle`: righe del blocco | -- | nuovo |
| `blocchi[].tempi.dither_ogni` | trigger Dither after exposures | 1 | esiste; ripiego da 3 a 1 |
| `bersagli[].prep_s`, `.seq_s`, `.fissa`, `.cadenza_s`, `.tipo` | Ricerca §4; tipo `variabile_veloce` | 300 s · 30 s di tolleranza · -- · 120 s | `seq_s`, `variabile_veloce` nuovi |
| `notte.regole.ricentro` `{arcmin, ogni_frame}` | Center after drift | 2′ · 1 | dal plugin |
| `notte.regole.guida` `{ricalibra, ripartenze_max}` | Start guiding; blocco saltato oltre | no · 3 | nuovo |
| `notte.regole.flat` `{quanti, dark_flat}` | flat dei set usati (D1), solo se il plugin vede il pannello | 25 · si' | dal plugin; `pannello` tolto |
| `notte.verdetti[]` `{ora_utc, verdetto}` + `verdetti_calcolati_alle` | `verdict_of(trasparenza)` di `weather/score.py:54`, per le ore delle notti piene (prime 3, [`meteo.md`](meteo.md)) fino a `fine`; `nogo` comprende la pioggia | senza verdetti: col sensore pausa e ripresa; senza sensore niente apertura | nuovo; `notte.meteo[]` del v0 resta |
| `notte.regole.sicurezza` `{riapri_dopo_min, chiusure_ora_max}` | §7.2 | 5 · 3 | nuovo |
| `notte.regole.centratura` `{riprova_min, blocchi_falliti_max}` | D3; avviso e chiusura | 5 · 2 avviso, 3 chiusura | nuovo |
| `notte.regole.flip.durante_serie` | serie della Ricerca | si' | deciso [M 7/12] |
| `notte.regole.disconnetti` | Disconnect a fine notte | si' | nuovo |
| `righe[].binning`; Ricerca `{filter, exposure_s, frames, gain, offset, binning}` | posa | 1; gain e offset del profilo | v1 concordato |
| `notte.altezza_minima`, `notte.orizzonte_margine`, `min_block_s` | rete, blocco minimo | 30° · 0° · 3600 s | esistono |

Ripieghi: un posto solo nel plugin (`Fallbacks`), visibili e non modificabili; ogni opzione
numerica del plugin di oggi (`Cool*`, `Warm*`, `Focus*`, `DriftArcmin`, `FlatFrames`, `DarkFlats`,
`Fallback*`) esce dalle opzioni. Restano opzioni locali del plugin, per profilo: setup e sito,
cartella della Ricerca, mappa dei filtri, prova sulla stella, soglie di «segui l'oggetto» e del
controllo nuvole, uscite dello switch, archivio; l'attrezzatura la legge da N.I.N.A. e la dichiara.

## 7. Le sequenze in N.I.N.A.

Il plugin le costruisce («Crea sequenza di base»); chi ha la sua sequenza ci trascina il
contenitore «Astrolog: notte» o «Astrolog: ricerca», anche dentro un gruppo dei Targets (il
contenitore cerca l'oggetto risalendo: oggi `PlaceProblem` lo rifiuta, si allarga). Sigle: **N**
istruzione di N.I.N.A. · **Nostra** del plugin, col perche' · CoE continua · Alla-fine vai alla
chiusura · Salta-set salta il gruppo · ×3 tre tentativi (N.I.N.A. li ripete subito, senza pausa).

### 7.1 Regole per ogni passo

- **Solo l'attrezzatura che il plugin vede in N.I.N.A.**; la checklist di N.I.N.A. compare a ogni
  avvio a mano quando i dispositivi si collegano dentro la sequenza: la guida dice «OK se mancano
  solo i collegamenti» (`Sequencer.cs:98-122`).
- La chiusura dell'utente deve avere Park, e Close shutter col tetto: se no un problema nella
  checklist e la notte non parte (scenari A10).
- Gli spazi dell'utente («Prima di ogni oggetto», «Dopo ogni giro», «Dopo ogni oggetto»)
  sostituiscono i passi del plugin dello stesso spazio; flip, dither, ricentro e fuoco si
  aggiungono solo se la sequenza dell'utente non li ha.
- Connect sempre; anticondensa solo se la camera collegata la dichiara alla creazione
  (`HasDewHeater`), se no la pagina dice «Collega la camera e ricrea la sequenza».
- Un evento d'allarme parte **una volta per tipo e per notte**, anche se il passo rigira.

### 7.2 Avvio e chiusura (uguali per Deep sky e Ricerca)

```
Start   C'e' una notte da fare? · Connect per dispositivo · Avvio riuscito? · Attendi l'avvio ·
        Dew heater · Cool camera · uscite dello switch accese
Targets «Notte» (condizione Nostra: notte in corso e c'e' da fare)
          «Acquisizione» (Loop while safe): Attendi il sicuro continuo · Open shutter · Unpark ·
                         Tracking · Dome sync · Open cover · Astrolog: notte | ricerca
          «Non sicuro»: Stop guiding · Close cover · [Chiusura] · Connect del sensore ·
                        La notte e' ancora buona?
End     Connect · Stop guiding · Close cover · [Chiusura] · Park dome ·
        [Prova della ruota · Prova del pannello · Flat dei set usati] · luce spenta ·
        Warm · Dew off · uscite spente · Chiusura confermata? · Disconnect
[Chiusura] = Park ×3 CoE · Controllo del park · Close shutter · Controllo del tetto chiuso
```

`[...]` = sottogruppo: un Salta-set fallito salta il resto del sottogruppo. [Chiusura] uguale in fine,
«Non sicuro» e `pausa_meteo`; Park CoE perche' `ParkScope` va in errore su «non parcheggiato»
(`ParkScope.cs:68`) e il controllo non partirebbe. Nostre senza prefisso = «Astrolog: ...».

| passo | perche' / fonte | se fallisce |
|---|---|---|
| C'e' una notte da fare? (Nostra) | riavvio dopo l'alba, notte finita, di un'altra sera, chiusa per meteo (registri): N.I.N.A. aspetterebbe l'avvio di domani col tetto com'e' | va subito alla chiusura con un evento (scenari A11, C8) |
| Connect, uno per dispositivo | riprende un pezzo caduto [U] | camera e montatura ×3, poi «Avvio riuscito?»; gli altri ×3 CoE |
| Avvio riuscito? (Nostra) | Alla-fine dallo Start non ferma i Targets (`ToClosing` si') | chiusura con evento (scenari A8) |
| Attendi l'avvio (Nostra) | legge `notte.avvio.ora_utc` dalla notte confermata: Wait for time scrive H:M nella sequenza e cambia giorno alla levata | -- |
| Cool camera dopo l'attesa | si raffredda di notte [U] Marco, Patriot Astro | CoE, evento |
| «Notte»: condizione Nostra | legge `notte.fine` e «c'e' da fare» dalla notte confermata (falsa senza notte); sostituisce Loop until time. Le condizioni dei padri valgono per ogni passo sotto | -- |
| Attendi il sicuro continuo (Nostra), in testa ad «Acquisizione» | `riapri_dopo_min` di sicuro senza interruzioni, ripartendo da zero a ogni «non sicuro», al massimo fino a `fine`; non aspetta alla prima apertura se la notte parte sicura. Loop while unsafe esce al primo istante sicuro e annullerebbe una chiusura a meta' | -- |
| Open shutter, Unpark, Open cover | ottica chiusa = notte inutile | ×3 Alla-fine |
| Rete del Sole [NINA] Sun altitude < −6° sul gruppo che apre | un piano sbagliato non apre col Sole alto | -- |
| Close cover **prima** del park | ottica coperta anche se il park fallisce [Ded]; Marco lo fa gia' | ×3 CoE |
| Controllo del park (Nostra, Salta-set), dopo il park | legge `AtPark`: il driver puo' dire «parcheggiato» senza esserlo | non parcheggiata: **ferma l'inseguimento**, evento urgente, salta Close shutter (0008, scenari A4) |
| Controllo del tetto chiuso (Nostra), dopo Close shutter | col tetto, `ShutterStatus = Closed`: nessuno guarda il tetto | evento urgente (scenari A5) |
| Chiusura confermata? (Nostra) | legge l'esito dei due controlli della notte | park o tetto falliti: Disconnect saltato |
| Connect del sensore ×3 CoE (in «Non sicuro») | sensore scollegato = non sicuro tutta la notte | evento «sensore scollegato», distinto da «non sicuro» (B10) |
| La notte e' ancora buona? (Nostra) | se da adesso (ora in corso compresa) a `fine` ogni verdetto e' `nogo`, va alla chiusura e scrive «chiusa per meteo» nei registri; se no aspetta 60 s e il gruppo rigira | -- |
| Prova della ruota, prova del pannello (Nostre) | ruota ferma o pannello muto = flat sbagliati, salvati come buoni | il sottogruppo dei flat salta, evento (scenari C1) |
| Flat dei set usati (Nostra) | la chiusura si costruisce prima della notte e non sa i set: li legge dai registri a fine notte e crea al volo Trained flat × `quanti` e Trained dark flat per **set usato** (filtro + gain + offset + binning, come [TS]); set senza tempo addestrato saltato con evento; `KeepPanelClosed` acceso; set gia' fatti prima di un riavvio saltati | CoE |
| Warm camera | 10 min [U] Marco | ×2 CoE |
| Disconnect | solo dietro «Chiusura confermata?»: dopo un park fallito la montatura resterebbe senza rimedio | -- |

Niente flat di cielo e niente dark nella notte: dark dalla libreria dell'utente [M 9/12, D1]. Il
dark-flat in 3.2 si salva `IMAGETYP = DARK`: la scansione lo vede come un dark corto [NINA]. Senza
pannello la chiusura non fa flat.

**Nuvole col sensore** [M 9/12, D2: «si chiude dal momento che arrivano le prime nuvole»]: al primo
«non sicuro» Loop while safe interrompe «Acquisizione» e «Non sicuro» chiude **fino in fondo**
(nessuna condizione la interrompe); «La notte e' ancora buona?» guarda `notte.verdetti[]`: tutte
le ore rimaste `nogo` = la notte **finisce** (Marco sceglie il rischio); altrimenti si riapre dopo
`riapri_dopo_min` di sicuro continuo. A chiudere e' sempre il sensore; la previsione decide solo se
aspettare. Piu' di `chiusure_ora_max` chiusure in un'ora: evento (il ritardo per le nuvole sta nel
driver del sensore, mai per la pioggia: guida).

**Verdetti vecchi**: portano `verdetti_calcolati_alle`; il plugin li rilegge ogni ora se AstroLog
risponde, **solo per chiudere prima**: mai per aprire prima del piano (scenari A1, B11).

**Senza sensore** [M 9/12, D6: «senza sensori meteo le nuvole sono ambigue»]: decide la previsione,
gia' nel piano. Spariscono Loop while safe, «Attendi il sicuro continuo» e «Non sicuro» (per
N.I.N.A. un sensore assente non e' mai sicuro, `SafetyMonitorCondition.cs:94`); l'apertura sta in
testa al primo blocco di ripresa, dietro «L'ora di adesso non e' `nogo`?» (Nostra), mai
nell'avvio: un riavvio in un'ora `nogo` non apre (scenari A2). **I verdetti riletti li usano**
«pronto per la posa» e l'inizio di ogni blocco: ora in corso `nogo` = chiusura e «chiusa per
meteo», anche se il piano vecchio non aveva una pausa li'. Il blocco `pausa_meteo` (Deep sky e
Ricerca) fa Stop guiding, Close cover, [Chiusura], attende, poi riapre e sparcheggia da se'; dentro
la pausa sono spenti controllo del tetto, «pronto per la posa», `min_block_s` e «intero o si
salta» (scenari B5, fattibilita' D6).
Notte tutta `nogo`: niente piano, il plugin non apre e non raffredda. Il controllo nuvole del plugin
non chiude. Col tetto motorizzato serve la spunta «a mio rischio» (§3). Avvisi «sessione
avviata/conclusa»: li da' AstroLog dagli eventi del plugin.

### 7.3 Deep sky: un blocco per oggetto

**Trigger del blocco** (solo se l'utente non ne ha uno uguale):

| trigger | fonte, numeri | chi |
|---|---|---|
| Meridian flip | [NINA], numeri del profilo | NI |
| Astrolog: controllo del lato (Nostra) | il flip di 3.2 dice «riuscito» anche quando fallisce: lato sbagliato = chiusura, lato ignoto = solo avviso (0008) | PL |
| Center after drift + Restore guiding | 2′ ogni frame [U] 1-3′; spento nei blocchi con effemeride | NI |
| Dither after exposures | `dither_ogni`; default [NINA] 1 | NI |
| AF after temperature change | **con la sonda** (temperatura del focheggiatore non NaN): 1 °C [U] 1-2 °C | NI |
| AF after HFR increase | **senza la sonda**: 10 % su 10 frame [U]; mai mentre il controllo nuvole scarta, al massimo uno ogni `hfr_ogni_min` (scenari B8): il nativo non ha questi limiti, serve un trigger Nostro | PL |
| Reconnect (focheggiatore, guida, ruota; camera al download fallito; montatura e sensore) | [U] Marco, comunita'; il plugin sceglie al banco fra trigger e Connect in «pronto per la posa» | NI, PL |
| Astrolog: controllo nuvole, controllo del tetto, pronto per la posa (Nostre) | nessuna voce di N.I.N.A. legge le stelle o il tetto; Switch filter rende il filtro vecchio senza errore; disco §7.6 | PL |

**Passi del blocco**:

| # | passo | parametri | se fallisce |
|---|---|---|---|
| 1 | Astrolog: attendi l'inizio (Nostra), montatura ferma oltre 1 min | `inizio`, `fine`, `min_block_s` | sotto `min_block_s`: saltato (0010) |
| 2 | Attendi l'oggetto: Stop guiding, tracking fermo, Wait for altitude, Wait until above horizon (N), con scadenza `fine` | rete del bordo basso | mai salito: saltato |
| 3 | Centra e riprendi, una volta, entro la fine (Nostra: Loop until time scarta il giro intero) | `fine` | -- |
| 3a | Center (o Center and rotate) (N) + **Astrolog: riprova la centratura** (Nostra, stesso gruppo): solo se il Center e' fallito aspetta `riprova_min` e ricentra; fallito di nuovo, Salta-set | coordinate, rotazione; tentativi del profilo (10 × 2 min; la guida consiglia 3-5) | blocco saltato [M 9/12, D3]; dopo `blocchi_falliti_max` blocchi di fila evento «cielo velato?», dopo 3 chiusura (scenari B7) |
| 3b | «Prima di ogni oggetto» dell'utente, altrimenti Run autofocus (N) | `fuoco.inizio_oggetto` | ×2 CoE |
| 3c | Start guiding (N) | `guida.ricalibra` | ×3 CoE; oltre `ripartenze_max` nel blocco: blocco saltato, evento (scenari B9) |
| 4 | Giro finche' il progetto ne ha bisogno e fino alla fine | ore da riprendere, `fine` | -- |
| 4a | Astrolog: prossimo filtro (Nostra: dalle ore e dalle fasce; Smart exposure ha il filtro fisso) | `righe[]` | Alla-fine |
| 4b | Loop N × Take exposure LIGHT (N) | dal 4a | CoE; download fallito: riconnessione |
| 4c, 5 | «Dopo ogni giro», «Dopo ogni oggetto» dell'utente | -- | -- |
| -- | Cometa: posizione di adesso + segui l'oggetto (Nostre) | punti ogni 10 min, 2′ | -- |

**Fine del blocco**: nessun frame parte se finirebbe dopo `fine`; il blocco aspetta l'ultima
immagine salvata (~80 s). Con il bordo alto inizio e fine li decide **solo l'ora del piano**: per
N.I.N.A. un oggetto dietro la pompeiana e' gia' «su»; il plugin non anticipa. Il contenitore
interrotto dalla sicurezza rifa' il blocco interrotto con le regole della 0010 [Ded, banco].

### 7.4 Ricerca: un blocco per oggetto

**Preparazione**, da `inizio − prep_s`: attendi l'inizio · posizione di adesso (con effemeride) ·
Center con la riprova (D3; un Center fallito salta l'oggetto, perche' `riprova_min` supera
`prep_s`, e non conta in `blocchi_falliti_max`) · Astrolog: cambia filtro e controlla · Run autofocus e Start guiding
secondo le regole; attese con scadenza `fine`. Trigger: flip, controllo del lato, riconnessioni,
tetto, pronto per la posa; niente Center after drift, controllo nuvole, fuoco o dither. Nelle serie
niente dither, autofocus ne' cambi filtro.

| tipo | dopo la preparazione | guida | dither | trigger utente | flip |
|---|---|---|---|---|---|
| transito, minimo, variabile veloce | «Serie fotometrica» (Nostra): posa dalla stella · attendi l'inizio · Take exposure fino a `fine` | si' | no | spenti | `durante_serie` |
| NEO | attendi l'inizio · Loop N × Take exposure · segui l'oggetto | si' | si' | accesi | trigger |
| campagna AAVSO | per tacca: filtro + Loop N; attendi la tacca dopo, fermando la guida nelle attese lunghe; fuoco a temperatura acceso | si' | no | accesi | trigger |
| variabile, supernova | per filtro: cambia e controlla + Loop N | no | no | accesi | trigger |

Il contenitore «Astrolog: ricerca» salva nella cartella della Ricerca e la rimette dopo l'ultima
immagine: quei frame non finiscono nell'archivio (`ResearchFolderWarning`).

### 7.5 Avvio automatico, sorveglianza

- L'utente preme Start. La guida spiega l'Utilita' di pianificazione di Windows (`NINA.exe -s
  file.json -r`, salta la checklist): con attese Nostre lo stesso file vale ogni sera.
- **Battito**: il plugin manda ad AstroLog un segno ogni 2 min da un thread fuori dalla sequenza;
  AstroLog avvisa se manca a notte in corso, o se a `fine` + 30 min non e' arrivata la «fine» con
  park e tetto confermati (scenari A6).
- **Cane da guardia** nel plugin, fuori dalla sequenza: dopo `fine` + 30 min con tetto aperto o
  montatura non parcheggiata, evento urgente (copre la sequenza appesa, non N.I.N.A. morto).
- Eventi urgenti in testa alla coda, mai scartati per un 4xx; AstroLog che non risponde prima
  dell'avvio: «Stanotte nessun avviso a distanza.» (scenari A7).
- La guida dice cio' che nessun software copre: limiti della montatura, interblocco e watchdog del
  tetto, gruppo di continuita', aggiornamenti di Windows.

### 7.6 Disco pieno

Nessuna istruzione nativa. Il plugin controlla prima dell'avvio e in «pronto per la posa» la
cartella delle immagini, quella della Ricerca e i dati del plugin (in rete: spazio del volume):
avviso sotto la stima della notte (frame del piano × dimensione di un frame), chiusura sotto lo
spazio di 3 frame [Ded].

## 8. Cosa torna ad AstroLog

Mai le immagini. Il plugin manda, con la coda su disco se AstroLog e' spento; ogni chiamata porta
setup e sito:

| cosa | rotta (nome nel v1) | quando | serve a |
|---|---|---|---|
| ogni light: `id` (uuid: non conta due volte), `type: "LIGHT"`, `start_utc` (`DATE-OBS`), `mid_utc`, `exposure_s`, `filter`, `row`, `gain`, `offset`, `binning`, `hfr_px`, `stars`, `guide_rms_arcsec`, `camera`, `width_px`, `height_px`, `file_name` (senza percorso), `target_key` e `block_id` (dati dal piano), `plan_version` | `/pose` nel v0, `/nina/exposures` nel v1 | a ogni light | provvisorie, abbinamento |
| rotazione dopo un platesolve | `/nina/rotation` | primo solve dell'oggetto | «Rotazione della camera» |
| eventi: avvio, cambio, saltato e perche', `warning` con `code`, errori, flip, fine con park e tetto, «chiusa per meteo», urgenti | `/nina/events` | quando succede | diario, avvisi, Torre |
| `star_test` | `/nina/events` | dopo la prova | ZP della Ricerca (44.6) |
| passi accesi, attrezzatura vista, numeri del flip, `.hrz` (percorso e impronta) | `/nina/steps` | alla conferma e quando cambiano | tempi §5, avvisi |
| durate dei passi | `/nina/night_report` | dopo la chiusura | misurato §5 |
| battito | `/nina/heartbeat` | ogni 2 min | §7.5 |
| punto dell'orizzonte: `{alt_deg, az_deg, bordo: basso/alto, ora_utc}` | rotta nuova (44.5.1) | a ogni «Segna bordo basso/alto» | finestra del sito |
| stato dal vivo, miniatura | `/nina/status`, `/nina/thumbnail` | piu' avanti | Torre (44.7) |

Flat: non si mandano, li trova la scansione [M 9/12]. Un punto dell'orizzonte vale solo dopo
platesolve e sync (la pagina del plugin mostra l'ora dell'ultimo sync).

## 9. Cosa non fa nessuno dei due

- Analisi scientifica: curve di luce, tempi dei transiti, astrometria, rapporti ADES e AAVSO [M 7/12].
- Voto automatico dei frame (§2). Ripianificazione dopo ogni frame (§3).
- Eventi fuori dalla notte di N.I.N.A. (ISS, eclissi, occultazioni): solo informazione [M 7/12];
  Sistema solare a video: da decidere di nuovo con Marco (7/12/2026).
- Gestione dei file di calibrazione: AstroLog non li abbina ne' li tiene.

## 10. Dove ci si scosta e dove si torna alla convenzione

| punto | oggi | convenzione | qui |
|---|---|---|---|
| raffreddamento | plugin: prima dell'attesa | dopo [U] Patriot, astrotaca, Marco | si torna |
| coperchio | plugin: dopo il park | -- | prima del park, come Marco |
| dither | ripiego 3, istruzione dopo ogni giro | trigger, default 1 [NINA] | si torna |
| ricentro e fuoco | trigger sempre, anche doppi | aggiunti se l'utente non li ha [NINA] | si torna |
| ore fatte | -- | Acquired / Accepted, throttle 125 % [TS] | provvisorie / confermate, margine 25 % |
| progetto finito | -- | automatico al 100 % [TS] | lo segna l'utente [M 9/12]: piu' prudente |
| composizione | -- | dispatch a ogni frame [TS] | piano statico a blocchi [M 19/10] |
| avvio e fine | sorgenti del cielo di N.I.N.A. | sorgenti con `MinutesOffset` [NINA] | ora di AstroLog, attese Nostre: un calcolo, sul sito, valido ogni sera |
| attesa di riapertura | -- | Loop while unsafe [NINA], template | sicuro continuo Nostro: la chiusura non si interrompe |
| flat per set | filtri del piano | set = filtro + gain + offset + binning [TS] | set usati davvero (D1) |

## 11. Proposte di Claude, mostrate a Marco il 9/12/2026

Soglie e metodo li decide Claude (CLAUDE.md, principio 2); qui perche' Marco le veda: valgono
finche' non le cambia. P1 Autofocus 1 °C con la sonda, HFR 10 % su 10 senza, al massimo uno ogni
30 min · P2 Dither 1 · P3 Margine 25 %, uno per l'app · P4 Disco: prima e durante, tutte le
cartelle · P5 Start a mano, avvio di Windows nella guida · P6 Guida nelle campagne · P7 Variabili
veloci come serie · P8 Scelte in AstroLog per setup, ripiego prudente nel plugin · P9 Provvisorie
fino alla scansione della loro notte, poi «non trovate» · P10 Connect sempre, Disconnect solo con
park e tetto confermati · P11 Riapertura dopo 5 min di sicuro continuo, oltre 3 chiusure in
un'ora un evento · P12 Centratura: 2 blocchi falliti di fila «cielo velato?», 3 la notte chiude ·
P13 Guida persa oltre 3 ripartenze: blocco saltato (frame mossi = ore false) · P14 Battito ogni
2 min, cane da guardia a `fine` + 30 min · P15 Tempi per setup, non per sito.

## 12. Decisioni di Marco (9/12/2026, due giri)

| # | domanda | risposta |
|---|---|---|
| D1 | Flat e dark nella chiusura | flat col pannello dei soli set usati, dark dalla libreria (§7.2) |
| D2 | Nuvole a meta' notte | col sensore: se tutte le ore rimaste sono `nogo` la notte finisce, se no pausa e ripresa (§7.2) |
| D3 | Centratura fallita | riprova dopo 5 min, poi salta il blocco (§7.3) |
| D4 | Stelle nel crepuscolo | blocchi «stelle» per i progetti con «stelle si'» (§3) |
| D5 | Avvio | vince evento + scarto; all'avvio solo gli oggetti gia' fuori, chi scende prima (§3, §5) |
| D6 | Nuvole senza sensore | decide la previsione (§7.2); tetto motorizzato senza sensore: conferma bloccata salvo «a mio rischio» (§3) |
| D7 | Postazione | sostituita dal setup, salvato nel profilo di N.I.N.A., col sito accanto (§5) |
| D8 | Orizzonte | bordo basso e alto, misurati col telescopio (§3, §8; passo 44.5.1) |
| D9 | Mosaico in notte corta; Ricerca | pannelli che ci stanno interi; il transito vince sulla campagna (§3, §4) |

## 13. Al banco del plugin (0002)

Contenitore in un gruppo, col flip (B4) · chiusura e sicuro continuo con un sensore che sfarfalla
(A3) · Connect della montatura fallito nell'avvio (A8) · trigger HFR dopo un AF fallito (B8) · blocco
interrotto dalla sicurezza · trigger dell'utente salvati · HFR nella cronologia · ExoPlanets, Star Sentinel.
