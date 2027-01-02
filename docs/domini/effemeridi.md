# Le effemeridi -- cosa fa il cielo, e cosa non promettiamo

Cosa l'utente ottiene, e la prova che lo difende.

| l'utente | la prova |
|---|---|
| Vedo che luna fa stanotte dal posto da cui osservo, senza aprire niente | `test_with_a_home_site_the_moon_is_told_with_its_night` |
| La luna e' quella del **mio** sito, non di un posto qualunque | `test_the_moon_comes_from_the_home_site_not_from_any_site` |
| Anche alle due di notte l'app mi parla della nottata in corso, non di quella dopo | `test_the_night_is_the_one_of_the_site_not_of_the_server` |
| Dall'alba «stanotte» e' la sera che viene, la stessa in ogni pagina: Dashboard, Meteo, Planner, Progetti, Ricerca, Piano e Torre (Marco, 2/1/2027) | `test_at_nine_in_the_morning_every_page_plans_the_same_night`, `test_the_meteo_starts_from_the_evening_that_comes`, `test_tonight_ends_at_its_sunrise_to_the_instant`, `test_where_the_sun_does_not_rise_tonight_ends_at_noon` |
| Se non ho ancora un sito, l'app me lo dice invece di inventarsi un cielo | `test_without_a_home_site_there_is_no_moon_and_it_is_said` |
| Guardando la notte vedo **dove comincia e dove finisce il buio**, e la Luna dentro | `test_the_route_sends_the_bands_of_the_sky_already_made`, `test_the_evening_goes_down_through_the_four_thresholds_in_order` |
| Dove il Sole non tramonta il cielo e' **una fascia sola**, tutta giorno | `test_a_window_that_never_leaves_the_day_is_one_single_band` |
| Dove non sorge, vedo le fasce che quella notte ha **davvero**: alle Svalbard a gennaio il giorno non c'e', ma i crepuscoli si' | `test_a_real_polar_night_never_sees_the_day` |
| Un buio che il crepuscolo interrompe (mezzogiorno dell'orologio lontano dal solare, lat 85) si legge **a tratti**: "buio 12:00-12:41 e 14:07-12:00"; buio da bordo a bordo con la Luna sempre sotto: "buio tutta la notte · senza Luna tutta la notte" (frasi di Marco, 22/11/2026) | `test_a_dark_broken_by_twilight_comes_in_its_stretches`, `test_a_dark_night_with_the_moon_always_down_is_moonless_all_night`, *un buio rotto dal crepuscolo dice i suoi tratti; Luna sempre sotto: senza Luna tutta la notte* |
| Una notte in cui il buio comincia e non finisce **conta lo stesso**, fino al bordo | `test_the_dark_that_begins_and_does_not_end_is_measured_to_the_edge` |
| Se la Luna non sorge **stanotte**, leggo che non sorge stanotte -- non un'ora finta | `test_a_moon_that_never_rises_comes_back_empty_not_invented`, `test_a_moon_that_never_rises_is_a_fact_not_an_error` |
| So **quanto sale** stanotte, e a che ora ci arriva: e' cio' che dice se mi rovina i frame | `test_the_highest_point_of_the_night_is_told_with_its_instant` |
| Anche una notte in cui non sorge mi dice quanto poco sale, invece di tacere | `test_a_moon_that_never_rises_still_has_a_highest_point` |
| Il grafico della notte comincia e finisce **con la notte**, senza perdere l'ultima mezz'ora | `test_the_curve_spans_the_whole_night_including_its_last_instant`, `test_the_route_sends_the_curve_and_the_highest_point` |
| Due notti dello stesso posto si confrontano a occhio, perche' il grafico ha sempre la stessa altezza | `test_the_ceiling_is_the_highest_the_moon_can_ever_get_from_there`, `test_the_route_sends_the_ceiling_of_the_home_site` |
| Se osservo ai tropici il grafico non nasce con un quinto di tela vuota per sempre | `test_in_the_tropics_the_moon_reaches_the_zenith_and_the_ceiling_stops_at_ninety` |
| Il tetto del grafico sta **sopra** la Luna a ogni latitudine, non quasi | `test_the_ceiling_never_falls_below_what_the_moon_really_reaches`, `test_the_declination_bound_is_not_smaller_than_the_real_moon` |
| Leggo da dove osservo e che cielo ha **nella stessa riga** della Luna, non in due giri | `test_the_route_sends_the_site_with_the_sky_it_has` |
| Se non ho mai dichiarato che cielo ho, l'app lo dice invece di indovinarlo | `test_a_site_whose_sky_was_never_declared_says_so_instead_of_guessing` |
| Se osservo dall'emisfero sud il grafico nasce dritto come al nord | `test_the_ceiling_does_not_care_which_hemisphere_you_are_in` |
| La Luna che vedo disegnata e' illuminata dalla parte da cui la vedo davvero, anche dall'altra meta' del mondo | `test_the_lit_limb_is_mirrored_south_of_the_equator` |
| Il numero che leggo e' quello della notte che sto guardando, non di dodici ore prima | `test_the_phase_is_asked_in_the_middle_of_the_night_not_at_noon` |
| La notte del cambio d'ora non mi fa sparire un orario | `test_the_window_lasts_the_real_night_not_a_fixed_day`, `test_the_grid_covers_real_hours_even_when_the_clock_jumps` |
| Se il fuso del mio sito non esiste piu', la pagina non cade | `test_a_site_whose_timezone_no_longer_exists_does_not_break_the_page` |
| Funziona senza rete, che e' esattamente dove osservo | `test_the_ephemeris_works_with_no_network_and_says_nothing`, e il **recinto di rete** su tutta la suite (`tests/conftest.py`) |
| Gli orari che leggo sono quelli di un'altra effemeride seria, entro pochi secondi | `test_rise_and_set_agree_with_astropy_within_five_seconds`, `test_new_and_full_moons_agree_with_astropy_within_twenty_seconds` (`test_ephemeris_against_astropy.py`) |
| Tramonto, crepuscoli e alba sono quelli dell'USNO, entro il suo minuto | `test_the_sun_times_are_the_usno_ones_within_half_a_minute` |
| Dove il Sole non sorge non leggo un'alba inventata | `test_where_the_sun_does_not_rise_there_is_no_sunset_nor_sunrise_not_an_invented_time` |
| So quanto sale un oggetto **nel buio**, non a mezzogiorno | `test_a_star_culminating_in_daylight_is_highest_where_the_dark_begins` |
| Le ore visibili rispettano l'orizzonte del mio sito dove e' piu' alto del minimo | `test_a_horizon_higher_than_the_minimum_wins_in_its_direction` |
| Un FITS con l'orologio sbagliato (1850, 2099) non mi toglie la Luna degli altri frame | `test_a_clock_outside_the_ephemeris_leaves_moon_and_sun_unknown_not_the_root`, `test_a_night_outside_the_ephemeris_says_nothing_about_the_moon`, `test_a_date_outside_de421_is_said_before_it_is_asked` |

## Le decisioni

**Offline, sempre: Skyfield sulla DE421 (ADR 0046).** Sole, Luna e pianeti vengono da Skyfield
sull'effemeride DE421 del JPL, che arriva **dentro la ruota** di `skyfield-data` (17 MB): niente
da scaricare, niente cartella da scrivere, il file si apre in sola lettura. La rotazione della
Terra e il delta T sono la tabella che Skyfield porta con se'; oltre la sua fine, la parabola di
lungo periodo, senza avvisi. L'app gira su un NAS in una casa senza rete e su un portatile in
montagna, e li' un'effemeride che scarica non e' lenta, e' rotta: lo prova un interprete nuovo
col socket rotto che chiede il cielo del 2049 e non deve dire niente, nemmeno un avviso.

**Uguale a un'altra effemeride seria, entro tolleranze scritte.** Contro astropy (modello
incorporato), misurato il 20/11/2026 su due mesi e quattro siti: altezze entro 3,1" il Sole e
9,7" la Luna, alba e tramonto entro 0,23 s, sorgere e tramonto della Luna entro 2,4 s, lune nuove e
piene entro 12 s. Le soglie delle prove sono 5 s per gli orari e 20 s per le fasi principali. Lo
scarto e' l'errore del modello di astropy, non della DE421; a schermo un orario puo' cambiare
di un minuto quando cade a cavallo dell'arrotondamento. Ed e' da 5 a 50 volte piu' veloce.

