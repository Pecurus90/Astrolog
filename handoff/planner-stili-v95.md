# Per Claude Design -- Planner: gli stili fissi che il foglio v94 non copre

Da Claude Code, 9/12/2026, passo 44.3.1 (Issue #139). La v94 ha portato le classi `al-plan__` e
`al-imp__nina-`: l'app ne usa 356 su 433 stili fissi, con aspetto identico (fotografia dello stile
calcolato di 86 stati, commit f928231a). Restano **90 `style=` con parti fisse**: elementi che
l'app costruisce in un modo che la tavola non ha. Finche' restano in linea la Nightly e' rossa
(mutanti che nessun test puo' uccidere).

Serve una classe del foglio per ognuno. In linea resta solo cio' che viene dai dati (posizioni
calcolate, percentuali, colore del filtro). Le dichiarazioni sotto sono quelle dell'app oggi:
aspetto identico, salvo dove Design decide diversamente. Una classe gia' esistente che vada bene
con un modificatore e' meglio di una nuova.

## 1. Un elemento, due forme: desktop e telefono

L'app sceglie gli stili in linea secondo il formato. Servono le due forme come classi (o una
classe e un modificatore `--tel`).

- **Cielo del Planner** (Planner.tsx, la sezione col cielo, tre volte): `position:relative;
  overflow:hidden; isolation:isolate; color:var(--cielo-testo); font-family:var(--carattere)`;
  raggio `var(--raggio-carta)` desktop, `var(--raggio-carta-tel)` telefono; sfondo
  `radial-gradient(120% 90% at 50% 58%, var(--cielo-fondo) 0%, var(--cielo) 64%)`, al 52% sul
  telefono. L'altezza viene dal formato e resta in linea.
