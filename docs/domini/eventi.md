# Gli eventi del cielo -- contratto

**Cosa succede nel cielo del mio sito, a che ora e per quanto**: satelliti davanti al Sole e alla
Luna, eclissi, pianeti nascosti dalla Luna, incontri, ombre delle lune di Giove. Aspetto: tavola
v139 `componenti/PlannerEventi2.dc.html`. Solo informazione: non entrano nel piano che legge
N.I.N.A. e non lasciano buchi (Marco, 7/12/2026). Niente posti consigliati (Marco, 29/12/2026).

## Cosa chiede l'utente

| richiesta | prova |
|---|---|
| Quando la ISS passa davanti al Sole o alla Luna, al decimo di secondo | `test_the_transit_photographed_in_2004_is_found_to_the_tenth_of_a_second`, `test_the_iss_passed_over_venus_that_day` |
| So se sono nella striscia, o di quanto e verso dove spostarmi | `test_the_strip_is_where_the_disc_is_touched`, `test_the_time_to_cross_the_whole_disc_is_the_one_of_the_line` |
| Le eclissi di Sole dal mio sito: contatti, grandezza, altezza | `test_the_sun_is_eclipsed_when_and_as_much_as_published`, `test_a_ring_when_the_moon_is_too_small` |
| Le eclissi di Luna, penombra compresa | `test_the_moon_enters_the_shadow_when_espenak_says`, `test_a_faint_one_is_measured_by_the_penumbra` |
| Quando la Luna nasconde un pianeta, e da che lembo | `test_a_planet_vanishes_and_returns_between_its_contacts`, `test_saturn_over_london_as_the_baa_foresaw`, `test_a_growing_moon_hides_with_its_dark_edge_and_a_waning_one_with_the_bright` |
| Quando due corpi sono piu' vicini | `test_two_bodies_are_nearest_when_the_imcce_says` |
| Quando un'ombra attraversa Giove, e se c'e' anche la sua luna | `test_a_shadow_enters_and_leaves_when_the_imcce_says`, `test_the_moon_crosses_after_its_shadow_before_opposition_and_before_it_after` |
| Cio' che dal mio sito sta sotto l'orizzonte non si dice | `test_an_eclipse_on_the_other_side_of_the_earth_is_not_told`, `test_a_station_under_the_horizon_of_the_sun_is_no_transit` |
| Un satellite dall'altra parte del cielo non e' un transito | `test_a_station_on_the_other_side_of_the_sky_is_no_transit` |
| Anche col disco che tramonta so di quanto sono fuori | `test_a_disc_on_the_horizon_still_has_a_strip` |
| Un transito col disco appena sorto non si perde | `test_a_disc_that_rises_during_the_pass_is_looked_at` |

## La pagina (Marco, 19/10/2026; `PlannerEventi*.ts*`, solo computer)

- **Modo Eventi** del Planner, per il sito attivo: lista per data dal piu' vicino, tipo e periodo
  in tendina, i passati della settimana in fondo. `?evento=<id>` apre un evento; vuoto o sparito, il prossimo.
- **Il cielo**: il disco com'e' a quell'ora, cio' che lo attraversa o lo copre dove dice il backend,
  il campo del setup scelto, in scala. Una linea fuori dal disco si disegna accanto, non in scala.
- **Satelliti**: ora al secondo, durata, diametro, larghezza della striscia, distanza dalla linea
  centrale e verso; «sei nella striscia» / «fuori di {d} km» / «sei al bordo della striscia» (sotto i 50 m
  fuori: mai «0 km»). Riga sempre: «Orbita del {data}: la previsione
  si rifa' a ogni orbita nuova.».
- **Eclissi**: contatti, «Grandezza» («dal sito» solo col Sole), altezza, «al massimo, {ora}»,
  credito a Espenak.
- **Occultazioni**: sparizione e ricomparsa, lembo.
- Altezza giudicata con l'altezza minima di pianeti, Luna e Sole; sul Sole l'avvertenza del filtro.
- Stati: «Nessun evento visibile da {sito} nei prossimi {n} giorni.»; «Orbite dei satelliti non
  scaricate: niente transiti.» (se non ce n'e' nessuna; se ne manca o e' vecchia qualcuna «Orbite dei
  satelliti non aggiornate.») con Riprova; «Gli eventi dipendono da dove sei.»; «Eventi in calcolo».
  Satelliti e ombre dicono fino a che giorno sono cercati, se il periodo va oltre.
- **Cio' che capita spesso non copre il resto** (29/12/2026, `everyday`): in «Tutti i tipi» non
  stanno le ombre di una luna sola ne' gli incontri sempre bassi; si trovano scegliendo il loro tipo.
  Da un sito a 45° nord: in tre anni 39 incontri alti e 88 bassi, in uno 89 ombre sole e 9 doppie.

