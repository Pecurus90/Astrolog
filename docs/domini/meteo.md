# Il meteo -- contratto

**Com'e' la notte, prima e dopo.** Prima: le prossime notti ora per ora, col verdetto, le ore di posa
e cio' che serve alla planetaria. Dopo: il meteo vero delle notti che hai ripreso, accanto ai
frame. Le parole vengono da [`glossario.md`](glossario.md) -- *verdetto* (`go`/`marginal`/`nogo`),
*ore di posa*, *misura*, *pesa*, *giudizio*; le notti da mezzogiorno a mezzogiorno nel fuso del sito sono di
[`notti.md`](notti.md); le decisioni ereditate sul meteo, da verificare portandole, stanno in
[`ereditato.md`](ereditato.md), sezione G.

## Cosa chiede l'utente

| richiesta | prova |
|---|---|
| Apro Meteo e vedo le prossime notti del mio sito, ognuna col verdetto, le Ore di posa e cosa pesa accanto (tavola v82, 23/11/2026: ogni misura giudicata, le piu' gravi prima) | `test_each_model_writes_its_nights_from_the_current_one`, `test_the_summary_is_written_with_the_forecast`, *in testa le Ore di posa col semaforo, le bande e l'accordo, e nella fila da che ora a che ora*, *gli altri fattori sono le misure giudicate nell'ordine del backend, con la parola e le ore, e in fondo le carte senza numero* |
| Il verdetto viene dalla Trasparenza (ADR 0034), la parola delle nuvole sta accanto; ogni altra misura con soglia dice la sua parola ora per ora e per la notte, con l'intervallo e il conto, e pesa accanto senza cambiarlo | `test_each_measure_judges_an_hour_at_the_edges_of_its_source`, `test_condensation_comes_under_three_degrees_between_air_and_dew_point`, `test_a_measure_takes_the_worst_hour_of_the_night_and_says_its_hours`, `test_the_clouds_are_the_verdict_and_never_weigh`, `test_good_and_neutral_measures_do_not_weigh`, `test_every_hour_carries_the_judgement_of_each_judged_measure`, `test_the_round_writes_the_nights_with_the_sky_sources_joined_and_judged` |
| Le misure arrivano in ordine d'importanza, con la media delle ore vere, il picco, e la parte di notte che coprono; le soglie arrivano dal backend | `test_the_order_is_clouds_then_nogo_then_marginal_then_go_earliest_first_then_neutral`, `test_the_night_value_is_the_mean_of_the_true_numbers_and_rain_is_a_total`, `test_the_peak_is_the_worst_hour_and_says_when`, `test_a_measure_known_only_in_part_of_the_night_says_which_part`, `test_every_scale_is_sent_with_its_steps`, `test_the_page_gets_the_thresholds_the_judgement_used` |
| La Luna pesa per la banda larga solo quando e' sopra l'orizzonte col buio | `test_the_moon_up_brings_its_lit_part_and_down_brings_nothing`, `test_the_moon_is_left_out_when_it_is_never_up_in_the_dark` |
| Quando la Luna pesa leggo cosa riprendere e in che ore: la banda consigliata, quanto e' illuminata, da che ora a che ora e' su, e cosa resta nelle ore senza | `test_a_measure_says_whether_its_known_hours_reach_the_ends_of_the_night`, *la Luna (...) consiglia la banda e dice le ore senza Luna* |
| Le ore serene sono un intervallo e un conto, e la pagina sa da che ora a che ora disegnare | `test_the_usable_hours_are_said_as_an_interval_and_a_count`, `test_the_end_of_an_interval_is_the_next_hour_of_the_night_even_when_the_clocks_change`, `test_the_page_shows_from_the_last_hour_of_day_to_the_first_after_dawn`, `test_each_night_carries_its_sky_bands_to_the_minute_over_the_drawn_hours`, `test_every_night_brings_its_sky_bands_as_written` |
| Ora per ora nuvole basse, medie e alte, vento, raffiche, umidita' e punto di rugiada, da mezzogiorno a mezzogiorno | `test_a_night_carries_its_hours_from_noon_to_noon_with_the_sky_of_each`, `test_the_night_the_clocks_change_has_its_true_hours`, *un'ora che il servizio non da' si disegna a tratteggio, mai come uno zero* |
| Scelgo il modello (ECMWF, ICON, GFS, o quello che il servizio sceglie per il mio posto) e la pagina cambia senza rifare conti | `test_the_switch_reads_another_model_without_asking_again`, `test_a_model_outside_the_list_is_refused`, `test_the_time_of_the_forecast_is_of_the_site_even_when_a_model_brought_no_night`, *lo switch salva il modello scelto e rilegge*, *un modello senza notti lo dice, anche se la previsione e' arrivata* |
| Senza rete vedo l'ultima previsione con l'ora in cui e' arrivata, o che non c'e' ancora; mai numeri inventati | `test_a_silent_service_keeps_the_last_forecast_and_says_so`, `test_a_silent_service_says_why_and_the_last_forecast_stays`, *prima della prima previsione lo dice, invece di un elenco vuoto muto* |
| Se il servizio tace ma la previsione vale ancora, la pagina resta intera e una riga dice l'ora dell'ultima richiesta senza risposta e quella della previsione che si legge | `test_the_round_writes_how_the_forecast_request_went`, `test_a_round_without_a_timezone_writes_no_attempt`, `test_a_silent_service_says_why_and_the_last_forecast_stays`, *se l'ultima richiesta non ha avuto risposta lo dice, con l'ora della previsione che resta*, *se l'ultima richiesta e' andata bene non dice niente*, *anche senza nessuna previsione, una richiesta senza risposta lo dice*, *dopo Aggiorna senza risposta la pagina rilegge e la riga compare* |
| Degli altri fattori vedo i due piu' gravi, e gli altri li apro con «Altri N fattori»; dove non c'e' un mouse la frase sopra il grafico dice di toccare | *di %i fattori ne mostra due, gli altri dietro «%s» che li apre senza cambiare testo*, *con due fattori soli non c'e' niente da aprire*, *dove non c'e' un mouse la frase dice di toccare il grafico o le barrette* |
| Il cielo della notte mostra le nubi basse, medie e alte e la Trasparenza ora per ora; l'umidita' e, a destra, una misura alla volta col colore del giudizio si accendono a mano, e la legenda dice solo cio' che e' sul grafico; il filo dell'ora porta tutte le carte a quell'ora, e una carta si porta a un'ora da sola | `test_an_hour_says_whether_it_is_a_clear_hour_of_the_night`, `test_each_hour_carries_its_exposure_weighed_by_its_dark_and_they_add_up_to_the_night`, *all'apertura disegna solo le nubi, ognuna dal suo zero; l'umidita' si accende*, *la legenda e il lettore dicono solo cio' che e' sul grafico*, *a destra una metrica si sceglie, con la sua parola dove cambia; un'altra la sostituisce*, *il seeing senza chiave c'e' fra le metriche ma non si sceglie, e dice perche'*, *il grafico disegna la Trasparenza di ogni ora, e il lettore la dice*, *con le frecce il filo va a un'ora, il lettore la dice e tutte le carte la seguono; Esc torna alla notte*, *le frecce sulle barrette portano la carta a un'ora e ce la lasciano; × la riporta alla notte* |
| La previsione arriva da sola: appena ho un sito predefinito, e poi ogni tre ore | `test_the_forecast_renews_itself_in_the_background`, `test_a_home_site_declared_later_gets_its_forecast_without_waiting_the_full_round` |
| Senza sito predefinito la pagina mi manda a dichiararlo, e non chiede niente a nessuno | `test_without_a_home_site_the_page_says_so_and_asks_nothing`, *senza sito predefinito manda a dichiararlo* |
| Un sito predefinito senza fuso orario lo dice, invece di aspettare una previsione che non arrivera' | `test_a_home_site_without_a_timezone_is_said`, *un sito predefinito senza fuso orario lo dice, e porta a sistemarlo* |
| Una risposta senza notti intere non cancella la previsione di prima, e una nuova non tocca gli altri siti ne' il meteo osservato | `test_an_answer_that_brings_no_whole_night_leaves_the_last_forecast_alone`, `test_a_new_forecast_leaves_other_sites_and_the_observed_weather_alone` |
| D'estate al nord, dove il buio astronomico non arriva, il verdetto guarda le ore col Sole sotto -12° (ADR 0035) e dice i gradi, non «nautico», che per convenzione e' la fascia -6..-12 (Marco, Issue #141); dove manca anche quello, le ore col Sole sotto l'orizzonte, detto; dove il Sole non tramonta non c'e' verdetto (tre gradini: Marco, 19/11/2026) | `test_without_astronomical_dark_the_night_is_the_nautical_dark`, `test_without_astronomical_dark_the_nautical_dark_is_judged_by_its_minutes`, `test_the_nautical_dark_shares_of_a_june_night_at_fifty_degrees`, `test_without_dark_the_night_is_the_hours_with_the_sun_down`, `test_where_the_sun_never_sets_there_is_no_verdict`, *dove il buio non arriva conta le ore col Sole sotto l'orizzonte, e dove il Sole non tramonta non da' un verdetto finto* |
| Le prime tre notti hanno le ore; dalla quarta alla settima vedo solo la tendenza, detta «tendenza» col bordo tratteggiato (tavola v139) | `test_three_nights_are_full_and_the_following_are_a_trend`, `test_a_trend_night_keeps_the_moon_as_written`, *dalla quarta notte mostra la tendenza, senza ore* |
| Accanto al verdetto leggo quanti modelli sono d'accordo | `test_each_night_says_how_many_models_agree`, *in testa le Ore di posa col semaforo, le bande e l'accordo, e nella fila da che ora a che ora* |
| Per la planetaria vedo il jet stream, l'aerosol e, con la chiave Meteoblue, il seeing; nessun dato a fasce o ogni tre ore | `test_the_sky_aloft_joins_the_wind_of_the_model_and_the_seeing_of_its_hour`, `test_without_a_key_the_sky_is_asked_only_to_cams`, *un seeing che copre solo parte della notte lo dice nella media e nel picco* |
| Col seeing in secondi d'arco vedo, per ogni mio setup, se e' ben campionato e se quel seeing gli basta rispetto al suo limite (ADR 0021, 0039; Marco, 24/11/2026); un setup cambiato si vede al giro dopo | `test_the_sampling_is_ideal_from_a_third_to_a_half_of_the_seeing_edges_included`, `test_the_seeing_is_marginal_from_the_floor_and_nogo_from_root_three_floors`, `test_the_seeing_word_comes_from_the_worst_hour_and_the_sampling_from_the_mean`, `test_without_a_number_of_seeing_no_setup_is_judged`, `test_a_changed_setup_reaches_the_written_nights_at_the_next_step`, `test_the_seeing_floor_joins_diffraction_and_pixel_in_quadrature`, *dice il seeing previsto e per ogni setup scala, campionamento, seeing e limite*, *un setup senza nome si chiama ottica e camera, e senza apertura dice cosa manca*, *senza setup giudicati la carta non c'e'* |
| Una fonte del cielo che tace tiene le sue righe e non ferma le altre, e la previsione non le tocca | `test_each_source_writes_only_its_rows_and_a_silent_one_keeps_them` |
| Con la mia chiave Meteoblue, che metto nel primo avvio o nelle Impostazioni, ho il seeing Meteoblue ora per ora | `test_with_the_key_the_seeing_comes_from_meteoblue_hour_by_hour`, `test_the_seeing_is_read_hour_by_hour_in_utc_as_a_single_value`, *una chiave che vale si manda al backend, e dopo si vede solo come finisce* |
| La chiave si prova sul conto prima di salvarla, e non esce mai intera: ne' dall'API, ne' nel log | `test_a_key_the_account_refuses_is_not_kept`, `test_the_key_cannot_be_written_without_being_tried`, `test_a_good_key_is_kept_and_shown_only_by_its_last_four_characters`, `test_the_other_service_key_does_not_come_out_whole_either`, `test_a_short_key_never_comes_out_whole`, `test_the_key_never_reaches_the_log` |
| Senza il numero di Meteoblue, un jet stream da 126 km/h dice seeing scarso, detto come stima dal vento in quota (meteoblue), con le sue ore; sotto, nessuna parola: solo l'invito alla chiave (ADR 0034; Marco, 6/11/2026) | `test_without_seeing_a_strong_jet_says_poor_seeing_as_an_estimate`, `test_the_jet_says_nothing_of_seeing_below_its_threshold_or_beside_the_number`, `test_the_seeing_estimated_from_the_jet_sorts_last_among_the_judged_measures`, *senza il numero, un jet forte fa dire alla carta seeing scarso, come stima, e la chiave resta*, *con la chiave buona ma senza il numero, la stima dal jet resta e non chiede una chiave*, *il seeing senza chiave stimato dal jet nel backend e' la stima di Meteoblue*, *con la chiave buona ma senza il numero, la stima dal jet resta senza parlare di chiavi* |
| Senza chiave la pagina dice che il seeing la vuole; se Meteoblue non accetta la chiave il seeing sparisce da stanotte in poi, se tace resta quello di prima; e la pagina dice perche' | `test_without_a_key_there_is_no_seeing_and_meteoblue_is_not_mentioned`, `test_a_refused_key_leaves_the_night_without_seeing_and_says_why`, `test_a_key_the_service_refuses_drops_its_seeing_and_says_why`, `test_a_refused_key_keeps_the_seeing_of_the_nights_gone_by`, `test_a_silent_service_keeps_the_seeing_it_gave_last_time`, `test_only_a_refusal_of_the_key_is_a_refusal_and_a_broken_service_is_not`, `test_the_hours_meteoblue_does_not_cover_stay_without_seeing`, *senza chiave la carta dice che serve una chiave Meteoblue, e porta alle Impostazioni*, *con la chiave appena messa e Meteoblue non ancora chiesto non chiede la chiave*, *se Meteoblue non accetta la chiave la carta lo dice* |
| Crediti o richieste finiti (429, RFC 6585) non sono una chiave sbagliata: la chiave si salva e resta, il seeing di prima resta, si riprova dopo il freno; la pagina lo dice con la frase di Marco (22/11/2026) | `test_credits_run_out_keep_the_key_and_the_seeing_it_gave`, `test_a_key_whose_credits_ran_out_is_kept_and_says_so`, *crediti Meteoblue finiti, anche senza seeing di prima: la chiave e' buona, si riprova*, *crediti finiti: la chiave si salva, la frase lo dice e il campo si vuota* |
| Salvare di nuovo la chiave gia' salvata non chiede niente e non azzera il freno: risponde com'e' andato l'ultimo giro; solo se l'ultimo giro e' fallito per altro la chiave si riprova | `test_saving_the_same_key_again_keeps_the_brake_and_asks_nothing` |
| Meteoblue si chiede al massimo due volte al giorno, anche dopo un riavvio; una chiave nuova si usa subito | `test_with_a_key_the_seeing_is_written_and_not_asked_again_before_its_time`, `test_meteoblue_is_asked_at_most_twice_a_day_and_the_credits_would_allow_more`, `test_a_new_key_is_asked_at_once_not_twelve_hours_later` |
| Anche le notti in cui non sono uscito, negli anni in cui ho ripreso a un sito, hanno il loro meteo per Statistiche: dopo quelle riprese, con un conto loro (`history.fill`, ADR 0024) | `test_the_nights_without_frames_of_the_years_you_shot_are_filled_from_the_first`, `test_the_nights_without_frames_never_stop_the_nights_shot`, `test_a_filled_night_asks_nothing_twice_and_leaves_the_setups_gusts`, `test_a_night_shot_left_behind_by_a_fallen_round_still_reaches_the_gusts` |
| Il seeing di Meteoblue di una notte passata resta, con la sua media nel buio, anche quando arriva una previsione nuova | `test_a_new_forecast_keeps_the_seeing_of_the_nights_gone_by`, `test_a_refused_key_keeps_the_seeing_of_the_nights_gone_by` |
| Le notti che ho ripreso hanno il loro meteo vero, arrivato da solo dopo la scansione | `test_a_night_older_than_five_days_gets_its_observed_weather`, `test_the_history_arrives_by_itself_in_the_background`, `test_the_nights_page_reads_the_weather_of_each_night_as_written`, *una notte ripresa dice com'era il cielo, e quante ore sono state serene* |
| Una notte aspetta la rianalisi finche' il suo mattino non ha cinque giorni, e lo dice col giorno in cui arriva (`history.arrives_on`, `test_a_young_night_says_the_day_its_weather_arrives`); una notte senza fuso dice che non si puo' sapere | `test_a_recent_night_waits_for_the_reanalysis`, `test_the_first_night_old_enough_is_the_one_whose_morning_has_five_days`, `test_a_site_without_a_timezone_is_not_asked`, *una notte il cui meteo non e' ancora arrivato lo dice*, *una notte di un sito senza fuso dice che il meteo non si puo' sapere* |
| Lo storico non martella il servizio e non si riscrive: una chiamata per giro, al massimo un anno, una notte scritta resta com'e' | `test_one_call_per_round_covers_many_nights_of_a_site`, `test_a_call_never_asks_more_than_a_year`, `test_the_weather_of_a_night_is_written_once_and_never_again`, `test_a_silent_archive_waits_before_trying_again` |
| Una notte che l'archivio non da' non ferma le successive: dopo un giro fallito la prima si chiede da sola, se fallisce ancora i giri dopo chiedono le notti che la seguono, e finite quelle si riparte da capo | `test_a_night_that_fails_its_call_does_not_stop_the_nights_after_it`, `test_two_failing_nights_in_a_row_do_not_stop_the_nights_after_them`, `test_a_lone_night_that_failed_twice_is_asked_again_when_the_archive_is_back` |
| Una notte che l'archivio rifiuta da sola in tre giorni diversi non si chiede piu': le Notti dicono "meteo non disponibile" con la frase di Marco (22/11/2026); un archivio muto non conta, si riprova sempre | `test_a_night_the_archive_never_gives_is_no_longer_asked_and_says_unavailable`, `test_a_silent_archive_never_makes_a_night_unavailable`, *una notte che l'archivio non da' dice che AstroLog non lo chiede piu'* |
| In Stanotte leggo il verdetto, le nuvole, le ore di posa e l'accordo della notte in corso, col collegamento al Meteo | `test_tonight_tells_the_weather_of_the_night_under_way`, `test_tonight_without_a_forecast_says_nothing_of_the_weather`, *dice il verdetto, le ore utili, l'accordo e il vento in quota, e porta al Meteo* |
| Il vento in quota di una notte lo leggo accanto al solito del mio sito, non contro una soglia | `test_the_climate_of_a_site_is_a_year_of_nights_seen_in_their_own_hours`, `test_the_position_is_how_many_nights_in_ten_had_less_wind`, `test_the_forecast_says_where_each_night_falls_once_the_climate_is_there`, *il vento a 700 hPa si legge accanto al solito del sito (%s)* |
| Il solito del sito si chiede una volta l'anno, e con poche notti non si scrive | `test_the_climate_is_asked_once_a_year`, `test_the_archive_is_asked_for_the_last_year_up_to_yesterday`, `test_too_few_nights_make_no_climate`, `test_a_year_too_short_is_not_asked_again_every_quarter_of_an_hour`, `test_a_silent_archive_waits_before_trying_again_and_writes_nothing` |

## Decisioni

**Un servizio per ogni compito** (Marco, 25/9/2026, dopo la verifica sulle pagine dei servizi):

| compito | fonte | perche' |
|---|---|---|
| previsione: stanotte e le sette dopo | Open-Meteo, piu' modelli dalla stessa chiamata | gratis, senza chiave, nuvole su tre strati, CC BY 4.0 |
| seeing e jet stream | vento a 700 e 250 hPa da Open-Meteo; seeing Meteoblue `seeing-1h` con la chiave dell'utente | il vento gratis per chiunque; il seeing ora per ora c'e' solo da Meteoblue |
| limpidezza: aerosol e polveri | Open-Meteo Air Quality (dati CAMS) | gratis e mondiale |
| storico di una notte passata | Open-Meteo Archive (ERA5), definitivo dopo 5 giorni | gratis dal 1940 |
| il vento in quota solito del sito | Open-Meteo Historical Forecast, un anno a 700 hPa | l'archivio ERA5 a 700 hPa non risponde, questo si' |

- **Windy non entra**: la prova gratuita da' dati volutamente alterati, il piano utile costa 990
  euro l'anno, le condizioni vietano di salvare i dati e il modello ECMWF non c'e'.
- **Meteoblue non e' la base**: il gratuito regge meno di due chiamate al giorno con le nuvole ora
  per ora e scade dopo un anno. Il seeing Meteoblue si chiede al massimo due volte al giorno --
  il tetto dei crediti ne reggerebbe di piu' (`backend/astrolog/weather/meteoblue.py`) -- e
  l'ultimo tentativo si scrive (`weather_fetches`) cosi' un riavvio non rispende crediti. Le ore che
  Meteoblue non copre restano vuote. Se Meteoblue rifiuta la chiave, il suo seeing si toglie da
  stanotte in poi (le notti passate lo tengono, per le statistiche); se tace, resta quello di
  prima. In tutti e due i casi la pagina dice perche'.
- **7Timer esce** (Marco, 3/10/2026): dava seeing e trasparenza a fasce e ogni tre ore. In tutta
  l'app nessun dato a fasce e nessun dato ogni tre ore: senza chiave Meteoblue il seeing in secondi
  d'arco non c'e', e la pagina dice che per averlo serve la chiave, gratuita. La limpidezza la dice
  l'aerosol.
- **Il numero del seeing non lo stimiamo noi**: una formula pubblicata "vento in quota -> seeing in
  secondi d'arco" non esiste. C'e' solo la frase di meteoblue, un jet oltre 35 m/s "di solito"
  vuol dire seeing cattivo: da li', senza numero, la parola "scarso" con le ore del jet
  (`judge._seeing_from_jet`, `estimated_from: jet`); sotto i 126 km/h nessuna parola (ADR 0034;
  Marco, 6/11/2026). La stima non pesa (negli Altri fattori c'e' gia' il jet, con le stesse ore) e
  si ordina in fondo alle misure giudicate, come nella tavola v82.
- **Piu' modelli con uno switch**: di fabbrica il modello che Open-Meteo sceglie per il posto
  (`best_match`). Il riassunto -- verdetto, misure, ore di posa -- si scrive per ogni modello quando
  arriva la previsione, e lo switch legge soltanto.
- **Il cielo di una notte in parole** (`sky_word`, `weather/verdict.py`): la copertura media nel buio
  in okta (WMO 2700, classi METAR): 0 sereno, 1-4 sparso (FEW, SCT), 5-7 molto (BKN), 8 coperto; 0 e 8 solo a cielo del
  tutto sgombro o coperto (Marco, 21/10/2026). Le stesse classi dicono il cielo delle notti
  passate, anche nelle Notti, al posto di poco, parzialmente e molto nuvoloso (Marco, 24/10/2026;
  le Notti oggi dicono ancora le tre parole vecchie).
- **La qualita' della notte: Trasparenza, Ore di posa, Seeing** (ADR 0034, che rivede ADR 0020).
  La **Trasparenza** di un'ora = 100 x (1 - nuvole) x la luce che passa l'aerosol (contata da AOD
  0,1, allo zenit); vale 0 con un "no": pioggia, nebbia, nuvole oltre il 50%, vento da 29 km/h,
  raffica oltre 25. La notte e' la media delle ore di buio, ogni ora per i suoi minuti di buio
  (senza buio astronomico il Sole sotto -12°, detto in gradi); la
  linea ora per ora sale e scende con lei, in Meteo e in Dashboard (100 = un'ora senza limiti). Il
  **verdetto** viene da li': buona da 70, incerta da 40, sotto non adatta (misurato sull'archivio
  di Marco, ADR 0034). Le **Ore di posa** sono le ore di buio contate per quanto rendono, divise
  per banda della Luna ("4,6 ore di posa: 3,1 in banda larga"). Il **Seeing** ha la sua parola,
  fuori dal voto; senza chiave Meteoblue viene dal jet stream, detto (costruito 23/11/2026, solo
  "scarso" da 126 km/h). Un dato che manca (aerosol)
  esce dal conto e la pagina dice quale. Condensa e vento incerto sono avvisi accanto. Costruiti
  (`weather/score.py`, 7/11/2026): Trasparenza, verdetto, Ore di posa in tutto, "senza aerosol";
  ogni ora pesa per la sua parte di buio, letta ogni 5 minuti attorno all'ora. Costruite col
  porting della Dashboard (11/11/2026): la Trasparenza di ogni ora (`transparency` dell'ora, con
  la sua parola `verdict` sulle soglie 70/40 della notte, letta dal Piano della notte: 44.4.3) e la
  divisione per banda della Luna (`broadband_exposure_s`, `narrowband_exposure_s`: un'ora
  con la Luna dal 65%, la scala della Luna qui sotto, e' consigliata banda stretta; le due fanno il
  totale). Il Sole sotto -12° (ADR 0035, 19/11/2026): ogni ora pesa i suoi minuti col Sole sotto
  -12; senza nemmeno quello, i minuti col Sole sotto l'orizzonte. Il gradino del peso e' quello
  della finestra (fascia all'istante): qualche minuto oltre -12 o -18 non lo cambia. Le ore serene (`usable_*`) restano le nuvole sole, per le pagine di
  oggi. Prove: `backend/tests/test_weather_score.py`.
- **Ogni misura ha anche la sua parola.** Ogni misura con soglia ha la sua parola
  ora per ora (buona, incerta, niente) e per la notte quella dell'ora peggiore, con ogni tratto
  continuo delle ore che la portano e il conto (tavola v82: due tratti non fanno un intervallo solo). Le soglie stanno in `backend/astrolog/weather/judge.py`, con
  la fonte accanto al numero (riverificate il 24/10/2026, ADR 0034), e la rotta le manda alla
  pagina (`scales`). ADR 0039 sostituira', quando i frame bastano, le raffiche (per setup: la
  regola e' scritta, `pipeline/setup_rules.py` e `domini/misure.md`; le soglie per setup sono
  in `pipeline_setup_gusts` dal 40.7, il giudizio le leggera' al passo delle regole del meteo);
  oggi valgono queste:
  - nuvole e nuvole basse: classi FEW e SCT (WMO/ICAO); pioggia: qualunque e' niente (ASCOM);
    vento medio: incerta da Beaufort 4 (20 km/h), niente da 5 (29 km/h, RMetS); raffiche: niente
    oltre 25 km/h (iTelescope: Beaufort e' una scala del vento medio);
  - condensa (costruita 24/11/2026, passo 15; `weather/dew.py`): rugiada su un vetro esposto
    quando lo scarto aria-rugiada scende sotto la **soglia dell'ora** del modello di Beysens
    (Atmos. Res. 167:146, 2016, Eq. 25, p. 12 della copia d'autore hal-04005956): dipende da
    nuvole totali, vento a 10 m (oltre 4,4 m/s quasi zero), punto di rugiada e quota del sito;
    sereno e calmo al livello del mare circa 5 gradi. Sulla soglia la resa e' zero: niente
    rugiada. *Serve la fascia*: incerta e mai niente (la nebbia la dice la visibilita'). Il
    termine in H del secondo polinomio e' lineare, come stampato: NREL pvdeg scrive H^2, refuso.
    Senza quota il sito sta al livello del mare (soglia piu' bassa di circa 1 grado ogni km) e
    la notte lo dice (`elevation_known`); cambiare la quota del sito predefinito riscrive la vista.
    Ogni ora porta `dew_threshold_c`, scritta al decimale dalla parte dello scarto; la notte
    porta `dew_threshold_top_c`, la piu' alta del buio, per "mai sotto la soglia, al piu'";
  - jet stream (250 hPa): niente da 126 km/h, i 35 m/s che meteoblue dice "seeing
    cattivo"; nessuna fonte per un gradino incerto, quindi non c'e';
  - seeing: buona fino a 2", incerta fino a 4", niente oltre (Astronomy Tools: Good, OK, Poor):
    e' la carta Seeing, senza setup (ADR 0039: "senza setup 2"/4"").
    Accanto, la carta **Campionamento** (tavola v82; costruita 24/11/2026, `weather/setups.py`):
    per notte e per ogni setup con la scala, i piu' usati prima. Il **campionamento** col seeing
    previsto della carta (la media nel buio): sottocampionato se la scala supera 1/2 del seeing,
    sovracampionato sotto 1/3, bordi compresi ottimo (ADR 0021, Nyquist). Il **seeing rispetto al
    setup** (Marco, 24/11/2026: per ogni setup, non un setup solo) con l'ora peggiore, come la carta
    Seeing: incerto da F, niente da 1,73 F (ADR 0039), dove F, il **limite del setup**, e'
    diffrazione e pixel in quadratura: Airy 1,029 lambda/D a 551 nm (banda V) e 0,68 volte la
    scala col binning piu' usato dai suoi light (`rig_numbers.seeing_floor`, #141: come i giudizi dei
    frame; senza light, 1x1). F, seeing e bordi del campionamento si confrontano come si
    leggono, al decimo. Senza apertura
    dell'ottica il campionamento resta e il seeing dice cosa manca. Senza numero di seeing (niente
    chiave, chiave rifiutata, solo la stima dal jet) e nelle notti di tendenza la carta non c'e'.
    Il Meteo non conosce la spina: legge scala, F e nome dai conti scritti (`gear_numbers`), e il
    giro del meteo (ogni minuto) riscrive i setup delle notti quando cambiano;
  - aerosol: sotto 0,1 *limpido*, da 1 *molto fosco* (NASA Earth Observatory); in mezzo nessuna
    parola, che per la notte e' peggio di *limpido* (un'ora limpida non fa limpida la notte);
  - Luna, per la banda larga: buona sotto il 25% illuminata, *banda larga al limite* fino al 65%,
    da li' *consigliata banda stretta*: buio, grigio e chiaro dell'osservatorio ING (ADR 0034); il
    25% esatto e' gia' grigio, come nel calendario. Conta da quando sorge (-0,833 gradi
    sull'altezza topocentrica, USNO; ADR 0035), come ESO, astroplan e lo scheduler di N.I.N.A.;
    i tre numeri sono la regola della Luna delle Impostazioni ([`effemeridi.md`](effemeridi.md)),
    e cambiarla riscrive subito la previsione del sito predefinito. La
    riga dice le ore in cui e' su e cosa resta nelle altre (Marco, 12/10/2026): "Luna al 55% dalle
    23 · banda larga fino alle 23". Il calendario della Luna usa gli stessi tre gradini
    (`effemeridi.md`). Di fabbrica 25 e 65, dall'orizzonte; i due gradini si cambiano nelle
    Impostazioni, una casa sola per Meteo e calendario (Marco, 24/10/2026; `config.moon_rule`,
    prova `test_weather_and_calendar_read_the_same_setting`). Su tutta la notte, solo il dato.
    Nessuna soglia al
    75% per la banda stretta: e' un'abitudine riportata da una fonte sola (Telescope Live), non una
    convenzione.
  - visibilita': niente sotto 1 km, la nebbia (FAA-H-8083-28, 18.1.1: "less than 5/8 sm (1 km)";
    METAR FG sotto 1000 m); da 1 km
    in su e' foschia e non ha parola sua. Arriva in metri da Open-Meteo e si scrive in km;
    ECMWF non la da' (misurato il 12/10/2026: `null` a ogni ora) e la carta dice *Non
    disponibile*: un modello non prende il valore di un altro. Il suo grafico va da 0 a 20 km
    anche in una notte piu' limpida e cresce con la radice del valore (`axis_curve: sqrt`,
    foglio v36 di Design): lineare, la soglia di 1 km starebbe sul fondo. L'archivio delle notti passate
    non la chiede.
  Neutri, senza parola: nuvole medie e alte, temperatura, punto di rugiada, vento a 700 hPa (si
  confronta col solito del sito), polveri. L'umidita' resta nelle ore, per il cielo; la sua carta
  e quella del vento a 200 hPa sono uscite (Marco, 12/10/2026): ripetevano la condensa e il jet
  stream.
- **L'ordine d'importanza** lo scrive il backend: le nuvole, poi le misure giudicate da "niente" a
  "buona", a pari parola quella che comincia prima, poi i neutri. Vale per gli *Altri fattori*;
  **le carte stanno sempre allo stesso posto** (Marco, 13/10/2026, come la tavola v37): nuvole,
  nuvole basse, condensa, pioggia, visibilita', vento, seeing, jet stream, aerosol, e in piccolo
  temperatura e punto di rugiada, polvere, vento a 700 hPa (*stanno sempre allo stesso posto*,
  `frontend/tests/meteo.test.tsx`). **I valori della notte, i picchi e quelli di ogni ora sono
  interi**, come nelle tavole v37; pioggia, seeing, visibilita' e lo scarto della condensa
  tengono un decimale (la soglia della condensa cambia ogni ora, l'intero la attraverserebbe),
  l'aerosol due. Un numero scritto resta dal lato della soglia dove sta il valore vero: un jet a
  125,6 non si scrive "126" (la dichiarerebbe); per la condensa e' la soglia a stare dalla parte
  dello scarto. Li arrotonda chi scrive la vista; la parola dell'ora viene dal valore vero
  (`judge.shown_values`). Il valore della notte e' la media
  delle ore che hanno un numero (la pioggia, il totale); il picco e' l'ora peggiore; se una misura
  copre solo parte della notte lo dice, cosi' una media parziale non passa per intera.
- **In Dashboard sei carte del meteo, sempre le stesse e allo stesso posto** (Marco, 12/10/2026):
  nuvole, seeing, jet stream, vento, condensa, aerosol. Sono le carte del Meteo in piccolo, stesso
  mattone; quella delle nuvole non ha la riga del giudizio, perche' la sua parola e' il verdetto in
  testa. La trasparenza come carta non c'e'; temperatura, umidita', pioggia e nuvole basse si
  leggono nel Meteo. I testi stanno in `frontend/src/i18n/it-dashboard.ts`.
- **La prossima notte buona** (passo 33.4, 18/11/2026; tavola Dashboard, notte coperta): a notte
  `nogo` la riga sotto le ore di posa dice la prima notte dopo stanotte giudicata `go`, fra le sette
  del Meteo, con le sue ore di posa; nelle notti di tendenza senza ore, che la tendenza non legge.
  Nessuna notte buona fra le sette: la riga non la dice. `next_good` di `GET /tonight`, scelta
  fra verdetti scritti (`weather.next_good_of`), niente calcolo.
- **Il racconto della notte** (passo 13.1, 24/11/2026; tavola v82, Meteo.dc.html:460-499; Marco
  27/10 l'ha voluto, la tavola e' la specifica, testi compresi). Lo scrive `weather/events.py`
  con la previsione (`summary_json.events`, `GET /weather` `nights[].events`): un evento per riga,
  dal tramonto all'alba, in ordine d'istante vero (la notte del cambio d'ora compresa), a parita'
  di minuto prima il cielo, poi il verdetto, poi il resto. Le soglie sono quelle di sopra, nessuna
  nuova; il numero nuovo e' uno solo, i 30 gradi della culminazione.
  - **Dalle fasce del Sole al minuto**: tramonto e alba (i bordi interni del giorno), inizio e
    fine del buio astronomico con l'ora in cui finisce; senza buio, niente buio.
  - **Dalle ore del buio** (`verdict.window`, ADR 0035: buio, o Sole sotto -12°, o Sole sotto
    l'orizzonte): un evento per tratto di una parola della Trasparenza (70/40), col minimo del
    tratto; le ore senza nuvole un tratto «Nuvole non disponibili» fino alla prima nota; le
    nuvole che cambiano classe (25%, 50%: oltre la nuova, sotto la vecchia); il massimo delle
    raffiche; il seeing minore (solo il numero di Meteoblue: senza, niente evento); dove la Luna
    comincia e smette di stare sopra la soglia della regola, se pesa (grigia o chiara) e non per
    tutto il buio, con la parola della sua luce piu' forte.
  - **Da tutte le ore disegnate**, poi tagliate dal tramonto all'alba: la pioggia che inizia e
    finisce, la prima ora di condensa (scarto sotto la soglia di quell'ora, che l'evento dice).
  - **Dalle effemeridi** ([`effemeridi.md`](effemeridi.md)): sorgere e tramonto della Luna, con la
    sua luce al sorgere; sorgere, tramonto e culminazione di Saturno, Giove, Marte e Venere. Un
    pianeta culmina se il suo punto piu' alto e' dentro la notte e dall'altezza
    minima del Planner, l'Impostazione `planner_alt_deg` (di fabbrica **30 gradi**, massa d'aria 2,
    ADR 0022; [`planner.md`](planner.md)): cambiarla riscrive subito il Meteo (Issue #141).
  - **Notti di tendenza**: nessun evento, come nessuna ora. Il telefono mostra prima «i momenti
    che contano» (buio, verdetto, Luna, Luna sulla banda larga): `key_moment`, scritto qui.
  `test_weather_events.py`, `test_each_night_carries_its_events_from_sunset_to_sunrise_with_the_moon_and_the_planets`.
- **Tre notti piene, poi tendenza fino alla settima** (Marco, 26/9/2026): le ore e le misure delle
  prime tre notti, dalla quarta il verdetto, le nuvole, le ore di buio, l'accordo e la Luna (effemeride, non previsione; tavola v82), detti
  «tendenza» col bordo tratteggiato (tavola v139: la frase «meno affidabile» e' tolta). Nessuna fonte trovata
  dice un giorno preciso in cui la previsione ora per ora smette di valere: e' una scelta di
  prodotto, non una soglia.
- **Il vento in quota non ha giudizio: si confronta col solito del sito.** Il progetto di prima
  lo faceva pesare oltre il 60esimo percentile, un numero scelto sul suo archivio: nessuna
  convenzione pubblica dice quando il vento a 700 hPa rovina una notte. La notte dice quante notti
  su dieci dell'ultimo anno, **da quel sito**, avevano meno vento nelle ore su cui si giudica la notte; la distribuzione si
  chiede una volta l'anno (`weather_climate`) e sotto 250 notti non si scrive, e il confronto tace
  (ADR 0039: quantili senza ipotesi su notti autocorrelate).
- **Quanti modelli sono d'accordo** si dice accanto al verdetto (Marco, 26/9/2026): e' cio' che fa
  capire quanto fidarsi di una notte senza cambiare modello a mano.
- **La Luna non pesa nel punteggio, decide la ripresa** (ADR 0020): banda larga o solo banda
  stretta, ora per ora. Per la planetaria e la Luna il plenilunio non e' un difetto. Il totale delle nuvole e' quello del modello, mai
  ricalcolato dagli strati.

**Quando si scarica.** La previsione appena c'e' un sito predefinito (o cambia), poi ogni tre ore in
sottofondo, e a richiesta col pulsante. Lo
storico **da solo, dopo la scansione, in sottofondo** (Marco, 25/9/2026). Fuori dalla lettura dei file comunque: il pacchetto
`astrolog.weather` sta accanto alla spina e i due non si conoscono, e una scansione senza rete va
avanti uguale.

**Dove si scrive.** Una tabella sua, `weather_nights`, per sito, notte, tipo (previsione o storico) e
fonte, con la serie ora per ora come arriva (lo storico col suo riassunto). Le notti della
previsione pronte per la pagina stanno in `weather_view`, derivata: la riscrive il giro del meteo
(`weather/view.py`) dopo previsione e cielo, unendo per ogni modello aerosol, seeing e Luna, coi
giudizi e l'accordo gia' fatti. Una lettura non calcola mai. Non sta
nella tabella delle notti, che spazza le notti senza frame -- e la notte di domani non ne ha ancora.
Si tiene cio' che l'app usa, mai la risposta intera del servizio.

**A mani vuote.** Il meteo funziona appena c'e' un sito predefinito, senza chiavi. Il primo avvio ha un
passo facoltativo per la chiave Meteoblue, saltabile; la stessa chiave si cambia nelle Impostazioni,
non si mostra mai intera e si prova sul conto prima di salvarla. Sotto i dati, le attribuzioni che i
servizi chiedono: "Weather data by Open-Meteo.com", e per CAMS la frase della licenza
Copernicus con l'anno dei dati; meteoblue quando il seeing viene da li'.

**La pagina nel disegno** (tavola v82, passo 13, 23/11/2026; sul foglio nuovo dalla tavola v139,
44.3.2.5, 20/12/2026): una notte alla volta; la striscia delle sette notti col modello e
Aggiorna; la notte con le **Ore di posa** come numero grande, il verdetto, la Luna e il cielo;
*Come va* accanto; le carte delle misure sempre al loro posto, la stessa `CardMeteo` della
Dashboard; le altre misure senza giudizio. Il grafico usa i pezzi comuni della Dashboard e la
stessa chiave delle fasce, che dice solo le fasce della notte. Senza nuvole complete il verdetto
dice «Non valutabile: nuvole incomplete.»; in una notte di tendenza *Come va* dice «Tendenza:
senza dettaglio orario.», in una notte senza buio «Niente buio: ore col Sole sotto
l'orizzonte.». Il telefono resta quello della v76 fino al passo 48. Le differenze dalla tavola stanno in
`handoff/differenze-dalle-tavole.md`, sezione Meteo. I grafici
disegnano solo cio' che il backend manda: le ore da disegnare (`shown`), la scala di ogni carta
(`axis_*`), il giudizio di ogni ora (`levels`) e le fasce del Sole al minuto per il crepuscolo
(`sky_bands`, scritte con la previsione come la Luna ogni 15 minuti; tavola v82, 23/11/2026).

## Il Sole: i giorni al posto delle notti (passo 46.11, 30/12/2026)

La stessa previsione per chi riprende il Sole: `days` di `GET /weather`, `weather/day_view.py`,
tabella `weather_day_view`; la serie grezza sta in `weather_nights`, tipo `day`. Aspetto: tavola v139,
`Meteo.dc.html` con obiettivo Sole. L'attivita' del Sole: [`sole.md`](sole.md).

| richiesta | prova |
|---|---|
| Passo da Deep sky a Sole e vedo sette giorni: oggi fino al tramonto, poi da domani | `test_today_stays_first_until_its_sunset_then_tomorrow`, `test_seven_days_are_whole_from_tomorrow_even_far_west`, *si passa al Sole e si torna: giorni in testa, il giorno, le misure del giorno* |
| Il giorno conta le ore intere dall'alba al tramonto | `test_only_the_whole_hours_with_the_sun_up_are_judged`, `test_a_day_without_a_whole_hour_keeps_the_hours_the_sun_touches` |
| Leggo quante ore buone ci sono, quando, e il seeing migliore fra quelle | `test_a_clear_morning_and_a_cloudy_afternoon`, `test_two_clear_stretches_are_two_spans`, `test_a_sun_that_sets_after_midnight_leaves_two_spans`, `test_the_best_seeing_is_looked_for_among_the_good_hours`, *le ore buone, quando, il seeing migliore e i modelli* |
| Senza le nuvole di tutte le ore il giorno non si valuta | `test_an_hour_without_clouds_leaves_the_day_without_a_verdict` |
| Le misure si dicono di giorno, senza condensa ne' Luna | `test_the_measures_of_a_day_leave_out_the_dew_and_the_moon`, *niente condensa fra le carte ne' fra i fattori* |
| Dove il Sole non sorge, o non tramonta, lo dice | `test_where_the_sun_does_not_rise_no_hour_is_judged`, `test_where_the_sun_does_not_set_the_day_ends_at_midnight` |
| Sotto il grafico leggo le ore, ognuna al suo posto, anche in tendenza | *le ore sotto stanno al loro posto anche se si parte da un'ora dispari; in tendenza ci sono* |
| Scelgo su cosa si apre il Meteo | `test_the_route_says_the_days_and_what_the_page_opens_on`, *si sceglie Sole e si salva; ritoccare la scelta accesa non scrive* |

- **Quali ore** (Marco, 30/12/2026): dall'alba al tramonto, non «col Sole alto» della tavola. A 45
  gradi nord il Sole di dicembre arriva a 21, e la AAVSO scrive che molti osservatori trovano il
  seeing migliore «in the morning after sunrise», e consiglia il Sole basso invece del mezzogiorno
  (*Solar Observing Guide* V1.1, p. 13 e Appendice A, p. 20). Contano le ore intere (alba 07:05: dalle 08);
  se non ce n'e' nessuna, quelle che il Sole tocca. A schermo: «di giorno».
- **Ora buona** (Marco, 30/12/2026): la sua Trasparenza e' da 70, la soglia e le regole che
  azzerano della notte (ADR 0034). Il numero grande le conta; niente «ore di posa», il Sole si
  riprende a filmati.
- **Il verdetto e' quello dell'ora migliore** (Marco, 30/12/2026), non della media: al Sole basta
  un'ora, e una mattina limpida prima delle nuvole con la media usciva «non adatta». La media resta
  fra i fatti, «Trasparenza del giorno». In tendenza il verdetto e' lo stesso, senza le ore.
- **Il seeing di giorno**: stesso numero di Meteoblue e stesse parole della notte, buono fino a 2"
  (Marco, DECISIONI v32). La pagina di meteoblue non dice se il numero vale di giorno ne' se conta
  il suolo scaldato dal Sole (letta il 30/12/2026): la guida lo dice.
- **Fuori di giorno**: condensa e punto di rugiada, Luna, campionamento dei setup, racconto. Il
  vento a 700 hPa non si confronta col solito, che e' fatto di notti. La temperatura e' la massima.
- **`weather_opens`**: `deep_sky` di fabbrica, o `sun`; il cambio nella pagina non la tocca.