**Nutazione IAU 2000B, non la 2000A completa.** La 2000B sta entro 1 millesimo d'arcsec dalla
2000A (IERS Conventions 2010, par. 5.5.1) e costa la meta' di Luna e Sole. Provato il 20/11/2026
su 500 notti e quattro siti: cio' che Notti mostra e' identico, il conto da 3,3 s a 1,1 s.

**Dal 1899 al 2053, e fuori si dice "non so".** La DE421 copre dal 29/7/1899 all'8/10/2053;
fuori, Skyfield solleva. Le date che arrivano da un header possono essere sbagliate (un orologio
a 1970 c'e', a 2099 pure): `bodies.covers` lo dice prima del conto, e quel frame resta senza Luna
e Sole, quella notte senza fase, mentre le altre della stessa radice si calcolano. Stanotte e il
calendario dei prossimi mesi stanno dentro fino al 2053.

**L'app non carica astropy.** Dal passo 40.4 header e coordinate li legge la pipeline (lettore
suo, erfa); astropy resta solo nei test, come oracolo qui sopra, col download disarmato nel test
stesso. Lo tengono il contratto di import-linter e `test_the_app_never_loads_astropy`.

**La fase e' geocentrica, il sorgere e' topocentrico.** Quanto e' illuminata la Luna si vede
uguale da tutta la Terra: calcolarla dal sito la farebbe ballare di pochissimo e senza motivo, e
due persone che guardano la stessa luna leggerebbero due numeri diversi. L'ora in cui sorge invece
dipende da dove sei, ed e' tutto il punto.

