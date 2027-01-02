# Il Sistema solare nel Planner -- contratto

**Quando e come riprendere un corpo**: Sole, Luna, Mercurio, Venere, Marte, Giove, Saturno, Urano,
Nettuno. L'ora migliore, com'e' il disco, quanto sta nel campo. Aspetto: tavola v139
`componenti/PlannerSolare2.dc.html`. Le soglie stanno in [`planner.md`](planner.md), *Le soglie
dell'utente*; numeri della ripresa e consigli in *I giudizi* e *I consigli*, stesso documento.
Eventi (ISS, eclissi, occultazioni): [`eventi.md`](eventi.md). Attivita' del Sole: [`sole.md`](sole.md).

## Cosa chiede l'utente

| richiesta | prova |
|---|---|
| Diametro, fase, elongazione, asse e longitudine al centro sono quelli di JPL Horizons | `test_each_body_shows_the_face_horizons_says`, `test_the_bright_limb_faces_the_sun` |
| La librazione e' quella vista dal mio sito, non dal centro della Terra | `test_the_moon_from_a_site_is_not_the_moon_from_the_centre_of_the_earth` |
| I conti tornano con gli esempi di Meeus | `test_the_worked_examples_of_meeus`, `test_jupiter_second_system_is_the_one_of_meeus` |
| Quando passa la Macchia Rossa, coi valori delle Impostazioni | `test_the_red_spot_crosses_the_meridian_when_the_second_system_reaches_it`, `test_the_red_spot_drifts_from_the_day_it_was_measured`, `test_the_red_spot_passes_when_the_disc_says_so` |
| La notte del cambio d'ora passaggi e durata della finestra restano giusti | `test_the_red_spot_passes_the_same_in_the_night_the_clock_changes`, `test_the_night_the_clock_changes_counts_its_true_minutes` |
| La prossima opposizione, o la massima elongazione di Mercurio e Venere, anche a poche ore | `test_the_next_best_season_of_a_planet`, `test_a_greatest_elongation_hours_away_is_still_the_next`, `test_the_moon_and_the_sun_have_no_opposition_to_wait_for` |
| L'ora migliore delle prossime 24 ore: il seeing previsto col peso dell'altezza; senza, il punto piu' alto | `test_the_seeing_chooses_the_hour_and_worsens_with_the_air_mass`, `test_half_a_forecast_does_not_choose_the_hour`, `test_jupiter_at_opposition_is_best_at_its_transit` |
| Di giorno solo il Sole, Mercurio e Venere | `test_a_night_body_waits_for_the_sun_to_set_and_venus_does_not` |
| Contano l'altezza minima delle Impostazioni e i bordi del mio sito | `test_the_lowest_altitude_is_the_settings_one`, `test_the_site_edges_cut_the_window` |
| Le prossime notti, ognuna con la sua ora | `test_five_days_ahead_the_first_only_with_what_is_left` |
| Senza sito, o senza fuso, la pagina dice perche' | `test_without_a_site_the_page_knows_why`, `test_a_site_without_a_zone_has_no_night` |

## La faccia di un corpo (`ephemeris/globe.py`)

- **Rotazione IAU, non le serie di Meeus** (29/12/2026, supera «Meeus cap. 29, 42, 43, 45, 53»): polo e
  meridiano di IAU WGCCRE 2015 (Archinal et al. 2018), una formula sola per nove corpi, la stessa
  di Horizons. La Luna usa la serie 2009, che il rapporto 2015 rimanda alle effemeridi numeriche.
  Meeus resta come seconda prova. Costanti lette in `pck00011.tpc` del NAIF. Scarto da Horizons
  sotto 0,02 gradi; la Luna 0,05; diametri entro un decimillesimo.
