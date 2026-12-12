# Per Claude Code · porting (v97, 12/12/2026)

Da Claude Design. Versione finale dopo il brief del 6/11 (v60–v73): sostituisce in `handoff/design/` la consegna v58.6. La tavola e' la specifica, aspetto e funzioni (regola del 27/10); controlla ogni pagina con la lista di /porta-tavola prima di portarla. Sostituisce `docs/archivio/per-claude-code-porting-v32.md` (resta valido per tutto cio' che qui non e' detto).

## Da dove partire

1. `README.md`: dove sta cosa.
2. `docs/COMPONENTI.md`: i componenti con parametri, stati, classi e chi li usa. I due Planner nuovi (`PlannerSolare2`, `PlannerEventi2`) sono aggiornati alla v58; gli altri sono alla v32 con le seconde passate segnate.
3. `docs/DECISIONI.md`: perche' ogni cosa e' cosi'. Le sezioni v49–v58.5 sono l'ultimo giro (linguaggio bento, desktop e telefono allineati, Planner).
4. `pagine/Sistema.dc.html`: token, telaio e mattoni veri, desktop e telefono; i due Planner si aprono a richiesta, con «Desktop ↗» e «Telefono ↗».

## Il foglio

`pagine/astrolog.css`, unico per tutte le pagine (~3400 regole, 380 token). Da copiare com'e'. In testa i token (due modi × cinque accenti, col contrasto accanto), poi i componenti (`al-c-<nome>__…`), poi le pagine (`al-<pagina>__…`). I caratteri sono in `pagine/caratteri/` (`caratteri.css`).

Nuovo dalla v58.5: il vetro sul cielo dei Planner.
- Token: `--vetro`, `--vetro-bordo`, `--vetro-filtro`, `--cielo-testo-2` (11,6:1 sul vetro), `--cielo-fondo`, `--ombra-vetro`, `--ombra-finestra`, `--ombra-foglio`, `--ombra-bordo`, `--cielo-scurisci`.
- Classi: `al-bottone--vetro` (bottoni e tendine sul cielo), `al-vetro` e `al-vetro--alto` (righello, momenti dell'evento, bolla delle pagine), `al-bottone--velo` (bottone chiaro su una striscia del cielo, desktop).

Nei Planner restano inline: posizioni e misure che vengono dai dati o dal gesto (pan, rotazione, altezza del foglio), le ombre del testo sul cielo, i colori del disegno (pianeti, Luna, tracce: `AL.CIELO_D`, `AL.CORPI`).

## Le pagine

Ogni pagina e' desktop e telefono nello stesso file (formato automatico, o `?formato=telefono`). Gli indirizzi `?…` aprono uno stato o un oggetto: nel codice vero diventano le rotte o lo stato iniziale.

| pagina | componenti | indirizzo |
|---|---|---|
| `Archivio.dc.html` | Avviso, BarraFiltri, Carta, Filtri, Finestra, FinestraRiepilogo, PillolaScelta, Scheletro, Telaio | — |
| `Attrezzatura.dc.html` | Avviso, Modulo, Pillola, Scheletro, Telaio | — |
| `Cerca.dc.html` | Telaio | — |
| `Da confermare.dc.html` | Avviso, PillolaScelta, Scheletro, Telaio | — |
| `Dashboard.dc.html` | Avviso, CalendarioNotti, CardMeteo, Carta, Luna, Pillola, PillolaScelta, Ripresa, Scheletro, Telaio | — |
| `Impostazioni.dc.html` | Avviso, Carta, SceltaTema, SezioneServizi, Telaio | `?sezione=` |
| `Meteo.dc.html` | Avviso, CardMeteo, Carta, Pillola, PillolaScelta, Ripresa, Scheletro, Striscia, Telaio | — |
| `Misure dei frame.dc.html` | MisureFrame, Pillola, PillolaScelta, Quartili, Telaio | — |
| `Notti.dc.html` | Avviso, BarraFiltri, CalendarioNotti, Carta, Filtri, FinestraRiepilogo, Luna, Pillola, Ripresa, Scheletro, Striscia, Telaio | — |
| `Piano della notte.dc.html` | Carta, Finestra, Luna, Telaio | `?stato=` |
| `Planner.dc.html` | Avviso, BarraFiltri, Carta, CieloCriteri, CieloLista, CieloNotte, Finestra, Menu, PlannerEventi2, PlannerSolare2, Telaio | `?ora=` `?vista=` `?livello=` `?sel=` `?disp=` `?lista=` `?piano=` `?vola=` `?pianifica=` `?stato=` `?da=` `?n=` `?c=` `?rot=` `?mos=` `?fil=` `?fatte=` `?ob=` `?oggetto=` `?setup=` |
| `Primo avvio.dc.html` | Avviso, SceltaTema | — |
| `Progetti.dc.html` | Avanzamento, CalendarioNotti, Carta, Telaio | `?nuovo=` `?n=` `?solnuovo=` `?p=` `?com=` `?mos=` `?filtro=` `?c=` `?ra=` `?dec=` `?rot=` `?fil=` `?vis=` |
| `Riepilogo.dc.html` | Riepilogo | — |
| `Selezione dei frame.dc.html` | Avanzamento, Avviso, CalendarioNotti, Carta, Finestra, Pillola, PillolaScelta, Telaio | `?stato=` `?modo=` `?accento=` `?vista=` `?progetto=` `?notte=` `?errore=` `?anteprima=` |
| `Statistiche.dc.html` | Avviso, Carta, PillolaScelta, Telaio | `?stato=` |

Tavole degli stati difficili: Attrezzatura, Da confermare, Dashboard, Impostazioni, Meteo, Notti, Primo avvio, Progetti, Riepilogo, Selezione dei frame (`pagine/* stati.dc.html`). Planner, Piano della notte, Statistiche portano i loro stati nei Tweaks e in `?stato=`. Da confermare apre una sezione con `?sezione=` (`siti`, `senza-data`).

## Il Planner (v57–v58)

Tre modi con le linguette in alto: Cielo profondo · Sistema solare · Eventi (`?pianifica=solare`, `?pianifica=eventi`). La stessa forma in tutti e tre:
- **Desktop**: il cielo largo e la colonna di 424 px; sul cielo una riga sola di comandi in alto, il righello o i momenti in basso, i crediti in una riga.
- **Telefono**: il cielo a tutto schermo; in alto il modo in tendina e il corpo o l'evento (si ritirano mentre il dito muove il cielo); in basso il bordo del foglio (tocca o tira su) con la bolla delle pagine; il foglio a tre altezze (chiuso · meta' · pieno) con le linguette. «Come si inquadra» / «Come si usa» al primo avvio, una volta per modo (`localStorage`: `astrolog-planner-gesti`, `astrolog-planner-solare-gesti`, `astrolog-planner-eventi-gesti`).
- **Sequenza per SharpCap** nel Sistema solare e negli Eventi, con «Esporta per SharpCap» come nel Piano della notte (file `.scs`).
- I dati coincidono col Piano della notte: ISS sulla Luna 1/10 alle 03:41:12 (0,8 s, ripresa dalle 03:36 per 10 minuti), Macchia Rossa al meridiano 05:20, le riprese salvate di Luna, Giove, Saturno.
- `pagine/Mappa del transito.html`: la mappa dei posti (Leaflet + OpenStreetMap), aperta in un iframe da PlannerEventi2. I posti sono in `componenti/transiti.js`.