**Otto fasi, come l'USNO.** Nuova, primo quarto, piena e ultimo quarto sono **istanti**: il nome
va alla notte, da mezzogiorno a mezzogiorno, che contiene l'istante, una e una sola (ADR 0035).
Fra due fasi principali: **falce** sotto la meta' illuminata, **gibbosa** sopra. Una fascia fissa
di gradi sbagliava 21 notti su 1460 (misurato, 2026-2029): a gennaio 2026 nessuna notte era
"piena". Da qui si ricava anche quanta luce puo' avere ogni fase -- e' cosi' che la prova
verifica che il nome e la luce non si contraddicano, senza fidarsi di una data ricordata.

**La fase si chiede alla mezzanotte di quella notte**, non all'inizio della finestra. La Luna
cambia circa il sei per cento al giorno: chiesta a mezzogiorno, chi guarda la barra alle undici di
sera leggerebbe il numero di dodici ore prima -- misurato, 48% contro 54% sulla stessa notte. E
vicino al bordo di una banda sarebbe anche il **nome** a scattare un giorno prima.

L'istante lo compone `clock.midnight_of`, ed e' **una casa sola**: lo chiedono la barra di stanotte,
la pagina delle Notti, il calendario della Luna e il Meteo (`moon.midnight_phases`), che raccontano
la stessa notte e non possono chiederla a due momenti diversi. Non e' il mezzo esatto della finestra, che nella notte del cambio d'ora cadrebbe alle
23:30 o alle 00:30: e' la mezzanotte, che si spiega in una parola e non dipende da quanto dura la
notte.

**La finestra si misura fra i due mezzogiorni veri**, non a ventiquattro ore fisse: la notte del
cambio d'ora ne dura 23 o 25, e contarne 24 vorrebbe dire guardare un'ora della notte dopo o
perdere l'ultima di questa. Sommare le ore a un istante che porta il fuso, invece che in UTC,
sbagliava quattro orari su ottanta in vent'anni a Vicenza -- fino a un'ora, e fino a quasi nove
allargando la finestra.

**La notte e' quella dell'app**, da mezzogiorno a mezzogiorno nel fuso del sito
(`astrolog.clock.night_date`). La rotta manda **anche la notte** a cui si riferisce: chi mostra
quei numeri deve sapere quando sono scaduti (`night_ends_at`, l'alba), e una risposta senza data costringerebbe a
richiederla di continuo. Quale notte sia «stanotte» lo dice `site_of.tonight_at`, e nessun altro: dall'alba e'
la sera che viene.

**Gli orari sono quelli della notte, non di sempre.** `rise` e `set` sono i primi
attraversamenti dentro la finestra della notte, e `null` vuol dire **"non in questa notte"**: la
Luna torna ogni giorno circa cinquanta minuti piu' tardi, quindi un paio di notti al mese uno dei
due cade fuori anche a latitudini normali (misurato a Vicenza: due su trenta). Sopra il circolo
polare e' il caso ovvio, ma non e' l'unico, e chi li mostra scrive "non tramonta stanotte".
I due istanti sono **indipendenti**: per meta' mese il tramonto viene prima del sorgere (misurato:
tredici notti su trenta), ed e' giusto -- e' la Luna di ieri che cala prima che sorga quella di
stanotte.

