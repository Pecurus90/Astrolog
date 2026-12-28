# La carta del cielo -- contratto

Il cielo del Planner (passo 45, ADR 0057): una **cupola 3D** nostra per orientarsi, il **cielo fotografato** di
Aladin Lite sotto il campo per inquadrare. Lo schema che resta senza la foto sta in `planner.md`, *La carta*.

## Le prove

| richiesta | prova |
|---|---|
| Vedo il mio campo su una foto vera del cielo, alla scala giusta | `cielo-visore.test.ts`, `planner-cielo.test.tsx`; misura in ADR 0057 |
| Sposto il cielo sotto il campo e il centro finisce nel progetto | *il centro si sposta* (`planner-cielo.test.tsx`) |
| Scelgo fra otto mappe; dove una non arriva me lo dice | *le mappe*; `test_sky_maps.py` |
| Sfumo la mappa scelta in DSS2, nello stesso punto | *la dissolvenza verso DSS2*; *la mappa sopra* (`cielo-visore.test.ts`) |
| Cio' che ho gia' guardato resta, anche senza rete, entro un tetto | `test_sky_maps.py` |
| La pagina che porta la chiave resta chiusa | `test_api_page.py` (*aladin_s_page*), `test_sky_maps.py` |
| Vedo cosa c'e' in ogni pezzo di cielo, e avvicinandomi ne vedo di piu' | `test_sky_labels.py`, `test_api_sky_objects.py`, *planner-oggetti* |
| Tocco un punto, so cosa c'e' e lo inquadro col mio setup | `test_api_sky_objects.py`, *planner-oggetti*, *planner-inquadra-questo* |
| La cupola gira come il cielo vero dal mio sito, coi miei bordi e le mie ore | `test_ephemeris_dome.py`, `test_api_dome.py`, `test_cielo_cupola.py` |
| La cupola a schermo: ora, orizzonte del sito, cosa e' alto, le mie riprese | `cupola-pagina.test.tsx`, `cupola-segni.test.ts`, `cupola-motore.test.ts` |
| Le costellazioni sono corrette, da nord e da sud (Marco, 28/12/2026) | `cupola-conti.test.ts`: contro Skyfield, da Asiago e da Santiago |

## Il cielo fotografato

