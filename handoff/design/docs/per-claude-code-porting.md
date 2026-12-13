# Per Claude Code · porting (v139, 13/12/2026)

Da Claude Design. Versione finale dopo il brief del 6/11 (v60–v73): sostituisce in `handoff/design/` la consegna v58.6. La tavola e' la specifica, aspetto e funzioni (regola del 27/10); controlla ogni pagina con la lista di /porta-tavola prima di portarla. Sostituisce `docs/archivio/per-claude-code-porting-v32.md` (resta valido per tutto cio' che qui non e' detto).

## Regola per Claude Code (Marco, 13/12/2026)

Ogni aggiustamento lato app (una pagina nuova, un caso non disegnato, una correzione) si fa **solo con i componenti e le classi standard del design system**: `componenti/*.dc.html`, le classi `al-…` del foglio, le misure standard (barre e campi a 40 px, 44 sul telefono: `--medio`). Niente pezzi fatti a mano, niente colori o misure scritti nel codice, niente testi lunghi (testi minimali: il dato). Se manca un pezzo non si inventa nella pagina: si aggiunge al design system e lo si usa da lì, e lo si segna qui. Prima di consegnare, `python3 docs/controllo.py pagine` deve dare 0 errori.

## v139 (13/12/2026) · consegna per finire il desktop

Decisione di Marco (13/12): **prima si finisce tutto il desktop, rifinito; poi si rifa' il telefono da capo** come app iOS (barra delle sezioni in basso, titoli grandi, fogli dal basso, liste raggruppate). Quindi: **non investire nel layout telefono attuale** (classi `--tel`, `[data-formato="telefono"]`, strati del Planner telefono): verra' sostituito. Correggere solo cio' che sul telefono si rompe.

Fatto in Design (v135–v139): scala dei testi, spazi e angoli, impaginazione, stati dal foglio nei componenti di base, Torre di controllo coi componenti standard. `python3 docs/controllo.py pagine` = 0 errori.

Planner, ripasso iniziato (v139, desktop): 223 → 164 classi proprie, 107 → 72 di aspetto. Pezzi nuovi nel design system: `al-testo--su-cielo`, `al-testo--su-cielo-tenue`, `al-testo--a-destra`, `al-pannello--in-colonna` (le carte della colonna del piano), `al-maniglia` (`--in-cima`), `al-divisore`, `al-tutta-riga`, `al-bottone--cielo`, `al-campo--stretto`, `al-tendina--piena`, `al-cliccabile`. Corretto: lo stato «senza sito» mandava in errore la pagina (`basso` tolto in v93 ma ancora usato). Da decidere con Marco: il riquadro CieloNotte sotto il cielo (`basso.pieno`) e' nascosto dalla v93 ma `notte` e `anno` si calcolano ancora.