- Il corpo si vede **com'era quando la luce e' partita**: per Giove 40 minuti sono 24 gradi.
- **Dal sito**: la parallasse sposta la librazione fino a un grado e il diametro di quasi il 2%.
- Longitudini come le mappe del corpo: verso ovest per Mercurio, Marte, Giove, Saturno, Nettuno;
  verso est per Sole, Luna, Venere, Urano. Latitudini **centriche**; Horizons e Meeus danno le
  grafiche, piu' alte sui pianeti schiacciati (Saturno fino a 5 gradi).
- **Elongazione** col segno: positiva la sera, negativa la mattina.
- **Colongitudine** della Luna = 90 - longitudine del Sole sulla Luna.
- **Anelli di Saturno**: l'inclinazione e' la latitudine al centro del disco; sud verso di noi se
  negativa.
- **Meridiano di Giove**: Sistema III nella faccia; Sistema II (43,3 + 870,270 gradi al giorno) per
  la Macchia Rossa. Meeus ci somma la fase, noi no: il meridiano e' il mezzo del disco intero.

## La Macchia Rossa

Longitudine, giorno della misura e deriva sono Impostazioni (91° Sistema II al 1/6/2026, 1,75° al
mese: Sky & Telescope, da JUPOS): la Macchia si muove, e chi osserva aggiorna i tre numeri. Un
passaggio = il meridiano centrale la raggiunge; un errore di 1 grado vale 1,7 minuti. Fascia di
±50 minuti sulla curva (Sky & Telescope).

## Le lune di Giove (`ephemeris/jovian.py`, passo 46.4)

- **Nel disegno**, all'ora guardata: le quattro e le loro ombre, in scala; dietro Giove non si vede, nella sua
  ombra resta il contorno. Teoria e fonte in [`eventi.md`](eventi.md), *Le ombre su Giove*.
- **Una cosa alla volta**: davanti, dietro, nell'ombra (solo finche' non e' anche dietro), o accanto; l'ombra che
  la luna getta su Giove e' a parte. Vale il **centro** della luna.
- **Come l'IMCCE**: davanti conta il disco **illuminato** (a novembre 2025 da uno a due minuti di differenza a un bordo).
  Scarto dall'IMCCE su 131 orari di novembre 2025 e marzo 2027: sotto 12 secondi Io, 15 Europa, 35 Ganimede,
  55 Callisto. Posti entro 0,3" da JPL Horizons.
- **Lista della notte**: solo cio' che capita con Giove da riprendere, da un minuto in su; un clic va al primo
  istante in cui Giove e' utile.
- **Stessi istanti degli Eventi** (Marco, 30/12/2026): il primo e l'ultimo secondo interi dentro il passaggio
  escono da un conto solo (`_to_the_second`), e a schermo si taglia al minuto come ogni ora dell'app.

| richiesta | prova |
|---|---|
| Vedo le lune dove sono a quell'ora | `test_the_four_are_where_horizons_puts_them`, `planner-solare-lune.test.tsx` |
| So quando una passa davanti, dietro o nell'ombra | `test_a_moon_passes_when_the_imcce_says`, `test_an_eclipse_ends_where_the_moon_goes_behind` |
| L'ora che scelgo in lista mostra quella luna li' | `test_the_moons_do_in_the_picture_what_the_list_says` |
| Leggo solo cio' che posso riprendere | `test_a_moon_is_told_with_its_own_times_while_jupiter_can_be_shot` |
| Lo stesso passaggio ha la stessa ora qui e negli Eventi | `test_the_list_and_the_events_say_the_same_instants` |

## Le opposizioni in fila (`ephemeris/globe.py`, passo 46.6)

- **Le prossime 12**, da adesso e non dall'ora guardata: scegliere un anno non toglie gli altri. Dodici perche' Giove
  torna alla stessa altezza dopo 12 anni (anno di 11,9 dei nostri, NASA Planetary Fact Sheet); di Marte sono 25
  anni, col 2035. Mercurio e Venere: le massime elongazioni. Meno di 12 dove finiscono le effemeridi (ottobre 2053).
- **Diametro, fase e distanza dal Sole** dal sito, al passaggio al meridiano: il massimo di Marte puo' cadere
  qualche giorno piu' in la'.