- **Aladin Lite 3.9.5**, LGPL-3.0-or-later (Marco, 27/12/2026; ADR 0057), in una cornice sua. Il README dice non
  finito il supporto ai telefoni: sul telefono resta lo schema fino al passo 44.3.2.11, dove si prova. Scartati:
  Stellarium Web Engine (nessuna release; l'AGPL sarebbe compatibile), d3-celestial (fermo dal 2020), <!-- software-ok -->
  VirtualSky (non open source).
- **Logo di Aladin visibile** («please leave the Aladin logo and link intact») e credito «CDS Aladin Sky Atlas,
  Unistra/CNRS · {mappa}», col link: logo a sinistra e credito a destra, che non si coprano (sotto i 960 px di cielo il credito sale sopra il righello); con NSNS anche «Northern Sky Narrowband Survey, S. Ziegenbalg, CC BY-NC-SA».
- **Mappe a scelta** (Marco), dal registro HiPS del CDS (MocServer e `properties`, 27/12/2026). Il browser ricorda
  l'ultima scelta:

| mappa | ID HiPS | declinazioni | formato, ordine | copyright |
|---|---|---|---|---|
| DSS2 colore (partenza) | CDS/P/DSS2/color | tutte | jpeg, 9 | STScI/NASA, CDS |
| PanSTARRS colore | CDS/P/PanSTARRS/DR1/color-i-r-g | da −30° | jpeg, 11 | PS1 Science Consortium |
| Hα | simg.de/P/NSNS/DR0_2/halpha8 | da −16° | png, 6 | Ziegenbalg, CC-BY-NC-SA 4.0 |
| OIII | simg.de/P/NSNS/DR0_2/oiii8 | da −16° | png, 6 | idem |
| SII | simg.de/P/NSNS/DR0_2/sii8 | da −16° | png, 6 | idem |
| OIII · Hα · SII | simg.de/P/NSNS/DR0_2/ohs8 | da −16° | png, 6 | idem |
| Hα sud | CDS/P/SHASSA/H | fino a +15° | jpeg, 4 | Swarthmore College |
| Polveri | CDS/P/WISE/WSSA/12um | tutte | fits, 7 | Meisner & Finkbeiner 2014; HiPS ODbL-1.0 |

- **Dove una mappa non ha cielo** resta DSS2 e la carta lo dice («{mappa} copre solo {zona}: resta DSS2», tavola
  v139). Conta la declinazione del centro. I limiti sono misurati al MocServer su
  quattro ascensioni rette (PanSTARRS finisce fra −30,9° e −32,1°, NSNS fra −16,9° e −17,5°); SHASSA dalla sua descrizione (il suo MOC dice tutto il
  cielo, ed e' sbagliato).
- **Polveri** (Marco, 27/12/2026): polvere diffusa a 12 µm di WISE, stelle quasi tutte tolte, 15". Si chiedono i FITS, non
  le jpeg, che appiattiscono i cirri a pochi grigi: da 0 a 6000 in scala logaritmica, uguale ovunque. Una tessera
  pesa 1 MB: la prima volta e' piu' lenta.
- **Dissolvenza** (Marco, 27/12/2026): con una mappa diversa da DSS2 un cursore «DSS2» sotto la tendina, da 0% (solo
  DSS2) a 100% (solo la mappa, la partenza). Sotto il 100% DSS2 si posa sopra la mappa, e il credito nomina tutte e
  due. Cambiando mappa la misura resta, riaprendo la pagina si riparte da 100%.
- **Mappe confrontate e lasciate fuori** (27/12/2026, stesse zone disegnate da Aladin Lite 3.9.5): si aggiunge solo cio' che le
  altre non mostrano.

| mappa | contro | cosa si e' visto |
|---|---|---|
| Finkbeiner Hα, 6' | NSNS, SHASSA | a nord (Orione, Cigno, Eridano) NSNS mostra le stesse nubi piu' nitide; a sud si legge meglio di SHASSA solo in campo largo (Gum, 20°), sotto i 5° si vedono i pixel |
| DESI Legacy DR10 | PanSTARRS | aloni e gusci piu' chiari (NGC 474), colore dove PanSTARRS manca (NGC 1365); ma M 51 e M 101 azzurre e buchi (67% del cielo, Quintetto di Stephan fuori). Proposta, Marco non l'ha scelta |
| AllWISE colore | WSSA | riquadri di fondo diverso (Toro, Rho Ophiuchi, Cigno), cirri deboli assenti (M 81, Polare) |
| IRIS colore | WSSA | bella nel Toro, ma 6' di risoluzione e tutta bianca in Rho Ophiuchi e nel Cigno |

- NSNS e' non commerciale: mai nel pacchetto, ammessa solo scaricata in cache, col credito accanto alla carta
  (Marco, 24/10/2026; ADR 0003). Fuori Mellinger («All rights reserved»). «DSS2 Hα» non esiste.
- **Solo cache, nessun pulsante «scarica il cielo»** (ADR 0006): le tessere passano dal nostro server, che le
  tiene in `cache/hips`, 2 GB in tutto; oltre, escono quelle viste da piu' tempo.
- **Finche' la foto non c'e' resta lo schema**, che dice perche': «Carico l'immagine di Aladin…», «Aladin non
  risponde: resta lo schema» con «Riprova l'immagine», «Questo browser non disegna la carta del cielo: resta lo
  schema». Nessuno spinner sulla carta intera.
- Sopra la foto, nostri: rettangolo del campo o pannelli (vertici dal backend), un anello sul posto dell'oggetto
  (l'ellisse solo sullo schema, con l'anello in mezzo). **Il campo sta fermo e il cielo si sposta sotto**: trascinando, o con le frecce (4% del lato
  corto, 20% con Maiuscolo); la rotella avvicina, anche mentre
  si trascina; «Rimetti al centro» torna all'oggetto. Il centro nuovo lo
  calcola Aladin e finisce nel progetto salvato. La carta occupa la maggior parte della pagina (Marco).

## Cosa c'e' qui

Gli oggetti del catalogo sopra la foto (Marco, 27/12/2026), come i nomi su una mappa stradale. Solo con la foto;
sul telefono dal passo 44.3.2.11. La cupola usa gli stessi gruppi, colori, regola e «Quanti oggetti».

- **Gruppi e colori**, nell'ordine che decide per un oggetto di piu' cataloghi: Messier fucsia, NGC giallo (Marco), IC
  verde, Sharpless e RCW azzurro, LBN corallo, vdB e Cederblad blu, LDN e Barnard bianco tratteggiato, le
  scoperte recenti lime (le fonti in [`catalogo.md`](catalogo.md)), gli altri viola (token `--oggetti-*`). La sigla e' quella del gruppo; se la principale e' un'altra la scheda la dice.
- **Quando uno compare** (`catalog/sky_labels.py`, scritto al caricamento in `catalog_labels`): in ogni gruppo gli
  oggetti si mettono in fila per la media di due posti, quanti sono piu' piccoli e quanti meno luminosi (senza
  magnitudine conta la dimensione, a pari chi ha un nome). Ognuno ha un posto largo quanto la distanza dal piu' vicino
  che gli sta davanti, e si vede quando quel posto misura almeno 150 px. «Quanti oggetti» (cursore 10-100%, Marco
  27/12) cambia quel posto: 50% e' la partenza, 100% ne fa stare circa il doppio, scendendo escono prima i meno importanti. Avvicinarsi aggiunge e basta, spostarsi non
  cambia niente; sul catalogo vero 60-130 oggetti da 30° in su, meno da vicino (10-70 a 8°, 1-11 a 1°). Alla vista piu' stretta (0,5°) ci sono tutti. Gli oggetti
  aggiunti per nome ci sono sempre.
- **La regione e' indicativa**: ellisse del catalogo, cerchio senza angolo o asse minore, puntino senza dimensione o
  sotto 3 px. Un oggetto col centro fuori vista si disegna se la sua regione entra. Due sigle non si coprono: resta
  quella davanti.
- **«Oggetti»**: la legenda e' il filtro, un gruppo spento sparisce dalla carta e dall'elenco; un interruttore spegne
  tutto. «Mai ripresi» (spento con l'archivio vuoto). «Buoni stanotte»: gli altri attenuati; e' la regola di «Migliori di
  stanotte» con le Impostazioni e la Luna in banda larga, spento senza sito. «Adatti al mio setup»: via chi e' sotto il 10% del lato
  corto (`planner_small_pct`, Impostazioni; chi non ha dimensione resta), i grandi dicono la griglia piu' piccola che li
  contiene a un angolo qualunque, sovrapposizione 20%, fino a 6 × 6. Il browser ricorda le scelte; si parte da tutto
  acceso e nessun filtro.
- **Il tocco**: sulla sigla la scheda di quell'oggetto; altrove tutto cio' la cui regione contiene il punto, o il cui
  centro e' entro 12 px allo zoom del tocco, anche non ancora comparso, dal piu' grande. Uno solo e' la scheda, piu' d'uno l'elenco. Invio
  guarda al centro. Scheda: tipo, nome, dimensione, piu' alto stanotte, ore visibili, ore gia' riprese, come sta nel
  campo, «Inquadra questo» (tiene il setup in uso, anche di prova). Senza sito, o col cielo di stanotte in
  preparazione, altezza e ore lo dicono. Se gli oggetti non arrivano la carta lo dice, con «Riprova».
- **Zoom**: da 0,5° a 90° di larghezza; un campo che da solo ne chiede di piu' si allontana fino a starci intero. Oltre i bordi di una mappa parziale il cielo e' nero: la copertura si giudica
  al centro.

## La cupola

Dati dal backend (45.0.2), pagina in `frontend/src/cupola/` con three.js 0.188.0 (45.0.3; ADR 0057). Tavola: `cupola.js` in
`handoff/desktop/pagine/componenti/`: la pagina ne prende il disegno, non i conti ne' i dati. Solo sul computer: sul
telefono al passo 44.3.2.11.

| dato | rotta | da dove |
|---|---|---|
| Stelle fino a mag 6,5 con colore B-V e 426 nomi propri | `/sky/chart` | HYG 4.4, CC BY-SA 4.0 |
| Linee delle 88 costellazioni, posto del nome, stella piu' luminosa | `/sky/chart` | Stellarium 26.3 `modern_iau`, CC BY-SA 4.0 |
| Eclittica | `/sky/chart` | obliquita' J2000, IAU 2006 |
| Via Lattea, immagine in grigi 1024 × 512 | `/sky/milky-way` | NASA, Deep Star Maps 2020 (SVS 4851) |
| Giri del cielo, Sole, Luna e sette pianeti, i due bordi del sito | `/sky/night` | Skyfield, scritti in `tonight_sky` |
| Ore per oggetto delle mie riprese | `/sky/shot` | l'Archivio |
| Oggetti del catalogo | `/sky/objects` su tutto il cielo (raggio 180°) | la regola di *Cosa c'e' qui* |
| Ore, crepuscoli e fase della Luna | `/tonight` | `effemeridi.md` |

- **Il cielo fisso viaggia con l'app** (`catalog/sky/`, col suo NOTICE; lo rifa' `tools/cielo_cupola.py`): funziona
  senza rete, e il browser lo riscarica solo se cambia. Via Lattea della NASA e non della tavola: quel disegno
  viene da un catalogo del 2000 senza licenza scritta.
- **Nomi delle costellazioni** dal codice, in latino (`frontend/src/costellazioni.ts`, la loro casa). Il nome sta in
  mezzo al pezzo piu' grande della figura: quello del Serpente sulla testa, non su Ofiuco.
- **La notte** va da mezzogiorno a mezzogiorno nel fuso del sito, un campione ogni 30 minuti: il giro del cielo e' un
  quaternione da J2000 a est, alto, sud (gli assi di three.js), e fra due campioni si gira in modo uniforme. Contro
  Skyfield stelle e corpi stanno entro 0,01°, anche a meta' fra due campioni. Resta fuori l'aberrazione (20"); niente
  rifrazione, come in ogni altezza dell'app.
- **I bordi** arrivano col margine del sito, un valore per grado di azimut, vuoto dove il cielo e' libero.
- **Le mie riprese**: una riga per oggetto, dal piu' ripreso, con quanti frame non dicono il loro tempo. Luna, pianeti,
  comete e asteroidi non ci sono: non hanno un posto fisso.
- Senza sito o fuso la notte lo dice (`no_site`), non ancora scritta anche (`pending`): il cielo fisso c'e' lo stesso.

### A schermo

Scelte di Marco del 28/12/2026, su un confronto prima e dopo.

- **Tre viste.** *Cupola*: da fuori, con la meta' verso chi guarda aperta; si vede dentro, come da terra. *Dentro*: dal
  centro, coi bordi del sito come muro. *Sfera*: tutto il cielo visto da fuori come un globo
  celeste (le figure vicine al rovescio, come su ogni globo), trasparente, il lato lontano attenuato, in alto il
  polo che si vede dal sito. Si parte dalla Cupola, voltata dove passano i pianeti: a sud; da un sito australe, a nord.
- **La lista comanda il cielo.** «Le mie riprese» lo colora con le ore (dal viola al giallo chiaro; il massimo e' la piu'
  ripresa) sulla Sfera, girata dove ce ne sono di piu'; le altre liste tornano alla Cupola. Una lista nuova gira la
  Cupola verso i suoi primi, se meno di meta' si vede. I numeri vanno sulle prime 12 righe; chi ne coprirebbe un altro
  resta un puntino.
- **Scegliere un oggetto** gira il cielo verso di lui e apre la scheda al posto della lista («← Lista»). L'arco e' il
  suo percorso della notte, con le ore: intero nel cielo libero, tratteggiato dietro i bordi del sito. *Pianifica* vola
  da lui, poi apre l'inquadratura; scegliere altro, tornare alla lista o chiedere una vista l'annulla, e il cielo torna dov'era.
- **Un cambio di vista arriva sempre in fondo**: finche' cammina, trascinare e la rotella non lo fermano.
- **L'ora e' una** per cielo, barra, lista e scheda. La barra va dal tramonto all'alba (`chart` di `/tonight`); si parte
  da adesso, di giorno dall'inizio del buio. Dove sta un oggetto a quell'ora lo dice la pagina col giro del cielo: e'
  geometria del disegno, e l'ora la sceglie chi guarda. *Sotto* l'orizzonte, *coperto* dai bordi del sito, *basso*
  sotto l'altezza minima dei Criteri, *alto*. Le ore visibili restano quelle scritte dal backend.
- **Sotto l'orizzonte** un avviso dice fin dove sale e a che ora; porta a quell'ora, o alla Sfera.
- **«Mostra»**: pianeti, Luna e Sole, costellazioni, Via Lattea, eclittica, griglia (spenta di partenza), nomi, altezza
  minima, numeri della lista, i cataloghi e «Quanti oggetti». Il browser ricorda.
- **Senza WebGL**, o se il cielo non arriva, la carta lo dice e la lista resta.