**Il punto piu' alto c'e' sempre, e non e' sempre una culminazione.** E' il massimo **dentro la
finestra della notte**: quasi sempre coincide con la culminazione vera, ma se la Luna sta ancora
salendo quando la notte finisce cade sul bordo -- e quello, per chi osserva, e' comunque il numero
giusto, perche' la domanda e' *quanto sale stanotte*, non *quanto salirebbe domani*. Non e' un
caso di laboratorio, ed e' la ragione per cui a schermo si dice *"sale fino a"* e non *"culmina"*:
misurato a Vicenza su **due anni interi** (2026 e 2027), il massimo cade su un estremo della
finestra **48 notti su 730**, cioe' una su quindici. E su **tutti e due** gli estremi -- 22 volte
sul primo campione, quando la Luna sta gia' scendendo a mezzogiorno, e 26 sull'ultimo, quando sta
ancora salendo quando la notte finisce. Il numero si misura su un anno intero e non su un mese:
fra gennaio e febbraio 2027 sono 5 notti su 60, che sarebbe una su dodici -- un grumo, non la
frequenza. E si manda
**anche quando non ci sono orari**: una Luna che non sorge sale lo stesso, sotto l'orizzonte, e
quanto poco sale e' esattamente cio' che si vuole sapere.

**Il sito viaggia con la notte, e col suo cielo.** La rotta manda il nome del posto **e** la sua
classe di Bortle con la misura da cui nasce, perche' il piede della barra le scrive in una riga
sola: *"da dove osservi, e cosa fa il cielo"*. Chiederle a due rotte vorrebbe dire due giri di rete
per una frase, e un momento in cui la pagina e' a meta'. La classe **non e' una colonna**: la
conversione vive in `astrolog.units` e qui si riusa, perche' due conti uguali in due posti un
giorno diranno cose diverse -- e sullo stesso cielo le due famiglie di conversione differiscono
fino a due classi. I due campi possono mancare **insieme**: senza la misura non c'e' classe, ed e'
lo stato di chi ha saltato quella domanda, non un guasto.

**Da che parte e' illuminata lo dice il backend.** Cresce a destra e cala a sinistra, ma
**dall'emisfero sud si vede al contrario**: la Luna sta dalla parte opposta del cielo e la si
guarda capovolta. Dipende dalla fase **e** da dove sei, cioe' da due cose che solo qui stanno
insieme: farlo dedurre a chi disegna vorrebbe dire un conto nel layout, e meta' del mondo con
ogni fase specchiata -- un difetto che da queste latitudini non si vede mai.

**Il tetto e' del sito, non della notte.** Il bordo alto del grafico e' **quanto in alto la Luna
puo' arrivare da quella latitudine**, mai di piu', salito al multiplo di quindici gradi. Dipende
solo da dove sei, ed e' tutto il punto: una scala che si adattasse alla notte farebbe diventare
due notti diverse la stessa gobba, e la sola domanda che si sta facendo -- *quanto e' alta* --
sparirebbe dal disegno. Una scala fissa uguale per tutti invece spreca: da Vicenza la Luna non
passa mai i 73 gradi (misurati 72,9), quindi contro un tetto fisso a 90 resterebbero vuoti per
sempre diciassette gradi su centocinque, **un sesto della tela**. Il prezzo del tetto
del sito e' che due posti a latitudini diverse non si confrontano a occhio, e si paga volentieri:
chi osserva confronta stanotte con domani notte, non Vicenza con Palermo.

**E si ferma a novanta.** La declinazione massima della Luna e' quella del lunistizio maggiore,
28,725 gradi (Wikipedia «Lunar standstill»), arrotondata in su a 28,8 (`MAX_DECLINATION_DEG`) -- e sotto quella
latitudine la Luna passa **allo zenit**: li' il tetto e' novanta e basta. La forma senza quel
limite, che e' quella arrivata dal disegno, alle Canarie da' 90,5 e a Singapore 117 -- un tetto di
120 contro i 90 che servono, cioe' poco piu' di un quinto di tela vuota per sempre. Il numero lo
manda il backend gia' salito alla tacca: farlo salire a schermo sarebbe un conto dentro il layout.

