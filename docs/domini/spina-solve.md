# La spina: `solve` -- contratto

Il solve risolve ogni frame sul cielo con ASTAP: `pipeline/solve.py`, sul thread di `Behind`, e' l'unico
che lancia ASTAP (passo 40.5; lo stadio `solve` del worker e' uscito). Lo stato di un frame e' la sua riga
di `pipeline_solutions`; gli stadi vecchi leggono il cielo dalla vista `frame_sky`.
Cio' che vale per tutta la catena sta in [`spina.md`](spina.md).

## Cosa chiede l'utente

| richiesta | prova |
|---|---|
| Ogni frame viene risolto sul cielo da ASTAP una volta sola, prima quelli con indizio e campo; il FITS non viene mai modificato | `test_one_launch_per_shot_and_the_plain_copy_is_the_one`, `test_a_solved_shot_is_not_launched_again`, `test_the_result_lands_in_a_fresh_folder_never_beside_the_frame` |
| Un frame che ASTAP non risolve porta il suo esito, e l'archivio va avanti: identify lo prende col nome dell'header | `test_a_failure_is_saved_with_its_reason`, `test_a_timeout_frees_identify_on_the_header_name` |
| Un cielo che arriva rimette in coda normalize, identify e group del frame, nella transazione della soluzione | `test_a_solution_arriving_sends_the_frame_back_to_the_stages` |
| Mentre il cielo si risolve dietro, la scansione mostra la fase "Plate solving" coi frame fatti su quelli da fare | `test_the_status_shows_the_solve_behind_as_a_phase` |
| Il cielo che ASIAIR ha gia' risolto vale da indizio anche con una scala assurda, se il pixel di riferimento cade nell'immagine: nessuna convenzione WCS limita la CD e la focale scritta puo' sbagliare (ADR 0016); un indizio falso fa salire ASTAP fino alla ricerca cieca (pipeline nuova) | `test_an_absurd_scale_with_the_reference_inside_stays_a_hint`, `test_a_shot_never_solved_tries_every_step_then_says_so` |
| L'avviso di ASTAP sul campo dato (`scale was inaccurate ... FL=561mm`) si tiene parola per parola e non si legge: la focale misurata viene dalla CD (ADR 0016), e il numero porta la virgola del sistema (ADR 0036) | `test_astap_s_own_warning_is_kept_as_written` |

## Le decisioni

**Dopo il giro, gli stadi vecchi** (ADR 0030, la vecchia cede gli stadi): un cielo scritto rimette in
coda normalize, identify e group del frame (trigger `asks_type_sky_*` dello schema), e alla fine del giro
`spine/chain.after_the_sky` li fa girare sul thread di Behind, sotto il suo Stop, poi riscrive pixel dal
cielo, campi dei setup e cartelle senza tipo. Se il worker dell'utente gira, li lascia al suo giro o al
prossimo. identify aspetta finche' la pipeline ha detto qualcosa del cielo (`stages.SKY_TRIED`: una riga
qualunque, o nessun file da provare); un cielo arrivato dopo un timeout lo rimanda indietro.

**ASTAP**: `astap_cli -f <file> -o <cartella nuova>/solve<n> -fov <campo> -z 0`, `-ra/-spd` e raggio
30 gradi con un indizio, altrimenti cieco; mai `-update` ne' `-extract`. Pipeline nuova, solo dopo nessuna soluzione: `-z 1`, `-fov 0`, poi cieca col campo (failover di N.I.N.A.); senza tipo un tentativo; timeout ferma (dopo un no: `no_solution`). Dal WCS (`pipeline/footprint.py`, Paper II): scala sqrt|det CD|, specchiato se det<0 con righe dall'alto (N.I.N.A., ASIAIR; misurato su copie specchiate; ROWORDER con 'BOT' rovescia, letto come ASTAP lo legge per il Bayer), skew, campo, 4 angoli TAN. Nome fuori dalla code page
ANSI: 8.3 o copia; cartella di lavoro illeggibile: `path_unsupported`, ferma; `.fz` con `astap_cli` < 2026.07.17 (la GUI dal 16): `fz_unsupported`.

**Il campo si calcola, ed e' la leva della velocita'.** `-fov` e' l'altezza del campo
in gradi, e si ricava da `naxis2`, `pixel_size_um` e `focal_mm_raw` -- tutti gia' nell'header.
Misurato su frame veri da 26 megapixel di due setup diversi: **0,2 s** col campo dato,
**2,3 s** con `-fov 0`, **23 s** senza nemmeno il puntamento. La leva non e' il
raggio di ricerca, e' il campo; dove l'header non dice focale o pixel si passa `0` e si
paga la differenza. Tetto di tempo 60 s finche' non c'e' il limite di previsione (ADR 0036, 0039).

**Ordine: prima i frame con indizio e campo**, che li prestano ai fratelli -- e un frame
il cui header non porta il puntamento **eredita l'indizio da un frame gia' risolto dello
stesso oggetto** (la regola esatta e' piu' sotto): e' cio' che lo salva dai 23 secondi. Non c'e' cache
fuori dal DB: un database ricreato risolve di nuovo (principio 3).

