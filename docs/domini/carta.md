# La carta del cielo -- contratto

Il cielo del Planner (passo 45, ADR 0057): una **cupola 3D** nostra per orientarsi, il **cielo fotografato** di
Aladin Lite sotto il campo per inquadrare. Lo schema che resta senza la foto sta in `planner.md`, *La carta*.

## Le prove

| richiesta | prova |
|---|---|
| Vedo il mio campo su una foto vera del cielo, alla scala giusta | `cielo-visore.test.ts`, `planner-cielo.test.tsx`; misura in ADR 0057 |
| Sposto il cielo sotto il campo e il centro finisce nel progetto | *il centro si sposta* (`planner-cielo.test.tsx`) |
| Scelgo fra sette mappe; dove una non arriva me lo dice | *le mappe*; `test_sky_maps.py` |
| Cio' che ho gia' guardato resta, anche senza rete, entro un tetto | `test_sky_maps.py` |
| La pagina che porta la chiave resta chiusa | `test_api_page.py` (*aladin_s_page*), `test_sky_maps.py` |
| La cupola: ora, orizzonte del sito, cosa e' alto, le mie riprese | passi 45.0.2 e 45.0.3 |

## Il cielo fotografato

- **Aladin Lite 3.9.5**, LGPL-3.0-or-later (Marco, 27/12/2026; ADR 0057), in una cornice sua. Il README dice non
  finito il supporto ai telefoni: sul telefono resta lo schema fino al passo 44.3.2.11, dove si prova. Scartati:
  Stellarium Web Engine (nessuna release; l'AGPL sarebbe compatibile), d3-celestial (fermo dal 2020), <!-- software-ok -->
  VirtualSky (non open source).
- **Logo di Aladin visibile** («please leave the Aladin logo and link intact») e credito «CDS Aladin Sky Atlas,
  Unistra/CNRS · {mappa}», col link: logo a sinistra e credito a destra, che non si coprano; con NSNS anche «Northern Sky Narrowband Survey, S. Ziegenbalg, CC BY-NC-SA».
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

- **Dove una mappa non ha cielo** resta DSS2 e la carta lo dice («{mappa} copre solo {zona}: resta DSS2», tavola
  v139). Conta la declinazione del centro. I limiti sono misurati al MocServer su
  quattro ascensioni rette (PanSTARRS finisce fra −30,9° e −32,1°, NSNS fra −16,9° e −17,5°); SHASSA dalla sua descrizione (il suo MOC dice tutto il
  cielo, ed e' sbagliato).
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

## La cupola

Passi 45.0.2 (dati dal backend) e 45.0.3 (pagina). Senza foto: stelle vettoriali HYG fino a mag 6.5 (CC BY-SA),
Via Lattea, costellazioni, oggetti del catalogo, orizzonte del sito coi due bordi. Tavola: `cupola.js` in
`handoff/desktop/pagine/componenti/`.
