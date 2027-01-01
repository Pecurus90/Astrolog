# Statistiche -- contratto

**I confronti nel tempo**: un anno accanto a un altro, le stagioni, i setup, i filtri, il cielo del
sito. Notti e Archivio mostrano le cose com'e' andate; qui si interrogano. Decisioni: ADR 0024 (con
la Trasparenza di ADR 0034); aspetto: tavola v139 `Statistiche.dc.html`. Rotte: `GET
/api/v1/statistics`, `/statistics/quality`, `/statistics/seasons` (`api/statistics.py`).

## Cosa chiede l'utente

| richiesta | prova |
|---|---|
| Apro Statistiche e vedo l'ultimo anno accanto a quello prima, al sito di casa; ogni scelta (anno, tutti gli anni, anno accanto, sito, setup) la cambio | `test_left_alone_it_shows_the_last_year_beside_the_one_before_at_home` |
| Delle notti buone al mio sito, in quante sono uscito | `test_the_good_nights_count_shot_or_not_and_say_how_many_you_used`, `test_nights_before_the_first_one_are_neither_good_nor_waited_for` |
| Ogni notte degli anni in cui ho ripreso ha il suo meteo, anche quelle in cui non sono uscito; se manca ancora me lo dice | `test_the_nights_without_frames_of_the_years_you_shot_are_filled_from_the_first`, `test_a_night_the_archive_refused_is_not_waited_for`, `test_a_night_that_came_without_a_vote_is_not_waited_for`, `test_a_year_without_nights_between_two_is_not_waited_for` |
| Con l'anno in corso il confronto si ferma allo stesso giorno; un anno finito si confronta intero | `test_while_the_year_runs_the_other_stops_on_the_same_day`, `test_a_finished_year_is_compared_whole` |
| Quanto buio ho usato delle notti in cui sono uscito | `test_the_dark_counts_once_for_each_setup`, `test_a_night_without_dark_stays_out_of_the_yield` |
| Il calendario dell'anno: le ore di ogni notte, le notti buone perse, quelle passate altrove o con un altro setup | `test_the_calendar_says_what_each_night_was`, `test_with_every_year_the_calendar_draws_the_one_asked` |
| Le ore notte per notte e sommate lungo l'anno, col setup nuovo segnato la prima notte | `test_the_hours_are_drawn_night_by_night_and_added_up`, `test_with_every_year_the_bars_are_months`, `test_the_bar_of_the_month_under_way_stays_on_the_axis`, `test_a_setup_new_to_the_site_is_marked_on_its_first_night` |
| FWHM, HFD ed eccentricita' notte per notte, un anno sull'altro o un setup sull'altro | `test_two_years_overlap_on_the_day_of_the_year`, `test_two_setups_are_laid_one_over_the_other`, `test_the_line_is_a_moving_median_and_breaks_on_a_hole`, `test_one_setup_alone_is_not_compared` |
| Il cielo del sito per mese e per ora, con e senza Luna, e il Bortle misurato | `test_the_site_s_sky_per_month_and_per_hour`, `test_the_sky_is_split_by_the_moon`, `test_the_moonless_sky_is_kept_by_the_hour_of_the_site`, `test_the_measured_bortle_is_offered_until_the_site_has_it` |
| Mesi per anni, una misura alla volta, con la media dei mesi e le stagioni; una casella vuota dice perche' | `test_the_grid_counts_good_nights_and_nights_out`, `test_the_sky_counts_every_night_and_the_frames_only_those_shot`, `test_the_grid_follows_the_setup`, `test_the_mean_leaves_out_the_month_under_way`, `test_the_winter_carries_the_december_before`, `test_a_winter_whose_weather_is_never_asked_does_not_lower_the_good_nights`, `test_the_seeing_says_from_when_it_was_kept` |
| Le ore per filtro e per setup | `test_the_filters_go_from_the_most_used_and_stack_on_it`, `test_each_setup_has_its_hours_and_its_fwhm_in_both_units` |
| A schermo: le scelte restano nell'indirizzo; ogni grafico si legge col puntatore, col dito e coi tasti; cio' che manca lo dice con parole | *le scelte vanno nell'indirizzo, e un sito nuovo lascia cadere le altre*, *ogni notte dice cos'e' stata, al passaggio e con le frecce*, *il meteo che manca si dice: tutto, o quante notti*, *un setup senza notti nell'anno: ogni carta lo dice, e il cumulato resta*, *la griglia: notti buone e di ripresa, la media, le stagioni, e il perche' del vuoto* |
| Senza notti la pagina lo dice, senza inventare zeri | `test_without_nights_the_page_has_only_its_choices` |

