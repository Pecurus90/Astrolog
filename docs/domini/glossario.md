# Glossario -- una parola per cosa, in due lingue

Le parole a schermo le ha scelte Marco, una per una (settembre 2026). Il nome nel **codice**
e' inglese, il nome che **l'utente legge** e' italiano, e ogni cosa ne ha **uno solo** di
ciascuno. Un identificatore nuovo che non sta qui, o che chiama con un altro nome una cosa
che qui c'e', e' un rosso per il revisore. Nei documenti si usano le stesse parole -- **tranne
dove una parola e' di dominio e non di schermo**, e allora la colonna *non si dice* non la
nomina: una riga di `pipeline_scans` a schermo e' **una scansione**, ma nel codice e nei contratti si chiama
**ricevuta**, cioe' cio' che resta di una corsa. Le
traduzioni nelle altre lingue attive le tiene il file comune di traduzione del frontend,
che il `traduttore` legge per primo. Una parola a schermo per una cosa e vietata per un'altra
porta la sua nota fra parentesi, e «pose» non compare nei testi: lo controlla `tools/glossario.py`.
La colonna **casa** dice la sola funzione che calcola una grandezza (`--` per cio' che non si
calcola): chi altro la mostra la legge, e chi la ricalcola entra nell'elenco di `tools/ordine.py`
(strumento `grandezze`, piano 44.3.2.2.2).

**Restano in inglese**, come nell'uso italiano dei forum (Marco, 19/10/2026): seeing, dithering,
drizzle, bin, barlow, plate solving, light, flat, dark, bias, frame, FWHM, HFD, SQM, tilt,
backfocus, setup, Deep sky.

## Cio' che c'e' nell'archivio