**La curva si manda a quindici minuti, il conto si fa a tre.** Sono due mestieri: il passo fitto
serve a trovare gli attraversamenti, quello largo a disegnare. Una notte sono 97 punti invece di
481 -- misurata, la risposta pesa 5,5 KB -- per una differenza che a schermo non si vede. Il passo
della curva
**deve restare un multiplo** di quello del conto, o "ogni quindici minuti" diventa un
arrotondamento e i punti si spostano di poco -- cioe' nel modo che non si nota. E il primo e
l'ultimo punto sono i due estremi della notte: con una finestra che non e' un multiplo del passo,
prendere un campione ogni tot scavalca l'ultimo e il grafico chiude prima della fine.

**Un corpo, un campionamento.** Della Luna, sorgere, tramontare, punto piu' alto e curva escono
dalla **stessa** griglia e dalla stessa unica chiamata alle effemeridi -- chiederla due volte sarebbe
pagarla due volte per gli stessi numeri. Il Sole e' un corpo diverso e ha il suo: sono due, non
uno ripetuto. E' l'unica cosa cara che c'e' qui: tutte passano da `bodies.observed`, che una
prova conta.

**Il conto si fa in UTC, la risposta torna nel fuso del sito.** Sommare ore a un istante con un
fuso vero fa aritmetica da orologio da parete, e la notte del cambio d'ora "ventiquattro ore"
diventano ventitre: la griglia tornava indietro, inventava un attraversamento, e il tramonto
usciva sbagliato di otto ore con un orario che quella notte non era mai esistito.

**Un istante senza fuso si rifiuta.** Letto come UTC in silenzio, e su un sito
in Arizona la notte risulterebbe sbagliata di mezza giornata. E' la stessa regola con cui
l'archivio legge le date degli header, applicata al cielo.

**Le fasce arrivano gia' divise.** La rotta manda segmenti attaccati che coprono la notte, non
gli otto attraversamenti da ricomporre a schermo. Con quelli, chi disegna dovrebbe ragionare su
**quali mancano** -- e alle alte latitudini ne mancano tre, quattro o tutti -- cioe' fare una
derivazione, che sta qui. Una lista di segmenti copre da se' anche il caso polare, dove la
finestra e' una fascia sola. Chi la mostra la dipinge e basta.

**La Luna del dettaglio.** L'eta' e' l'angolo di fase sul mese sinodico medio (Meeus, cap. 49):
vale mezza giornata, e lo schermo dice giorni interi. La distanza e' fra i centri, come la
pubblicano gli almanacchi. La direzione del sorgere e' l'azimut su sedici punti. Nuova e piena
sono l'angolo di fase che passa 0 e 180 gradi, su una griglia oraria interpolata: entro venti
minuti dagli istanti dell'USNO (`test_the_main_phases_fall_on_the_published_instants`,
`test_the_distance_is_centre_to_centre_like_the_published_perigee`).

**Il calendario della Luna si scrive.** Due mesi di notti costano circa 5 s (campioni ogni
`CALENDAR_STEP_MIN`, una chiamata per corpo): li scrive il giro in background in `moon_nights`,
e si rifanno quando manca una notte o il sito si sposta. Il buio senza Luna e' il buio astronomico
con la Luna sotto l'altezza da cui conta (regola della Luna). Cambiare la regola riscrive subito
le stesse notti, cielo compreso: l'altezza sposta il buio senza Luna (`test_moon_calendar.py`).