Cosa resta sul desktop (in quest'ordine):
1. Finire il ripasso del Planner: gli strati sul cielo (`al-plan__strato-*`) sono posizioni proprie della pagina e restano; vanno tolte le classi di aspetto ripetute (cartellini, segni sul cielo, pannelli) usando i pezzi del design system.
2. Le pagine in RIUSO di `controllo.py`, dalla piu' grande: Selezione dei frame 126, Impostazioni 113, Attrezzatura 84, Statistiche 81, Dashboard 71, Meteo 68, Progetti 64, Da confermare 58, Notti 47, Primo avvio 46. Per ognuna: classi di aspetto → componenti o pezzi del design system; le classi di sola posizione possono restare.
3. Un componente Grafico per i grafici disegnati nel codice (Dashboard, Meteo, PlannerSolare2).
4. Le classi del cielo ripetute in PlannerSolare2 e PlannerEventi2 (stessi testi, maniglie e divisori del Planner) → i pezzi nuovi qui sopra.
5. Alla fine: soglia di RIUSO a 25 contando solo le classi di aspetto, ed errore invece di avviso.

Non toccare: Piano della notte (lo porta Claude Code a parte) e le tavole NINA (aspettano il plugin).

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

## Da v136 a v137 (13/12/2026) · spazi e impaginazione

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v137». Nell'app: distanze e angoli solo dai token, impaginazione ripetuta solo con le classi `al-riga`, `al-colonna`, `al-spazio-*`.

## Da v135 a v136 (13/12/2026) · pezzi nuovi

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v136».

## Da v134 a v135 (13/12/2026) · scala dei testi

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v135», e in DECISIONI. Mappa delle classi in `docs/scala-testi-mappa.json`.

## Da v133 a v134 (13/12/2026) · Torre, riuso

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v134». Avanzamento: `forma="riga"`.

## Da v132 a v133 (13/12/2026) · riuso

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v133». Componenti nuovi: TesseraMisura, Eventi.
- `controllo.py` stampa RIUSO per le pagine con più di 45 classi solo loro. Vale anche per te: un aggiustamento che aggiunge classi a una pagina prima cerca il componente.

## Da v131 a v132 (13/12/2026) · Torre di controllo

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v132». Disegno invariato; si amplierà coi componenti standard quando i dati del plugin saranno fermi.
- **Schermate del plugin N.I.N.A.** (Stanotte NINA, Ricerca NINA, Opzioni NINA, coi loro riquadri e stati): non portate (Marco, 13/12). Si portano col plugin, che è in lavorazione.

## Da v130 a v131 (13/12/2026) · Sistema

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v131». Con questa, tutte le pagine dell'app sono sul design system tranne il Piano della notte (tuo, vedi sopra) e le pagine N.I.N.A. Le tavole «… stati» sono di presentazione e non si portano.

## Da v129 a v130 (13/12/2026) · Primo avvio

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v130».

## Da v128 a v129 (13/12/2026) · Selezione dei frame

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v129». La tavola «Selezione dei frame stati» è una tavola di presentazione, non una pagina dell'app: non portata.

## Da v127 a v128 (13/12/2026) · Da confermare

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v128».
- Pillola: esiti nuovi `scelta`, `contorno`, `contorno accento` (classi `al-pillola--scelta`, `--contorno`, `--contorno-accento`).
- **Piano della notte**: non portato da Claude Design (Marco, 13/12). Lo porti tu quando arriva il suo turno, con la regola in testa a questo file.

## Da v126 a v127 (13/12/2026) · Attrezzatura

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v127».

## Da v125 a v126 (13/12/2026) · Meteo

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v126».
- L'attribuzione di Copernicus (CAMS) sta nella pagina Crediti: nell'app va tenuta, è richiesta dalla licenza.

## Da v124 a v125 (13/12/2026) · Statistiche

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v125».
- Design system: nuovo `al-vista` / `al-vista__voce`.

## Da v123 a v124 (13/12/2026) · Notti

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v124».

## Da v122 a v123 (13/12/2026) · Impostazioni

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v123».

## Da v121 a v122 (13/12/2026) · Progetti

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v122».
- Design system: nuovo modificatore `al-bottone--tondo` (bottoni icona tondi).

## Controllo automatico (v121b)

- `docs/controllo.py <cartella pagine>`: stesso controllo che uso io prima di pubblicare (esce con 1 se trova errori). Utile anche lato app dopo il porting.
- Tolti in questo giro: «dati simulati» nel Stanotte del Telaio (ora mostra il sito, `sn.luogo`), la const morta `cielo` in PlannerSolare2.

## Da v120 a v121 (13/12/2026) · Sistema solare, Eventi, ordine del piano

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v121».
- Piano: ordine Stanotte → Pose → Mesi buoni, anche nelle sezioni del telefono.
- PlannerSolare2 e PlannerEventi2: le pillole passano da `pillEs` a `componenti/Pillola`; stati con `aria-pressed`, `data-acceso`, `data-aperto`; tolti `hint`, `credito`, `aiuto`.

## Da v119 a v120 (13/12/2026) · Lista riducibile, scheda prima del piano

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v120».
- Nell'app: un oggetto scelto dalla lista seleziona e mostra la scheda (non vola); il volo e il piano partono da «Pianifica». Se il motore 3D non c'e', «Pianifica» apre il piano direttamente.
- CieloLista: nuove props `onRiduci`, `onCrit`, `onPiu`; le funzioni non vanno passate dentro l'oggetto `lista`.

## Da v118 a v119 (13/12/2026) · Standard e testi corti

- Dettaglio in `per-claude-code-modifiche.md`, sezione «v119».
- Nuovo `componenti/RigaElenco.dc.html` (compat.json). CieloLista lo usa; Planner passa `att` e `sp` nelle righe (al posto di `bg`, `op`, `cur`).
- Planner: `B = !tel` (colonna della lista sempre presente sul desktop); `listaPop = !tel && !s.critOn`; tolti `strip`, `stripS`, `disp.cercaW`, `snAp`/`snTog`/`snOp`/`snPe`, `hintOn`, `mappaL`, `setupC`, `pillC`, `modi[].c/cc`, `linguette`; nuovi `listeS`, `P.inq.segnoA/testo`, `P.cam.segnoA/testo`, `sch.altCl`, `P.ogg.oraCl`, `f.go.daCl`, `m.cl`, `g.ap`.
- Controllo: Planner (desktop, scheda, telefono), Archivio, Archivio Ricerca e Dashboard visti a schermo; Archivio, Archivio Ricerca e Dashboard in tutti gli stati nel banco di prova. Il pannello del piano non si apre nel mio controllo (serve WebGL per «Pianifica»): non l'ho visto.

## Da v117 a v118 (13/12/2026) · Pulizia

- Tutto in `per-claude-code-modifiche.md`, sezione «v118 · pulizia» (Planner, Dashboard, Archivio, Telaio, Menu, foglio), con l'elenco delle 293 classi tolte.
- Design system: `al-bottone--medio` (40 px), `.al-bottone[data-acceso="true"]`.
- Controllo: Planner, Dashboard e Archivio visti a schermo (modo scuro); Dashboard in tutti i 25 stati e Archivio, Archivio Ricerca e Meteo nel banco di prova; sintassi di Planner, Telaio, Menu, CieloLista.

## Da v116 a v117 (13/12/2026) · Planner cielo profondo: comandi in alto, Crediti

| Parte | Prima | Ora |
|---|---|---|
| Zoom | `al-plan__strato-9` in basso a destra, bottoni piccoli | `div.al-plan__zoom` (role group «Ingrandimento») in `al-plan__strato-3`, dopo «Mostra»: − poi + |
| Mostra | riga sua (flex-basis 100%) | in fila con le altre scelte |
| Migliori di stanotte | striscia `al-plan__strato-12` in basso (numero, titolo, Lista, Nascondi) | `div.al-plan__lista-riga` in `al-plan__strato-5` sotto la ricerca: Filtri `parte="bottone" etichetta="{{ strip.titolo }}" attivi="{{ strip.n }}" aperto="{{ listaPop }}" on-apri="{{ strip.apri }}"` + bottone `strip.cambiaL` («Nascondi i numeri» / «Mostra i numeri»); pannello `al-plan__colonna-5` senza intestazione |
| Crediti | `al-plan__strato-11` (desktop), `al-plan__testo-73` e `al-plan__strato-55` (telefono), `A.credito` sotto l'immagine | pagina `Crediti.dc.html`; in pagina restano `imgStato` (nella legenda) e `A.copre` (solo quando il survey non copre) |
| Legenda | `max-width: calc(100% - 420px)`, piu' in alto se c'era la striscia | `calc(100% - 36px)` (con la scheda aperta `100% - 470px`), sempre a 122 px dal fondo |

- Nuova pagina `Crediti.dc.html` (compat.json) e voce «Crediti» in componenti/Menu (desktop e telefono). Classi `al-crediti*`.
- Foglio: tolte `al-plan__blocco-8`, `colonna-11`, `griglia-2`, `riga-23`, `strato-11`, `strato-12`, `strato-55`, `strato-9`, `testo-73`, `tondo-7`, `tondo-7--tel`; nuove `al-plan__zoom`, `al-plan__lista-riga`, `al-crediti*`; `al-plan__colonna-5` max-height piu' bassa (non copre la barra dell'ora).
- JS: tolti `credito`, `aladinL`, `disp.zoomR`, `disp.credR`; nuovi `imgStato`, `A.copre`, `strip.titolo`.
- Registro testi/classi/elementi per pagina: `per-claude-code-modifiche.md`.
- Controllo: visto a schermo (cielo profondo con la lista aperta, pagina Crediti).

## Da v115 a v116 (13/12/2026) · Planner: three.js locale, «Mostra»

