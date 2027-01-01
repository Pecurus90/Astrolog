-- AstroLog -- lo schema, UNICA verita' del DB. Nessuna migrazione fino al
-- rilascio: `tools/reset_db.py` ricrea il file da qui e da nient'altro.
--
-- Convenzioni: tutte le tabelle STRICT; le date sono testo ISO 8601 in UTC (la
-- conversione al fuso del sito e' del backend, alla presentazione); ogni tabella dichiara
-- in testa se e' DICHIARATO (lo ha detto l'utente: sopravvive ai reset, si esporta) o
-- RILEVATO (lo ricava l'app dai FITS, dal solver o dal catalogo: si ricalcola). NULL vuol
-- dire "non so", mai zero. I nomi vengono dal glossario (docs/domini/glossario.md).
-- Ogni tabella apre il suo commento con `DICHIARATO.` o `RILEVATO.` (test_schema_labels.py).
--
-- Come un RILEVATO sa di essere vecchio, uno solo per tabella:
-- - trigger: un ingresso cambia, SQLite riscrive la riga (root_frames, rig_frames, object_proofs);
-- - riscritta con chi la alimenta: stessa transazione dello scrittore ("scritta con `x`");
-- - `derived_fresh` (ADR 0048): lo scrittore lascia il segno, un trigger su un ingresso lo toglie,
--   senza segno chi legge conta dalle tabelle vere; per letture costose da rifare a ogni giro;
-- - `version` = costante VERSION del codice: diversa, la riga si rifa' (misure, anteprime, Lune);
--   `catalog_version` uguale per il catalogo impacchettato;
-- - `basis` = gli ingressi in una stringa (versione, sito, soglie, notte): diversa, si riscrive;
--   per righe che dipendono dall'orologio o da Impostazioni che un trigger non vede;
-- - tempo: `*_at`/`next_at` per cio' che arriva dalla rete (meteo, orbite), e `frame_stages`
--   `pending` per il lavoro per frame della spina.
--
-- Le quattro tabelle i cui NUMERI DI RIGA viaggiano nelle risposte di Da confermare --
-- instruments, filters, rigs, objects -- hanno l'id AUTOINCREMENT; oltre a loro solo
-- `pipeline_frames` e gli elenchi della Ricerca, ognuna col suo perche' (lo prova
-- `backend/tests/test_db.py`): una risposta porta l'id dello strumento, e tre di loro l'Applica le
-- conferma dicendo "ho visto fin qui" col numero (`backend/astrolog/api/review_write.py`). Tutte e
-- quattro perdono righe (le unioni, la spazzata di identify, i setup rimasti senza frame).
-- Senza, SQLite ridarebbe il numero piu' alto appena liberato alla riga nuova: una risposta da
-- una pagina aperta prima finirebbe su di lei, o la farebbe nascere gia' "vista". Il perche' per
-- esteso sta in `docs/domini/spina.md`.

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ============================================================ DICHIARATO

-- DICHIARATO. Le preferenze dell'utente e i valori di fabbrica che puo' cambiare una volta
-- (nome, lingua, altezza minima, distanza dalla Luna, ore minime...). Chiavi chiuse
-- nel codice, mai libere.
CREATE TABLE config (
  key        TEXT PRIMARY KEY,
  value      TEXT,
  updated_at TEXT NOT NULL
) STRICT;

-- DICHIARATO. Un sito: da dove si osserva. Le coordinate le dichiara l'utente (quelle negli header sono
-- un indizio, mai un'assegnazione). Fuso e altitudine si RICAVANO dalle coordinate: il fuso
-- offline dai confini veri (mai dalla longitudine), l'altitudine da un servizio pubblico --
-- e se non si riesce restano vuoti, mai un valore inventato e mai 0 m.
-- Del cielo si salva la LUMINOSITA' in magnitudini per arcosecondo quadrato: e' la cosa che
-- si misura. La classe di Bortle si deriva da quella (`units.bortle_of`), non si memorizza:
-- e' una scala descrittiva senza confini ufficiali, e due tabelle in giro differiscono fino
-- a una classe. `sky_source` e `elevation_source` dicono COME lo si sa, perche' una misura
-- vale piu' di una stima -- e perche' spostando il sito si rifa' solo cio' che dalle
-- coordinate veniva: cio' che l'utente ha scritto resta sua parola.
-- L'orizzonte ha due fonti dette dall'utente, il file .hrz letto come N.I.N.A. (bordo basso) e
-- la tabella dei punti (basso e alto), col margine; `horizon_window_json` e' derivato dalle tre
-- (ephemeris/edges.py), riscritto da chi ne cambia una: lo leggono i conti e la pagina.
CREATE TABLE sites (
  id           INTEGER PRIMARY KEY,
  name         TEXT NOT NULL,
  latitude     REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
  longitude    REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
  -- da dove vengono le coordinate: un posto trovato per nome, o scritte a mano
  coords_source TEXT NOT NULL DEFAULT 'declared' CHECK (coords_source IN ('place', 'declared')),
  elevation_m  REAL,
  elevation_source TEXT CHECK (elevation_source IN ('declared', 'service')),
  timezone     TEXT,                                 -- IANA; NULL quando non si riconosce un
                                                     -- fuso (in mare aperto vale il nautico)
  sky_sqm      REAL CHECK (sky_sqm BETWEEN 7 AND 23),   -- gli stessi estremi di
                                                       -- units.SQM_MIN/SQM_MAX: questa
                                                       -- e' la guardia del database
  -- frames: il Bortle misurato sui frame, adottato con «Usa» (pipeline/site_sky.py)
  sky_source   TEXT CHECK (sky_source IN ('measured', 'service', 'scale', 'frames')),
  sky_nights   INTEGER CHECK (sky_nights > 0),  -- notti di quella misura, al momento di «Usa»
  horizon_json TEXT CHECK (json_valid(horizon_json)),  -- {"points": [[az, alt]]}, da 0 a 360
  horizon_file TEXT,                    -- il nome del file importato, come la pagina lo mostra
  horizon_read INTEGER CHECK (horizon_read >= 2),  -- coppie lette, prima dei bordi
  horizon_at   TEXT,                    -- quando e' stato importato, ISO col fuso
  horizon_points_json TEXT CHECK (json_valid(horizon_points_json)),  -- [[az, alt, "low"|"high"]]
  horizon_points_file TEXT,             -- il nome della tabella importata
  horizon_points_at   TEXT,             -- quando e' stata importata, ISO col fuso
  -- gradi sopra il bordo basso e sotto l'alto; gli estremi di site_horizon.MARGIN_MAX_DEG
  horizon_margin_deg  REAL NOT NULL DEFAULT 2 CHECK (horizon_margin_deg BETWEEN 0 AND 45),
  -- {"floor": [[az, alt]]|null, "ceiling": idem, "profiles": le liste di SiteHorizon}
  horizon_window_json TEXT CHECK (json_valid(horizon_window_json)),
  -- il codice di osservatorio dell'MPC, solo a chi manda misure: accende il controllo di WAMO
  mpc_code     TEXT CHECK (mpc_code GLOB '[0-9A-Z][0-9][0-9]'),
  is_default   INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
  created_at   TEXT NOT NULL,
  CHECK ((elevation_m IS NULL) = (elevation_source IS NULL)),
  CHECK ((horizon_json IS NULL) = (horizon_file IS NULL)
     AND (horizon_json IS NULL) = (horizon_read IS NULL)
     AND (horizon_json IS NULL) = (horizon_at IS NULL)),
  CHECK ((horizon_points_json IS NULL) = (horizon_points_file IS NULL)
     AND (horizon_points_json IS NULL) = (horizon_points_at IS NULL)),
  CHECK ((sky_sqm IS NULL) = (sky_source IS NULL)),  -- un numero senza la sua provenienza
                                                     -- non si sa quanto valga
  CHECK ((sky_source IS 'frames') = (sky_nights IS NOT NULL))
) STRICT;
CREATE UNIQUE INDEX sites_name ON sites (name);
CREATE UNIQUE INDEX sites_one_default ON sites (is_default) WHERE is_default = 1;