**La notte del calendario ha i tre gradini del Meteo** (decisione del 24/10/2026, su richiesta di
Marco delle convenzioni): buia sotto il 25% illuminata, grigia dal 25 a sotto il 65%, chiara dal 65% (ogni soglia
sta nel gradino sopra, `levels.moon_level`; ING
Technical Note 127, come il Meteo; ADR 0034), con le **ore di buio senza
Luna scritte accanto**. Le soglie sono una casa sola con il Meteo (`meteo.md`), di fabbrica 25 e 65
dall'orizzonte, e si cambiano nelle Impostazioni (Marco, 24/10/2026). **La regola della Luna** e'
una sola per tutta l'app (`levels.MoonRule`, letta da `config.moon_rule`; tavola v82, Impostazioni
› Luna, 14/11/2026): `moon_good_pct` 25, `moon_limit_pct` 65 (mai sotto la buona: 422
`moon_limit_below_good`), `moon_above_deg` fra -5 (rete TESS), 0 (quando sorge, -0,833°), 5 e 10.
La leggono il calendario (`moon_nights.moon_level`), il Meteo (scala, ore, posa per banda), le Notti
(Ripresa), Stanotte. Uscite la regola delle 4 ore e `good`. Ogni giorno
porta anche le notti riprese quel giorno, da ogni sito (`shots`: sito, oggetti, frame, ore), la
stella della tavola v79 (`test_moon_calendar.py`).

**Orizzonte e crepuscoli sono quelli dell'USNO** (ADR 0035): Sole e Luna sorgono e tramontano a
-0,833° (rifrazione 34' piu' raggio 16'), sull'altezza topocentrica, che porta gia' la parallasse
della Luna; i crepuscoli finiscono a -6, -12 e -18° (`ephemeris/__init__.py`).

**Il buio senza Luna che resta, punto per punto.** Ogni punto della curva della Luna in
`/tonight` porta `moonless_dark_left_s`: da quell'istante a fine finestra, il buio astronomico
con la Luna sotto `RISESET_DEG`. Ogni passo della griglia (`GRID_STEP_MIN`) con la Luna sotto
conta la sua sovrapposizione esatta con le fasce di buio: il conto non supera mai `dark_s`
(`test_the_moonless_dark_left_never_exceeds_the_dark_itself`). Il lettore della volta lo scrive e
basta (`test_from_each_point_of_the_curve_how_much_dark_without_the_moon_is_left`).

**Il buio diviso per banda** (Dashboard v79, 11/11/2026). `/tonight` porta `shooting`: il buio in
ordine di tempo, a tratti, ognuno `broadband` o `narrowband` coi suoi secondi. Con la Luna giu' e'
banda larga; con la Luna su decide la scala della Luna del Meteo (dal 65%, `nogo`, solo banda
stretta); due tratti vicini della stessa banda sono uno. Insieme fanno `dark_s`
(`test_the_dark_comes_split_by_what_the_moon_lets_you_shoot`).

**Gli orari del Sole sono istanti, letti dalle fasce** (passo 43). `sun.sun_events` dice
tramonto, fine dei tre crepuscoli, inizio dei tre crepuscoli e alba come istanti col fuso del
sito, dagli stessi bordi delle fasce: il Sole si campiona una volta. La sera e' il **primo**
attraversamento in discesa, il mattino l'**ultimo** in salita: un buio rotto dal crepuscolo non
fa una seconda sera. `None` vuol dire "non in questa notte", come per la Luna. Contro l'USNO
(API `rstt/oneday` 4.0.1, Washington, Citta' del Capo, Tromso; nautico e astronomico dalla sua
tabella annuale, `calculated/rstt/year`, Washington): scarto misurato fino a 32 s
contro orari che l'USNO arrotonda al minuto, soglia 35 s
(`test_the_sun_times_are_the_usno_ones_within_half_a_minute`); a Tromso il 21/12 niente alba ne'
tramonto, come scrive l'USNO, ma i crepuscoli si'.

**Il buio che si accetta e' un tratto, non una fascia.** `sun.sky_spans(fasce, da)` unisce le
fasce buie almeno quanto `da`: `Sky.DARK` e' il buio (le ore di buio di `/tonight`, che lo
leggono da qui), `Sky.NAUTICAL` e' il Sole sotto -6 gradi che il Planner ammette per la banda
stretta (`planner.md`, "Crepuscolo ammesso").

**Quanto sale un oggetto stanotte** (passo 43, `ephemeris/target.py`). Un punto fisso del cielo
(ICRS J2000 del catalogo, senza moto proprio) visto dal sito: altezza geometrica come per Sole e
Luna, una chiamata per la notte intera. `target_night` dice:
- la **culminazione** (`transit`): l'angolo orario locale che passa zero dentro la finestra, buio
  o no -- un oggetto del Planner culmina davvero (`glossario.md`);
- il **punto piu' alto** (`highest`) dentro il cielo accettato: a dicembre Vega culmina a
  mezzogiorno, e nel buio e' piu' alta al suo inizio; senza buio non c'e';