## L'unita'

- **Notte x setup**, mai la notte sola: chi riprende con due setup insieme mescolerebbe due
  strumenti. Due anni si sovrappongono sul **giorno dell'anno**, mai sulla data.
- Un anno o un setup si riassumono con la **mediana delle mediane** delle loro notti: ogni notte un
  voto, lunga o corta. Quartili da 4 frame in su (ADR 0024); sotto, solo il punto.
- FWHM e HFD **allo zenit** (misure.md); i frame senza massa d'aria restano fuori e si contano
  (`no_airmass`). In secondi d'arco si confronta fra setup, in px no.
- Gli stessi frame di Notti (`counts.COUNTED`): copie e frame usciti dai conti fuori.

## Le notti buone

- **Buona** = Trasparenza da 70 (ADR 0034) al sito, ripresa o no. **Persa** = buona, e nessun frame
  quella notte, a nessun sito e con nessun setup: una notte passata altrove non e' persa.
- Il meteo osservato non ha aerosol: il voto dello storico e' **senza aerosol**, detto una volta
  nella pagina e non notte per notte, perche' vale per tutte.
- Si chiede il meteo dalla **prima notte del sito**, e solo negli anni con notti
  (`weather.history.fill`): un anno vuoto in mezzo, o un file con l'orologio sbagliato, non scarica
  decenni. Prima della prima notte una notte non e' ne' buona ne' persa. Le notti riprese hanno la
  precedenza, una chiamata per giro in tutto.
- Una notte il cui meteo deve arrivare (`waiting`) non entra in nessun conto, e si dice quante sono.
  Arrivato senza voto (il Sole non tramonta, o l'archivio non da' le nuvole) non si aspetta: la notte
  non e' buona, e la sua Trasparenza manca.

## La resa del buio

Tempo dei frame diviso il buio astronomico delle notti in cui sei uscito. Il buio conta **una volta
per notte e setup**, come le ore: con due setup insieme la resa non passa il cento per cento. Le
notti senza buio astronomico (estate al nord) restano fuori da tutte e due le parti.

## I grafici

- Il **setup nuovo** si segna sulla sua prima notte al sito, tranne il primo di tutti: un salto si
  spiega, non sembra un miglioramento.
- La linea della capacita' e' la mediana mobile di 7 notti di un setup, spezzata dopo un buco di 26
  giorni (tavola v139): nessuna linea sopra notti che nessuno ha misurato.
- Il cielo e' del posto, non del setup: SQM con la regola del Bortle misurato (sito.md): bias noto,
  Sole sotto -18 gradi, oggetto sopra 30. Senza Luna: sotto -5 gradi. Con la Luna: sopra
  l'orizzonte. In mezzo, nessuna delle due.
- Gli assi li da' il backend, coi valori tondi; la pagina disegna.

## Le stagioni

- **Meteorologiche** (NOAA NCEI): mesi interi, l'inverno porta il dicembre dell'anno prima.
- Notti e ore si contano: la loro media lascia fuori il mese e la stagione non finiti, se ce ne sono
  di interi. Le altre sono mediane: tutte le notti insieme.
- Un inverno a cavallo di un anno senza notti non ha tutto il suo meteo, e non lo avra': nelle notti
  resta fuori dalla media; se sono tutti cosi', le notti buone non si dicono.
- Trasparenza e seeing contano **ogni** notte (il cielo del sito), le misure dei frame solo quelle
  riprese. Il seeing c'e' da quando AstroLog lo tiene: quello di Meteoblue, la media nel buio della
  previsione di quella notte (`weather/sky.py`).
- Il colore va dal peggio al meglio della griglia, a cinque passi.

## Dove si scrive

`night_rig_shots`, `night_rig_measures`, `night_sky_hours` (`pipeline/night_rigs.py`), insieme a
`night_measures` e sugli stessi frame; il meteo in `weather_nights`; il buio in `night_moons`. La
rotta sceglie e somma righe gia' scritte, come `/year`.

## Fuori

Nessuno scarto di frame, nessuna classifica fra oggetti, nessun voto d'insieme, nessuna correlazione
col meteo; niente SNR, stelle e fondo cielo (dipendono dall'oggetto). Il telefono al passo 48.