-- DICHIARATO. Cartella di FITS scelta dall'utente, radice dei percorsi delle due pipeline
-- (pipeline/roots.py). Si ritira, non si cancella: frame e ricevute restano.
CREATE TABLE pipeline_roots (
  id         INTEGER PRIMARY KEY,
  -- forma che l'utente ritrova (api/paths.py): risolta, salvo disco di rete su lettera
  path        TEXT NOT NULL UNIQUE,
  -- chiavi di confronto, scritte all'aggiunta: dentro/intorno senza toccare dischi altrui
  written_key TEXT NOT NULL UNIQUE,  -- percorso come scritto
  real_key    TEXT NOT NULL UNIQUE,  -- collegamenti risolti
  -- volume e cartella dal disco (os.stat), NULL non dati. Non unici: rinominata, tiene l'id del
  -- disco ma e' radice nuova; vale la riga il cui percorso e' ancora lei
  device      TEXT,  -- in cifre: il seriale Windows e' a 64 bit senza segno, oltre INTEGER
  inode       TEXT,
  -- "device:inode" delle cartelle che la contengono, prese all'aggiunta: dentro/intorno anche
  -- fra share e lettera, senza toccare i dischi delle altre radici
  ancestors   TEXT NOT NULL CHECK (json_valid(ancestors) AND json_type(ancestors) = 'array'),
  name        TEXT,
  retired_at  TEXT,
  -- coppie (percorso relativo, impronta) che la riconoscono altrove: le rimette il backup
  -- (ADR 0017) per una cartella senza frame; JSON, NULL finche' non serve
  sample_json TEXT,
  created_at  TEXT NOT NULL,
  -- radice nella forma delle chiavi di cartella (`spine/frame_folder.py`)
  root_key    TEXT GENERATED ALWAYS AS (rtrim(replace(path, '\', '/'), '/')) VIRTUAL
) STRICT;

-- DICHIARATO. Uno strumento posseduto: ottica, camera, montatura, riduttore, ruota, guida (ottica o fuori
-- asse), camera di guida, focheggiatore, distanziale.
-- `detected = 1` se lo ha creato la spina da un header (provvisorio finche' l'utente non
-- lo conferma in Da confermare); le specifiche le compila l'utente, mai internet.
-- La scheda tecnica del produttore (ADR 0021); quali campi per tipo: `instrument_answer.CARD`.
-- Rapporto focale, lato del sensore, scale e conti del setup si DERIVANO (`gear_numbers`).
CREATE TABLE instruments (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  kind            TEXT NOT NULL CHECK (kind IN ('optics', 'camera', 'mount', 'reducer',
                                                'filter_wheel', 'guide_scope', 'guide_camera', 'focuser',
                                                'oag', 'spacer')),
  name            TEXT NOT NULL,                   -- come lo chiama l'utente; e' la chiave degli alias
  brand           TEXT,
  model           TEXT,
  optical_design  TEXT CHECK (optical_design IN ('refractor', 'newtonian', 'sct', 'rc', 'maksutov',
                                                 'camera_lens', 'other')),
  camera_type     TEXT CHECK (camera_type IN ('mono', 'color')),
  sensor          TEXT,                            -- camera: il nome del sensore (IMX571)
  pixel_size_um   REAL,                            -- camera: il pixel fisico piu' frequente fra i file (rilevato)
  pixel_from_sky_um REAL,                          -- camera: il pixel ricavato dalla scala misurata e dalla focale (rilevato)
  width_px        INTEGER,                         -- camera: il sensore intero piu' frequente fra i file (rilevato)
  height_px       INTEGER,
  adc_bits        INTEGER,                         -- BITPIX dice il formato del file, non l'ADC: a mano
  cooled          INTEGER CHECK (cooled IN (0, 1)), -- camera: da SET-TEMP, ISO e matrice dei file (rilevato)
  cooling_c       REAL,                            -- gradi sotto l'ambiente
  aperture_mm     REAL,                            -- ottica e ottica di guida
  focal_mm        REAL,                            -- ottica: la focale nativa, senza riduttore
  obstruction_pct REAL CHECK (obstruction_pct >= 0 AND obstruction_pct < 100), -- ottica: il secondario, % del diametro
  qe_pct          REAL CHECK (qe_pct > 0 AND qe_pct <= 100), -- camera: efficienza di picco
  full_well_e     REAL CHECK (full_well_e > 0),    -- camera: pozzo pieno, elettroni
  e_per_adu       REAL CHECK (e_per_adu > 0),      -- camera: un passo del convertitore, al guadagno usato
  image_circle_mm REAL,                            -- ottica e riduttore: copre il sensore?
  required_backfocus_mm  REAL,                     -- ottica e riduttore
  backfocus_tolerance_mm REAL,                     -- del produttore: senza, il backfocus non si giudica
  reducer_factor  REAL,                            -- riduttore: 0.8 vuol dire un setup diverso
  thickness_mm    REAL,                            -- lungo il treno: camera fino al sensore, ruota, OAG, distanziale
  prism_mm        REAL,                            -- OAG
  filter_size     TEXT CHECK (filter_size IN ('1.25in', '31mm', '36mm', '2in', '50mm_square')),
  step_um         REAL,                            -- focheggiatore
  total_steps     INTEGER,
  weight_kg       REAL,                            -- col carico della montatura dice se il setup sta in piedi
  payload_kg      REAL,                            -- montatura: quanto regge, col contrappeso
  payload_no_cw_kg REAL,                           -- e senza
  slots           INTEGER,                         -- ruota portafiltri: quanti filtri ci stanno
  notes           TEXT,
  detected        INTEGER NOT NULL DEFAULT 0 CHECK (detected IN (0, 1)),
  created_at      TEXT NOT NULL,
  CHECK (kind IN ('camera', 'guide_camera') OR camera_type IS NULL),
  CHECK (kind = 'camera' OR pixel_from_sky_um IS NULL),
  CHECK (kind = 'optics' OR optical_design IS NULL),
  CHECK (kind = 'camera' OR cooled IS NULL),
  CHECK (kind = 'mount' OR (payload_kg IS NULL AND payload_no_cw_kg IS NULL)),
  CHECK (kind = 'filter_wheel' OR slots IS NULL),
  CHECK (kind = 'oag' OR prism_mm IS NULL),
  CHECK (kind = 'reducer' OR reducer_factor IS NULL)
) STRICT;
CREATE UNIQUE INDEX instruments_kind_name ON instruments (kind, name);

-- DICHIARATO. Un filtro posseduto: marca, modello, tipo (la banda, dominio chiuso in vocab) e
-- le larghezze. Nasce dalla lista standard (pipeline/filters.py, ADR 0031), da una grafia da
-- chiedere (banda ignota) o scritto a mano col nome e la banda.
-- `is_none` = "nessun filtro" esplicito (camera mono senza vetro davanti): una riga sola.
CREATE TABLE filters (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  name       TEXT NOT NULL,                        -- come lo chiama l'utente; e' la chiave degli alias
  brand      TEXT,
  model      TEXT,
  -- la forma della lista che la riga vuol dire, o la matrice a colori (osc): segue rinomina e unione
  standard   TEXT CHECK (standard IN ('l', 'r', 'g', 'b', 'ha', 'oiii', 'sii', 'hb', 'ha_oiii',
                                      'sii_oiii', 'uvir', 'osc')),
  passband   TEXT NOT NULL,                        -- la banda canonica: dalla lista o dalle bande
  is_none    INTEGER NOT NULL DEFAULT 0 CHECK (is_none IN (0, 1)),
  color      TEXT,
  -- la scheda tecnica (ADR 0021): le misure della ruota, montato in cella, per ottiche veloci
  filter_size  TEXT CHECK (filter_size IN ('1.25in', '31mm', '36mm', '2in', '50mm_square')),
  thickness_mm REAL,
  mounted      INTEGER CHECK (mounted IN (0, 1)),
  fast_optics  INTEGER CHECK (fast_optics IN (0, 1)),
  created_at TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX filters_name ON filters (name);
CREATE UNIQUE INDEX filters_one_none ON filters (is_none) WHERE is_none = 1;
CREATE UNIQUE INDEX filters_one_standard ON filters (standard) WHERE standard IS NOT NULL;

-- DICHIARATO. Le bande che un filtro lascia passare, una riga ciascuna, con la larghezza dichiarata:
-- un Ha a 3 nm ha una riga, un duo Ha/OIII ne ha due (7 e 5 nm). La larghezza e'
-- facoltativa (un anti inquinamento luminoso non la dichiara). Da queste righe si ricava
-- la banda canonica di `filters.passband`: un fatto, una casa.
CREATE TABLE filter_bands (
  filter_id INTEGER NOT NULL REFERENCES filters (id) ON DELETE CASCADE,
  band      TEXT NOT NULL,                         -- una banda del dominio chiuso (vocab)
  width_nm  REAL,
  PRIMARY KEY (filter_id, band)
) STRICT;

-- DICHIARATO. Le risposte, una casa per ogni genere: "quando l'header dice X, e' Y".
-- Una per (tipo, valore dell'header normalizzato: declarations.answer_key); si applicano prima
-- di chiedere. Il bersaglio sopravvive ai reset del rilevato: il nome del filtro o dello
-- strumento dichiarato, il nome pulito (o lo slug di catalogo) dell'oggetto; per un filtro
-- anche una forma della lista standard (`standard`), che non ha ancora una riga.
CREATE TABLE header_aliases (
  id           INTEGER PRIMARY KEY,
  -- I generi che hanno grafie da imparare sono quelli che **crea la spina** leggendo un
  -- header: oltre ai primi, i tre che il frame nomina addosso a se' (ruota, focheggiatore,
  -- camera di guida). Senza, rinominare la propria ruota la fa rinascere alla notte dopo.
  kind         TEXT NOT NULL CHECK (kind IN ('filter', 'optics', 'camera', 'mount',
                                            'object', 'filter_wheel', 'focuser',
                                            'guide_camera')),
  header_value TEXT NOT NULL,                      -- normalizzato (declarations.answer_key)
  target_key   TEXT,
  standard     TEXT CHECK (standard IN ('l', 'r', 'g', 'b', 'ha', 'oiii', 'sii', 'hb', 'ha_oiii',
                                        'sii_oiii', 'uvir', 'none')),
  created_at   TEXT NOT NULL,
  UNIQUE (kind, header_value),
  CHECK ((target_key IS NULL) <> (standard IS NULL)),
  CHECK (standard IS NULL OR kind = 'filter')
) STRICT;

-- DICHIARATO. Lo strato del dichiarato: un valore che l'utente ha impostato su un'entita', e che vince
-- sul rilevato. In lettura "presenza della riga vince"; il rilevato resta nella sua colonna.
-- `entity_key` e' una chiave che sopravvive ai reset del rilevato, mai un numero di riga:
-- per un oggetto il nome pulito o lo slug di catalogo (campo `correction`, e
-- `correction_without_catalog` = 1 se scritta senza catalogo: #14), per
-- una notte "sito:<id>|<data>", per una sessione "notte|oggetto|setup", e per delle
-- COORDINATE quelle che l'header portava, arrotondate al chilometro ("45.60,11.67") -- li' il
-- campo `site` dice il NOME del sito a cui appartengono i frame ripresi di li'. Sono la chiave
-- giusta perche' la risposta e' un fatto sul posto e non su una notte: vale anche per le notti
-- che verranno.
-- Per l'ATTREZZATURA che i file non dicono (`signature`) la chiave e' la firma dell'header: grafia
-- di camera e telescopio, focale, sensore (ADR 0014, S1); il campo `gear` tiene in JSON i NOMI di
-- camera e ottica, la focale e cosa c'era davanti (`no_filter`, o `filter` col nome del filtro).
-- Vale anche per i frame che arriveranno con la stessa firma, in qualunque notte.
-- Per una CARTELLA (`folder`) la chiave e' il suo percorso: `image_type` dice se i frame senza
-- tipo sono light o calibrazione, `night` la sera della ripresa dei frame senza data
-- (AAAA-MM-GG, nel fuso del sito; Marco, 6/11/2026). Valgono anche per i file che arriveranno li'.
-- Per i frame che non dicono l'OGGETTO e di cui il cielo non dice niente (`frame`) la chiave e'
-- l'impronta del frame, non il gruppo, che porta la notte (ADR 0014, S2): la risposta del gruppo
-- si scrive su ognuno, e il campo `object` vale "catalog:<slug>", "name:<nome>" oppure "none",
-- cioe' non e' un oggetto (Marco, 15/9/2026). Sul frame anche `choice` della Selezione dei frame
-- (`selezione.md`): "discard" (Scarta) o "keep" (Tieni), che vince sulle soglie; e
-- `hours`, le ore di un frame rimasto senza file (`selection/gone.py`): "drop" (fuori dai conti) o
-- "keep" (restano).
-- Per un mosaico (`mosaic`) la chiave e' quella del mosaico -- l'impronta di uno dei suoi frame,
-- scelta quando nasce e poi ferma, che non dipende dalla camera -- e il campo e' `answer`: il valore e'
-- "no", oppure DI COSA e' il mosaico, "catalog:<slug>" o "name:<nome>", che e' il si' (Marco,
-- 22/9/2026). Si scrive una volta, e nessuno la ricalcola (Marco, 23/9/2026).
CREATE TABLE declarations (
  entity_type TEXT NOT NULL CHECK (entity_type IN ('object', 'rig', 'instrument', 'night', 'session', 'coordinates', 'folder', 'frame', 'mosaic', 'signature')),
  entity_key  TEXT NOT NULL,
  field       TEXT NOT NULL,
  value       ANY,
  created_at  TEXT NOT NULL,
  -- the single frame: the answer on its object (ADR 0014, S2), the selection's hand choice, the
  -- hours once its files are gone
  CHECK (entity_type <> 'frame' OR field IN ('object', 'choice', 'hours')),
  CHECK (entity_type <> 'frame' OR field <> 'choice' OR value IN ('discard', 'keep')),
  CHECK (entity_type <> 'frame' OR field <> 'hours' OR value IN ('drop', 'keep')),
  PRIMARY KEY (entity_type, entity_key, field)
) STRICT;

-- ============================================================ RILEVATO

-- RILEVATO. Un setup: ottica + camera a una focale. Le focali che stanno entro il +-5 % sono la
-- stessa focale: il raggruppamento lo fa la spina prima di scrivere, e qui si conserva il
-- rappresentante del gruppo -- percio' l'impronta e' su uguaglianza esatta.
-- Il NOME che l'utente da' a un setup non sta qui: sta fra le dichiarazioni, con la
-- chiave (ottica, camera, focale). Questa riga la fa la spina dai frame, o l'utente
-- (`detected` = 0), e un'unione di due grafie la cancella; il nome invece deve tornare da solo
-- quando la spina ricostruisce il setup, e quello scritto dall'utente dalla sua dichiarazione.
CREATE TABLE rigs (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  optics_id  INTEGER REFERENCES instruments (id),
  camera_id  INTEGER REFERENCES instruments (id),
  focal_mm   REAL,
  detected   INTEGER NOT NULL DEFAULT 0 CHECK (detected IN (0, 1)),
  created_at TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX rigs_fingerprint
  ON rigs (COALESCE(optics_id, -1), COALESCE(camera_id, -1), COALESCE(focal_mm, -1));

-- RILEVATO. Un frame: un file light (o un file che non dice cosa e': `unknown`, e finisce in Da
-- completare). L'identita' e' quella della posa (ADR 0030): `id` = `pipeline_frames.id`, la cui
-- `fingerprint` porta le risposte sul frame; la riga la scrive la scansione dalla scheda della posa
-- (`pipeline/frame_row.py`). Due copie dello stesso file sono un frame con due posizioni. I file
-- di calibrazione non entrano.
CREATE TABLE frames (
  id             INTEGER PRIMARY KEY REFERENCES pipeline_frames (id) ON DELETE CASCADE,
  image_type     TEXT NOT NULL CHECK (image_type IN ('light', 'unknown')),
  date_obs       TEXT,                             -- UTC ISO, dall'header: cio' che il file dice
  -- La notte della posa, da mezzogiorno a mezzogiorno nel fuso del posto (`local_tz`, NULL e'
  -- UTC): la scrive `scan` quando il frame entra, e si rifa' solo se il fuso non viene dalle
  -- coordinate dell'header e casa cambia fuso (`spine/home_nights.py`). Senza `DATE-OBS` non c'e'
  -- notte: la data del file e' della copia (Marco, Issue #141). Chi raggruppa per notte legge questa.
  local_night    TEXT,                             -- scan
  local_tz       TEXT,                             -- scan
  -- La notte della data del file sul disco, nello stesso fuso: e' della copia, solo una prova per
  -- chi risponde a Da confermare (`spine/undated.py`), mai la notte del frame.
  disk_night     TEXT,                             -- scan
  exposure_s     REAL,
  gain           REAL,
  "offset"       REAL,
  naxis1         INTEGER,
  naxis2         INTEGER,
  binning        INTEGER,
  pixel_size_um  REAL,
  bayer_pattern  TEXT,
  focal_mm_raw   REAL,
  filter_raw     TEXT,                             -- com'era scritto nell'header
  object_raw     TEXT,
  -- l'oggetto del nome del file (pipeline_cards.file_object): propone, il cielo conferma
  file_object    TEXT,
  telescope_raw  TEXT,
  instrument_raw TEXT,
  -- Gli altri strumenti che l'header nomina, com'erano scritti. A differenza della montatura,
  -- questi i file li legano al SINGOLO frame: N.I.N.A. scrive FWHEEL e FOCNAME, l'ASIAIR
  -- GUIDECAM. Il grezzo resta perche' `normalize` lo ririsolva dopo una rinomina, come fa
  -- con `telescope_raw`. Nessuno di questi entra nell'impronta del setup: cambiare ruota
  -- non fa un secondo setup.
  filter_wheel_raw TEXT,
  focuser_raw      TEXT,
  guide_camera_raw TEXT,
  software       TEXT,                             -- normalizzato (vocab)
  software_raw   TEXT,
  -- Tre giudizi sul grezzo (`spine/header_asks.py`): il file non dice la camera, non dice il
  -- filtro, nomina l'ottica. Vogliono il vocabolario, che la pipeline non conosce: la scansione
  -- li lascia NULL (non ancora giudicato: nessuna domanda) e li scrive `normalize`, il primo
  -- stadio. Da confermare li filtra invece di rileggere l'archivio. Il ripiego e' il giudizio di
  -- un header che non dice niente.
  asks_camera    INTEGER DEFAULT 1 CHECK (asks_camera IN (0, 1)),
  asks_filter    INTEGER DEFAULT 1 CHECK (asks_filter IN (0, 1)),
  names_optics   INTEGER DEFAULT 0 CHECK (names_optics IN (0, 1)),
  -- Il frame aspetta una risposta sul tipo di file (viene dalla vista `frame_waits`): i
  -- trigger accanto alla vista lo riscrivono a ogni scrittura di un ingresso -- il cielo, la
  -- posizione, la risposta della cartella -- e chi legge legge questo.
  asks_type      INTEGER NOT NULL DEFAULT 0 CHECK (asks_type IN (0, 1)),
  -- Il file dichiara di essere stato lavorato dopo la camera: le calibrazioni applicate
  -- (`calibrated`), o due programmi diversi nominati insieme (`rewritten`); il loro peso sta
  -- in `spine/rewrite.py`. Non dice CHI, e da solo non toglie niente a nessuno: decide quale di due gemelli e'
  -- l'originale. Lo scrive la scansione dall'header della scheda (`pipeline/rewrite.py`).
  rewrite_mark   TEXT CHECK (rewrite_mark IN ('calibrated', 'rewritten')),   -- scan
  ra_hint_deg    REAL,                             -- dall'header: indizio per il solver, non verita'
  dec_hint_deg   REAL,
  site_lat       REAL,                             -- dall'header: indizio per "rivedi i siti"
  site_lon       REAL,
  filter_id      INTEGER REFERENCES filters (id),  -- normalize
  object_id      INTEGER REFERENCES objects (id),  -- identify
  -- Il cielo misurato di questo frame non ha nessun candidato nel campo (1), ne ha (0), o non si sa
  -- (NULL: nessun cielo, o `identify` non e' ancora passato). Lo scrive `identify` e resta anche quando il frame torna in coda: la domanda
  -- sui frame senza nome lo legge, e con lo stato dello stadio -- che una rimessa in coda azzera
  -- -- una cartella di frame cosi' sparirebbe dalla pagina a ogni Applica.
  empty_cone     INTEGER CHECK (empty_cone IN (0, 1)),                        -- identify
  -- Il gruppo del frame senza nome e senza cielo (`spine/unnamed.py`): scelto quando il frame
  -- arriva, e riscelto solo se casa cambia fuso e con lei la notte (`spine/home_nights.py`). La
  -- chiave porta la notte, la camera, il telescopio e il puntamento di chi ha aperto il gruppo, con
  -- cui si confronta chi arriva dopo.
  unnamed_key    TEXT,                                                        -- identify
  -- Cosa `identify` aveva trovato (slug o nome) per un frame che l'utente ha detto "non e' un
  -- oggetto": la chiave della sua scheda in Da confermare, che cosi' resta e si cambia. NULL
  -- altrimenti; una rimessa in coda non lo azzera. La risposta lo scrive subito: distingue il "non
  -- e' un oggetto" di una scheda da quello di un gruppo, che il cielo coi candidati scavalca.
  found_key      TEXT,                                                        -- identify, risposta
  rig_id        INTEGER REFERENCES rigs (id),     -- normalize
  filter_wheel_id  INTEGER REFERENCES instruments (id),   -- normalize
  focuser_id       INTEGER REFERENCES instruments (id),   -- normalize
  guide_camera_id  INTEGER REFERENCES instruments (id),   -- normalize
  -- La montatura: quella che hai dato al setup, o dove taci quella che il file nomina
  -- (`spine/normalize_rig.py`). Non ha un grezzo suo: con l'ASIAIR sta in `telescope_raw`.
  mount_id         INTEGER REFERENCES instruments (id),   -- normalize
  -- Riduttore, ottica di guida e guida fuori asse: nessun programma li scrive, ci sono solo se
  -- li hai scelti sul setup.
  reducer_id       INTEGER REFERENCES instruments (id),   -- normalize
  guide_scope_id   INTEGER REFERENCES instruments (id),   -- normalize
  oag_id           INTEGER REFERENCES instruments (id),   -- normalize
  -- La copia calibrata dello stesso scatto (l'elaborazione la riscrive nella cartella di
  -- acquisizione): resta in archivio con le sue posizioni, ma non e' un'altra ora di cielo.
  -- Lo decide `normalize`; il grezzo vince. Chi giudica il grezzo filtra `copy_of IS NULL`.
  copy_of        INTEGER REFERENCES frames (id),   -- normalize
  -- La Selezione dei frame l'ha tolto: in «scartate» o eliminato (`selezione.md`, `selection/
  -- files.py`); NULL resta dov'e'. Lo riscrive chi sposta, riporta, elimina, e ogni `rewrite`.
  set_aside      TEXT CHECK (set_aside IN ('moved', 'deleted')),            -- selection
  -- Un'ora di cielo tenuta: chi conta ore e frame filtra `copy_of IS NULL AND set_aside IS NULL`;
  -- forma, nome e peso dei pannelli del mosaico restano su ogni grezzo (uno scartato non lo disfa).
  -- Il frame sopravvive alla sua notte e alla sua sessione: quelle sono derivate e si
  -- rifanno, lei no. `SET NULL` e non `CASCADE`, o cancellare una sessione porterebbe via
  -- dei frame.
  night_id       INTEGER REFERENCES nights (id) ON DELETE SET NULL,      -- group
  session_id     INTEGER REFERENCES sessions (id) ON DELETE SET NULL,    -- group
  -- L'inquadratura del frame (`panels`): la scrive `group` una volta, e non si rifa'.
  panel_id       INTEGER REFERENCES panels (id) ON DELETE SET NULL,      -- group
  -- Il mosaico CONFERMATO di cui il frame fa parte, o NULL: la chiave del mosaico, scritta da chi
  -- risponde e da `group` per i frame che arrivano dopo. Sta sul frame e non sull'oggetto: lo
  -- stesso oggetto puo' avere frame dentro un mosaico e altri fuori.
  mosaic_key     TEXT,                                -- group, Da confermare
  created_at     TEXT NOT NULL
) STRICT;
CREATE INDEX frames_mosaic ON frames (mosaic_key) WHERE mosaic_key IS NOT NULL;
-- I frame di un pannello, con cio' che serve a contarli e a dirne l'oggetto: i mosaici di Da
-- confermare e chi pesa i pannelli li leggono dall'indice, senza la tabella. Il prezzo lo paga chi
-- riscrive una di queste colonne su un frame gia' in un pannello, che aggiorna anche l'indice.
CREATE INDEX frames_panel ON frames (panel_id, copy_of, set_aside, object_id, exposure_s)
  WHERE panel_id IS NOT NULL;
CREATE INDEX frames_unnamed ON frames (unnamed_key) WHERE unnamed_key IS NOT NULL;
-- Chi arriva cerca i gruppi della sua notte: senza, ogni frame rileggerebbe tutti gli altri.
CREATE INDEX frames_unnamed_night ON frames (json_extract(unnamed_key, '$[0]'))
  WHERE unnamed_key IS NOT NULL;
CREATE INDEX frames_found ON frames (found_key) WHERE found_key IS NOT NULL;
-- I frame di un oggetto, con cio' che serve a contarli: l'elenco degli oggetti di Da confermare li
-- conta tutti a ogni apertura, e dall'indice non legge la tabella.
CREATE INDEX frames_object ON frames (object_id, copy_of, set_aside, exposure_s);
-- I frame di un setup, con cio' che serve a contarli: li conta la tendina dei setup a ogni
-- apertura e a ogni Applica con una risposta sulla camera, e l'uso dell'Attrezzatura a fine giro.
-- Sulla sola colonna, chi conta le ore leggerebbe comunque la riga di ogni frame.
CREATE INDEX frames_rig ON frames (rig_id, copy_of, set_aside, exposure_s, night_id);
CREATE INDEX frames_set_aside ON frames (set_aside) WHERE set_aside IS NOT NULL;  -- `aside.mark`
CREATE INDEX frames_session ON frames (session_id);
CREATE INDEX frames_night ON frames (night_id);
-- Cio' che i frame di una notte locale dicono del setup (`spine/night_rig.py`): lo chiedono la
-- domanda sulla camera e la normalizzazione, e dall'indice non leggono la tabella.
CREATE INDEX frames_local_night
  ON frames (local_night, instrument_raw, telescope_raw, software_raw, focal_mm_raw);
CREATE INDEX frames_date ON frames (date_obs);
-- I frame di un filtro: li conta Da confermare, e la tendina dell'Archivio ci cerca il primo buono
-- (senza, anche un filtro con molti frame e nessuno buono scorrerebbe l'archivio), e l'uso
-- dell'Attrezzatura li conta dall'indice come per i setup.
CREATE INDEX frames_filter ON frames (filter_id, copy_of, set_aside, exposure_s, night_id);
-- I frame su cui Da confermare chiede qualcosa, per i giudizi sul grezzo: la pagina legge solo
-- quelli, e un archivio i cui header dicono camera, filtro e ottica non ne ha nessuno.
CREATE INDEX frames_asks_camera ON frames (asks_camera) WHERE asks_camera = 1;
CREATE INDEX frames_asks_filter ON frames (asks_filter) WHERE asks_filter = 1;
CREATE INDEX frames_no_optics ON frames (names_optics) WHERE names_optics = 0;
-- I frame che non dicono che file sono: li rileggono tutti chi riscrive il segno dell'attesa quando
-- cambia una cartella o una risposta, e chi scrive le cartelle della domanda a fine stadio.
CREATE INDEX frames_image_type ON frames (image_type);
-- Chi aspetta una risposta sul tipo: il residuo della spina li toglie dal totale, e la pagina della
-- scansione lo chiede ogni secondo e mezzo mentre la corsa gira.
CREATE INDEX frames_asks_type ON frames (asks_type) WHERE asks_type = 1;

-- RILEVATO. Lo stato di ogni frame in ogni stadio: la spina e' un grafo, non una linea, e gli archi
-- (chi dipende da chi) stanno in `spine/stages.py`. Ogni stadio lavora su cio' che per lui
-- e' `pending`; la ripresa e' "cio' che manca", mai "dal file N". Non esiste `running`:
-- l'"in corso" vive nel worker, e un processo che muore non lascia righe appese.
-- `reason` e' un codice chiuso (mai una frase) quando lo stato e' failed o skipped.
CREATE TABLE frame_stages (
  frame_id   INTEGER NOT NULL REFERENCES frames (id) ON DELETE CASCADE,
  stage      TEXT NOT NULL CHECK (stage IN ('normalize', 'identify', 'group', 'measure')),
  status     TEXT NOT NULL CHECK (status IN ('pending', 'done', 'failed', 'skipped')),
  reason     TEXT,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (frame_id, stage)
) STRICT;
CREATE INDEX frame_stages_pending ON frame_stages (stage, status);

-- RILEVATO. I mosaici: pannelli dello stesso setup che si toccano senza contenersi (`docs/domini/
-- mosaico.md`). Li scrive `group` quando un frame apre un pannello, e nessuno li ricalcola.
-- `key` e' l'impronta di uno dei suoi frame, scelta quando nasce e poi ferma: la chiave della
-- risposta, che non cambia quando cambia la camera. Il centro e il nome proposto -- la voce del catalogo al
-- centro -- si riscrivono quando il mosaico cresce.
CREATE TABLE mosaics (
  id       INTEGER PRIMARY KEY,
  key      TEXT NOT NULL UNIQUE,
  ra_deg   REAL NOT NULL,
  dec_deg  REAL NOT NULL,
  proposed TEXT NOT NULL
) STRICT;

-- RILEVATO. Le inquadrature: il cielo del frame che le ha aperte, e il mosaico di cui fanno parte.
-- `radius_deg` e' la mezza diagonale del campo, e con la declinazione restringe a una fascia i
-- pannelli con cui un frame nuovo si confronta. `rig_id` NULL e' il setup che non si sa.
CREATE TABLE panels (
  id           INTEGER PRIMARY KEY,
  rig_id       INTEGER,
  ra_deg       REAL NOT NULL,
  dec_deg      REAL NOT NULL,
  width_deg    REAL,
  height_deg   REAL,
  rotation_deg REAL,
  radius_deg   REAL NOT NULL,
  mosaic_id    INTEGER REFERENCES mosaics (id) ON DELETE SET NULL,
  -- Se il pannello regge una parte del lavoro del suo mosaico (`spine/mosaic_weight.py`): lo
  -- scrive chi piazza o stacca i frame (`mosaic.settle`), e chi legge guarda solo questo.
  counts_in_mosaic INTEGER NOT NULL DEFAULT 1 CHECK (counts_in_mosaic IN (0, 1))
) STRICT;
CREATE INDEX panels_rig_dec ON panels (rig_id, dec_deg);
CREATE INDEX panels_mosaic ON panels (mosaic_id) WHERE mosaic_id IS NOT NULL;

-- La regola di `frames.asks_type`: un frame senza tipo aspetta, se la cartella del suo primo
-- file presente in una cartella viva non ha risposto "light", finche' il cielo non la risolve; "calibration" la ferma
-- comunque. La chiave della cartella e' `spine/frame_folder.py` (`KEY_OF_FRAME`), le parole sono
-- `spine/declarations.py`: `tests/test_asks_type.py` confronta il segno con la regola composta da
-- quelle costanti, dopo ogni strada che cambia un ingresso.
-- La chiave della cartella di ogni file, scritta una volta: la legge la regola, e i trigger
-- delle risposte ci trovano i frame della cartella risposta.
CREATE VIEW file_folders AS
SELECT p.id AS file_id, p.frame_id,
  d.root_key || CASE WHEN p.rel_dir = '' THEN '' ELSE '/' || p.rel_dir END AS folder_key
FROM pipeline_files p JOIN pipeline_roots d ON d.id = p.root_id;

CREATE VIEW frame_waits AS
SELECT f.id AS frame_id, f.image_type = 'unknown' AND CASE (
  SELECT dc.value FROM declarations dc WHERE dc.entity_type = 'folder'
    AND dc.field = 'image_type' AND dc.entity_key = (
      SELECT pf.folder_key FROM file_folders pf WHERE pf.file_id = (
        SELECT p2.id FROM pipeline_files p2 JOIN pipeline_roots d2 ON d2.id = p2.root_id
        WHERE p2.frame_id = f.id AND p2.state = 'present' AND d2.retired_at IS NULL
        ORDER BY p2.id LIMIT 1)))
  WHEN 'light' THEN 0 WHEN 'calibration' THEN 1
  -- senza cartella viva il "calibration" di prima tiene: il cielo resta, nascosto, non torna ore
  ELSE (NOT EXISTS (SELECT 1 FROM pipeline_files p4 JOIN pipeline_roots d4 ON d4.id = p4.root_id
                     WHERE p4.frame_id = f.id AND p4.state = 'present' AND d4.retired_at IS NULL)
          AND EXISTS (SELECT 1 FROM pipeline_files p3 JOIN file_folders pf3 ON pf3.file_id = p3.id
                 JOIN declarations dc3 ON dc3.entity_type = 'folder' AND dc3.field = 'image_type'
                   AND dc3.entity_key = pf3.folder_key AND dc3.value = 'calibration'
               WHERE p3.frame_id = f.id))
    OR NOT EXISTS (SELECT 1 FROM pipeline_solutions sv WHERE sv.frame_id = f.id
                     AND sv.outcome = 'solved') END AS waits
FROM frames f;

-- Il segno lo riscrive SQLite a ogni scrittura di un ingresso della regola, non chi scrive: un
-- segno rimasto a 0 manda un dark senza tipo all'oggetto, e diventa ore. Una risposta riscrive i
-- frame con un file nella sua cartella; una cartella registrata tutti quelli senza tipo.
CREATE TRIGGER asks_type_frame_in AFTER INSERT ON frames BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = NEW.id)
  WHERE id = NEW.id; END;
CREATE TRIGGER asks_type_frame_type AFTER UPDATE OF image_type ON frames BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = NEW.id)
  WHERE id = NEW.id; END;
CREATE TRIGGER asks_type_answer_in AFTER INSERT ON declarations
  WHEN NEW.entity_type = 'folder' AND NEW.field = 'image_type' BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = frames.id)
  WHERE image_type = 'unknown'
    AND id IN (SELECT p.frame_id FROM pipeline_roots d CROSS JOIN pipeline_files p ON p.root_id = d.id
      AND p.rel_dir = substr(NEW.entity_key, length(d.root_key) + 2)
    WHERE NEW.entity_key = d.root_key OR substr(NEW.entity_key, 1, length(d.root_key) + 1) = d.root_key || '/'); END;
CREATE TRIGGER asks_type_answer_moved AFTER UPDATE ON declarations
  WHEN (NEW.entity_type = 'folder' AND NEW.field = 'image_type')
    OR (OLD.entity_type = 'folder' AND OLD.field = 'image_type') BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = frames.id)
  WHERE image_type = 'unknown'
    AND (id IN (SELECT p.frame_id FROM pipeline_roots d CROSS JOIN pipeline_files p ON p.root_id = d.id
      AND p.rel_dir = substr(NEW.entity_key, length(d.root_key) + 2)
    WHERE NEW.entity_key = d.root_key OR substr(NEW.entity_key, 1, length(d.root_key) + 1) = d.root_key || '/')
      OR id IN (SELECT p.frame_id FROM pipeline_roots d CROSS JOIN pipeline_files p ON p.root_id = d.id
      AND p.rel_dir = substr(OLD.entity_key, length(d.root_key) + 2)
    WHERE OLD.entity_key = d.root_key OR substr(OLD.entity_key, 1, length(d.root_key) + 1) = d.root_key || '/')); END;
CREATE TRIGGER asks_type_answer_out AFTER DELETE ON declarations
  WHEN OLD.entity_type = 'folder' AND OLD.field = 'image_type' BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = frames.id)
  WHERE image_type = 'unknown'
    AND id IN (SELECT p.frame_id FROM pipeline_roots d CROSS JOIN pipeline_files p ON p.root_id = d.id
      AND p.rel_dir = substr(OLD.entity_key, length(d.root_key) + 2)
    WHERE OLD.entity_key = d.root_key OR substr(OLD.entity_key, 1, length(d.root_key) + 1) = d.root_key || '/'); END;
CREATE TRIGGER asks_type_folder_moved AFTER UPDATE OF path, retired_at ON pipeline_roots BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = frames.id)
  WHERE image_type = 'unknown'; END;

-- RILEVATO. Un oggetto dell'archivio: cio' che e' stato fotografato. Il nome vive in object_names.
-- Una voce di catalogo e' UN oggetto solo: due frame della stessa galassia che ne creassero due
-- sparpaglierebbero le ore, che e' il difetto contro cui esiste tutto identify. Lo garantisce
-- l'indice unico qui sotto; `catalog_slug` NULL (l'oggetto fuori catalogo) si ripete, perche'
-- in SQLite i NULL non contendono un indice unico.
CREATE TABLE objects (
  id                  INTEGER PRIMARY KEY AUTOINCREMENT,
  catalog_slug        TEXT,                        -- la voce di catalogo agganciata, se c'e';
                                                   -- `body:moon`... per Luna e pianeti (41.3)
  identity_method     TEXT CHECK (identity_method IN ('coord_confirmed', 'coord_review',
                                                      'exact_name', 'historic_name', 'file_name',
                                                      'ephemeris', 'user')),
  identity_confidence TEXT CHECK (identity_confidence IN ('certain', 'high', 'low', 'user')),
  identified_at       TEXT,
  created_at          TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX objects_catalog_slug ON objects (catalog_slug);

-- RILEVATO. I nomi di un oggetto: dall'header, dal catalogo o dalla risposta dell'utente (identify).
CREATE TABLE object_names (
  id         INTEGER PRIMARY KEY,
  object_id  INTEGER NOT NULL REFERENCES objects (id) ON DELETE CASCADE,
  name       TEXT NOT NULL,
  origin     TEXT NOT NULL CHECK (origin IN ('raw', 'catalog', 'user')),
  is_primary INTEGER NOT NULL DEFAULT 0 CHECK (is_primary IN (0, 1)),
  UNIQUE (object_id, name)
) STRICT;
CREATE UNIQUE INDEX object_names_one_primary ON object_names (object_id) WHERE is_primary = 1;
-- Un nome, un oggetto: l'unicita' e' GLOBALE, non per oggetto. Due oggetti che si chiamano
-- tutti e due `M 31` sono il difetto stesso. Chi scrive cerca prima e poi crea: l'indice e' la
-- rete sotto, non la strada -- e serve davvero, perche' un nome puo' essere gia' di un altro:
-- nel catalogo 110 voci si spartiscono 42 nomi comuni (`HCG 92` e `NGC 7318` sono due dei
-- cinque "Stephan's Quintet").
CREATE UNIQUE INDEX object_names_name ON object_names (name);

-- RILEVATO. L'ultimo tentativo di una fonte meteo che non deve ripetersi troppo spesso (Meteoblue per i
-- crediti, lo storico per non martellare l'archivio dopo un rifiuto): quando e
-- com'e' andata. Serve a non rispendere crediti a ogni riavvio, e a dire perche' il seeing non
-- viene da li'.
CREATE TABLE weather_fetches (
  site_id      INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  source       TEXT NOT NULL,
  attempted_at TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('ok', 'refused', 'limited', 'unreachable', 'bad_answer')),
  -- lo storico: la notte chiesta da sola dopo un giro fallito, e l'ultima saltata perche' fallita
  -- da sola; i giri chiedono le notti dopo, e finite quelle si riparte da capo
  alone_night     TEXT,
  skipped_through TEXT,
  PRIMARY KEY (site_id, source)
) STRICT;

-- RILEVATO. Le notti che l'archivio rifiuta da sole (`weather/history.py`): in quanti giorni
-- diversi, e l'ultimo. Al terzo non si chiedono piu' e le Notti dicono "meteo non disponibile";
-- un archivio muto non conta, la notte non ha colpa.
CREATE TABLE weather_missing (
  site_id        INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  night_date     TEXT NOT NULL,
  failed_days    INTEGER NOT NULL,
  last_failed_on TEXT NOT NULL,                    -- YYYY-MM-DD nel fuso del sito
  PRIMARY KEY (site_id, night_date)
) STRICT;

-- RILEVATO. Le orbite di comete e asteroidi del Minor Planet Center (le scarica `astrolog.orbits`
-- se l'utente accende `orbits_auto`, passo 41.4, ADR 0026). La riga del MPC com'e': la legge
-- `ephemeris.mpc`. Si accumula: una cometa uscita dal file del MPC resta, coi frame che la vedono.
CREATE TABLE minor_bodies (
  designation TEXT PRIMARY KEY,                    -- "12P", "C/2023 A3", "4": lo slug `minor:`
  name        TEXT NOT NULL,                       -- "12P/Pons-Brooks", "(4) Vesta"
  kind        TEXT NOT NULL CHECK (kind IN ('comet', 'asteroid')),
  line        TEXT NOT NULL,
  updated_at  TEXT NOT NULL
) STRICT;

-- RILEVATO. L'ultimo scaricamento delle orbite, una riga sola: com'e' andato, e il prossimo previsto scritto
-- da chi scarica (una lettura non calcola).
CREATE TABLE minor_bodies_fetch (
  id           INTEGER PRIMARY KEY CHECK (id = 1),
  attempted_at TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('ok', 'refused', 'limited', 'unreachable', 'bad_answer')),
  succeeded_at TEXT,
  comets       INTEGER NOT NULL DEFAULT 0,          -- righe in minor_bodies, dopo lo scaricamento
  asteroids    INTEGER NOT NULL DEFAULT 0,
  next_at      TEXT NOT NULL
) STRICT;

-- RILEVATO. L'orbita di ISS, Tiangong e Hubble da CelesTrak (`orbits/satellites.py`, eventi.md),
-- una riga per satellite: i campi OMM com'erano, e com'e' andato l'ultimo giro. Un giro fallito
-- lascia l'orbita di prima.
CREATE TABLE satellite_orbits (
  satellite    TEXT PRIMARY KEY CHECK (satellite IN ('25544', '48274', '20580')),
  omm_json     TEXT,                               -- NULL: mai arrivata
  epoch        TEXT,                               -- l'istante per cui e' stata misurata, UTC
  attempted_at TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('ok', 'refused', 'limited', 'unreachable', 'bad_answer')),
  next_at      TEXT NOT NULL
) STRICT;

-- RILEVATO. L'attivita' del Sole da NOAA SWPC (`solar_activity.py`, sole.md), una riga per file: cio'
-- che se ne legge, e com'e' andato l'ultimo giro. Un giro fallito lascia i dati di prima.
CREATE TABLE solar_data (
  source       TEXT PRIMARY KEY CHECK (source IN ('days', 'regions', 'flares', 'watching', 'kp')),
  found_json   TEXT,                               -- NULL: mai arrivato
  attempted_at TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('ok', 'refused', 'limited', 'unreachable', 'bad_answer')),
  succeeded_at TEXT,
  next_at      TEXT NOT NULL
) STRICT;

-- RILEVATO. La carta del Sole della Dashboard, una riga sola (la riscrive `api/sun_card.py` dal giro,
-- ogni ora, coi dati nuovi o quando il sito si sposta). Chi legge non calcola.
CREATE TABLE sun_card (
  id         INTEGER PRIMARY KEY CHECK (id = 1),
  latitude   REAL NOT NULL,                        -- dove e' stata calcolata
  longitude  REAL NOT NULL,
  timezone   TEXT NOT NULL,
  written_at TEXT NOT NULL,
  card_json  TEXT NOT NULL                         -- `card` della risposta di GET /sun/activity
) STRICT;

-- RILEVATO. Gli eventi del cielo dal sito predefinito (eventi.md): li scrive `api/sky_events.py`
-- dal giro in background, una parte per volta, quando cambia cio' da cui dipende (`basis` di
-- `sky_events_written`). Chi legge non calcola.
CREATE TABLE sky_events (
  id          TEXT PRIMARY KEY,                    -- tipo, chi, istante
  part        TEXT NOT NULL REFERENCES sky_events_written (part) ON DELETE CASCADE,
  at          TEXT NOT NULL,                       -- UTC, per l'ordine
  event_json  TEXT NOT NULL,                       -- la risposta della rotta, senza le nuvole
  cloud_pct   INTEGER,                             -- all'ora dell'evento; NULL: non previsto
  cloud_level TEXT CHECK (cloud_level IN ('go', 'marginal', 'nogo'))
) STRICT;
CREATE INDEX sky_events_at ON sky_events (at);

-- RILEVATO. Di ogni parte di `sky_events`: da cosa dipendeva quando e' stata scritta.
CREATE TABLE sky_events_written (
  part  TEXT PRIMARY KEY CHECK (part IN ('satellites', 'sky')),
  basis TEXT NOT NULL,
  place TEXT NOT NULL,                             -- il sito per cui valgono (`Site.place`)
  until TEXT NOT NULL                              -- fin dove si e' guardato, UTC
) STRICT;

-- RILEVATO. Le stelle della Ricerca con un evento periodico (`astrolog.research.lists.Star`,
-- ricerca.md): binarie a eclisse da Cracovia e dal GCVS, transiti di pianeti da ExoClock, Mire e
-- semiregolari dal VSX. L'`id`
-- resta a ogni rilettura e non si riusa, perche' un piano salvato nomina la stella con quello.
CREATE TABLE periodic_stars (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  kind         TEXT NOT NULL CHECK (kind IN ('minimo', 'transito', 'variabile')),  -- il `tipo` del blocco
  name         TEXT NOT NULL,                          -- "RZ Cas", "HAT-P-32b"
  t0_jd        REAL NOT NULL,                          -- un evento: HJD, BJD_TDB per un transito; variabili: un massimo
  t0_err_d     REAL CHECK (t0_err_d >= 0),             -- NULL: il VSX non lo dice
  period_d     REAL NOT NULL CHECK (period_d > 0),
  period_err_d REAL CHECK (period_err_d >= 0),         -- NULL: come sopra
  ra_deg       REAL NOT NULL CHECK (ra_deg >= 0 AND ra_deg < 360),
  dec_deg      REAL NOT NULL CHECK (dec_deg BETWEEN -90 AND 90),
  mag_max      REAL NOT NULL,                          -- fuori dall'evento, la piu' luminosa
  mag_min      REAL NOT NULL,                          -- a meta' evento
  duration_d   REAL CHECK (duration_d > 0),            -- NULL: a contatto o variabile, cambia sempre
  type         TEXT,                                   -- minimi, del GCVS: "EA/SD"; variabili, del VSX: "M"
  last_year    INTEGER,                                -- minimi, dell'ultimo misurato: l'ordine
  -- transiti, da ExoClock; 'unfollowed': dalla NASA, ExoClock non lo segue
  priority     TEXT CHECK (priority IN ('alert', 'high', 'medium', 'low', 'unfollowed')),
  recent       INTEGER CHECK (recent >= 0),            -- osservazioni recenti: l'ordine
  oc_min       REAL,                                   -- quanto le ultime misure lo spostano, col segno
  aperture_in  REAL CHECK (aperture_in > 0),           -- diametro minimo per misurarlo, pollici
  UNIQUE (kind, name),
  CHECK (kind = 'variabile' OR (t0_err_d IS NOT NULL AND period_err_d IS NOT NULL)),
  CHECK (kind = 'transito' OR type IS NOT NULL),
  CHECK (kind <> 'minimo' OR last_year IS NOT NULL),
  CHECK (kind <> 'transito' OR (duration_d IS NOT NULL AND priority IS NOT NULL
         AND recent IS NOT NULL AND oc_min IS NOT NULL AND aperture_in IS NOT NULL))
) STRICT;

-- RILEVATO. Le campagne dell'AAVSO (`astrolog.research.campaigns`, ricerca.md): le stelle che il
-- Target Tool chiede di osservare, con la chiave dell'utente. L'`id` non si riusa: i piani lo salvano.
CREATE TABLE campaigns (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  name       TEXT NOT NULL UNIQUE CHECK (name <> ''),
  ra_deg     REAL NOT NULL CHECK (ra_deg >= 0 AND ra_deg < 360),
  dec_deg    REAL NOT NULL CHECK (dec_deg BETWEEN -90 AND 90),
  type       TEXT NOT NULL,                         -- del VSX: "ZAND+SR"; '': non detto
  mag_max    REAL NOT NULL,                         -- la piu' luminosa
  mag_min    REAL,                                  -- NULL: non detta
  cadence_d  REAL NOT NULL CHECK (cadence_d > 0),   -- un'osservazione ogni tanti giorni
  series     INTEGER NOT NULL CHECK (series IN (0, 1)), -- 1: va seguita per ore
  period_d   REAL CHECK (period_d > 0),             -- NULL: non detto
  priority   INTEGER NOT NULL CHECK (priority IN (0, 1)),
  note       TEXT NOT NULL,                         -- cio' che l'AAVSO ne scrive, senza i collegamenti
  notice     TEXT,                                  -- "Alert Notice 639"
  notice_url TEXT,
  CHECK ((notice IS NULL) = (notice_url IS NULL))
) STRICT;

-- RILEVATO. I filtri chiesti da ogni campagna, con l'ultima osservazione di chiunque.
CREATE TABLE campaign_filters (
  campaign_id INTEGER NOT NULL REFERENCES campaigns (id) ON DELETE CASCADE,
  band        TEXT NOT NULL CHECK (band IN ('U', 'B', 'V', 'R', 'I')),
  last_at     TEXT,                                 -- NULL: mai osservata in quel filtro
  PRIMARY KEY (campaign_id, band)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Le supernove attive (`astrolog.research.supernovae`, ricerca.md), dalle pagine Bright
-- Supernova: anche chi nessuno ha classificato, se sta in una galassia. L'`id` non si riusa.
CREATE TABLE supernovae (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  designation TEXT NOT NULL UNIQUE CHECK (designation <> ''),  -- "2026ahvu": resta quando ha un tipo
  name        TEXT NOT NULL,                          -- "SN 2026ahvu", "AT 2026apjr"
  ra_deg      REAL NOT NULL CHECK (ra_deg >= 0 AND ra_deg < 360),
  dec_deg     REAL NOT NULL CHECK (dec_deg BETWEEN -90 AND 90),
  type        TEXT NOT NULL,                          -- "Ia-91T"; '': non classificata
  host        TEXT NOT NULL,                          -- la sua galassia; '': non si sa
  mag         REAL NOT NULL,                          -- l'ultima misurata da chiunque
  seen        TEXT NOT NULL,                          -- il giorno di quella misura
  peak_mag    REAL NOT NULL,                          -- la piu' luminosa misurata
  peak_day    TEXT NOT NULL CHECK (peak_day <= seen),
  other_names TEXT NOT NULL                           -- gli altri nomi, con la virgola
) STRICT;

-- RILEVATO. L'ultimo scaricamento di ogni elenco intero della Ricerca (`astrolog.research.lists`);
-- nessuna riga: mai chiesto, e il giro non scarica da solo.
CREATE TABLE research_lists (
  key          TEXT PRIMARY KEY CHECK (key IN ('binaries', 'exoplanets', 'variables', 'campaigns', 'supernovae')),
  attempted_at TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('ok', 'refused', 'limited', 'unreachable', 'bad_answer')),
  succeeded_at TEXT,
  rows         INTEGER NOT NULL DEFAULT 0,             -- righe nella copia, dopo
  next_at      TEXT NOT NULL
) STRICT, WITHOUT ROWID;

-- DICHIARATO. Il registro delle misure dell'utente (`astrolog.research.register`, ricerca-registro.md): gli
-- oggetti misurati, dai file che importa. Fuori dal backup: si rifa' dai file, che sono suoi.
CREATE TABLE register_objects (
  id   INTEGER PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('asteroid', 'comet', 'star')),
  name TEXT NOT NULL                                -- come lo scrive il primo file
) STRICT;

-- DICHIARATO. Ogni nome di un oggetto del registro. Uno ufficiale e' di un oggetto solo; quello
-- dell'osservatore no: un'altra notte lo da' a un altro.
CREATE TABLE register_names (
  key       TEXT NOT NULL CHECK (key <> ''),        -- `register.key_of`: maiuscolo, senza spazi
  object_id INTEGER NOT NULL REFERENCES register_objects (id) ON DELETE CASCADE,
  official  INTEGER NOT NULL CHECK (official IN (0, 1)),
  written   TEXT NOT NULL,
  PRIMARY KEY (key, object_id)
) STRICT, WITHOUT ROWID;
CREATE UNIQUE INDEX register_names_official ON register_names (key) WHERE official = 1;
CREATE INDEX register_names_object ON register_names (object_id);

-- DICHIARATO. Cio' che l'utente scrive di un oggetto del registro (`astrolog.research.objects`).
-- Per nome e non per oggetto: resta quando i file si tolgono e si rimettono, e va nel backup.
CREATE TABLE register_notes (
  key   TEXT PRIMARY KEY,                           -- nome ufficiale, o "nome stazione istante"
  note  TEXT NOT NULL,
  names TEXT NOT NULL,                              -- altre sigle, come le scrive l'utente
  watched   INTEGER NOT NULL DEFAULT 0 CHECK (watched IN (0, 1)),    -- da osservare
  priority  INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1)),   -- in cima a quelli
  archived  INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),   -- via dall'elenco
  uncounted INTEGER NOT NULL DEFAULT 0 CHECK (uncounted IN (0, 1)),  -- fuori dalle statistiche
  CHECK (note <> '' OR names <> '' OR watched + priority + archived + uncounted > 0)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. I file importati nel registro.
CREATE TABLE register_files (
  id          INTEGER PRIMARY KEY,
  name        TEXT NOT NULL,
  format      TEXT NOT NULL CHECK (format IN ('mpc80', 'ades_xml', 'ades_psv', 'aavso')),
  unread      INTEGER NOT NULL,                     -- righe che nessuno ha saputo leggere
  -- l'utente dice che l'AAVSO l'ha pubblicato: nessuno lo puo' chiedere
  published_at TEXT CHECK (published_at IS NULL OR format = 'aavso'),
  imported_at TEXT NOT NULL
) STRICT;

-- DICHIARATO. Le misure del registro: una sola per stazione, oggetto e istante (entro
-- `register.SAME`), anche se sta in piu' file. Cio' che dice sta in `register_sources`.
CREATE TABLE register_measures (
  id           INTEGER PRIMARY KEY,
  object_id    INTEGER NOT NULL REFERENCES register_objects (id) ON DELETE CASCADE,
  what         TEXT NOT NULL,                       -- 'place', o 'mag V': la luminosita' in un filtro
  station      TEXT NOT NULL,                       -- codice MPC, o quello dell'osservatore AAVSO
  at_utc       TEXT NOT NULL,                       -- del file piu' nuovo
  heliocentric INTEGER NOT NULL CHECK (heliocentric IN (0, 1)),  -- l'istante e' visto dal Sole
  -- cosa ne ha fatto l'ente (`astrolog.research.published`)
  state        TEXT NOT NULL DEFAULT 'provisional'
               CHECK (state IN ('provisional', 'confirmed', 'rejected')),
  published_in TEXT,                                -- "MPS 145016", una MPEC
  said         TEXT,                                -- le parole dell'ente, in inglese
  submission   TEXT,                                -- l'invio come lo chiama l'MPC; NULL: non detto
  state_at     TEXT,                                -- quando l'ente l'ha confermata o rifiutata
  unread       INTEGER NOT NULL DEFAULT 0 CHECK (unread IN (0, 1)),  -- l'utente non l'ha ancora vista
  unknown_at   TEXT,                                -- quando l'MPC, chiesto, non la conosceva
  -- di quale posto l'ha detto: se un file nuovo lo corregge, la misura e' da giudicare di nuovo
  said_ra_deg  REAL,
  said_dec_deg REAL,
  CHECK (state <> 'confirmed' OR published_in IS NOT NULL),
  CHECK ((said IS NULL) = (said_ra_deg IS NULL) AND (said IS NULL) = (said_dec_deg IS NULL))
) STRICT;
CREATE INDEX register_measures_object
  ON register_measures (object_id, what, station, heliocentric, at_utc);
CREATE INDEX register_measures_submission ON register_measures (submission)
  WHERE submission IS NOT NULL;
CREATE INDEX register_measures_station ON register_measures (station, at_utc);

-- DICHIARATO. Cio' che ogni file dice di una misura: vale il piu' nuovo; senza piu' nessuno la
-- misura se ne va.
CREATE TABLE register_sources (
  measure_id INTEGER NOT NULL REFERENCES register_measures (id) ON DELETE CASCADE,
  file_id    INTEGER NOT NULL REFERENCES register_files (id) ON DELETE CASCADE,
  at_utc     TEXT NOT NULL,                         -- come lo scrive il file
  own        TEXT,                                  -- come la chiamava l'osservatore, `register.key_of`
  ra_deg     REAL CHECK (ra_deg >= 0 AND ra_deg < 360),
  dec_deg    REAL CHECK (dec_deg BETWEEN -90 AND 90),
  mag        REAL,
  mag_err    REAL,
  fainter    INTEGER NOT NULL CHECK (fainter IN (0, 1)),         -- non vista: piu' debole di `mag`
  band       TEXT,
  raw        TEXT NOT NULL,                         -- la riga com'e' nel file
  PRIMARY KEY (measure_id, file_id),
  CHECK ((ra_deg IS NULL) = (dec_deg IS NULL)),
  CHECK (ra_deg IS NOT NULL OR mag IS NOT NULL)
) STRICT, WITHOUT ROWID;
CREATE INDEX register_sources_file ON register_sources (file_id);
CREATE INDEX register_sources_own ON register_sources (own) WHERE own IS NOT NULL;

-- RILEVATO. Dove l'orbita mette l'oggetto di una misura, visto dalla sua stazione a quell'istante
-- (`astrolog.research.residuals`, JPL Horizons). Vale finche' l'istante e' quello della misura.
CREATE TABLE register_orbits (
  measure_id INTEGER PRIMARY KEY REFERENCES register_measures (id) ON DELETE CASCADE,
  at_utc     TEXT NOT NULL,
  ra_deg     REAL NOT NULL,
  dec_deg    REAL NOT NULL,
  ra_rate    REAL NOT NULL,                         -- secondi d'arco all'ora, sul cielo
  dec_rate   REAL NOT NULL,
  ra_unsure  REAL,                                  -- secondi d'arco, 3 sigma; NULL: non detto
  dec_unsure REAL,
  altitude_deg REAL,                                -- sull'orizzonte della stazione, senza rifrazione; NULL: non ne ha
  read_at    TEXT NOT NULL
) STRICT;

-- RILEVATO. Quando di un oggetto si e' chiesto l'ultima volta, da una stazione: non piu' di una al
-- giorno, anche se il JPL non lo conosce.
CREATE TABLE register_orbit_asks (
  object_id INTEGER NOT NULL REFERENCES register_objects (id) ON DELETE CASCADE,
  station   TEXT NOT NULL,
  asked_at  TEXT NOT NULL,
  PRIMARY KEY (object_id, station)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Quanto un posto misurato dista da quelli degli altri osservatori negli stessi giorni, tutti dalla stessa
-- orbita (`astrolog.research.others`, ricerca-registro.md). Senza riga: mai confrontato.
CREATE TABLE register_others (
  measure_id INTEGER PRIMARY KEY REFERENCES register_measures (id) ON DELETE CASCADE,
  instant_utc TEXT NOT NULL,                        -- quando e dove era la misura confrontata: corretta, non vale piu'
  place_ra   REAL NOT NULL,
  place_dec  REAL NOT NULL,
  ra_arcsec  REAL,                                  -- sul cielo; NULL: gli altri sono troppo pochi
  dec_arcsec REAL,
  measures   INTEGER NOT NULL,                      -- quante misure degli altri
  stations   INTEGER NOT NULL,                      -- di quanti osservatori
  compared_at TEXT NOT NULL,
  CHECK ((ra_arcsec IS NULL) = (dec_arcsec IS NULL))
) STRICT;

-- RILEVATO. Quando si sono chieste l'ultima volta le misure di tutti di un oggetto.
CREATE TABLE register_other_asks (
  object_id INTEGER PRIMARY KEY REFERENCES register_objects (id) ON DELETE CASCADE,
  last_ask  TEXT NOT NULL
) STRICT;

-- RILEVATO. Dove sta ogni osservatorio, dal Minor Planet Center; quelli nello spazio non ci sono.
CREATE TABLE observatories (
  code          TEXT PRIMARY KEY,
  longitude_deg REAL NOT NULL,                      -- a est
  from_axis     REAL NOT NULL,                      -- raggi terrestri
  from_equator  REAL NOT NULL,                      -- a nord del suo piano
  read_at       TEXT NOT NULL
) STRICT, WITHOUT ROWID;

-- RILEVATO. L'orbita di un asteroide o di una cometa del registro, dal JPL SBDB
-- (`astrolog.research.elements`): elementi osculanti, eclittica e equinozio J2000, tempi in giorni giuliani TDB.
CREATE TABLE register_elements (
  object_id  INTEGER PRIMARY KEY REFERENCES register_objects (id) ON DELETE CASCADE,
  asked_at   TEXT NOT NULL,                         -- l'ultima domanda con una risposta, anche illeggibile
  known      INTEGER,                               -- 0: il JPL non la conosce; NULL: mai capita una risposta
  read_at    TEXT,                                  -- NULL: nessun elemento
  class      TEXT,                                  -- il codice del JPL: 'APO', 'MBA', 'JFc'
  hazardous  INTEGER,                               -- 1: potenzialmente pericoloso
  epoch_jd   REAL,
  q_au       REAL,
  e          REAL,
  incl_deg   REAL,
  node_deg   REAL,
  perihelion_arg_deg REAL,                                -- argomento del perielio
  perihelion_jd REAL,
  moid_au    REAL,                                  -- distanza minima fra la sua orbita e quella della Terra
  h          REAL,
  diameter_km REAL                                  -- misurato; NULL: mai
) STRICT;

-- RILEVATO. L'ultimo controllo di ogni ente sulle misure del registro.
CREATE TABLE register_checks (
  agency       TEXT PRIMARY KEY CHECK (agency IN ('mpc', 'jpl', 'mpecwatch', 'sbdb', 'others', 'mpec')),
  attempted_at TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('ok', 'refused', 'limited', 'unreachable', 'bad_answer')),
  succeeded_at TEXT,
  changed      INTEGER NOT NULL,                    -- misure confermate o rifiutate nell'ultimo giro
  next_at      TEXT NOT NULL
) STRICT, WITHOUT ROWID;

-- DICHIARATO. L'aspetto del report della Ricerca (`astrolog.research.report_template`), una riga sola. I vincoli
-- fermano anche il backup di un altro: niente che non sia un colore, un carattere noto, un PNG in base64.
CREATE TABLE report_template (
  id      INTEGER PRIMARY KEY CHECK (id = 1),
  title   TEXT NOT NULL CHECK (length(title) <= 120),
  heading TEXT NOT NULL CHECK (heading GLOB '#[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'),
  accent  TEXT NOT NULL CHECK (accent GLOB '#[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'),
  letters TEXT NOT NULL CHECK (letters IN ('outfit', 'jakarta', 'serif')),
  logo    TEXT CHECK (logo GLOB 'iVBORw0KGgo*' AND NOT logo GLOB '*[^A-Za-z0-9+/=]*'),  -- NULL: nessuno
  hidden  TEXT NOT NULL DEFAULT '' CHECK (NOT hidden GLOB '*[^a-z ]*')  -- le parti tolte, separate da uno spazio
) STRICT;

-- DICHIARATO. Le parole dell'utente per il report di un periodo e gli oggetti con una pagina loro
-- (`astrolog.research.report_issue`). Fuori dal modello, che si da' ad altri. Gli oggetti stanno per nome: un
-- registro rifatto cambia i loro id, e chi non c'e' piu' si salta.
CREATE TABLE report_issues (
  from_night TEXT NOT NULL,
  to_night   TEXT NOT NULL,
  station    TEXT NOT NULL,                         -- '': tutte
  words      TEXT NOT NULL CHECK (length(words) <= 2000),
  stars      TEXT NOT NULL CHECK (json_valid(stars)),  -- JSON: ["nome", ...]; []: quelli proposti
  PRIMARY KEY (from_night, to_night, station)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Gli anni letti da MPEC Watch (`astrolog.research.ranking`, ricerca-registro.md).
CREATE TABLE mpec_years (
  year       INTEGER PRIMARY KEY,
  updated_at TEXT,                                  -- quando la fonte ha contato; NULL: mai letto
  read_at    TEXT,
  tried_at   TEXT NOT NULL                          -- l'ultima domanda, andata bene o no
) STRICT;

-- RILEVATO. In quante MPEC compare ogni stazione in un anno, come le conta MPEC Watch.
CREATE TABLE mpec_stations (
  year    INTEGER NOT NULL REFERENCES mpec_years (year) ON DELETE CASCADE,
  code    TEXT NOT NULL,
  name    TEXT NOT NULL,
  country TEXT,                                     -- in inglese, come la fonte; NULL: non detto
  mpecs   INTEGER NOT NULL,
  PRIMARY KEY (year, code)
) STRICT, WITHOUT ROWID;

-- RILEVATO. NEO e comete delle prossime notti di un sito (`astrolog.research.moving`, ricerca.md), col
-- percorso calcolato dal Minor Planet Center. NEOCP: uso personale, mai fuori di qui. L'`id` resta a
-- ogni rilettura e non si riusa, perche' un piano salvato nomina l'oggetto con quello.
CREATE TABLE moving_targets (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  site_id      INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  kind         TEXT NOT NULL CHECK (kind IN ('neo', 'cometa')),    -- il `tipo` del blocco
  source       TEXT NOT NULL CHECK (source IN ('neocp', 'mpc')),   -- la `sorgente` del plugin
  name         TEXT NOT NULL CHECK (length(name) >= 3),            -- la sigla: "433", "29P", "2P/Encke"
  title        TEXT NOT NULL,                                      -- "29P/Schwassmann-Wachmann"
  sigma_arcsec REAL,             -- incertezza dell'orbita, una deviazione; NULL: l'MPC non la da'
  wanted       INTEGER CHECK (wanted IN (0, 1)),  -- l'MPC: altre misure sono utili; NULL: non lo dice
  path_json    TEXT NOT NULL CHECK (json_valid(path_json)),
    -- [UTC, AR e Dec in gradi, magnitudine, moto in "/min, una deviazione in "], per ora crescente
  UNIQUE (site_id, name)
) STRICT;

-- RILEVATO. L'ultimo scaricamento di NEO e comete, uno per sito; nessuna riga: mai chiesto.
CREATE TABLE moving_targets_fetch (
  site_id      INTEGER PRIMARY KEY REFERENCES sites (id) ON DELETE CASCADE,
  attempted_at TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('ok', 'refused', 'limited', 'unreachable', 'bad_answer')),
  succeeded_at TEXT,
  next_at      TEXT NOT NULL
) STRICT;

-- RILEVATO. Cio' che Sesame del CDS ha risposto per un nome che il catalogo non ha (passo 41.5:
-- lo scrive `spine/online_names.py` a ogni clic su «Cerca online», Da confermare lo legge). `key`
-- e' `online_names.key_of`; un guasto di rete non si scrive. `slug`: la voce del catalogo in cui
-- la risposta cade, che si propone al posto di un oggetto nuovo.
CREATE TABLE online_lookups (
  key       TEXT PRIMARY KEY,
  name      TEXT NOT NULL,                          -- come l'header lo scrive
  found     INTEGER NOT NULL CHECK (found IN (0, 1)),
  oname     TEXT,                                   -- il nome principale per Sesame
  ra_deg    REAL CHECK (ra_deg BETWEEN 0 AND 360),
  dec_deg   REAL CHECK (dec_deg BETWEEN -90 AND 90),
  type_code TEXT,
  resolver  TEXT CHECK (resolver IN ('simbad', 'ned', 'vizier')),
  slug      TEXT,
  asked_at  TEXT NOT NULL,
  CHECK ((found = 1) = (oname IS NOT NULL AND ra_deg IS NOT NULL AND dec_deg IS NOT NULL
                        AND resolver IS NOT NULL))
) STRICT;

-- DICHIARATO. Gli oggetti aggiunti (planner.md, "Oggetti aggiunti e fonti online"; la parola
-- dell'utente che accetta la risposta di Sesame in Da confermare). Fuori dal catalogo, con la fonte:
-- la chiave dell'app e' `added:` + `key` (`vocab/bodies.py`), e identify li riconosce per nome
-- senza cielo, col cielo se il centro cade nel campo.
CREATE TABLE added_objects (
  key       TEXT PRIMARY KEY,                       -- `online_names.key_of`
  name      TEXT NOT NULL,                          -- come l'header lo scrive: il nome a schermo
  oname     TEXT NOT NULL,                          -- il nome principale per Sesame
  ra_deg    REAL NOT NULL CHECK (ra_deg BETWEEN 0 AND 360),
  dec_deg   REAL NOT NULL CHECK (dec_deg BETWEEN -90 AND 90),
  type_code TEXT,
  resolver  TEXT NOT NULL CHECK (resolver IN ('simbad', 'ned', 'vizier')),
  added_at  TEXT NOT NULL
) STRICT;

-- RILEVATO. Il vento in quota tipico di un sito: i 101 percentili del vento a 700 hPa medio nelle ore di
-- ogni notte dell'ultimo anno, quante notti li hanno fatti e le coordinate del posto che hanno
-- misurato (`weather/climate.py`). Una riga per sito, rifatta una volta l'anno o se il sito si sposta.
CREATE TABLE weather_climate (
  site_id          INTEGER PRIMARY KEY REFERENCES sites (id) ON DELETE CASCADE,
  latitude         REAL NOT NULL,
  longitude        REAL NOT NULL,
  computed_at      TEXT NOT NULL,
  nights           INTEGER NOT NULL,
  percentiles_json TEXT NOT NULL
) STRICT;

-- RILEVATO. Il meteo di una notte, per sito (lo portano i servizi meteo, `astrolog.weather`,
-- contratto in `docs/domini/meteo.md`). Una riga per tipo -- la previsione o lo storico -- e per
-- fonte: un modello di Open-Meteo, Meteoblue, CAMS. Non sta su `nights`, che spazza le
-- notti senza frame: la notte di domani non ne ha ancora. Si tiene la serie ora per ora com'e'
-- arrivata; il riassunto c'e' per lo storico (verdetto, ore utili: lo leggono Notti e Statistiche,
-- anche delle notti senza frame) e per Meteoblue (il seeing medio della notte, Statistiche). La
-- previsione si legge da `weather_view`, che unisce le fonti.
CREATE TABLE weather_nights (
  site_id      INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  night_date   TEXT NOT NULL,                      -- YYYY-MM-DD nel fuso del sito, come `nights`
  -- 'day': il giorno civile della previsione, per il Sole
  kind         TEXT NOT NULL CHECK (kind IN ('forecast', 'observed', 'day')),
  source       TEXT NOT NULL,                      -- il modello o il servizio
  fetched_at   TEXT NOT NULL,
  hourly_json  TEXT NOT NULL,                      -- da mezzogiorno a mezzogiorno, ora per ora;
                                                   -- 'day': da mezzanotte a mezzanotte
  summary_json TEXT,
  PRIMARY KEY (site_id, night_date, kind, source)
) STRICT;

-- RILEVATO. Le notti della previsione pronte per la pagina (le riscrive `weather/view.py` dopo
-- ogni scrittura della previsione o del cielo, da `weather_nights` e dalla Luna). Per sito, notte
-- e modello: le ore con le fonti unite e il giudizio di ogni misura, e il riassunto (verdetto, ore
-- serene, misure in ordine, accordo dei modelli). Chi legge non calcola.
CREATE TABLE weather_view (
  site_id      INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  night_date   TEXT NOT NULL,
  model        TEXT NOT NULL,
  fetched_at   TEXT NOT NULL,                      -- quando e' arrivata la previsione del modello
  hours_json   TEXT NOT NULL,
  summary_json TEXT NOT NULL,
  PRIMARY KEY (site_id, night_date, model)
) STRICT;

-- RILEVATO. I giorni della previsione per chi riprende il Sole, come `weather_view` per le notti
-- (`weather/day_view.py`): le ore dall'alba al tramonto giudicate, le ore buone, il seeing migliore.
CREATE TABLE weather_day_view (
  site_id      INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  day_date     TEXT NOT NULL,                      -- YYYY-MM-DD nel fuso del sito
  model        TEXT NOT NULL,
  over_at      TEXT NOT NULL,                      -- UTC: il tramonto, o la fine del giorno
  hours_json   TEXT NOT NULL,
  summary_json TEXT NOT NULL,
  PRIMARY KEY (site_id, day_date, model)
) STRICT;

-- RILEVATO. Il calendario della Luna del sito predefinito, questo mese e il prossimo (lo riscrive
-- `spine/moon_calendar.py` dal giro in background quando manca un mese o il sito si e' spostato;
-- il cambio della regola della Luna riscrive le stesse notti, cielo compreso). Chi legge non
-- calcola.
CREATE TABLE moon_nights (
  site_id          INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  night_date       TEXT NOT NULL,                  -- YYYY-MM-DD nel fuso del sito
  latitude         REAL NOT NULL,                  -- dove e' stato calcolato: un sito spostato si rifa'
  longitude        REAL NOT NULL,
  phase_key        TEXT NOT NULL,
  illumination_pct INTEGER NOT NULL,
  dark_s           INTEGER NOT NULL,               -- buio astronomico della notte
  moonless_dark_s  INTEGER NOT NULL,               -- di quel buio, con la Luna sotto la soglia
                                                   -- d'altezza della regola (Impostazioni)
  event            TEXT CHECK (event IN ('new', 'full')),
  event_at         TEXT,                           -- l'istante della fase, nel fuso del sito
  -- il Sole sotto la linea di alba e tramonto (-0,833 gradi, USNO), nel fuso del sito: il tema
  -- Automatico. Notte polare: i bordi della notte; Sole di mezzanotte: tutti e due NULL
  sun_down_from    TEXT,
  sun_down_until   TEXT,
  -- il gradino sulla regola della Luna delle Impostazioni (di fabbrica ING 25/65): larga, al
  -- limite, solo stretta
  moon_level       TEXT NOT NULL CHECK (moon_level IN ('go', 'marginal', 'nogo')),
  -- versione, fuso, regola della Luna: un'altra la riscrive (`moon_calendar.basis_of`)
  basis            TEXT NOT NULL,
  CHECK ((sun_down_from IS NULL) = (sun_down_until IS NULL)),
  PRIMARY KEY (site_id, night_date)
) STRICT;

-- RILEVATO. Il cielo di stanotte e della notte dopo dal sito predefinito, pronto per Stanotte (lo
-- riscrive `api/tonight_sky.py` all'avvio, dal giro in background quando manca una notte o il sito
-- si e' spostato, e subito quando cambiano i siti o la regola della Luna). Chi legge non calcola
-- (#96): Sole, Luna e pianeti di una notte costano piu' di un secondo su un NAS.
CREATE TABLE tonight_sky (
  site_id    INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  night_date TEXT NOT NULL,                        -- YYYY-MM-DD nel fuso del sito
  latitude   REAL NOT NULL,                        -- dove e' stato calcolato: un sito spostato si rifa'
  longitude  REAL NOT NULL,
  timezone   TEXT NOT NULL,
  sky_json   TEXT NOT NULL,                        -- la risposta di GET /tonight senza sito e meteo
  dome_json  TEXT NOT NULL,                        -- la cupola: giri del cielo e corpi (GET /sky/night)
  PRIMARY KEY (site_id, night_date)
) STRICT;

-- RILEVATO. Una notte: da mezzogiorno a mezzogiorno nel fuso del sito. Due siti, stessa data: due notti.
-- Porta i dati irripetibili (meteo, Luna, ore di buio) nelle caselle che li aggiungono.
CREATE TABLE nights (
  id          INTEGER PRIMARY KEY,
  site_id     INTEGER NOT NULL REFERENCES sites (id),
  night_date  TEXT NOT NULL,                       -- YYYY-MM-DD nel fuso del sito
  site_source TEXT NOT NULL DEFAULT 'detected' CHECK (site_source IN ('detected', 'declared')),
  -- il fuso col quale `group` l'ha tagliata: diverso da quello del sito, la dichiarata vuota cade
  cut_tz      TEXT,
  created_at  TEXT NOT NULL,
  UNIQUE (site_id, night_date)
) STRICT;
-- L'ordine della pagina delle Notti: senza, conta tutte le notti e le ordina prima del `LIMIT`.
CREATE INDEX nights_date ON nights (night_date DESC, id DESC);

-- RILEVATO. La Luna e il buio di ogni notte dell'archivio, pronti per Notti (li scrive
-- `spine/night_moons.py` a fine `group`, dalla porta del cielo che segue siti, backup e regola
-- della Luna, e all'avvio per le righe di una formula vecchia). Chi legge non calcola: a ogni GET
-- costavano ~7 ms a notte. La Luna e' quella della mezzanotte nel fuso del sito, non del calendario.
CREATE TABLE night_moons (
  night_id         INTEGER PRIMARY KEY REFERENCES nights (id) ON DELETE CASCADE,
  version          INTEGER NOT NULL,               -- la versione del calcolo: un'altra la riscrive
  -- come e' stata calcolata: un sito spostato o una regola cambiata la rifanno
  night_date       TEXT NOT NULL,
  latitude         REAL NOT NULL,
  longitude        REAL NOT NULL,
  timezone         TEXT,
  floor_deg        REAL NOT NULL,                  -- l'altezza della Luna della regola (Impostazioni)
  -- NULL senza fuso valido o fuori dalla DE421 (ADR 0046): la notte tace sulla Luna
  phase_key        TEXT,
  illumination_pct INTEGER,
  dark_s           INTEGER,                        -- buio astronomico della notte
  moonless_dark_s  INTEGER,                        -- di quel buio, con la Luna sotto `floor_deg`
  CHECK ((phase_key IS NULL) = (illumination_pct IS NULL)),
  CHECK ((dark_s IS NULL) = (moonless_dark_s IS NULL))
) STRICT;

-- RILEVATO. Una sessione: oggetto x notte x setup (la scrive `spine/group.py` dai frame, una per
-- ogni terna distinta di `frames`, e toglie quelle rimaste senza frame). Chi legge non calcola.
CREATE TABLE sessions (
  id        INTEGER PRIMARY KEY,
  night_id  INTEGER NOT NULL REFERENCES nights (id) ON DELETE CASCADE,
  -- L'oggetto se ne va (la spazzata di `identify` toglie quelli rimasti a zero frame) e la
  -- sessione va con lui, per la stessa ragione del setup qui sotto. Non porta via un frame
  -- a nessuno: un oggetto arriva a zero frame solo perche' `identify` glieli ha appena
  -- staccati tutti, e `group` -- che gira dopo, sempre, perche' `invalidate` li rimette in
  -- coda insieme -- stacca comunque notte e sessione da quegli stessi frame in apertura di
  -- corsa. Senza, premere Applica su un archivio gia' raggruppato moriva col database in
  -- faccia. Il perche' per l'utente sta nel contratto della spina.
  object_id INTEGER NOT NULL REFERENCES objects (id) ON DELETE CASCADE,
  -- Il setup se ne va (due grafie unite in Da confermare) e la sessione va con lui: e'
  -- un derivato, e `group` la rifa' al giro dopo. Senza, l'unione falliva col database in
  -- faccia -- misurato, `FOREIGN KEY constraint failed`.
  rig_id    INTEGER REFERENCES rigs (id) ON DELETE CASCADE  -- vuoto: non si e' saputo
) STRICT;

-- La chiave della sessione. E' un indice su un'espressione e non un `UNIQUE` di colonne perche'
-- in SQLite due NULL non contendono: con `rig_id` vuoto -- un frame il cui setup non si sa --
-- la stessa notte e lo stesso oggetto avrebbero potuto aprire due sessioni identiche.
CREATE UNIQUE INDEX sessions_key ON sessions (night_id, object_id, COALESCE(rig_id, -1));

-- RILEVATO. Quanto e' servito ogni strumento, setup e filtro (si riscrive intero a fine giro di
-- ogni stadio che cambia i frame, `spine/gear_usage.py`, e la pagina Attrezzatura lo legge e
-- basta). `subject_id` e' l'id della riga di `instruments`, `rigs` o `filters`: niente chiave
-- esterna, perche' punta a tre tabelle, e chi legge parte da quelle -- una riga orfana non si
-- vede. NULL nei tre conteggi vuol dire "l'app non puo' saperlo", non zero; una riga che
-- manca vuol dire "non ancora contato" (uno strumento nato a meta' giro), che e' un'altra cosa.
-- La pagina mostra solo le ore (Marco, 24/10/2026): i frame servono ai gesti, Unisci ed Elimina.
CREATE TABLE gear_usage (
  subject         TEXT NOT NULL CHECK (subject IN ('instrument', 'rig', 'filter')),
  subject_id      INTEGER NOT NULL,
  frames          INTEGER,
  integration_s   REAL,
  untimed         INTEGER,
  scale_arcsec_px REAL,                            -- solo i setup: la mediana del cielo misurato
  width_deg       REAL,
  height_deg      REAL,
  -- la barra delle ore sul piu' usato del gruppo (setup, filtri, strumenti per genere), 3-100;
  -- NULL senza ore note. La riscrive `gear_usage.write_bars` dopo ogni scrittura dell'uso
  bar_pct         REAL,
  -- solo i setup col cielo misurato: il loro campo e la Luna piena sulla cornice del confronto,
  -- in percento (`rig_card.field_boxes`); li riscrive `gear_usage.write_fields` con l'uso
  field_w_pct     REAL,
  field_h_pct     REAL,
  moon_width_pct  REAL,
  -- l'ordine dei setup, dal piu' usato; strumenti per tipo e nome, filtri per banda (inventory)
  position        INTEGER,
  PRIMARY KEY (subject, subject_id),
  CHECK ((subject = 'rig') = (position IS NOT NULL))
) STRICT;

-- RILEVATO. Le parti di un setup: cio' che i suoi frame dicono di aver usato oltre a ottica e camera
-- (lo riscrive `spine/gear_usage.py` insieme a `gear_usage`, la pagina lo legge e
-- basta). `piece_id` e' la riga di `instruments`, o di `filters` per `filter`; il programma di
-- ripresa non e' uno strumento e sta in `software`. Il nome non si copia: lo da' lo strumento, cosi' una
-- rinomina si legge subito. Piu' strumenti dello stesso genere stanno tutti, dal piu' usato.
CREATE TABLE rig_parts (
  rig_id   INTEGER NOT NULL REFERENCES rigs (id) ON DELETE CASCADE,
  kind     TEXT NOT NULL CHECK (kind IN
             ('mount', 'filter_wheel', 'focuser', 'guide_camera', 'reducer', 'guide_scope',
              'oag', 'spacer', 'software', 'filter')),
  piece_id INTEGER,
  software TEXT,
  frames   INTEGER NOT NULL,
  -- La parte l'hai scelta tu sul setup; una scelta che nessun frame porta ancora ha zero frame.
  chosen   INTEGER NOT NULL DEFAULT 0 CHECK (chosen IN (0, 1)),
  position INTEGER NOT NULL,                       -- l'ordine della scheda: genere, poi uso
  -- solo i filtri: la loro fetta dell'anello, in percento dei frame coi filtri del setup
  ring_from REAL,
  ring_to   REAL,
  PRIMARY KEY (rig_id, position),
  CHECK ((kind = 'software') = (piece_id IS NULL) AND (kind = 'software') = (software IS NOT NULL))
) STRICT;

-- RILEVATO. I distanziali di un setup (dalle dichiarazioni `spacer:<nome>` del setup, che
-- seguono rinomina e unione): nessun frame li porta, le loro ore sono quelle dei setup. Lo
-- riscrive `spine/rigs.write_spacers` prima di contare.
CREATE TABLE rig_spacers (
  rig_id   INTEGER NOT NULL REFERENCES rigs (id) ON DELETE CASCADE,
  piece_id INTEGER NOT NULL REFERENCES instruments (id) ON DELETE CASCADE,
  PRIMARY KEY (rig_id, piece_id)
) STRICT;

-- RILEVATO. I conti dalle schede (ADR 0021): del setup (rapporto focale, campionamento, campo, copertura,
-- guida, backfocus, carico) e dello strumento (Dawes, sensore). Lo riscrive intero
-- `spine/gear_numbers.write` dopo ogni scrittura di schede o parti; la pagina lo legge e basta.
CREATE TABLE gear_numbers (
  subject      TEXT NOT NULL CHECK (subject IN ('instrument', 'rig')),
  subject_id   INTEGER NOT NULL,
  numbers_json TEXT NOT NULL,
  PRIMARY KEY (subject, subject_id)
) STRICT;

-- RILEVATO. I candidati del cielo per la scheda di un oggetto in dubbio, o di frame detti "non e' un oggetto"
-- (li scrive `spine/object_candidates.py`, che dice quando; Da confermare li legge).
-- `object_key` e' la chiave stabile della scheda, perche' la riga dell'oggetto puo' non esserci
-- piu'. `rank` e' l'ordine, dal piu' probabile; `in_frame` NULL quando il cielo non porta lati o
-- rotazione.
CREATE TABLE object_candidates (
  object_key  TEXT NOT NULL,
  rank        INTEGER NOT NULL,
  slug        TEXT NOT NULL,
  name        TEXT NOT NULL,
  common_name TEXT,
  in_frame    INTEGER CHECK (in_frame IN (0, 1)),
  -- chi lo propone: il cielo, il nome dei file di un gruppo senza nome (ADR 0026), o un nome che
  -- vuol dire piu' oggetti e che il cielo non scioglie (`Abell 31`, catalogo.md)
  source      TEXT NOT NULL CHECK (source IN ('sky', 'file_name', 'name')),
  PRIMARY KEY (object_key, rank)
) STRICT;

-- RILEVATO. Le cartelle della domanda sul tipo di file, coi frame senza tipo che contano (le scrive
-- `spine/typeless_folders.py`, che dice quando; Da confermare le legge). La risposta non sta qui:
-- e' una dichiarazione, e si legge dalla sua casa. `position` e' l'ordine della pagina.
CREATE TABLE typeless_folders (
  key      TEXT PRIMARY KEY,
  root     TEXT NOT NULL,
  sub      TEXT NOT NULL,
  frames   INTEGER NOT NULL,
  -- le prove della domanda: le notti (JSON, in ordine) e la durata, coi frame che non la dicono
  nights        TEXT NOT NULL DEFAULT '[]',
  integration_s REAL NOT NULL DEFAULT 0,
  untimed       INTEGER NOT NULL DEFAULT 0,
  position INTEGER NOT NULL
) STRICT;

-- ============================================================ IL CATALOGO
-- Derivato al 100%: si ricarica dal file impacchettato (`catalog/data/catalogo-*.json`) e
-- non si modifica mai da qui. Sta nel database e non solo nel file perche' `identify` deve
-- poter chiedere "cosa c'e' in questo pezzo di cielo" con una query, non leggendo tutte le
-- voci a ogni frame.

-- RILEVATO. Una voce di catalogo: un oggetto reale con almeno una designazione e un cielo.
-- L'identita' e' lo `slug`, non un numero di riga: gli id si rinumererebbero a ogni
-- ricostruzione del catalogo, lo slug no. I campi sono i 19 decisi in
-- `docs/domini/catalogo.md`; NULL vuol dire "non si sa", e per molti oggetti e' la verita'
-- (una nebulosa oscura non ha magnitudine, una stella non ha dimensione).
CREATE TABLE catalog_entries (
  slug               TEXT PRIMARY KEY,
  name               TEXT NOT NULL,             -- la sigla principale, come si scrive
  common_name        TEXT,                      -- il nome che l'utente legge, in inglese
  ra_deg             REAL NOT NULL CHECK (ra_deg BETWEEN 0 AND 360),
  dec_deg            REAL NOT NULL CHECK (dec_deg BETWEEN -90 AND 90),
  -- Il versore: le stesse coordinate in cartesiane sulla sfera unitaria. Serve alla ricerca
  -- per cono: un cerchio sul cielo diventa un riquadro su x, y, z -- che un indice sa fare --
  -- e il wraparound dell'ascensione retta a 0/360 sparisce, invece di essere un caso da
  -- ricordarsi. La distanza vera si controlla dopo, sul prodotto scalare.
  x                  REAL NOT NULL,
  y                  REAL NOT NULL,
  z                  REAL NOT NULL,
  constellation      TEXT NOT NULL,             -- codice IAU a tre lettere
  type_code          TEXT NOT NULL,             -- i 22 codici nostri (GALAXY, CLUSTER_NEBULA...)
  kinds_json         TEXT,                      -- le famiglie d'uso, per i filtri
  size_major_arcmin  REAL,
  size_minor_arcmin  REAL,
  position_angle_deg REAL,                      -- dove manca, si disegna un cerchio
  magnitude          REAL,
  magnitude_band     TEXT CHECK (magnitude_band IN ('V', 'B')),
  surface_brightness REAL,
  distance_ly        REAL,
  opacity            REAL,                      -- solo le nebulose oscure: la loro "luminosita'"
  candidate          INTEGER NOT NULL DEFAULT 0 CHECK (candidate IN (0, 1)), -- scoperta che nessuno spettro conferma
  src_json           TEXT,                      -- da dove viene ogni valore
  -- quanto e' grande davvero: distanza per dimensione maggiore, due cifre (catalog/load.py)
  extent_ly          REAL CHECK (extent_ly > 0),
  -- la distanza in parsec alla decina, vuota da un milione di anni luce (catalog/load.py)
  distance_pc        REAL,
  -- la dimensione maggiore contro la Luna piena: piu' grande (con le Lune intere), come, meno
  moon_compare       TEXT CHECK (moon_compare IN ('more', 'like', 'less')),
  moon_count         INTEGER CHECK (moon_count >= 1),
  CHECK ((moon_count IS NOT NULL) = (moon_compare IS 'more')),
  CHECK ((magnitude IS NULL) = (magnitude_band IS NULL))
) STRICT;
-- La ricerca per cono: si filtra il riquadro sui tre assi, poi si misura davvero.
CREATE INDEX catalog_entries_x ON catalog_entries (x);

-- RILEVATO. Le designazioni di una voce: `M 31` e `NGC 224` sono la stessa cosa, e la prima e' la
-- principale. E' qui che un nome scritto nell'header trova il suo oggetto, ed e' il motivo
-- per cui le ore non si sparpagliano fra le sigle.
CREATE TABLE catalog_names (
  catalog     TEXT NOT NULL,                    -- `M`, `NGC`, `Abell`...
  designation TEXT NOT NULL,                    -- `31`, `224`, `1136`...
  -- La chiave con cui si cerca: `NGC|224`, scritta al caricamento. Normalizzare le colonne
  -- dentro la query (UPPER, REPLACE) costringerebbe a leggere ogni riga a ogni
  -- ricerca, e `identify` ne fara' una per frame.
  key         TEXT NOT NULL,
  slug        TEXT NOT NULL REFERENCES catalog_entries (slug) ON DELETE CASCADE,
  is_primary  INTEGER NOT NULL DEFAULT 0 CHECK (is_primary IN (0, 1)),
  PRIMARY KEY (catalog, designation)
) STRICT;
CREATE INDEX catalog_names_slug ON catalog_names (slug);
-- UNIQUE e non un indice qualunque: due sigle che si riducono alla stessa chiave renderebbero
-- ambigua la ricerca, e chi carica le ha gia' tolte. Qui lo si fa dire alla macchina.
CREATE UNIQUE INDEX catalog_names_key ON catalog_names (key);
CREATE UNIQUE INDEX catalog_names_one_primary ON catalog_names (slug) WHERE is_primary = 1;

-- RILEVATO. Come una voce si scrive sulla foto del cielo (carta.md, "Cosa c'e' qui"; `catalog/sky_labels.py`):
-- il gruppo della legenda, la sigla di quel gruppo, e quanti gradi la separano dalla piu' vicina dello
-- stesso gruppo che le sta davanti per grandezza e luce. Si vede quando quei gradi bastano a una scritta.
CREATE TABLE catalog_labels (
  slug        TEXT PRIMARY KEY REFERENCES catalog_entries (slug) ON DELETE CASCADE,
  sky_group   TEXT NOT NULL CHECK (sky_group IN
              ('messier', 'ngc', 'ic', 'sharpless', 'lbn', 'vdb', 'dark', 'recent', 'other')),
  label       TEXT NOT NULL,
  spacing_deg REAL NOT NULL CHECK (spacing_deg BETWEEN 0 AND 180)
) STRICT;

-- RILEVATO. Quale catalogo e' caricato adesso. Una riga sola: serve a sapere se il file impacchettato
-- e' cambiato (aggiornamento dell'app) e le tabelle vanno rifatte.
CREATE TABLE catalog_version (
  id        INTEGER PRIMARY KEY CHECK (id = 1),
  version   TEXT NOT NULL,
  entries   INTEGER NOT NULL,
  loaded_at TEXT NOT NULL
) STRICT;

-- ============================================================ PIPELINE NUOVA (ADR 0030)
-- Accanto alla vecchia finche' la sostituisce. Commenti: regola di tools/commenti.py.

-- RILEVATO. Ricevuta di ogni scansione; id = tempo della radice (scan.MOVED): il gesto apre un
-- segnaposto per cartella, la scansione lo sostituisce con una riga nuova. Aperta: ended_at NULL.
CREATE TABLE pipeline_scans (
  id         INTEGER PRIMARY KEY,
  root_id    INTEGER NOT NULL REFERENCES pipeline_roots (id),
  -- id del primo segnaposto del gesto dell'utente (anche se poi sostituito); NULL: giro di
  -- Behind, fuori dalla storia
  gesture    INTEGER,
  scanned_at TEXT NOT NULL,
  -- 0: radice muta, nessun giudizio; NULL: segnaposto, cartella non ancora letta
  reachable  INTEGER CHECK (reachable IN (0, 1)),
  -- 1: sotto la radice un altro disco (stessa lettera, rimontaggio): giudicato lo stesso, si dice
  volume_changed INTEGER NOT NULL CHECK (volume_changed IN (0, 1)),
  -- new e gone contano anche gli spostati: le coppie stanno in pipeline_moves
  new        INTEGER NOT NULL CHECK (new >= 0),
  changed    INTEGER NOT NULL CHECK (changed >= 0),
  reread     INTEGER NOT NULL CHECK (reread >= 0),  -- uguali, lettura fallita l'ultima volta
  -- uguali; la ricevuta toglie gli scartati per motivo e i non letti: restano quelli col frame
  unchanged  INTEGER NOT NULL CHECK (unchanged >= 0),
  gone       INTEGER NOT NULL CHECK (gone >= 0),
  -- letti e saltati, per motivo: {"rewritten": 3, ...}; il totale si somma
  skipped    TEXT NOT NULL CHECK (json_valid(skipped) AND json_type(skipped) = 'object'),
  -- chiavi che il programma del file non scrive (dell'utente, o nuove): {"MYNOTE": 2, ...}
  -- solo le piu' frequenti (scan.UNKNOWN_KEPT); quante altre in unknown_more
  unknown_keys TEXT NOT NULL CHECK (json_valid(unknown_keys) AND json_type(unknown_keys) = 'object'),
  -- oltre il tetto in memoria (scan.UNKNOWN_TRACKED): chiavi fra le prime contate, "almeno"
  unknown_more INTEGER NOT NULL CHECK (unknown_more >= 0),
  -- fuori, primi percorsi (changes.LEFT_OUT_KEPT): {hidden, online_only, unreachable,
  -- unlooked}; quanti altri per lista in left_out_more; NULL radice muta
  left_out   TEXT CHECK (json_valid(left_out) AND json_type(left_out) = 'object'),
  left_out_more TEXT CHECK (json_valid(left_out_more) AND json_type(left_out_more) = 'object'),
  -- file che non sono FITS, per estensione: {".cr2": 240, ...}; perche' una cartella di soli
  -- RAW non sembri vuota; le piu' frequenti (changes.LEFT_OUT_KEPT); NULL radice muta
  not_fits   TEXT CHECK (json_valid(not_fits) AND json_type(not_fits) = 'object'),
  finished   INTEGER NOT NULL CHECK (finished IN (0, 1)),  -- 0: fermata, il giro dopo rifa'
  -- la ricevuta dell'utente (pipeline/reading.close); NULL in un giro di Behind
  ended_at   TEXT,
  status     TEXT CHECK (status IN ('ok', 'stopped', 'aborted', 'error')),
  reason     TEXT,                                 -- codice chiuso, se stopped/aborted/error
  found      INTEGER NOT NULL DEFAULT 0 CHECK (found >= 0),  -- file FITS visti, online compresi
  born       INTEGER NOT NULL DEFAULT 0 CHECK (born >= 0),   -- frame entrati in archivio ora
  -- riletti dove tenevano gia' il loro frame: "gia' in archivio" e' unchanged + same
  same       INTEGER NOT NULL DEFAULT 0 CHECK (same >= 0),
  duplicates INTEGER NOT NULL DEFAULT 0 CHECK (duplicates >= 0),  -- file di un frame gia' qui
  errors     INTEGER NOT NULL DEFAULT 0 CHECK (errors >= 0),      -- file non letti
  online_only INTEGER NOT NULL DEFAULT 0 CHECK (online_only >= 0),
  -- fuori per motivo, stato della cartella (non solo i letti ora, come skipped): {"calibration": 4}
  skipped_by_reason TEXT NOT NULL DEFAULT '{}'
    CHECK (json_valid(skipped_by_reason) AND json_type(skipped_by_reason) = 'object'),
  -- i file non letti col codice; resta solo sull'ultima di ogni radice e sull'ultima ok
  errors_detail TEXT CHECK (json_valid(errors_detail) AND json_type(errors_detail) = 'array'),
  CHECK (reachable IS NOT NULL OR left_out IS NULL),
  CHECK (reachable IS NULL OR (reachable = 1) = (left_out IS NOT NULL)),
  CHECK ((left_out IS NULL) = (left_out_more IS NULL)),
  CHECK ((left_out IS NULL) = (not_fits IS NULL)),
  CHECK (gesture IS NOT NULL OR status IS NULL),
  CHECK ((ended_at IS NULL) = (status IS NULL))
) STRICT;
CREATE INDEX pipeline_scans_gesture ON pipeline_scans (gesture) WHERE gesture IS NOT NULL;

-- RILEVATO. Frame (camera, inizio con frazione di secondo, dimensioni, durata: ADR 0030); senza
-- file si toglie, sparito tiene la sua. Risposte alla chiave (nome, impronta...), mai a un id.
CREATE TABLE pipeline_frames (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- mai un id riusato: e' anche frames.id
  fingerprint TEXT NOT NULL UNIQUE,
  created_at  TEXT NOT NULL,
  -- scheda della posa: il file presente visto per primo, .fz solo senza semplice; la scrive
  -- la scansione (pipeline/frame_card.py). NULL: nessun file con scheda
  card_file_id INTEGER REFERENCES pipeline_files (id) ON DELETE SET NULL
) STRICT;
CREATE INDEX pipeline_frames_card ON pipeline_frames (card_file_id);  -- DELETE di un file

-- RILEVATO. File: size e data dell'ultima lettura (fermata: si rilegge). Due file, stesso frame:
-- doppione.
CREATE TABLE pipeline_files (
  id           INTEGER PRIMARY KEY,
  root_id      INTEGER NOT NULL REFERENCES pipeline_roots (id),
  rel_path     TEXT NOT NULL,     -- con `/`: regge cambio di sistema
  size         INTEGER NOT NULL CHECK (size >= 0),
  mtime_ns     INTEGER NOT NULL,  -- confrontata al ms: NAS rimontato tronca il resto
  state        TEXT NOT NULL CHECK (state IN ('present', 'gone')),
  seen_scan_id INTEGER NOT NULL REFERENCES pipeline_scans (id),  -- ultima che l'ha visto presente
  -- NULL: non letto come frame. Sparito lo tiene: cosi' si riconosce lo spostato.
  frame_id     INTEGER REFERENCES pipeline_frames (id),
  -- letto e saltato, col motivo; unreadable, incomplete e fault passeggeri: si rilegge; broken no
  skip_reason  TEXT CHECK (
    skip_reason IN ('not_supported', 'rewritten', 'unreadable', 'incomplete', 'broken', 'fault')
  ),
  -- arrivato dopo l'ultima volta che lo sparito era presente: spostato, anche dopo fermate
  arrived_scan_id INTEGER NOT NULL REFERENCES pipeline_scans (id),
  gone_scan_id    INTEGER REFERENCES pipeline_scans (id),  -- quella che l'ha visto sparire
  -- la sottocartella del file, '' alla radice: con `root_key` fa la chiave della cartella
  rel_dir TEXT GENERATED ALWAYS AS
    (trim(rtrim(rel_path, replace(rel_path, '/', '')), '/')) VIRTUAL,
  -- passeggeri e rovinati tengono il frame letto prima: i primi finche' si rilegge, i rovinati
  -- finche' il file cambia
  CHECK (
    frame_id IS NULL OR skip_reason IS NULL
    OR skip_reason IN ('unreadable', 'incomplete', 'fault', 'broken')
  ),
  CHECK ((state = 'gone') = (gone_scan_id IS NOT NULL))
) STRICT;
-- un presente per percorso; sparito resta accanto a un file nuovo con lo stesso nome (storia)
CREATE UNIQUE INDEX pipeline_files_present ON pipeline_files (root_id, rel_path)
  WHERE state = 'present';
CREATE INDEX pipeline_files_path ON pipeline_files (root_id, rel_path);
CREATE INDEX pipeline_files_frame ON pipeline_files (root_id, frame_id);  -- spostati e doppioni
-- il file di un frame nella serie delle misure: senza, una scansione intera per frame
CREATE INDEX pipeline_files_of_frame ON pipeline_files (frame_id);
-- i file di una cartella risposta: i trigger delle risposte e `spine/frame_folder.py`
CREATE INDEX pipeline_files_dir ON pipeline_files (root_id, rel_dir);
-- Il segno `frames.asks_type` (regola: `frame_waits`) quando cambia il file di un frame; la
-- scansione riscrive `seen_scan_id` a ogni giro, e non tocca la regola.
CREATE TRIGGER asks_type_file_in AFTER INSERT ON pipeline_files BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = NEW.frame_id)
  WHERE id = NEW.frame_id; END;
CREATE TRIGGER asks_type_file_moved AFTER UPDATE ON pipeline_files
  WHEN NEW.frame_id IS NOT OLD.frame_id OR NEW.root_id IS NOT OLD.root_id
    OR NEW.rel_path IS NOT OLD.rel_path OR NEW.state IS NOT OLD.state BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = frames.id)
  WHERE id IN (NEW.frame_id, OLD.frame_id); END;
CREATE TRIGGER asks_type_file_out AFTER DELETE ON pipeline_files BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = OLD.frame_id)
  WHERE id = OLD.frame_id; END;

-- RILEVATO. Frame di una cartella per GET /folders: file presenti con frame in `frames` (dark
-- no). La scrivono i trigger sotto, a ogni file o frame che cambia: la lettura non conta (#16).
CREATE TABLE root_frames (
  root_id INTEGER PRIMARY KEY REFERENCES pipeline_roots (id) ON DELETE CASCADE,
  frames  INTEGER NOT NULL CHECK (frames >= 0)
) STRICT;
CREATE TRIGGER root_frames_root_in AFTER INSERT ON pipeline_roots BEGIN
  INSERT INTO root_frames (root_id, frames) VALUES (NEW.id, 0); END;
CREATE TRIGGER root_frames_file_in AFTER INSERT ON pipeline_files
  WHEN NEW.state = 'present' AND NEW.frame_id IN (SELECT id FROM frames) BEGIN
  UPDATE root_frames SET frames = frames + 1 WHERE root_id = NEW.root_id; END;
CREATE TRIGGER root_frames_file_out AFTER DELETE ON pipeline_files
  WHEN OLD.state = 'present' AND OLD.frame_id IN (SELECT id FROM frames) BEGIN
  UPDATE root_frames SET frames = frames - 1 WHERE root_id = OLD.root_id; END;
CREATE TRIGGER root_frames_file_moved AFTER UPDATE OF state, frame_id, root_id ON pipeline_files
  WHEN NEW.state IS NOT OLD.state OR NEW.frame_id IS NOT OLD.frame_id
    OR NEW.root_id IS NOT OLD.root_id BEGIN
  UPDATE root_frames SET frames = frames - 1 WHERE root_id = OLD.root_id
    AND OLD.state = 'present' AND OLD.frame_id IN (SELECT id FROM frames);
  UPDATE root_frames SET frames = frames + 1 WHERE root_id = NEW.root_id
    AND NEW.state = 'present' AND NEW.frame_id IN (SELECT id FROM frames); END;
CREATE TRIGGER root_frames_frame_in AFTER INSERT ON frames BEGIN
  UPDATE root_frames SET frames = frames + (SELECT COUNT(*) FROM pipeline_files p
    WHERE p.frame_id = NEW.id AND p.state = 'present' AND p.root_id = root_frames.root_id)
  WHERE root_id IN (SELECT root_id FROM pipeline_files WHERE frame_id = NEW.id); END;
CREATE TRIGGER root_frames_frame_out AFTER DELETE ON frames BEGIN
  UPDATE root_frames SET frames = frames - (SELECT COUNT(*) FROM pipeline_files p
    WHERE p.frame_id = OLD.id AND p.state = 'present' AND p.root_id = root_frames.root_id)
  WHERE root_id IN (SELECT root_id FROM pipeline_files WHERE frame_id = OLD.id); END;

-- RILEVATO. Frame di un setup, copie comprese, per la tendina dei setup di Da confermare e il suo
-- writer (`api/review_page.rig_choices`). La scrivono i trigger: la lettura non conta (#16).
CREATE TABLE rig_frames (
  rig_id INTEGER PRIMARY KEY REFERENCES rigs (id) ON DELETE CASCADE,
  frames INTEGER NOT NULL CHECK (frames >= 0)
) STRICT;
-- la riga nasce col conto dei frame che gia' puntano quell'id: mai uno zero falso
CREATE TRIGGER rig_frames_rig_in AFTER INSERT ON rigs BEGIN
  INSERT OR REPLACE INTO rig_frames (rig_id, frames)
  VALUES (NEW.id, (SELECT COUNT(*) FROM frames WHERE rig_id = NEW.id)); END;
CREATE TRIGGER rig_frames_frame_in AFTER INSERT ON frames WHEN NEW.rig_id IS NOT NULL BEGIN
  UPDATE rig_frames SET frames = frames + 1 WHERE rig_id = NEW.rig_id; END;
CREATE TRIGGER rig_frames_frame_out AFTER DELETE ON frames WHEN OLD.rig_id IS NOT NULL BEGIN
  UPDATE rig_frames SET frames = frames - 1 WHERE rig_id = OLD.rig_id; END;
CREATE TRIGGER rig_frames_frame_moved AFTER UPDATE OF rig_id ON frames
  WHEN NEW.rig_id IS NOT OLD.rig_id BEGIN
  UPDATE rig_frames SET frames = frames - 1 WHERE rig_id = OLD.rig_id;
  UPDATE rig_frames SET frames = frames + 1 WHERE rig_id = NEW.rig_id; END;

-- RILEVATO. Frame originali e ore di un oggetto per notte e setup: elenco e prove di Da confermare
-- (`spine/objects.listing`, `spine/frame_proofs.of_objects`). Trigger, mai la lettura (#16).
CREATE TABLE object_proofs (
  object_id   INTEGER NOT NULL REFERENCES objects (id) ON DELETE CASCADE,
  night       TEXT,     -- local_night; NULL: senza data
  rig_id      INTEGER,  -- NULL: setup ancora da chiedere
  frames      INTEGER NOT NULL CHECK (frames > 0),
  exposure_us INTEGER NOT NULL CHECK (exposure_us >= 0),  -- intero: +/- su un REAL deriva
  untimed     INTEGER NOT NULL CHECK (untimed >= 0)
) STRICT;
CREATE UNIQUE INDEX object_proofs_key ON object_proofs (object_id, ifnull(night, ''),
  ifnull(rig_id, -1));
CREATE TRIGGER object_proofs_frame_in AFTER INSERT ON frames
  WHEN NEW.object_id IS NOT NULL AND NEW.copy_of IS NULL AND NEW.set_aside IS NULL BEGIN
  UPDATE object_proofs SET frames = frames + 1,
    exposure_us = exposure_us + COALESCE(CAST(round(NEW.exposure_s * 1e6) AS INTEGER), 0),
    untimed = untimed + (NEW.exposure_s IS NULL)
  WHERE object_id = NEW.object_id AND night IS NEW.local_night AND rig_id IS NEW.rig_id;
  INSERT INTO object_proofs (object_id, night, rig_id, frames, exposure_us, untimed)
  SELECT NEW.object_id, NEW.local_night, NEW.rig_id, 1,
    COALESCE(CAST(round(NEW.exposure_s * 1e6) AS INTEGER), 0), NEW.exposure_s IS NULL
  WHERE changes() = 0; END;
CREATE TRIGGER object_proofs_frame_out AFTER DELETE ON frames
  WHEN OLD.object_id IS NOT NULL AND OLD.copy_of IS NULL AND OLD.set_aside IS NULL BEGIN
  UPDATE object_proofs SET frames = frames - 1,
    exposure_us = exposure_us - COALESCE(CAST(round(OLD.exposure_s * 1e6) AS INTEGER), 0),
    untimed = untimed - (OLD.exposure_s IS NULL)
  WHERE object_id = OLD.object_id AND night IS OLD.local_night AND rig_id IS OLD.rig_id
    AND frames > 1;
  DELETE FROM object_proofs WHERE changes() = 0 AND object_id = OLD.object_id
    AND night IS OLD.local_night AND rig_id IS OLD.rig_id; END;
CREATE TRIGGER object_proofs_frame_moved AFTER UPDATE OF object_id, copy_of, set_aside, local_night,
  rig_id, exposure_s ON frames WHEN NEW.object_id IS NOT OLD.object_id
    OR NEW.copy_of IS NOT OLD.copy_of OR NEW.set_aside IS NOT OLD.set_aside
    OR NEW.local_night IS NOT OLD.local_night OR NEW.rig_id IS NOT OLD.rig_id
    OR NEW.exposure_s IS NOT OLD.exposure_s BEGIN
  UPDATE object_proofs SET frames = frames - 1,
    exposure_us = exposure_us - COALESCE(CAST(round(OLD.exposure_s * 1e6) AS INTEGER), 0),
    untimed = untimed - (OLD.exposure_s IS NULL)
  WHERE OLD.copy_of IS NULL AND OLD.set_aside IS NULL
    AND object_id = OLD.object_id AND night IS OLD.local_night AND rig_id IS OLD.rig_id
    AND frames > 1;
  DELETE FROM object_proofs WHERE changes() = 0 AND OLD.copy_of IS NULL AND OLD.set_aside IS NULL
    AND object_id = OLD.object_id AND night IS OLD.local_night AND rig_id IS OLD.rig_id;
  UPDATE object_proofs SET frames = frames + 1,
    exposure_us = exposure_us + COALESCE(CAST(round(NEW.exposure_s * 1e6) AS INTEGER), 0),
    untimed = untimed + (NEW.exposure_s IS NULL)
  WHERE NEW.copy_of IS NULL AND NEW.set_aside IS NULL
    AND object_id = NEW.object_id AND night IS NEW.local_night AND rig_id IS NEW.rig_id;
  INSERT INTO object_proofs (object_id, night, rig_id, frames, exposure_us, untimed)
  SELECT NEW.object_id, NEW.local_night, NEW.rig_id, 1,
    COALESCE(CAST(round(NEW.exposure_s * 1e6) AS INTEGER), 0), NEW.exposure_s IS NULL
  WHERE changes() = 0 AND NEW.copy_of IS NULL AND NEW.set_aside IS NULL
    AND NEW.object_id IS NOT NULL; END;

-- RILEVATO. Spostati trovati da una scansione, scritti con lei: lo schermo legge, mai ricalcola.
CREATE TABLE pipeline_moves (
  scan_id  INTEGER NOT NULL REFERENCES pipeline_scans (id),
  was_path TEXT NOT NULL,
  now_path TEXT NOT NULL,
  PRIMARY KEY (scan_id, was_path)
) STRICT;

-- RILEVATO. Header come lo legge pipeline/scanner.py, chiave -> valore tipizzato. Per file: copie
-- possono differire. Presente sse il file ha frame. Tabella a parte: scansione legge ogni file.
CREATE TABLE pipeline_headers (
  file_id INTEGER PRIMARY KEY REFERENCES pipeline_files (id),
  program TEXT NOT NULL CHECK (program IN ('N.I.N.A.', 'ASIAIR')),
  header  TEXT NOT NULL CHECK (json_valid(header) AND json_type(header) = 'object')
) STRICT;

-- RILEVATO. Scheda del file: fatti dal solo header (pipeline/card.py). Presente sse header.
CREATE TABLE pipeline_cards (
  file_id    INTEGER PRIMARY KEY REFERENCES pipeline_headers (file_id) ON DELETE CASCADE,
  frame_type TEXT NOT NULL
    CHECK (frame_type IN ('light', 'dark', 'flat', 'bias', 'snapshot', 'unknown')),
  -- inizio posa UTC, una forma sola: ordine e uguaglianza sul testo. NULL: non so
  start_utc  TEXT CHECK (start_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:'
    || '[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]+00:00'),
  exposure_s REAL CHECK (exposure_s >= 0),
  -- camera come scritta; si abbina per nome, mai per numeri
  camera     TEXT CHECK (camera <> ''),
  width      INTEGER CHECK (width > 0),
  height     INTEGER CHECK (height > 0),
  bin_x      INTEGER CHECK (bin_x >= 1),
  bin_y      INTEGER CHECK (bin_y >= 1),
  pixel_um   REAL CHECK (pixel_um > 0),
  bayer      INTEGER CHECK (bayer IN (0, 1)),
  gain       INTEGER CHECK (gain >= 0),
  iso        INTEGER CHECK (iso > 0),
  offset     INTEGER CHECK (offset >= 0),
  ccd_temp_c REAL CHECK (ccd_temp_c >= -273.15),  -- zero assoluto
  set_temp_c REAL CHECK (set_temp_c >= -273.15),
  -- ottica come scritta; focale indizio, varia di mm: mai confronto esatto
  optics     TEXT CHECK (optics <> ''),
  focal_mm   REAL CHECK (focal_mm > 0),
  -- filtro come scritto; cosa sia: pipeline_filter_spellings. NULL: non scritto, non so
  filter     TEXT CHECK (filter <> ''),
  -- dove guarda, J2000 gradi: indizio per solve e gruppi; ogni tipo, chi usa filtra
  pointing_ra_deg  REAL CHECK (pointing_ra_deg >= 0 AND pointing_ra_deg < 360),
  pointing_dec_deg REAL CHECK (pointing_dec_deg BETWEEN -90 AND 90),
  pointing_source  TEXT CHECK (pointing_source IN ('solve', 'mount', 'target')),
  -- oggetto come scritto, indizio; NULL: non scritto o segnaposto di N.I.N.A.
  object_name TEXT CHECK (object_name <> ''),
  -- oggetto dal nome del file nella forma ASIAIR (ADR 0026): indizio a parte, mai in object_name
  file_object TEXT CHECK (file_object <> ''),
  -- sito come scritto, Est positivo; 0/0 profilo di fabbrica N.I.N.A.: mai salvato
  site_lat_deg REAL CHECK (site_lat_deg BETWEEN -90 AND 90),
  site_lon_deg REAL CHECK (site_lon_deg >= -180 AND site_lon_deg < 180),
  -- ora del PC meno UTC: fuso del PC, non del sito; quarti d'ora da -12 h a +14 h
  clock_offset_min INTEGER
    CHECK (clock_offset_min BETWEEN -720 AND 840 AND clock_offset_min % 15 = 0),
  -- altre parti come scritte; unione delle grafie in Attrezzatura
  filter_wheel TEXT CHECK (filter_wheel <> ''),
  focuser      TEXT CHECK (focuser <> ''),
  guide_camera TEXT CHECK (guide_camera <> ''),
  mount        TEXT CHECK (mount <> ''),
  -- fuoco e temperatura: metrica con measure
  focuser_position INTEGER CHECK (focuser_position >= 0),
  focuser_temp_c   REAL CHECK (focuser_temp_c >= -273.15),
  -- lato del pilastro come scritto (PIERSIDE, ASCOM); NULL: non scritto o altra parola
  pier_side        TEXT CHECK (pier_side IN ('east', 'west')),
  CHECK ((pointing_ra_deg IS NULL) = (pointing_dec_deg IS NULL)
    AND (pointing_ra_deg IS NULL) = (pointing_source IS NULL)),
  CHECK ((site_lat_deg IS NULL) = (site_lon_deg IS NULL)),
  CHECK (NOT (site_lat_deg = 0 AND site_lon_deg = 0))
) STRICT;

-- RILEVATO. Meteo scritto da N.I.N.A. con una fonte collegata; riga solo se c'e' un valore.
-- Unita' CFitsioFITS.cs; intervalli ASCOM ObservingConditions, il resto limiti fisici.
CREATE TABLE pipeline_conditions (
  file_id            INTEGER PRIMARY KEY REFERENCES pipeline_headers (file_id) ON DELETE CASCADE,
  ambient_temp_c     REAL CHECK (ambient_temp_c >= -273.15),  -- zero assoluto
  humidity_pct       REAL CHECK (humidity_pct BETWEEN 0 AND 100),
  dew_point_c        REAL CHECK (dew_point_c >= -273.15),
  pressure_hpa       REAL CHECK (pressure_hpa > 0),
  cloud_cover_pct    REAL CHECK (cloud_cover_pct BETWEEN 0 AND 100),
  wind_kmh           REAL CHECK (wind_kmh >= 0),
  wind_gust_kmh      REAL CHECK (wind_gust_kmh >= 0),
  wind_dir_deg       REAL CHECK (wind_dir_deg >= 0 AND wind_dir_deg < 360),
  sky_quality_mpsas  REAL,
  sky_temp_c         REAL CHECK (sky_temp_c >= -273.15),
  sky_brightness_lux REAL CHECK (sky_brightness_lux >= 0),
  star_fwhm_arcsec   REAL CHECK (star_fwhm_arcsec > 0),
  CHECK (COALESCE(ambient_temp_c, humidity_pct, dew_point_c, pressure_hpa, cloud_cover_pct,
    wind_kmh, wind_gust_kmh, wind_dir_deg, sky_quality_mpsas, sky_temp_c, sky_brightness_lux,
    star_fwhm_arcsec) IS NOT NULL)
) STRICT;

-- RILEVATO. Cielo del frame da ASTAP (pipeline/solve.py), riga per frame provato; nessuna: da
-- provare. Definitivi solved, no_solution, no_stars; gli altri si riprovano (solve.PENDING).
CREATE TABLE pipeline_solutions (
  frame_id        INTEGER PRIMARY KEY REFERENCES pipeline_frames (id) ON DELETE CASCADE,
  outcome         TEXT NOT NULL CHECK (outcome IN ('solved', 'no_solution', 'no_stars',
                    'timeout', 'crashed', 'unreadable', 'fz_unsupported')),
  -- ultimo gradino lanciato (solve.Step): quello che ha risolto, o dove la scala si e' fermata;
  -- NULL: nessun lancio (fz_unsupported, copia fallita)
  step            TEXT CHECK (step IN ('first', 'full_res', 'any_field', 'blind')),
  -- file provato: un esito in attesa (timeout, unreadable...) ferma solo lui, non le copie
  file_id         INTEGER REFERENCES pipeline_files (id) ON DELETE SET NULL,
  attempts        INTEGER NOT NULL DEFAULT 1 CHECK (attempts >= 1),  -- passate che l'hanno provata
  astap_version   TEXT,  -- data della release da `-h`; NULL se non letta
  catalogue       TEXT,  -- quello che ASTAP dice di aver usato
  installed       TEXT,  -- cataloghi installati alla prova: cambiano, si riprova
  duration_s      REAL CHECK (duration_s >= 0),  -- tutta la scala
  -- l'ultimo lancio, quello che decide, e la macchina: da qui il tempo per lancio (ADR 0039,
  -- pipeline/timeouts.py); NULL: nessun lancio
  launch_s        REAL CHECK (launch_s >= 0),
  machine         TEXT CHECK (machine <> ''),
  -- da dove vengono indizio e campo (ADR 0026): la scheda, o una sorella risolta (stesso
  -- oggetto per l'indizio, stesso setup per il campo); NULL: nessuno, ricerca libera
  hint_from       TEXT CHECK (hint_from IN ('card', 'sister')),
  field_from      TEXT CHECK (field_from IN ('card', 'sister')),
  ra_deg          REAL CHECK (ra_deg >= 0 AND ra_deg < 360),  -- J2000, centro immagine
  dec_deg         REAL CHECK (dec_deg BETWEEN -90 AND 90),
  scale_arcsec_px REAL CHECK (scale_arcsec_px > 0),
  -- scala attesa da pixel e focale della scheda; NULL: la scheda non la dice. Lontana oltre
  -- solve.SCALE_TOLERANCE dalla risolta: avviso, la soluzione resta (D8, ADR 0036)
  expected_scale_arcsec_px REAL CHECK (expected_scale_arcsec_px > 0),
  scale_disagrees INTEGER CHECK (scale_disagrees IN (0, 1)),
  -- 206,265 x pixel della scheda / scala risolta, al mm (ADR 0016); NULL: pixel non scritto
  measured_focal_mm INTEGER CHECK (measured_focal_mm > 0),
  -- l'avviso di ASTAP accanto alla soluzione, com'e' scritto ("... FL=561mm")
  astap_warning   TEXT CHECK (astap_warning <> ''),
  rotation_deg    REAL,
  -- dal WCS (pipeline/footprint.py); specchiato: segno di det CD contro ROWORDER, misurato
  mirrored        INTEGER CHECK (mirrored IN (0, 1)),
  skew_deg        REAL CHECK (skew_deg >= 0),
  width_deg       REAL CHECK (width_deg > 0),
  height_deg      REAL CHECK (height_deg > 0),
  corners         TEXT CHECK (json_valid(corners)),  -- [[ra, dec] x4] spigoli dei pixel
  -- matrice CD del .wcs, gradi per pixel del file come salvato: gira un angolo dei pixel sul
  -- cielo (pipeline_sky); NULL: ASTAP non l'ha scritta intera
  cd1_1           REAL,
  cd1_2           REAL,
  cd2_1           REAL,
  cd2_2           REAL,
  -- pixel di riferimento del .wcs, da 1: proietta le stelle del catalogo (pipeline_sqm)
  crpix1          REAL,
  crpix2          REAL,
  tried_at        TEXT NOT NULL,  -- ora della passata, non del lancio
  CHECK ((outcome = 'solved') = (ra_deg IS NOT NULL)
    AND (ra_deg IS NULL) = (dec_deg IS NULL) AND (ra_deg IS NULL) = (scale_arcsec_px IS NULL)),
  CHECK (outcome = 'solved' OR coalesce(rotation_deg, mirrored, skew_deg, width_deg, height_deg,
    corners, expected_scale_arcsec_px, measured_focal_mm, astap_warning, cd1_1) IS NULL),
  CHECK ((cd1_1 IS NULL) = (cd1_2 IS NULL) AND (cd1_1 IS NULL) = (cd2_1 IS NULL)
    AND (cd1_1 IS NULL) = (cd2_2 IS NULL)),
  CHECK ((crpix1 IS NULL) = (crpix2 IS NULL) AND (crpix1 IS NULL OR cd1_1 IS NOT NULL)),
  CHECK ((expected_scale_arcsec_px IS NULL) = (scale_disagrees IS NULL))
) STRICT;

-- Il cielo che la spina legge: risolto, di un frame in archivio che non aspetta il tipo. La
-- risposta "calibration" lo nasconde, "light" lo rimette: niente si cancella, niente si rilancia.
CREATE VIEW frame_sky AS
SELECT s.frame_id, s.ra_deg, s.dec_deg, s.scale_arcsec_px, s.rotation_deg, s.width_deg,
  s.height_deg, s.measured_focal_mm, s.tried_at
FROM pipeline_solutions s JOIN frames f ON f.id = s.frame_id
WHERE s.outcome = 'solved' AND f.asks_type = 0;

-- Un cielo che arriva o se ne va riscrive il segno di attesa e rimette in coda gli stadi che lo
-- leggono, nella transazione della soluzione (ADR 0016: normalize rilegge la focale).
CREATE TRIGGER asks_type_sky_in AFTER INSERT ON pipeline_solutions WHEN NEW.outcome = 'solved'
BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = NEW.frame_id)
  WHERE id = NEW.frame_id;
  UPDATE frame_stages SET status = 'pending', reason = NULL
  WHERE frame_id = NEW.frame_id AND stage IN ('normalize', 'identify', 'group'); END;
CREATE TRIGGER asks_type_sky_moved AFTER UPDATE OF outcome ON pipeline_solutions
  WHEN (NEW.outcome = 'solved') <> (OLD.outcome = 'solved') BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = NEW.frame_id)
  WHERE id = NEW.frame_id;
  UPDATE frame_stages SET status = 'pending', reason = NULL
  WHERE frame_id = NEW.frame_id AND stage IN ('normalize', 'identify', 'group'); END;
CREATE TRIGGER asks_type_sky_out AFTER DELETE ON pipeline_solutions WHEN OLD.outcome = 'solved'
BEGIN
  UPDATE frames SET asks_type = (SELECT waits FROM frame_waits WHERE frame_id = OLD.frame_id)
  WHERE id = OLD.frame_id;
  UPDATE frame_stages SET status = 'pending', reason = NULL
  WHERE frame_id = OLD.frame_id AND stage IN ('normalize', 'identify', 'group'); END;

-- RILEVATO. Misure di un frame light dai suoi pixel (pipeline/measure.py, docs/domini/misure.md),
-- una volta per versione; nessuna riga o versione vecchia: da misurare; unreadable si riprova.
CREATE TABLE pipeline_measures (
  frame_id       INTEGER PRIMARY KEY REFERENCES pipeline_frames (id) ON DELETE CASCADE,
  file_id        INTEGER REFERENCES pipeline_files (id) ON DELETE SET NULL,  -- file letto
  outcome        TEXT NOT NULL CHECK (outcome IN ('measured', 'too_few_stars', 'unreadable',
                   'not_supported', 'fz_unsupported')),
  stars          INTEGER CHECK (stars >= 0),  -- sul frame intero, come le conta SubframeSelector
  kept           INTEGER CHECK (kept >= 0),   -- stelle di cui hfd_px e' la mediana
  hfd_px         REAL CHECK (hfd_px > 0),     -- pixel del sensore, anche a colori
  background_adu REAL,                        -- fondo cielo: solo stessa camera, guadagno, posa
  noise_adu      REAL CHECK (noise_adu >= 0), -- MRS (noise.py); a colori per piano R G B, (min+max)/2
  -- forma: fit di Moffat come Image Analysis (fitted), momenti di sep se il fit non tiene (estimated), ciambelle o
  -- righe (unmeasurable); NULL: meno di 5 stelle. Anche con too_few_stars: un frame mosso.
  shape          TEXT CHECK (shape IN ('fitted', 'estimated', 'unmeasurable')),
  shape_stars    INTEGER CHECK (shape_stars >= 0),  -- stelle della media biweight; unmeasurable: guardate
  fwhm_px        REAL CHECK (fwhm_px > 0),          -- media geometrica dei due assi
  eccentricity   REAL CHECK (eccentricity >= 0 AND eccentricity < 1),
  angle_deg      REAL CHECK (angle_deg >= 0 AND angle_deg < 180),  -- asse lungo, da +x verso +y
  -- dispersione fra le stelle, Qn (Image Analysis FWHMpxSigma, EccentricitySigma); NULL senza forma
  fwhm_sigma_px      REAL CHECK (fwhm_sigma_px >= 0),
  eccentricity_sigma REAL CHECK (eccentricity_sigma >= 0),
  -- scarto del fit sul segnale medio della stella (Image Analysis PSFResidual); solo fitted
  psf_residual       REAL CHECK (psf_residual >= 0),
  psf_residual_sigma REAL CHECK (psf_residual_sigma >= 0),
  -- tetto: DATAMAX, se no il massimo del tipo dopo BZERO e BSCALE (ADR 0041)
  ceiling_adu    REAL,
  saturated      INTEGER CHECK (saturated >= 0),  -- delle stelle, quelle al tetto
  psf_snr        REAL CHECK (psf_snr >= 0),  -- ImageWeighting eq. 23-24 (SubframeSelector); NULL: < 5 stelle o nessun fit
  -- fotometria PSF delle stelle fittate (Image Analysis PSFFlux, PSFTotalMeanFlux, PSFCount); NULL: nessun fit.
  -- A colori, come rumore, NoiseRatio, SNR, M* e N*: per canale R G B del grezzo a mezza risoluzione, (min+max)/2
  psf_flux_adu      REAL CHECK (psf_flux_adu >= 0),       -- somma dei segnali, ImageWeighting eq. 7
  psf_mean_flux_adu REAL CHECK (psf_mean_flux_adu >= 0),  -- somma dei flussi medi (ADU per pixel), eq. 8
  psf_count         INTEGER CHECK (psf_count > 0),
  psf_signal_weight REAL CHECK (psf_signal_weight >= 0),  -- ImageWeighting eq. 21-22; NULL: senza PSF SNR o M*
  -- statistiche dei pixel come Image Analysis (pixel_stats.py, mmt.py): Median, Sigma, Entropy sul piano misurato
  median_adu     REAL,  -- Median: pixel validi, meno PEDESTAL
  sky_rate_adu_s REAL,  -- SkyRate: median_adu / EXPTIME; NULL senza posa
  sigma_adu      REAL CHECK (sigma_adu >= 0),       -- Sigma: 0,990905 sqrt BWMV
  entropy_bits   REAL,                              -- Entropy standardizzata
  noise_ratio    REAL CHECK (noise_ratio >= 0 AND noise_ratio <= 1),  -- NoiseRatio: quota di pixel dell'MRS
  snr            REAL CHECK (snr >= 0),             -- SNR, eq. 16; NULL: rumore zero
  mstar_adu      REAL CHECK (mstar_adu >= 0),       -- M*, fondo MMT a 256 px; NULL: nessun pixel sotto
  nstar_adu      REAL CHECK (nstar_adu >= 0),       -- N*, 2,054326 Sn
  -- campo come Image Analysis (background.py, field.py); gradiente e banding in unita' di rumore
  gradient_noise REAL CHECK (gradient_noise >= 0),  -- Gradient, picco-picco della superficie, eq. 13-14
  gradient_angle_deg REAL CHECK (gradient_angle_deg >= 0 AND gradient_angle_deg < 360),  -- lato chiaro, nostro
  row_banding    REAL CHECK (row_banding >= 0),     -- RowBanding, eq. 15
  column_banding REAL CHECK (column_banding >= 0),  -- ColumnBanding
  trails         INTEGER CHECK (trails >= 0 AND trails <= 16),  -- Trails: scie lunghe, al massimo 16
  fwhm_tilt      REAL CHECK (fwhm_tilt >= 0),  -- FWHMTilt, eq. 26-27; NULL: meno di 32 fit
  fwhm_curvature REAL,                         -- FWHMCurvature, con segno: + stelle piu' grandi agli angoli
  -- ispettore di ASTAP sulle HFD (inspection.py, ADR 0044): tilt fra gli angoli in % della HFD
  -- mediana, col giudizio 10/20; NULL: un'area dei nove senza stelle. Fuori asse: anello meno centro
  hfd_tilt_pct   REAL CHECK (hfd_tilt_pct >= 0),
  tilt_level     TEXT CHECK (tilt_level IN ('go', 'marginal', 'nogo')),
  off_axis_px    REAL,  -- con segno: + stelle piu' grandi al bordo; NULL: centro o anello vuoti
  -- HFD mediana di ogni angolo, ai pixel (1,1) (W,1) (W,H) (1,H) come footprint.py, e dell'area
  -- di mezzo: il disegno del sensore (MisureFrame 335); col tilt
  hfd_corner_1_px REAL CHECK (hfd_corner_1_px > 0),
  hfd_corner_2_px REAL CHECK (hfd_corner_2_px > 0),
  hfd_corner_3_px REAL CHECK (hfd_corner_3_px > 0),
  hfd_corner_4_px REAL CHECK (hfd_corner_4_px > 0),
  hfd_centre_px   REAL CHECK (hfd_centre_px > 0),
  -- campionamento della FWHM (ADR 0022): sotto 2 px sottocampionata, 2-3 ideale, oltre sovracampionata
  sampling_class TEXT CHECK (sampling_class IN ('under', 'ideal', 'over')),
  elongation_angle_deg REAL CHECK (elongation_angle_deg >= 0 AND elongation_angle_deg < 180),  -- antiorario da +x
  elongation_coherence REAL CHECK (elongation_coherence >= 0 AND elongation_coherence <= 1),  -- eq. 28-29
  -- scala di luminosita' (transparency.py, Image Analysis par. 2.1.7): mediana del log10 del flusso
  -- in ADU di 50 stelle dal rango; le sature sopra le altre. NULL: meno stelle, o 40% sature
  ladder_1_dex    REAL,
  ladder_51_dex   REAL,
  ladder_101_dex  REAL,
  ladder_201_dex  REAL,
  ladder_401_dex  REAL,
  ladder_801_dex  REAL,
  ladder_1601_dex REAL,
  ladder_3201_dex REAL,
  ladder_6401_dex REAL,
  duration_s     REAL CHECK (duration_s >= 0),
  measured_at    TEXT NOT NULL,
  version        INTEGER NOT NULL,  -- measure.VERSION che l'ha scritta: un'altra la rimisura
  CHECK ((outcome = 'measured') = (hfd_px IS NOT NULL)),
  CHECK ((outcome IN ('measured', 'too_few_stars')) = (stars IS NOT NULL)
    AND (stars IS NULL) = (kept IS NULL) AND (stars IS NULL) = (background_adu IS NULL)
    AND (stars IS NULL) = (noise_adu IS NULL)),
  CHECK (shape IS NULL OR stars IS NOT NULL),
  CHECK ((shape IS NULL) = (shape_stars IS NULL)),
  CHECK (coalesce(shape IN ('fitted', 'estimated'), 0) = (fwhm_px IS NOT NULL)
    AND (fwhm_px IS NULL) = (eccentricity IS NULL)),
  CHECK (angle_deg IS NULL OR eccentricity >= 0.4),  -- direzione solo da 0,4 (ADR 0022)
  CHECK ((fwhm_px IS NOT NULL OR fwhm_sigma_px IS NULL)
    AND (fwhm_px IS NOT NULL OR eccentricity_sigma IS NULL)),
  CHECK ((psf_residual IS NULL OR shape = 'fitted') AND (psf_residual IS NOT NULL OR psf_residual_sigma IS NULL)),
  CHECK ((stars IS NULL) = (ceiling_adu IS NULL) AND (stars IS NULL) = (saturated IS NULL)
    AND saturated <= stars),
  CHECK (psf_snr IS NULL OR stars >= 5),
  CHECK ((psf_count IS NULL) = (psf_flux_adu IS NULL) AND (psf_count IS NULL) = (psf_mean_flux_adu IS NULL)
    AND (psf_count IS NULL OR stars IS NOT NULL) AND (psf_snr IS NULL OR psf_count IS NOT NULL)),
  CHECK ((stars IS NULL) = (median_adu IS NULL) AND (stars IS NULL) = (sigma_adu IS NULL)
    AND (stars IS NULL) = (entropy_bits IS NULL) AND (stars IS NULL) = (noise_ratio IS NULL)
    AND (sky_rate_adu_s IS NULL OR stars IS NOT NULL) AND (snr IS NULL OR stars IS NOT NULL)),
  CHECK ((mstar_adu IS NULL) = (nstar_adu IS NULL) AND (mstar_adu IS NULL OR stars IS NOT NULL)),
  CHECK (psf_signal_weight IS NULL OR (psf_snr IS NOT NULL AND mstar_adu IS NOT NULL)),
  CHECK (coalesce(gradient_noise, gradient_angle_deg, row_banding, column_banding) IS NULL
    OR stars IS NOT NULL),
  CHECK ((row_banding IS NULL) = (column_banding IS NULL)),
  CHECK ((stars IS NULL) = (trails IS NULL)),
  -- campo e scala sui fit del piano misurato; a colori psf_count e' dei canali, quindi si lega a stars
  CHECK ((fwhm_tilt IS NULL) = (fwhm_curvature IS NULL) AND (fwhm_tilt IS NULL OR stars >= 32)),
  CHECK ((hfd_tilt_pct IS NULL) = (tilt_level IS NULL)
    AND (coalesce(hfd_tilt_pct, off_axis_px) IS NULL OR outcome = 'measured')),
  CHECK ((hfd_tilt_pct IS NULL) = (hfd_corner_1_px IS NULL)
    AND (hfd_tilt_pct IS NULL) = (hfd_corner_2_px IS NULL)
    AND (hfd_tilt_pct IS NULL) = (hfd_corner_3_px IS NULL)
    AND (hfd_tilt_pct IS NULL) = (hfd_corner_4_px IS NULL)
    AND (hfd_tilt_pct IS NULL) = (hfd_centre_px IS NULL)),
  CHECK ((sampling_class IS NULL) = (fwhm_px IS NULL)),
  CHECK ((elongation_angle_deg IS NULL) = (elongation_coherence IS NULL)
    AND (elongation_angle_deg IS NULL OR stars IS NOT NULL)),
  CHECK (coalesce(ladder_1_dex, ladder_51_dex, ladder_101_dex, ladder_201_dex, ladder_401_dex,
    ladder_801_dex, ladder_1601_dex, ladder_3201_dex, ladder_6401_dex) IS NULL OR stars >= 50)
) STRICT;

-- RILEVATO. Anteprima di un frame light (ADR 0051): la scrive chi misura o `preview_stage.py`;
-- nessuna riga o versione vecchia: da fare. File accanto al DB; la lettura guarda la riga, mai il disco.
CREATE TABLE pipeline_previews (
  frame_id   INTEGER PRIMARY KEY REFERENCES pipeline_frames (id) ON DELETE CASCADE,
  file_id    INTEGER REFERENCES pipeline_files (id) ON DELETE SET NULL,  -- file letto
  version    INTEGER NOT NULL,  -- frame_previews.VERSION
  -- written: own e tiles scritti; gli altri: mai un'anteprima, col perche' (R3 del passo 40.1)
  outcome    TEXT NOT NULL CHECK (outcome IN ('written', 'fz_unsupported', 'not_supported',
               'colours', 'unreadable')),
  curve      TEXT,              -- JSON [[ombre, mezzitono], ...] per canale, sul massimo del tipo
  same_curve TEXT,              -- la curva con cui e' scritto il file same; NULL: non ancora
  written_at TEXT NOT NULL,
  CHECK ((outcome = 'written') = (curve IS NOT NULL)),
  CHECK (same_curve IS NULL OR outcome = 'written')
) STRICT;

-- RILEVATO. Le regole fra frame (misure.md, ADR 0039, manuale di DSPX), un suggerimento per
-- frame: riscritte a fine giro di Behind (`pipeline/frame_suggestions.py`).
CREATE TABLE pipeline_frame_suggestions (
  frame_id INTEGER PRIMARY KEY REFERENCES frames (id) ON DELETE CASCADE,
  rule     TEXT NOT NULL CHECK (rule IN ('eccentricity', 'low_signal'))
) STRICT;
-- RILEVATO. Cio' che una regola dice del gruppo: stelle allungate nel setup, o una regola che
-- segnerebbe oltre un terzo e tace (e' il gruppo, non incidenti). Eccentricita': solo il setup.
CREATE TABLE pipeline_group_notes (
  id          INTEGER PRIMARY KEY,
  rule        TEXT NOT NULL CHECK (rule IN ('elongated_stars', 'eccentricity_is_the_group',
                'low_signal_is_the_group')),
  rig_id      INTEGER NOT NULL REFERENCES rigs (id) ON DELETE CASCADE,
  filter_id   INTEGER REFERENCES filters (id) ON DELETE CASCADE,
  exposure_ms INTEGER,  -- esposizione al ms: due uguali restano uguali
  gain        REAL,
  "offset"    REAL,
  binning     INTEGER
) STRICT;
CREATE UNIQUE INDEX pipeline_group_notes_key ON pipeline_group_notes (rule, rig_id,
  ifnull(filter_id, 'none'), ifnull(exposure_ms, 'none'), ifnull(gain, 'none'),
  ifnull("offset", 'none'), ifnull(binning, 'none'));  -- un testo: nessun numero lo imita

-- RILEVATO. Giudizi di gruppo per frame (ADR 0022, 0039, `pipeline/frame_judgments.py`, fine giro
-- di Behind e di group): piu' d'uno per frame; nessuna riga: niente da dire o meno di 10 frame.
CREATE TABLE pipeline_frame_judgments (
  frame_id INTEGER NOT NULL REFERENCES frames (id) ON DELETE CASCADE,
  judgment TEXT NOT NULL CHECK (judgment IN ('focus_worse', 'snr_low_night', 'snr_low_object',
                                             'hfd_high_object', 'at_setup_limit')),
  PRIMARY KEY (frame_id, judgment)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. Soglie della Selezione (`selezione.md`): riga per misura cambiata, se no la partenza
-- di `selection/rules.py`; chiavi che restano quando setup e gruppo si ricostruiscono.
CREATE TABLE selection_rules (
  rig_key    TEXT NOT NULL,     -- `declarations.rig_key`: ottica|camera|focale
  filter_key TEXT NOT NULL,     -- `filter_words.filter_key` del nome del filtro; '' senza filtro
  -- '' la partenza del setup e filtro (Impostazioni); se no il gruppo della pagina:
  -- oggetto (`catalog:<slug>`/`name:<nome>`)|posa in ms|guadagno|offset|binning
  group_key  TEXT NOT NULL,
  draft      INTEGER NOT NULL CHECK (draft IN (0, 1)),  -- 1: la bozza, prima di Applica
  measure    TEXT NOT NULL,     -- `selection.formula.Measure`, una delle righe
  enabled    INTEGER NOT NULL CHECK (enabled IN (0, 1)),
  kind       TEXT NOT NULL CHECK (kind IN ('relative', 'value')),  -- dalla mediana o a valore
  comparison TEXT NOT NULL CHECK (comparison IN ('>', '>=', '<', '<=')),
  -- k (in Qn) dalla mediana, o il valore; NULL: quello della partenza, che segue le Impostazioni
  -- (Altezza: `planner_alt_deg`, Luna illuminata: `moon_limit_pct`)
  amount     REAL,
  -- l'eccentricita' scarta solo verso l'alto: le stelle piu' rotonde non sono un difetto (v63 2.2)
  CHECK (measure <> 'eccentricity' OR comparison IN ('>', '>=')),
  CHECK (draft = 0 OR group_key <> ''),  -- la bozza e' della pagina, che cambia un gruppo solo
  PRIMARY KEY (rig_key, filter_key, group_key, draft, measure)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. La formula della Selezione (`selection/formula.py`): per setup (filtro e gruppo
-- vuoti, Impostazioni) o per il gruppo della pagina; le chiavi come `selection_rules`.
CREATE TABLE selection_formulas (
  rig_key    TEXT NOT NULL,
  filter_key TEXT NOT NULL,
  group_key  TEXT NOT NULL,
  draft      INTEGER NOT NULL CHECK (draft IN (0, 1)),
  text       TEXT NOT NULL,     -- come l'ha scritta; una formula che non si legge non si salva
  enabled    INTEGER NOT NULL CHECK (enabled IN (0, 1)),
  CHECK (draft = 0 OR group_key <> ''),
  CHECK (group_key <> '' OR filter_key = ''),  -- la formula del setup vale per ogni filtro
  PRIMARY KEY (rig_key, filter_key, group_key, draft)
) STRICT, WITHOUT ROWID;

-- RILEVATO. I gruppi della Selezione (`selection/rewrite.py`, ADR 0050): oggetto, setup, filtro,
-- posa, guadagno, offset, binning, notti unite; solo light originali con un oggetto e un setup.
CREATE TABLE selection_groups (
  id          INTEGER PRIMARY KEY,
  object_id   INTEGER NOT NULL REFERENCES objects (id) ON DELETE CASCADE,
  rig_id      INTEGER NOT NULL REFERENCES rigs (id) ON DELETE CASCADE,
  filter_id   INTEGER REFERENCES filters (id) ON DELETE CASCADE,
  exposure_ms INTEGER,
  gain        ANY,
  "offset"    ANY,
  binning     ANY,
  rig_key     TEXT NOT NULL,    -- le chiavi delle regole, scritte qui: la pagina non le rifa'
  filter_key  TEXT NOT NULL,
  group_key   TEXT NOT NULL,
  frames      INTEGER NOT NULL CHECK (frames > 0),
  measured    INTEGER NOT NULL CHECK (measured BETWEEN 0 AND frames),
  discard     INTEGER NOT NULL CHECK (discard BETWEEN 0 AND frames),  -- da scartare, mano compresa
  -- quanti la bozza darebbe da scartare; NULL senza bozza
  draft_discard INTEGER CHECK (draft_discard BETWEEN 0 AND frames),
  -- FWHM e HFD in secondi d'arco se ogni frame misurato ha la scala del cielo, se no in px
  arcsec      INTEGER NOT NULL CHECK (arcsec IN (0, 1)),
  -- F del setup (ADR 0050) sulla scala mediana del gruppo: una FWHM a valore sotto scarta tutto;
  -- NULL senza scala o senza apertura
  floor_arcsec REAL CHECK (floor_arcsec > 0),
  draft       INTEGER NOT NULL CHECK (draft IN (0, 1))  -- il gruppo ha una bozza da applicare
) STRICT;

-- RILEVATO. Stretch «uguale per tutti» (ADR 0051): curva del riferimento, fondo piu' vicino alla
-- mediana; resta finche' sta entro un Qn dalla mediana (`selection/reference.py`).
CREATE TABLE selection_references (
  frame_id     INTEGER PRIMARY KEY REFERENCES frames (id) ON DELETE CASCADE,
  reference_id INTEGER NOT NULL,  -- senza FK: un riferimento eliminato non ferma la cancellazione
  curve        TEXT NOT NULL      -- come pipeline_previews.curve del riferimento
) STRICT;

-- RILEVATO. Le statistiche del gruppo per misura, sui frame misurati, «in scartate» compresi.
CREATE TABLE selection_group_stats (
  group_id   INTEGER NOT NULL REFERENCES selection_groups (id) ON DELETE CASCADE,
  measure    TEXT NOT NULL,
  median     REAL NOT NULL,
  dispersion REAL,              -- Qn (ADR 0039); NULL: sotto 10 valori o Qn zero, la soglia tace
  minimum    REAL NOT NULL,
  maximum    REAL NOT NULL,
  n          INTEGER NOT NULL CHECK (n > 0),
  PRIMARY KEY (group_id, measure)
) STRICT, WITHOUT ROWID;

-- RILEVATO. La soglia di ogni riga per gruppo, applicata e in bozza, anche spenta (il campo la mostra).
CREATE TABLE selection_bounds (
  group_id INTEGER NOT NULL REFERENCES selection_groups (id) ON DELETE CASCADE,
  draft    INTEGER NOT NULL CHECK (draft IN (0, 1)),
  measure  TEXT NOT NULL,
  bound    REAL,                -- NULL: la riga tace, col perche'; o l'altezza dell'oggetto
  silent   TEXT CHECK (silent IN ('few_frames', 'no_dispersion', 'no_values')),
  -- 1: FWHM a valore verso l'alto sotto F del setup (ADR 0050): «scarterebbe tutto» (tavola)
  takes_all INTEGER NOT NULL DEFAULT 0 CHECK (takes_all IN (0, 1)),
  CHECK (bound IS NULL OR silent IS NULL),
  PRIMARY KEY (group_id, draft, measure)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Lo stato di ogni frame dei gruppi, applicato (draft 0) e, per i gruppi con una
-- bozza, quello che la bozza darebbe (draft 1): i conteggi della bozza sono righe, non conti.
CREATE TABLE selection_frames (
  frame_id INTEGER NOT NULL REFERENCES frames (id) ON DELETE CASCADE,
  draft    INTEGER NOT NULL CHECK (draft IN (0, 1)),
  group_id INTEGER NOT NULL REFERENCES selection_groups (id) ON DELETE CASCADE,
  state    TEXT NOT NULL CHECK (state IN ('kept', 'discard', 'kept_by_hand', 'discard_by_hand',
                                          'not_measured')),
  PRIMARY KEY (frame_id, draft)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Perche' un frame e' da scartare o al limite: una riga per regola che lo prende.
CREATE TABLE selection_verdicts (
  frame_id INTEGER NOT NULL REFERENCES frames (id) ON DELETE CASCADE,
  draft    INTEGER NOT NULL CHECK (draft IN (0, 1)),
  rule     TEXT NOT NULL,       -- la misura della riga, o 'formula'
  at_limit INTEGER NOT NULL CHECK (at_limit IN (0, 1)),  -- 1: al limite, non scarta (entro 1 Qn)
  value    REAL,                -- la misura del frame; NULL per la formula
  bound    REAL,                -- la soglia calcolata; NULL per la formula
  PRIMARY KEY (frame_id, draft, rule)
) STRICT, WITHOUT ROWID;

-- RILEVATO. File spostati dall'app in «scartate» (`selection/files.py`): stessa riga, percorso
-- riscritto; una `scartate` dell'utente non c'e'. Le radici annidate prefissano anche qui.
CREATE TABLE selection_moves (
  file_id      INTEGER PRIMARY KEY REFERENCES pipeline_files (id) ON DELETE CASCADE,
  was_rel_path TEXT NOT NULL,   -- dove torna con Riporta indietro
  moved_at     TEXT NOT NULL
) STRICT;

-- RILEVATO. I frame che l'app ha eliminato dal disco: escono da ore e conteggi finche' un loro
-- file non torna dopo (`scan_id`: l'ultima scansione allora; un file arrivato dopo li rimette).
CREATE TABLE selection_deletions (
  frame_id   INTEGER PRIMARY KEY REFERENCES pipeline_frames (id) ON DELETE CASCADE,
  scan_id    INTEGER NOT NULL REFERENCES pipeline_scans (id),
  trash      INTEGER NOT NULL CHECK (trash IN (0, 1)),  -- 0: per sempre
  deleted_at TEXT NOT NULL
) STRICT;

-- RILEVATO. I frame rimasti senza file, di cui Da confermare chiede le ore, risposti compresi: li
-- riscrive `selection/gone.py` con la Selezione, la pagina li legge.
CREATE TABLE gone_frames (
  frame_id INTEGER PRIMARY KEY REFERENCES pipeline_frames (id) ON DELETE CASCADE,
  answer   TEXT CHECK (answer IN ('drop', 'keep'))  -- NULL: aspetta la risposta
) STRICT;

-- DICHIARATO. Progetti (planner.md, "Progetti"; ADR 0023): uno per oggetto e setup, chiavi come
-- `selection_rules` (risposte.json, rinomina, unione). Senza inquadratura i frame contano per nome.
CREATE TABLE projects (
  id           INTEGER PRIMARY KEY,
  catalog_slug TEXT NOT NULL CHECK (catalog_slug <> ''),  -- `objects.catalog_slug`
  rig_key      TEXT NOT NULL,     -- `declarations.rig_key`: ottica|camera|focale
  name         TEXT CHECK (name IS NULL OR trim(name) <> ''),  -- Modifica; NULL: l'oggetto
  -- centro del campo o del mosaico, J2000; angolo dal Nord verso Est (planner.md, "Rotazione")
  ra_deg       REAL CHECK (ra_deg >= 0 AND ra_deg < 360),
  dec_deg      REAL CHECK (dec_deg BETWEEN -90 AND 90),
  rotation_deg REAL CHECK (rotation_deg >= 0 AND rotation_deg < 180),  -- 0-180 (ADR 0023)
  cols         INTEGER NOT NULL DEFAULT 1 CHECK (cols >= 1),
  "rows"       INTEGER NOT NULL DEFAULT 1 CHECK ("rows" >= 1),
  -- partenza 20%, `overlapPercentage = 0.2` del Framing Assistant di N.I.N.A.
  overlap_pct  REAL NOT NULL DEFAULT 20 CHECK (overlap_pct >= 0 AND overlap_pct < 100),
  finished_at  TEXT,              -- «Segna come finito» dell'utente; NULL: aperto
  -- da dove e' nato: il Planner, o «In corso» nella domanda della prima lettura (44.1)
  origin       TEXT NOT NULL DEFAULT 'planner' CHECK (origin IN ('planner', 'first_reading')),
  -- Alta, Media, Bassa (tavola Planner v82): primo ordine in Progetti e nella Dashboard
  priority     TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('high', 'medium', 'low')),
  created_at   TEXT NOT NULL,
  UNIQUE (catalog_slug, rig_key),
  CHECK ((ra_deg IS NULL) = (dec_deg IS NULL) AND (ra_deg IS NULL) = (rotation_deg IS NULL))
) STRICT;

-- DICHIARATO. Obiettivi di un progetto per filtro: pannello 0 il campo intero, se no il pannello
-- del mosaico (da 1, dall'alto a sinistra). Totale = somma; righe 'stars' fuori dall'obiettivo.
CREATE TABLE project_goals (
  project_id INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
  panel      INTEGER NOT NULL CHECK (panel >= 0),
  role       TEXT NOT NULL DEFAULT 'light' CHECK (role IN ('light', 'stars')),
  filter_key TEXT NOT NULL,       -- `filter_words.filter_key` del nome del filtro; '' senza filtro
  goal_s     REAL CHECK (goal_s > 0),
  exposure_s REAL CHECK (exposure_s > 0),  -- la posa proposta per il filtro
  -- 1x1-4x4: una guardia, non una regola; NULL: come in N.I.N.A., che da' anche gain e offset
  binning    INTEGER CHECK (binning BETWEEN 1 AND 4),
  CHECK (goal_s IS NOT NULL OR exposure_s IS NOT NULL),
  PRIMARY KEY (project_id, panel, role, filter_key)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. Progetti del Sistema solare (sistema-solare.md, "Salvato in Progetti"): un corpo col
-- setup e le scelte del Planner, senza ore. Fuori da `projects`, che conta frame e mesi buoni.
CREATE TABLE solar_projects (
  id            INTEGER PRIMARY KEY,
  body          TEXT NOT NULL CHECK (body IN ('sun', 'moon', 'mercury', 'venus', 'mars',
                                              'jupiter', 'saturn', 'uranus', 'neptune')),
  rig_key       TEXT NOT NULL CHECK (rig_key <> ''),  -- come `projects.rig_key`
  factor        REAL NOT NULL CHECK (factor > 0),     -- barlow sopra 1, riduttore sotto
  filter        TEXT NOT NULL CHECK (filter IN ('none', 'l', 'r', 'g', 'b', 'ir685', 'ch4', 'ha',
                                                'continuum', 'cak')),
  rotation_deg  REAL NOT NULL CHECK (rotation_deg >= 0 AND rotation_deg < 360),
  overlap_pct   REAL CHECK (overlap_pct >= 0 AND overlap_pct < 100),  -- NULL: senza mosaico
  -- la zona del mosaico, fissata sul corpo; NULL: il corpo intero. Centro: sulla Luna le sue
  -- coordinate, sul Sole la longitudine dal centro del disco; oltre il bordo, `zone_reach` raggi
  zone_lat_deg  REAL CHECK (zone_lat_deg BETWEEN -90 AND 90),
  zone_lon_deg  REAL CHECK (zone_lon_deg BETWEEN -180 AND 180),
  zone_reach    REAL CHECK (zone_reach >= 1),
  zone_width    REAL CHECK (zone_width > 0),   -- in raggi del corpo
  zone_height   REAL CHECK (zone_height > 0),
  created_at    TEXT NOT NULL,
  CHECK (overlap_pct IS NULL OR body IN ('sun', 'moon')),
  CHECK (zone_lat_deg IS NULL OR overlap_pct IS NOT NULL),
  CHECK ((zone_lat_deg IS NULL) = (zone_lon_deg IS NULL)
     AND (zone_lat_deg IS NULL) = (zone_reach IS NULL)
     AND (zone_lat_deg IS NULL) = (zone_width IS NULL)
     AND (zone_lat_deg IS NULL) = (zone_height IS NULL))
) STRICT;
-- le stesse scelte sono lo stesso progetto; fuori dai valori ammessi, cosi' un NULL e' uguale a se'
CREATE UNIQUE INDEX solar_projects_same ON solar_projects (
  body, rig_key, factor, filter, rotation_deg, COALESCE(overlap_pct, -1),
  COALESCE(zone_lat_deg, -999), COALESCE(zone_lon_deg, -999), COALESCE(zone_reach, -1),
  COALESCE(zone_width, -1), COALESCE(zone_height, -1));

-- DICHIARATO. Impostazioni > N.I.N.A. (planner.md, "Crea"): binning di partenza per camera e banda;
-- NULL = come N.I.N.A. Per nome come `pipeline_camera_bias` (backup, `rigs.follow_rename`).
CREATE TABLE nina_camera_start (
  camera   TEXT NOT NULL CHECK (camera <> ''),  -- `instruments.name` della camera
  band     TEXT NOT NULL CHECK (band IN ('broad', 'narrow')),
  binning  INTEGER CHECK (binning BETWEEN 1 AND 4),  -- come `project_goals`
  PRIMARY KEY (camera, band)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. I computer con N.I.N.A. (ADR 0055): una chiave ciascuno, qui solo l'impronta
-- SHA-256; ultima chiamata, setup e sito li scrive l'app, e il backup non li tiene.
CREATE TABLE nina_computers (
  id         INTEGER PRIMARY KEY,
  name       TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (name <> ''),
  key_hash   TEXT NOT NULL UNIQUE CHECK (length(key_hash) = 64),
  key_end    TEXT NOT NULL CHECK (length(key_end) = 4),  -- «…d41e»
  created_at TEXT NOT NULL,
  off_at     TEXT,     -- «Spegni»; NULL: la chiave vale
  heard_at   TEXT,     -- ultima chiamata del plugin, al minuto; NULL: mai sentito
  rig_key    TEXT,     -- l'ultimo piano chiesto: setup, come `projects.rig_key`, e sito
  site_id    INTEGER REFERENCES sites (id) ON DELETE SET NULL
) STRICT;

-- RILEVATO. La chiave che firma le notifiche (notifiche.md par. 3), una sola, base64url: la
-- privata non esce dall'API ne' dall'esportazione, il backup la tiene.
CREATE TABLE push_key (
  id          INTEGER PRIMARY KEY CHECK (id = 1),
  private_key TEXT NOT NULL,
  public_key  TEXT NOT NULL
) STRICT;

-- DICHIARATO. I telefoni abbinati al desktop (ADR 0056): una chiave ciascuno, qui solo l'impronta
-- SHA-256; aprono la Torre e le notifiche. Sul NAS non servono.
CREATE TABLE phones (
  id       INTEGER PRIMARY KEY,
  browser  TEXT,           -- come `push_devices`
  system   TEXT,
  key_hash TEXT NOT NULL UNIQUE CHECK (length(key_hash) = 64),
  added_at TEXT NOT NULL,
  heard_at TEXT            -- ultima chiamata, al minuto; NULL: nessuna
) STRICT;

-- RILEVATO. I dispositivi entrati con nome e password (ADR 0058): una chiave ciascuno nel loro
-- cookie, qui solo l'impronta SHA-256. Fuori dal backup: su un database rifatto si rientra.
CREATE TABLE login_sessions (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,  -- mai riusato: `login_tries` lo nomina
  key_hash   TEXT NOT NULL UNIQUE CHECK (length(key_hash) = 64),
  account    TEXT NOT NULL,     -- `id` di accesso.json: cambiata la password, non vale piu'
  agent      TEXT NOT NULL,     -- lo `User-Agent`: `devices.named` ne dice browser e sistema
  stays      INTEGER NOT NULL CHECK (stays IN (0, 1)),  -- «Resta collegato»
  entered_at TEXT NOT NULL,
  used_at    TEXT NOT NULL      -- ultima chiamata, al minuto
) STRICT;

-- RILEVATO. Gli errori di fila di chi prova a entrare (ADR 0058), per nome scritto, vero o no: se
-- ne tiene l'impronta. Un ingresso riuscito o una password nuova lo cancellano.
CREATE TABLE login_tries (
  who     TEXT NOT NULL PRIMARY KEY,  -- SHA-256 del nome, o 'session <id>' di chi e' gia' entrato
  failed  INTEGER NOT NULL CHECK (failed > 0),
  last_at TEXT NOT NULL
) STRICT, WITHOUT ROWID;

-- DICHIARATO. I browser che hanno detto si' alle notifiche: l'indirizzo dato dal servizio di chi
-- lo fa e le due chiavi con cui si cifra per lui (RFC 8291). Vale solo con `push_key`.
CREATE TABLE push_devices (
  id       INTEGER PRIMARY KEY,
  endpoint TEXT NOT NULL UNIQUE,
  p256dh   TEXT NOT NULL,
  auth     TEXT NOT NULL,
  browser  TEXT,           -- "Chrome"; NULL: non riconosciuto
  system   TEXT,           -- "Windows", "iPhone"
  added_at TEXT NOT NULL,
  phone_id INTEGER REFERENCES phones (id) ON DELETE CASCADE,  -- NULL: non e' un telefono abbinato
  -- il dispositivo entrato con la password; NULL: nessuno, o la sua entrata e' scaduta
  session_id INTEGER REFERENCES login_sessions (id) ON DELETE SET NULL
) STRICT;
CREATE INDEX push_devices_phone ON push_devices (phone_id);  -- DELETE di un telefono
CREATE INDEX push_devices_session ON push_devices (session_id);  -- DELETE di un dispositivo

-- RILEVATO. Gli episodi gia' detti, o annotati in silenzio (notifiche.md par. 2): uno esce una
-- volta sola. Nel backup: un database rifatto non ripete il passato.
CREATE TABLE notices_said (
  alert   TEXT NOT NULL,     -- l'interruttore: 'nina', 'scan'; preferenza `notify_<alert>`
  subject TEXT NOT NULL,     -- di chi: il setup, o 'network'
  kind    TEXT NOT NULL,     -- `notify.nina_alerts.Kind`, `notify.app_alerts.Alert`, `notify.research_alerts`
  episode TEXT NOT NULL,     -- la notte e cio' che lo distingue
  told    INTEGER NOT NULL CHECK (told IN (0, 1)),  -- 0: spento, vecchio o detto da un altro
  said_at TEXT NOT NULL,
  PRIMARY KEY (alert, subject, kind, episode)
) STRICT, WITHOUT ROWID;

-- RILEVATO. I guasti di AstroLog in corso (`db/troubles.py`): chi li trova li scrive, chi passa li
-- toglie. Fuori dal backup.
CREATE TABLE troubles (
  what  TEXT NOT NULL CHECK (what IN ('backup', 'disk', 'folder', 'key')),
  about TEXT NOT NULL,       -- la cartella, il servizio; '' per gli altri
  since TEXT NOT NULL,
  PRIMARY KEY (what, about)
) STRICT, WITHOUT ROWID;

-- RILEVATO. I messaggi in attesa di partire, uno per dispositivo: chi non passa si riprova finche'
-- e' una notizia. Fuori dal backup.
CREATE TABLE push_queue (
  id           INTEGER PRIMARY KEY,
  device_id    INTEGER NOT NULL REFERENCES push_devices (id) ON DELETE CASCADE,
  message_json TEXT NOT NULL CHECK (json_valid(message_json)),  -- `notify.push.Message`
  expires_at   TEXT NOT NULL,
  next_at      TEXT NOT NULL,
  tries        INTEGER NOT NULL CHECK (tries >= 0)
) STRICT;
CREATE INDEX push_queue_device ON push_queue (device_id);  -- DELETE di un dispositivo

-- DICHIARATO. Impostazioni > Setup, la notte del setup (piano-della-notte.md, "Impostazioni >
-- Planner e setup"; notte-col-plugin.md par. 5): avvio e fine, tempi, flip, flat. NULL: non scritto.
CREATE TABLE rig_night (
  rig_key          TEXT PRIMARY KEY CHECK (rig_key <> ''),  -- come `projects.rig_key`
  start_event      TEXT CHECK (start_event IN ('sunset', 'civil', 'nautical', 'astronomical')),
  start_offset_min INTEGER CHECK (start_offset_min BETWEEN -180 AND 180),
  end_event        TEXT CHECK (end_event IN ('astronomical', 'nautical', 'civil', 'sunrise')),
  end_offset_min   INTEGER CHECK (end_offset_min BETWEEN -180 AND 180),
  cool_s         REAL CHECK (cool_s >= 0),    -- raffreddamento della camera
  unpark_s       REAL CHECK (unpark_s >= 0),
  open_s         REAL CHECK (open_s >= 0),    -- apertura di tetto o coperchio; 0: non c'e'
  park_s         REAL CHECK (park_s >= 0),
  close_s        REAL CHECK (close_s >= 0),
  warm_s         REAL CHECK (warm_s >= 0),    -- riscaldamento della camera
  slew_s         REAL CHECK (slew_s >= 0),    -- puntamento e centratura, per oggetto
  focus_s        REAL CHECK (focus_s >= 0),   -- un autofocus
  filter_s         REAL CHECK (filter_s >= 0),    -- un cambio filtro
  dither_s         REAL CHECK (dither_s >= 0),    -- un dither col settle
  download_s       REAL CHECK (download_s >= 0),  -- scaricamento di un frame
  focus_every_h    REAL CHECK (focus_every_h >= 0),  -- 0: mai
  flip_s         REAL CHECK (flip_s >= 0),
  panel_s          REAL CHECK (panel_s >= 0),     -- spostamento fra pannelli
  flat_s         REAL CHECK (flat_s >= 0),    -- flat di un filtro
  flat_on          INTEGER CHECK (flat_on IN (0, 1)),  -- «Flat a fine notte»
  -- scritti dall'utente finche' il plugin non manda quelli del profilo (`rig_profile.flip_said`)
  flip_pause_min   REAL CHECK (flip_pause_min >= 0),
  flip_after_min   REAL CHECK (flip_after_min >= 0),
  flip_max_min     REAL CHECK (flip_max_min >= 0),
  -- temperatura della camera per stagione meteorologica (NOAA); NULL: quella del profilo
  winter_temp_c    REAL CHECK (winter_temp_c BETWEEN -50 AND 30),  -- come `NightSetupIn`
  spring_temp_c    REAL CHECK (spring_temp_c BETWEEN -50 AND 30),
  summer_temp_c    REAL CHECK (summer_temp_c BETWEEN -50 AND 30),
  autumn_temp_c    REAL CHECK (autumn_temp_c BETWEEN -50 AND 30),
  -- Sole dei flat al cielo all'alba (notte-col-plugin.md par. 6); NULL: -10 (`night_flats`)
  sky_flat_sun_deg REAL CHECK (sky_flat_sun_deg >= -20 AND sky_flat_sun_deg < 0),
  flat_panel       INTEGER CHECK (flat_panel IN (0, 1)),  -- a mano, finche' il profilo non lo dice
  research_flip    INTEGER CHECK (research_flip IN (0, 1)),  -- flip nelle serie di Ricerca; NULL: No
  -- NEO e comete (ricerca.md): la scia ammessa e la parte del campo che possono attraversare
  streak_px        INTEGER CHECK (streak_px BETWEEN 1 AND 50),   -- NULL: automatica
  field_pct        INTEGER CHECK (field_pct BETWEEN 10 AND 100),  -- del lato corto; NULL: 80
  -- limite della guida (notte-col-plugin.md par. 6): quanto puo' allargare le stelle; NULL: 30
  guide_loss_pct   REAL CHECK (guide_loss_pct BETWEEN 5 AND 100),
  guide_limit_arcsec REAL CHECK (guide_limit_arcsec BETWEEN 0.5 AND 3),  -- NULL: da `rig_guide`
  CHECK ((start_event IS NULL) = (start_offset_min IS NULL)),
  CHECK ((end_event IS NULL) = (end_offset_min IS NULL))
) STRICT;

-- DICHIARATO. Dal plugin: gli ultimi valori del profilo di N.I.N.A. per setup (notte-col-plugin.md
-- par. 5), mandati in `nina` a ogni richiesta. NULL: nessuna richiesta lo ha detto.
CREATE TABLE rig_profile (
  rig_key    TEXT PRIMARY KEY CHECK (rig_key <> ''),  -- come `projects.rig_key`
  panel_said INTEGER CHECK (panel_said IN (0, 1)),    -- `rig_night.flat_panel` viene dal profilo
  -- i tre numeri del flip in `rig_night` vengono dal profilo: in sola lettura
  flip_said        INTEGER CHECK (flip_said IN (0, 1)),
  -- da questi i tempi automatici della carta (`night_setup.automatic`)
  focus_steps      REAL CHECK (focus_steps >= 0),    -- autofocus, passi iniziali
  focus_exposure_s REAL CHECK (focus_exposure_s >= 0),
  solve_exposure_s REAL CHECK (solve_exposure_s >= 0),  -- frame della risoluzione
  guide_settle_s   REAL CHECK (guide_settle_s >= 0),    -- assestamento dopo un dither
  camera_temp_c    REAL,
  camera_cool_min  REAL CHECK (camera_cool_min >= 0),
  camera_warm_min  REAL CHECK (camera_warm_min >= 0),
  wheel_positions  INTEGER CHECK (wheel_positions >= 0), -- posti della ruota; 0: senza ruota
  -- RILEVATO, non dal profilo: dalle pause fra i frame annunciati (`spine/download_times.py`)
  frame_gap_s      REAL CHECK (frame_gap_s >= 0),
  -- telescopio e camera per la posa della Ricerca (`research_formula`): vince la scheda del pezzo
  focal_mm         REAL CHECK (focal_mm > 0),
  focal_ratio      REAL CHECK (focal_ratio > 0),
  pixel_um         REAL CHECK (pixel_um > 0),
  camera_bit       INTEGER CHECK (camera_bit > 0),    -- del file, non del convertitore
  camera_gain      INTEGER CHECK (camera_gain >= 0),  -- quello di adesso
  camera_e_adu     REAL CHECK (camera_e_adu > 0)      -- elettroni per ADU del file a quel guadagno
) STRICT;

-- DICHIARATO. I passi finiti della notte con la loro durata, dal plugin (notte-col-plugin.md par. 8):
-- `passo_finito` di `POST /stanotte/stato`. Solo le notti che contano: le ultime dieci per passo.
CREATE TABLE night_steps (
  id           TEXT PRIMARY KEY CHECK (id <> ''),  -- uuid del plugin: due volte, conta uno
  rig_key      TEXT NOT NULL CHECK (rig_key <> ''),  -- come `projects.rig_key`
  night_date   TEXT NOT NULL,    -- la sera, come `night_events`
  step         TEXT NOT NULL,    -- com'e' scritto: 'puntamento', 'autofocus', 'dither', ...
  started_at   TEXT,             -- UTC al millisecondo con la Z
  duration_s   REAL NOT NULL CHECK (duration_s >= 0),
  attempts     INTEGER,          -- quelli fatti
  distance_deg REAL,             -- del puntamento
  filter_name  TEXT,             -- il posto della ruota in N.I.N.A.; di un cambio, quello d'arrivo
  filter_from  TEXT,
  trial        INTEGER NOT NULL CHECK (trial IN (0, 1)),  -- dalla sequenza di prova dei tempi
  arrived_at   TEXT NOT NULL
) STRICT;
CREATE INDEX night_steps_step ON night_steps (rig_key, step);  -- il conto a ogni arrivo

-- RILEVATO. Quanto dura ogni passo di un setup, da `night_steps` a ogni arrivo
-- (`spine/night_steps.py`): vale nei campi vuoti di `rig_night`.
CREATE TABLE rig_step_times (
  rig_key TEXT NOT NULL CHECK (rig_key <> ''),  -- come `projects.rig_key`
  field   TEXT NOT NULL,                        -- la colonna di `rig_night`
  seconds INTEGER NOT NULL CHECK (seconds >= 0),
  nights  INTEGER NOT NULL CHECK (nights >= 0),  -- le notti vere; 0: solo la prova
  PRIMARY KEY (rig_key, field)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. I filtri di un setup, posto per posto della ruota (attrezzatura.md, "I filtri del
-- setup"); senza ruota i posti sono solo l'ordine. Le righe di N.I.N.A. portano il nome del profilo.
CREATE TABLE rig_filters (
  rig_key    TEXT NOT NULL CHECK (rig_key <> ''),  -- come `projects.rig_key`
  position   INTEGER NOT NULL CHECK (position >= 0),
  nina_name  TEXT,     -- il nome del posto in N.I.N.A.; NULL: scritto a mano
  nina_was   TEXT,     -- il nome di prima, finche' il filtro non si riconferma
  filter_key TEXT,     -- `declarations.answer_key`; NULL: vuoto, o ignoto se da confermare
  confirmed  INTEGER NOT NULL CHECK (confirmed IN (0, 1)),
  CHECK (nina_name IS NOT NULL OR (confirmed = 1 AND nina_was IS NULL)),
  PRIMARY KEY (rig_key, position)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. Il piano di una notte per setup e sito (notte-col-plugin.md par. 1, 5): i blocchi
-- messi dal piano o a mano; il resto (fasce, conto, conflitti) si ricalcola a ogni richiesta.
CREATE TABLE night_plans (
  rig_key      TEXT NOT NULL,     -- come `projects.rig_key`
  site_id      INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  night_date   TEXT NOT NULL,     -- la data della sera nel fuso del sito (`clock.night_date`)
  kind         TEXT NOT NULL CHECK (kind IN ('deepsky', 'ricerca')),  -- due piani, sempre pronti
  blocks_json  TEXT NOT NULL CHECK (json_valid(blocks_json)),
  before_json    TEXT CHECK (before_json IS NULL OR json_valid(before_json)),  -- prima di Completa/Rifai
  changed_at   TEXT NOT NULL,     -- l'ultima modifica
  requested_at TEXT,              -- l'ultima richiesta del plugin; NULL: mai chiesto
  PRIMARY KEY (rig_key, site_id, night_date, kind)
) STRICT;

-- RILEVATO. L'ultimo piano chiesto dal plugin per setup e notte, com'era alla richiesta: si congela
-- (notte-col-plugin.md par. 1). Lo legge la Torre di controllo, senza rifare i conti.
CREATE TABLE asked_plans (
  setup_id         INTEGER NOT NULL REFERENCES rigs (id) ON DELETE CASCADE,
  site_id          INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
  night_date       TEXT NOT NULL,  -- come `night_plans`
  ends_at          TEXT,           -- la fine della notte, UTC; NULL: notte senza buio
  axis_start       TEXT,           -- la notte dei grafici, UTC; NULL: niente da disegnare
  axis_end         TEXT,
  min_altitude_deg REAL NOT NULL,  -- la soglia del giorno della richiesta
  blocks_json      TEXT NOT NULL CHECK (json_valid(blocks_json)),  -- `asked_plan.AskedBlock`
  asked_at         TEXT NOT NULL,
  PRIMARY KEY (setup_id, night_date)
) STRICT;

-- RILEVATO. Progetto di ogni frame grezzo (planner.md, "Avanzamento"; `spine/project_frames.py`):
-- stesso oggetto e setup, centro nel campo. Pannello 0: non mosaico, non risolto o campo ignoto.
CREATE TABLE project_frames (
  frame_id   INTEGER PRIMARY KEY REFERENCES frames (id) ON DELETE CASCADE,
  project_id INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
  panel      INTEGER NOT NULL CHECK (panel >= 0)
) STRICT;

CREATE INDEX project_frames_project ON project_frames (project_id);

-- RILEVATO. Ore di un progetto per pannello e filtro, scritte con `project_frames`: solo i frame
-- che contano (non copie, non scartati: selezione.md, "Le ore"). Le leggono Dashboard e Progetti.
CREATE TABLE project_hours (
  project_id    INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
  panel         INTEGER NOT NULL CHECK (panel >= 0),
  filter_key    TEXT NOT NULL,    -- come `project_goals`
  frames        INTEGER NOT NULL CHECK (frames > 0),
  integration_s REAL NOT NULL CHECK (integration_s >= 0),  -- i frame senza posa non sommano
  untimed       INTEGER NOT NULL CHECK (untimed >= 0),  -- quelli: si dicono, come l'Archivio (#141)
  PRIMARY KEY (project_id, panel, filter_key)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. I frame light annunciati dal plugin (notte-col-plugin.md par. 8), uno per posa salvata,
-- com'e' arrivato: `POST /stanotte/pose`. Fuori dal backup, come il piano: la scansione li rilegge.
CREATE TABLE announced_frames (
  id               TEXT PRIMARY KEY CHECK (id <> ''),  -- uuid del plugin: due volte, conta una
  setup_id         INTEGER,          -- `rigs.id` scelto nel plugin; senza legame: i setup si uniscono
  project_id       INTEGER REFERENCES projects (id) ON DELETE SET NULL,  -- NULL: fuori dal piano
  night_date       TEXT,             -- la sera del piano, se no dall'inizio nel fuso di casa
  block            TEXT,             -- il `tipo` del blocco com'e' scritto: 'oggetto', 'stelle', ...
  file_path        TEXT,             -- sul computer di N.I.N.A.: non e' un percorso di AstroLog
  file_name        TEXT,
  object_name      TEXT,
  ra_deg           REAL,             -- dell'oggetto o del pannello, J2000
  dec_deg          REAL,
  filter_name      TEXT,             -- il posto della ruota in N.I.N.A.
  filter_key       TEXT NOT NULL,    -- come `project_goals`: la riga del piano da cui viene
  exposure_s       REAL,
  binning          INTEGER,
  gain             REAL,
  "offset"         REAL,
  start_utc        TEXT,             -- come DATE-OBS, UTC al millisecondo con la Z
  mid_utc          TEXT,             -- come DATE-AVG, uguale
  width_px         INTEGER,
  height_px        INTEGER,
  sensor_temp_c    REAL,
  hfr_px           REAL,             -- di N.I.N.A.
  star_count       INTEGER,
  guide_rms_arcsec REAL,             -- il totale
  guide_ra_arcsec  REAL,             -- i due assi; NULL: il plugin non li dice
  guide_dec_arcsec REAL,
  median_adu       REAL,             -- il fondo: la mediana di N.I.N.A., ADU
  defocused        INTEGER CHECK (defocused IN (0, 1)),  -- sfocata apposta (stella luminosa); NULL: non detto
  arrived_at       TEXT NOT NULL
) STRICT;
CREATE INDEX announced_frames_project ON announced_frames (project_id);  -- DELETE di un progetto

-- RILEVATO. Chi c'e' negli elenchi interi della Ricerca, prima di ogni taglio, e da quando
-- (`astrolog.research.newcomers`): gli avvisi dicono chi e' nuovo.
CREATE TABLE research_newcomers (
  kind    TEXT NOT NULL CHECK (kind IN ('neo', 'cometa', 'supernova', 'campagna')),  -- il `tipo` del blocco
  name    TEXT NOT NULL,
  since   TEXT NOT NULL,               -- '' : era gia' nel primo elenco letto
  seen_at TEXT NOT NULL,               -- l'ultimo elenco che lo aveva
  PRIMARY KEY (kind, name)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Le ultime circolari dell'MPC (`astrolog.research.circulars`), tutte: quali parlano degli
-- oggetti dell'utente lo guardano gli avvisi.
CREATE TABLE research_circulars (
  number TEXT PRIMARY KEY,             -- "2026-Y123"
  day    TEXT NOT NULL,                -- il giorno che porta
  title  TEXT NOT NULL,                -- "C/2026 X5 (Wright)"
  key    TEXT NOT NULL,                -- l'oggetto, `register.key_of`
  fresh  INTEGER NOT NULL CHECK (fresh IN (0, 1))  -- 0: era gia' nella prima pagina letta
) STRICT, WITHOUT ROWID;

-- RILEVATO. Eventi e oggetti di Ricerca ripresi per intero (`spine/research_done.py`; ricerca.md,
-- «Gia' fatta»): la stella di un minimo esce dalle proposte di ogni setup, gli altri vanno in fondo.
CREATE TABLE research_done (
  kind       TEXT NOT NULL CHECK (kind IN ('minimo', 'transito', 'variabile', 'campagna', 'supernova', 'neo', 'cometa')),  -- il `tipo` del blocco
  name       TEXT NOT NULL,            -- come la chiama il suo elenco
  event_at   TEXT NOT NULL,            -- UTC: l'evento previsto; gli altri: il primo frame
  night_date TEXT NOT NULL,            -- la sera, come `announced_frames`
  PRIMARY KEY (kind, name, night_date, event_at)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. Errori e avvisi della notte mandati dal plugin (notte-col-plugin.md par. 8), uno per
-- evento: `POST /stanotte/stato`; piu' i cambi visti in `live_status` (id `live-...`). Li dicono il log e la Torre di controllo; fuori dal backup.
CREATE TABLE night_events (
  id           TEXT PRIMARY KEY CHECK (id <> ''),  -- uuid del plugin: due volte, conta uno
  setup_id     INTEGER,          -- come `announced_frames`
  project_id   INTEGER REFERENCES projects (id) ON DELETE SET NULL,  -- NULL: fuori da un blocco
  night_date   TEXT,             -- la sera del piano, se no dall'ora nel fuso di casa
  block        TEXT,             -- il `tipo` del blocco com'e' scritto
  happened_at  TEXT,             -- UTC al millisecondo con la Z
  kind         TEXT,             -- com'e' scritto: 'istruzione_fallita', 'sequenza_finita', ...
  level        TEXT,             -- com'e' scritto: 'info', 'avviso', 'errore'
  object_name  TEXT,
  instruction  TEXT,             -- fallita, nella lingua di N.I.N.A.
  attempts     INTEGER,          -- impostati nell'istruzione, non quelli fatti
  reason       TEXT,             -- il messaggio di N.I.N.A.
  device       TEXT,             -- scollegato: 'camera', 'montatura', ...
  outcome      TEXT,             -- di una sequenza finita: 'completata', 'fermata'
  focus_json   TEXT CHECK (json_valid(focus_json)),  -- `focus_run.FocusRun`; NULL: non e' un fuoco
  clock_error_s     REAL,        -- di un 'orologio': l'ora del computer meno quella del server; NULL: non misurata
  clock_precision_s REAL,        -- mezzo viaggio della domanda
  clock_vote   TEXT,             -- com'e' scritto: 'ottimo', ..., 'insufficiente'
  arrived_at   TEXT NOT NULL
) STRICT;
CREATE INDEX night_events_project ON night_events (project_id);  -- DELETE di un progetto

-- DICHIARATO. L'ultimo stato dal vivo di ogni setup (notte-col-plugin.md par. 8): `POST
-- /stanotte/vivo`, ogni 15 s, uno sopra l'altro. Le parole sono quelle del plugin.
CREATE TABLE live_status (
  setup_id         INTEGER PRIMARY KEY REFERENCES rigs (id) ON DELETE CASCADE,
  interval_s       REAL NOT NULL CHECK (interval_s > 0),
  said_at          TEXT NOT NULL,    -- orologio di N.I.N.A., UTC
  night_date       TEXT,             -- come `night_events`
  block            TEXT,
  object_name      TEXT,
  phase            TEXT,             -- 'in_corso', 'attesa', 'ferma'; 'prova': la prova dei tempi, solo gli apparecchi
  wait_ends_at     TEXT,
  exposing         INTEGER NOT NULL CHECK (exposing IN (0, 1)),
  exposure_start   TEXT,
  exposure_s       REAL,             -- NULL con `exposing`: fuoco o centratura
  exposure_filter  TEXT,
  exposure_binning INTEGER,
  guide_phase      TEXT,             -- 'guida', 'stella_persa', 'calibra', 'ferma'
  guide_rms_arcsec REAL,
  guide_ra_arcsec  REAL,
  guide_dec_arcsec REAL,
  camera_temp_c    REAL,
  cooler_pct       REAL,
  mount_phase      TEXT,             -- 'parcheggiata', 'in_movimento', 'insegue', 'ferma'
  pier_side        TEXT,             -- 'est', 'ovest': lo stato di puntamento del driver
  settled_side     TEXT,             -- il lato dell'ultima posa della sequenza sullo stesso oggetto
  air_temp_c       REAL,
  dew_point_c      REAL,
  disk_free_gb     REAL,             -- GiB
  roof             TEXT,             -- 'aperto', 'chiuso', 'in_movimento', 'errore'
  safe             INTEGER CHECK (safe IN (0, 1)),
  phase_since      TEXT,             -- da quando `phase`, `roof` e `safe` sono cosi', orologio di AstroLog
  roof_since       TEXT,
  safe_since       TEXT,
  arrived_at       TEXT NOT NULL     -- orologio di AstroLog: da qui si conta il fuori linea
) STRICT;

-- DICHIARATO. L'ultima miniatura di ogni setup, un JPEG gia' stirato da N.I.N.A. (par. 8).
CREATE TABLE live_pictures (
  setup_id   INTEGER PRIMARY KEY REFERENCES rigs (id) ON DELETE CASCADE,
  frame_id   TEXT NOT NULL,    -- `announced_frames.id`: puo' arrivare dopo, niente legame
  jpeg       BLOB NOT NULL,
  put_at     TEXT NOT NULL     -- quando e' arrivata
) STRICT;

-- RILEVATO. Le ore annunciate dei progetti aperti che la scansione non ha letto, scritte con
-- `project_hours` e a ogni annuncio (`spine/announced_hours.py`). Mai sommate a quelle fatte.
CREATE TABLE project_announced (
  project_id    INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
  panel         INTEGER NOT NULL CHECK (panel >= 0),
  filter_key    TEXT NOT NULL,    -- come `project_goals`
  night_date    TEXT NOT NULL,    -- '' senza data
  -- 'not_found': la scansione e' passata dopo la notte e il file non c'era
  state         TEXT NOT NULL CHECK (state IN ('provisional', 'not_found')),
  frames        INTEGER NOT NULL CHECK (frames > 0),
  integration_s REAL NOT NULL CHECK (integration_s >= 0),
  PRIMARY KEY (project_id, panel, filter_key, night_date, state)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Le notti di un progetto, scritte con `project_hours`: i frame che contano, il tempo e
-- quelli senza posa per notte; la scheda le legge (#141).
CREATE TABLE project_nights (
  project_id    INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
  night_id      INTEGER NOT NULL REFERENCES nights (id) ON DELETE CASCADE,
  frames        INTEGER NOT NULL CHECK (frames > 0),
  integration_s REAL NOT NULL CHECK (integration_s >= 0),
  untimed       INTEGER NOT NULL CHECK (untimed >= 0),
  PRIMARY KEY (project_id, night_id)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Ogni oggetto e setup con frame e senza progetto, scritte con `project_frames`: ore e
-- inquadratura del progetto che nascerebbe. Le legge il Planner (44.3) e la domanda (ADR 0052).
CREATE TABLE project_offers (
  catalog_slug  TEXT NOT NULL,
  rig_key       TEXT NOT NULL,
  rig_id        INTEGER NOT NULL,
  frames        INTEGER NOT NULL CHECK (frames > 0),  -- quelli che contano, come project_hours
  integration_s REAL NOT NULL CHECK (integration_s >= 0),
  last_night    TEXT,             -- la notte della sessione, prima di group local_night; NULL: nessuna
  nights        INTEGER CHECK (nights > 0),  -- notti distinte, le stesse; NULL: nessuna nota
  asked         INTEGER NOT NULL CHECK (asked IN (0, 1)),  -- nella domanda: prima lettura, no mosaico
  -- dai frame risolti (`project_offers.framing_of`, `mosaic_framing` per un mosaico confermato);
  -- NULL: i frame conteranno per nome. La griglia come `projects`: 1 x 1 al 20% senza inquadratura
  ra_deg        REAL CHECK (ra_deg >= 0 AND ra_deg < 360),
  dec_deg       REAL CHECK (dec_deg BETWEEN -90 AND 90),
  rotation_deg  REAL CHECK (rotation_deg >= 0 AND rotation_deg < 180),
  cols          INTEGER NOT NULL DEFAULT 1 CHECK (cols >= 1),
  "rows"        INTEGER NOT NULL DEFAULT 1 CHECK ("rows" >= 1),
  overlap_pct   REAL NOT NULL DEFAULT 20 CHECK (overlap_pct >= 0 AND overlap_pct < 100),
  CHECK ((ra_deg IS NULL) = (dec_deg IS NULL) AND (ra_deg IS NULL) = (rotation_deg IS NULL)),
  PRIMARY KEY (catalog_slug, rig_key)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Le ore per filtro di ogni coppia di `project_offers`, come `project_hours`.
CREATE TABLE project_offer_hours (
  catalog_slug  TEXT NOT NULL,
  rig_key       TEXT NOT NULL,
  filter_key    TEXT NOT NULL,    -- come `project_goals`
  frames        INTEGER NOT NULL CHECK (frames > 0),
  integration_s REAL NOT NULL CHECK (integration_s >= 0),
  untimed       INTEGER NOT NULL CHECK (untimed >= 0),  -- senza posa, come `project_hours`
  PRIMARY KEY (catalog_slug, rig_key, filter_key)
) STRICT, WITHOUT ROWID;

-- DICHIARATO. «Finito» nella domanda della prima lettura: la coppia resta in Archivio e esce
-- dalla domanda. «In corso» non si scrive qui: e' un progetto (`projects.origin`).
CREATE TABLE project_offer_answers (
  catalog_slug TEXT NOT NULL,
  rig_key      TEXT NOT NULL,     -- come `projects`: segue rinomina e unione del setup
  answered_at  TEXT NOT NULL,
  PRIMARY KEY (catalog_slug, rig_key)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Le misure di un progetto, tutti i filtri insieme: mediane sui frame che contano
-- (selezione.md, "Le ore"), scritte con quelle delle notti (`pipeline/night_measures.py`).
CREATE TABLE project_measures (
  project_id   INTEGER PRIMARY KEY REFERENCES projects (id) ON DELETE CASCADE,
  frames       INTEGER NOT NULL CHECK (frames > 0),  -- i frame con almeno una delle quattro
  fwhm_arcsec  REAL,               -- NULL: nessun frame risolto misurato
  fwhm_px      REAL,
  eccentricity REAL,
  sqm          REAL,
  -- `levels.sampling_class` sulla mediana in px (ADR 0022); NULL senza
  sampling     TEXT CHECK (sampling IN ('under', 'ideal', 'over'))
) STRICT;

-- RILEVATO. I mesi buoni di un progetto al sito di casa (planner.md, "Le soglie dell'utente";
-- `spine/project_seasons.py`): il 15 di ogni mese. `basis` dice come sono stati calcolati.
CREATE TABLE project_seasons (
  project_id INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
  month      INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
  basis      TEXT NOT NULL,     -- versione, anno, sito, centro, soglie: un altro la riscrive
  visible_s  INTEGER NOT NULL CHECK (visible_s >= 0),
  good       INTEGER NOT NULL CHECK (good IN (0, 1)),
  PRIMARY KEY (project_id, month)
) STRICT, WITHOUT ROWID;

-- RILEVATO. Il gruppo di un progetto e la sua prossima notte (planner.md, "La pagina Progetti";
-- `spine/project_ahead.py`): scritti una volta al giorno o a un gesto, la pagina li legge.
CREATE TABLE project_ahead (
  project_id     INTEGER PRIMARY KEY REFERENCES projects (id) ON DELETE CASCADE,
  basis          TEXT NOT NULL,   -- data, sito, mesi, soglie, ultima notte: un altro la riscrive
  grp            TEXT NOT NULL CHECK (grp IN ('running', 'waiting', 'stalled', 'finished')),
  back_month     INTEGER CHECK (back_month BETWEEN 1 AND 12),  -- in attesa: «torna buono a»
  stalled_since  TEXT,            -- fermo: l'ultima notte contata, o la creazione
  stalled_first  TEXT,            -- la corsa passata vuota, primo e ultimo mese: YYYY-MM
  stalled_last   TEXT,
  stalled_for_months INTEGER CHECK (stalled_for_months >= 0),  -- «fermo da»: mesi interi a oggi
  -- in corso: la prima notte da stanotte entro un anno; NULL senza sito o senza una notte
  next_night     TEXT,
  next_visible_s INTEGER CHECK (next_visible_s > 0),
  -- dalle bande dei filtri degli obiettivi; NULL: nessun obiettivo
  shooting       TEXT CHECK (shooting IN ('broadband', 'narrowband', 'mixed')),
  -- in corso: l'ultimo mese buono della stagione in corso, «finestra fino a»; NULL: nessuna fine
  window_until   INTEGER CHECK (window_until BETWEEN 1 AND 12),
  CHECK ((next_night IS NULL) = (next_visible_s IS NULL)),
  CHECK ((stalled_since IS NULL) = (grp <> 'stalled')),
  CHECK ((stalled_first IS NULL) = (grp <> 'stalled')),
  CHECK ((stalled_for_months IS NULL) = (grp <> 'stalled')),
  CHECK (back_month IS NULL OR grp = 'waiting')
) STRICT;

-- RILEVATO. Il cielo del catalogo e degli aggiunti al sito di casa (`spine/catalog_sky.py`):
-- matrici con gli oggetti sull'ultimo asse; il Planner legge, mai calcola.
CREATE TABLE catalog_sky (
  -- hours: minuti banda x verso x altezza; track, track_az, floor: a 15 min; window: primo e
  -- ultimo campione visibile per altezza; year, good: i mesi; season: fine e ritorno della stagione
  part      TEXT PRIMARY KEY CHECK (part IN (
    'hours', 'track', 'track_az', 'floor', 'window', 'year', 'good', 'season')),
  basis      TEXT NOT NULL,     -- versione, notte o anno, sito, soglie, catalogo, aggiunti
  night      TEXT,              -- hours e track: la notte; year e good: NULL
  keys_json  TEXT NOT NULL,     -- la chiave dell'oggetto di ogni colonna
  grid_json  TEXT NOT NULL,     -- gli altri assi: bande, versi, altezze; istanti; mesi
  dtype      TEXT NOT NULL,     -- numpy, es. '<i2'
  shape_json TEXT NOT NULL,
  data       BLOB NOT NULL      -- zlib dei numeri
) STRICT;

-- RILEVATO. Per oggetto del catalogo stanotte, con `catalog_sky`: punto piu' alto nel buio
-- astronomico, culminazione, Luna a mezzanotte (l'istante della sua regola, ADR 0034).
CREATE TABLE catalog_tonight (
  key         TEXT PRIMARY KEY,  -- `catalog_entries.slug` o `added:` + chiave
  highest_alt REAL,              -- NULL: nessun buio stanotte
  highest_at  TEXT,
  highest_az  REAL,              -- al campione piu' vicino: dice il verso
  transit_at  TEXT,              -- NULL: la culminazione cade fuori dalla notte
  transit_alt REAL,
  transit_az  REAL,
  moon_deg    INTEGER NOT NULL CHECK (moon_deg BETWEEN 0 AND 180),
  -- 1: piu' vicino alla Luna della Lorentziana della banda (ADR 0034), conta il buio senza Luna
  near_broad  INTEGER NOT NULL CHECK (near_broad IN (0, 1)),
  near_oiii   INTEGER NOT NULL CHECK (near_oiii IN (0, 1)),
  near_narrow INTEGER NOT NULL CHECK (near_narrow IN (0, 1)),
  CHECK ((highest_alt IS NULL) = (highest_at IS NULL)),
  CHECK ((highest_alt IS NULL) = (highest_az IS NULL)),
  CHECK ((transit_at IS NULL) = (transit_alt IS NULL)),
  CHECK ((transit_at IS NULL) = (transit_az IS NULL))
) STRICT, WITHOUT ROWID;

-- RILEVATO. Un progetto in corso stanotte (planner.md, "La carta della Dashboard";
-- `spine/project_tonight.py`): riscritto quando cambia la notte, il progetto o la previsione.
CREATE TABLE project_tonight (
  project_id  INTEGER PRIMARY KEY REFERENCES projects (id) ON DELETE CASCADE,
  basis       TEXT NOT NULL,      -- notte, sito, soglie, centro, bande, luce delle ore
  night_date  TEXT NOT NULL,
  -- known: ore di posa sapute; no_forecast: manca la previsione; no_place: senza sito, fuso o centro
  state       TEXT NOT NULL CHECK (state IN ('known', 'no_forecast', 'no_place')),
  transit     TEXT,               -- culminazione col Sole sotto l'orizzonte, ISO col fuso del sito
  moon_deg    INTEGER CHECK (moon_deg BETWEEN 0 AND 180),  -- dalla Luna a mezzanotte
  visible_s   INTEGER CHECK (visible_s >= 0),
  exposure_s  INTEGER CHECK (exposure_s >= 0),  -- trasparenza x secondi visibili, ora per ora
  CHECK ((state = 'known') = (exposure_s IS NOT NULL)),
  CHECK ((state = 'no_place') = (visible_s IS NULL))
) STRICT;

-- RILEVATO. Raffiche del setup (ADR 0039, misure.md, `pipeline/setup_gusts.py`): riga se il conto
-- regge. Il meteo non la legge ancora: 25 km/h fino al passo delle regole del meteo.
CREATE TABLE pipeline_setup_gusts (
  rig_id           INTEGER PRIMARY KEY REFERENCES rigs (id) ON DELETE CASCADE,
  calm_fwhm_arcsec REAL NOT NULL CHECK (calm_fwhm_arcsec > 0),
  uncertain_kmh    REAL NOT NULL CHECK (uncertain_kmh > 0),  -- il tempo di posa raddoppia
  -- il frame e' perso; NULL: oltre la raffica piu' forte misurata, non si estrapola
  unusable_kmh     REAL CHECK (unusable_kmh >= uncertain_kmh),
  hours            INTEGER NOT NULL CHECK (hours >= 10)  -- i punti del conto
) STRICT;

-- RILEVATO. Le stelle del setup a guida perfetta e la sua guida di sempre, mediane delle ultime notti
-- (notte-col-plugin.md par. 6, `spine/guide_limit.py`, a fine giro): riga da tre notti in su.
CREATE TABLE rig_guide (
  rig_id              INTEGER PRIMARY KEY REFERENCES rigs (id) ON DELETE CASCADE,
  perfect_fwhm_arcsec REAL NOT NULL CHECK (perfect_fwhm_arcsec > 0),
  guide_rms_arcsec    REAL NOT NULL CHECK (guide_rms_arcsec > 0),
  nights              INTEGER NOT NULL CHECK (nights >= 3)
) STRICT;

-- RILEVATO. Misure col cielo (pipeline/sky_measure.py, docs/domini/misure.md): una riga per frame
-- leggibile, riscritta all'arrivo della soluzione; sito e ora dalla scheda del file misurato.
CREATE TABLE pipeline_sky (
  frame_id      INTEGER PRIMARY KEY REFERENCES pipeline_measures (frame_id) ON DELETE CASCADE,
  solved        INTEGER NOT NULL CHECK (solved IN (0, 1)),  -- coordinate e scala dalla soluzione
  -- meta' posa UTC (inizio + posa/2; posa ignota: inizio); NULL: inizio non scritto
  mid_utc       TEXT CHECK (mid_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:'
    || '[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]+00:00'),
  -- apparente, al centro: soluzione, se no puntamento della scheda; NULL: sito, ora o punto ignoti
  altitude_deg  REAL CHECK (altitude_deg BETWEEN -90 AND 90),
  airmass       REAL CHECK (airmass >= 1),  -- Pickering 2002; NULL: sotto l'orizzonte
  hfd_arcsec    REAL CHECK (hfd_arcsec > 0),  -- px per scala risolta
  fwhm_arcsec   REAL CHECK (fwhm_arcsec > 0),
  off_axis_arcsec REAL,  -- aberrazione fuori asse di ASTAP per scala, con segno
  hfd_zenith_arcsec  REAL CHECK (hfd_zenith_arcsec > 0),  -- / airmass^0,6 (ESO)
  fwhm_zenith_arcsec REAL CHECK (fwhm_zenith_arcsec > 0),
  -- asse lungo come angolo di posizione, da Nord verso Est; asse del cielo piu' vicino
  angle_pa_deg  REAL CHECK (angle_pa_deg >= 0 AND angle_pa_deg < 180),
  angle_axis    TEXT CHECK (angle_axis IN ('ra', 'dec')),
  gradient_pa_deg REAL CHECK (gradient_pa_deg >= 0 AND gradient_pa_deg < 360),  -- lato chiaro
  -- lo stesso lato in otto punti, scritto qui perche' una lettura non calcola
  gradient_side TEXT CHECK (gradient_side IN ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')),
  -- Image Analysis par. 2.1.1, a meta' posa. Centro: da Nord verso Est; angolo orario in ore,
  -- negativo prima del transito, posto di data. NULL: centro, sito o ora ignoti
  azimuth_deg   REAL CHECK (azimuth_deg >= 0 AND azimuth_deg < 360),
  hour_angle_h  REAL CHECK (hour_angle_h >= -12 AND hour_angle_h < 12),
  -- Luna e Sole topocentrici, geometrici; distanza Luna-centro; illuminata 0-1, geocentrica.
  -- NULL: sito o ora ignoti (la distanza anche col centro ignoto)
  moon_altitude_deg   REAL CHECK (moon_altitude_deg BETWEEN -90 AND 90),
  moon_separation_deg REAL CHECK (moon_separation_deg BETWEEN 0 AND 180),
  moon_illumination   REAL CHECK (moon_illumination BETWEEN 0 AND 1),
  sun_altitude_deg    REAL CHECK (sun_altitude_deg BETWEEN -90 AND 90),
  -- il posto del conto: la scheda, se no il sito della notte, se no casa; cambiato, si rifa'
  site_lat_deg  REAL CHECK (site_lat_deg BETWEEN -90 AND 90),
  site_lon_deg  REAL CHECK (site_lon_deg BETWEEN -180 AND 180),
  computed_at   TEXT NOT NULL,
  CHECK (altitude_deg IS NULL OR mid_utc IS NOT NULL),
  CHECK ((azimuth_deg IS NULL) = (altitude_deg IS NULL)
    AND (hour_angle_h IS NULL) = (altitude_deg IS NULL)),
  CHECK ((moon_altitude_deg IS NULL) = (sun_altitude_deg IS NULL)
    AND (moon_illumination IS NULL) = (sun_altitude_deg IS NULL)
    AND (sun_altitude_deg IS NULL OR mid_utc IS NOT NULL)
    AND (moon_separation_deg IS NULL OR moon_altitude_deg IS NOT NULL)),
  CHECK (airmass IS NULL OR altitude_deg >= 0),
  CHECK (solved = 1 OR coalesce(hfd_arcsec, fwhm_arcsec, off_axis_arcsec, angle_pa_deg,
    gradient_pa_deg) IS NULL),
  CHECK ((hfd_zenith_arcsec IS NULL) = (hfd_arcsec IS NULL OR airmass IS NULL)),
  CHECK ((fwhm_zenith_arcsec IS NULL) = (fwhm_arcsec IS NULL OR airmass IS NULL)),
  CHECK ((angle_pa_deg IS NULL) = (angle_axis IS NULL))
) STRICT;

-- RILEVATO. Luminosita' del cielo, metodo di ASTAP (pipeline/sqm_measure.py, ADR 0022 punto 8);
-- nessuna riga: da misurare o non ammessa. Va via con la riga del cielo (soluzione dimenticata).
CREATE TABLE pipeline_sqm (
  frame_id      INTEGER PRIMARY KEY REFERENCES pipeline_sky (frame_id) ON DELETE CASCADE,
  file_id       INTEGER REFERENCES pipeline_files (id) ON DELETE SET NULL,  -- file letto
  -- no_altitude: sito, ora o posizione ignoti, o sotto l'orizzonte; pixel non letti
  outcome       TEXT NOT NULL CHECK (outcome IN ('measured', 'calibration_failed', 'no_altitude',
                  'unreadable')),
  catalogue     TEXT CHECK (catalogue IN ('d80', 'd50', 'd20', 'd05')),
  zero_point_mag REAL,              -- MZERO di ASTAP: magnitudine BP di 1 ADU del frame
  calibration_stars INTEGER CHECK (calibration_stars > 0),
  sky_adu       REAL,               -- moda dell'istogramma; a colori sui blocchi 2x2
  colour        INTEGER CHECK (colour IN (0, 1)),  -- misurata sui blocchi 2x2
  -- bias della camera a quell'offset (pipeline_camera_bias); NULL: non dichiarato
  bias_adu      REAL CHECK (bias_adu > 0),
  -- mag/arcsec^2 allo zenit; NULL: a colori senza bias, o cielo non sopra il bias
  sqm           REAL,
  duration_s    REAL CHECK (duration_s >= 0),
  computed_at   TEXT NOT NULL,
  CHECK ((outcome = 'measured') = (zero_point_mag IS NOT NULL)
    AND (zero_point_mag IS NULL) = (calibration_stars IS NULL)
    AND (zero_point_mag IS NULL) = (sky_adu IS NULL)),
  CHECK ((outcome IN ('measured', 'calibration_failed')) = (catalogue IS NOT NULL)
    AND (catalogue IS NULL) = (colour IS NULL)),
  CHECK (sqm IS NULL OR outcome = 'measured'),
  CHECK (sqm IS NULL OR colour = 0 OR bias_adu IS NOT NULL)
) STRICT;

-- DICHIARATO. Bias in ADU per lo SQM per grafia e offset della scheda (ADR 0021), offset NULL non
-- scritto; una grafia nuova lo eredita dalle sorelle concordi (`sqm_measure.inherit_biases`).
CREATE TABLE pipeline_camera_bias (
  camera   TEXT NOT NULL CHECK (camera <> ''),
  offset   INTEGER CHECK (offset >= 0),
  bias_adu REAL NOT NULL CHECK (bias_adu > 0)
) STRICT;
CREATE UNIQUE INDEX pipeline_camera_bias_key ON pipeline_camera_bias (camera, ifnull(offset, -1));

-- RILEVATO. Cielo del sito dai frame (pipeline/site_sky.py, docs/domini/sito.md): una riga per
-- sito con almeno una notte buona, riscritta intera da chi cambia frame, bias, filtri o siti.
CREATE TABLE site_sky_measures (
  site_id     INTEGER PRIMARY KEY REFERENCES sites (id) ON DELETE CASCADE,
  nights      INTEGER NOT NULL CHECK (nights > 0),  -- nei 12 mesi fino all'ultima notte
  months      INTEGER NOT NULL CHECK (months BETWEEN 1 AND 12),
  sqm         REAL,  -- livello annuo; NULL: notti in meno di 4 mesi, o un buco oltre 3
  first_night TEXT NOT NULL,
  last_night  TEXT NOT NULL,
  -- i 12 mesi fino all'ultima notte, dal piu' vecchio: [{month 1-12, measured}]
  marks_json  TEXT NOT NULL,
  computed_at TEXT NOT NULL,
  CHECK (first_night <= last_night)
) STRICT;

-- RILEVATO. Perche' un sito non ha notti misurate, scritto con site_sky_measures (passo 42.2):
-- no_camera_bias, frame che conterebbero col bias della camera. Nessuna riga: nessun motivo noto.
CREATE TABLE site_sky_missing (
  site_id     INTEGER PRIMARY KEY REFERENCES sites (id) ON DELETE CASCADE,
  reason      TEXT NOT NULL CHECK (reason IN ('no_camera_bias')),
  computed_at TEXT NOT NULL
) STRICT;

-- RILEVATO. Misure di una notte per oggetto e filtro (NULL: tutti), frame contati come Notti;
-- ognuno presta quelle del suo id finche' ha un file presente non rotto (ADR 0049).
CREATE TABLE night_measures (
  night_id  INTEGER NOT NULL REFERENCES nights (id) ON DELETE CASCADE,
  object_id INTEGER REFERENCES objects (id) ON DELETE CASCADE,
  filter_id INTEGER REFERENCES filters (id) ON DELETE CASCADE,
  -- 1: i frame che non nominano un filtro, un insieme loro (filter_id NULL)
  unfiltered INTEGER NOT NULL CHECK (unfiltered IN (0, 1) AND (unfiltered = 0 OR filter_id IS NULL)),
  key       TEXT NOT NULL,  -- la colonna della misura (measure_list.MEASURES)
  frames    INTEGER NOT NULL CHECK (frames > 0),  -- i frame del gruppo, quelli della pagina
  measured  INTEGER NOT NULL CHECK (measured BETWEEN 0 AND frames),  -- quelli col valore
  median    REAL,  -- NULL: nessun valore
  q1        REAL,  -- quartili di tipo 7 (units.quantile)
  q3        REAL,
  low       REAL,  -- il valore piu' basso e il piu' alto: una scala per tutte le righe
  high      REAL,
  -- 24 mediane in ordine di ripresa, ognuna sul suo tratto di frame; NULL sotto 4 valori
  trend     TEXT CHECK (trend IS NULL OR (json_valid(trend) AND json_type(trend) = 'array')),
  -- il giudizio della mediana con la regola del frame: tilt (ADR 0044), campionamento (ADR 0022)
  verdict   TEXT CHECK (verdict IN ('go', 'marginal', 'nogo',
    'under', 'ideal', 'over')),
  -- 1: fondo, rumore, SQM con valori da piu' filtri: si confrontano solo per filtro (MisureFrame 236)
  per_filter INTEGER NOT NULL CHECK (per_filter IN (0, 1)),
  -- perche' lo SQM manca all'insieme, se i frame misurati lo dicono (MisureFrame 236); NULL: altro
  silent    TEXT CHECK (silent IN ('sqm_not_this_filter', 'needs_camera_bias')),
  CHECK (silent IS NULL OR (key = 'sqm' AND median IS NULL)),
  CHECK ((median IS NULL) = (measured = 0) AND (median IS NULL) = (q1 IS NULL)
    AND (q1 IS NULL) = (q3 IS NULL) AND (q1 IS NULL) = (low IS NULL)
    AND (low IS NULL) = (high IS NULL) AND (median IS NOT NULL OR verdict IS NULL))
) STRICT;
CREATE UNIQUE INDEX night_measures_key ON night_measures
  (night_id, COALESCE(object_id, -1), COALESCE(filter_id, -1), unfiltered, key);

-- RILEVATO. Lo stato di ogni gruppo di `night_measures`, scritto con lei.
CREATE TABLE night_measure_groups (
  night_id   INTEGER NOT NULL REFERENCES nights (id) ON DELETE CASCADE,
  object_id  INTEGER REFERENCES objects (id) ON DELETE CASCADE,
  filter_id  INTEGER REFERENCES filters (id) ON DELETE CASCADE,
  unfiltered INTEGER NOT NULL CHECK (unfiltered IN (0, 1) AND (unfiltered = 0 OR filter_id IS NULL)),
  frames     INTEGER NOT NULL CHECK (frames > 0),
  pending    INTEGER NOT NULL CHECK (pending BETWEEN 0 AND frames),  -- senza misura, ancora
  -- cosa cambia fra i misurati (camera, gain, exposure) coi valori, i numeri dal piu' grande
  -- (tavola MisureFrame `nonConf`); vuoto: fondo e rumore si confrontano
  differs_values TEXT NOT NULL
    CHECK (json_valid(differs_values) AND json_type(differs_values) = 'object'),
  -- i frame col lato del pilastro scritto (PIERSIDE), a est e a ovest (tavola MisureFrame 248)
  pier_east  INTEGER NOT NULL CHECK (pier_east >= 0),
  pier_west  INTEGER NOT NULL CHECK (pier_west >= 0 AND pier_east + pier_west <= frames)
) STRICT;
CREATE UNIQUE INDEX night_measure_groups_key ON night_measure_groups
  (night_id, COALESCE(object_id, -1), COALESCE(filter_id, -1), unfiltered);

-- RILEVATO. Le ore di Statistiche (statistiche.md): notte x setup x oggetto x filtro (NULL: non si
-- sa), sui frame contati come Notti; scritte da `pipeline/night_rigs.py` con `night_measures`.
CREATE TABLE night_rig_shots (
  night_id      INTEGER NOT NULL REFERENCES nights (id) ON DELETE CASCADE,
  rig_id        INTEGER REFERENCES rigs (id) ON DELETE CASCADE,
  object_id     INTEGER REFERENCES objects (id) ON DELETE CASCADE,
  filter_id     INTEGER REFERENCES filters (id) ON DELETE CASCADE,
  frames        INTEGER NOT NULL CHECK (frames > 0),
  integration_s REAL NOT NULL CHECK (integration_s >= 0),
  untimed       INTEGER NOT NULL CHECK (untimed BETWEEN 0 AND frames)  -- senza posa scritta
) STRICT;
CREATE UNIQUE INDEX night_rig_shots_key ON night_rig_shots
  (night_id, COALESCE(rig_id, -1), COALESCE(object_id, -1), COALESCE(filter_id, -1));

-- RILEVATO. Le misure di una notte x setup, scritte con `night_rig_shots`: FWHM e HFD allo zenit,
-- eccentricita', SQM con la Luna sotto -5 gradi e con la Luna sopra l'orizzonte (site_sky.py).
CREATE TABLE night_rig_measures (
  night_id   INTEGER NOT NULL REFERENCES nights (id) ON DELETE CASCADE,
  rig_id     INTEGER REFERENCES rigs (id) ON DELETE CASCADE,
  key        TEXT NOT NULL CHECK (key IN ('fwhm_zenith_arcsec', 'hfd_zenith_arcsec',
    'eccentricity', 'sqm_dark', 'sqm_moon')),
  measured   INTEGER NOT NULL CHECK (measured >= 0),
  median     REAL,                                 -- NULL: solo frame senza massa d'aria
  q1         REAL,                                 -- quartili di tipo 7 (units.quantile)
  q3         REAL,
  no_airmass INTEGER NOT NULL CHECK (no_airmass >= 0),  -- misurati, ma senza massa d'aria: fuori
  CHECK ((median IS NULL) = (measured = 0) AND (median IS NULL) = (q1 IS NULL)
    AND (q1 IS NULL) = (q3 IS NULL))
) STRICT;
CREATE UNIQUE INDEX night_rig_measures_key ON night_rig_measures
  (night_id, COALESCE(rig_id, -1), key);

-- RILEVATO. Il cielo senza Luna di una notte ora per ora (l'ora dell'orologio del sito), scritto
-- con `night_rig_shots`: la curva della notte di Statistiche.
CREATE TABLE night_sky_hours (
  night_id INTEGER NOT NULL REFERENCES nights (id) ON DELETE CASCADE,
  hour     INTEGER NOT NULL CHECK (hour BETWEEN 0 AND 23),
  frames   INTEGER NOT NULL CHECK (frames > 0),
  sqm      REAL NOT NULL,                          -- la mediana dei frame di quell'ora
  PRIMARY KEY (night_id, hour)
) STRICT;

-- RILEVATO. Le misure di una riga dell'Archivio (oggetto fuori dai mosaici, o mosaico, o un suo
-- pannello), per produzione o tutte, notte (NULL: tutte) e filtro; scritte con `night_measures`.
CREATE TABLE object_measures (
  object_id   INTEGER REFERENCES objects (id) ON DELETE CASCADE,
  mosaic_key  TEXT,
  -- un pannello del mosaico (la linguetta della finestra), di tutte le produzioni; NULL: tutto
  panel_id    INTEGER REFERENCES panels (id) ON DELETE CASCADE,
  -- 1: tutte le produzioni della riga (ottica e camera NULL); 0: quella di ottica e camera
  every_production INTEGER NOT NULL CHECK (every_production IN (0, 1)),
  optics_id   INTEGER REFERENCES instruments (id) ON DELETE CASCADE,
  camera_id   INTEGER REFERENCES instruments (id) ON DELETE CASCADE,
  night_id    INTEGER REFERENCES nights (id) ON DELETE CASCADE,
  filter_id   INTEGER REFERENCES filters (id) ON DELETE CASCADE,
  unfiltered  INTEGER NOT NULL CHECK (unfiltered IN (0, 1) AND (unfiltered = 0 OR filter_id IS NULL)),
  key         TEXT NOT NULL,
  frames      INTEGER NOT NULL CHECK (frames > 0),
  measured    INTEGER NOT NULL CHECK (measured BETWEEN 0 AND frames),
  median      REAL,
  q1          REAL,
  q3          REAL,
  low         REAL,
  high        REAL,
  trend       TEXT CHECK (trend IS NULL OR (json_valid(trend) AND json_type(trend) = 'array')),
  verdict     TEXT CHECK (verdict IN ('go', 'marginal', 'nogo',
    'under', 'ideal', 'over')),
  per_filter  INTEGER NOT NULL CHECK (per_filter IN (0, 1)),
  silent      TEXT CHECK (silent IN ('sqm_not_this_filter', 'needs_camera_bias')),  -- come sopra
  CHECK (silent IS NULL OR (key = 'sqm' AND median IS NULL)),
  CHECK ((object_id IS NULL) <> (mosaic_key IS NULL)),
  CHECK (panel_id IS NULL OR (mosaic_key IS NOT NULL AND every_production = 1)),
  CHECK (every_production = 0 OR (optics_id IS NULL AND camera_id IS NULL)),
  CHECK ((median IS NULL) = (measured = 0) AND (median IS NULL) = (q1 IS NULL)
    AND (q1 IS NULL) = (q3 IS NULL) AND (q1 IS NULL) = (low IS NULL)
    AND (low IS NULL) = (high IS NULL) AND (median IS NOT NULL OR verdict IS NULL))
) STRICT;
CREATE UNIQUE INDEX object_measures_key ON object_measures
  (COALESCE(object_id, -1), COALESCE(mosaic_key, ''), COALESCE(panel_id, -1), every_production,
   COALESCE(optics_id, -1), COALESCE(camera_id, -1), COALESCE(night_id, -1), COALESCE(filter_id, -1),
   unfiltered, key);
-- la lettura cerca con IS, che l'indice sui COALESCE non serve
CREATE INDEX object_measures_owner ON object_measures
  (object_id, mosaic_key, panel_id, every_production);

-- RILEVATO. Lo stato di ogni gruppo di `object_measures`, scritto con lei.
CREATE TABLE object_measure_groups (
  object_id   INTEGER REFERENCES objects (id) ON DELETE CASCADE,
  mosaic_key  TEXT,
  panel_id    INTEGER REFERENCES panels (id) ON DELETE CASCADE,
  every_production INTEGER NOT NULL CHECK (every_production IN (0, 1)),
  optics_id   INTEGER REFERENCES instruments (id) ON DELETE CASCADE,
  camera_id   INTEGER REFERENCES instruments (id) ON DELETE CASCADE,
  night_id    INTEGER REFERENCES nights (id) ON DELETE CASCADE,
  filter_id   INTEGER REFERENCES filters (id) ON DELETE CASCADE,
  unfiltered  INTEGER NOT NULL CHECK (unfiltered IN (0, 1) AND (unfiltered = 0 OR filter_id IS NULL)),
  frames      INTEGER NOT NULL CHECK (frames > 0),
  pending     INTEGER NOT NULL CHECK (pending BETWEEN 0 AND frames),
  differs_values TEXT NOT NULL
    CHECK (json_valid(differs_values) AND json_type(differs_values) = 'object'),
  pier_east   INTEGER NOT NULL CHECK (pier_east >= 0),  -- come in night_measure_groups
  pier_west   INTEGER NOT NULL CHECK (pier_west >= 0 AND pier_east + pier_west <= frames),
  CHECK ((object_id IS NULL) <> (mosaic_key IS NULL)),
  CHECK (panel_id IS NULL OR (mosaic_key IS NOT NULL AND every_production = 1)),
  CHECK (every_production = 0 OR (optics_id IS NULL AND camera_id IS NULL))
) STRICT;
CREATE UNIQUE INDEX object_measure_groups_key ON object_measure_groups
  (COALESCE(object_id, -1), COALESCE(mosaic_key, ''), COALESCE(panel_id, -1), every_production,
   COALESCE(optics_id, -1), COALESCE(camera_id, -1), COALESCE(night_id, -1), COALESCE(filter_id, -1),
   unfiltered);
CREATE INDEX object_measure_groups_owner ON object_measure_groups
  (object_id, mosaic_key, panel_id, every_production);  -- come object_measures_owner

-- DICHIARATO. «Lascia»: la classe misurata che l'utente non ha voluto; si ripropone solo se cambia.
CREATE TABLE site_sky_dismissed (
  site_id INTEGER PRIMARY KEY REFERENCES sites (id) ON DELETE CASCADE,
  bortle  INTEGER NOT NULL CHECK (bortle BETWEEN 1 AND 9)
) STRICT;

-- RILEVATO. Da filters.resolve: nome scritto -> forma standard o filtro tuo (per nome, che segue
-- la rinomina); entrambi NULL: da chiedere. Filtri e risposte: `filters`, `header_aliases`.
CREATE TABLE pipeline_filter_spellings (
  written     TEXT PRIMARY KEY,  -- uguale a pipeline_cards.filter: join senza calcolo
  key         TEXT NOT NULL,
  standard    TEXT CHECK (standard IN ('l', 'r', 'g', 'b', 'ha', 'oiii', 'sii', 'hb', 'ha_oiii',
    'sii_oiii', 'uvir', 'none')),
  filter_name TEXT
    REFERENCES filters (name) ON UPDATE CASCADE ON DELETE SET NULL,
  CHECK (standard IS NULL OR filter_name IS NULL)
) STRICT;
CREATE INDEX pipeline_filter_spellings_key ON pipeline_filter_spellings (key);

-- DICHIARATO. Anteprima di una produzione dell'Archivio, per nomi: regge backup e rinomina. Foto
-- in anteprime/<sha256>.jpg accanto al DB; mosaico: ottica e camera NULL (docs/domini/archivio.md).
CREATE TABLE production_previews (
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('object', 'mosaic')),
  owner_key  TEXT NOT NULL,                       -- la chiave della riga dell'Archivio
  optics     TEXT,
  camera     TEXT,
  sha256     TEXT NOT NULL CHECK (length(sha256) = 64 AND sha256 NOT GLOB '*[^0-9a-f]*'),
  updated_at TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX production_previews_slot ON production_previews
  (owner_kind, owner_key, ifnull(optics, ''), ifnull(camera, ''));

-- RILEVATO. ADR 0048: le voci dei criteri dell'Archivio con nient'altro scelto, le loro righe.
-- Le scrive `archive_criteria.write`; la pagina le legge solo se `derived_fresh` le dice fresche.
CREATE TABLE archive_options (
  key   TEXT NOT NULL CHECK (key IN ('year', 'type', 'constellation', 'filter', 'form', 'site',
          'optics', 'camera', 'catalog', 'project')),
  value TEXT NOT NULL,
  rows  INTEGER NOT NULL CHECK (rows >= 0),
  PRIMARY KEY (key, value)
) STRICT;

-- RILEVATO. ADR 0048, passo 6.19.1: le righe dell'Archivio senza periodo, sito o attrezzatura
-- scelti, con ore e ultima notte. Colonne come `archive.ROWS`, ANY perche' tornino tali e quali.
CREATE TABLE archive_rows (
  row_key       TEXT PRIMARY KEY,
  id            ANY,
  mosaic_key    ANY,
  catalog_slug  ANY,
  primary_name  ANY,
  catalog_name  ANY,
  constellation ANY,
  type_code     ANY,
  common_name   ANY,
  catalog       ANY,
  designation   ANY,
  panels        ANY,
  frames        ANY,
  integration_s ANY,
  untimed       ANY,
  last_night    ANY
) STRICT;

-- RILEVATO. ADR 0048: le produzioni di ogni riga, per id di ottica e camera; i nomi in lettura.
CREATE TABLE archive_productions (
  row_key       TEXT NOT NULL,
  optics_id     INTEGER,
  camera_id     INTEGER,
  frames        INTEGER NOT NULL,
  integration_s ANY NOT NULL,
  untimed       ANY
) STRICT;
CREATE INDEX archive_productions_row ON archive_productions (row_key);

-- RILEVATO. Tavola v83, `project_frames.write`: riga dell'Archivio per setup; finita se ogni frame
-- e' in un progetto chiuso o in un Finito della prima lettura (`month_only`). Regole: archivio.md.
CREATE TABLE archive_finished (
  row_key         TEXT NOT NULL,
  rig_id          INTEGER NOT NULL,
  optics_id       INTEGER,
  camera_id       INTEGER,
  finished_on     TEXT,
  month_only      INTEGER CHECK (month_only IN (0, 1)),
  project_id      INTEGER,
  production_done INTEGER NOT NULL CHECK (production_done IN (0, 1)),
  PRIMARY KEY (row_key, rig_id),
  CHECK ((finished_on IS NULL) = (month_only IS NULL))
) STRICT;

-- RILEVATO. ADR 0048: i filtri di ogni produzione.
CREATE TABLE archive_production_filters (
  row_key       TEXT NOT NULL,
  optics_id     INTEGER,
  camera_id     INTEGER,
  filter_id     INTEGER NOT NULL,
  frames        INTEGER NOT NULL,
  integration_s ANY NOT NULL,
  untimed       INTEGER NOT NULL CHECK (untimed >= 0)
) STRICT;
CREATE INDEX archive_production_filters_row ON archive_production_filters (row_key);

-- RILEVATO. ADR 0048: i filtri di ogni riga; `row_key` NULL, i frame che nessuna riga ha preso.
CREATE TABLE archive_row_filters (
  row_key       TEXT,
  filter_id     INTEGER NOT NULL,
  frames        INTEGER NOT NULL,
  integration_s ANY NOT NULL,
  untimed       INTEGER NOT NULL CHECK (untimed >= 0)
) STRICT;
CREATE INDEX archive_row_filters_row ON archive_row_filters (row_key);

-- RILEVATO. ADR 0048: l'archivio intero e i frame senza oggetto, una riga sola.
CREATE TABLE archive_whole (
  frames             INTEGER NOT NULL,
  integration_s      ANY NOT NULL,
  untimed            ANY,
  nights             INTEGER NOT NULL,
  left_frames        INTEGER NOT NULL,
  left_integration_s ANY NOT NULL,
  left_untimed       ANY
) STRICT;

-- RILEVATO. ADR 0048: le notti di ogni oggetto, per Cerca.
CREATE TABLE archive_object_nights (
  object_id INTEGER NOT NULL,
  night_id  INTEGER NOT NULL,
  PRIMARY KEY (object_id, night_id)
) STRICT, WITHOUT ROWID;

-- RILEVATO. ADR 0048: una riga per tabella derivata fresca: la scrive chi la riscrive, la toglie
-- SQLite a ogni scrittura di un suo ingresso. Senza la riga, chi legge conta dalle tabelle vere.
CREATE TABLE derived_fresh (
  -- `archive_options` vale per tutte le `archive_*`: uno scrittore, gli stessi ingressi
  name TEXT PRIMARY KEY CHECK (name IN ('archive_options'))
) STRICT;

-- Gli ingressi delle tabelle `archive_*`: frame, oggetti e loro nomi, catalogo, risposte sui
-- mosaici, notti, setup, filtri. Siti e strumenti no: id nella tabella, nome in lettura.
CREATE TRIGGER archive_options_frame_in AFTER INSERT ON frames BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_frame_out AFTER DELETE ON frames BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_frame_moved AFTER UPDATE OF copy_of, set_aside, mosaic_key, panel_id,
  object_id, night_id, rig_id, filter_id, exposure_s, image_type ON frames BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_name_in AFTER INSERT ON object_names BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_name_out AFTER DELETE ON object_names BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_name_moved AFTER UPDATE OF object_id, name, is_primary
  ON object_names BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_object_in AFTER INSERT ON objects BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_object_out AFTER DELETE ON objects BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_object_moved AFTER UPDATE OF catalog_slug ON objects BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
-- il catalogo si scrive solo intero e segna la sua versione: un trigger per voce lo rallenta 4 volte
CREATE TRIGGER archive_options_catalog_in AFTER INSERT ON catalog_version BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_catalog_moved AFTER UPDATE ON catalog_version BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_answer_in AFTER INSERT ON declarations
  WHEN NEW.entity_type = 'mosaic' BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_answer_out AFTER DELETE ON declarations
  WHEN OLD.entity_type = 'mosaic' BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_answer_moved AFTER UPDATE ON declarations
  WHEN NEW.entity_type = 'mosaic' OR OLD.entity_type = 'mosaic' BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_night_in AFTER INSERT ON nights BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_night_out AFTER DELETE ON nights BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_night_moved AFTER UPDATE OF night_date, site_id ON nights BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_rig_in AFTER INSERT ON rigs BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_rig_out AFTER DELETE ON rigs BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_rig_moved AFTER UPDATE OF optics_id, camera_id ON rigs BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_filter_in AFTER INSERT ON filters BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_filter_out AFTER DELETE ON filters BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_filter_moved AFTER UPDATE OF name, is_none ON filters BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
-- un progetto aperto toglie i suoi frame dall'Archivio (`counts.ALONE`); i frame che tiene li
-- guarda `project_frames.write`, che li riscrive interi
CREATE TRIGGER archive_options_project_out AFTER DELETE ON projects BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;
CREATE TRIGGER archive_options_project_moved AFTER UPDATE OF finished_at ON projects BEGIN
  DELETE FROM derived_fresh WHERE name = 'archive_options'; END;

-- RILEVATO. ADR 0048: camera e offset che i file dei frame scrivono, con quanti frame. Le
-- riscrive `night_measures.rebuild` col ponte da cui vengono; Attrezzatura le legge e basta.
CREATE TABLE camera_offsets (
  camera_id INTEGER NOT NULL REFERENCES instruments (id) ON DELETE CASCADE,
  camera    TEXT NOT NULL CHECK (camera <> ''),
  offset    INTEGER CHECK (offset >= 0),
  frames    INTEGER NOT NULL CHECK (frames > 0)
) STRICT;
CREATE UNIQUE INDEX camera_offsets_key ON camera_offsets (camera_id, camera, ifnull(offset, -1));