- **Altezza al meridiano** dal sito, al passaggio piu' vicino, senza rifrazione. Sotto l'altezza minima delle
  Impostazioni «basso»; sotto l'orizzonte «non sorge». Di Mercurio e Venere e' di giorno: si riprendono anche cosi'.
- Un clic va al passaggio al meridiano: li' la pagina mostra gli stessi numeri della riga.
- **Scarto dall'IMCCE** (*Oppositions and elongations*, letta il 30/12/2026): 31 opposizioni entro 3 minuti,
  16 elongazioni entro un giorno e 0,1 gradi. Altezze entro 0,005 gradi da JPL Horizons.

| richiesta | prova |
|---|---|
| Vedo in fila gli anni di un pianeta, e quale lo da' piu' grande | `test_the_oppositions_in_a_row_are_those_of_the_imcce`, `test_the_elongations_in_a_row_are_those_of_the_imcce`, `planner-solare-stagioni.test.tsx` |
| So quanto sale dal mio sito in quell'anno | `test_a_planet_culminates_when_and_where_horizons_says`, `test_a_season_is_low_or_high_from_the_site_and_in_its_hours` |
| Dopo il clic la pagina dice gli stessi numeri della riga | `test_a_season_says_the_numbers_the_page_shows_after_the_click` |
| Dove le effemeridi finiscono, finisce la lista | `test_the_seasons_stop_where_the_ephemeris_does` |

## L'ora migliore (`spine/body_sky.py`)

- **Seeing all'altezza** = previsto · X^0,6 (Kolmogorov), con la massa d'aria di
  `ephemeris/airmass.py`. **Meteoblue non scrive a quale altezza si riferisce** (pagine e documenti
  letti il 29/12/2026): si prende allo zenit, come i seeing pubblicati dagli osservatori.
- Vince il seeing piu' basso, **solo se ogni ora utile ha la sua previsione**: una previsione a
  meta' sceglierebbe fra le ore che copre. Se no, il punto piu' alto, e lo stato dice perche'
  (`no_key`, `no_forecast`), anche se quel punto ha la sua previsione.
- **Utile** = sopra il piu' alto fra altezza minima e bordo basso, sotto il bordo alto, e col Sole
  sotto l'orizzonte; Sole, Mercurio e Venere a qualunque ora.
- **Mai abbastanza alto**: `highest` dice il punto piu' alto e la sua ora, a cielo scuro se al corpo
  serve e dove il sito lo vede (oltre i suoi bordi).
- **Il Sole ha sempre la sua ora** (Marco 29/12/2026): se resta sotto la soglia vale il punto piu'
  alto, con l'avviso (`best.low`): non c'e' un'altra notte da aspettare, e d'inverno a 45° nord sta
  sempre sotto 30°. La finestra e' allora quella in cui il sito lo vede.
  Di un giorno vale anche il punto gia' passato: la sera il Sole non «non sorge».
- La **finestra** e' il tratto continuo attorno all'ora migliore, dall'istante scelto in poi.
- **Notti**: cinque, la prima e' la «stanotte» dell'istante (dall'alba la sera che viene), con cio' che ne resta. Da mezzogiorno a
  mezzogiorno; per Sole, Mercurio e Venere il giorno da mezzanotte a mezzanotte, che il mezzogiorno
  taglierebbe a meta'.
- Altezze geometriche, senza rifrazione, come il resto dell'app.
- **ADC**: Luna e pianeti sopra l'orizzonte e sotto la soglia delle Impostazioni; il Sole mai.

`GET /planner/bodies/{corpo}?at=` calcola sull'istante chiesto e non scrive nulla: l'istante lo
sceglie l'utente, quindi non c'e' niente da scrivere prima (come l'orbita del registro, 44.6).

## Nel campo del setup (`spine/body_frame.py`)

`POST /planner/bodies/{corpo}/frame`: un setup vero o di prova, con barlow o riduttore, filtro,
angolo. Regole e fonti dei giudizi in [`planner.md`](planner.md), *I giudizi*.