- le **ore visibili** (`visible`, `visible_s`): dentro il cielo accettato e sopra il piu' alto fra
  altezza minima e bordo basso in quella direzione, sotto il bordo alto (`sito.md`, *L'orizzonte*);
  senza orizzonte conta solo il minimo.

Contro l'USNO (API `celnav` 4.0.1, quattro stelle di Hipparcos 2007 da Washington): altezza
entro 9" (soglia 20", il moto proprio di 27 anni), culminazione entro 0,5 s dall'angolo orario
pubblicato (soglia 5 s piu' il moto proprio: Polaris 5,5 s, che a 89 gradi sono 6,2 s di moto),
punto piu' alto entro un primo da 90 - |latitudine - declinazione|
(`test_ephemeris_target.py`).

## Cosa NON promettiamo

- **Gli asteroidi vicini alla Terra non si cercano dal cielo** (passo 41.4): i 43.300 NEO (q sotto
  1,3 au) restano fuori dall'estratto. La loro luminosita' sta nell'incontro, e un incontro stretto
  chiede un passo d'integrazione piu' fine, da misurare contro Horizons dal sito su un passaggio
  vero (2024 MK, giugno 2024). Un NEO scritto nel nome del file si riconosce dal nome.
- **I pianeti ci sono per la volta** della Dashboard e per il racconto della notte del Meteo:
  Saturno, Giove, Marte e Venere, la loro altezza ogni `TRACK_STEP_MIN` sulla notte intera
  (`ephemeris/planets.py`, `/tonight.planets`). Il sorgere, il tramonto (a -0,5667 gradi, USNO)
  e il punto piu' alto si leggono **sulla traccia, interpolati** (`planets.within`): non si
  cercano al minuto, quindi l'errore e' quello dell'interpolazione su 15 minuti, non della
  posizione. Il Meteo li scrive come eventi ([`meteo.md`](meteo.md), passo 13.1). Costano circa
  110 ms a notte, quanto la Luna.
  `test_jupiter_near_opposition_culminates_high_in_the_night`,
  `test_venus_in_december_2024_is_an_evening_planet`. La finestra della volta (`/tonight.chart`)
  va da mezz'ora prima dell'ora del tramonto a mezz'ora dopo l'ora piu' vicina all'alba, cosi'
  l'alba delle 07:50 resta dentro (fine 08:30):
  `test_the_chart_runs_from_half_an_hour_before_the_sunset_hour_to_half_after_the_sunrise_hour`,
  `test_the_chart_ends_in_the_column_that_holds_the_sunrise`.
- **Nessuna schermata mostra ancora** gli orari del Sole come campi, ne' quanto sale un oggetto:
  li leggeranno Planner e Progetti (passi 44 e 44.2). Non c'e' la separazione dalla Luna per
  oggetto (la lorentziana di `planner.md`), ne' la lettura del file d'orizzonte di N.I.N.A.:
  stanno col Planner. Il Meteo dice tramonto e alba dalle sue fasce (`weather/events.py`).
- **Il meteo non e' un'effemeride**: dipende da un servizio, e sta in [`meteo.md`](meteo.md), col
  verdetto della notte.

## Dove vive

`backend/astrolog/ephemeris/` -- puro: non tocca il database, la spina, le rotte ne' la rete, e un
contratto di import-linter lo fa rispettare. Il cielo di stanotte dal sito predefinito lo calcola
`backend/astrolog/api/tonight_sky.py`, l'unico posto dove le effemeridi della notte incontrano un
sito dell'utente, e lo scrive in `tonight_sky` per stanotte e la notte dopo: all'avvio, dal giro in
background (ogni minuto, se manca una notte o il sito si e' spostato), e subito quando cambiano i
siti o la regola della Luna. La rotta `GET /api/v1/tonight` legge la riga e non calcola (#96: sul
NAS il calcolo costava 1,35 s a ogni lettura); un contratto di import-linter lo fa rispettare.
Finche' la riga non c'e' la rotta risponde come per un sito senza fuso. Il sito scritto nella scheda di una posa lo incontrano nello stadio `sky` della
pipeline (`ephemeris/frames.py`, passo 26.54): Luna e Sole a meta' posa, la distanza della Luna
dal centro e la sua luce non arrotondata (`moon.lit_fractions`, la stessa della fase); contratto
in [`misure.md`](misure.md), "Col cielo".

**I corpi nel campo** (passo 41.3, `ephemeris/in_field.py`): la Luna e i sette pianeti
(`FIELD_BODIES`; i giganti come baricentri) per i frame di un giro di `identify`, una chiamata per
corpo e per sito. Posizione **astrometrica** dal sito: tempo di luce si', aberrazione no, come le
stelle di catalogo su cui il solver aggancia il WCS (le stelle e il corpo hanno la stessa
aberrazione sullo stesso campo, e il fit la assorbe). Senza sito la Luna non si mette
(`NEEDS_SITE`); fuori dalla DE421 il frame non ha corpi. L'istante e' `mid_exposure`, uno per
tutti (anche lo stadio `sky`). Oracolo: astropy sulla **stessa DE421** con una riduzione scritta
nel test, scarto misurato 0,06" su otto corpi e 40 date (2/12/2026), soglia 1":
`test_every_body_stands_where_astropy_puts_it_on_the_same_de421`. Cosa se ne fa, in
[`spina-identify.md`](spina-identify.md).

**Comete e asteroidi** (passo 41.4, ADR 0026): `ephemeris/mpc.py` legge le righe del Minor Planet
Center (comete: `CometOrbitFormat.html`, "Ephemerides and Orbital Elements Format"; asteroidi:
`MPOrbitFormat.html`); `ephemeris/minor.py` dice quali stanno nel cono di ogni frame. **Non a due
corpi**: gli elementi del MPC sono osculanti a un'epoca sola, e anni lontano da lei il moto
kepleriano sbaglia di gradi (misura del 2/12/2026 contro JPL Horizons: NEOWISE 2020 fino a 205',
ZTF 2023 104', 46P 2018 37 gradi). Si integra dall'epoca coi pianeti (`ephemeris/nbody.py`: Sole e
otto baricentri della DE421, GM della DE430, Runge-Kutta 4 a un giorno; fra nodo e istante, al
piu' mezza giornata, un passo di secondo ordine nella spinta del Sole, `kepler.hop`, sotto 2" per
una cometa a 0,3 au: il salto esatto a due corpi per ogni frame costava 200 s sull'archivio di
Marco. Le soluzioni non perturbate del MPC sono a due corpi, e si calcolano cosi', esatte una volta
al giorno. Un'epoca fuori dalla DE421 (il MPC ha comete del 1558) non si integra. Poi tempo di
luce e posizione **astrometrica** dal sito, come i corpi nel campo. Scarto
misurato contro Horizons su sei comete e tre asteroidi, 1996-2024: 0,44' al piu', soglia 1'
(`test_every_body_stands_where_jpl_horizons_puts_it`); a due corpi lo stesso test e' rosso su otto.
**Una cometa si cerca solo nella sua apparizione**: fra l'epoca degli elementi e il frame non ci
dev'essere un passaggio al perielio, salvo quello degli elementi quando il frame cade nella loro
apparizione (il perielio piu' vicino e' il loro, a qualunque distanza: 12P a luglio 2023 sta a
0,44' da Horizons) o quello in cui cade il frame (contato finche' la cometa e' entro 2,808 au,
Marsden, Sekanina e Yeomans 1973). Le forze non gravitazionali, che il modello non ha, agiscono
li': 46P del 2018 con gli elementi del 2025 sbaglia di 216'. Un perielio piu' stretto di quelli misurati
(sotto 0,29 au, NEOWISE) non si attraversa: il passo di un giorno non lo segue. Per un asteroide la
magnitudine e' quella del sistema H, G (Bowell et al. 1989), la stessa formula di Horizons
(`test_the_h_g_magnitude_is_jpl_horizons_own`); per una cometa quella totale del MPC,
H + 5 log Delta + 2,5 K log r (il K1 della BAA e' 2,5 K): una previsione, che le comete mancano di
qualche magnitudine; senza H nessuna. Il costo: i corpi della stessa epoca vanno insieme;
l'archivio di Marco intero, 12165 frame contro 4670 comete e 436 asteroidi, 19 s.

Chi mostrera' questi numeri e' il **piede della barra**, gia' deciso e disegnato in
[`navigazione.md`](navigazione.md): il sito attivo col suo cielo, e sotto la Luna.
