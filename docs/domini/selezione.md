# La Selezione dei frame -- contratto

La **Selezione dei frame** sceglie quali frame tenere prima dello stacking: soglie per setup e
filtro, una formula scritta dall'utente, la scelta a mano, e i file spostati in «scartate» o
eliminati. Pagina `/selezione-dei-frame`, voce del menu Altro ([`navigazione.md`](navigazione.md)); le
partenze in Impostazioni › Selezione dei frame. E' la sola parte dell'app che sposta o cancella un
FITS ([`spina.md`](spina.md), "Cosa NON fa").

Decisioni: ADR 0032 (la zona), superata in parte da ADR 0039 (Qn, eccentricita', altezza), ADR
0050 (il gruppo), ADR 0051 (l'anteprima del frame). Tavola: `handoff/design/pagine/Selezione dei
frame*.dc.html`, brief v36.3 (`handoff/design/docs/archivio/per-claude-code-selezione-frame.md`) e
DECISIONI v63 punto 2 (6/11/2026). La tavola vince sulla forma e sulle parole, gli ADR 0039 e 0050
sui numeri; ogni differenza va in `handoff/differenze-dalle-tavole.md`. Parole in
[`glossario.md`](glossario.md): **Scarta** e **Tieni** (i gesti), **da scartare** (lo stato),
**in «scartate»** (la cartella); i file che la scansione non legge sono **saltati**.

Costruita (1/12/2026): passo 40.1, cinque commit (C1 questo contratto e la formula; C2 schema,
regole e verdetti; C3a file, C3b ore; C4 pagina, Impostazioni, ingresso dalle Notti; C5a anteprima
scritta da chi misura, ADR 0051; C5b la pagina con l'immagine).

## Cosa chiede l'utente

| richiesta | prova |
|---|---|
| Scrivo una formula con le misure e le statistiche del gruppo; se e' sbagliata mi dice cosa manca, con le parole della tavola | `test_selection_formula.py`, `test_a_formula_is_checked_without_writing` |
| Scelgo da un progetto in corso o dalle notti, e vedo i frame gruppo per gruppo sul grafico «Frame per frame» | `test_the_calendar_has_every_night_with_frames_and_the_last_is_chosen`, `test_the_summary_counts_kept_frames_and_hours_per_object_and_setup`, `test_discard_and_what_remains_for_stacking`, `test_a_frame_in_scartate_is_neither_kept_nor_to_discard`, `test_one_tab_per_filter_and_exposure_with_both_objects`, `test_the_chart_has_the_frames_of_the_chosen_nights_with_their_group`; pagina -- (C4) |
| Accendo soglie dalla mediana o a valore per setup e filtro; vedo quanti frame scarterebbero prima di applicarle | `test_a_frame_past_median_plus_qn_is_to_discard_with_its_bound`, `test_a_draft_is_written_beside_the_applied_state`, `test_at_limit_is_on_the_good_side_within_one_qn_and_keeps`, `test_eccentricity_is_against_the_setup_over_every_object`, `test_the_altitude_row_reads_the_objects_low_mark`, `test_a_draft_counts_beside_and_apply_makes_it_the_rule`, `test_a_silent_row_says_why`, `test_a_row_the_rules_do_not_allow_is_refused`, `test_each_row_and_the_formula_say_how_many_they_discard`, `test_a_row_changed_for_the_group_says_so_and_brings_the_setups_start`, `test_a_fwhm_value_under_the_setups_floor_says_it_would_take_all`, `test_a_row_switched_off_still_says_the_bound_it_would_have`, `test_the_group_says_how_many_the_rules_alone_discard`; pagina collaudata (C4) |
| In Impostazioni scelgo le partenze per setup e filtro e la formula per setup: valgono subito per ogni gruppo che non le ha cambiate, e «Rimetti i valori di partenza» le riporta a quelle dell'app | `test_a_start_saved_here_judges_every_group_that_follows_it`, `test_a_start_put_back_to_the_codes_leaves_no_row`, `test_a_group_changed_on_the_page_keeps_its_own_row`, `test_the_setups_formula_judges_every_filter`, `test_a_formula_that_does_not_read_is_not_saved`, `test_rimetti_brings_every_filter_and_the_formula_back_to_the_starts`; pagina `impostazioni-selezione.test.tsx` |
| Dalla finestra della notte apro la Selezione di quella notte | `notti-finestra.test.tsx` («il tondo accanto a Frame per frame») |
| Scarto o tengo un frame a mano, e la mia scelta vince sulle soglie e resta dopo ogni scansione | `test_the_hand_wins_over_the_rules_and_follows_the_fingerprint`, `test_the_hand_choice_is_written_and_wins` |
| Le soglie e la formula che ho scritto tornano con le altre risposte su un database nuovo | `test_the_rows_and_the_formula_go_into_the_answers_file_and_come_back` |
| Sposto i frame da scartare in «scartate» con lo stesso percorso, e li riporto indietro | `test_move_takes_every_file_to_scartate_with_the_same_path_and_the_same_row`, `test_move_never_overwrites_a_file_already_there`, `test_a_frame_with_a_file_left_outside_is_not_in_scartate`, `test_bring_back_retraces_the_path_and_remakes_the_folder`, `test_bring_back_onto_a_taken_place_is_an_error`, `test_an_absorbed_root_keeps_the_way_back`, `test_a_real_scan_after_the_move_finds_the_file_unchanged_and_a_hand_move_counts`, `test_move_then_return_through_the_routes`; pagina -- (C4) |
| Elimino dal disco i frame in «scartate»: nel cestino se c'e', e se non c'e' l'app me lo dice prima | `test_delete_without_trash_removes_for_good_and_the_frame_leaves_its_group`, `test_delete_with_the_trash_sends_it_there`, `test_a_trash_that_changed_since_the_confirmation_stops_everything`, `test_only_frames_in_scartate_are_deleted`, `test_the_windows_bin_only_on_a_fixed_volume_switched_on`, `test_docker_has_no_trash`, `test_the_deletion_plan_says_the_trash_and_a_changed_one_stops`; pagina -- (C4) |
| Le ore di Notti, Archivio, Oggetti, anno, misure della notte, Attrezzatura e Da confermare contano solo i frame tenuti; Riporta li rimette | `test_a_frame_set_aside_counts_no_more_and_comes_back`, `test_a_frame_set_aside_is_not_an_hour_of_the_night`, `test_a_night_all_set_aside_leaves_the_lists`, `test_a_frame_set_aside_is_not_an_hour_of_sky`, `test_a_frame_set_aside_leaves_the_year`, `test_a_frame_set_aside_leaves_the_night_measures`, `test_a_frame_set_aside_is_not_used_gear`, `test_a_frame_set_aside_is_not_counted_in_the_question`, `test_a_gesture_rewrites_the_hours_already_written` |
| Vedo l'immagine del frame, il centro e gli angoli, e la riproduco come un blink | `test_the_curve_clips_shadows_at_2_8_sigma_and_lifts_the_median_to_a_quarter`, `test_colour_channels_get_a_curve_each_and_the_sky_comes_out_grey`, `test_the_sheet_holds_nine_tiles_of_600_by_400_at_full_scale`, `test_rewrite_gives_the_group_one_reference_and_its_curve`, `test_each_row_says_ready_later_or_never_and_why`, `test_the_picture_is_served_with_its_etag_and_304`; pagina `selezione-anteprima.test.tsx` |

## Le decisioni

### Il gruppo

Il gruppo d'oggetto di ADR 0050: oggetto + setup + filtro + posa + guadagno + offset + binning,
notti unite, solo light originali misurati. ADR 0032 e la tavola non nominano offset e binning:
WBPP raggruppa per binning, e due offset hanno fondi diversi. Linguette in piu' quando un filtro
ne ha due: «L · offset 30», «L · bin 2» (proposta; differenza dalla tavola, richiesta a Design).

Le statistiche del gruppo (mediana, dispersione Qn, minimo, massimo, numero) si contano su tutto
il gruppo, «in scartate» compresi: uno spostamento non sposta la mediana e non fa scartare altri
frame a cascata. I frame eliminati ne escono.

### Le soglie

- **Una riga per misura**, per setup e filtro: acceso/spento, confronto (`>` `≥` `<` `≤`), valore,
  «dalla mediana» o «valore». Partenze uguali per ogni setup (ADR 0032, 0039, v63):

  | misura | partenza |
  |---|---|
  | FWHM | accesa, > mediana + 2,5 Qn |
  | Stelle | accesa, < mediana − 2,5 Qn |
  | SNR | accesa, < mediana − 2,5 Qn |
  | Fondo cielo | spenta, > mediana + 2,5 Qn |
  | Eccentricita' | spenta; relativa al **setup** (tutte le notti), solo verso l'alto, 2,5 Qn (v63 2.2, ADR 0039; `setup_rules.eccentricity_outliers`) |
  | Altezza | spenta; < l'altezza minima delle Impostazioni (`planner_alt_deg`, di fabbrica 30°, massa d'aria 2; Issue #141), come la tavola |
  | Peso del segnale, Fondo al secondo | spente, < / > 2,5 dalla mediana (v63 2.1) |
  | Scie, Altezza della Luna, Distanza dalla Luna, Luna illuminata | spente, > 0, > 0°, < 30°, > il limite della Luna delle Impostazioni (`moon_limit_pct`, di fabbrica 65 %, ING TN 127; Issue #141) |

- **Dalla mediana**: mediana ± k Qn del gruppo (ADR 0039, `robust.py`), k della riga (partenza 2,5).
  Tace sotto 10 frame («tace: 8 frame nel gruppo, ne servono 10») e quando Qn vale zero, cioe'
  meta' delle coppie uguali («tace: i frame del gruppo hanno tutti lo stesso valore», Marco
  1/12/2026; differenza dalla tavola). La tavola scrive «MAD»: a schermo «rispetto al gruppo»
  (v63), il motivo dice solo la soglia: «FWHM > 3,42″» (v56.31).
- **Al limite** (giudizio, non scarta): solo dalla mediana, dalla parte buona, entro 1 Qn dalla
  soglia (ADR 0039, carte di controllo).
- **FWHM a valore sotto il limite F** del setup (ADR 0050, `optics_limits.py`, scala risolta
  mediana del gruppo) scarterebbe tutto: la riga lo dice. Senza scala del cielo FWHM e HFD sono in
  px e la riga non ha limite.
- **Dove stanno**: le partenze per setup e filtro e la formula per setup si salvano in Impostazioni
  › Selezione dei frame; la pagina le cambia solo per il gruppo che guardi («cambiata per questo
  gruppo» · Ripristina). Una tabella dichiarata, con chiavi che restano quando il setup si
  ricostruisce: ottica, camera e focale come il nome del setup, nome del filtro, e per il gruppo
  oggetto, posa, guadagno, offset, binning. Non sono chiavi delle Impostazioni (`db/config.py`).
  In Impostazioni ogni modifica si salva subito, senza bozza ne' Applica (tavola), e ogni gruppo
  che segue la partenza si rigiudica; una riga rimessa uguale a quella dell'app non resta scritta.
  I setup sono quelli dei gruppi della Selezione (`selection/starts.py`). La riga Altezza parte
  dall'altezza minima delle Impostazioni, fonte «come il Planner (di fabbrica 30°, massa d'aria 2,
  AAVSO)» (Issue #141). Una riga scritta col valore della partenza tiene `amount` NULL: segue
  l'Impostazione anche accesa (Altezza e Luna illuminata). Rotte `GET /starts`, `GET /starts/rows`, `PUT /starts/rule`,
  `PUT /starts/expression` (vuota: nessuna formula), `DELETE /starts` (Rimetti: tutti i filtri e
  la formula del setup; le righe cambiate da un gruppo restano), `api/selection_starts.py`.
- **Bozza e Applica**: ogni modifica (anche valore ↔ dalla mediana) e' una bozza scritta; i
  conteggi della bozza li scrive chi la salva; i frame cambiano solo dopo Applica. Ripristina e'
  per riga e passa dalla bozza; annullare la bozza o ripristinare il gruppo intero non ha rotta
  (`DELETE /group/draft`, `DELETE /group/rules` tolte nella #141: nessun pulsante sulla tavola).
  La bozza porta solo le righe toccate: le altre seguono le partenze del setup anche dopo Applica.
- **Riga spenta**: la soglia che varrebbe si scrive lo stesso (il campo la mostra, tavola), ma non
  giudica e non conta. «N da scartare per le soglie applicate» conta solo righe e formula, senza
  le scelte a mano ne' i frame in «scartate».
- **Le rotte** (`api/selection.py`): un gruppo si chiama con la sua chiave (setup, filtro,
  gruppo), che resta quando la selezione si riscrive; l'id della riga no. Leggono soglie,
  statistiche, stati e motivi scritti; nessun conto in lettura. `GET /view` (le notti scelte,
  nessuna: l'ultima) e `GET /frames` (una linguetta del filtro, per il grafico) sommano solo righe
  scritte dei frame scelti (stato, posa, byte dei file): le notti le sceglie l'utente, nessuno puo'
  scriverne prima le somme. Il motivo porta il confronto della riga: la pagina scrive
  «FWHM > 4,29″» (tavola v56.31, solo il valore). Per riga: quanti scarta (le righe dei motivi
  gia' scritte, contate), la partenza del setup, «cambiata per questo gruppo», «sotto il limite
  del setup». `GET /expression` legge una formula mentre si scrive, senza scrivere niente.

### La formula

Grammatica chiusa della tavola (`formula()` di `Selezione dei frame.dc.html`, v63 2.1), in
`backend/astrolog/selection/formula.py`, nessun eval:

- misure coi nomi italiani o del SubframeSelector (`FWHM`, `Stelle`, `PSFSignalWeight`, `SkyRate`…),
  e del gruppo con `_mediana` `_dispersione` `_min` `_max` (`_mad` sinonimo di `_dispersione`, che
  e' Qn);
- numeri col punto o la virgola; `+ − × ÷` (anche `- * /`), parentesi; `< > ≤ ≥` (anche `<= >=`);
  `e` / `o` (anche `&&` `||`, `and` `or`), «e» prima di «o»;
- deve finire in un confronto; vera = il frame e' da scartare; una misura che manca al frame o una
  divisione per zero: la formula non lo tocca;
- errori con un codice (`Problem`) e la parola; i testi sono quelli della tavola, nella pagina.
- **Differenze dalla tavola** (in `handoff/differenze-dalle-tavole.md` col porting della pagina):
  un confronto dentro un conto (`(FWHM > 3) + 1 > 2`) e' un errore, «Un confronto alla volta…»,
  dove la tavola sommava `true + 1`; `FWHM_`, `FWHM__min`, `FWHM_min_max` sono «Dopo «FWHM_» va…»,
  dove la tavola ne prendeva i primi due pezzi; `×` e `÷` attaccati a una parola la chiudono
  (`FWHM×2`), dove la tavola li leggeva dentro la misura; oltre 50 parentesi o meno uno dentro
  l'altro: errore nuovo `too_deep`, «Troppe parentesi una dentro l'altra.».

### Lo stato del frame

- **tenuto** · **da scartare** (soglie, formula o a mano) · **tenuto a mano** · **non misurato** ·
  **in «scartate»** · eliminato (non si vede piu').
- **La scelta a mano vince sempre**, anche se poi la soglia cambia. E' una dichiarazione sul frame
  (`declarations`, campo `choice`, `keep` o `discard`), con la chiave dell'impronta: resta dopo
  ogni scansione e segue l'originale quando un file e' riscritto.
- **Da scartare** lo scrive chi scrive, mai una lettura: a fine giro della pipeline dove oggi si
  riscrivono i giudizi di gruppo (Behind, `group`), quando un oggetto o una notte cambiano
  (`identify`, Da confermare), ad Applica, a ogni Sposta, Riporta, Elimina. Ogni frame porta la
  regola che l'ha segnato e il numero.

### I file

- **Sposta in «scartate»**: tutti i file presenti del frame vanno in
  `<radice>/scartate/<stesso percorso>`, sulla stessa radice (il «+ Directory» di WBPP scende nelle
  sottocartelle, ADR 0032). L'app scrive ogni spostamento legato alla posizione del file, non al
  nome della cartella: una cartella `scartate` creata dall'utente non e' «in scartate», e una radice
  assorbita o restituita non perde il ritorno. Il frame e' in «scartate» solo se nessun suo file e'
  rimasto fuori.
- **Riporta indietro**: rifa' il percorso al contrario; la cartella d'origine sparita si ricrea; il
  posto d'origine occupato e' un errore. Le cartelle di «scartate» rimaste vuote se ne vanno.
- **Come lo sa**: l'app riscrive il percorso del file nella sua riga (`selection_moves` tiene da
  dove viene), cosi' la scansione dopo lo trova invariato. Un file di «scartate» rimesso fuori a
  mano dall'utente torna a contare alla scansione dopo; un frame eliminato e poi ripreso dal
  cestino torna in «scartate» (`selection/aside.py`).
- **Mai sovrascrivere**: un file con lo stesso nome gia' al suo posto e' un errore («c'e' gia'»);
  `scartate` su un altro disco (cartella montata) e' un errore.
- **Elimina dal disco**: solo da «in scartate», con la conferma della tavola (frame, MB, cartelle).
  Cestino per radice, saputo prima della conferma e ricontrollato prima di eliminare; se e' cambiato
  ci si ferma e si richiede. C'e' solo su: Windows, disco fisso col cestino acceso per quel volume e
  i file da eliminare su quella cartella, tutti insieme, sotto la sua capienza (oltre, Windows
  svuota i piu' vecchi per sempre) (le chiavette e le cartelle di rete non l'hanno); Mac, volume locale;
  Linux fuori da Docker, cestino della specifica freedesktop scrivibile. Docker (NAS) no
  (`ASTROLOG_TRASH=0` nell'immagine, o `/.dockerenv`). Nel dubbio,
  senza: l'avviso piu' forte, mai il contrario. Testi della tavola v36.2: «Mettere N frame nel
  cestino?» / «Eliminare N frame per sempre?», «Su questa cartella non c'è il cestino: i file si
  cancellano per sempre. Non si recuperano.», «Elimina per sempre».
- **Errori per file**: sola lettura, disco staccato, file aperto da un altro programma, «c'e'
  gia'», altro disco, file non piu' al suo posto. L'avviso dice quanti si', quanti no e perche', con
  «Riprova»; un frame a meta' tiene fuori i file gia' andati.
- **Le rotte**: `POST /frames/move`, `/frames/return`, `/frames/deletion-plan` (la conferma: frame,
  MB, cartelle, cestino per radice, chiesto al disco), `/frames/delete` (409 `trash_changed` col
  piano nuovo). Spostamento lento sul NAS con la barra (tavola «spostamento in corso»): col C4.

### Le ore (Marco, 1/12/2026)

Un frame in «scartate» o eliminato dall'app esce da ore e conteggi **ovunque**: Notti, Archivio,
Oggetti, Progetti, misure della notte, anno, Attrezzatura, meteo e Da confermare (Marco 1/12: anche
li'). Riporta indietro lo rimette. Di un file che sparisce da solo Da confermare chiede le
ore, e col Si' il frame esce come uno eliminato (Marco 1/1/2027; [`spina-scan.md`](spina-scan.md),
«Un file che sparisce»); finche' conta, la sua anteprima resta.

- **Una condizione**: chi conta ore e frame filtra `copy_of IS NULL AND set_aside IS NULL`, scritta
  in chiaro: SQLite non legge una colonna generata da un indice coprente (misurato 1/12). Restano
  su tutti i frame grezzi, come la mediana: giudizi e regole fra frame, raffiche,
  scala del cielo, forma e nome del mosaico (uno scartato non lo disfa).
- **Una notte coi frame tutti tolti** esce da Notti, totale, calendario, Cerca e dal numero di
  notti del Sito, come dall'anno (`counts.SHOWN_NIGHT`); una notte dichiarata ancora senza frame
  resta. Eliminare il Sito invece la conta: i frame tolti sono ancora suoi, e Riporta li rimette li'.
- **Subito**: un gesto, o una scansione che trova un file riportato a mano, riscrive le ore gia'
  scritte (uso dell'Attrezzatura, Archivio, cartelle senza tipo, misure delle notti:
  `selection/hours.py`) senza aspettare un giro degli stadi.
- **Aperti (C3b)**: riga mosaico dell'Archivio a N-1 pannelli se uno e' tutto tolto (Da confermare
  ne dice N); oggetto tutto tolto resta in Archivio a 0 frame; il meteo per setup si aggiorna al
  giro dopo; mancano test su mosaici, senza nome e senza data.

## Cosa non fa

- Non tocca un frame senza un gesto dell'utente, e non cancella mai senza la conferma.
- Sul telefono si guarda e basta: niente Scarta, Tieni, Sposta, Elimina (tavola, brief §0).
- Senza progetti (passo 44) si parte solo dalle notti (tavola v63 2.8).