## Cosa e' simulato (nel codice vero lo fa l'app)

- **Dati**: `componenti/dati.js` (notti, progetti, archivio), `dati-cielo.js` e `catalogo.js` (oggetti), `dati-statistiche.js` (sei anni), `transiti.js` (posti per la ISS).
- **Calcoli**: `soglie.js` (`ALsoglie`: verdetto e punteggio della notte, giudizi, impostazioni in `ALsoglie.imp` con la loro fonte). Le funzioni sono il contratto: i numeri arrivano dall'app, il componente li mostra.
- **Cielo**: `cupola.js` e `moto.js` (la cupola, i moti); effemeridi di Sole, Luna e pianeti approssimate; seeing e meteo inventati; lune di Giove e Macchia Rossa con fase simulata.
- **Eventi**: transiti della ISS, eclissi, occultazioni e congiunzioni sono scritti a mano (nell'app: orbita del giorno, canoni di Espenak).
- **Immagini**: Sole, Luna e pianeti nella tavola tengono il posto (SDO, LROC via Aladin, o un disco disegnato). Nell'app sono immagini vere in alta risoluzione.
- **Esportazioni**: «Esporta per SharpCap», «Aggiungi al calendario» (.ics), «Copia» della Diagnostica: a schermo dicono «fatto», il file non si scrive.
- **Adesso**: mercoledi' 30 settembre 2026 a Cima Ekar. L'ora simulata non e' una sola: 21:40 nel cielo profondo, 20:05 nel Sistema solare e negli Eventi. Nel codice vero e' l'ora del computer.

## Cosa non serve portare

- I tre `support.js` (radice, `pagine/`, `componenti/`): sono dell'ambiente di Design.
- Il caricatore `alPronto()` e i `?…` dei Tweaks: servono alla tavola.
- `tema.js`: rimanda ai `var(--…)` del foglio per i colori a schermo; tiene i valori solo per i disegni SVG e canvas (Luna, cupola, grafici). Nel codice vero i colori vengono dal foglio.
- `docs/archivio/`: brief e note chiusi.

## v59 (27/10): i ritocchi dopo l'inventario

Fatti nella tavola, che resta la specifica (DECISIONI v59): Luna 25 / 65 / 0°; Ore di posa al posto delle ore utili (`soglie.posa…`, nel Planner «visibili»); Attrezzatura «Elimina» (Modulo `m.elimina`); «Progetti finiti» in Da confermare, chiesta una volta dalla Dashboard. Classi nuove nel foglio: `al-c-modulo__elimina…`, `al-c-modulo__conferma…`, `al-conf__fin…`. Chiusi poi in v60 (Meteo del Sole: «Sole non disponibile») e v72 (progetto senza obiettivo).

## v60–v73 (6–7/11): il brief prima del porting

Il brief intero e' in `docs/archivio/brief-porting-v59.md`; ogni punto ha la sua sezione in DECISIONI, con le parole a schermo. In breve, cosa cambia per il porting:

- **Regole comuni (v60)**: Trasparenza al posto della Qualita' (`soglie.notte`), cielo in quattro classi okta (`soglie.cielo`), ore di posa, «rispetto al gruppo» al posto del MAD, virgola decimale con una casa sola (`AL.virg` in `tema.js`), colore mai da solo, bersagli da 44. **Telaio** con la prop `app` (normale · caricamento · errore): le pagine passano solo lo stato.
- **Dashboard e Meteo (v61)**: meteo tre per riga sul telefono, calendario della Luna a tre gradini (CalendarioNotti `gradini`), seeing senza chiave da 126 km/h, Sole non disponibile (prop `sole`), otto stati nuovi.
- **Misure dei frame (v62)**: «Altre misure» a gruppi, trasparenza e nuvole con una serie, tilt in px, gradiente in unita' di rumore, frame non confrontabili.
- **Selezione dei frame (v63)**: le partenze si salvano solo in Impostazioni › Selezione dei frame (`ALsoglie.selezione`); sei criteri nuovi; gruppo con guadagno.
- **Archivio, Riepilogo, Notti (v64–v65)**: stili fissi nel foglio; Luna col lato illuminato (`Luna.lato`); Carica altre in corso e non riuscito.
- **Da confermare e Attrezzatura (v66–v67)**: filtri a piu' bande, Correggi, Montatura, Frame senza data; frame da rielaborare per ogni modifica che cambia il cielo.
- **Impostazioni e Primo avvio (v68)**: siti completi, carta «Il cielo del sito» con le quattro vie, ASTAP con D50, chiavi solo in Servizi, Lingua, Cartelle, Backup, Automazione per postazione.
- **Statistiche (v69)**: Bortle misurato (4 mesi), grafici da tastiera.
- **Telaio e Sistema (v70)**: pastiglia Stanotte (`menu="stanotte"`); la Carta del cielo vive solo nel Planner.
- **Planner (v71)**: OpenNGC e stelle fino a mag 6,5 nel pacchetto dell'app (la tavola tiene un catalogo ridotto); immagini dal proxy dell'app, Sole da Helioviewer; un progetto per setup; mosaici 20 %; ore e pose di partenza in Impostazioni (`planner.oreNuovo`, `planner.posaL`, `planner.posaS`); Luna per filtro nei criteri; campionamento col seeing; «mesi buoni». PlannerEventi2: `preset.mappa` (spento finche' i servizi delle mappe non sono scelti: restano striscia, sito e Google Maps) e `preset.orbita` («orbita in caricamento»).
- **Progetti (v72)**: Reinquadra; doppione con un altro setup, Prima di salvare con «{durata} già riprese non conterebbero più» (la conta l'app), errore di salvataggio, Elimina non riuscito; prima scansione «Tutti finiti · Scelgo io · Decido dopo»; progetto senza obiettivo con «Scrivi l'obiettivo».
- **Piano della notte (v73)**: proposte «4 h di posa».

**Restano disegnati, arrivano dopo**: esportazioni N.I.N.A. e SharpCap, ricerche online (JPL, MPC, VizieR, AAVSO, TNS), eventi dall'orbita vera, la mappa del transito, la carta Sole del Meteo, Diagnostica e «Ultimo tentativo» dei servizi.

**Stato**: v60–v73 da approvare da Marco sulla tavola, parole comprese.

## Da v96 a v97 (12/12/2026) · Planner, gli ultimi valori fissi (passo 44.3.1, voce del 10/12)

| Elemento dell'app | Classe | Scelta |
|---|---|---|
| Riga di «Adatta» (riga-31), margin-left:auto | `al-plan__riga-31 al-plan--a-destra` | aiuto nuovo |
| Piano a destra (strato-46), overflow:auto | `al-plan__strato-46` | aggiunto alla classe |
| Bottone del setup (riga-4), min-width:0; al telefono height:44px | `… al-plan__riga-4--setup`; al telefono anche `al-plan__riga-4--tel` | modificatori (riga-4 ha sei usi) |
| Comandi sul cielo (strato-66), z-index:5 | `al-plan__strato-66` | aggiunto alla classe |
| Risultati di Trova, desktop (colonna-2), overflow:auto | `al-plan__colonna-2` | aggiunto alla classe |
| Risultati di Trova, telefono | `al-plan__colonna-37`, come la tavola (ombra 20/50, max-height 56vh, overflow:auto gia' dentro) | l'app prende la classe della tavola, non colonna-2 + max-height |
| Righe dei risultati | `al-plan__griglia-1` a due colonne, a destra l'altezza stanotte come nella tavola. Finche' l'app non la scrive: `al-plan__griglia-1--una` | la tavola resta il riferimento |
| Linguette del foglio (blocco-33), min-width:44px | `al-plan__blocco-33` | aggiunto alla classe |
| Nome sotto la stagione (testo-89), max-width:100% | `al-plan__testo-89` | aggiunto alla classe (serve all'ellissi) |
| Nota del setup (testo-53), padding 2px 10px 6px | `al-plan__testo-53 al-plan__testo-53--nota-setup` | modificatore (testo-53 ha sei usi) |
| Riquadro del Setup virtuale: top 112, left 16, width 420, padding 16, radius 24, gap 12 | `al-plan__riquadro-sopra al-plan__riquadro-sopra--virtuale` | modificatore della classe v95 |
| Etichette dei criteri (colonna-58, -59), text-wrap:pretty | le due classi | aggiunto alle classi |
| Impostazioni › N.I.N.A., cella col nome della camera: font-weight 600, al telefono grid-column 1 / -1 | `al-imp__nina-cella al-imp__nina-cella--camera` (+ `--tel`) | modificatore |
| Fasce di Cielo (CieloFasce.tsx, lettere e tacche sopra la curva) | — | non hanno tavola. Servono le loro dichiarazioni, come nel brief del passo 44.3.1: allora diventano classi. Fino ad allora, in linea solo le posizioni calcolate |

## Da v95 a v96 (9/12/2026) · Ore provvisorie e margine per gli scarti

| Dove | Cosa | Nella tavola |
|---|---|---|
| Impostazioni › Planner | riga «Margine per gli scarti, su ogni filtro», % 0–100, partenza 25 | `Impostazioni`, SG `scarti`; soglie.js `planner.scarti` |
| Planner › Crea | riga del filtro con provvisorie, non trovate, «se ne riprendono»; totale col margine; riga gialla `nonTrov` | `subF`, `PV`, `NT`, `ripMin`, `daFare`; stati «ore provvisorie», «provvisorie non trovate» |
| Progetti | lista: pillole sotto le ore; scheda: riga `prov` e Avviso `nt` con «Apri Notti» | `provS`, `ntS`, `s.prov`, `s.nt`; stato «provvisorie non trovate» |
| Dashboard › Progetti in corso | pillole dopo «fatte di obiettivo», desktop e telefono | `p.prov`, `p.nt`; stato «provvisorie non trovate» |
| Piano della notte | «da riprendere» al posto di «mancano»; nota del margine nel sottotitolo | `propH` |

Classi nuove nel foglio (sezione v96): `al-ore-provvisorie` (+ `--non-trovate`), `al-prog__provvisorie`, `al-dash__provvisorie-tel`, `al-plan__avviso-ore`.

Dati che servono dal plugin e dalla scansione: per progetto e filtro le ore provvisorie con la notte di provenienza; quando la scansione non le trova, quante e di che notte. Le provvisorie spariscono quando la scansione le conferma (diventano fatte) o le dichiara non trovate.

## Da v94 a v95 (9/12/2026) · gli stili fissi che la v94 non copriva (passo 44.3.1, Issue #139)

Le classi stanno nel foglio, sezione «v95», in fondo ad astrolog.css. Hanno le stesse dichiarazioni che l'app usa oggi. In linea resta solo cio' che viene dai dati.

### 1 · Un elemento, due forme
| Elemento dell'app | Desktop | Telefono | In linea resta |
|---|---|---|---|
| Cielo del Planner (tre volte) | `al-plan__cielo` | `al-plan__cielo al-plan__cielo--tel` | l'altezza |
| Fondo del cielo dell'Inquadratura | `al-plan__fondo-inquadratura` | — | — |
| Carta Progetto | `al-plan__carta-colonna` | `al-plan__sezione-tel` | — |
| Carta Mesi buoni | `al-plan__carta-colonna al-plan__carta-colonna--mesi` | `al-plan__sezione-tel al-plan__sezione-tel--mesi` | — |
| Carta Crea | `al-plan__crea` | `al-plan__crea-tel` | — |
| Nome del filtro nella riga | `al-plan__testo-60` | `al-plan__testo-60 al-plan__testo-60--tel` | — |
| Campi gain, offset | `al-campo al-plan__blocco-22` (quella della tavola: ha anche text-align:right e box-sizing, l'app li prende) | `… al-plan__blocco-22--tel` | — |
| Etichetta accanto ai campi | `al-plan__campo-etichetta` | uguale | — |
| N.I.N.A., righe e testate | `al-imp__nina-contenuto` (display:contents) | uguale | — |
| N.I.N.A., cella | `al-imp__nina-cella` (+ `--prima` sulla prima riga, `--banda` sulla cella della banda) | `al-imp__nina-cella--tel`; dopo la prima riga di ogni camera `--nascosta` | — |
| N.I.N.A., intestazione | `al-imp__nina-testata` | uguale | — |

### 2 · Stati
- Linguette della barra del telefono: `al-plan__colonna-45 al-plan__linguetta` (la forma aperta: max-width 90px, padding 0 4px, bianco), poi `--corrente` (testo var(--cielo-accento)), `--ritirata` (max-width 0, opacity 0, padding 0), `--barra-aperta` (sfondo rgba(255,255,255,.16)). Nessuno stile in linea.
- Pulsante dell'avviso nel cielo: `al-plan__avviso-pulsante` (var(--cielo-accento) e il suo testo); col segno «!» aggiungi `--segno`.
- Scelta del crepuscolo in Impostazioni › Planner: `al-imp__anello`, scelta `al-imp__anello--scelto` (anello 1,5 px: var(--linea) / var(--accento); peso 500 / 600).

### 3 · Elementi che la tavola non ha
| Elemento | Classe | In linea resta |
|---|---|---|
| Angolo in alto a destra del cielo | `al-plan__angolo` | — |
| Pannello della ricerca sopra il cielo | `al-plan__pannello-ricerca` | — |
| Pannello della ricerca sul telefono | `al-plan__pannello-ricerca-tel` | — |
| Tendina dei risultati | `al-plan__colonna-3 al-plan__colonna-3--tendina` | — |
| Scheda dell'oggetto aperta sopra | `al-plan__scheda-sopra` | dimensioni e posto, se calcolati |
| Riquadri Setup, Adatta | `al-plan__riquadro-sopra` | il posto e la larghezza |
| Messaggio al centro del campo | `al-plan__messaggio-centro` | — |
| Gruppo della rotazione | `al-vetro al-vetro--alto al-plan__rotazione` | il posto |
| Pillola del nome sotto il campo | `al-vetro al-vetro--alto al-plan__pillola-nome` | il posto |
| Etichetta del pannello di mosaico | `al-plan__etichetta-mosaico` | il posto |
| Maniglia della rotazione | `al-plan__maniglia`; con i comandi ritirati anche `al-plan--senza-eventi` | il posto |
| Telefono, comandi in alto a sinistra | quelli della tavola: `al-plan__strato-62` (12 px), `-63` (64 px), `-64` (116 px), gia' con l'area sicura; col foglio pieno anche `al-plan--senza-eventi`. Attenzione: -63 ha justify-content:space-between e -64 va in colonna, come nella tavola | — |
| Avviso «salvato» | `al-plan__salvato` | — |
| Riga del progetto in corso (Salva) | `al-plan__salva-riga` | — |
| Pallino del filtro | `al-plan__pallino`; nel menu Aggiungi anche `--menu` | il colore |
| Righe dei valori di Stanotte | `al-plan__riga-18` (13 px); dove e' 12 px anche `--piccola` | — |
| Stelle, cella | `al-plan__stelle-cella` | — |
| Testo copiabile del foglio del telefono | `al-plan__strato-71 al-plan__strato-71--copiabile` | — |
| Curva della notte | `al-plan__curva` | — |

### 4 · Una dichiarazione in piu' o in meno: le scelte di Design
**Nella tavola c'e', nell'app no → l'app prende la classe com'e'**, tutte: colonna-25, testo-55, griglia-5, riga-18, colonna-17/-18, riga-29, griglia-7, testo-60, testo-98, testo-67/-90, testo-44, riga-8, strato-35, testo-41, blocco-3, strato-1, riga-28/-66. La tavola e' il riferimento; sono differenze di una dichiarazione, e lo stato calcolato cambia solo li'.
- griglia-1: anche con una riga che ha un solo figlio l'app prende le due colonne della tavola. Se nella riga manca il valore a destra, va messo come nella tavola. Se non c'e' proprio, la colonna vuota toglie solo 12 px di spazio: va bene cosi'.

**Nell'app c'e', nella tavola no:**
| Classe | Dichiarazione dell'app | Scelta |
|---|---|---|
| colonna-22 | grid-column:1 / -1 | resta: aggiungi `al-plan--tutta` |
| riga-22 | border-radius:999px | si toglie (la riga non ha sfondo: non si vede) |
| strato-1 | outline-offset:-4px | resta: `al-plan__strato-1--fuoco` (il fuoco da tastiera dentro il campo, da tenere) |
| blocco-16 | pointer-events:auto | resta: aggiungi `al-plan--eventi` |
| blocco-17 | padding 0 14px | si allinea alla tavola: 12 px |
| testo-5 | text-wrap:pretty | si toglie |
| testo-3 | font-weight:600 | si toglie: il peso e' quello della tavola |
| riga-21 | flex:none | si toglie |
| testo-17 | padding 0 8px; box-sizing | si toglie |
| testo-7 (nota delle stelle) | grid-column:1/-1; margin:-6px 0 4px 20px | resta: aggiungi `al-plan__stelle-nota` |
| «Aggiungi» della carta Crea | align-self:flex-start | resta: aggiungi `al-plan--inizio` |
| contenitori in display:contents dell'app | overflow, z-index, padding, max-width, min-width | su un display:contents non fanno niente: si tolgono. pointer-events invece passa ai figli: `al-plan--eventi` / `al-plan--senza-eventi`. Se il contenitore non e' display:contents, l'elemento va messo nel posto della tavola |

## Da v93.2 a v94 (9/12/2026) · Planner nel foglio

- astrolog.css: il blocco «Planner (v32…)» e' tolto (290 regole non usate); in fondo il blocco «v94 · Planner v84 nel foglio», diviso per file (Planner, CieloCriteri, CieloLista, CieloNotte, Planner Cielo senza carta) e poi «v94 · Impostazioni › N.I.N.A.».
- Nelle tavole lo style= resta solo coi valori dai dati. Nel porting: ogni style= fisso dell'app per queste parti diventa la classe che la tavola porta sullo stesso elemento; le classi si leggono nella tavola, non vanno ricavate.
- Le classi sono una per insieme di dichiarazioni: due elementi con la stessa classe hanno lo stesso aspetto, anche se stanno in parti diverse della pagina.
- Restano fuori PlannerSolare2 e PlannerEventi2 (non erano nella voce).

## Da v92 a v93 (8/12/2026)

| Voce della coda | Dove | Cosa portare |
|---|---|---|
| Niente SharpCap | Piano della notte, componenti/PlannerSolare2, componenti/PlannerEventi2, Sistema, componenti/nina-ricerca.js | Togliere ogni export e sequenza SharpCap. Linguetta Sistema solare: nessun export. Eventi di stanotte: righe informative (icona orologio), niente drag, niente «nel piano». |
| Crea: gain/offset/binning | Planner (`goDi`, riga sotto i filtri) | Valori da Impostazioni › N.I.N.A. per camera e banda; modifica per progetto salvata sul progetto. |
| Frame per le stelle | Planner (`stelle`) | Mono: «Stelle · R, G, B» n×3; colori: «Stelle · un filtro». Entra nell'export N.I.N.A. |
| Impostazioni › N.I.N.A. | Impostazioni (`sezione=nina`), componenti/SezioneServizi (`S.nina`) | Postazioni (nome, ultima volta sentita, chiave mostrata una volta, «…a3f9», Nuova chiave, Spegni), dithering ogni N frame, camere × banda larga/stretta. |
| Cielo senza carta | Planner Cielo senza carta (+ stati) | Quando WebGL non c'è: lista con il punto più alto della notte; Tweak `caso` con i sei casi a parole. |
| Torre, blocchi del plugin | Torre di controllo (+ stati) | Numeri Fuoco e Fondo con grafici `af`/`ist`; `errore` per scheda; Attrezzatura in pillole; stati `stella persa`, `tutte fuori linea`, `giorno`. |

Campi che la Torre si aspetta dal contratto (nomi da confermare con la chat del plugin):
- istogramma ultima posa: 100 classi (conteggi), estremi in ADU, mediana ADU;
- ultimo autofocus: punti (posizione, HFR), parametri della curva adattata, posizione scelta, R², ora;
- ultimo errore: ora, testo, origine (plate solve, guida, sicurezza…);
- lato del pilastro e ora del prossimo flip; rugiada: margine °C sul punto di rugiada, potenza della fascia %;
- guida: evento «stella persa» (PHD2 StarLost) distinto da RMS alto.

v93.2: Impostazioni › N.I.N.A. ha tre stati per le camere (`stato` di SezioneServizi: «nina: camere in caricamento», «nina: camere non disponibili», «nina: nessuna camera»), con Scheletro e Avviso come Servizi; il dithering parte da 1; il Planner nomina i filtri delle stelle da Attrezzatura (mono: R, G, B del setup; colori: il filtro a banda larga del progetto, se no quello del setup; mono senza RGB: «mancano R, G, B»).

v93.1, l'avviso: evento del plugin di tipo «avviso» (codice, ora, testo, postazione) distinto da «errore»; la Torre mostra l'ultimo per scheda e ogni avviso nel diario col segno «!». Codice ignoto → «altro avviso» con il codice. Se il lato del pilastro arriva ricavato e non dal driver, il plugin lo dica (campo da concordare), perche' la pillola lo scrive.

Stati della Torre: «tutte fuori linea» quando nessuna postazione invia da più di 3 × interval_s; «giorno» quando nessuna sequenza è in corso e il buio non è ancora cominciato (mostra l'ultima notte di ciascuna).

## Da v85 a v92 (7–8/12): plugin N.I.N.A., giri B e C della coda, rotazione, Torre di controllo

Dettaglio di ogni voce in `docs/DECISIONI.md`, alle sezioni con lo stesso numero. Le voci della coda «Per Claude Design» date il 6/12 sono tutte fatte, tranne «Telefono come app» (dopo il porting).

### Voci della coda: dove sono fatte

| voce della coda | versione | dove nella tavola |
|---|---|---|
| Impostazioni › Planner, Luna per oggetto (44 C3c) | v84 | Impostazioni › Planner |
| Progetti, ordine «Data» | v84 | Progetti |
| Archivio › etichetta dei progetti (44, 44.1) | v83 | Archivio |
| Planner › Cielo profondo compilato, vista senza carta (44.3) | v83 | Planner |
| Dashboard, dettaglio della Luna (#70) | v84 | Dashboard |
| Primo avvio, il guscio (33 B) | v84 | Primo avvio |
| Impostazioni: Servizi, Scansioni, Backup (33 E); Cartelle e ASTAP (33 D); Siti (33 C); Selezione dei frame | v84 | Impostazioni |
| Attrezzatura, «Aggiungi strumento» coi tasselli | v84 | Attrezzatura |
| Giudizi di gruppo, DECISIONI riga 71 (40.9) | v84 | DECISIONI |
| Parola «corredo» (passo 17) | v84 | codice delle tavole |
| Da confermare, porting delle domande (12/11) | v90 | Da confermare |
| Da confermare, domanda del filtro a due strade (40.6) | v90 | Da confermare (+ stati) |
| Attrezzatura, dettaglio del setup (13/11) | v90 | Attrezzatura |
| Attrezzatura, treno ottico (14/11) | v90 | Attrezzatura, `astrolog.css` (`.al-treno__tratto`) |
| Attrezzatura, modulo di un pezzo (33 D) | v90 | Attrezzatura |
| Selezione dei frame C4 (40.1) | v90 | Selezione dei frame (+ stati) |
| Dashboard › Progetti in corso (44) | v91 | Dashboard (+ stati) |
| Strumenti duplicati di ogni genere (42.1) | v91 | Da confermare |
| Cerca online in Da confermare (41.5) | v91 | Da confermare (+ stati) |
| Orbite di comete e asteroidi (41.4) | v91 | Impostazioni › Servizi (`SezioneServizi`) |
| Attrezzatura, larghezza (nm) coi suggerimenti (39) | v91 | Attrezzatura, `Modulo` (`sugg`) |
| Cartelle che si sovrappongono (38) | v91 | Primo avvio, Impostazioni › Cartelle |
| Meteo, Condensa (15) | v91 | Meteo, `CardMeteo` (`collegamento`, `indirizzo`) |
| Meteo, Campionamento (14) | v91 | Meteo |
| Riquadro della scansione (#20) | v91 | `Menu` (`scansione`), Sistema |

### Pagine e componenti nuovi o cambiati

- **Pagine nuove**: `Torre di controllo` (+ `stati`), `Opzioni NINA`, `Ricerca NINA B` (scelta), `Ricerca NINA riquadro`, `Stanotte NINA v2` (+ `stati`, `riquadro`). Scartate e tenute come archivio: `Stanotte NINA v1`, `Ricerca NINA A`. Le pagine «NINA» sono il plugin (WPF, solo scuro): vanno alla chat del plugin, non nell'app.
- **Planner** (v89): rotazione 0–179°, riga «Rotazione della camera» (Tweak `camera`).
- **Componenti cambiati**: `Menu` (fasi, ricevuta, voce «Torre di controllo»), `Modulo` (`sugg`), `CardMeteo` (`collegamento`, `indirizzo`), `SezioneServizi` (orbite), `NinaRicercaLinea` (`stretta`, aree da toccare), `NinaIcona`.
- **Foglio**: blocchi v87 (token `--tipo-aavso`, `--filtro-v`, `--filtro-i`, `--filtro-trasparente`) e v90 (`--durata-disegno`, `--curva-disegno`, `al-tratto-disegna`, `.al-treno__tratto`; tondo e riga della risposta scelta).

### Contratto col plugin (v1), dalla Torre e dalla rotazione

Rotte e campi in inglese, a schermo italiano: `/api/v1/nina/status` (dal vivo, senza coda), `/events` (con coda, `id` unico), `/exposures`, `/thumbnail`, `/rotation`. Fuori linea dopo tre invii mancati, sull'ora di arrivo. La postazione dalla chiave (una per postazione). Pausa come codice (`clouds`, `safety`, `waiting_target`), chiusura `shutdown`. Nuovo dalla v92: `guide_rms_ra_arcsec` e `guide_rms_dec_arcsec` nello stato, e AstroLog tiene per la notte la serie dell'RMS (per il grafico della guida); `star_count` in ogni posa. Rotazione: `rotation_deg` (angolo di posizione da nord verso est, 0–179), `pier_side`, `mirrored`, `has_rotator`, `camera`, `focal_mm`, `solved_at`.

### Torre di controllo, gli stati (v92.3)

In corso ● (pulsa, fermo col movimento ridotto) · in pausa · nuvole / sicurezza / aspetta l’oggetto / altro motivo ‖ · fuori linea da {n} min ○ (più di tre `interval_s` dall'ultimo arrivo; la scheda resta con l'ultimo stato attenuato) · N.I.N.A. chiuso ■ (`shutdown`, con l'ora e «chiusura voluta, non un guasto»). Tavola «Torre di controllo stati», desktop e telefono: pieno, una postazione, in pausa, in pausa con motivo nuovo, guida persa, campagna, notte finita (chiuso), nessuna postazione (vuoto), più i quattro grafici. Il diario mostra ogni evento una volta (per `id`).

Nel Planner il bottone si chiama «Usa» dentro la riga «Rotazione della camera: 158°» (testo per i lettori di schermo: «Usa la rotazione della camera»): a schermo si dice «rotazione», non «angolo» (Marco).

### Scelte di Design da confermare (con Marco)

1. Da confermare, filtro: la strada di partenza è «Filtro esistente» se uno dei filtri ha la banda dei frame, se no «Nuovo filtro» con la banda già scelta.
2. Selezione dei frame: «bin 1» non si scrive nelle linguette, anche con bin 2 nello stesso filtro.
3. Meteo, Campionamento: seeing buono fino al limite del setup F, incerto fino a 1,5 F, poi non adatto.
4. Meteo, Condensa: qui la soglia per ora è simulata dalle nuvole; l'app usa Beysens (nuvole, vento, quota).
5. Da confermare, Cerca online: l'esempio usa UGC 12158 = PGC 69533 (il PGC 2557 del testo della coda è M 31).
6. Planner, rotazione: dopo quanti giorni una misura è «vecchia» (qui 12 come esempio); se mostrare `mirrored`.
7. Torre di controllo: voce nel menu «Altro»; disco libero giallo sotto 100 GB.
8. Dashboard, pochi progetti: con uno o due, l'invito al Planner sotto le righe.

### Cosa non è stato controllato

Le tavole dalla v83 alla v92 sono state provate stato per stato (nessun errore nella logica), ma non guardate a schermo: va fatto col primo passaggio di /porta-tavola.

## v84 (6/12): giro A, 11 correzioni piccole

Dettaglio in `docs/DECISIONI.md`, «v84». Per il porting: i testi di Impostazioni (Luna per oggetto, Servizi, Backup, Selezione dei frame), l'ordine «Data» di Progetti, la legenda della Luna della Dashboard, le regole nuove in fondo a `astrolog.css` (blocco «v84»). I nomi `setups`, `setupDi`, `setupV` e la prop `setup` sono solo delle tavole.

## v83 (6/12): passo 44, i progetti nell'Archivio e il Planner compilato

Dettaglio in `docs/DECISIONI.md`, «v83».

1. **Archivio** (44.1): etichetta «✓ Progetto finito» con data (o «1 di 5 produzioni») su carta ed elenco, link a sé verso Progetti con l'oggetto; filtro «Progetto». Un progetto in corso esce dall'Archivio coi frame del suo setup e ci torna finito: l'etichetta vale solo per i finiti.
2. **Finestra dell'oggetto** (componente Riepilogo, solo se chi apre passa `oggetto.prog`): nella carta Setup, per setup, «Progetto finito il … · Apri in Progetti ↗» oppure il gesto «È un progetto in corso ↗» verso `Planner.dc.html?da=archivio&oggetto=…&setup=…`.
3. **Planner › Cielo profondo** (44.3): nome del progetto in cima al piano; ore fatte per filtro accanto all'obiettivo (anche «senza obiettivo» e «aggiunto a mano», barretta, frame che mancano); inquadratura «dai tuoi frame» con «Va bene» / «Torna ai frame»; frame con due setup («Setup ▾» e la nota nel piano); vista senza carta (schema alla scala vera, ellisse, griglia, N/E, riquadro «Schema»). Stati delle tavole: «dall'Archivio», «dall'Archivio, due setup», «senza carta».
4. **Dati**: l'ellisse vuole asse minore e angolo dal catalogo (OpenNGC). `FRAME` e `FORMA` nel Planner sono simulati. `catalogo.js`: NGC 1499.
5. **Obiettivo**: coi frame per filtro l'obiettivo di un progetto in corso e' il totale (fatte + mancanti). Da confermare col modello dei progetti dell'app.

## v82 (11/11): tutto IAU, console pulita

1. **Stelle**: `dati-cielo.js`, «nomiStelle», nomi propri IAU (WGSN). Nell'app i nomi delle stelle vengono dal catalogo, uguali in ogni lingua.
2. **Bortle**: «a parte Pleiades» nel testo del centro citta'.
3. **Console**: solo tavola (cache di catalogo.js, componenti aperti senza props). Nulla da portare.

## v81 (11/11): segnaposto, nomi dal catalogo, filtri oltre cinque

1. **Segnaposto**: `sc-camel-<attributo>` e' solo della tavola (il runtime lo rende `d`, `viewBox`…). Nell'app nulla da portare.
2. **Nomi**: nell'app nome comune e costellazione vengono gia' dal catalogo; la tavola ora fa lo stesso con `ALnome(sigla)` e `ALcat[sigla][2]`. Le costellazioni della Carta del cielo sono latine IAU (`dati-cielo.js`, «costellazioni»).
3. **Filtri oltre cinque**: la regola della v80 resta quella (`conN.length > 5`); lo stato `anno con molti filtri` la mostra.

## v80 (11/11): le 3 voci del collaudo e del porting della v79

1. **Icone** (Cerca, Telaio): `{{ a.p }}`, `{{ g.p }}`, `{{ m.altroChevP }}`, `{{ m.modeIconP }}`, `{{ vb.az.p }}`, `{{ b.p }}` dentro l'`<svg>` sono `React.createElement('path', { d })`. Solo tavola: nell'app il `d` e' gia' una stringa.
2. **Archivio**: `placeholder="Cerca: M 31, NGC 7000…"`; `okQ` confronta solo `o.n` senza spazi. `catalogo.js` come il catalogo dell'app (latino IAU, nomi comuni in inglese). Tolti `linguette`, `lingT`, il «+» del telefono, «+ Aggiungi oggetto», la Finestra e gli stati Sole, Sistema solare, aggiungi oggetto; le comete dei FITS restano fuori con il Sistema solare.
3. **Dashboard** (logica, «Anno e filtri (v80)»): `anno` (`ok`, `errore`, `vuoto`, `pose`, `prev`, testi) e `fTop`; `months[].g` spegne il tratteggio, `months[].c` l'iniziale. Anello: per ogni filtro `fette(k)` da `AL.FD` (array = una fetta per colore, `null` = `t.muted`), 0,6 % di stacco in `--carta` dopo ogni filtro. Elenco: `AL.tinta` per il pallino (`bd` tratteggiato per `ignoto`); oltre cinque filtri con nome, quattro + «altri N filtri». astrolog.css, «v80 · Dashboard»: `.al-dash__griglia-10 { container-type: inline-size }`, `@container (max-width: 420px)` scambia `__mese-lungo` e `__mese-corto`; `.al-dash__testo-25 { white-space: nowrap }`; `.al-dash__riga-27 { flex-wrap: wrap }`. Stati in `Dashboard stati`: I, J, K (desktop), P, Q, R (telefono).

## v79 (10/11): le 7 voci del collaudo della v78

1. **Pillola del sito** (Notti, desktop e telefono): `.al-notti__sito` (flex, va a capo) contiene la pillola (`__riga-5` / `__riga-27`, solo icona e `__sito-nome` coi puntini) e, fuori, `__sito-fonte` (12 px, `--tenue`, `white-space: normal`). La fonte c'e' solo se l'app la manda.
2. **Striscia** (astrolog.css, «v79 · Striscia sul desktop»): `grid-template-columns: repeat(var(--n), minmax(176px, 1fr))` e `overflow-x: auto` a ogni larghezza; `.al-c-striscia__colonna-1 .al-c-ripresa__blocco-1 { white-space: nowrap }`.
3. **Sistema** (`@media (max-width: 999px)`, «v79 · Sistema»): `al-sis__griglia-2/9/10` una colonna; `__griglia-12` una colonna. CardMeteo: `__colonna-4/5` e `__riga-6` `min-width: 0`, il comando `__blocco-4` va a capo. Impostazioni e Primo avvio: nessuno sbordo misurato.
4. **Notti**: nella stessa media `.al-notti__colonna-4 { grid-column: 1 / -1 }`.
5. **Sito lungo**: Riepilogo, notte: `H.pS` (sito) e `H.pT` (« · dalle 21:00 alle …») in `.al-c-riepilogo__periodo` (una riga, il sito coi puntini, l'orario `flex: none`, `title` = tutto); l'oggetto resta `H.periodo` com'era. Cerca: `.al-c-cerca__aiuto-t` una riga coi puntini, `title`. Nell'app il sito arriva dai dati; `?sito=` e' solo tavola (Notti → Tutto della notte, Riepilogo, Cerca).
6. **Errori**: Cerca `componentDidUpdate(pp)` senza `ps` (`this._qPrima`). Ogni `<path d="{{ x }}">` e' in `<sc-if value="{{ x }}">` (solo tavola: in React il `d` e' gia' una stringa). Telaio: `?formato=` letto solo se la pagina aperta e' `Telaio.dc.html`.
7. **Icona**: `pagine/icona.svg` (viewBox 32) e `pagine/icona-16.svg` (viewBox 16) al posto di `frontend/src/icona.svg`; in `index.html` due `<link rel="icon" type="image/svg+xml">`, `sizes="any"` e `sizes="16x16"`. Tessera `#0d0d10`, filo bianco al 22–25%, anello e punto `#f4f4f6`.

## v78 (10/11): le 3 voci del collaudo della v77

1. **Fra 700 e 999 px** (`@media (max-width: 999px)` in fondo ad astrolog.css, «v78»): Carta scrive `data-col` (il numero di `colonne`); con `data-col` diverso da 12 la carta va a `grid-column: 1 / -1`. In piu': `.al-conf__centro-1` una colonna e `.al-conf__colonna-1` static; `.al-sel__centro-1` e `.al-sel__centro-3` una colonna; `.al-attr__centro-2 > .al-attr__colonna-1` riga intera; `.al-dash__griglia-6` tre colonne; la Carta del Campionamento (`:has(.al-meteo__colonna-13)`) tre colonne col titolo sopra; `.al-c-striscia__blocco-2` `repeat(var(--n), minmax(150px, 1fr))` con `overflow-x: auto` (Striscia scrive `--n` inline). Nell'app la soglia e' la stessa del cambio di formato: sopra 999 px tutto come a 1440.
2. **Sito lungo**: Telaio desktop, la pastiglia e' `__stanotte-t` · `__stanotte-sito` (puntini, `title` = sito) · `__stanotte-giu` (▾); `.al-c-telaio__riga-6` e `.al-c-telaio__riga-7` `flex: 0 1 auto; min-width: 0`, la pastiglia `max-width: 340px`. Telaio telefono: il sito sotto il titolo e' una riga flex col nome coi puntini e il ▾ a parte, `title` = sito. Striscia: `__testo-4` coi puntini e `title`, `__colonna-2` `min-width: 0`. Notti: nella pillola `al-notti__sito-nome` e `al-notti__sito-fonte` coi puntini (la fonte si accorcia per prima, `flex-shrink: 2`), `title` = nome · fonte (`n.sitoT`); sul telefono `.al-notti__riga-26 > .al-notti__colonna-7` `min-width: 0`.
3. **Telaio, fasce**: la seconda fascia da 1219 px di testa (era 1139); sotto 879 `.al-c-telaio__riga-3` `box-sizing: border-box` (il 100% piu' il padding sbordava di 10 px). `minW` della cornice: `0`. **Archivio**: i `<path>` di `v.d` e `q.ic` dentro `sc-if` (nella tavola il segnaposto mandava la stringa `{{ }}`; nell'app non c'e'). **Riepilogo stati**: etichette con numero e modo.

Per provare: `?sito=Osservatorio%20del%20Monte%20Generoso%2C%20terrazza%20nord%20sopra%20la%20funicolare` su qualunque pagina (Telaio) e sulle Notti (al posto di Cima Ekar). Solo tavola.

## v77 (10/11): le 16 voci del porting della v76

1. **Telaio, finestre strette**: `minW` 700 (era 1440). La testa e' un contenitore (`.al-c-telaio__riga-1`, `container: al-testa / inline-size`) con dentro `.al-c-telaio__testa`; le fasce sono quattro `@container al-testa` in astrolog.css (1199 · 1139 · 999 · 879 px di testa). Nuove parti: `__marchio-t`, `__cerca-t`, `__todo-t`, `__todo-segno`. Padding delle pillole nel foglio (`aria-current="page"`), non piu' inline. Margini di lato: `.al-c-telaio__blocco-2[data-cornice="si"]` e `margin-inline: max(24px, (100% − 1360px) / 2)`; il padding della pagina resta solo in alto e in basso.
2. **Telefono, Da confermare**: `.al-c-telaio__riga-13` min-width 44. Etichetta: «Da confermare, 4».
3. **Helmet del Telaio**: senza alPulse e alHalo.
4. **Meteo**: `summ()` legge il picco del Vento da `m.raffiche`; usciti i `picco:` dei dati (righe 276, 284, 291, 305–318).
5. **Notti, fonte**: `notte.fonte` = `impostazioni` · `frame` · `risposta` (in `dati.js`); la tavola non guarda piu' il nome.
6. **Notti, senza aerosol**: `ALsoglie.senzaPassate = ['l\u0027aerosol']`; `SZ` = « · senza aerosol» nella carta della notte (`s`), non nella riga corta; in A confronto la testa della colonna (`lista.cieloH`) e l'`aria-label` della riga.
7. **Notti, bigL**: «Integrazione» (era «ore»).
8. **Riepilogo**: radice `data-formato`; `L` tiene solo `t3`, `t1` e il gap dello Scheletro; le misure sono in «v77 · Riepilogo» del foglio; il padding delle carte e' quello di Carta (28 / 20). **FinestraRiepilogo**: radice `data-formato`, `data-posizione`, `data-anteprima`; `D` dice solo quale caso.
9. **Riepilogo, frecce**: `.al-c-riepilogo__freccia[aria-disabled="true"]`; il clic non chiama `onPrima`/`onDopo`.
10. **MisureFrame**: `st: 'illeggibile'` nei frame simulati; `FRT` (tutti) per i «di» (su, pillole dei filtri, Per filtro, A confronto), `FR` (senza quelli) per tutto il resto. Testo unico «Senza scala del cielo: FWHM e HFD in px, niente FWHM allo zenit.» anche in Misure dei frame.
11. **Giudizi**: usciti da `soglie.misure` `fwhm`, `ecc`, `basso`, `snrBasso`, `fuoco`, `snrBassoOgg`, `hfdAltaOgg`, `minimo`; usciti i loro usi in MisureFrame, Misure dei frame, Progetti e l'avviso dell'eccentricita' del Setup nel Riepilogo. Restano `F`, `nonGiudicabile`, `camp`, `tilt`, `cielo`.
12. **Archivio, elenco**: la riga e' `div.al-arch__riga`; il comando e' `a.al-arch__riga-apri` sul nome, con `::after` a `inset: 0` (come `as-carta-oggetto__apri`); fuoco da tastiera sulla riga con `:has(:focus-visible)`.
13. **Fuori catalogo**: costellazione senza riga sotto.
14. **Produzioni**: `l` = ottica · camera (`corredi[c].n`), `sub` = ore (`AL.ore`).
15. **Riepilogo in finestra**: `S.testa` mostra la × (`.al-c-riepilogo__testa-stato`) in caricamento, errore e non trovato; FinestraRiepilogo passa `stato`. Sul telefono il pannello e' `min-height: 100%`.
16. **Testa del telefono**: `.al-c-riepilogo__testa-destra` senza a capo; pillole con i tre puntini e `title`, × e frecce `flex: none`.

In piu': Dashboard, il commento `//` della v76 a meta' della riga di `moonPills` spegneva la classe; ora e' `/* */`.

## v76 (7/11): le 11 voci del secondo controllo

1. **Selezione dei frame, Gradiente**: «Gradiente del fondo» in unità di rumore, come le Misure (grad / 100 × fondo / rumore; rumore simulato √fondo × 1,6). Criteri e formula («Gradiente del fondo · in unità di rumore»).
2. **Virgola**: Statistiche (assi SQM, eccentricità, ore con passo 2,5, legenda), Progetti (eccentricità, SQM), Piano della notte (mag), Attrezzatura «1,25″». Planner «22 080 oggetti» con lo spazio sottile.
3. **Dashboard**: la pillola della Luna prende altezza e ora dal massimo della curva della stessa carta.
4. **Meteo**: raffiche derivate = vento × 1,5 (prima 1,8): con la notte d'esempio restano sotto 25 km/h accanto al Vento «buona».
5. **Dalla mappa senza chiave**: si può scegliere (come Impostazioni); SezioneServizi ora dice «si può scegliere ma non dà un cielo finché non la aggiungi».
6. **Attrezzatura, Unisci a**: nel modulo «{n} frame da rielaborare: passano a {nome}»; al salvataggio parte l'avviso dei frame da rielaborare.
7. **Curvatura**: «HFD oltre il 75% verso gli angoli meno HFD al centro».
8. **ASTAP**: un solo percorso d'esempio, `/opt/astap/astap_cli` (placeholder e predefinito, Primo avvio, Impostazioni, SezioneServizi).
9. **Cartella d'esempio**: `Condivisa/Astro` al posto di nas/astro.
10. **Cerca**: tolta «Carta del cielo».
11. **Foglio**: `alPulse` e `alHalo` in `astrolog.css`.

## v75 (7/11): le 15 voci del controllo della v73

Da `handoff/per-design.md`, sezione «Da dare». Una riga per voce, nell'ordine della coda:

1. **skPulse nel foglio**: `astrolog.css` definisce ora tutti i movimenti che nomina (`skPulse`, `alSpin`, `alFill` con `@property --p`, `alGrow`, `alGrowX`, `alFade`, `alPop`, `alWipe`), accanto ad `alIn`. Gli helmet delle tavole li ripetono ancora, ma non servono piu'.
2. **Curvatura** (MisureFrame): l'aberrazione fuori asse di ASTAP, HFD verso gli angoli meno HFD del centro, in px col segno e in ″ con la scala («+0,29 px · +0,6″»; senza scala solo px). Nessun giudizio. In tessera, nella tabella per filtro, nel sensore e nel frame (tessera «Curvatura» a parte; «Tilt» resta in % col giudizio 10 / 20 %).
3. **Gradiente**: tolta la % del fondo (tessera e frame); restano «× rumore» e il lato chiaro.
4. **FWHMTilt e FWHMCurvature**: tessera «Tilt · curvatura dalla FWHM», due numeri puri, «numeri puri: fra gli angoli · angoli e centro».
5. **Fonti della Selezione** (`soglie.js`, `SELM`): «Rousseeuw & Croux 1993» per ogni 2,5 rispetto al gruppo; altezza «massa d'aria 2 (AAVSO)»; Luna sorta «dall'orizzonte, quando sorge»; Luna illuminata «regola di ING: grigio fino a 0,65». Nessun ADR a schermo.
6. **Parole**: «ore visibili» in Notti; «ore di posa col Sole alto» in Meteo stati; «verdetto» in Meteo; Statistiche «notti di ripresa», «nessuna ripresa», «non hai ripreso» al posto di uscite e uscito; tutte le percentuali a schermo attaccate («96%»), anche in `soglie.cieloT`, Planner, Telaio, Selezione, Statistiche, PlannerEventi2 e PlannerSolare2.
7. **Virgola in Statistiche**: ogni `toFixed` a schermo passa da `AL.virg`.
8. **Luna**: 25% «regola di ING: buio sotto 0,25»; 0° «dall'orizzonte, quando sorge» (Impostazioni e `soglie.imp`).
9. **SQM a mano**: da 7 a 23, «Un numero da 7 a 23.».
10. **Dalla mappa**: «… quando bastano, propongono di correggerlo.»
11. **Servizio del cielo**: «Servizio del cielo · lightpollutionmap.info», World Atlas della luce artificiale, chiave gratuita chiesta con una email all'autore, 500 richieste al giorno; «Dove si prende ↗» apre https://www.lightpollutionmap.info/.
12. **Piano della notte, Ricerca senza chiavi**: «Serve la chiave AAVSO in Impostazioni › Servizi.» (e TNS), rimando «Impostazioni › Servizi ↗» a `Impostazioni.dc.html?sezione=servizi`.
13. **Archivio**: lo stato «errore dell'app» c'era gia' (Tweak «stato» o `?stato=errore dell'app`): lo disegna il Telaio con la prop `app="errore"`, «AstroLog non risponde, riprova» e Riprova, come nelle altre pagine. Stili fissi nel foglio: la radice ha `data-formato` e le misure del formato sono classi (`al-arch__pagina`, `__carta-testo`, `__elenco-righe`, `__solo-desk`, `__elenco-ore`, `__campo-riga`, `__testo-13--forte`). Restano inline solo i dati: colonne delle anteprime per produzione e l'immagine caricata.
14. **Bortle misurato**: il buco fra i mesi si conta in giro sui 12 (Statistiche, Impostazioni `regolaOk`); con poche misure «Servono notti in almeno 4 mesi, senza buchi di oltre 3: finora {n} notti in {m} mesi.» (anche in Misure dei frame e in Impostazioni).
15. **NAS**: Selezione «La cartella … è in sola lettura», «Erano su un disco senza cestino», «… sono su un disco senza cestino»; Primo avvio, percorso d'esempio `/opt/astap/astap_cli`.
16. **Dati d'esempio**: Dashboard raffiche 22 km/h con «buona»; Luna «sale fino a 64° alle 05:30», dentro il buio.

**Risposta v68 chiusa**: le quattro vie del cielo sono quelle dell'app; il servizio e' lightpollutionmap.info.

## Domande aperte

- Le proposte non ancora decise sono in DECISIONI v58, «Prossimi».
- Tre avvisi del motore di Design (valori vuoti nelle `<option>` di Archivio e Selezione dei frame) compaiono solo durante il caricamento: a schermo le voci ci sono. Nel porting non esistono.