- **Fondo del cielo dell'Inquadratura** (desktop): `position:absolute; left:0; top:0; bottom:0;
  right:436px; border-radius:var(--raggio-carta); overflow:hidden; background:var(--cielo);
  color:var(--cielo-testo); isolation:isolate; user-select:none`.
- **Carte della colonna dell'Inquadratura** (Progetto, Mesi buoni): desktop carta
  `flex:none; background:var(--carta); border-radius:24px; display:flex; flex-direction:column;
  gap:6px`, padding `12px 18px 14px` (Progetto) e `14px 18px` (Mesi buoni); nel foglio del
  telefono sezione `display:flex; flex-direction:column; gap:6px; border-bottom:1px solid
  var(--linea)`, padding `14px 0 12px` e `16px 0` con gap 10px.
- **Carta Crea** (la sezione col titolo della tavola, `planner.crea.title`): desktop `flex:1; min-height:0; overflow:auto; scrollbar-width:thin;
  background:var(--carta); border-radius:24px; padding:14px 18px; display:flex;
  flex-direction:column; gap:4px`; telefono `display:flex; flex-direction:column; gap:6px;
  padding:16px 0 8px`. Il nome del filtro nella riga: `font-size:14px` desktop, 15px telefono,
  `font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis`.
- **Campi gain, offset, binning** nelle righe della carta Crea: `width:48px; padding:0 6px`; altezza minima
  32px e testo 13px desktop, 44px e 16px telefono. L'etichetta accanto: `display:inline-flex;
  align-items:center; gap:4px`.
- **Impostazioni > N.I.N.A., tabella delle camere**: cella `display:flex; align-items:center`,
  altezza minima 48px desktop e 36px telefono; sul telefono le celle dopo la prima riga di ogni
  camera sono nascoste e senza bordo in alto; bordo in alto `1px solid var(--linea)` sulla prima
  riga; la cella della banda in `var(--tenue)`. Intestazione `padding:6px 0; font-size:12px;
  color:var(--tenue)`. Righe e testate usano `display:contents`, che oggi e' solo in
  `al-plan__blocco-1`: serve nel blocco N.I.N.A.

## 2. Stati: la stessa cosa accesa e spenta

- **Linguette della barra del telefono** (Inquadratura, «Planner» e le altre pagine): `flex:1 1 0;
  min-width:0; height:54px; border-radius:27px; display:flex; flex-direction:column;
  align-items:center; justify-content:center; gap:3px; overflow:hidden; text-decoration:none;
  position:relative; transition:max-width .5s var(--curva-entrata), opacity .3s, background .3s`;
  stato corrente in `var(--cielo-accento)`, le altre `var(--bianco)`; ritirata `max-width:0;
  opacity:0; padding:0`, aperta `max-width:90px; padding:0 4px`; con la barra aperta sfondo
  `rgba(255,255,255,.16)`.
- **Pulsante dell'avviso nel cielo** (Inquadratura desktop, a destra della frase): `flex:none`;
  con il segno «!» sfondo `rgba(255,255,255,.16)` e testo bianco, altrimenti
  `var(--cielo-accento)` con `var(--cielo-accento-testo)`.
- **Scelta del crepuscolo in Impostazioni > Planner**: oggi usa l'anello di Impostazioni > Siti
  (`anello(scelto, 1.5)`): serve la classe dell'anello scelto e non scelto.

## 3. Elementi che la tavola non ha

- **Planner desktop**: angolo in alto a destra del cielo (`position:absolute; top:10px;
  right:10px; z-index:4`); pannello della ricerca sopra il cielo (`position:absolute; top:76px;
  right:18px; width:344px; max-height:calc(100% - 94px); z-index:5; display:flex;
  flex-direction:column`); pannello sul telefono (`position:absolute; left:8px; right:8px;
  bottom:8px; max-height:74%; z-index:7; display:flex; flex-direction:column`).
- **Tendina dei risultati della ricerca**: su `al-plan__colonna-3` aggiunge
  `box-shadow:0 24px 60px rgba(0,0,0,.5); animation:alFadeUp .18s ease-out both`.
- **Scheda dell'oggetto aperta sopra il Planner**: `box-sizing:border-box;
  background:var(--carta); color:var(--testo); border-radius:24px; display:flex;
  flex-direction:column; box-shadow:0 24px 60px rgba(0,0,0,.45); animation:alFadeUp .22s
  ease-out both; overflow:auto`.
- **Riquadri sopra l'Inquadratura** (Setup, Adatta): `position:absolute; z-index:21;
  box-sizing:border-box; background:var(--carta); color:var(--testo); box-shadow:0 24px 60px
  rgba(0,0,0,.5); display:flex; flex-direction:column; animation:alFadeUp .2s ease-out both`.
- **Messaggio al centro del campo** (Inquadratura): `position:absolute; left:50%; top:45%;
  transform:translate(-50%,-50%)`.
- **Gruppo della rotazione** (Inquadratura): vetro (`background:var(--vetro);
  backdrop-filter:var(--vetro-filtro); box-shadow:inset 0 0 0 1px var(--vetro-bordo),
  var(--ombra-vetro)`) con `position:absolute; box-sizing:border-box; display:flex;
  align-items:center; border-radius:22px; color:var(--bianco); z-index:5`. Il posto viene dal
  disegno.
- **Pillola del nome sotto il campo**: vetro, `position:absolute; transform:translateX(-50%);
  display:flex; align-items:center; gap:6px; height:36px; padding:0 4px 0 14px;
  border-radius:999px; color:var(--bianco); font-size:13px; white-space:nowrap;
  pointer-events:none`. Il posto viene dal disegno.
- **Etichetta del pannello di mosaico sotto il campo**: `position:absolute;
  transform:translateX(-50%); font-size:12px; font-weight:600; padding:4px 10px;
  border-radius:999px; background:var(--cielo-accento); color:var(--cielo-accento-testo);
  white-space:nowrap; pointer-events:none`.
- **Maniglia della rotazione**: `position:absolute; width:44px; height:44px; margin:-22px 0 0
  -22px; touch-action:none; display:grid; place-items:center; border:0;
  background:transparent; padding:0; cursor:grab`; senza eventi quando i comandi sono ritirati.
- **Telefono, comandi in alto a sinistra** (tre file, a 12px, 64px e 116px dall'area sicura):
  `position:absolute; left:12px; right:12px; display:flex; gap:8px; align-items:center`; senza
  eventi col foglio pieno.
- **Avviso «salvato» e riga del progetto in corso** (Salva): avviso `box-sizing:border-box;
  display:flex; align-items:center; gap:10px; padding:0 6px 0 16px; color:var(--testo);
  animation:alFadeUp .2s ease-out both`; riga `display:flex; align-items:center; gap:10px;
  min-height:24px; font-size:12px; color:var(--tenue)`.
- **Pallino del filtro** (carta Crea e «Aggiungi»): `flex:none; width:11px; height:11px` (9px nel menu
  Aggiungi) `; border-radius:50%; box-sizing:border-box`; il colore viene dal filtro.
- **Righe dei valori di Stanotte**: `display:flex; justify-content:space-between; gap:12px`, testo
  13px o 12px secondo la carta.
- **Stelle**: cella `grid-column:3; min-width:54px; text-align:center`.
- **Testo copiabile del foglio del telefono**: su `al-plan__strato-71` aggiunge
  `user-select:text; -webkit-user-select:text`.
- **Curva della notte**: `position:relative` attorno al disegno.

## 4. Una dichiarazione in piu' o in meno della classe della tavola

L'app usa gia' l'elemento della tavola ma differisce di una dichiarazione. Per ognuna Design dice
se l'app prende la classe com'e' (e si allinea alla tavola) o se serve una variante.

Nella tavola c'e', nell'app no:

| Classe | Dichiarazione | Dove nell'app |
|---|---|---|
| `al-plan__colonna-25` | `color:var(--testo)` | Progetto, nome |
| `al-plan__testo-55` | `font-size:24px` | Mesi buoni, cifra |
| `al-plan__griglia-5` | `height:44px` | Mesi buoni, barre |
| `al-plan__riga-18` | `font-size:13px` | Mesi buoni e Stanotte, riga |
| `al-plan__colonna-17` / `-18` | `min-width:92px` / `76px` | comandi del campo |
| `al-plan__riga-29` | `flex:none` | comandi del campo |
| `al-plan__griglia-7` | `min-height:46px` | Crea, riga |
| `al-plan__testo-60` | `font-size:14px` | Crea, ore |
| `al-plan__testo-98` | `min-width:66px` | Crea e Stelle, numero |
| `al-plan__testo-67` / `-90` | `color:var(--testo)` | Salva; foglio del telefono |
| `al-plan__testo-44` | `color:var(--tenue)` | Setup, due righe |
| `al-plan__riga-8` | `gap:6px` | Setup |
| `al-plan__strato-35` | `transition:opacity .25s` | Stanotte |
| `al-plan__testo-41` | `text-wrap:pretty`; `min-width:0` | Inquadratura; Criteri, due righe |
| `al-plan__blocco-3` | `color:var(--cielo-testo); font-size:15px` | ricerca |
| `al-plan__griglia-1` | `grid-template-columns:minmax(0,1fr) auto` (app: una colonna) | ricerca, riga |
| `al-plan__strato-1` | `z-index:0` | campo, desktop e telefono |
| `al-plan__riga-28` / `-66` | `pointer-events:auto` | Inquadratura; telefono |

Nell'app c'e', nella tavola no:

| Classe | Dichiarazione dell'app | Dove nell'app |
|---|---|---|
| `al-plan__colonna-22` | `grid-column:1 / -1` | Planner, riga a tutta larghezza |
| `al-plan__riga-22` | `border-radius:999px` | ricerca, campo |
| `al-plan__strato-1` | `outline-offset:-4px` (il fuoco da tastiera dentro il campo) | campo |
| `al-plan__blocco-16` | `pointer-events:auto` | Inquadratura |
| `al-plan__blocco-17` | `padding:0 14px` (tavola 12px) | colonna |
| `al-plan__testo-5` | `text-wrap:pretty` | colonna |
| `al-plan__testo-3` | `font-weight:600` | Inquadratura |
| `al-plan__riga-21` | `flex:none` (su un pulsante vetro) | Inquadratura |
| `al-plan__testo-17` | `padding:0 8px; box-sizing:border-box` | Stelle |
| `al-plan__testo-7` | `grid-column:1 / -1; margin:-6px 0 4px 20px` | Stelle, nota |
| pulsante «Aggiungi» della carta Crea | `align-self:flex-start` | Crea |
| contenitori in `display:contents` dell'app | `overflow:auto`; `z-index:5`; `pointer-events:none` o `auto`; `padding:2px 10px 6px`; `max-width:100%`; `min-width:44px` | ricerca, Inquadratura, Setup, telefono |

L'ultima riga: l'app avvolge in un elemento suo cio' che nella tavola sta nel genitore. Una
classe per ognuno, o il posto della tavola dove l'app li deve mettere.

## Fatto quando

Ogni elemento sopra ha una classe nel foglio, nella sezione v95 del Planner. Claude Code la porta
con lo stesso strumento della v94 e la fotografia dello stile calcolato prima e dopo.