## Chi scrive e chi legge (`api/sky_events.py`, `api/planner_events.py`)

- **Li scrive il giro in background** in `sky_events`, `GET /planner/events` li legge. Due parti: i
  satelliti si rifanno a ogni orbita nuova e ogni giorno, gli altri ogni lunedi' (15 secondi, 240
  eventi da un sito a 45° nord). Un sito spostato, un'altra altezza minima: si rifa' tutto.
- **Fin dove**: satelliti 14 giorni, ombre su Giove un anno, il resto tre anni; la settimana
  passata resta in lista.
- **Orbite** ogni 6 ore, tre domande, in CSV come chiede CelesTrak; al primo rifiuto il giro si
  ferma e riprova dopo 2 ore. «Riprova» (`POST /planner/events/refresh`) vale una volta ogni 2 ore,
  il loro passo. Un giro fallito lascia l'orbita di prima.
- **Conto alla rovescia** (`at`): il massimo di un'eclissi, o l'istante visibile piu' vicino se al
  massimo e' sotto l'orizzonte; la prima sparizione o ricomparsa che si vede; di un incontro
  l'istante piu' stretto fra quelli buoni; di un'ombra quando Giove e' gia' utile.
- **Di giorno** si vedono Mercurio e Venere, gli altri pianeti no: un'occultazione di Nettuno a
  mezzogiorno non si dice.
- **Nuvole** all'ora dell'evento dalla previsione del modello scelto, entro mezz'ora; oltre, non
  previsto.

| richiesta | prova |
|---|---|
| Senza sito, o prima del primo giro, la pagina dice perche' e' vuota | `test_without_a_site_or_its_zone_there_is_nothing_and_it_is_said`, `test_before_the_first_round_the_page_waits` |
| Cambio sito e non leggo gli eventi di quello di prima | `test_a_moved_site_has_no_events_until_they_are_written_for_it` |
| L'orbita nuova aggiorna l'ora; CelesTrak giu' non toglie quella vecchia | `test_a_new_orbit_or_a_new_day_rewrites_the_satellites_and_nothing_else_does`, `test_who_is_refused_stops_asking_and_keeps_what_there_was` |
| Un'eclissi che tramonta prima del massimo mi dice fino a quando la vedo | `test_an_eclipse_that_sets_before_its_maximum_counts_down_to_the_last_that_is_seen` |
| Un pianeta nascosto e' un'occultazione sola, non anche un incontro | `test_a_planet_behind_the_moon_is_told_once_and_not_as_a_meeting`, `test_a_planet_behind_the_moon_does_not_cancel_its_meeting_with_another` |
| Se l'occultazione dal sito non si vede, resta l'incontro | `test_a_planet_hidden_where_nobody_sees_it_is_still_told_as_a_meeting` |
| Una riscrittura caduta a meta' lascia gli eventi di prima e si rifa' al giro dopo | `test_a_rewrite_that_falls_keeps_the_events_and_is_done_at_the_next_round` |
| Due ombre insieme sono un evento loro | `test_two_shadows_together_are_an_event_and_each_alone_an_everyday_one` |
| Le nuvole seguono la previsione | `test_the_clouds_of_the_hour_follow_the_forecast` |

## I satelliti (`ephemeris/satellites.py`)

- **ISS, Tiangong, Hubble**: orbita GP di CelesTrak, conto SGP4. `sgp4` (MIT) c'e' gia': la porta
  Skyfield, quindi **nessuna dipendenza nuova**.
- **Una striscia a terra.** Chi sta sulla linea centrale vede il satellite passare in mezzo al
  disco; ai bordi della striscia lo sfiora. La larghezza e' il cono del disco tagliato dal suolo,
  misurata di traverso alla traccia: col corpo basso si allarga. L'altezza e' quella sul punto
  della linea, non al sito: all'orizzonte mezzo grado fa passare la striscia da 98 a 2500 km.
- «Sei nella striscia» = il centro del satellite tocca il disco dal sito. Distanza e direzione si
  contano a terra, alla quota del sito.
- **Quanto lontano e quanto avanti**: linee entro 80 km, per 14 giorni. Transit Finder parte da
  80 km e dice approssimata ogni previsione oltre 10-14 giorni. In 14 giorni da un sito a 45° nord ne
  sono uscite 3 (orbite del 29/12/2026).
- **Quanto vale l'ora.** Le orbite pubblicate un giorno prima sbagliano la ISS di circa 3 km lungo
  la traccia, a sette giorni di 90: mezzo secondo contro dodici. Di traverso, 0,1 km contro 1,1. Misura nostra
  sugli archivi 2003-2004 di CelesTrak. Per questo la data dell'orbita si dice sempre.
- **Diametro**: dal lato piu' lungo (ISS 109 m, Tiangong 55 m, Hubble 13,2 m).

## La mappa, il calendario, l'orologio (passo 45.3)