**HFD e stelle le misura `measure`** dai pixel, nella pipeline nuova (ADR 0022, 0033;
[`misure.md`](misure.md)): la passata `-analyse` (+0,3 s a frame) e `frame_metrics` sono uscite
anche dalla vecchia, che non le leggeva. **Il tilt no**: servirebbe `-extract`, che scrive un CSV **accanto al
FITS dell'utente** ignorando `-o` e la cartella di lavoro (verificato) -- e su una
condivisione in sola lettura fallirebbe. Tilt, eccentricita' e fondo cielo nascono con
`measure`, dove i pixel li leggiamo noi e non si scrive niente. La rotazione e' quella
misurata (CROTA2 da `CD`), mai `OBJCTROT`: ha il segno opposto a `CROTA2`, un offset che cambia a
ogni rimontaggio della camera, e vale `0` come sentinella su meta' dei frame. **Anche il centro si
misura**: quello dell'header sbaglia di qualche minuto d'arco, e a volte di quasi mezzo grado.

**I numeri che ASTAP stampa portano la virgola decimale** (`HFD_MEDIAN=9,1`): si leggono
sapendolo, o su una macchina italiana diventano zero in silenzio.

**Un frame non risolto porta un codice**, mai una frase. Resta in archivio, le sue ore
contano, il campo non si disegna, e la pagina dice quante sono e perche'. Ma i codici sono di
due specie, e confonderle e' un vicolo cieco:

- **si riprova da sola**: `astap_missing` (il solver non c'e' ancora), `file_missing` (il
  disco e' staccato) e `no_star_database` (ASTAP c'e' ma il suo catalogo stellare no). Nessuna riga: il
  frame resta **da fare**, non fallito. Segnarlo fallito vorrebbe dire che chi installa ASTAP il
  giorno dopo, o riattacca il disco, o scarica il catalogo, non risolverebbe mai piu' niente:
  nessuno lo rimetterebbe in coda, e il pulsante direbbe "niente da fare";
- **e' andata cosi'**: `no_stars`, `no_solution`, `timeout`, `internal_error`, `unreadable` (ASTAP
  non apre il file). `failed`, si riprova se qualcuno lo chiede. Pipeline nuova: ogni esito scritto, con versione di ASTAP, catalogo e durata; `timeout`, `crashed`, `unreadable` una volta alla passata dopo, poi fermi finche' cambia ASTAP o il catalogo installato; `fz_unsupported` finche' cambia ASTAP.

**E il catalogo mancante ferma la corsa**, invece di ripetersi frame per frame. Il catalogo di
ASTAP e' un **download separato**, ed e' l'errore di installazione piu' comune: senza, *ogni*
frame fallira' identico, e lanciare il solver cinquemila volte per scoprirlo e' un'ora buttata
mentre la ricevuta direbbe solo "in attesa" senza dire perche'. Si ferma alla prima e lo
dichiara: lo stadio risulta **in errore col suo motivo**, non completato -- senza, la corsa
diceva `1 / 1`, completato e zero risolti su un archivio da cinquemila frame.
Le frasi su cui si riconosce sono quelle vere di ASTAP e sono **due**, perche' i modi di avere
il catalogo a meta' sono due: `No star database found.` (non scaricato) e `Error reading star
database.` (scaricato a meta', o unzip andato male) -- lette da CLI-2025.11.19, non a memoria.
Si confrontano in minuscolo e per contenimento, perche' il testo cambia da una versione
all'altra ma la parola chiave no.

**Il binning non moltiplica il campo.** `XPIXSZ` per convenzione **include il binning**:
*FITS File Header Definitions* (Diffraction Limited, la definizione da cui la chiave e' nata)
dice "Includes binning", N.I.N.A. lo fa dalla 1.10 (17/7/2020), l'header vero dell'ASIAIR
scrive "with binning" e un header vero di Voyager "after binning" <!-- software-ok: sono le
fonti -->. Moltiplicare darebbe un campo doppio su tutto un archivio a bin 2, che e' come non
darlo. Il **pixel fisico** della camera invece e' `XPIXSZ` diviso il binning
(`units.physical_pixel_um`), e un binning che l'header non dice vale "non si sa", non 1.

**L'indizio si eredita da un frame dello stesso OGGETTO**, non della stessa sessione, e mai da un frame
che aspetta il tipo (risposta "calibrazione": `test_a_frame_answered_calibration_lends_no_pointing`): lo
stesso oggetto e' lo stesso pezzo di cielo anche a un anno di distanza e con un altro setup,
e l'indizio serve solo a restringere la ricerca. La sessione non basterebbe: i pezzi mancanti
valgono vuoto, quindi due frame senza `OBJECT`
ripresi la stessa notte con lo stesso setup la condividono pur guardando due punti diversi
-- ereditare li' manderebbe il solver nel posto sbagliato, e non risolverebbe mentre alla
cieca ce l'avrebbe fatta.

**Il cielo si salva anche senza il suo rettangolo.** Centro e scala sono la soluzione;
rotazione e campo servono a disegnare il riquadro, e possono mancare (matrice degenere,
header che non dice quanti pixel ha il sensore). Restano vuoti, e la soluzione si salva
lo stesso: pretenderli tutti butterebbe via un cielo misurato davvero.