| cosa e' | nel codice | a schermo (it) | non si dice | casa |
|---|---|---|---|---|
| un file di ripresa letto dalle cartelle: un light, o un file che non dice che tipo e' finche' non lo dici tu | `frame` | frame | posa (e' il tempo, `exposure_s`; al plurale «pose» sono frame: «Pose», titolo della carta del Planner, sono i frame da fare, Marco 8/12/2026), scatto, sub, immagine, esposizione | -- |
| cio' che identifica un frame per sempre. Nella pipeline nuova (ADR 0030) viene dall'header: camera, inizio posa alla frazione di secondo, dimensioni ed esposizione, e i pixel dal centro solo se questi mancano; una copia `.fz` e una riscritta sono lo stesso frame. La spina la legge da `pipeline_frames.fingerprint` per `frames.id` (passo 40.9) | `fingerprint` | impronta | hash, checksum, firma (e' `signature` (`spine/signature.py`)) | -- |
| il tempo di un frame, in secondi: «posa 300 s» (Marco, 19/10/2026, uso dei forum italiani; «posa» anche nelle regole dei gruppi, Marco, 11/12/2026, #141) | `exposure_s` | posa | esposizione, durata (resta per cio' che non e' un frame: la durata minima sopra l'altezza nel Planner), tempo di posa | -- |
| la somma del tempo dei frame -- di un oggetto, di un mosaico -- in secondi. Le copie riscritte non contano, e un frame che non dice il tempo **non vale zero**: resta fuori dalla somma e si conta in `untimed`. Se **nessun** frame lo dice, a schermo le ore non compaiono affatto: restano i frame senza durata | `integration_s` | Integrazione nei titoli, ore nel numero («12 h») (Marco, 19/10/2026, uso dei forum italiani) | tempo totale, somma, esposizione, 0 h (per un tempo che non si sa) | `astrolog.spine.counts.counts_on` |
| quanti frame, fra quelli contati, non dicono il loro tempo: viaggia accanto alle ore perche' "non lo sappiamo" e "zero ore" non sono la stessa cosa. Zero secondi invece e' una misura, e non si conta qui | `untimed` | senza durata | senza tempo, a zero, mancante, nullo, vuoto | `astrolog.spine.counts.counts_on` |
| un dark, flat, bias o dark-flat: riconosciuto e contato, non catalogato | `calibration_frame` | file di calibrazione | calibrazioni, master | -- |
| una volta che l'app ha letto una cartella, con cosa e' entrato, cosa e' rimasto fuori e quanto e' durata: resta, e si rilegge dopo | ricevuta (`pipeline_scans`) | scansione | lettura, corsa, passata, sessione (e' `session`) | -- |
| un file che la scansione non ha letto, col suo motivo: il sistema non lo apre (`file_unreadable`), non e' un FITS (`header_unreadable`), il nome non si puo' scrivere (`name_not_utf8`), un guasto che nessuno aspettava (`internal_error`) | `errors_detail` | file non leggibile | file non letto, errore, fallito, scartato | -- |
| quanti file la scansione ha saltato, per motivo: calibrazione (`calibration`), somma di frame (`stack`), ancora in scrittura (`still_writing`) | `skipped_by_reason` | saltati (DECISIONI v63 2.10: «scartare» vale solo per la Selezione dei frame) | esclusi, scartati, ignorati | -- |
| il frame a pixel interi che un programma ha riscritto accanto al suo originale (`SWMODIFY`, `CALSTAT`; lo scanner salta gia' i pixel in virgola mobile, `PROGRAM` e gli integrati, `STACKCNT`/`NCOMBINE`/`SNAPSHOT` oltre 1): entra, resta in archivio con le sue posizioni, ma le sue ore le conta l'originale. Non e' il duplicato di una scansione, qui sotto | `copy_of` | copia | doppione, duplicato (e' `duplicates` (`pipeline_scans`)), gemello | -- |
| lo stesso file trovato dalla scansione in un'altra posizione: stessa impronta, quindi un frame solo con due posizioni. La scansione lo conta nella sua riga; non e' una copia riscritta da un programma (`copy_of`) | `duplicates` (`pipeline_scans`) | duplicato | doppione, copia (e' `copy_of`) | -- |
| cio' che un file dichiara di se': che e' stato calibrato, o che nomina due programmi diversi (uno lo ha scritto, l'altro lo ha ripreso). Non dice **chi**, e da solo non toglie niente: sceglie l'originale fra due copie, e il calibrato pesa piu' del riscritto | `rewrite_mark` | (non a schermo) | flag, elaborato, processato | -- |
| un frame che una regola fra frame propone di lasciare fuori dal suo gruppo: stelle allungate rispetto al setup (`eccentricity`) o segnale basso, nuvole o cielo basso (`low_signal`), uno solo per frame; la regola che ne proporrebbe oltre un terzo tace e lo dice del gruppo (`pipeline_group_notes`). Non toglie niente: propone; la Selezione dei frame lo mostra, ma da scartare lo fanno solo le sue soglie, la formula o la mano | `pipeline_frame_suggestions` | suggerimento di scarto | flag, bocciato, scartato (e' `selection_verdicts`: «da scartare») | -- |
| i due gesti della Selezione dei frame (`docs/domini/selezione.md`) sul frame, che vincono sempre sulle soglie e restano dopo ogni scansione: una dichiarazione sull'impronta | `choice` (`discard`, `keep`) | Scarta, Tieni; «tenuto a mano» | escludi, rifiuta, boccia, flag | -- |
| lo stato che le soglie, la formula o la mano danno al frame nella Selezione, scritto da chi scrive con la regola che l'ha segnato; il frame resta dov'e' finche' non si sposta | `selection_verdicts` | da scartare (DECISIONI v63 2.10) | scartato (e' «in scartate»), bocciato, escluso, flag | -- |
| il frame che la Selezione ha spostato nella cartella `scartate` della sua radice, con lo stesso percorso: esce da ore e conteggi, e «Riporta indietro» lo rimette (Marco, 1/12/2026) | `selection_moves` | in «scartate» | scartato, nel cestino, eliminato (e' quando il file non c'e' piu') | -- |
| cio' che l'header di un frame lascia da chiedere in Da confermare: la camera non c'e' (`night_rig.asks_camera`), il filtro non dice niente (`unfiltered.says_no_filter`), e se nomina l'ottica (`header_asks.names_the_optics`: allora sull'ottica non si chiede). Dipende solo dal grezzo e dal vocabolario: lo scrive `scan`, una volta | `asks_camera`, `asks_filter`, `names_optics` (`spine/header_asks.py`) | (non a schermo) | verdetto (e' `verdict` (`go`, `marginal`, `nogo`)), flag | -- |
| l'immagine elaborata che l'utente carica a mano | `final_photo` | foto finale | immagine finale, elaborata, master | -- |
| il frame scelto dall'app per farne la miniatura di un oggetto | `preview` | anteprima | miglior frame, miniatura | -- |
| l'insieme di tutto cio' che l'app sa; anche la pagina degli oggetti | `archive` | archivio / Archivio | libreria, catalogo, raccolta | -- |
| una cartella di FITS indicata dall'utente (puo' averne piu' d'una) | `folder` | cartella | libreria, sorgente, radice | -- |
| da mezzogiorno a mezzogiorno nel fuso del sito, con un sito | `night` | notte | serata, sessione (e' `session`), uscita | -- |
| oggetto x notte x setup | `session` | sessione | notte (e' `night`), serata, ripresa | -- |
| il posto da cui si osserva | `site` | sito | postazione (e' `station`), luogo (e' il risultato di una ricerca, `place`), localita' | -- |
| le coordinate che l'header porta, arrotondate al chilometro: sono cio' su cui l'app chiede quando non tornano con nessuno dei siti dichiarati. Un **sito** lo dichiara l'utente, le **coordinate** le dice il file | `coordinates` | coordinate | sito (e' `site`), posto, postazione (e' `station`) | -- |
| una montatura in campo in una notte: parola superata, la notte col plugin e' per **setup** e sito (Marco, 9/12/2026, [`notte-col-plugin.md`](notte-col-plugin.md) §5); resta nei testi vecchi | `station` | postazione | sito (e' `site`) | -- |
| il fuso orario del sito, ricavato dalle sue coordinate | `timezone` | fuso | zona, orario | -- |
| l'ora che il file dice, UTC come vuole lo standard FITS: e' l'istante su cui la posa conta | `date_obs` | ora della posa | ora vera, ora corretta | -- |
| quanto e' scuro il cielo di un sito, in magnitudini per arcosecondo quadrato: e' la misura | `sky_sqm` | luminosita' del cielo | brillanza | -- |
| la luminosita' del cielo misurata su un frame mono col filtro L o a colori (ADR 0022): a schermo "SQM 19.2" (Marco, 18/10/2026) | `sqm` (su `pipeline_sqm`) | SQM | brillanza, fondo in magnitudini | `astrolog.pipeline.sqm_measure.sqm_root` |
| il livello in ADU di un frame senza luce, per camera e offset, che lo SQM toglie al cielo (ADR 0021) | `bias_adu` (`pipeline_camera_bias`) | bias della camera | pedestal, offset | -- |
| la classe di cielo da 1 a 9, ricavata dalla luminosita': si mostra col numero misurato accanto, **tranne in due posti** -- il primo avvio, dove si sceglie e non c'e' ancora niente da dichiarare, e il piede della barra, dove sono 227px e la classe e' un promemoria di dov'e' puntata l'app. La scala dove si sceglie si intitola "Bortle" ("Bortle, da 1 a 9" per chi ascolta; Marco, 17/10/2026) | `bortle` | Bortle | classe, qualita' del cielo, scala di Bortle | -- |
| come si sa la luminosita' di un sito: misurata, chiesta al servizio, scelta sulla scala | `sky_source` | (una frase tradotta) | fonte, origine | -- |
| l'altezza del sito sul livello del mare; assente vuol dire "non fornita", mai zero | `elevation_m` | altitudine | quota, altezza | -- |
| come si sa l'altitudine di un sito: scritta da chi c'e' stato, o chiesta al servizio | `elevation_source` | (una frase tradotta) | fonte, origine | -- |
| il sito da cui si osserva di solito: e' lui a dare il fuso alle notti. Uno solo | `is_default` | sito predefinito | sito di casa, principale, attivo (e' `kp_level`) | -- |
| le domande del primo avvio (come mi chiamo, da dove osservo, che tema voglio, dove stanno i file, la chiave Meteoblue facoltativa). Finito, dice "Primo avvio completato" (Marco, 17/10/2026) | `wizard` | primo avvio | onboarding, configurazione, configurazione iniziale, procedura guidata | -- |
| una delle domande del primo avvio, col suo nome: Nome utente, Sito di osservazione, Tema, Cartelle, Seeing (Meteoblue), e ASTAP solo a chi manca (Marco, 17/10/2026; Tema dal 24/10/2026). Fatto, saltato e quello dove sei si distinguono | `step` | passo | passaggio, fase, tappa, percorso dei file (per il passo delle cartelle) | -- |
| un luogo trovato per nome dal servizio di ricerca, da cui nasce un sito: il campo dice "Cerca un luogo" (Marco, 17/10/2026). Il sito si salva, il luogo si cerca | `place` | luogo | localita', posto, location | -- |
| la data in cui il primo avvio e' stato fatto o saltato: e' un fatto scritto, e non si riscrive | `onboarding_done_at` | timbro del primo avvio | flag, completato | -- |

## Cio' che si fotografa

| cosa e' | nel codice | a schermo (it) | non si dice | casa |
|---|---|---|---|---|
| cio' che e' stato fotografato, come entita' dell'archivio | `object` | oggetto | target, bersaglio, soggetto (e' `subject`) | -- |
| in un campo con piu' oggetti, quello scelto come principale | `subject` | soggetto | oggetto principale, target | -- |
| gli oggetti che il cielo ha trovato nei frame di un gruppo di Da confermare, il piu' ripreso in cima, coi frame dove non ha trovato niente (`not_found`) e quelli che non ha ancora guardato (`not_yet`): si leggono accanto alla domanda e non la cambiano. La domanda *che file sono* non li porta: li' il cielo non ha guardato niente | `subjects` | Oggetti (coi frame "senza oggetti identificati" e "non ancora risolti") | ripreso, soggetti, contenuto, target | -- |
| una voce del catalogo astronomico | `catalog_entry` | voce di catalogo | oggetto (e' `object`) | -- |
| lo stesso soggetto seguito nel tempo con un setup, fino alla foto finale; puo' avere un obiettivo. Nasce solo nel Planner: l'archivio non lo propone (Marco, 24/10/2026; `planner.md`) | `project` | progetto | piano, lavoro, campagna | -- |
| una riga dell'Archivio ripresa con la stessa ottica e la stessa camera, finche' non esistono i progetti (Marco, 8/10/2026; `docs/domini/archivio.md`) | `production` | produzione | setup (e' `rig`), sessione (e' `session`), progetto (e' `project`) | -- |
| le ore che si vogliono raggiungere su un progetto | `goal_hours` (`goal_seconds` in schema) | obiettivo | traguardo, target, meta | -- |
| le ore per filtro dentro l'obiettivo | `recipe` | ricetta | piano filtri | -- |
| progetto con pannelli affiancati sullo stesso soggetto | `mosaic` | mosaico | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| una delle inquadrature affiancate di un mosaico | `panel` | pannello | tessera, riquadro | -- |
| la chiave di un mosaico: l'impronta di uno dei suoi frame, scelta quando nasce e poi ferma, che non cambia con la camera. Sui frame di un mosaico confermato | `mosaic_key` | -- | ancora, id del mosaico | -- |
| i pannelli e i mosaici scritti da `group`, una volta per frame | `panels`, `mosaics` | -- | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| il pannello di un frame, scritto una volta | `panel_id` | -- | numero del pannello, tessera | -- |
| il pannello di un frame in un progetto: la cella, da 1, della griglia della sua inquadratura in cui cade il centro risolto (`project_panels.panel_of`); 0 il campo intero. Due sensi voluti: `panel_id` e' il pannello dell'Archivio, trovato dalla geometria dei frame (`mosaic_geometry`), e i due numeri non si confrontano (#141) | `project_frames.panel` | pannello | numero del pannello, tessera | -- |
| se un pannello regge una parte del lavoro del suo mosaico: almeno il 25% del tempo del piu' lungo | `counts_in_mosaic` | pannello che conta | pannello minore, pannello scarto | `astrolog.spine.mosaic_weight.shares` |
| centro, rotazione e rettangolo scelti nel Planner | `framing` | inquadratura | framing, campo | -- |
| riaprire nel Planner l'inquadratura di un progetto per cambiarla (Marco, 6/11/2026) | `reframe` | Reinquadra | Reframing | -- |
| le tre viste del cielo nel Planner, come nella tavola v58.6 (Marco, 6/11/2026) | `sky_view` (`dome`, `sphere`, `inside`) | Cupola, Sfera, Dentro | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| centro, scala, rotazione e rettangolo misurati dal solver | `wcs` / `footprint` | il cielo del frame / il campo | astrometria | -- |
| il gruppo di un frame senza nome e senza cielo: la notte, la camera, il telescopio e il puntamento di chi ha aperto il gruppo. Lo scrive `identify` quando il frame arriva, e si risceglie solo se casa cambia fuso e la notte del frame con lei | `unnamed_key` | -- | cella, id del gruppo | -- |
| un frame risolto nel cui campo il catalogo non ha nessun candidato: il cielo c'e', ma non dice cosa hai ripreso. Lo scrive `identify`, e resta quando il frame torna in coda | `empty_cone` | senza oggetti identificati | il cielo non ha trovato niente, vuoto, senza oggetto | -- |
| un frame che il solver non ha risolto | `unsolved` | non risolto | senza cielo, da risolvere, fallito | -- |
| quanto sono larghe le stelle in un frame, in pixel: il diametro che contiene meta' della loro luce, la misura del fuoco. La misura `measure` dai pixel (ADR 0022, 0033; [`misure.md`](misure.md)) | `hfd_px` | HFD | fuoco, nitidezza (la FWHM e' un'altra misura, la riga sotto) | `astrolog.pipeline.stars.measure_frame` |
| la larghezza a meta' altezza delle stelle, in pixel: una misura sua accanto all'HFD, uguale per una gaussiana; dal fit di Moffat, media geometrica dei due assi (ADR 0022, 0037) | `fwhm_px` | FWHM | HFD (e' l'altra misura), larghezza, nitidezza | `astrolog.pipeline.psf_fit.fit_stars` |
| quanto sono allungate le stelle: sqrt(1 - (b/a)^2), 0 tonde, verso 1 righe (ADR 0022) | `eccentricity` | Eccentricity | ellitticita' (e' 1 - b/a, un'altra), rotondita' | `astrolog.pipeline.psf_fit.fit_stars` |
| quanto il sensore e' inclinato, come lo legge ASTAP: 100 x (HFD dell'angolo peggiore - migliore) / HFD mediana, coi giudizi buono fino al 10%, incerto, non adatto dal 20% (ADR 0044) | `hfd_tilt_pct`, `tilt_level` (`go`, `marginal`, `nogo`) | Tilt | inclinazione, FWHMTilt (e' l'altra misura, senza unita') | -- |
| quanto le stelle si allargano verso il bordo: HFD delle stelle oltre il 75% verso gli angoli meno HFD del centro, in px e in ″, con segno; senza giudizio (ADR 0044) | `off_axis_px`, `off_axis_arcsec` | Curvature (aberrazione fuori asse) | FWHMCurvature (e' l'altra misura, senza unita') | -- |
| come la FWHM sta nei pixel, tre classi: sotto 2 sottocampionata, da 2 a 3 ideale, oltre sovracampionata (ADR 0022; il gradino grave e' uscito, Marco #141: astronomy.tools, Nyquist, Starizona) | `sampling_class` (`under`, `ideal`, `over`) | campionamento | `sampling` (e' la scala del setup in ″/px, Attrezzatura) | `astrolog.levels.sampling_class` |
| nel Meteo, la scala di un setup contro il seeing previsto: ottimo fra 1/3 e 1/2 del seeing, sotto o sovra fuori (ADR 0021) | `sampling` del setup della notte (`under`, `ideal`, `over`) | ottimo, sottocampionato, sovracampionato | ideale (e' la parola della FWHM dei frame) | `astrolog.levels.sampling_of` |
| la stella piu' fine che un setup disegna con l'aria ferma: diffrazione e pixel in quadratura, sulla scala col binning dei suoi light, F (ADR 0039) | `seeing_floor`, `floor_arcsec` | limite del setup | pavimento (parola di lavoro dell'ADR), risoluzione, Dawes (e' un'altra) | `astrolog.spine.rig_numbers.numbers` |
| perche' una misura non ha un valore: un codice, la frase la scrive la pagina ([`measure_list.py`](../../backend/astrolog/measure_list.py)) | `silent` | -- | null muto | -- |
| dove punta l'asse lungo delle stelle, in gradi da 0 a 180 sui pixel; solo da eccentricita' 0,4 e se le stelle sono d'accordo (ADR 0022) | `angle_deg` | Angle | angolo di posizione (e' sul cielo), rotazione | `astrolog.pipeline.psf_fit.fit_stars` |
| come e' venuta la forma: dal fit, stimata dai momenti quando il fit non tiene, o non misurabile (ciambelle, righe) | `shape` | forma (stimata, non misurabile) | qualita', PSF | -- |
| l'identita' di una voce di catalogo, stabile fra due ricostruzioni (gli id invece si rinumerano) | `slug` | sigla-chiave | id, codice, chiave | -- |
| il numero che un oggetto porta dentro un catalogo (`224`); il catalogo sta accanto, in `catalog` | `designation` | designazione | numero, sigla (e' `catalog` + `designation`) | -- |
| catalogo e designazione insieme, come si scrivono (`NGC 224`) | `catalog` + `designation` | sigla | nome, designazione (e' `designation`) | -- |
| la designazione ridotta alla forma con cui si cerca, uguale per ogni grafia (`M31`, `m  31`, `Messier 31` -> `M|31`) | `key` | chiave della sigla | normalizzazione, slug | -- |
| le stesse coordinate in cartesiane sulla sfera unitaria: rende un cerchio di cielo un riquadro su tre assi | `x, y, z` | versore | vettore, direzione | -- |
| quanto dista un oggetto dal **centro di un frame**, in gradi | `sep_deg` | scarto | distanza, separazione | `astrolog.catalog.lookup.in_cone` |
| quanto distano **due direzioni del cielo** fra loro, in gradi: non e' lo scarto, e non ha un centro | `separation_deg` | distanza angolare | scarto (e' `sep_deg`), separazione | `astrolog.units.angular_separation_deg` |
| la voce di catalogo agganciata a un oggetto dell'archivio, con **come** si e' deciso e **quanto** ci si fida | `catalog_slug` + `identity_method` + `identity_confidence` | l'aggancio | ancora, match, identificazione | -- |
| un oggetto che cade dentro il rettangolo vero dell'inquadratura, non solo nel cerchio che la contiene. Variante voluta: sul **frame** il piano e' gnomonico (TAN, quello del WCS del frame; `identify_geometry.in_frame`), nel **Planner** e' stereografico come N.I.N.A. (`ShiftStenographic`; `planner_frame._inside` via `project_panels`). Un frame si legge col suo WCS, un'inquadratura si disegna come la monta N.I.N.A. | `in_frame` | nell'inquadratura | dentro il campo, contenuto | -- |
| quanto e' probabile che una voce sia il soggetto del frame: contenimento, luminosita', estensione, catalogo, centratura | `score` | punteggio | rank, peso, affinita' | -- |
| quanto e' luminoso un oggetto, **con la banda in cui e' misurato**: la V si preferisce alla B | `magnitude` + `magnitude_band` | magnitudine | luminosita', mag | -- |

## L'attrezzatura

| cosa e' | nel codice | a schermo (it) | non si dice | casa |
|---|---|---|---|---|
| un pezzo: ottica, camera, filtro, montatura, riduttore, ruota, guida, focheggiatore | `instrument` | strumento | pezzo, componente, dispositivo, device | -- |
| la montatura di una posa: quella che hai scelto sul setup, o dove taci quella che il file nomina | `mount_id` (su `frames`), `mount` (dichiarazione del setup), `chosen` (sulla parte) | su {montatura}, Seleziona montatura | sulla {montatura}, Scegli la montatura, setup (che e' ottica + camera), postazione (la postazione e' un'altra cosa) | -- |
| i generi che una posa porta in una colonna sua: ruota, focheggiatore, camera di guida, montatura, e i due che ci stanno solo per scelta (riduttore, ottica di guida: `CHOSEN_ONLY`) | `CARRIED` (`spine/counts.py`) | -- | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| perche' un pezzo contato non ha ore: i file non nominano quel genere, o nessun setup porta quella montatura, quel riduttore, quell'ottica di guida (`rigs.NEEDS_A_RIG`) | `no_hours` (`files_silent`, `no_rig`) | non indicato nei file, non associata / non associato a un setup | i tuoi file non dicono..., nessun setup la porta ancora | -- |
| la pagina che li elenca | -- | Attrezzatura | equipaggiamento | -- |
| ottica + camera (+ riduttore) visti insieme, a una focale (Marco, 19/10/2026: la parola di Coelum e dei forum) | `rig` | setup | corredo, configurazione, attrezzatura (e' `/attrezzatura`), impronta (e' `fingerprint`) | -- |
| un setup simulato nel Planner, mai salvato | `trial_rig` | setup di prova | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| la dimensione di un pixel del sensore, senza binning: e' quella della scheda della camera | `instruments.pixel_size_um` | dimensione del pixel | pitch | `astrolog.spine.camera_specs.from_files` |
| la stessa grandezza come l'header la scrive (`XPIXSZ`), col binning gia' dentro: sta sul frame | `frames.pixel_size_um` | -- | pixel fisico | -- |
| quanto e' servito ogni pezzo, setup e filtro -- frame e ore, e per i setup il cielo misurato -- scritto a fine giro di ogni stadio e letto dall'Attrezzatura | `gear_usage` | quanto ti e' servito | statistiche (e' `/statistiche`), contatori | -- |
| i candidati del cielo di una scheda dell'oggetto in dubbio, o di frame detti "non e' un oggetto", dal piu' probabile, e la proposta dal nome del file per un gruppo senza nome (`source`: `sky` o `file_name`, ADR 0026; `name` per un nome di piu' oggetti): li scrive `spine/object_candidates.py` e li legge Da confermare | `object_candidates` | candidati | proposte, suggerimenti | -- |
| se chi conta ha gia' contato un pezzo: falso per uno nato a meta' giro, che la pagina dice "si sta contando" e non "non si sa" | `counted` | conteggio in corso | si sta contando, in attesa, pending | -- |
| il pixel di una camera ricavato dalla scala misurata sulle sue pose, la focale del setup e il binning, quando i file non lo dicono | `instruments.pixel_from_sky_um` | pixel (calcolato) | pixel ricavato dal cielo, pixel stimato | `astrolog.spine.camera_sky.write` |
| il filtro davanti al sensore, come strumento | `filter` | filtro | vetro | -- |
| la categoria di un filtro (L, R, G, B, Ha, OIII, SII, duo, OSC...) | `passband` | banda | tipo, canale, categoria | -- |
| il filtro esplicito di chi non ha un vetro davanti: una riga sola, non un vuoto | `is_none` | nessun filtro | vuoto, senza filtro (come etichetta; nella prosa dello SQM «frame L o a colori», ADR 0022) | -- |
| cio' che l'header dice dell'attrezzatura, e la chiave della domanda su di essa: grafia di camera e telescopio (non quella che il programma dice montatura), focale entro il 5 %, sensore e pixel; mai la notte o la cartella | `signature` (`spine/signature.py`) | firma | impronta (e' `fingerprint`), gruppo | -- |
| la scheda di Da confermare su una firma: chiede solo cio' che i frame lasciano fuori -- la camera, l'ottica, il filtro (su una camera non a colori, senza i frame con la matrice) -- e conta finche' ogni parte chiesta non ha risposta | `gear`, `GearSignature` | attrezzatura da completare | frame senza camera, frame senza ottica, frame senza filtro | -- |
| la risposta su una firma: i NOMI di camera e ottica con la focale, e cosa c'era davanti -- nessun filtro (`no_filter`) o uno dei tuoi (`filter`, col nome del filtro in un campo suo). "A colori" (`color`) si scrive sulla scheda della camera | `GearEdit`, `signature.Answer` | risposta sull'attrezzatura | correzione (e' `correction`), filtro dichiarato | -- |
| i filtri fra cui si sceglie una risposta: quelli con la banda nota, tranne la riga "nessun filtro" | `filter_choices` | i tuoi filtri | candidati (e' `object_candidates`), proposte | -- |
| i setup fra cui si sceglie con che camera sono stati ripresi dei frame: quelli con una camera e almeno un frame | `rig_choices` | i tuoi setup | candidati (e' `object_candidates`), proposte | -- |
| i frame che non dicono **che file sono** -- l'header non porta `IMAGETYP` e nessuno l'ha ancora detto -- raggruppati per la cartella che li contiene; ci sono solo quelli su cui il cielo non sa dire (risolto e' una foto, senza stelle una calibrazione). Restano fermi prima dell'oggetto, quindi non diventano ore e non compaiono fra i frame senza nome | `typeless` | frame senza tipo | tipo mancante, tipo sconosciuto, non classificati | -- |
| la risposta su una cartella di frame senza tipo: un light (`light`) o una calibrazione (`calibration`) | `TypelessAnswer` | Light / Calibrazione | foto del cielo, tipo della cartella, classe, categoria | -- |
| il frame aspetta una risposta sul tipo: la regola sta nella vista `frame_waits` di `schema.sql`, e l'esito lo scrive sulla posa chi cambia un suo ingresso -- il cielo, la posizione del file, la risposta della cartella; chi legge legge questo | `asks_type` | aspetta una risposta | bloccato, sospeso | -- |
| le cartelle della domanda sul tipo coi frame che contano, scritte a fine scansione, a fine cielo e a fine normalizzazione e quando togli o rimetti una cartella, e lette da Da confermare; la risposta si legge dalla sua casa | `typeless_folders` | frame senza tipo | cache, conteggi | -- |
| i frame i cui file non ci sono piu' in nessuna cartella, chiesti in Da confermare per oggetto: le ore escono dai conti (`drop`) o restano (`keep`); scritti a fine giro (`selection/gone.py`) | `gone_frames` | frame senza file | perso, orfano, mancante | -- |
| la notte di un frame, da mezzogiorno a mezzogiorno nel fuso delle coordinate dell'header o di casa (UTC se non si sa); senza `DATE-OBS` non c'e' (Issue #141): la scrive `scan` quando il frame entra e vale finche' `group` non lo mette in una notte del sito (sopra), che da li' in poi e' la sua anche per Progetti (Issue #141), e si riscrive se il fuso non viene dalle coordinate dell'header e casa cambia fuso | `local_night`, `local_tz` (la data del file, della copia, solo come prova in `disk_night`) | notte della posa | notte UTC, data della posa | -- |
| la camera che gli header di una notte (la notte della posa) dicono, quando e' una sola, con l'ottica e la focale se anche quelle sono una sola: il frame che non le dice prende cio' che il suo file tace | `night_rigs` | setup della notte | camera della notte, camera dedotta, camera indovinata | -- |
| la cartella che contiene il file di un frame, non la radice registrata: una sola per frame, ed e' quella con cui si chiede che file sono i frame senza tipo | `frame_folder` | cartella dei frame | sottocartella, radice, sorgente | -- |
| i frame che non dicono l'oggetto e di cui il cielo non dice niente, raggruppati per notte, camera, telescopio e dove puntava la montatura (entro un campo inquadrato da chi ha aperto il gruppo, scelto quando il frame arriva e riscelto solo se casa cambia fuso e con lei la notte del frame), non per cartella | `unnamed` | frame senza nome | orfane, sconosciute, non identificate | -- |
| la scheda di Da confermare che chiede l'oggetto di un gruppo di frame: quelli che l'app ha messo su un oggetto, o un gruppo di frame senza nome; coi candidati del cielo, anche zero | `ObjectCard` | scheda dell'oggetto | sezione Oggetti, sezione Senza nome | -- |
| la risposta su una scheda dell'oggetto: un oggetto di catalogo, un nome scritto, oppure "non e' un oggetto" | `ObjectAnswer` | oggetto del gruppo | oggetto dichiarato, etichetta, risposta sulla cartella | -- |
| cio' che `identify` aveva trovato per un frame detto "non e' un oggetto": la chiave della sua scheda, che resta per cambiare idea | `found_key` | -- | oggetto originale, vecchio oggetto | -- |
| la risposta su quel gruppo: i nomi di ottica e camera con la focale, e da quei nomi i pezzi nascono | `GroupRig` | risposta sul gruppo | setup dichiarato, assegnazione | -- |
| la combinazione di bande di un progetto (LRGB, SHO, HOO) | `scheme` | schema | palette | -- |

## Da dove viene un valore

| cosa e' | nel codice | a schermo (it) | non si dice | casa |
|---|---|---|---|---|
| ricavato dall'app: header, solver, misura, catalogo | `detected` | dai file (dall'header); calcolato (da altri valori, come il pixel dalla scala); misurato su {n} notti (il Bortle: `sito.md`, ADR 0039) -- testi del disegno approvati da Marco (Attrezzatura v16.1, ADR 0022) | dedotto, automatico, letto | -- |
| impostato dall'utente; vince sul rilevato, sopravvive ai reset, si esporta | `declared` | inserito; scritto a mano (il Bortle: `sito.md`, ADR 0039) | impostato, override | -- |
| il perche' un valore manca, come codice chiuso | `reason` | (una frase tradotta) | muto, null, n/d | -- |
| la pagina delle domande dell'app su cio' che la scansione ha trovato -- filtri, grafie che sembrano un pezzo solo, gruppi di frame, siti, mosaici, oggetti -- perche' l'utente risponda a cio' che l'app non puo' sapere | `review` | Da confermare | dati mancanti, revisione, Da completare | -- |
| una risposta data in Da confermare e non ancora mandata: si accumulano, il piede della pagina dice quante sono e partono insieme con *Applica* | `accumulo` (frontend, `review.inHand`) | modifica da applicare | risposta in mano, risposte in mano | -- |
| la regola imparata li': "quando l'header dice X, e' Y" | `header_alias` | regola imparata | alias, mappatura, sinonimo | -- |
| due grafie dello stesso pezzo o dello stesso filtro diventano una riga sola: la grafia assorbita diventa una regola verso quella tenuta, e la regola vale anche sul nome che il vocabolario da'. `mergeable_into` sono i pezzi in cui uno si puo' unire | `merge_into` | unione, "Unisci a" | "e' lo stesso di", fusione, accorpamento | -- |
| due grafie che hanno l'aria di essere la stessa camera -- stesso nome tolte le annotazioni, stesso pixel, stesso colore -- e la domanda se lo sono: si' e' l'unione, no (`not_same_as`, sulla camera chiesta col nome dell'altra, che la segue se cambia nome) la spegne per quella coppia | `lookalike` | Strumenti duplicati (la domanda: "sono lo stesso strumento?") | stesso pezzo?, doppione | -- |
| la parola dell'utente su un oggetto che l'app ha trovato: "quello, per me e' quest'altro" -- si rilegge a ogni giro, e sposta i frame | `correction` | correzione | mappatura, override, rinomina | -- |
| la chiave con cui si parla di un oggetto da fuori (lo slug di catalogo, o il suo nome), mai il numero di riga | `stable_key` | chiave dell'oggetto | id, identificativo | -- |

## Il cielo e il tempo

| cosa e' | nel codice | a schermo (it) | non si dice | casa |
|---|---|---|---|---|
| la notte **in corso**, nel fuso del sito: da mezzogiorno a mezzogiorno, quindi alle dieci del mattino e' ancora quella di ieri sera | `tonight` | stanotte | oggi, stasera | -- |
| che luna fa: il nome della fase e quanto e' illuminata | `moon` | la Luna | fase lunare | -- |
| le macchie del Sole contate, nelle regioni di un giorno (Marco, 30/12/2026) | `spots`, `groups` | macchie, in {n} regioni | numero di macchie (e' l'indice di Wolf) | -- |
| l'indice di NOAA: 10 per ogni regione piu' le macchie | `wolf` | numero di Wolf | macchie (e' `spots`) | -- |
| quanto e' attivo il Sole, dai brillamenti di 24 ore (`sole.md`) | `flare_activity` | attivita' molto bassa, bassa, moderata, alta, molto alta | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | `astrolog.api.sun_card.activity_of` |
| quanto e' disturbato il campo magnetico della Terra, da 0 a 9 | `kp`, `kp_level` (`quiet`, `active`, `storm`) | Kp: quieto, attivo, tempesta geomagnetica | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | `astrolog.api.sun_card.kp_level` |
| quale delle otto fasi, come parola chiusa (`new`, `full`, `waxing_gibbous`...) | `phase_key` | nuova, piena, gibbosa crescente... | fase, numero della fase | -- |
| quanta della faccia visibile e' illuminata, in percento | `illumination_pct` | illuminata al {n}% (all'8%, all'11%, all'80-89%) | luminosita', luce | `astrolog.ephemeris.moon.phases` |
| quando la Luna passa sopra l'orizzonte **stanotte**, o niente se non succede stanotte | `rise` | sorge | alba della Luna | -- |
| quando ci passa sotto **stanotte**, o niente se non succede stanotte | `set` | tramonta | tramonto lunare | -- |
| il punto **piu' alto della notte**: quando, e a quanti gradi. E' il massimo dentro la finestra, che ogni tanto non contiene una culminazione vera | `highest` | sale fino a | culmina, culminazione, transito (vietate **per la Luna**: un oggetto del Planner invece culmina davvero) | -- |
| quanto e' alto un corpo sull'orizzonte, in gradi: **negativo** quando sta sotto | `altitude_deg` | alto {n} gradi | altitudine (e' l'altezza del sito sul mare), elevazione, quota | `astrolog.ephemeris.many.fixed_altaz` |
| l'altezza della Luna campionata lungo la notte, per chi la disegna | `track` | l'andamento della notte | traiettoria, percorso, serie | -- |
| quanto in alto la Luna puo' arrivare **da questo sito**, mai di piu': il bordo alto del grafico, e dipende solo dalla latitudine | `ceiling_deg` | il tetto del sito | massimo, culmine, zenit | `astrolog.ephemeris.moon.sky_ceiling` |
| ore fra i due crepuscoli astronomici | `dark_s` | ore di buio | notte (e' `night`) | `astrolog.clock.spans_s` |
| di `dark_s`, le ore di buio con la Luna sotto il suo pavimento (la regola della Luna della notte, `levels.moon_level`): il buio senza Luna | `moonless_dark_s` | buio senza Luna | ore senza Luna | `astrolog.ephemeris.moon.dark_spans` |
| la notte divisa nei pezzi in cui il cielo e' sempre la stessa cosa, ognuno con **da quando a quando**: escono gia' divisi, perche' quali crepuscoli ci siano dipende da dove sei | `sky_bands` | le fasce del cielo | strisce, crepuscoli (che sono **tre** delle cinque), bande | -- |
| il Sole sopra l'orizzonte | `day` (una fascia) | giorno | luce | -- |
| il Sole fra l'orizzonte e sei gradi sotto: fuori serve gia' la luce artificiale | `civil` | crepuscolo civile | imbrunire, tramonto (che e' l'istante) | -- |
| fra sei e dodici gradi sotto: in mare l'orizzonte si distingue ancora | `nautical` | crepuscolo nautico | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| fra dodici e diciotto: l'ultima luce del Sole se ne va | `astronomical` | crepuscolo astronomico | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| sotto i diciotto gradi: la luce del Sole e' meno di quella delle stelle, ed e' il buio di chi fotografa il cielo | `dark` (una fascia) | buio | notte (che e' la finestra da mezzogiorno a mezzogiorno), nero, **buio pieno** (che e' la classe 1 di Bortle, e si legge nello stesso piede) | -- |
| gli oggetti fuori dal Sistema solare, e il modo del Planner e di Meteo per loro (Marco, 19/10/2026, uso dei forum) | `deep_sky` | Deep sky | cielo profondo, DSO | -- |
| la notte di misure per l'MPC e simili, dove un oggetto nasce e finisce nella sua notte (notte-col-plugin.md par. 4; Marco 19/10 e 14/12); sul filo verso il plugin resta `"ricerca"` | `research` | Ricerca | notte NEO, notte MPC | -- |
| come si scrive una percentuale (Marco, 19/10/2026) | -- | 40% (attaccato) | 40 % | -- |
| come si scrivono decimali e migliaia (regola SI, BIPM: il segno decimale segue la lingua; Marco, 6/11/2026: la virgola ovunque) | -- | decimali con la virgola (1,8″), il meno vero (−5,4, tavola: `AL.virg`), migliaia con lo spazio sottile da 10 000 in su (396 200 km, 1366 m); col punto solo versioni e nomi letti dai file | 1.8″, 396.200, -5,4 | -- |
| come si scrive il micrometro, in tutta l'app (Marco, 17/10/2026) | -- | µm (Pixel (µm)) | um | -- |
| ore di buio con qualita' della notte da 60 (ADR 0020); per un progetto o un oggetto del Piano, le sue ore visibili con quella qualita'. **Superata dalla riga «ore di posa»** (ADR 0034) | `usable_hours` | ore utili (dopo ADR 0034: ore di posa) | ore serene | -- |
| le ore di buio contate per quanto rendono: somma di Trasparenza / 100 x ore di buio, divise per banda della Luna («4,6 ore di posa: 3,1 in banda larga, 1,5 consigliata banda stretta»); nelle proposte del Piano della notte solo «4 h di posa» (ADR 0034; Marco, 24/10/2026). Costruita (`weather/score.py`, `exposure_s`) | -- | ore di posa | ore utili (e' `usable_hours`) | -- |
| quanto e' buona un'ora o una notte, da 0 a 100: somma dei punti dei fattori coi pesi di Marco; la notte e' la media delle ore di buio (ADR 0020). **Superata da ADR 0034** (fase 4): niente somma pesata; la **Trasparenza** = 100 x (1 - nuvole) x aerosol, 0 con un "no"; la notte e' la media delle ore di buio, ognuna pesata per i suoi minuti di buio; verdetto da 70 e 40 | `quality` | qualita' della notte («87/100») | punteggio (e' `score`), voto, indice | -- |
| il fattore che toglie piu' punti alla qualita'. **Superata da ADR 0034** (fase 4): con la Trasparenza nessun punto da togliere; condensa e vento incerto sono avvisi accanto | `limit` | limita {fattore}, nessun limite (da 85); il seeing e' fuori dal voto (ADR 0034) | pesa, colpa | -- |
| ore di buio con un oggetto sopra l'altezza minima e l'orizzonte del sito, nel Planner e in Progetti; non guarda il cielo (Marco, 19/10/2026) | `visible_hours` | ore visibili | ore utili (che sono del Meteo), ore in alto | `astrolog.ephemeris.target.target_night` |
| i mesi in cui il 15 l'oggetto ha almeno le ore visibili dell'impostazione (ADR 0023) | `good_months` | mesi buoni | stagione, periodo (Marco, 19/10/2026: «stagioni» sono delle Statistiche) | `astrolog.spine.project_seasons.good_months` |
| la parola del meteo sulla notte: Notte buona. / Notte incerta. / Notte non adatta. | `verdict` (`go`, `marginal`, `nogo`) | verdetto | voto, punteggio (e' `score`), "Si fa", "No" | -- |
| una grandezza della notte, col suo valore, il picco e (se ha soglia) la sua parola | `measure`, `measures` | misura | parametro, indicatore | -- |
| le misure incerte o non adatte oltre le due piu' gravi: abbassano la qualita', e con lei il verdetto (ADR 0020). **Superata da ADR 0034** (fase 4): pesano accanto al verdetto, senza cambiarlo; avvisi, mai punti | `weighs` | altri fattori | pesa, cosa pesa, allarme | -- |
| la parola di una misura in un'ora o nella notte: buona, incerta, non adatta (aerosol: limpido, molto fosco; Luna: banda larga al limite, consigliata banda stretta) | `level`, `levels` (`go`, `marginal`, `nogo`) | giudizio | voto, punteggio (e' `score`), semaforo (che e' il verdetto), solo banda stretta (la Luna consiglia, non vieta: Issue #141) | -- |
| la Luna **della notte**, per tutto il cielo: il gradino sulla sua illuminazione, 25 e 65% di fabbrica (ING; `levels.moon_level`). Variante voluta, non un doppione, della Luna **dell'oggetto**: quanto lontano dalla Luna deve stare un oggetto, una distanza che cala lontano dalla piena (lorentziana di Target Scheduler, `moon.avoidance_deg`; `planner.md`, «Luna per oggetto»). Rispondono a domande diverse: la prima giudica la notte, la seconda un oggetto in quella notte | `moon_level` | la Luna della notte | regola della Luna dell'oggetto (e' la lorentziana) | -- |
| le misure con soglia | `cloud`, `cloud_low`, `rain`, `gust`, `wind`, `condensation`, `jet`, `seeing`, `aerosol`, `moon`, `visibility` | nuvole, nuvole basse, pioggia, raffiche, vento, condensa, jet stream, seeing, aerosol, Luna, visibilita' | umidita' (che e' neutra) | -- |
| le soglie di ogni misura, dalla peggiore, come le usa il giudizio | `scales`, `steps` | soglie | limiti | -- |
| su quali ore si giudica una notte: il buio; dove non arriva, il Sole sotto -12 (non e' il crepuscolo nautico della convenzione, -6..-12: Issue #141); senza nemmeno quello l'arco col Sole sotto l'orizzonte | `window` (`dark`, `nautical`, `sun_down`) | le ore di buio / col Sole sotto −12° / col Sole sotto l'orizzonte | finestra osservativa | -- |
| un giorno del Meteo per chi riprende il Sole, dall'alba al tramonto (`meteo.md`, «Il Sole») | `days`, `WeatherDayOut` | giorno | giornata, col Sole alto | -- |
| le ore intere di un giorno con la Trasparenza da 70 in su | `good_hours`, `good_spans` | ore buone | ore di posa (di notte) | -- |
| su cosa si apre il Meteo | `weather_opens` (`deep_sky`, `sun`) | Meteo apre su: Deep sky, Sole | obiettivo predefinito | -- |
| il modello numerico da cui viene la previsione, che l'utente sceglie | `weather_model`, `model` (`best_match`, `ecmwf_ifs025`, `icon_seamless`, `gfs_seamless`) | modello della previsione | fonte, servizio (il servizio e' Open-Meteo) | -- |
| quando e' arrivata la previsione che si legge | `fetched_at` | Previsione del..., ... | arrivata il... alle..., aggiornata, scaricata | -- |
| una notte oltre la terza: il verdetto, le nuvole, le ore di buio e l'accordo, senza il dettaglio orario | `trend` | tendenza | previsione lunga | -- |
| quanti modelli dicono buona, incerta, non adatta | `agreement` | modelli d'accordo | consenso, affidabilita' | -- |
| cio' che conta per la planetaria, ora per ora: vento in quota, seeing, aerosol (campi dell'ora) | `wind_*hpa_kmh`, `seeing_arcsec`, `aerosol_optical_depth`, `dust_ugm3` | il cielo in quota | alta quota, atmosfera | -- |
| il vento a 250 hPa | `wind_250hpa_kmh` | jet stream | corrente a getto | -- |
| il vento a 700 hPa, circa 3.000 metri, medio nelle ore su cui si giudica una notte | `wind_700hpa_kmh` | vento in quota | turbolenza | -- |
| il vento in quota solito di un sito: un anno di notti, scritto una volta l'anno | `weather_climate`, `climate.py` | lo storico del sito | il solito del sito, climatologia, media | -- |
| quante notti su dieci dell'ultimo anno del sito avevano meno vento in quota | `wind_700hpa_tenths`, `position.py` | superiore a N notti su 10 | piu' forte di N notti su 10, percentile, soglia | `astrolog.weather.position.tenths_below` |
| il riassunto della notte in corso che legge Stanotte | `WeatherBriefOut`, `tonight.weather` | il meteo di stanotte | -- (e' `weather.state` (`ok`, `waiting`, `unknown`)) | -- |
| il meteo vero di una notte passata, dall'archivio, definitivo dopo cinque giorni | `observed` (tipo di `weather_nights`), `open-meteo/archive` | lo storico, il cielo di quella notte | consuntivo | -- |
| il cielo di una notte passata detto con le classi okta (WMO 2700, METAR), come il cielo del Meteo, ovunque e anche nelle Notti (Marco, 24/10/2026) | `sky_word` di una riga `observed` | Sereno / Nuvole sparse / Nuvoloso / Coperto | poco, parzialmente, molto nuvoloso (le classi del verdetto, superate), velato (dice nuvole alte, l'okta guarda la copertura) | -- |
| una notte con Trasparenza da 70 al sito, ripresa o no; quelle in cui sei uscito sono sfruttate, quelle senza un frame da nessuna parte sono perse (ADR 0024) | `good`, `used`, `missed` (`spine/stats_year.py`) | notte buona, notti buone sfruttate, notte buona persa | notte riuscita, notte serena | -- |
| le ore dei frame sul buio astronomico delle notti in cui sei uscito, una volta per setup (ADR 0024) | `dark_yield_pct` | resa del buio | efficienza, rendimento | -- |
| se il cielo di una notte c'e', arriva, o non si puo' sapere | `weather.state` (`ok`, `waiting`, `unknown`) | -- | -- | -- |
| la chiave personale di Meteoblue, per il seeing ora per ora; fuori esce solo come finisce | `meteoblue_key`, `hint` | chiave Meteoblue | password, token | -- |
| il nome e la password che aprono AstroLog da un altro dispositivo, uno per AstroLog (ADR 0058) | `astrolog.login.account` | nome utente, password; la sezione e' Accesso | account, login, credenziali | -- |
| un browser entrato con la password, finche' lo si usa o lo si scollega (ADR 0058) | `login_sessions` | dispositivo collegato | device | -- |
| la chiave che la finestra del desktop porta a ogni rotta dell'API, nuova a ogni avvio; sul NAS non c'e' (ADR 0002) | `X-AstroLog-Token`, file `token` | chiave di avvio | token, password | -- |
| l'ultimo tentativo di una fonte che non deve ripetersi troppo spesso (Meteoblue, lo storico), e com'e' andato | `weather_fetches`, `status` (`ok`, `refused`, `unreachable`, `bad_answer`) | ultimo tentativo | log, cronologia | -- |
| se il seeing c'e': viene solo da Meteoblue, con la chiave dell'utente | `seeing.source` (`meteoblue` o vuoto) | seeing attivo | il seeing viene da Meteoblue, fonte del seeing | -- |
| il seeing senza numero, "scarso" dalle ore di jet stream da 126 km/h, detto come stima (ADR 0034) | `estimated_from` (`jet`) della misura `seeing` | stima dal vento in quota | seeing calcolato, seeing previsto | -- |
| la sezione delle Impostazioni con le chiavi dei servizi | `/impostazioni/servizi` | Servizi | account, integrazioni | -- |
| quanto il cielo e' limpido, come fattore della qualita': lo spessore ottico degli aerosol (Marco, 20/10/2026). **Superata da ADR 0034** (fase 4): la **Trasparenza** e' la risposta "si esce?" di ogni ora, nuvole x aerosol, non un fattore fra gli altri | `transparency` | trasparenza («limita la trasparenza») | limpidezza, smog | -- |
| il dato della trasparenza e le polveri, da CAMS, nelle loro carte | `aerosol_optical_depth`, `dust_ugm3` | aerosol, polveri | smog | -- |
| il seeing di Meteoblue in secondi d'arco, un valore per ora | `seeing_arcsec` | seeing | qualita' del cielo, fascia | `astrolog.weather.meteoblue.parse` |
| i modi di restringere una ricerca, in Planner, Archivio e Notti: anche il pulsante che li apre (Marco, 19/10/2026) | `criteria` | Criteri | filtri (il filtro e' il vetro) | -- |
| la linea di alberi e case attorno a un sito | `horizon` | orizzonte | maschera, profilo | -- |
| dove il cielo comincia e dove finisce, in una direzione: parapetto e alberi sotto, tetto o gronda sopra (Marco, 9/12/2026) | `low_deg`, `high_deg` | bordo basso, bordo alto | altezza massima, soffitto | `astrolog.ephemeris.edges.window` |
| i numeri di fabbrica di Planner e Piano della notte, con la fonte accanto: altezza minima, durata minima, Luna per filtro (tre righe), mese buono e gli altri di `planner.md` | `thresholds` | soglie | preferenze | -- |
| la fonte scritta accanto a una soglia che nessuna convenzione fissa: sceglie l'utente (Marco, 20/10/2026) | -- | nessuna convenzione: scegli tu | scelta di Marco, il nome di chi ha deciso | -- |

## Le pagine, e come si arriva

Lo scheletro -- i gruppi, l'ordine, cosa vive in alto -- sta in
[`navigazione.md`](navigazione.md). Qui ci sono solo i **nomi**: uno per cosa, e l'indirizzo con
cui ci si arriva (in italiano, come `/da-confermare`, perche' un indirizzo l'utente lo legge e lo
manda a qualcuno).

| cosa e' | indirizzo | a schermo (it) | non si dice | casa |
|---|---|---|---|---|
| la pagina di apertura: cosa e' successo e cosa c'e' da fare (Marco, 20/10/2026: il nome del disegno approvato) | `/` | Dashboard | Casa, home, cruscotto | -- |
| la pagina degli oggetti: cosa hai ripreso, con le sue ore | `/archivio` | Archivio | libreria, catalogo, raccolta | -- |
| le notti, una per una, con cosa e' stato ripreso | `/notti` | Notti | sessioni, serate, uscite | -- |
| gli strumenti, i setup e i filtri che possiedi | `/attrezzatura` | Attrezzatura | equipaggiamento | -- |
| i confronti nel tempo: stagioni, setup, filtri, qualita' | `/statistiche` | Statistiche | analitica, report, grafici | -- |
| le cartelle di FITS che hai indicato, e cosa e' successo l'ultima volta che l'app le ha lette: **una sezione di Impostazioni**, non una pagina in barra | `/impostazioni/cartelle` | Cartelle | importa, sorgenti, libreria, scansione (e' la ricevuta, `pipeline_scans`) | -- |
| le domande dell'app (la voce e' in *Da dove viene un valore*) | `/da-confermare` | Da confermare | revisione, dati mancanti | -- |
| le scansioni passate: cosa e' entrato, cosa e' rimasto fuori e perche', **coi file non leggibili** (Marco, 24/10/2026: l'indirizzo dice la parola a schermo) | `/impostazioni/scansioni` | Scansioni | Le letture, corse, passate, storico | -- |
| perche' l'app non parte o non funziona: il diario, il solver che non si avvia, lo stato del sistema | `/diagnostica` | Diagnostica | log, errori, problemi | -- |
| dove si decide una ripresa che non esiste ancora: si cerca, si inquadra, nasce un progetto | `/planner` | Planner | pianificatore, programma | -- |
| i progetti e a che punto sono, con quanto manca all'obiettivo | `/progetti` | Progetti | piani, campagne | -- |
| la serata composta: oggetti in fila sulla linea del tempo e il file per il programma di ripresa; voce nel menu Altro (Marco, 19/10/2026; `piano-della-notte.md`) | `/piano-della-notte` | Piano della notte | sequenze, scaletta, programma | -- |
| la carta su cui si naviga il cielo | `/carta-del-cielo` | Carta del cielo | mappa, sky map, atlante, cielo | -- |
| la notte ora per ora intorno al buio, col verdetto | `/meteo` | Meteo | previsioni, tempo | -- |
| cio' che l'app non deduce dai file, a sezioni: le cartelle, i siti, il nome, le chiavi dei servizi, le soglie | `/impostazioni` | Impostazioni | preferenze, configurazione, opzioni | -- |
| il pulsante che fa leggere le cartelle, col verbo che decide il backend | `action` (`start`/`stop`/`resume`) | Scansiona / Interrompi / Riprendi | Ferma, importa, indicizza, aggiorna, sincronizza | -- |
| come sta la scansione, nella barra e nel foglio *Altro* | `action` e `worker.state` (`error`), dal tabellone (`Board`, `pipeline/board.py`) | Inattiva / In corso / Interrotta / Bloccata | a riposo, al lavoro, fermata | -- |
| la fase in corso della scansione, accanto ai suoi numeri | `stage` (`scan`, `normalize`, `solve`, `identify`, `group`) | Lettura dei file / Normalizzazione dei nomi / Plate solving / Identificazione degli oggetti / Raggruppamento in notti | leggo i file, metto in ordine i nomi, cerco il cielo, riconosco gli oggetti, raccolgo le notti | -- |
| il programma che riconosce cosa hai ripreso confrontando i frame col cielo: si chiama **ASTAP**, col suo nome ovunque: anche il passo del primo avvio e la sezione delle Impostazioni (`/impostazioni/astap`, Marco, 24/10/2026) | `astap` / `solver` | ASTAP (cio' che fa si chiama *plate solving*: lo scrivono la fase della scansione e il punto dove ASTAP si presenta) | riconoscitore, plate solver, risolutore, astrometria | -- |
| quello che manca all'app per fare il suo mestiere, come codice e non come frase | `missing` (`no_active_site`, `no_solver`) | (una frase tradotta) | errore, allarme | -- |
| un dato che non c'e' o non si sa, in ogni pagina: in una cella stretta un trattino (Issue #141) | `state.unavailable` | non disponibile, — | non nota, non noto, sconosciuto, non indicato (che e' solo dei pezzi senza ore, `no_hours`), ? | -- |
| l'attesa di una lettura, in ogni pagina (Issue #141) | `state.loading` | Caricamento… | carico la selezione, leggo le impostazioni, leggo i progetti, leggo il cielo di stanotte, carico altre | -- |
| AstroLog che non risponde a una lettura o a un salvataggio: lo dice AstroLog, non «l'app» (Issue #141) | `state.unreachable` | AstroLog non risponde, riprova. | l'app non risponde, l'app non ha risposto | -- |
| nessun sito dichiarato, o nessun sito predefinito (Issue #141) | `state.noSite` | Nessun sito | sito mancante, manca il sito, senza sito (che e' dei frame che non cadono in nessun sito) | -- |
| un caricamento non riuscito: titolo «X non disponibile», sotto `state.unreachable`, e Riprova (Marco, 11/12/2026, #141; `NonDisponibile`) | `*.failed` | Archivio non disponibile, Previsione non disponibile | la selezione non si legge, non si caricano, non sono arrivate | -- |
| prendere una cosa fra quelle offerte: la cartella, il sito, una misura, un setup (Marco, 11/12/2026, #141) | `action.select` | Seleziona, Seleziona la cartella | scegli la cartella, scegli una cartella, seleziona cartella, seleziona questa cartella, scegli il sito, scegli una misura, Scegli (resta nelle fonti: «nessuna convenzione: scegli tu») | -- |
| togliere senza distruggere: una cartella dall'elenco, una chiave, la ricerca, la selezione (Marco, 11/12/2026, #141) | `action.remove` | Togli | rimuovi, cancella la ricerca | -- |
| distruggere: un sito, un progetto, i file in «scartate» (Marco, 11/12/2026, #141) | `action.delete` | Elimina, eliminati per sempre | cancellati per sempre, si cancellano per sempre | -- |
| cio' che AstroLog fa da se': in terza persona, mai «io» (Marco, 11/12/2026, #141) | `AstroLog` | AstroLog riprova più tardi, AstroLog non lo sovrascrive | riprovo più tardi, non lo sovrascrivo, non lo chiedo più | -- |
| una ricerca senza risultati (Marco, 11/12/2026, #141) | `search.nothing` | Nessun risultato per «q» | niente per «q», nessun progetto col nome, nessun luogo con questo nome | -- |
| un servizio esterno che non risponde; una cartella invece «non e' raggiungibile» (Marco, 11/12/2026, #141) | `dashboard.weather.down.title` | Meteo non risponde | meteo non raggiungibile | -- |
| uno stato vuoto che puo' cambiare (Marco, 11/12/2026, #141) | `settings.scans.none` | Nessuna scansione ancora, Nessuna posa ancora nel {anno} | nessuna scansione finora, per ora (in uno stato vuoto) | -- |