- **Entra**: il corpo intero nel lato corto, quindi a qualunque angolo. **Saturno con gli anelli**:
  2,27 volte il disco (NASA, bordo esterno dell'anello A).
- **Rapporto critico** sulla lunghezza d'onda del filtro scelto (tavola v139: L 550, R 600, G 530,
  B 450, IR 685, CH4 889, Hα 656, Continuum 540, CaK 393 nm; 400 senza filtro). Sotto, la barlow che
  serve si conta sul setup nudo. Senza apertura non c'e' rapporto, quindi nessun giudizio.
- **Video al massimo**: Marte, Giove, Saturno; il periodo viene dalla rotazione IAU, una casa sola.
- **Km per pixel** al centro del disco: Luna e Sole.
- **Pannelli** di Luna e Sole: la griglia piu' piccola che copre, centrata su cio' che si riprende;
  un pannello che non ne terrebbe niente non si conta. **Luna intera**: solo la parte illuminata,
  in ordine di distanza dal terminatore: prima i pannelli che attraversa, riga per riga, poi gli
  altri dal piu' vicino alla curva. Zona e Sole: riga per riga. Oltre 1000 pannelli si dice solo
  la griglia.
- **Piano dello schermo**: secondi d'arco dal centro del disco, nord in alto, est a sinistra.

| richiesta | prova |
|---|---|
| So se il corpo entra, e che barlow mi serve per il filtro che uso | `test_saturn_enters_with_its_rings`, `test_the_critical_ratio_is_two_pixels_over_the_wavelength`, `test_the_barlow_that_reaches_the_critical_ratio` |
| So quanto puo' durare un video | `test_the_longest_video_moves_the_middle_by_a_pixel` |
| Il mosaico copre tutto il disco, senza pannelli vuoti | `test_the_whole_disc_is_covered_and_the_empty_corners_are_not_shot`, `test_a_disc_smaller_than_the_field_is_one_panel_in_the_middle` |
| Della Luna solo la parte illuminata, dal terminatore | `test_the_moon_is_shot_only_where_it_is_lit_from_the_terminator`, `test_the_lit_side_is_where_the_limb_says`, `test_past_the_quarter_the_terminator_is_beyond_the_middle`, `test_every_panel_the_terminator_crosses_comes_before_the_others` |
| Una zona disegnata da me | `test_a_zone_is_covered_and_no_more` |
| La camera girata gira i pannelli | `test_the_camera_turns_the_panels_from_north_to_east` |

## La pagina

- In testa il corpo; nella carta «Quando» data, ora e sito. Si parte da adesso; di giorno Luna e
  pianeti della notte partono da stanotte, da quando sono utili (se non lo sono mai, da adesso). Al centro il
  corpo col rettangolo del sensore, ruotabile 0-180°; setup vero o di prova.
- **Si salvano in Progetti, senza ore da raggiungere** (Marco, 19/10/2026): sotto, *Salvato in
  Progetti*. AstroLog non guida montatura ne' camera, e i video (SER, AVI) non entrano nell'archivio.
- **Immagini**, ognuna col suo credito visibile; nome del cratere al clic (sotto, *Le immagini*).
- **Mosaico di Luna e Sole**: pannelli fissati sul corpo (come Moon Panorama Maker), «Intero» o
  «Zona»; sulla Luna solo la parte illuminata, e la stima dei pannelli usa lo stesso conto.
  Sovrapposizione 20% di partenza (nessuno standard). Ordine: prima il terminatore («Il
  terminatore cambia in circa 30 minuti: riprendilo per primo.», Omegon). Rotazione della camera
  entro 10° o restano buchi.
- **Una domanda, un giudizio**: «entra intero» si dice sotto «Campo», non sotto il diametro.
- Numeri: diametro in ″ e in px, scala, campo, rapporto del setup e critico del filtro, per Luna e
  Sole «km per pixel» e numero di pannelli.