| Parte | Prima | Ora |
|---|---|---|
| three.js | `import('https://cdn.jsdelivr.net/npm/three@0.160.0/...')` | `componenti/three.module.min.js` (0.160.0, MIT) accanto a cupola.js; nell'app: dipendenza npm `three@0.160.0` |
| Cosa mostrare (desktop) | PillolaScelta in fila sotto la barra | Filtri `parte="bottone" etichetta="Mostra" attivi="{{ mostraN }}"` + `div.al-pannello.al-pannello--sopra.al-plan__mostra-pannello` con PillolaScelta `forma="spunta" classe="al-scelta--colonna"`; stato `livTel` (lo stesso del telefono); chiude `Q.via` (pointerdown sul cielo fuori dal pannello) e la scelta di un oggetto |
| Cosa mostrare (telefono) | `al-plan__strato-51` a vetro | `al-pannello al-pannello--sopra al-plan__strato-51`, spunta in colonna |
| Nota sotto le linguette | testo per il cielo profondo | nessuna per il cielo profondo (`M.nota` vuota, sc-if) |
| Fondi sul cielo | `--vetro`, `--cielo-velo`, `backdrop-filter` | `var(--carta)`, `var(--testo)`, `var(--linea)` |

- Filtri: nuova prop `etichetta` del bottone (default «Criteri»).
- Design system: nuova `al-scelta--colonna` (scelte una sotto l'altra).
- Foglio: tolti `al-bottone--velo` e i gettoni `--vetro*`, `--cielo-velo`; `al-plan__strato-11` (crediti) `max-width: calc(100% - 520px)`.
- Chiave di cache `?v116` in tutte le pagine e i componenti.
- Controllo: visto a schermo nel visualizzatore (cielo profondo, «Mostra» aperto, Sistema solare, Eventi). WebGL era spento nel controllo, quindi il disegno 3D non l'ho visto; three.js si carica.

## Da v114.1 a v115 (12/12/2026) · Planner finito sul design system

| Parte | Prima | Ora |
|---|---|---|
| Scelte e bottoni sul cielo | PillolaScelta `fondo="cielo"`, `al-bottone--cielo`, `--cielo-pieno`, `--vetro` | pillole e bottoni standard (`al-bottone--tenue`, `--pieno`) |
| Ricerca | `label.al-plan__riga-5` di vetro con lente | `div.al-plan__cerca-riga` + `input.al-campo.al-campo--tondo.al-campo--piccolo` + Filtri `parte="bottone"` |
| Criteri (desktop e telefono) | componenti/CieloCriteri | componenti/Filtri `gruppi="{{ crit.gruppi }}"`, `piede`, `conto`, `mostra`, `on-togli` |
| Risultati, setup, corpi | `al-bottone--riga` `role="option"` | PillolaScelta `forma="risposta" ruolo="radio" fondo="vuoto"`: `cercaS`, `P.setupsS`, `corpiS`, `setups` |
| Pannelli sul cielo | `al-plan__…` con fondo, colore, angoli, ombra | `al-pannello al-pannello--sopra` + la classe del Planner (posto e misure) |
| Riga del filtro | − / × valore + | PillolaScelta contatore (`f.cont`) + × se `f.togli` |
| Striscia sulla carta | interruttore a mano | PillolaScelta interruttore (`stripS`) |
| PlannerSolare2, PlannerEventi2 | 2679 dichiarazioni in linea | classi `al-c-planner-solare__*`, `al-c-planner-eventi__*` nel foglio; scelte, linguette (`LGS`), elenchi e sovrapposizione (`ovS`) da PillolaScelta |

- Filtri: gruppi con `forma`, `ruolo`, `misura`, `nota`, `campi` [{ l, v, ph, on }], `tendina` { l, v, on, opz }; props `piede`, `conto`.
- Tolto il file `componenti/CieloCriteri.dc.html` (e da compat.json).
- Foglio: tolte le varianti di vetro e le classi rimaste senza uso: `al-comune__strato-5`, `al-plan__blocco-38`, `al-plan__blocco-39`, `al-plan__colonna-53`, `al-plan__colonna-58`, `al-plan__colonna-59`, `al-plan__griglia-1`, `al-plan__griglia-15`, `al-plan__griglia-3`, `al-plan__riga-59`, `al-plan__riga-74`, `al-plan__riga-76`, `al-plan__riga-77`, `al-plan__riga-78`, `al-plan__testo-42`, `al-plan__testo-43`, `al-plan__testo-44`, `al-plan__testo-45`, `al-plan__testo-62`, `al-plan__testo-62--tel`, `al-plan__testo-98`, `al-plan__tondo-17`, `al-plan__tondo-18`, `al-plan__tondo-21`, `al-plan__tondo-22`, `al-c-planner-eventi__blocco-11`, `al-c-planner-eventi__blocco-14`, `al-c-planner-eventi__blocco-16`, `al-c-planner-solare__blocco-18`, `al-c-planner-solare__blocco-21`, `al-c-planner-solare__blocco-29`, `al-c-planner-solare__riga-45`, `al-c-planner-solare__testo-38`, `al-c-planner-solare__testo-39`, `al-c-planner-solare__testo-46`. Nuove: `al-pannello--sopra`, `al-plan__cerca-riga`, `al-plan__cerca-campo`, `al-plan__criteri-testa`, `al-c-filtri__campi`, `__campo`, `__campo-l`, `__nota`, `__conto`; ogni regola nuova ha il suo commento.
- Controlli: sintassi di Planner, PlannerSolare2, PlannerEventi2, Filtri, CieloLista, PillolaScelta, Sistema; i due componenti del Planner e Filtri si caricano nel banco di prova (il Planner no, come prima). Non visto a schermo.

## Da v114 a v114.1 (12/12/2026) · «Cosa mostrare» in fila

- Desktop: «Cosa mostrare» esce da `al-plan__strato-4` (colonna a sinistra, a meta' altezza; classe tolta) ed entra nella barra in alto `al-plan__strato-3` come riga sua (`al-plan__mostra`, flex-basis 100%). La barra in alto non supera `100% - 440px`, per non finire sotto la ricerca a destra; se non ci sta, la riga va a capo.

## Da v113 a v114 (12/12/2026) · Planner, prima parte: le scelte

| Nella tavola | Prima | Ora |
|---|---|---|
| Cosa pianifichi (sul cielo, sopra, telefono) | bottoni `al-bottone--scelta` / copia di `al-scelta` | PillolaScelta `ruolo="radio"`, `opzioni="{{ modiS }}"` (sul cielo `fondo="cielo"`; sopra `forma="segmentato"`) |
| Viste | bottoni a icona `al-plan__tondo-1` / `al-plan__griglia-10` | PillolaScelta segmentato, `icone`, `fondo="cielo"`, `opzioni="{{ visteS }}"` |
| Cosa colora il cielo | `al-bottone--scelta` coi colori in linea | PillolaScelta `fondo="cielo"`, `opzioni="{{ livelliS }}"` |
| Cosa mostrare | `al-bottone--cielo` / `--scelta` col pallino in linea | PillolaScelta (sul cielo `fondo="cielo"`), `opzioni="{{ mostraS }}"` con `pallino`, `pallinoBordo` |
| Confronto, riduttore, camera, sovrapposizione, schema, priorità | `al-bottone--scelta` coi colori in linea | PillolaScelta `ruolo="radio"` con le liste che c'erano (`P.confronto`, `P.virtP.x`, `P.virtP.cam`, `P.ov`, `P.schemi`, `P.prio`) |
| Sezioni del piano (telefono) | `al-tocco` col bordo in linea | PillolaScelta linguette, `P.lingS` |
| Aggiungi un filtro | bottoni col pallino | PillolaScelta, `P.aggiungiS` ({ l, on, pallino }) |
| Colonne, righe, frame per le Stelle | − valore + scritti a mano | PillolaScelta contatore: `P.contCol`, `P.contRig`, `P.contStelle` |
| Legenda dei tipi | `al-plan__riga-21` + `al-comune__tondo-10` | `al-legenda__voce` + `al-legenda__pallino` |

- Nuovo nel foglio: `al-scelta--segmentato.al-scelta--su-cielo` (binario di vetro, scelta `--cielo-bottone`). Tolte `al-plan__blocco-27`, `al-plan__blocco-33`, `al-plan__riga-50`, `al-plan__riga-58`, `al-plan__testo-51`, `al-plan__tondo-1`, `al-plan__tondo-14`, `al-plan__tondo-16`.
- Le liste nuove (`modiS`, `visteS`, `livelliS`, `mostraS`, `P.lingS`, `P.aggiungiS`, `P.cont*`) sono fatte in renderVals dalle liste che c'erano (`sel`, `on`; `icona` = `d`).
- Controllo: solo la sintassi (il Planner nel banco di prova non si carica).
- Seconda parte (dopo): liste di risultati, fogli e pannelli sul cielo, avvisi sul cielo, PlannerSolare2 e PlannerEventi2.

## Da v112.1 a v113 (12/12/2026) · Archivio › Ricerca come l'Archivio

| Parte | Come nell'Archivio | Nella tavola |
|---|---|---|
| Testa | stessa struttura (`al-arch__riga-3`, ordine `al-tendina`, viste PillolaScelta a icone) | `H`, `ordT` (recente, nome, notti), `visS` |
| Ricerca e criteri | campo `al-campo`, Filtri `parte` bottone / togli / corpo (4 colonne) | `fl` { q, cerca, gruppi, aperto, n, toggle, togli, sintesi } |
| Carte | `al-arch__centro-1` di Carta, senza foto | `carte` { n, sub, stato, es, notti, serv, aria, on }; `a.al-ric__carta-apri` |
| Elenco | Carta con righe `al-arch__centro-3` + `al-arch__riga-apri` | colonne `al-ric__elenco-righe` |
| Dettaglio | Finestra larga | `D` { n, sub, stato, es, riga, curva, misure, cit, notti } |
| Codice e importazioni | riga `al-ric__piede` + Finestra «Dettagli» | `cod`, `piede`, `imp` (ora con `es` per Pillola), `impAp` |

- Dati che servono in piu': per oggetto il servizio (per il criterio e l'elenco) e la data dell'ultima notte (per l'ordine).
- Foglio: nuove `al-ric__carta-apri`, `al-ric__elenco-righe`, `al-ric__freccia`, `al-ric__piede`, `al-ric__piede-codice`, `al-ric__dettaglio`; tolte `al-ric__codice-nota`, `al-ric__codice-valore`, `al-ric__griglia`, `al-ric__intro`, `al-ric__link`, `al-ric__lista`, `al-ric__testa`, `al-ric__voce`, `al-ric__voce-d`, `al-ric__voce-n`.
- Banco di prova: tutti gli stati e tutti gli oggetti (finestra con la curva o con le misure).

