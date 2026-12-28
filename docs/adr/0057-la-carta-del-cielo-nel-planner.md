# 0057 -- La carta del cielo nel Planner: cupola nostra per orientarsi, Aladin Lite per inquadrare

**Stato:** in vigore; 27/12/2026 (decisione di Marco del 27/10; dettagli tecnici di Claude; passo 45). Sostituisce
ADR 0005. Costruita: la meta' che inquadra al 45.0.1, la cupola ai passi 45.0.2 e 45.0.3.

## Contesto

ADR 0005 dava a un motore solo, Aladin Lite, tutto il cielo del Planner. Le tavole approvate da Marco ne vogliono
due: una cupola 3D per cercare (ora, orizzonte del sito, cosa e' alto) e una foto vera per inquadrare. Aladin
disegna mappe fotografate, non una cupola con un orizzonte.

## Decisione

- **Per orientarsi, una cupola 3D nostra**: stelle, costellazioni, oggetti, orizzonte del sito. Nessuna foto.
  La disegna **three.js 0.188.0** (MIT; Marco, 28/12/2026), la libreria della tavola: 538 KB, 137 compressi, chiesti
  solo dal Planner. L'alternativa era parlare con WebGL da noi: niente dipendenza, piu' codice da mantenere.
- **Per inquadrare, Aladin Lite** (LGPL-3.0-or-later), **versione 3.9.5** (Marco, 27/12/2026; ADR 0023 diceva
  3.8.1). Disegna solo la foto: campo, pannelli, maniglia, comandi e testi sono nostri.
- **Aladin sta in una cornice sua**, `cielo.html`, dentro la pagina. Vuole WebAssembly, stili scritti da lui e
  immagini `data:`: glieli permette la CSP di quella pagina, che non porta la chiave di avvio. La CSP dell'app
  resta chiusa com'era. La cornice tiene fuori anche il suo foglio di stile. E' della stessa origine: isola le
  regole, non e' una sandbox contro Aladin, che resta una dipendenza fissata come le altre.
- **Le due pagine si parlano per messaggi** (`frontend/src/cielo/messaggi.ts`): la vista e la mappa in un verso,
  il centro raggiunto, il posto degli oggetti del catalogo e lo stato della mappa nell'altro. I pixel li converte in cielo Aladin, e nessun altro.
- **Stessa proiezione del backend**, stereografica (`STG`), come il Framing Assistant di N.I.N.A.: la foto e il
  campo hanno la stessa scala. Misurato: l'oggetto a 7 gradi dal centro cade sull'ellisse del backend entro 0,1 px.
- **Le tessere passano dal nostro server** (`sky_maps.py`), che le chiede al CDS e le tiene su disco (ADR 0006).
  Host fissi, solo i nomi di file della specifica HiPS, un file si riconosce dai primi byte prima di tenerlo.
  Tetto 2 GB in tutto: oltre, escono le tessere viste da piu' tempo.
- **Le tessere si leggono senza chiave, solo da questo computer**: Aladin non manda intestazioni, e sono immagini
  pubbliche. Telefoni e altri PC no (403).
- **`log: false`**: Aladin di suo avvisa il CDS a ogni avvio, con l'indirizzo della pagina. Da AstroLog non parte.

- **Una mappa di misure si disegna in Aladin** (45.0.1.2): per le polveri passano i FITS cosi' come sono, e il backend dice
  taglio e curva. La dissolvenza e' un secondo strato di Aladin, DSS2 sopra la mappa, chiesto solo quando serve.

## Alternative guardate (27/12/2026)

- **Ritagli gia' fatti dal CDS** (hips2fits, come le tavole): niente libreria, ma ogni spostamento e' una richiesta
  (1,4-2,1 s misurati) e la cache serve solo a inquadrature identiche. E' il ripiego.
- **WorldWide Telescope** (MIT, vivo, 3,8 MB): non provato.
- **Stellarium Web Engine**: AGPL-3.0, compatibile con la GPL-3.0 di AstroLog; non pubblica versioni. <!-- software-ok -->

## Conseguenze

- Dipendenza nuova `aladin-lite` 3.9.5: 2,6 MB, chiesti solo quando si apre un'inquadratura.
- Logo di Aladin visibile e link accanto, credito della mappa mostrata, riga nei Crediti.
- Le quattro mappe NSNS sono non commerciali: solo scaricate in cache, mai nel pacchetto.
- Senza rete e dove la cache non arriva resta lo schema alla scala vera; il centro si sposta lo stesso.
- Senza WebGL 2 resta lo schema e il centro non si sposta a mano; al posto della cupola resta la lista.