| richiesta | prova |
|---|---|
| Vedo la striscia sulla mappa, e chi sta sulla linea vede il satellite in mezzo al disco | `test_who_stands_on_the_map_s_line_sees_it_through_the_middle_and_on_an_edge_grazing`, `test_the_strip_on_the_map_is_the_one_measured` |
| La mappa si chiede solo dove guardo, e una tessera una volta al mese | `test_a_tile_is_asked_once_at_the_address_of_the_policy`, `test_after_a_month_it_is_asked_again_and_the_old_one_stays_when_nobody_answers` |
| So di quanto sbaglia l'orologio | `test_the_offset_is_what_the_clock_lacks_without_the_trip`, `test_a_clock_set_since_is_asked_again` |

- **Striscia** (`track`): linea centrale e due bordi, fino a 400 km dal sito e 61 punti, scritti con l'evento. Dove il
  disco tramonta la striscia finisce.
- **Mappa**: OpenStreetMap (dati ODbL), scelta da Marco il 27/10. Regole di
  operations.osmfoundation.org/policies/tiles: indirizzo esatto, AstroLog si presenta, credito sempre a
  schermo col suo link, tessere tenute almeno 7 giorni (noi 30), mai chieste prima di vederle. Passano dal nostro server
  (`ground_map.py`, `GET /planner/ground/{z}/{x}/{y}`) e stanno in cache; la mappa si apre solo col pulsante,
  perche' le tessere dicono a OpenStreetMap che zona si guarda. Disegno nostro, nessuna libreria. Se
  OpenStreetMap non risponde la pagina lo dice, con Riprova; striscia e sito restano.
- **Calendario**: file `.ics` (RFC 5545) dal primo all'ultimo momento, almeno un minuto, in UTC.
- **Orologio**: una domanda SNTP al gesto, scarto della RFC 5905, par. 8 (`true_time.py`, `POST /planner/clock`). Server
  time.cloudflare.com (Marco, 30/12/2026) («offers its version of NTP for free»), poi time.nist.gov (mai piu' di una domanda ogni 4 s), tutti e due nei
  Crediti; una risposta vale un minuto, o finche' l'orologio non viene regolato. pool.ntp.org no: chi lo
  mette di partenza in un programma deve chiedere una zona sua. La pagina misura il **computer che guarda**, non il NAS. Da
  1 secondo in su dice di sincronizzarlo: un transito dura tanto.

## Le eclissi (`ephemeris/eclipses.py`)

- **Calcolate da noi, con le regole di Espenak** (29/12/2026, precisa «dai canoni di Espenak» di
  `planner.md`): il canone non da' i contatti da un sito, e il suo tempo usa un delta T previsto nel
  2006, oggi 5 secondi oltre il vero. Suoi restano le costanti e il confronto nelle prove; il
  credito a schermo resta «Eclipse Predictions by Fred Espenak, NASA's GSFC».
- Luna k = 0,2725076 per i contatti esterni, 0,272281 per la totalita'; Sole 959,63" a 1 ua; ombra
  della Terra con la regola di Danjon.
- **Grandezza** = quota del diametro coperta. Di una totale di Sole passa 1. Di una di penombra si
  da' quella della penombra.
- Scarto dalla NASA e dall'USNO, tolto il delta T: sotto i 4 secondi il Sole, sotto i 3 la Luna.
- Altezze geometriche, senza rifrazione, come il resto dell'app.

## Occultazioni e incontri (`ephemeris/meetings.py`)

- **Occultazioni**: i pianeti, per il centro del disco. Fuori quelle asteroidali (IOTA: dati loro).
- **Lembo chiaro o scuro**: la meta' del bordo attorno al punto che guarda il Sole e' chiara.
- **Incontri**: Luna con un pianeta, o due pianeti, all'istante della minima distanza («appulso»
  per l'USNO), entro 5°. Nessuna fonte letta pubblica un limite: si cambia in Impostazioni, Planner
  (`planner_meeting_deg`, da 1 a 10°), e il giro li riscrive (`test_how_near_two_bodies_are_to_be_told_is_a_setting`).

## Le ombre su Giove (`ephemeris/jovian.py`)

- Teoria L1.2 dell'IMCCE, nella serie corta di Astronomy Engine (MIT, `galilean/NOTICE`): 75
  termini. DE421 le lune di Giove non le ha.
- L'ora e' quella del **centro dell'ombra**; lo scarto dall'IMCCE e' sotto 10 secondi per Io, 15
  Europa, 40 Ganimede, 90 Callisto.
- Un'ombra oltre il bordo che vediamo non si conta, anche se cade gia' su Giove.
- La luna si nomina solo se sta sul disco (la parte illuminata, come l'IMCCE) insieme alla sua ombra. Nel disegno
  le lune ci sono tutte, come nel Sistema solare ([`sistema-solare.md`](sistema-solare.md), *Le lune di Giove*).