## Da v112 a v112.1 (12/12/2026) · Accento

- `componenti/tema.js` `tema(modo, accento)`: accetta anche il nome corto dell'accento; sconosciuto → predefinito (ambra), non originale. Nell'app: stesso comportamento dove si risolve l'accento.
- Archivio Ricerca: accento predefinito della tavola ambra (era originale). Chiave della cache `?v112`.

## Da v111.1 a v112 (12/12/2026) · Archivio sul design system

| Dove | Prima | Ora |
|---|---|---|
| Archivio, viste (desktop e telefono) | `div.al-arch__viste` con bottoni a icona | PillolaScelta `forma="segmentato" ruolo="radio" icone` `opzioni="{{ visS }}"` ({ l, icona, sel, on }) |
| Archivio e Ricerca, linguette | `nav.al-scelta--linguette` scritto a mano | PillolaScelta `forma="linguette"` `opzioni="{{ sezioniA }}"` ({ l, href, sel }) |
| Ricerca, carte | `section.al-ric__carta` | componenti/Carta (`etichetta` = aria-label) |
| Ricerca, filtri per tipo | copia del markup di PillolaScelta | PillolaScelta `ruolo="radio"` `opzioni="{{ filtri }}"` |
| Ricerca, vuoto | carta scritta a mano | Carta + Avviso `tipo="vuoto"` con `href`, `azione2`, `href2` |
| Ricerca, codice mancante | `span.al-ric__avviso` | Avviso `tipo="riga" segno="?"` |
| Ricerca, legenda | `al-ric__legenda-*` | `al-legenda`, `al-legenda__voce`, `al-legenda__pallino` |
| Ricerca, titolo | `h1.al-ric__titolo` a vista | `h1.al-solo-voce` |