- Giove senza un passaggio utile: «Nessun passaggio con Giove sopra {altezza minima}°.».

## Salvato in Progetti (`spine/solar_projects.py`)

- **Cosa tiene**: corpo, setup di Attrezzatura, barlow o riduttore, filtro, rotazione, mosaico (intero
  o zona, sovrapposizione). Tabella sua, `solar_projects`: `projects` conta frame, ore e mesi buoni.
  L'ora guardata non si salva. Un setup di prova non si salva.
- **Piu' d'uno per corpo e setup** (Sole in luce bianca e in Hα, due crateri): le stesse scelte sono
  lo stesso progetto, e «Salva come progetto» diventa «Apri in Progetti ↗». Riaperto da Progetti e
  cambiato, «Aggiorna il progetto».
- **La zona segue il corpo**: sulla Luna il centro e' un luogo (latitudine e longitudine), cosi' la
  librazione e l'asse non la spostano dal cratere; un luogo passato dietro sta sul bordo. Sul Sole,
  che gira in 27 giorni, vale il posto sul disco. Lati in raggi; oltre il bordo (una protuberanza)
  resta oltre il bordo. Riaperta dal progetto, la zona si rilegge a ogni ora e giorno scelti
  nella pagina, e «Aggiorna il progetto» non la sposta, neanche dietro il bordo. Una zona appena disegnata resta sul
  punto del cielo dov'e': si fissa sul corpo quando si salva, com'e' a schermo.
- **In Progetti**: gruppo «Sistema solare», in fondo; nome dal corpo, dal cratere al centro della
  zona e dal filtro («Luna · Copernicus», «Sole · mosaico · Hα»). Scheda: le scelte, i pannelli
  e il momento migliore delle prossime 24 ore; «Apri nel Planner ↗», «Elimina». Solo computer.
- **Non ancora**: posa, frame e «ultima volta nel piano» aspettano la decisione su chi esegue il
  video ([`piano-della-notte.md`](piano-della-notte.md), *Sistema solare*).

| richiesta | prova |
|---|---|
| Salvo un corpo com'e' nel Planner e lo ritrovo uguale | `test_a_planet_is_saved_with_what_the_planner_showed`, `test_the_projects_come_back_from_the_answers_file` |
| La zona resta sul suo cratere da una notte all'altra | `test_a_zone_of_the_moon_follows_its_crater`, `planner-solare.test.tsx` («cambiato giorno la zona segue il cratere»), `test_a_place_gone_behind_the_limb_stays_on_the_limb`, `test_an_update_does_not_move_a_zone_behind_the_limb` |
| Sul Sole resta il posto sul disco, anche fuori dal bordo | `test_a_zone_of_the_sun_keeps_its_place_on_the_disc`, `test_a_zone_past_the_limb_comes_back_past_it` |
| Due zone, o due filtri, sono due progetti; lo stesso due volte no | `test_the_whole_moon_and_a_zone_of_it_are_two_projects`, `test_the_same_choices_are_the_same_project` |
| Un setup rinominato porta con se' i suoi corpi | `test_a_renamed_camera_carries_its_projects` |

## Le immagini (`catalog/globes.py`, `sun_pictures.py`)

Supera (29/12/2026) la Luna in HiPS, la foto fissa per pianeta e i nomi dal CDS: una mappa da
avvolgere sul disco mostra asse, fase e meridiano veri dell'ora scelta, anche senza rete.

| corpo | immagine | perche' |
|---|---|---|
| Luna | LROC WAC, NASA SVS, 4096 px | senza ombre: il terminatore si disegna dov'e' |
| Mercurio | MESSENGER, in grigi | i suoi colori sono filtri che l'occhio non ha |
| Marte | albedo TES, colori nostri | i chiari e gli scuri dell'oculare; la mappa Viking li ha quasi tolti |
| Giove | Hubble OPAL, 11/12/2025, CC BY 4.0 | la Macchia Rossa e' a longitudine 0: si gira dove la dicono le Impostazioni; le altre nubi sono di quel giorno |
| Saturno, anelli | Solar System Scope, CC BY 4.0 | quella di Hubble ha una fascia nera dove passavano gli anelli |
| Venere, Urano, Nettuno | nessuna: disco con la fase | le nubi non restano da una notte all'altra |
| Sole | Helioviewer: HMI in luce bianca, GONG in Hα <!-- software-ok --> | la foto di oggi, chiesta al piu' una volta l'ora |

