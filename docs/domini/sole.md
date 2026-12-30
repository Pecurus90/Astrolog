# L'attivita' del Sole -- contratto

**Com'e' il Sole oggi, e cosa ne arriva di notte**: macchie, brillamenti, regioni attive, Kp a tre
giorni, aurora dal mio sito. Carta «Sole» della Dashboard, dall'altra parte della Luna; aspetto:
tavola v139 `Dashboard.dc.html` 55-72. Quando riprenderlo, col seeing di giorno: [`meteo.md`](meteo.md), "Il Sole". Il
corpo, le ore, la foto: [`sistema-solare.md`](sistema-solare.md).

**Fonte: NOAA SWPC, sola** (Marco, 30/12/2026): <https://services.swpc.noaa.gov>, senza chiave, di
pubblico dominio («may be used without charge for any lawful purpose», weather.gov/disclaimer; mai
detto come se fosse nostro ne' approvato da NOAA). Confronto sui 30 giorni fino al 30/12/2026: Kp
contro GFZ Potsdam, 215 valori su 235 entro un terzo, stessa parola in 230, 3 oltre un punto; numero
di Wolf contro SIDC, media 53,5 e 52,6, scarto medio di un giorno 6,9.

## Cosa chiede l'utente

| richiesta | prova |
|---|---|
| Quante macchie ci sono, contate, e in quante regioni | `test_the_spots_are_those_counted_and_the_number_noaa_s`, *l'attivita', le macchie contate, le pillole, l'alba e il tramonto di oggi* |
| Un file in ritardo non passa per un Sole senza macchie | `test_regions_late_do_not_pass_for_a_clean_sun`, `test_a_day_without_spots_is_zero`, *senza macchie contate il numero grande e' quello di Wolf, detto una volta* |
| Quanto e' attivo il Sole, con la parola di NOAA, e il brillamento piu' forte | `test_the_word_for_the_activity_is_noaa_s`, `test_the_strongest_flare_of_the_last_day` |
| Senza un satellite che guarda non si dice «molto bassa» | `test_without_a_satellite_looking_no_word_is_said`, `test_a_flares_file_no_longer_arriving_is_no_word_either` |
| Le tre regioni piu' grandi, numerate sul disco dove sono all'ora della foto | `test_the_three_largest_regions_and_their_order_never_changes`, `test_the_regions_on_the_disc_where_noaa_draws_them`, *le regioni in elenco coi numeri del disco, nel loro posto; dietro il bordo nessun segno* |
| Le protuberanze, sulla foto in Hα di oggi | *la foto in luce bianca o in H-alfa, qui con le protuberanze oltre il bordo* |
| Il Kp di adesso e di tre giorni del mio sito, di giorno e di notte | `test_the_kp_covers_three_of_the_site_s_days`, `test_the_kp_now_is_the_one_of_the_running_three_hours`, `test_a_kp_is_said_by_its_whole_number`, `test_three_hours_that_the_file_skips_keep_what_was_foreseen` |
| Che Kp serve per l'aurora da qui, e se arriva di notte | `test_the_kp_that_shows_the_aurora`, `test_the_aurora_wants_the_kp_of_the_site_in_a_night`, `test_the_aurora_from_other_places` |
| Quando sorge e tramonta il Sole oggi, anche sopra il circolo polare | `test_the_sun_rises_and_sets_today` |
| Senza rete restano i dati di prima, con la loro ora | `test_asked_again_after_an_hour_or_half_an_hour_if_it_failed`, `test_an_answer_that_is_not_theirs_leaves_what_there_was`, *senza Kp lo dice, e i dati fermi dicono da quando* |
| La carta, la foto o i numeri che non ci sono lo dicono | *la carta che non c'e' dice perche'*, *la foto che manca si dice*, *il file della foto che non arriva si dice, senza ringraziare chi l'ha fatta*, *senza i numeri del giorno nessun numero grande, e l'elenco dice perche'* |

## I file (`solar_activity.py`, tabella `solar_data`)

Una riga per file; ogni ora, mezz'ora dopo un errore; un giro fallito lascia i dati di prima.

| file | cosa se ne legge |
|---|---|
| text/daily-solar-indices.txt | gli ultimi quattro giorni chiusi (UTC): numero di Wolf, flusso radio a 10,7 cm |
| json/solar_regions.json | le regioni con macchie degli stessi giorni, tolte quelle con `status` «d», gia' dietro il bordo |
| json/goes/primary/xray-flares-7-day.json | classe e ora del massimo di ogni brillamento |
| json/goes/primary/xray-flares-latest.json | l'ultimo minuto in cui il satellite ha guardato |
| products/noaa-planetary-k-index-forecast.json | il Kp a tre ore, misurato e previsto |

## Le regole (`api/sun_card.py`)

- **Macchie contate, non l'indice** (Marco, 30/12/2026): il numero grande sono le macchie; il numero
  di Wolf (NOAA: 10 per ogni regione piu' le macchie) sta in una pillola. Vale il giorno piu'
  recente in cui le due cose tornano fra loro (nel dicembre 2026, 29 giorni su 29 senza le regioni
  «d»); se non torna in nessuno, il numero grande e' quello di Wolf, col suo nome.
- **Attivita'** (glossario SWPC, «solar activity»), sui brillamenti delle ultime 24 ore: molto bassa
  sotto C; bassa C; moderata 1-4 M sotto M5; alta 5 o piu' M, o 1-4 da M5; molto alta 5 o piu' da M5.
  Dati del satellite piu' vecchi di tre ore: «Attività non disponibile».
- **Regione complessa**: gamma o delta nella classe di Mount Wilson (glossario SWPC). «Appena
  comparsa»: vista quel giorno per la prima volta. Ordine: area, macchie, numero.
- **Posto sul disco**: latitudine e longitudine di Carrington contro il meridiano centrale (IAU)
  all'ora della foto, con l'asse; in `GET /planner/sun/{light}`. Dietro il bordo a quell'ora:
  nessun segno.
- **Kp intero**, adesso e in ogni casella: 5- e' gia' 5 (G1), 9- ancora 8 (G4, scale NOAA).
  Attivo da 4 (prima allerta SWPC), tempesta geomagnetica da 5. 24 caselle da quella in cui cade la
  mezzanotte del sito; di notte se il Sole vi scende sotto -12 gradi. Una casella appena
  finita, che NOAA toglie finche' non e' misurata, tiene il valore di prima; dove non c'era niente
  resta vuota.
- **La carta** (`sun_card`) la scrive il giro: ogni ora, coi dati nuovi, al giorno nuovo del sito,
  quando il sito si sposta. `GET /sun/activity` la legge. Dati piu' vecchi di tre ore: lo dice.

## L'aurora (`ephemeris/geomagnetic.py`)

Latitudine geomagnetica di dipolo, polo IGRF-14 portato al 2027 (80,87 N 72,84 W). Il Kp che serve e'
il minore fra:

- le scale NOAA G2-G5: vista di solito da 55 gradi con Kp 6, 50 con 7, 45 con 8, 40 con 9;
- il bordo dell'ovale (SWPC, *Tips on Viewing the Aurora*): 66 gradi con Kp 0, 2 in meno a ogni passo.

Sotto i 40 gradi non si vede. Vicenza sta a 45,7: Kp 8. La tavola diceva 7, un numero di prova. Le
nuvole e la Luna non entrano.