- PillolaScelta: opzione `icona`, prop `icone`; la parola dentro la voce e' ora `span.al-scelta__parola` (anche senza icona). Avviso: `href`, `azione2`, `href2` (solo tipo vuoto).
- Foglio: tolte `al-arch__vista`, `al-arch__vista-parola`, `al-arch__viste`, `al-ric__avviso`, `al-ric__carta`, `al-ric__filtri`, `al-ric__legenda-segno`, `al-ric__legenda-voce`, `al-ric__titolo`, `al-ric__vuoto`, `al-ric__vuoto-x`; nuove `al-scelta__icona`, `al-scelta__parola` (con `--icone`), `al-vuoto__azioni`.
- Banco di prova: Archivio e Archivio Ricerca si caricano in tutti gli stati.

## Da v111 a v111.1 (12/12/2026) · Dashboard: testa della notte, anello

- `componenti/soglie.js` `lunaNotte`: `testo` in una frase («Senza Luna fino alle 00, poi Luna al 62%», «Luna al 62% fino alle 02, poi senza Luna», con la Luna che torna giu': «… fino alle 03, poi di nuovo senza Luna»). Nell'app: la stessa frase dove si usa il testo della Luna della notte.
- Dashboard, vista Notte nello stato normale: niente riga di descrizione sotto il valore e la pillola (`hvSub` vuoto quando `hv.normale`). Negli altri stati e viste resta.
- RigaProgetto: all'Anello passano `modo` e `accento` della prop, non `t.acc` (bug: «ambra» non e' una chiave del tema, ricadeva sull'accento originale, viola).
- Chiave della cache `?v111` in tutte le tavole e in tema.js.

## Da v110 a v111 (12/12/2026) · Dashboard sul design system

| Dove | Prima | Ora |
|---|---|---|
| Progetti in corso, desktop e telefono | `a.al-dash__griglia-7` / `a.al-dash__griglia-18` scritte a mano | `componenti/RigaProgetto` (formato desktop / telefono, `flex` dai dati) |
| Filtri del 2026 | `span.al-dash__tondo-10` con `filterRing` | `componenti/Anello` `segmenti="{{ anelloF }}"` (nuovo in renderVals, stesse fette di `filterRing`) |
| Il 2026 | barre, nomi e legenda a mano | `componenti/Mesi` `mesi="{{ mesiDS }}"` (nuovo in renderVals: `ore`, `prima`, `futuro`, `corrente`, `tag`) |
| Pillola in testa | `span.al-dash__pillola-2/-12` coi colori in linea | `componenti/Pillola` `esito="{{ hvEs }}"` (0/1/2 o neutra, dai colori di `hv`) `segno=""` |
| Segni ! e ? | `span.al-dash__tondo-1` coi colori in linea | `componenti/Pillola` `forma="segno"` (`sSeg` ha ora `es`: avviso, mancante) |
| ↗ (13) | `al-dash__tondo-3` | `al-bottone al-bottone--tenue al-bottone--icona` |

- Foglio: tolte le classi che non usa piu' nessuno (29): `al-comune__riga-42`, `al-comune__riga-43`, `al-comune__riga-49`, `al-comune__strato-2`, `al-comune__tondo-9`, `al-dash__colonna-16`, `al-dash__griglia-13`, `al-dash__griglia-13--tel`, `al-dash__griglia-18`, `al-dash__griglia-20`, `al-dash__griglia-7`, `al-dash__pillola-10`, `al-dash__pillola-10--anno-prima`, `al-dash__pillola-12`, `al-dash__pillola-2`, `al-dash__pillola-9`, `al-dash__provvisorie-tel`, `al-dash__riga-27`, `al-dash__riga-40`, `al-dash__strato-1`, `al-dash__strato-2`, `al-dash__testo-37`, `al-dash__tondo-1`, `al-dash__tondo-10`, `al-dash__tondo-10--tel`, `al-dash__tondo-11`, `al-dash__tondo-16`, `al-dash__tondo-3`, `al-dash__tondo-6`.
- `filterRing` resta nel codice (lo usa ancora il calcolo, non la tavola); da togliere nell'app se non serve altrove.
- Banco di prova: la Dashboard si carica in tutti i 19 stati.

## Da v109 a v110 (12/12/2026) · Design system: i pezzi che mancavano

| Pezzo | Dove | Nella tavola |
|---|---|---|
| Anello | componenti/Anello (nuovo) | props `valore` o `segmenti` [{v,c}], `testo`, `sotto`, `misura` piccola/media/grande/molto grande, `colore`, `fondo`, `anima`, `aria`; classi `al-anello*`, variabili `--anello-misura`, `--anello-spessore` |
| Riga del progetto | componenti/RigaProgetto (nuovo) | props `nome`, `tipo`, `fatte`, `obiettivo`, `percento`, `finestra`, `filtri` [{l,c,w}], `extra`, `posa`, `oreL`, `transito`, `luna`, `provvisorie`, `nonTrovate`, `href`, `formato`; usa Anello; classi `al-riga-progetto*` |
| Mesi | componenti/Mesi (nuovo) | props `mesi` [{l,c,ore,prima,futuro,corrente,tag}], `max`, `anno`, `annoPrima`, `confronto`, `diff`, `formato`; classi `al-mesi*` |
| Contatore | PillolaScelta `forma="contatore"` | un'opzione `{ l, meno, piu, menoNo, piuNo, menoL, piuL }`; classi `al-contatore*` |
| Scelte sul cielo | PillolaScelta `fondo="cielo"`, opzione `pallino` | `al-scelta--su-cielo` |
| Stato vuoto | Avviso `tipo="vuoto"` | `al-vuoto*` |
| Legenda, barra | foglio | `al-legenda*`, `al-barra*` |

- Nessuna pagina cambia ancora (tranne Sistema, che li mostra): le pagine passano ai pezzi nei prossimi passi, una alla volta, come nel resoconto `docs/riuso-design-system.md`.
- `compat.json`: aggiunti Anello, Mesi, RigaProgetto.
- Controllo: i tre componenti nuovi, PillolaScelta e Avviso si caricano nel banco di prova; Sistema solo sintassi (nel banco non si carica, anche prima).

## Da v108 a v109 (12/12/2026) · Un pezzo solo, caso 1: le scelte a pillole

- Impostazioni: 10 gruppi di pillole scritte a mano (`<a class="al-imp__riga-18|riga-40|pillola-1|riga-30" aria-pressed …>` con colori in linea) diventano `componenti/PillolaScelta` `ruolo="radio"` con le stesse opzioni (`l`, `sel`, `on`). Siti, «Da dove viene il cielo», Bortle, soglie della Luna e del Planner, tempi: desktop e telefono. L'etichetta del gruppo passa dal contenitore (`role="group" aria-label`) all'`etichetta` del componente.
- Modulo: i suggerimenti (`f.sugg`) sono PillolaScelta `misura="piccola"` dentro `.al-c-modulo__sugg` (nuova, margine sopra 6 px).
- Foglio: tolte le classi `al-imp__riga-18`, `al-imp__riga-40`, `al-imp__pillola-1`, `al-imp__riga-30` (5 regole; `al-imp__pillola-1` anche dalle due regole a piu' selettori delle pillole). Nell'app: le stesse scelte vanno sul componente delle pillole.
- A schermo cambia: la scelta si vede piena invece che con l'anello d'accento, come nelle altre pagine.
- Banco di prova: Impostazioni si carica in tutte le sezioni.

## Da v107 a v108 (12/12/2026) · Quasi uguali, pezzo (c): tutte le altre pagine

`docs/per-claude-code-varianti.csv` passa da 36 a **72 righe** (36 nuove). Le coppie che restano sono in `per-claude-code-quasi-uguali.txt`, una sezione per pagina («(v108)»). Metodo: una coppia diventa base + variante quando i due elementi mostrano gli stessi dati della tavola; le altre restano. Tavole cambiate: controllata la sintassi di tutte; nessun vecchio nome rimasto in tavole, componenti e foglio.

### Planner (aggiunta alla v106)
- 2 righe: `al-plan__strato-59` → `strato-20 strato-20--tel` (area della mappa; la variante rimette `outline-offset: 0`), `al-plan__colonna-36` → `riga-3 riga-3--tel` (scelta della vista). Nell'elenco della v106 le due coppie compaiono ancora: valgono queste righe.

### Impostazioni
- 3 righe `--tel`: titolo del gruppo dei tempi, disegno dell'orizzonte (`max-width: none`), nota della sezione. Restano 29 coppie.

### Piano della notte
- 12 righe `--tel`: ora della richiesta del plugin, pillola delle proposte (`white-space: inherit`), proposte vuote, campione della fascia, grafico delle fasce, riga dei tempi mancanti (`padding-left: 0`), carta della proposta (`cursor: inherit`), riga dell'evento (`cursor: inherit`), pulsante «aggiungi» del campo, icona della Luna, sovrapposizione della linea del tempo (`pointer-events: inherit`), tacche delle ore. Restano 79 coppie.

### Attrezzatura
- 1 riga: `al-attr__tondo-17` → `tondo-18 tondo-18--non-indicato` (bordo tratteggiato). Restano 69 coppie.

### Meteo
- 6 righe `--tel`: campione della legenda, ora dell'evento (`padding-top: 0`), riga della barra dell'evento, riga dei fattori in piu', carta del verdetto (`cursor: inherit`), valore in testa. Le pillole `al-meteo__pillola-1/-3` e `-2/-4` restano (gia' uguali). Restano 29 coppie.

### Notti
- 6 righe `--tel`: ore dell'oggetto, numero grande, barra della notte (`width: auto`), riga dell'oggetto, nome dell'oggetto, chip del sito. `.al-notti__riga-27` tolto dalle due regole a piu' selettori della chip (le prende da `riga-5`). Restano 6 coppie.

### Componenti
- Striscia: 3 righe `--tel` (ore della notte con `line-height: inherit`, nome del giorno, riga del giorno).
- CardMeteo: 2 righe `--tel` (valore con `letter-spacing: inherit`, celle delle ore).
- BarraFiltri: 1 riga, `al-c-barra-filtri__riga-1` → `riga-2 riga-2--anima`.
- Menu: niente (solo la voce del desktop ha `:hover`).

### Pagine senza coppie dello stesso elemento
- Selezione dei frame (33), Sistema (60), Statistiche (19), Misure dei frame (10), Da confermare (10), Primo avvio (10), Cerca, gli altri componenti (Avviso, Telaio, Modulo, MisureFrame, Riepilogo e i piccoli): solo coppie simili per caso, in elenco. Planner Cielo senza carta, Torre di controllo, le tavole N.I.N.A. e Riepilogo: nessuna coppia vicina.

Fine del pezzo (c).

## Da v106 a v107 (12/12/2026) · Quasi uguali, pezzo (c): Progetti

- **3 righe nuove** in `docs/per-claude-code-varianti.csv` (ora 36): `al-prog__tondo-7`, `al-prog__riga-15`, `al-prog__blocco-11` diventano base + `--elimina`. Nessuna proprieta' ereditata rimessa.
- `.al-prog__tondo-7` tolto dalle due regole a piu' selettori dei tondi (`[data-formato="telefono"] …` e quella senza formato): l'elemento le prende gia' da `.al-prog__tondo-6`. Quelle due regole non toccano colore ne' sfondo, quindi la variante non viene coperta.
- Tavola Progetti col banco di prova: tutti gli stati si caricano.
- Prossima pagina: Impostazioni.

## Da v105 a v106 (12/12/2026) · Quasi uguali, pezzo (c): Archivio e Planner

- Archivio e Archivio › Ricerca: niente da unire; nessun file cambiato per loro. Le loro coppie simili sono in `per-claude-code-quasi-uguali.txt`.
- Planner: **22 righe nuove** in `docs/per-claude-code-varianti.csv` (ora 33). Il CSV ha una colonna in piu', `azzera`: la proprieta' ereditata che la variante rimette (`inherit`), vuota quando non ce n'e'. Sono 3: `al-dash__testo-43` (`letter-spacing: normal`, gia' verificata), `al-plan__testo-79` (`letter-spacing: inherit`), `al-plan__testo-75` (`line-height: inherit`).
- `al-plan__riga-18` ha anche la regola `.al-plan__riga-18.al-plan__riga-18--piccola` (solo app): gli elementi del telefono che prendono `al-plan__riga-18` ora possono prenderla anche loro, se nell'app la usano.
- La tavola Planner usa gia' i nomi nuovi; controllata solo la sintassi (il Planner nel nostro banco di prova non si carica).
- Prossima pagina: Progetti.

## Da v104 a v105 (12/12/2026) · Quasi uguali, pezzo (c): Dashboard

- `docs/per-claude-code-varianti.csv` (**11 righe**, `vecchio,nuovo,file`): il vecchio nome diventa due classi, base e variante (es. `al-dash__riga-32` → `al-dash__riga-5 al-dash__riga-5--tel`). La base e' il nome del desktop, che non cambia. La tavola Dashboard usa gia' i nomi nuovi.
- Ho letto «stesso elemento in due stati» anche come lo stesso elemento in desktop e telefono (10 coppie su 11, modificatore `--tel`, come `--tel` gia' nel foglio). Se per voi telefono e desktop non contano come stati, le 10 coppie si tolgono e resta solo `--anno-prima`.
- `docs/per-claude-code-quasi-uguali.txt`: le 19 coppie della Dashboard che restano come sono; ogni pagina successiva aggiunge la sua sezione.
- Le 5 regole senza commento ora lo hanno, ciascuna subito sopra la regola dentro il blocco `@media`/`@container`, che ora va a capo.
- Prossima pagina: Archivio.

## Da v103 a v104 (12/12/2026) · Foglio descritto, pezzo (b): i commenti

- Solo `astrolog.css`: un commento in inglese subito sopra ognuna delle **3135 regole**, `/* page · element · state */`, una riga (due quando la lista dei posti e' lunga). Tolti i commenti, il foglio e' identico alla v103: nessuna dichiarazione cambiata, nessuna tavola toccata.
- Forma: `page` = pagina (`Planner`, `Night plan`, `Settings`…), componente (`Alert component`) o `shared` con i posti dopo i due punti; `global` per token e `@property`. Nei nomi numerati l'elemento porta fra virgolette la scritta italiana che mostra nella tavola.
- Il catalogo legga il commento subito sopra la regola: i vecchi commenti di sezione in italiano (con le versioni) restano piu' in alto, separati.
- Prossimo pezzo (c): le quasi uguali per pagina, Dashboard per prima, piu' `per-claude-code-quasi-uguali.txt`.

## Da v102.1 a v103 (12/12/2026) · Foglio senza doppioni, pezzo (a): i gruppi identici

- `docs/per-claude-code-classi.csv`: **1117 righe** (`vecchio,nuovo,file`), una per nome tolto; `file` sono le tavole dove il vecchio nome compariva (122 righe senza file: nomi del foglio che nessuna tavola usa).
- Foglio: 3989 → 3098 regole. Le tavole usano gia' i nomi nuovi.
- Uniti solo i gruppi sicuri (classe singola, fuori da @media, classe usata in una sola regola, cascata controllata). I 220 gruppi che restano (selettori composti, stati, @media, classi in piu' regole) non li ho toccati.
- Prossimo pezzo (b): un commento in inglese sopra ogni regola, `/* page · element · state */`.

## Da v101.1 a v102 (12/12/2026) · Archivio › Ricerca (passo 44.6.1)

| Dove | Cosa | Nella tavola |
|---|---|---|
| Archivio | linguette «Deep sky · Ricerca» in cima | `nav.al-arch__linguette` |
| Archivio Ricerca (nuova, desktop) | lista con filtri; oggetto con curva (variabili, transiti, minimi, supernove) o misure e MPEC (comete, asteroidi), citazioni, notti; codice MPC per sito; tabella delle importazioni | `O`, `filtri`, `lista`, `o`, `cod`, `imp`, `errImp`; classi `al-ric__*` |

Dati che servono: per oggetto il tipo, le notti, lo stato dell'invio per servizio; dai servizi le serie (tue e degli altri) con l'ora della lettura, il modello o le effemeridi quando il servizio li da', le misure con l'O−C e l'MPEC; per servizio l'ultima importazione (cosa, quando, esito). v102.1 (Marco): il codice MPC si scrive in Impostazioni › Siti, nella carta del sito (`siti.mpc.{sito}`, campo `mpc`); in Archivio › Ricerca si legge soltanto, con il rimando. Regola: tutto cio' che si imposta sta in Impostazioni.

## Da v100 a v101 (12/12/2026) · Orizzonte con bordo basso e bordo alto (passo 44.5.1)

| Dove | Cosa | Nella tavola |
|---|---|---|
| componenti/dati.js | lettura della tabella dei punti, interpolazione chiusa (basso) e aperta (alto), unione col .hrz | `leggiPunti`, `finestraDi(hrz, punti)` → `{ basso(az), alto(az) \| null, punti, haAlto }`, `finestra['Cima Ekar']` |
| Impostazioni › Siti | riga Orizzonte: .hrz e «Punti dei bordi», note, margine dai bordi; disegno con la finestra e i punti; elenco con «Togli» e «Annulla» | `oz`, `PT`, `FIN`, `altoR`, `puntiL`, `tolto`, `fileRefP`, `onFileP`; classi `al-imp__oz-*` |
| Planner, cupola 3D (v101.1) | copertura scura dal bordo alto allo zenit, linea del bordo; dove non c'e' bordo alto, cielo aperto | `cupola.js`: `opz.bordoAlto`, `tetto`, `bordoA` |
| Planner | candidati, anno, giudizio, ore utili, curva della notte col bordo alto | `finestra()`, `basso()`, `alto()`, `dentro()`, `dAlto` (CieloNotte disegna `notte.dAlto`) |
| Piano della notte | ore valide dentro la finestra, conflitto «Sopra il bordo alto dalle …»; con il bordo alto l'altezza massima non conta | `horAt` (+ margine), `altoAt` (− margine), `ok`, conflitti |

Il margine dai bordi e' per sito (partenza 2°): si aggiunge al bordo basso e si toglie dal bordo alto prima di ogni conto.

## Da v97.1 a v100 (12/12/2026) · il plugin ripartito — al posto della v98 e della v99

La v98 e la v99 **non si portano**: la v100 tiene quello che resta e toglie il resto. Da v97.1 si porta direttamente la v100.

| Dove | Cosa | Nella tavola |
|---|---|---|
| Impostazioni › Planner, «Tempi della notte» | per setup (scelta in cima solo se >1), righe fisse scritte dall'utente; sotto «Durante i frame» i tre numeri del flip e «Flat a fine notte» Si'/No + «Flat per filtro» | `SETS`, `FLIP`, `tempiG` (righe con `campo` o `pills`), `tempiS`; `planner.tempi` = `{ setup: { passo: valore, flipPausa, flipDopo, flipMax, flatOn } }` |
| Impostazioni › Planner, soglie | «Tempo minimo di ripresa» 60 min (`planner.minRip`), «Margine per gli scarti» 25 % (`planner.scarti`) | `SG` |
| Impostazioni | via la sezione Automazione, i flat per set, il Tweak «plugin» | — |
| Impostazioni › N.I.N.A. | «Computer col plugin» (setup e sito per riga); «Conto dei blocchi» col dithering; Camere: solo il binning | `P0`, tabella a tre colonne |
| Planner › Crea | riga del filtro: solo binning; «Stelle» si'/no | `goDi` (gain e offset restano nei dati, non a schermo) |
| Progetti › Modifica | «Stelle» si'/no | `s.ed.st` |
| Piano della notte | riga del plugin al posto dell'export, «Chiesto dal plugin alle …», «Cambiato dopo la richiesta…»; frame per giro con − / + solo per stanotte; tendina col nome del setup e la camera; Avvio e Chiusura dai tempi del setup; flat nella Chiusura; blocco «Stelle · R G B»; «Il primo torna su…»; conflitto «Arrivi a {oggetto} con {n} min di margine.»; caricamento ed errore | `exp`, `ed.giro`, `POS`, `AU`, `passiA`, `passiC`, `stB`, `carica`, `errP`, `skPiano` |

Frame per giro: per filtro, minuti da riprendere stanotte / minuti del filtro piu' piccolo, arrotondato, da 1 a 9; − / + da 1 a 20, salvati per notte e blocco, il progetto non cambia.

## Da v98 a v99 (12/12/2026) · Tempi della notte per setup — NON SI PORTA (vale la v100)

| Dove | Cosa | Nella tavola |
|---|---|---|
| Impostazioni › Planner, «Tempi della notte» | scelta del setup (solo se >1), righe = passi del plugin (`/nina/steps`; id ignoto col suo `name`), misura con «Usa», plugin mai collegato, setup senza tempi | `SETS`, `passiDi`, `MIS`, `tempiG`, `tempiS`; `planner.tempi` diventa `{ setup: { passo: valore } }`; via `ditherOgni` |
| Impostazioni › Automazione | una carta per setup, sola lettura dal profilo; «Flip durante le serie di Ricerca» Si'/No (`ricerca.flip.{setup}`); senza plugin il rimando | `autoP`, righe con `val` o `op`; classi `al-imp__profilo-valore`, `al-imp__tempi-*` |
| Impostazioni › Planner, «La notte del piano» | tolta «Pausa prima del meridiano» (viene dal profilo) | `notteR` |
| Impostazioni › N.I.N.A. | «Computer col plugin», riga col setup e il sito in uso | `P0` con `uso` |
| Piano della notte | «Scrivi i tempi di {setup} in Impostazioni: …»; tempi letti per setup; conflitto delle visite della Ricerca | `mancantiS`, `T`, conflitti |

Dal contratto: la misura e' la mediana delle esecuzioni riuscite (`ok`) delle ultime 5 notti di `night_report`; il gesto «Usa» scrive quel numero nel campo, l'utente puo' sempre tenere il suo.

## Da v97.1 a v98 (12/12/2026) · Flat e stelle — NON SI PORTA (vale la v100)

| Dove | Cosa | Nella tavola |
|---|---|---|
| Impostazioni › Automazione | Flat solo col pannello: «Flat per set», «Dark-flat»; senza pannello «nessuno». Via «Flat di cielo», «Quando», «Finestra dei flat di cielo» | `flatR(pan)`, `AUT`; soglie.js senza flat.quando/ogni/finestra e senza `cielo` |
| Piano della notte, Chiusura | ordine del plugin; i flat dentro la Chiusura (testo e durata) | `passiC`, `fUs`, `flD`, `chiusT`, `chiusP` |
| Piano della notte, Stelle | blocco nel crepuscolo nautico della sera, prima del primo progetto; Avvio prima delle Stelle; desktop e telefono | `pSt`, `stD`, `stA`, `stB` (stesse classi dei blocchi a ora fissa, icona stella, `title` col perche') |
| Piano della notte, Pausa meteo | senza sensore: pezzi «Pausa meteo» nelle ore non adatte; notte tutta non adatta: piano vuoto con «Stanotte niente piano: il meteo non è adatto.» | pezzi `pm`; stati «pausa meteo», «meteo non adatto tutta la notte» |
| Piano della notte, nessun progetto alto | «Il primo torna su la notte di {data}: {progetto}, sopra {n}° dalle {ora}.» | `vuotoT0` |
| Planner › Crea | interruttore «Stelle», riga coi valori proposti, fuori dai totali | `stelle`, `stN` 10, `stP` 30 |
| Progetti › Modifica | interruttore «Stelle» | `s.ed.st`, `s.ed.onSt`; classi `al-prog__stelle`, `al-prog__stelle-testo` |

Per il piano vero: nelle ore «non adatte», senza sensore, lo scheduler non mette blocchi (la tavola mostra il pezzo sopra i blocchi, solo per far vedere dove). Le Stelle hanno righe proprie nella sequenza (frame brevi R, G, B, dither piu' rado) e non contano nelle ore del progetto.

## Da v97 a v97.1 (12/12/2026) · risposta a da-claude-code.md

- **Ore da riprendere**: nel Planner la formula e' ora quella del contratto, (obiettivo − fatte) × (1 + margine) − provvisorie, mai sotto zero (`ripMin`, `subF`). Il resto della v96 non cambia.
- **Fasce di Cielo** (CieloFasce.tsx), classi nel foglio, sezione «v97.1»:

| Elemento | Classe | In linea resta |
|---|---|---|
| Contenitore delle lettere | `al-plan__fasce` | left, right |
| Lettera di un confine | `al-plan__fasce-lettera`; alba e tramonto astronomici `--forte`; seconda riga `--sotto` (top 17px) | left in % |
| Scala a sinistra | `al-plan__fasce-scala` + `--alto` (5%), `--mezzo` (51,25%), `--pavimento` (97,5%) | — |
| Fascia nello svg | `al-plan__fasce-banda` + `--civile`, `--nautico`, `--astronomico`, `--notte` (fill-opacity: var(--banda-<livello>)) | — |

I quattro livelli della fascia li ho supposti dai crepuscoli: se i nomi delle variabili `--banda-<livello>` dell'app sono altri, ditemeli e rinomino i modificatori.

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