- Spedite con l'app (`tools/globi.py`, licenze nel suo `NOTICE`), tutte uguali: nord in alto, est a
  destra, latitudine centrica. `face.map_east_deg` dice che longitudine sta al centro del disco.
- **Sole**: l'ultima foto resta sul disco e si mostra con la sua ora anche senza rete; se non ce
  n'e' nessuna, disco grigio. Le pagine lette di Helioviewer non dicono condizioni d'uso: per questo <!-- software-ok -->
  una domanda l'ora, dal nostro server, anche se l'app si riavvia. Nord solare in alto: la pagina la gira dell'angolo dell'asse.
- **Il terminatore** (`spine/moon_terminator.py`, passo 46.3): crateri e rilievi col Sole sopra l'orizzonte e sotto 10
  gradi, all'ora guardata: ombre lunghe piu' di 5 volte l'altezza. Il limite e' nostro (Marco, 30/12/2026): le fonti dicono «near
  the terminator», nessuna un numero. Fuori mari, golfi, laghi, paludi e Reiner Gamma (per l'IAU una macchia chiara, senza rilievo), e cio' che sta a meno di 15 gradi dal bordo
  (Terra bassa: un cerchio diventa una linea). I 9 crateri e i 4 rilievi piu' grandi. Altezza del Sole dalla
  longitudine e latitudine dove e' allo zenit; alba quando la colongitudine e' la longitudine ovest (ALPO,
  *Lunar Selected Areas Program* handbook, 5a ed., pp. 12-13). Un clic porta il luogo sotto il sensore, che lo
  segue da un'ora all'altra. Le catene (Montes) non ci sono: il file dei nomi non le ha, come le creste.
- **Nomi della Luna**: IAU / USGS, 1724 fra crateri, mari, golfi, laghi e monti; vince il piu'
  piccolo che contiene il punto. Fuori i crateri con la lettera e le creste, che sono linee.

| richiesta | prova |
|---|---|
| La mappa mette ogni cosa alla sua longitudine | `test_the_longitudes_of_a_map_are_the_real_ones`, `test_the_red_spot_of_the_map_is_at_longitude_zero`, `test_the_map_is_turned_to_what_is_in_the_middle_of_the_disc` |
| So quali crateri e rilievi hanno le ombre lunghe a quell'ora | `test_the_sun_rises_on_a_crater_at_its_colongitude`, `test_the_colongitude_is_the_one_of_the_almanac`, `test_at_first_quarter_they_are_along_the_middle_and_the_sun_is_low_and_rising` |
| Tocco la Luna e leggo il nome | `test_a_click_on_the_moon_says_its_name`, `test_a_place_on_the_disc_is_the_place_on_the_moon`, `test_a_click_finds_the_smallest_feature_that_holds_it` |
| Vedo il Sole di oggi; senza rete l'ultimo visto | `test_the_last_picture_is_brought_and_kept_with_its_instant`, `test_without_network_the_kept_one_and_a_try_a_minute`, `test_it_is_asked_once_an_hour_each_light_on_its_own` |
| Ogni immagine dice di chi e' | `test_every_picture_says_who_to_thank_and_the_notice_has_it` |
| Il Sole basso ha lo stesso la sua ora | `test_the_sun_too_low_has_its_highest_hour_all_the_same` |
| Un corpo che resta basso dice quanto sale e quando | `test_the_sun_high_enough_and_the_others_low_keep_the_usable_rule`, `test_the_highest_is_said_even_when_too_low_and_only_with_the_sky_open` |
