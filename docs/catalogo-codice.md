# Catalogo del codice

Generato da `tools/catalogo_codice.py --scrivi`: non si scrive a mano. Si legge prima di
scrivere codice nuovo; `python tools/simili.py` mostra le 5 voci piu' simili a ogni
voce nuova del diff, e per classi e tipi anche quelle con meta' dei campi in comune.
Fuori: funzioni e tipi annidati (stanno nel corpo della loro voce), tools/ e test.

Voci: 6600 (funzioni 2917, componenti 405, costanti 1995, classi 721, metodi 163, tipi 399).

## backend/astrolog/__main__.py

- `main` funzione: Starts the app: logging, one instance per data folder, access token, then the web server.

## backend/astrolog/api/app.py

- `OPEN_PATHS` costante: API docs paths served without the token
- `TOKEN_HEADER` costante: Request header carrying the desktop's access token.
- `_WEATHER_TICK_S` costante: a site declared now gets its forecast at once, not at the next three-hour round.
- `_catalog_step` funzione: Seconds of work: in the round only, never at start nor inside a gesture.
- `_is_open` funzione: Docs, pages and the page's files are public artefacts, not data.
- `_lifespan` funzione: App lifespan: starts the scan, weather and orbit threads as asked; on close stops and joins every job and thread.
- `_load_catalog` funzione: A catalog that fails to load does not stop the app: the archive still works without names (what is left in place is the contract of GET /api/health).
- `_readable_id` funzione: The client is generated from these ids: FastAPI's default (`review_api_v1_review_get`) would leak into it, and renaming later breaks its users.
- `_scan_round` funzione: Scans the active folders one after the other, waiting for each reading; stops when asked.
- `_scheduler` funzione: Background loop: every `every_s` seconds a scan round over the active folders, until stop.
- `_tonight_at_start` funzione: At start: tonight's sky and projects, the nights' Moon, the archive criteria rewritten.
- `_tonight_step` funzione: Tonight's sky written before anyone reads it: at start and every round (#96).
- `_weather_round` funzione: One weather round: climate, Moon calendar, tonight's and catalog sky, night setups, forecast when due, one history step; each failure logged apart.
- `_weather_scheduler` funzione: Climate, forecast when `forecast.Cadence` says so, and one step of history: each on its own, so a fallen one is logged and what was there stays.
- `create_app` funzione: `hosts` are allowed besides localhost (the NAS's name and address); with `token` every API request must carry it in `X-AstroLog-Token` (desktop).

## backend/astrolog/api/archive.py

- `PREVIEW_PATH` costante: route of a photo place's preview, under /api/v1
- `_filters_and_productions` funzione: `({row key: filters}, {row key: productions})`: written ones with nothing narrowing.
- `_id` funzione: An instrument id as written in a production key: its number, or `none` when missing.
- `_previews` funzione: One place per production, in their order; a mosaic's one place is of all of them.
- `_row_finished` funzione: An archive row's finished label from its productions, or None when none is finished.
- `archive_page` funzione: The archive rows -- confirmed objects and mosaics -- with each one's filters, in the order `sort` chooses, narrowed by the criteria. A repeated criterion is either (`?year=2024&year=2025`), different criteria hold together.
- `items_of` funzione: One query per kind of row for the whole page; an object row carries only its frames outside mosaics, like its hours. Nothing narrowing, what `archive_rows` wrote while fresh.
- `url_of` funzione: The one address of a photo place, for reading, putting and removing (`api/previews.py`): the page never builds it.

## backend/astrolog/api/backup.py

- `_USER_WRITES` costante: What the user says, not what the app does on its own: scans, the pipeline, the weather refresh and the probe are left out. A rule, not a list of routes, as `app._is_open`.
- `_folders_here` funzione: Each path as adding it would store it. One refused but not here comes back anyway: a path of the other machine, kept for the move (ADR 0017).
- `_home_zone` funzione: Time zone of the home site, on a connection of its own; None without a home site.
- `_moon_follows` funzione: A Moon rule or a planner altitude from the file judges at once, as from the settings page.
- `_status` funzione: The answers' file state: offer, last counts, readability, path, size and written day.
- `backup_status` funzione: The answers' file next to the database: when it was last written and what it carries.
- `decline_backup` funzione: Starts from scratch: the offer is not made again while the app runs, and the first answer rewrites the file, after which a database with answers is never offered one.
- `export_backup` funzione: The answers as a file to take to another computer, **without the service keys**: whoever has the file does not get them; nor the solver path, wrong on another computer. The productions' previews travel inside it, the photos too (ADR 0017). Import it there with `POST /backup/import`.
- `import_backup` funzione: Puts back the answers of a file exported elsewhere, sent as its JSON content: adds and updates, deletes nothing, so it is safe on a database already in use.
- `is_user_write` funzione: Whether a request writes one of the user's answers, so the backup file must follow.
- `offered_on_start` funzione: Offered while the database holds no answer: new, or recreated by `tools/reset_db.py` before the app started. On one with answers the file is its own.
- `restore_backup` funzione: Puts back the answers of the file beside the database: settings, sites, folders, the pieces and filters written by hand, the names learnt and every answer of Da confermare. Nothing derived is in the file: the next scan rebuilds frames, rigs and nights.
- `rewrite` funzione: Its own connection: the request's is closed by the time the answer is out.

## backend/astrolog/api/camera_bias.py

- `declare_offset_bias` funzione: The bias of a camera of the page at one offset: it goes to every way its files write that camera, and their shots' sky brightness is written again.
- `declare_restored` funzione: A backup's biases rewrite their shots' sky brightness, as declaring them does: the spine restores the row, it cannot reach the new pipeline (ADR 0030).

## backend/astrolog/api/deps.py

- `get_db` funzione: Route dependency: one database connection per request, closed when the answer is out.

## backend/astrolog/api/folders.py

- `PROBE_SECONDS` costante: "10 seconds is about the limit for keeping the user's attention focused on the dialogue" (Nielsen, *Response Times: The 3 Important Limits*, 1993); checked between folders.
- `_Probe` classe: One question to one root; the answer stays on the thread that got it.
- `_Probe.__init__` metodo: A daemon thread for `root`, its answer None until `run` has asked.
- `_Probe.run` metodo: Asks whether the root can be read, and keeps the answer on the thread.
- `_SELECT` costante: Registered folders with their id, name, root path, creation time and frame count.
- `_contains` funzione: The 409 `folder_contains` refusal, listing the registered folders the path would hold.
- `_inside` funzione: The 409 `folder_inside` refusal: the path lies inside an already registered folder.
- `_move` funzione: Waiting marks are rewritten in the retirement's transaction: one written with stale marks cannot be repaired by repeating it, which returns early as already retired.
- `_moved_here` funzione: Only a folder that is gone (retired, or not answering) can have moved: one still reachable holding the same files is a copy.
- `_out` funzione: A folder row for the API, with whether its root answers now.
- `_overlapping` funzione: A registered folder that overlaps the new path: its id, root path and frame count.
- `_overlaps` funzione: Active roots `root` sits inside, and those it holds. A file there: none.
- `_reachable` funzione: Every folder asked at once under one deadline: one that has not answered when time is up is `None`, and its thread is left behind instead of holding the answer; the next call joins it.
- `_refuse_overlap` funzione: Inside an active folder: refused. Around some: asked, until the answer names them all.
- `_register` funzione: Overlap seen only on disk (link, share and letter): refused as the one written is.
- `_same_folder_at` funzione: The folder's row and the canonical `root_path`, if its files are there; else the refusal.
- `browse` funzione: The subfolders to choose from inside the data root: on a NAS in Docker the user does not know which path the folder has inside the container, and picks it instead of typing it. Without a root (the desktop) nothing is listed: 409 `no_data_root`. No pages: these are the subfolders of a single folder, not the archive.
- `check_move` funzione: Would `move` take this place? Same answer and refusals as `move`, nothing written: the settings' Verifica, before Usa questo percorso.
- `create_folder` funzione: Registers a folder; registering a retired one again reactivates it. One holding registered folders replaces them only when `replaces` names exactly those: their frames, files and answers pass to it (`folder_move.absorb`), so a scan reads only the files outside them.
- `list_folders` funzione: The active folders (the retired ones do not appear). All are asked at once whether they answer, under one deadline of `PROBE_SECONDS`: one that has not answered by then is `reachable: false`, so a dead network share cannot hold the list.
- `move_folder` funzione: The folder's files are now at `root_path`: same folder, so frames, scans and the answers on its folders follow it. Only to a place with the same files (`pipeline/recognise.same_files`); a retired folder comes back (`reactivated`).
- `path_info` funzione: How paths are shaped on THIS machine, and whether there is a confined data root.
- `probe` funzione: Looks at a path without registering it. It also counts the online-only FITS: they are there, even if not on the disk, and whoever keeps the archive under OneDrive must not read "0" on the folder they have just chosen.
- `retire_folder` funzione: Retires: the app stops looking there. The frames stay. Idempotent.

## backend/astrolog/api/gear.py

- `_card` funzione: The index card of a rig: title and slots, from the row it already has.
- `_holds` funzione: Whether the rig's slot of that kind (optics, camera, mount...) is filled.
- `gear_list` funzione: The pieces you own, by kind, with the rigs and the filters.

## backend/astrolog/api/gear_write.py

- `_deleting` funzione: Runs a gear deletion in one write; a piece still used by frames or rigs becomes a 409.
- `_written` funzione: The work restarts only if some frame has to be redone.
- `add_filter` funzione: A filter you have not used yet, or that your files call in a way the app does not understand. A name you already own is a refusal, not a second filter.
- `add_instrument` funzione: A piece your files do not name: a guide scope, a reducer, a mount.
- `add_rig` funzione: A rig that has not imaged yet: its fingerprint, hence what the scan will find. One you already have, focal length within 5 %, is a refusal.
- `choose_rig_part` funzione: A part of a rig, chosen from its card. It is kept among the declarations like the name, and the rig's frames go back to `normalize`, which writes it on each: the mount on all of them, any other kind where the file names none.
- `choose_rig_spacers` funzione: A rig's spacers, all of them: the list replaces the one there is, empty takes them off. Kept among the declarations by name, so they follow a rename. No frame carries a spacer: nothing is requeued, and a spacer's hours are its rigs'.
- `delete_filter` funzione: A filter without frames. 409 `worker_busy`; 404 `not_found`, also for "no filter"; 409 `in_use` with `frames` and `rigs`.
- `delete_instrument` funzione: A piece without frames, with its card and its choices on the rigs (`in_rigs` says which it leaves). One frames carry is refused: no hour is lost, and a spelling of the same piece is merged instead.
- `edit_filter` funzione: The same functions as *Da confermare*.
- `edit_instrument` funzione: A piece's card, corrected from the page where it is read.
- `name_rig` funzione: A rig's name. It is kept among the declarations, not in the row: it comes back when the spine rebuilds the same rig.

## backend/astrolog/api/instrument_answer.py

- `CARD` costante: Card fields of each instrument kind, in reading order: common, own, then weight and notes.
- `FieldNotOfKindError` classe: A field that kind's card does not ask for; the route that exposes it makes it a 422.
- `FieldNotOfKindError.__init__` metodo: Names the kind and the stray fields; keeps the fields for the 422's detail.
- `_BACK_END` costante: Back-end fields of optics and reducers: image circle and back focus, mm.
- `_CAMERA_FRAMES` costante: Frames shot with a camera, through their rig; `focal_again` keeps those without a pixel size.
- `_COMMON` costante: The maker's sheet, kind by kind and in reading order (ADR 0021). The camera's file-told fields are `declarations.CAMERA_SPECS`, kept among the declarations; the guide camera's are not.
- `_NO_PIXEL` costante: Filter: frames whose header gives no pixel size.
- `_ON_EVERY_PIECE` costante: Card fields closing every kind's sheet.
- `_SENSOR` costante: board v82 `TEC` camera: sensor, resolution, pixel, mono or colour, ADC
- `_colour` funzione: The same fact `normalize` reads (`unfiltered.is_colour`), read by id: the answer may also rename the camera.
- `_kind` funzione: The kind of an instrument by id, or None when no such instrument exists.
- `_pixel` funzione: A camera's pixel as the page and normalize read it, your word over the files'.
- `_without_pixel` funzione: Of these frames, the ones without `XPIXSZ` go back to `normalize`: their focal is the sky's scale with the camera's pixel (ADR 0016), no new solve.
- `answer` funzione: The corrected card, or the merge with another piece. Returns the frames to requeue.
- `focal_again` funzione: The frames without `XPIXSZ` measure their focal with the card's pixel (Issue #62).
- `merge` funzione: The merge of two spellings. Returns the frames to requeue.
- `of_the_kind` funzione: Refused, not dropped: a field the kind lacks is the caller's mistake, and swallowing it would accept an answer that did not do what it said.
- `refused` funzione: A code, not a sentence. Here because more than one route translates it, and separate translations of one exception drift at the first field added.

## backend/astrolog/api/lookalike.py

- `_FRAMES` costante: Real frames per piece, matched as the Gear page does (`counts.of`): a rewritten copy is not another frame. The rigs are in the `FROM`: a sub-select would search them per (frame, piece).
- `_answered_no` funzione: Kind and a set of two names: the direction does not count, the kind does.
- `_bare_name` funzione: A camera name normalised, keeping only lowercase letters and digits outside parentheses.
- `_camera_groups` funzione: Cameras grouped by bare name, pixel size and colour type: likely one camera spelt twice.
- `_frames_of` funzione: Real frames per instrument id, rewritten copies and set-aside frames left out.
- `_piece_groups` funzione: No sensor: same kind, same name but for signs and a trailing number only one side carries (`AAF1` joins `AAF`; `EQ6`, `EQ8` stay apart, and `EQ` beside both joins neither).
- `_still_asks` funzione: Whether some pair of names in the group has not been answered "not the same" yet.
- `answer_all` funzione: The pairs are recomputed only after a merge: it moves frames and may change who stays in the next pair.
- `lookalikes` funzione: On a tie of frames the first come is kept.

## backend/astrolog/api/models.py

- `BrowseOut` classe: One level of the server's folder browser: the path, its parent, its visible subfolders.
- `DirLeftOut` classe: A subfolder a scan did not enter, because unreadable or hidden.
- `FileNotRead` classe: A file a scan could not read, by its path under the root, with the reason code.
- `FolderCreate` classe: Request to register a folder of frames: its path, a name, the folders it replaces.
- `FolderEntry` classe: One subfolder in the folder browser: its name and the path to register.
- `FolderList` classe: The registered folders, paged: answer of `GET /folders`.
- `FolderMove` classe: Request to point a registered folder at its files' new place, or to check that place.
- `FolderOut` classe: A registered folder: root, name, whether it answers now, frames present, if it came back.
- `FolderSkipped` classe: A folder the toolbar action did not read, with its reason: `root_unreachable` (the detached disk, the NAS switched off) or `scan_running` (another run is already reading it).
- `Health` classe: Answer of `GET /api/health`: the service is up, with API version, table count and catalog.
- `LastScanOut` classe: The newest gesture whose receipts have all closed, summed: the gear menu's last-scan line (Telaio v76).
- `LeftOutCount` classe: How many files found by a scan stayed out for one reason (unchanged, duplicate, ...).
- `MoveCheck` classe: Whether the probed place is a registered folder moved there.
- `MoveChecked` classe: Answer of a move check that passed: the path the move would write, nothing written yet.
- `MovedFrom` classe: The registered folder whose files a probed path holds: its id and its old root.
- `Overlapping` classe: A registered folder the probed one holds or sits inside, with its present frames.
- `PathInfo` classe: How paths are written on the server's machine, and the confined data root if there is one.
- `PathProbe` classe: Request to look at a path before registering it: `POST /folders/probe`.
- `PipelineStatus` classe: Answer of `GET /pipeline/status`: worker, scan running, frames waiting, the button's verb.
- `ProbeOut` classe: What a probed path is: reachable, FITS counted, overlapping folders, a moved folder found.
- `RetireOut` classe: Answer of retiring a folder: retired now or already, and the frames that stay.
- `ScanAllStarted` classe: What the "read them all" action did: the folders started, each with its receipt, and the ones skipped with their reason. Skipped folders are reported instead of vanishing: a detached disk is exactly what the user must know, and hiding it would make an incomplete scan look complete.
- `ScanErrorList` classe: The files a scan did not read, paginated: they can be thousands.
- `ScanEvent` classe: A scan progress event: the file being read and the counts so far.
- `ScanList` classe: The scans as the user made them, paged: answer of `GET /scans`.
- `ScanOut` classe: One scan as the user made it: a gesture, however many folders it read (Impostazioni, Scansioni, tavola v82).
- `ScanProgress` classe: The scan of the current run: what the page shows while it runs and when it ends.
- `ScanProgressOut` classe: Progress of a running scan: files read of the folder's total, and the percent.
- `ScanStarted` classe: The receipt of one folder's reading started by a scan: run id and folder id.
- `StageRecord` classe: One pipeline stage in the worker's snapshot: its state, progress, tallies, why it stopped.
- `WorkerOut` classe: Answer of stopping or running the pipeline: the worker after it, folders not read.
- `WorkerSnapshot` classe: The background worker now: state, stage running, when it ran, every stage's record.

## backend/astrolog/api/models_archive.py

- `ArchiveCriterion` classe: A criterion the archive can narrow by: only from two options up, or while one is chosen.
- `ArchiveFinished` classe: A finished project: closed with 'Segna come finito', or a Finito of the first reading (tavola v83, `docs/domini/archivio.md`).
- `ArchiveFound` classe: How many of the rows found are objects and how many mosaics.
- `ArchiveList` classe: `total` counts the rows that pass the filter, not every row in the archive.
- `ArchiveObject` classe: A row of the Archive: a group of frames -- an object, or a confirmed mosaic -- and what you put into it. An object's row carries only the frames no mosaic has taken.
- `ArchiveOption` classe: One option of a criterion, counted with the other choices on.
- `ArchivePanel` classe: A panel of a mosaic: the framing, what you shot in it and how much.
- `ArchivePreview` classe: A place for the user's photo: one per production, one for a mosaic (step 33.2).
- `ArchiveProduction` classe: The row shot with one optics and one camera: a production, until projects exist.
- `ArchiveRowFinished` classe: The row's label: the latest finished production, and how many of them are finished.
- `ArchiveUnresolved` classe: Light frames that no object and no mosaic took, counted like a row.
- `ArchiveWhole` classe: The whole archive, whatever the bar asks: the head of the page.

## backend/astrolog/api/models_counts.py

- `Counted` classe: Frames, their time and the untimed ones, counted by the same rule on every page.

## backend/astrolog/api/models_gear.py

- `BAR` costante: Shared field: a gear row's bar length, percent of the most used of its group.
- `DeleteRefused` classe: Why Delete is off before the gesture: the same refusal the DELETE gives.
- `FieldBox` classe: A rig's measured field on the comparison frame: the widest plus 15%, never under 0.9 degrees, two thirds as tall (board v82 `confronto`).
- `FilterNew` classe: A filter you write: the name, and the band it lets through -- it is what unblocks the frames. Brand and model if you want.
- `FilterOnPage` classe: An owned filter, with the band it lets through.
- `GearList` classe: Answer of `GET /gear`: the pieces, rigs and filters, each kind's card fields, and the rigs' fields of view.
- `GearWritten` classe: What happened while writing. `requeued` is not zero when the answer changes the meaning of some frame -- the colour of a camera does -- and then the work restarts by itself.
- `InstrumentCard` classe: The fields of a piece's card, one list for the card written and the card shown (#141).
- `InstrumentCardIn` classe: The card of a piece as one writes it: the fields, and nothing else. Both the piece being born and the one being corrected use it, so that the day a field changes shape it does not change in one action and not in the other. **Not the name**: when correcting it is a field like the others and may be left out, when creating it is what makes the piece exist -- so whoever asks for it declares it, with its own shape.
- `InstrumentCardIn._positive` metodo: A measurement written is above zero, or it is no measurement.
- `InstrumentCorrection` classe: The card of a piece that already exists, or the merge with another (`merge_into`, "it is the same piece as", and then the rest does not count). Sending the name is renaming; not sending it leaves the one there is. Which piece it is, the address says.
- `InstrumentNew` classe: A piece you write. Kind and name are what make it exist -- a piece is its name within its kind -- and the card comes with it: creating and then correcting would be two actions for a single thing, and between the two the piece would half exist.
- `InstrumentOnPage` classe: A piece of the gear: its card -- the empty fields are those the header cannot tell and the user fills in -- plus how much it served and what you took with it.
- `OffsetBias` classe: A camera's bias at one offset its files write (ADR 0022): it gives the sky brightness.
- `OffsetBiasIn` classe: Request to declare a camera's bias in ADU at one offset its light frames write.
- `PieceInRig` classe: A rig holding a piece or a filter: what the page says before deleting it.
- `RigNaming` classe: The name you give a rig: it is how it is declared.
- `RigNew` classe: A rig you write: optics and camera among your pieces, and the focal length -- without it, the files that tell it would make a second rig come into being.
- `RigOnPage` classe: A rig: how it is made, how much it served, and **how much sky it really frames**.
- `RigPart` classe: One thing a rig's frames used besides optics and camera.
- `RigPartChoice` classe: The piece you use a rig with, among those you own of that kind; `None` goes back to what the files say.
- `RigSlot` classe: One of the ten parts of a rig's card.
- `RigSpacers` classe: The spacers of a rig, all of them: the list replaces the one there is, empty takes them off. No file names a spacer, so there is nothing to go back to.
- `_MEASUREMENTS` costante: The card's measurements: valid only positive when written.

## backend/astrolog/api/models_gear_numbers.py

- `Backfocus` classe: The train's thickness minus the required backfocus: negative is short.
- `Coverage` classe: The sensor's diagonal against the image circle of the reducer, else of the optics.
- `GuideScale` classe: The guide camera's scale in "/px, whether it is in PHD2's range, what it guides with.
- `Load` classe: The weight the mount carries against its highest payload, in kg and percent.
- `Missing` classe: The first datum a number lacks: which piece, rig or guide, and which card field the user should write.
- `Number` classe: A plain number of a rig or piece, such as a focal ratio: its value, or what it lacks.
- `PieceNumbers` classe: Dawes's resolving power and the native focal ratio on an optics, the sensor's size on a camera; null on the others.
- `RigNumbers` classe: A rig's numbers: focal ratio, sampling, field, coverage, guiding, backfocus, load.
- `RigPieces` classe: The pieces the numbers read, by id among `instruments`: the chosen part, else the most used. The optical train draws these same ones; null where the rig has none.
- `Sampling` classe: The scale in "/px, and the seeing it is best for: from 2x to 3x the scale.
- `Sides` classe: Width and height: degrees for the field, millimetres for the sensor.

## backend/astrolog/api/models_night_detail.py

- `Distance` classe: An object's distance from the catalog, rounded for reading, in light years or millions.
- `NightDetail` classe: Answer of `GET /nights/{id}`: the night's row, first and last frame, rigs, objects' facts.
- `NightRig` classe: A setup that took the night: as the Gear page names it, with that night's frames.
- `ObjectFacts` classe: What the catalog says of an object of the night; all null outside the catalog.

## backend/astrolog/api/models_night_measures.py

- `MeasureSet` classe: All the frames, a group, a filter, or a group in a filter: null is all of them.
- `MeasureStat` classe: One measure over a set of frames.
- `MeasuredFrame` classe: One frame, in shooting order.
- `MeasuredGroup` classe: What the measures are compared by: a night's objects, an object's nights.
- `Measures` classe: The measures of a set of frames, in groups: what the window of a night and of an object share (MisureFrame, `tipo`).
- `NightMeasures` classe: The groups are the night's objects, most frames first.
- `ObjectMeasures` classe: The groups are the row's nights, in shooting order; each frame's start in its own site's zone.
- `PierCount` classe: The set's frames whose header writes the pier side (PIERSIDE, ASCOM), per side.

## backend/astrolog/api/models_nights.py

- `ArchiveTotals` classe: What the whole archive holds: it does not depend on how many rows are being looked at.
- `CalendarDay` classe: A day of the Nights' calendar that has nights: its number, colour and nights.
- `Criterion` classe: One filter of the Nights list (year, site, setup, ...) with its options and their counts.
- `CriterionOption` classe: A value of a criterion: a year, a site id, a setup id, a filter's name, a constellation's IAU code (`__no_filter__` for frames naming none), a verdict or `unknown`.
- `DayNight` classe: One night in a calendar day: its id, its site, its weather verdict.
- `FilterFrames` classe: A filter you shot something with and its frames: the Nights, the Archive, the measures.
- `FilterUsed` classe: A filter you shot something with, with the time given to it and its untimed frames.
- `MonthSum` classe: A month of the list: every night that passes the criteria, not only the loaded ones.
- `MoonThatNight` classe: Which moon there was: the phase and how lit it was, as `night_moons` wrote it.
- `Night` classe: A row: **one night**, with what you did in it.
- `NightList` classe: Answer of `GET /nights`: a page of nights with criteria, month sums, totals, what waits.
- `NightMonth` classe: A month of the Nights' calendar.
- `NightObject` classe: An object shot during that night.
- `NightWeather` classe: The actual weather of that night, from the archive: `ok` with its sky; `waiting` until it has arrived (a young night waits for the reanalysis); `unavailable` when the archive refused the night on three different days and it is asked no more; `unknown` if the site's time zone is not recognised.
- `Shooting` classe: What the Moon left of the night's astronomical dark (`docs/domini/notti.md`). **Computed** like the Moon, with the calendar's threshold.
- `WaitingPoses` classe: Frames no night has gathered, grouped by **where the answer is given**: a question in *To confirm* (`review`), the site to choose (`site`), the date to write (`date`), or nowhere (`never`) for a reason the app does not map.

## backend/astrolog/api/models_object_detail.py

- `BesideTheMoon` classe: Its larger size against the rigs' full Moon, 1896" (`units.MOON_DIAMETER_DEG`).
- `ObjectDetail` classe: Answer of `GET /objects/{key}`: the Archive row, nights, sites, rigs, if plannable.
- `ObjectNight` classe: A night that took the row: the Nights page's row, and what the row took in it.
- `ObjectRig` classe: A setup of the row: the Night's, and whether it is a finished project (tavola v83).
- `ObjectWindowFacts` classe: What the catalog says of the row, with its size on the sky; all null outside the catalog.

## backend/astrolog/api/models_page.py

- `Page` classe: A slice of a paged list: its rows, the full count, and the `limit` and `offset` asked.
- `page_of` funzione: One page of rows (`limit` from `offset`) with the total, as a `Page` body.

## backend/astrolog/api/models_planner.py

- `FoundFraming` classe: The frames' median centre, turned as they were; a confirmed mosaic's grid from its panels (`project_offers`). Crea counts its panels.
- `FoundSetup` classe: A rig with frames of this object and no project: the hours and framing its project would start from. A rig with a project is in `projects`.
- `ListQuery` classe: The Criteri (tavola v84 Planner:826-893), all together; a blank one does not count. They pick only `best`; `projects` and `shots` read the altitude and the Moon for their hours.
- `ListRow` classe: An object in a Planner list: catalogue data, visibility tonight, frames shot, its project.
- `ListShot` classe: What the archive holds of a Planner row's object: frames, their time, its productions.
- `NameRow` classe: An object the Planner's name search found: designations, type, position, how found.
- `NameSearch` classe: Answer of `GET /planner/search`: the first matching objects and how many matched in all.
- `ObjectQuery` classe: The Criteri's altitude and Moon, as the list that opened the card.
- `OnlineName` classe: Request carrying a name the catalogue lacks, to ask Sesame for it or to add what it found.
- `PlannerAdded` classe: Answer of `POST /planner/added`: the key of the object Sesame found, now added.
- `PlannerList` classe: Answer of `GET /planner/list`: tonight's rows of one list, its state, the altitudes.
- `PlannerObject` classe: Answer of `GET /planner/object/{key}`: an object's card tonight and over the year.
- `PlannerOnline` classe: Answer of `POST /planner/online`: Sesame's answer for the name, and where the object is.
- `SkyTrackPoint` classe: A point of an object's path tonight: its altitude and azimuth, and the horizon under it.
- `SkyWhere` classe: Where an object stands at one instant: altitude, azimuth and the compass sector.

## backend/astrolog/api/models_planner_create.py

- `CreateFilter` classe: A filter Crea can add as a row: its name and canonical passband.
- `CreateIn` classe: One of `rig_id` and `trial`.
- `CreateIn._one_setup` metodo: Refuses a request with both `rig_id` and `trial`, or with neither.
- `CreateRow` classe: One filter row of Crea: goal, exposure, camera settings, done and left, starting values.
- `CreateStart` classe: 'Partenza da Impostazioni > Planner'.
- `FilterRowIn` classe: Gain, offset and binning all left out: Impostazioni > N.I.N.A. (a row just added).
- `PlannerCreate` classe: Answer of `POST /planner/object/{key}/create`: Crea's proposal of rows, hours and project. Computed on the request, nothing written; saving goes through `/projects`.
- `SchemeOut` classe: A filter scheme Crea lists (SHO, HOO, LRGB, ...), and whether the setup can shoot it.

## backend/astrolog/api/models_planner_frame.py

- `FrameIn` classe: Request to frame an object: rigs or a trial setup, angle, mosaic grid, centre, altitude.
- `PlannerFrame` classe: Answer of `POST /planner/object/{key}/frame`: the object's outline, each setup's field.
- `SamplingOut` classe: A setup's sampling: class against the seeing, binned scale, largest fitting pixel.
- `SensorGroup` classe: The sensors of one use as their makers declare it, largest first; `other`: none declared.
- `SensorList` classe: Answer of `GET /planner/sensors`: the sensors to pick a trial setup from, grouped by use.
- `SensorOut` classe: A sensor for the trial setup: pixel size and count, sensor size, colour, source page.
- `SetupFrame` classe: One setup's field on the object: sizes, scale, focal, fit, panel corners, sampling.
- `TrialIn` classe: Only to look: never saved.

## backend/astrolog/api/models_projects.py

- `FilterBar` classe: One filter over every panel: the list's bar and the card's "Per filtro".
- `FilterHours` classe: A project's hours of one filter on one panel: done, frames, untimed, goal and exposure.
- `Framing` classe: Centre of the field or of the mosaic, J2000; angle from North through East, 0-180.
- `GoalIn` classe: gain, offset, binning not sent keep what the row had: Modifica sends hours only.
- `GoalOut` classe: A saved row of Crea, as written: the Planner opens the project with it.
- `GoalRow` classe: One filter row of a project, as Crea and Progetti send it: one set of rules (#141).
- `NextNight` classe: A running project's next night with its object visible, and the seconds it stays visible.
- `OffersLater` classe: Request to set 'Decido dopo' on the first reading's question (true) or reopen it (false).
- `OffersOut` classe: The first reading's question, for the cards of Dashboard and Progetti (ADR 0052).
- `PanelHours` classe: One mosaic panel's hours of a project, all filters: done, frames, goal, percent done.
- `ProjectCreate` classe: Request to create a project: object, rig, optional name and framing, goal and star rows.
- `ProjectDeleted` classe: Answer of deleting a project: its id; its frames stay in the archive.
- `ProjectDetail` classe: A project's card: its row plus hours per filter, nights, saved plan, months, measures.
- `ProjectEdit` classe: Sent wins, even empty; not sent stays. `framing` null clears it: frames count by name.
- `ProjectList` classe: Answer of `GET /projects`: every project, the home site, the first reading's question.
- `ProjectMeasures` classe: The medians of a project's frames: FWHM, eccentricity, sky brightness, sampling class.
- `ProjectNight` classe: A night of the project, as `project_frames` wrote it (#141).
- `ProjectRow` classe: A project in the Progetti list: object, rig, group, hours against goals, season, tonight.
- `ProjectTonight` classe: Running only, at the home site: the Dashboard's row (planner.md, "La carta della Dashboard").
- `SkyMonth` classe: A month of the object's sky, the Planner's and a project's: one row (#141).
- `Stalled` classe: Why a project is stalled: good months passed with no night, since when and for how long.
- `Start` classe: N.I.N.A.'s numbers of a row: Impostazioni > N.I.N.A.'s start, a goal row, a Crea row.

## backend/astrolog/api/models_review.py

- `BandOut` classe: One band a filter declares, with its width in nm when known.
- `CardOnline` classe: An object card's online search: whether Sesame can be asked, and its last answer.
- `FilterCandidate` classe: One of your filters, among which an answer is chosen: one with a known band.
- `FilterOut` classe: A filter whose passband is unknown, to answer in To confirm: bands, frames, objects, rigs.
- `LookalikeOut` classe: Two spellings that look very much like the same piece: "are they the same piece?". Yes merges `id` into `into_id`, no stops proposing it.
- `ObjectAnswer` classe: What the user said on a card: a catalog object (`value` is the slug), a written name, or "it is not an object" (`value` empty). `name` is how the object shows: the entry's, or the written one.
- `ObjectCandidate` classe: An entry the sky found in the field of this object: it is what one clicks to answer. The identification writes it, and the page reads it.
- `ObjectCard` classe: One card per group of frames, asking what object they are (ADR 0014, S3): the frames `identify` put on one object, or -- `group` -- frames the header does not name and the sky says nothing about. Same answer for both. `name`, `slug`, `method`, `confidence` are what the app found: empty on a `group`, and `method`/`confidence` also on frames put out as "not an object", which no longer have an object. Asked: a group or a doubt (`low`), until answered (S4).
- `OfferFilter` classe: Hours already shot in one filter by an object and rig with no project yet.
- `OnlineFound` classe: What Sesame of the CDS answered for the card's name (step 41.5), as written at the click.
- `OnlineFound.of` metodo: The API shape of a Sesame lookup: name, coordinates, type code, resolver.
- `ProjectOffer` classe: One object and rig of the first reading without a project (ADR 0052): Finito stays in the Archivio, In corso becomes a project at once.
- `ReviewOut` classe: The whole page in one response: it is not a paged list, it is the open questions.
- `ReviewSectionOut` classe: A section of To confirm with open questions, and how many it holds.
- `RigChoice` classe: One of your rigs, among which one chooses which camera took some frames: only those with a camera, because one without does not answer that part.
- `SettledObjects` classe: The objects the app knows, with nothing to choose, in pages: they are not questions, and they grow with the archive. They open from the Objects section, and are corrected from there.

## backend/astrolog/api/models_review_apply.py

- `BandIn` classe: A band written on a filter's card, with its width in nm if the maker gives it.
- `CoordinatesEdit` classe: The answer about a place: "the frames taken at these coordinates are of this site".
- `FilterCorrection` classe: The card of a filter, or "it is the same filter as" (`merge_into`).
- `FilterEdit` classe: An answer on a filter of To confirm, by its id: its card, a merge, or "it is no filter".
- `FilterSpecs` classe: The technical sheet of a filter (ADR 0021): a filter written and one corrected share it.
- `GearEdit` classe: The answer about a signature, the parts it asks: the camera -- a rig among those the app knows (`rig_id`, what the page holds after a click) **or** the written camera with its focal length, plus the optics if needed --, the optics alone, and what sat in front (`filter`, with `filter_id` for "one of yours"). What is written is always **names**: the pieces come into being from them as from a header. A part not sent keeps its earlier answer.
- `GearEdit.one_way_each` metodo: Accepting both a listed rig and written pieces would mean choosing which one wins. Checked here so the OpenAPI declares it and the answer is the usual 422.
- `LookalikeEdit` classe: The answer to "are they the same piece?": yes merges `id` into `into_id`, no says they are two pieces and the proposal does not come back.
- `MosaicEdit` classe: The answer about a proposed mosaic: yes, those panels are a mosaic (`yes`), or no.
- `MosaicEdit.a_yes_says_what` metodo: A single question: the yes says of what, the no says nothing. A name of only spaces would name the mosaic with a blank.
- `ObjectEdit` classe: The answer on an object card: a catalog slug (usually a clicked candidate), a hand-written name, "it is not an object", or "Usa queste coordinate" on Sesame's answer (step 41.5).
- `ObjectEdit.one_answer_only` metodo: Exactly one: accepting two would mean choosing for the user which one wins. A name of only spaces is no answer: Apply would say "done" with nothing changed.
- `ProjectOfferEdit` classe: The first reading's question: finished stays in the Archivio, running is a project.
- `ReviewApplied` classe: Answer of `POST /review/apply`: answers written, frames requeued, whether work restarted.
- `ReviewApply` classe: All the answers together, written in a single transaction; only what is answered is written (ADR 0014, S4).
- `TypelessFolderEdit` classe: The answer about a folder of frames that do not tell what file they are: a sky picture (`light`) or a calibration file (`calibration`). The words are two and live in the model, so a third one is a 422 declared in the OpenAPI and not an answer to interpret.
- `UndatedEdit` classe: The answer about a folder of frames without a date: the evening, the night's date on the site. A real date only: "30 February" is a 422, not a night.

## backend/astrolog/api/models_review_groups.py

- `FrameRig` classe: Optics and camera of some of a group's frames, as the user calls them, and how many.
- `GearAnswer` classe: What the user said about a signature: the **names** of the pieces, never row numbers. An empty field is a part not answered, not a part that was not there.
- `GearSignature` classe: The frames whose files leave out camera, optics or filter, one card per **header signature**: the spelling of camera and telescope, the focal, the sensor -- never the night or the folder. `asks_*` say which parts the card asks: what the night or the camera's colour settles is not asked. `optics` and `focal_mm` are what the frames already say, when they say a single thing; `focal_suggested` the native focal of that optics, where the frames carry none. An answered card stays on the page because one must be able to change one's mind.
- `MosaicCandidate` classe: A region taken in **side-by-side panels**, as the page proposes it: how many panels, how many frames and which subjects it touches -- often more than one, because each panel frames a different part of the complex and the app identifies them as different objects.
- `SiteCandidate` classe: A site already declared, with how far it is from those coordinates: it is what one clicks to answer. Recomputed on reading, not saved.
- `Subject` classe: An object the sky found in the frames of a group, and in how many.
- `Subjects` classe: What you took in that group, to remember it without going by memory: the objects, the most taken on top, and the frames of the two blanks -- which are not the same: `not_yet` is the sky that has not looked yet (or did not manage to), `not_found` the sky that looked without finding anything. It reads next to the question and does not change it: the group key stays the same.
- `TypelessFolder` classe: The frames that do not tell what file they are, grouped by **folder**: whoever shoots keeps darks and flats in folders of their own, so one answer closes a whole folder. Only the folders where the sky cannot tell are here -- solved is a picture, no stars a calibration --, and until answered those frames stay still before the object: they do not become hours, and they do not appear among the unnamed frames -- there the question is "what did you take", and answering with an object would turn a calibration into hours. An answered group stays on the page because one must be able to change one's mind. What the sky found here is absent, and it is not an oversight: on those frames the sky could not tell, and showing "no object" would look like an answer.
- `UnclearCoordinates` classe: The frames the app stopped because the header coordinates say another place, grouped by **coordinates**: one asks per group, never per frame. The nights are those involved, computed in the time zone of those coordinates. `site` is the answer already given, if there is one: an answered group stays on the page because a wrong click must be changeable.
- `UndatedFolder` classe: The frames that do not say when they were taken, grouped by **folder**. The date of the file on disk is the copy's, not the shot's: it is a proof (`file_nights`), never an answer. One answers with the evening -- the night's date on the site -- written or chosen among the nights of the same setup. An answered group stays on the page, so one can change one's mind.
- `UnnamedGroup` classe: Where and when of frames the header does not name and the sky says nothing about, grouped by **night, camera, telescope and pointing**, never by file or folder; the pointing is that of the frame that opened the group.

## backend/astrolog/api/models_search.py

- `DateRead` classe: A date the text was read as; `year` and `day` null where it did not write them.
- `Found` classe: One group of the bar's search results: the first few found, and how many in all.
- `FoundNight` classe: A night, found by date or by an object shot in it; its counts are the whole night's.
- `FoundNights` classe: The nights the search found, with why: the dates read or the objects shot in them.
- `FoundObject` classe: An Archive row: an object, or a confirmed mosaic (`panels`).
- `FoundPiece` classe: A piece or a filter you own. Hours not counted yet (`counted` false) or that the files do not tell (`no_hours`) arrive null, never zero.
- `FoundSite` classe: A site the search found by name, with how many nights it has.
- `NightsWhy` classe: Why these nights (Cerca v77): the dates read (`5/6` both ways), the one object shot (`object`, its Archive name), or several objects.
- `SearchExamples` classe: The empty field's hints, from your own archive; null when there is none to show.
- `SearchResult` classe: Answer of `GET /search`: objects, nights, gear and sites matching the text, and hints.

## backend/astrolog/api/models_selection.py

- `ChoiceIn` classe: Request to discard or keep one frame by hand, or to give it back to the rows.
- `ChoiceOut` classe: Answer of a hand choice on a frame: the frame and its state now.
- `DeleteIn` classe: Request to delete frames in 'scartate', with each folder's trash as the plan showed it.
- `DeletionFolderOut` classe: One 'scartate' folder in a deletion plan: its frames, their size, whether it has a trash.
- `DeletionPlanOut` classe: What Elimina would delete, for the confirmation: frames, size, folders, trash per root.
- `DraftIn` classe: Request replacing a group's draft: its rows and, if sent, its formula.
- `EXPRESSION_LENGTH` costante: a formula of a hundred rows still fits; the parser stays bounded
- `ExpressionCheckOut` classe: Answer of checking a formula while typed: the problem and its word, or no problem.
- `ExpressionIn` classe: A discard formula as sent: its text and whether it is on.
- `ExpressionOut` classe: The discard formula that holds for a group: text, on or off, the layer it comes from.
- `ExpressionRefusal` classe: 422 detail for a formula that does not read: the board's problem and its word.
- `FilesOutcomeOut` classe: Answer of moving, returning or deleting frames' files: done, failed, size, folders.
- `FrameFailureOut` classe: A frame whose files did not all move or go, with the reason.
- `FramesIn` classe: Request naming the frames whose files to move, return or plan the deletion of.
- `MAX_FRAMES` costante: a whole archive in one gesture; the body stays a few MB
- `PreviewOut` classe: Whether a frame's preview pictures are ready, coming later or never, and why.
- `RootTrashIn` classe: For one registered folder: whether its deleted files go to the trash or are gone for good.
- `RuleIn` classe: A discard row as sent, for a group's draft or a setup's start: measure, kind, comparison.
- `RuleOut` classe: A group's discard row on one measure: its setting, written bound, frames it takes, origin.
- `RuleStartOut` classe: A discard row's starting setting, the app's or a setup's: on, kind, comparison, amount.
- `SelectionFrameOut` classe: A frame of a selection group: state, verdicts now and under the draft, measures, preview.
- `SelectionGroupDetailOut` classe: Answer of `GET /selection/group`: one group, its rows, formula, statistics, all frames.
- `SelectionGroupOut` classe: A selection group (object, setup, filter, exposure, camera settings), discard counts.
- `StatOut` classe: A group's statistics of one measure: median, Qn dispersion, minimum, maximum, count.
- `VerdictOut` classe: A row or the formula that takes a frame, to discard or only at the limit; value and bound.

## backend/astrolog/api/models_selection_view.py

- `AsideFolderOut` classe: A 'scartate' folder with frames already moved, and where they came from.
- `AsideOut` classe: The frames already moved to 'scartate': count, size, ids and their folders.
- `BlockOut` classe: The Selection's summary for one object and setup: a row per filter tab.
- `ChartFrameOut` classe: A frame on a tab's chart, with the key of the group it belongs to.
- `ChartGroupOut` classe: A group on a tab's chart, with its discard rows.
- `DiscardFolderOut` classe: A folder with frames to discard, and where Sposta would move them.
- `DiscardOut` classe: The frames to discard and not moved yet: count, time, size, by hand, per filter, folders.
- `FilterCountOut` classe: How many frames to discard in one filter.
- `NightOut` classe: A night of the Selection's calendar with how many frames it has.
- `RemainOut` classe: What stays after the discard: frames kept and their time, against every frame chosen.
- `SelectionChartOut` classe: Answer of `GET /selection/frames`: a filter tab's groups and frames in the chosen nights.
- `SelectionFolderOut` classe: A folder holding frames of the Selection: its path, frames, size and the frames' ids.
- `SelectionViewOut` classe: Answer of `GET /selection/view`: calendar, summary, discard, remain, set aside, tabs.
- `SummaryRowOut` classe: A filter tab's row in a summary block: frames and seconds kept against the total.
- `TabOut` classe: A filter tab: filter, exposure, gain, offset, binning; the flags say what tells it apart.

## backend/astrolog/api/models_site.py

- `BackupCounts` classe: How many of each thing the file carries, as the offer says them.
- `BackupStatus` classe: The backup next to the database (ADR 0017) and whether to offer it.
- `PlaceList` classe: The search is an ACTION, not a list from the archive: no pages, at most a handful of candidates the service proposed.
- `PlaceOut` classe: A place found by name. It is not a site of the archive: it is a candidate, and becomes a site only when the user creates it.
- `PointOut` classe: What a point would be as a site, before it is saved: nothing is written.
- `Range` classe: A numeric setting's allowed bounds, both ends included: a write outside is `out_of_range`.
- `SettingsOut` classe: Answer of the settings routes: saved values, what is missing, defaults, ranges, theme now.
- `SettingsPatch` classe: A write either passes whole or does not pass: half the preferences written would be worse.
- `SiteCreate` classe: Request to add a site: name, coordinates, optional elevation and sky, whether it is home.
- `SiteDeleted` classe: Answer of deleting a site with no nights: its id.
- `SiteEdit` classe: What changes in a site. An absent field stays as it is; changed coordinates redo the time zone, because an old time zone on new coordinates is a silent error.
- `SiteHorizon` classe: Read once at import, as N.I.N.A. reads it (planner.md, "L'orizzonte del sito").
- `SiteList` classe: The observing sites, paged, with the sky brightness range a site may be given.
- `SiteOut` classe: An observing site: coordinates, elevation, time zone, sky, nights, horizon, empty fields.
- `SiteSkyMeasured` classe: The site's sky from its frames (docs/domini/sito.md): the app proposes, the user chooses.
- `SkyKeyIn` classe: Request with the light-pollution map service key to try and save; empty removes it.
- `SkyKeyOut` classe: How it went: saved (`ok`), removed (`removed`), or why not; and the hint of the key that is there now. `spent_today` (429): the day's requests are used up, the key is neither known good nor bad, and is not saved.
- `SkyMonthMark` classe: One month of the site's measured sky: whether its frames measured the sky in it.
- `SolverOut` classe: Where the app takes the solver from, and **what** it deduced that from.
- `ThemeNowOut` classe: The theme the automatic mode shows now at the home site, and when it next changes.

## backend/astrolog/api/models_tonight.py

- `ChartOut` classe: The span the night chart draws and the instants it marks.
- `DarkStretchOut` classe: One unbroken stretch of tonight's astronomical dark, with or without Moon: start, end.
- `MoonCalendarNightOut` classe: A night of the Moon calendar: phase, lit fraction, dark with and without Moon, rule level.
- `MoonCalendarOut` classe: This month and the next as the background round wrote them: empty `nights` until it has.
- `MoonCalendarShotOut` classe: A night shot on that day, from any site: the calendar's star.
- `MoonInDarkOut` classe: The Moon above the horizon in tonight's dark: from the first instant to the last, with the broadband word of its lit fraction on the Moon rule of the Settings.
- `MoonOut` classe: Tonight's Moon at the site: phase, rise and set, next new and full, lit side, curve.
- `MoonPointOut` classe: A point of tonight's Moon curve, with the moonless dark left from that instant.
- `NextGoodNightOut` classe: A coming good night: its date (`YYYY-MM-DD`) and its Ore di posa in seconds as the forecast wrote them; `None` on a trend night, which carries nothing read from the hours.
- `PlanetOut` classe: A planet of the night chart and its altitude through the whole night window.
- `ShootingStretchOut` classe: A stretch of tonight's dark and what the Moon lets you shoot in it: broadband while it is down or below the no-go of the Moon rule of the Settings, narrowband only above.
- `SiteSkyOut` classe: Where one observes from, and what sky it has: the toolbar footer writes it on one line.
- `SkyPointOut` classe: An instant of the night and how high the Moon was, in degrees above the horizon.
- `TonightOut` classe: The night it refers to (`YYYY-MM-DD` in the site's time zone), the site, the Moon and the sky.

## backend/astrolog/api/models_weather.py

- `MeteoblueKeyIn` classe: Request with the Meteoblue key to try on the account and save; empty removes it.
- `MeteoblueKeyOut` classe: How it went: saved (`ok`), removed (`removed`), or why not; and the hint of the key that is there now.
- `SkyBandOut` classe: A stretch of night in which the sky is always the same thing: from when to when, and which.
- `WeatherAgreementOut` classe: How many models say go, marginal, no-go, or do not know, for that night, and out of how many.
- `WeatherBriefOut` classe: A forecast night in brief: its sky, the models' agreement, and the night's mean upper-air wind with its rank among the site's nights of the last year -- how many in ten had less (`None` until the site's climatology exists). It is what Tonight says.
- `WeatherEventOut` classe: One event of the night's story (step 13.1), to the minute. `value` is the event's number in its measure's unit (Transparency 0-100 for `verdict`, percent for the clouds and the lit Moon, mm, km/h, arcsec, degrees for the Moon's threshold and a planet's top); `bound` the scale's edge the event names (the clouds' 25 or 50 percent, the condensation's degrees of spread); `until` the end of the dark or of the hours without clouds; `level` the stretch's word, or the Moon's for `moon_above`/`moon_below`; `body` the planet.
- `WeatherHourOut` classe: An hour of the night, in the site's time zone, with the sky band it has, every source's value joined (the model's; Meteoblue's seeing in arcseconds, only with the key; CAMS aerosol and dust; the Moon's lit percentage while it is up) and each judged measure's word.
- `WeatherLevelsOut` classe: Each judged measure's word for the hour; `None` where the value is missing (the Moon: where it is below the horizon; the aerosol: also between clear and very hazy).
- `WeatherMeasureOut` classe: A measure over the night's window. `level` is its worst hour's word (for `cloud`, the verdict) and `since`/`until`/`hours` the hours with that word; `weighs` when it is marginal or no-go and is not the clouds, which make the verdict. `value` is the mean of the known hours (for `rain`, the total), `peak` the worst hour's value and when; `known_*` say which hours were known, so a mean over part of the night is said as such; `known_from_start`/`known_to_end` say whether they reach the window's first/last hour. Neutral measures have no `level`. `spans` gives each unbroken run of a bad word; `axis_*` is the chart's scale over the shown hours (`axis_curve` `sqrt`: the chart grows with the square root of the value). `value` is the cold at its lowest (temperature, condensation), and so the visibility. `estimated_from` `jet`: seeing without Meteoblue's number, its word from the jet stream's no-go hours, said "poor, estimated from the upper wind" (ADR 0034); no value, peak, axis or known hours: no seeing number is known; it does not weigh, the jet already does.
- `WeatherMoonPointOut` classe: The Moon at a local instant, altitude in degrees to the tenth.
- `WeatherNightOut` classe: A forecast night: the summary, its measures in order of importance (the clouds, then the worst word earliest first, then the neutral ones), and its hours from noon to noon. `shown_*` is the stretch the page draws, from the last hour of day before twilight to the first after dawn. A `trend` night carries the summary without usable hours, measures or hours.
- `WeatherOut` classe: The next nights of the home site for the chosen model. `fetched_at` is when the site's latest forecast arrived, for all models together: `None` until the first one arrives. `missing` tells what prevents having one.
- `WeatherRefreshOut` classe: How the request went: arrived, or why not.
- `WeatherRequestOut` classe: The last request for the forecast and how it went: a silent service keeps the forecast that was there, and the page says since when no answer came.
- `WeatherScaleOut` classe: A judged measure's thresholds, worst first, the same the judgement uses: an hour that crosses none is `go`. `lower_is_worse`: the steps count downwards (condensation).
- `WeatherSeeingOut` classe: Whether the user has a Meteoblue key, whether seeing is there (`meteoblue`, its only source, or `None`) and, with the key, how its last attempt went: `ok`, `refused`, `limited` (credits or requests run out, the key holds), `unreachable`, `bad_answer`, or `None` if it has not been asked yet for this site. `key` tells "no key" from "not asked yet", which `meteoblue` alone cannot.
- `WeatherSetupOut` classe: A setup against the night's seeing (ADR 0021, 0039): the sampling with the forecast seeing (the measure's `value`), the seeing against the setup's floor with the worst hour (`peak`).
- `WeatherSkyOut` classe: A night's sky as the verdict sums it up: the word, the mean cloud cover, and the usable hours out of the night's. `window` tells which hours were judged: the dark; where the dark never comes, the Sun below -12 (ADR 0035); without that either, the arc with the Sun below the horizon; `None` where the Sun does not set. The same shape serves the forecast (Weather) and the history (Nights).
- `WeatherSourceOut` classe: An upper-air source that wrote something, and when: the page cites it only if present, and the CAMS licence wants the year of the data.
- `WeatherSpanOut` classe: An unbroken run of hours with one word: from its first to its end, and how many.
- `WeatherStepOut` classe: From `bound` on (beyond it when `strict`) an hour has `level`; `None`: no word.

## backend/astrolog/api/models_year.py

- `YearFilterOut` classe: A filter's slice of the year's ring: its hours, share and where its piece starts and ends.
- `YearFilterRowOut` classe: A row of the list beside the year's ring: one filter, the others together, or no filter.
- `YearMonthOut` classe: A month of the year's bars: its hours, the same month a year before, both bar heights.
- `YearOut` classe: The year so far: what the Dashboard's year section shows, already counted.

## backend/astrolog/api/night_measures.py

- `measures_of_night` funzione: The night's frames measured, as the Nights page counts them: per set (the night, each object, each filter, each object in a filter) every measure's median and quartiles over the frames that have it, and the frames one by one in shooting order with their values.

## backend/astrolog/api/nights.py

- `_one` funzione: The asked night even outside the criteria.
- `night_detail` funzione: One night for its window: the Nights page's row, when it was shot from the first start to the last end in the site's zone, the setups that took it with that night's frames, and what the catalog says of each object (type, constellation, distance, true size).
- `night_list` funzione: The archive's nights that pass the criteria, newest first, `limit` at a time. Beside them the criteria with their counts, the months of the whole list, the archive's totals and the two things that explain a short list: frames waiting for an answer (`waiting`) and frames the spine has still to read (`still_reading`).
- `night_month` funzione: A month of nights for the calendar: one sign per night with its verdict, the month's nights, good ones and hours; and the months it moves between, from the first with nights to tonight's at home. A month without nights is an empty month.

## backend/astrolog/api/objects.py

- `_PANEL` costante: Query narrowing a mosaic to one of its panels.
- `_PRODUCTION` costante: Query narrowing to one production: `optics_id:camera_id`, `none` for an unknown piece.
- `_pieces` funzione: Optics and camera ids of an `optics_id:camera_id` key, None for `none`.
- `_scope` funzione: The window's narrowing from the query; a panel with a production is a 422.
- `object_detail` funzione: One Archive row -- an object or a mosaic, by its `key` -- for its window: the row as the Archive gives it, the nights that took it (each the Nights page's row, with the frames and hours the row took in it), its first and last night, its sites, the setups that took it and what the catalog says of it, with its size beside the full Moon.
- `object_measures` funzione: An Archive row's frame measures for its window: what `night_measures.py` wrote for it after each scan, its nights as the groups (in shooting order), its frames one by one. `production` and `panel` as in the window; without a production, all of the row's together, and `one_production` says whether the SNR and the FWHM in pixels compare across them.

## backend/astrolog/api/orbits.py

- `OrbitsOut` classe: The comet and asteroid orbits copy: auto download, last and next try, counts, source.
- `TICK_S` costante: the round looks once an hour: a month's wait does not need a finer clock
- `_READ` costante: the last orbits download's row
- `_out` funzione: The orbits' state for the API: switch, last download, next one, bodies in the local copy.
- `read_orbits` funzione: The state of the local copy of the orbits, as the last round wrote it. Always 200.
- `refresh_orbits` funzione: Asks the round to download now, without waiting for the month: 202, the download runs behind (95 MB). 409 `orbits_off` while `orbits_auto` is off: the app downloads only what the user turned on.
- `round_once` funzione: New or changed orbits send back every frame identify has passed: a comet may now be in their field.
- `scheduler` funzione: Background loop of the orbits download: a round, then an hour or a wake, until stop.
- `wake` funzione: The switch turned on, or "download now": the round does not wait for its hour.

## backend/astrolog/api/page.py

- `API_PATH` costante: URL prefix of the API: paths under it never get the page.
- `ASSETS_CACHE` costante: Hash in the name: new content, new name, so kept for good (RFC 9111 max-age, RFC 8246 immutable).
- `ASSETS_PATH` costante: the files the build emits next to the page, with their hashed names
- `ASSET_TYPES` costante: Windows mimetypes reads the registry, each machine its own: .js as text/plain blocks the module. JS per RFC 9239, CSS per RFC 2318.
- `Assets` classe: Serves the build's .br or .gz copy as it is: compressed once, not at every request. Content-Encoding set, so GZipMiddleware lets it pass.
- `Assets._compressed` metodo: The first .br or .gz copy the client accepts and the build has; None when none fits.
- `Assets.get_response` metodo: The asset, precompressed when the client takes it, always with the long cache header.
- `CSP` costante: The page carries the key: only the backend's own files load and run, nothing inline (MDN, CSP). blob: for the previews, read with the key and shown from memory: an <img> sends no header.
- `FONT_TYPES` costante: Fonts already compressed inside (W3C WOFF2 5.2): never gzipped again. Types per RFC 8081.
- `PAGE_PATH` costante: where the app's single page is served
- `PRECOMPRESSED` costante: Copies written by the build (vite.config.ts), best first: brotli is smaller than gzip.
- `TOKEN_META` costante: Meta tag that hands the API token to the page, the key filled in.
- `WEB_DIR` costante: the built frontend, default
- `_served` funzione: One home for both routes, so they cannot disagree on the key or on the unbuilt page.
- `accepted` funzione: Codings the browser takes, q=0 excluded (RFC 9110 12.5.3).
- `is_page` funzione: A rule, not a list: the addresses belong to the frontend router, and a copy here would answer 404 to the next page. Not the API and not a file, so no extra file becomes readable.
- `mount` funzione: Assets are mounted only if the folder exists: a missing one would crash the start.
- `mount_fallback` funzione: Registered last, since FastAPI matches in order: earlier it would answer HTML to the API. It makes reload, bookmarks and cold-opened addresses work.
- `with_key` funzione: Injected per request, never written into the built file: the key is born with each start, and a file on disk would be a secret in a distributed package.

## backend/astrolog/api/paths.py

- `ADMIN_SHARE_RE` costante: Shares Windows creates by itself (Microsoft, *Remove administrative shares*): `\\name` may be this machine, so they are refused on every PC. `C$.` and `C$ ` reach no disk, so they pass.
- `BLOCKLIST_POSIX` costante: System zones of Mac and Linux, refused as archive folders.
- `DEVICE_PATH_RE` costante: Device paths `\\?\` and `\\.\` (Microsoft, *File path formats on Windows systems*): the first also skips normalisation, and `realpath` does not strip it.
- `RESERVED_NT_RE` costante: Characters no file name may hold (Microsoft, *Naming Files, Paths, and Namespaces*): with `?` it is a system namespace name (`\??\C:\Windows`), not a folder.
- `_REALPATH_KEEPS_CASE` costante: Windows realpath gives disk's case (GetFinalPathNameByHandle); Mac realpath keeps typed one.
- `_disk_case` funzione: Each name as the disk lists it: `/volumes/astro` is `/Volumes/Astro`, one row.
- `_refuse` funzione: Refuses a folder path: HTTP 422 with the reason's code and the path.
- `_resolved` funzione: realpath; a trailing-dot path goes through `\\?\` (else Win32 opens 'night' for 'night.') and comes back plain.
- `blocklist_nt` funzione: Windows system zones, refused as archive folders: system drive root, Windows, Program Files, ProgramData.
- `disk_form` funzione: The path as the disk lists it where realpath keeps the typed case (Mac): one form for a folder and for the data root it is compared with (#145).
- `is_blocked_system_path` funzione: Whether the path is a system zone of this machine or inside one; a disk root (`/`, a drive's root) blocks only itself, not what it holds.
- `is_under` funzione: Compares names only and resolves nothing: the caller decides which form it passes.
- `root_readable` funzione: `isdir` not enough: dropped share can exist as folder and not answer.
- `same_folder` funzione: Whether two paths name one folder, under the system's case rules; resolves nothing.
- `stored_form` funzione: The resolved form, unless resolving changes drive: a mapped network drive resolves to its share (bpo-37993), and the user who chose `Z:` must find `Z:` again.
- `validate_root` funzione: The path to store, or HTTPException 422 with the reason as a code. Network folders are accepted: why, and their risk, are in the domain contract.

## backend/astrolog/api/pipeline.py

- `ETA_AFTER_S` costante: The pace of the first files is not the real one yet.
- `_ENDED_AT` costante: Receipt row key of when it ended (`ended_at`); NULL while the folder is still being read.
- `_FOLDER_PATH` costante: a folder's root path by id
- `_NEVER_READ` costante: A folder of the gesture never read to the end outside it: a reading stopped or broken does not count as one, so Stop then Resume is still the first reading of what was not read.
- `_SEVERITY` costante: Worst first: several folders read together end like their worst one, and a lost folder is not covered by one read well after it.
- `_SOLVED_IN_ROUND` costante: Frames the current solving round has already tried.
- `_STATE_OF` costante: a scan receipt's status as the worker state shown
- `_STATUS` costante: Receipt row key of its outcome (`status`): ok, stopped, aborted or error; NULL while open.
- `_folder_path` funzione: A folder's root path by id; None when no such folder is registered.
- `_last_scan` funzione: The last closed scan gesture: when it ended (and which day), frames new, files not read.
- `_pct` funzione: Progress as a whole percent of the total; None when either is unknown or the total is 0.
- `_reading_cut_short` funzione: True when, with the worker stopped, the last read did not end (a receipt `stopped` or open, or none). Asked of the receipts: after another stopped job the worker no longer knows.
- `_remaining` funzione: The estimate of the folder being read, from when its reading began: the receipts of a gesture all open together, so theirs would count the folders read before.
- `_shown` funzione: The worker's snapshot for the API, each stage with its percent done.
- `_solving` funzione: The pipeline behind solving, as the worker would show a stage (the phase stays on screen): frames tried in its round on those still to try. None: not solving.
- `_state_of` funzione: The state of a finished scan gesture: the worst among its folders' receipts.
- `action_for` funzione: `resume` after a Stop, because the work is still there.
- `is_first_scan` funzione: The gesture reads at least one folder for the first time: its counts are still growing. A folder added to a read archive is a first reading too, of that folder.
- `remaining_s` funzione: What is left at the pace so far: the files still to read divided by the files read per second. `None` in the first minute, before any file, and once all are read.
- `run` funzione: Starts the waiting work: the normalisation of frames left behind, the sky of frames still to solve, the object of those without one, and the nights of those waiting for a session. Returns the worker snapshot.
- `scan_progress` funzione: The outcome is read from the receipts, not the worker: the worker forgets it as soon as it does something else.
- `status` funzione: The worker snapshot, the progress of the last scan started (`null` until one has started), how many frames each stage still lacks, and what the button does (`action`).
- `stop` funzione: Asks for the Stop and returns the worker snapshot. Cooperative: the worker stops within the item in progress, with the transaction closed. Always 200, even with nothing running. The new pipeline behind the scenes stops too: its ASTAP killed.

## backend/astrolog/api/planner.py

- `_ask` funzione: The Crea request for the project calculation: scheme, filter and star rows, panels.
- `_create_row` funzione: A Crea filter row for the API: goal over all panels, percent done, reached, seconds left.
- `_create_setup` funzione: The setup, this object's project with it, the rig's title, and the panels the project or the frames without one hold (a confirmed mosaic's grid).
- `_criteria` funzione: The Planner list's criteria from the query, settings filling altitude and duration; 409 `no_field` for a rig whose field is unknown.
- `_known` funzione: Key of the object Sesame named, if the catalogue or the added objects hold it already.
- `_list_row` funzione: A Planner list row for the API: the catalogue entry, tonight's visibility, shot, project.
- `_panels` funzione: Not sent: the panels held, as the hours done count every one.
- `_setup_frame` funzione: One setup's framing of the object: field and mosaic size in degrees, scale, fit, panels and sampling for the seeing.
- `_setups` funzione: The setups to frame with: the trial setup first if sent, then each rig asked; 404 `no_rig`, 409 `no_field`.
- `_star_frames` funzione: The page moves the star rows together: the first one's frames per panel.
- `planner_add_found` funzione: Fly there: the object Sesame found for `name` joins the added objects.
- `planner_list_rows` funzione: A list of the Planner tonight at home, read from what the sky round wrote.
- `planner_object_card` funzione: One object's card tonight at home and over the year, read from what the sky round wrote: its curve every 15 minutes with the site's horizon under it, the window above the altitude in the dark, highest and culmination with their direction, which bands the Moon is near, the 12 months with the good ones and the season. The dark and the Moon: `/tonight`.
- `planner_object_create` funzione: Crea's proposal for the object on a rig or the trial setup: a calculation on the gesture's input, nothing written; saving goes through `/projects` (planner.md, "Crea").
- `planner_object_frame` funzione: The object in the field of each setup, at the angle, mosaic and centre asked: a calculation on the gesture's input, nothing written (planner.md, "Il setup", "I giudizi").
- `planner_online` funzione: Asks Sesame of the CDS for a name the catalogue lacks, every gesture anew. Only the name leaves the app; the answer is written, nothing is added.
- `planner_search_name` funzione: Objects of the catalogue and added ones whose designation or common name matches `q`; the Criteri do not count.
- `planner_sensors` funzione: Our list of sensors for the trial setup, grouped by the use the makers declare (planner.md, "Il setup"): `first` opens on that group (Planetario in the solar system, Solare with the Sun), `other` last. A sensor of two uses sits in both groups.

## backend/astrolog/api/previews.py

- `PATH` costante: route of a production's preview photo, under /api/v1
- `_BINARY` costante: OpenAPI schema of a raw image
- `_KEY` costante: as the Archive's own `key`
- `_PUT_BODY` costante: OpenAPI request body of the put: a JPEG, PNG or WebP image, required.
- `_name` funzione: An instrument's name by id; None when the id is None.
- `_put` funzione: Its own connection, off the event loop: Pillow takes a while on a big photo.
- `delete_preview` funzione: Takes the photo off a slot; the file goes when no slot uses it.
- `get_preview` funzione: The photo of a slot as a JPEG; the page reads it with its token and shows it from memory. Its ETag is the photo's hash: 304 when the page already has it.
- `put_preview` funzione: Puts or replaces the photo of a slot: the body is the image itself, JPEG, PNG or WebP; its bytes decide, not its declared type. It is kept shrunk, upright, without its EXIF.
- `slot_of` funzione: The row by its key, the production by its ids as the row gives them; names in the slot. A mosaic has one place: no production.

## backend/astrolog/api/projects.py

- `_DROP` costante: a role's goal rows
- `_FRAMING` costante: a project's framing columns, as stored
- `_KEPT` costante: goal numbers kept from the old row when not sent
- `_OLD` costante: a project's goal rows of one role, before a rewrite
- `_ahead` funzione: Rewrites the projects' good months, group and next night from tonight at home, committed.
- `_counted` funzione: Frames whose hours count for the project (as `project_hours`), with their exposure.
- `_detail` funzione: A project's card for the API; 404 `project_not_found`.
- `_edit` funzione: Inside the transaction. Raising the goal reopens a finished project (planner.md).
- `_exists_or_raise` funzione: A project already there for that object and rig becomes 409 `project_exists` with its id; any other integrity error is raised as is.
- `_framing_values` funzione: Framing column values to store; without a framing: no centre, one panel, 20% overlap.
- `_object_or_raise` funzione: Refuses an object that cannot be a project: 422 if it moves, 404 if unknown.
- `_offers` funzione: Project offers from the archive: how many wait, and whether they were put off for later.
- `_reopen_if_raised` funzione: Reopened, its frames leave the Archive: the derived rows follow again.
- `_rig_key` funzione: The stable key of a rig by id; 404 `rig_not_found`.
- `_write_goals` funzione: Replaces the rows of one role; a number not sent stays as the row had it.
- `create_project` funzione: A project for an object and a rig of Gear; frames already shot count at once.
- `delete_project` funzione: The project goes; its frames stay in the archive. Its derived rows go with it (ON DELETE CASCADE): a frame belongs to one project, so no other takes it. 404 `project_not_found`.
- `edit_project` funzione: Goals, filters and exposures always free. A rig or a framing that would drop hours already shot asks first: 409 `hours_would_drop` with `lost_s`, counted on the real frames; `confirm` saves anyway. 404 `project_not_found`, `rig_not_found`; 409 `project_exists`.
- `offers_all_finished` funzione: Tutti finiti, from the Dashboard or Progetti: every pair still asked stays in the Archivio, and the question closes.
- `offers_later` funzione: Decido dopo hides the cards and stops counting in Da confermare; the question stays there, closed, until "Riapri" (`later` false).
- `project_detail` funzione: The card: hours per panel and filter, nights with their kind of shooting, good months, the three medians. 404 `project_not_found`.
- `project_list` funzione: Every project with its group, hours and next night as the round wrote them. `home_site` null: no good months, so only running and finished.

## backend/astrolog/api/review.py

- `_EMPTY` costante: Why the archive has no frames: no folders, folders unread, or nothing found; NULL with frames.
- `_FILTERS` costante: Only filters with an unknown band: counting the others' frames would grow with the archive. Copies and frames set aside out, spelled out: composed SQL is one less safety hold.
- `_empty` funzione: Without frames, why: the gesture differs, choosing folders or reading them (Issue #20).
- `_stages_touched` funzione: An answer on objects alone changes nothing upstream, but a MIXED answer needs both stages, in this order, or the object answer would wait for someone to click Start.
- `apply` funzione: The answers become rules, and the work restarts on the frames they concern. All of them are written together or none is.
- `review` funzione: The open questions about what the scan found, and the objects.
- `settled_objects` funzione: The objects the app knows, with nothing to choose, in pages, in the page's order.
- `unanswered` funzione: An answered group stays on the page, so one can change one's mind, but it is no longer something to confirm.

## backend/astrolog/api/review_online.py

- `OnlineAsk` classe: Request to ask Sesame for the name on one object card of To confirm.
- `OnlineAsked` classe: Answer of `POST /review/objects/online`: whether Sesame answered, and what it found.
- `search_online` funzione: Asks Sesame for the name of one card, every click anew.

## backend/astrolog/api/review_page.py

- `FRAMES_KEY` costante: Key head of a group of frames without an object.
- `NONE_ANSWER` costante: The answer "none of these" of an object card whose frames were all put out of the object.
- `OBJECT_KEY` costante: The head of a card's key says which kind of group it is: one answer, two writers.
- `USED_RIGS` costante: copies included: the dropdown asks who is used, not the hours; the triggers keep it (#16)
- `_BY_OWNER` costante: Frame counts per owner and object.
- `_CANDIDATES` costante: The written candidate objects of every object key, in rank order.
- `_ENTRY` costante: names of a catalog entry
- `_FRAMES` costante: Default source of `subjects_by`: the frames table.
- `_OF_FOLDER` costante: Each frame with the index of its folder on the page: one query for every folder's proofs.
- `_answer` funzione: The online name lookup's answer for a card, or None when never asked.
- `_candidates` funzione: What one clicks to answer, and for "the sky says something else" the answer to why.
- `_common_names` funzione: Only the slugs the archive uses: the catalog has twenty thousand entries.
- `_entry` funzione: A catalog entry found online, as a candidate to click; None if the catalog lost it.
- `_found_cards` funzione: The archive's objects, joined by their key with the frames put out under it; then the keys whose frames are all out, which have no object row any more.
- `_group_cards` funzione: Frames with no name and no sky: the sky has nothing to click there, the file name may.
- `_with_online` funzione: What Sesame said at the last click; landed on a catalog entry, that entry is a candidate.
- `asks` funzione: No answer yet, on a group or a doubt: what the sky or the catalog settled is not asked, a catalog name without a sky included (ADR 0014, S4).
- `asks_online` funzione: The card of a name the catalog lacks, with no sky to speak (FREE_NAME_ONLY): only there Sesame is offered (ADR 0026).
- `filter_choices` funzione: Filters with a known band, minus the "no filter" row, which is another answer. One home for the dropdowns and for the writer: Apply does not accept a filter the dropdown does not offer.
- `objects` funzione: `(open, settled)`: open asks, has something to click or an answer; questions first, so the work shows. Settled: found objects the app knows, with nothing to click.
- `optics_choices` funzione: A name that is not here can be written too, and the piece comes into being.
- `rig_choices` funzione: A rig without a camera does not answer the question; one with no frame left is the residue of an answer that moved them. One home for the dropdown and the writer, like the filters.
- `subjects_by` funzione: The objects in the field per `owner` (a column of `frames f` or of `source`), the most taken first: the same names and order as the other groups' subjects (`objects.subjects`).
- `unclear_coordinates` funzione: The nearest declared site first, almost always the right answer. Distances are recomputed on read: three multiplications, while a stored state would go stale at the first new site.
- `undated_folders` funzione: The proofs of every folder read together: one query each, never one per folder.

## backend/astrolog/api/review_write.py

- `Applied` classe: What writing To confirm's answers did: answers written, frames to requeue, side effects.
- `_CONSTRAINT_CODES` costante: a violated database constraint, by its text, as the refusal's code
- `_REFUSALS` costante: The refusals of the rules, as (status, code): words a page can show.
- `_added` funzione: Use these coordinates: Sesame's last answer for the card's name becomes an added object.
- `_answer_mosaic` funzione: No frame is requeued: the answer itself writes the mosaic on the frames. A name the catalog knows as a designation goes to its entry: whoever writes `IC 405` means IC 405.
- `_answer_object` funzione: The card's key says who writes: the found object's, or the group's of frames with no name and no sky. A key with neither head is a card that is not there.
- `_answer_projects` funzione: The first reading's question; a pair no longer asked is an old page.
- `_answer_where` funzione: Coordinates with no frame and a deleted site are checked before writing, or the declaration would point at nothing. The site's NAME is written, since ids are reused.
- `_other_none_filter` funzione: Id of the "no filter" row other than this filter, or None when there is none.
- `_refusal` funzione: `None` if the error is a failure of ours.
- `answer_filter` funzione: From both doors, the merge or the card with the bands. The flag says whether anything was written: an empty card is not.
- `apply_answers` funzione: Group answers first, then merges (which delete rows), then filters and objects: a merge in the same Apply carries the answer along instead of leaving it looking for a vanished name.
- `constraint_code` funzione: The refusal code of an integrity error: name taken, "no filter" already there, or generic.
- `writing` funzione: All or nothing, and the refusals of the database or the rules become words a page can show, not failures. One home for Apply and for the Gear gestures.

## backend/astrolog/api/review_write_folders.py

- `NotAskedError` classe: A part the card does not ask: written, it would say "done" and move nothing.
- `_only_what_is_asked` funzione: Refuses a gear answer for camera, optics or filter the folder's card does not ask.
- `_sensor` funzione: Colour is written on the camera's card; the other two write mono there unless the files say colour. The camera's frames move with it.
- `answer_gear` funzione: The parts sent replace the earlier ones, the others stay. The pieces come into being from the names on the next round (`normalize_rig.instrument_named`).
- `answer_typeless` funzione: Only sky pictures go back in the queue: a calibration file has no sky to look for.
- `answer_unnamed` funzione: `groups` are the unnamed groups that ask, read once for the whole Apply.
- `rig_parts` funzione: Always NAMES: a merge deletes the detected row, and the declaration must survive. A rig `choices` does not offer (one without a camera, say) is a target that does not exist.

## backend/astrolog/api/scan.py

- `_backup_new_samples` funzione: The folders' samples into the backup when a scan changed one (`spine/backup.py`). Its own connection: this runs on Behind's thread.
- `_discard_never_begun` funzione: At the end of a run, its receipts whose reading never began go: no run would ever close them. Its own connection: this runs on Behind's thread, the request's one was closed long ago.
- `_feed_behind` funzione: A folder is a pipeline root (one row, step 40.3): its id is enough.
- `_follow_sites` funzione: After a sky of the sites: home's zone first, out of the request (#16), then the Moon of the nights. A no-op when home did not change; if it falls, only its writes go, the Moon runs.
- `_forget_start` funzione: A run that never started leaves no open receipts that no run will close.
- `_launch` funzione: `pairs` are (folder_id, run_id), the first one current.
- `_one_folder_stages` funzione: The worker stages for one folder under its receipt (scan, normalize, identify, group), closing with the cleanup.
- `_stages_with_cleanup` funzione: The given steps as worker Stages; after the last: receipts never begun dropped, samples backed up, folders handed to the pipeline behind unless stopped.
- `_unreachable_receipts` funzione: A folder that did not answer is in the gesture, blocked with its reason (Impostazioni, Scansioni): a closed receipt, as when the root drops while it is read.
- `active_folder_ids` funzione: Ids of the folders not retired, oldest first.
- `behind` funzione: The pipeline on its own thread, the only ASTAP (ADR 0030); Stop kills it. The stages its skies send back run after its round, on the same thread as the user's jobs (step 40.11).
- `scan_all` funzione: Reads all the registered folders that are not retired, in one run, and replies at once; the progress is in `GET /pipeline/status`.
- `scan_work` funzione: The user's scan: the pipeline's, in the reading door's thread while the board's job waits.
- `sky_follows` funzione: After a write that moves where frames go (sites, coordinates, a backup): the sites' sky from the frames is written again behind, through the one door (docs/domini/sito.md).
- `start_scan` funzione: Pre-checks, receipt opened, run started; returns `run_id`. HTTPException 404/409 when it cannot.
- `start_scan_all` funzione: A folder that cannot be read is skipped and reported instead of stopping the others: one NAS switched off would otherwise stop every scan; one a scan already holds, too.

## backend/astrolog/api/scan_history.py

- `_live` funzione: The gesture the worker is still reading.
- `_out` funzione: A scan gesture for the API: when, how long, outcome, what it found and left out, retry.
- `_progress` funzione: Files read of total, and percent, of a scan still running; None otherwise.
- `scan_unread` funzione: Every file the scan could not read, each with its reason, in pages.
- `scans` funzione: The scans, newest first: one per gesture (Scansiona reads every folder in one scan). Days by the home site's clock.

## backend/astrolog/api/search.py

- `search_archive` funzione: Objects, nights, gear and sites of the archive matching `q`, at most `limit` per kind, each kind with its `total`.

## backend/astrolog/api/selection.py

- `_found` funzione: The selection group of a page key; 404 `group_not_found`.
- `_outcome` funzione: A file gesture's outcome for the API (move, return or delete): frames done, failures, bytes, folders, trash or gone.
- `_plan` funzione: What Elimina would delete, for the confirmation: frames, bytes, full folder paths, trash.
- `_summary` funzione: A group's summary read again after a write; the one before if the group is gone.
- `selection_apply` funzione: Applica: the draft becomes the group's rows. 404 `group_not_found`; 409 `worker_busy`.
- `selection_chart` funzione: The chart of one filter tab (`tab` from `GET /view`) in the chosen nights: its groups and every frame with its group, by start time. Not paged, like the group (ADR 0011). 404 `tab_not_found`.
- `selection_choice` funzione: Scarta, Tieni, or null to take the hand back; it wins over the rows and holds across scans. 409 `worker_busy`; 404 `frame_not_found`: not a frame of the selection.
- `selection_delete` funzione: Elimina dal disco the frames in "scartate": to the trash where the confirmation said so, else for good. 409 `worker_busy`; 409 `{code: "trash_changed", plan}` when a root's trash is not the confirmed one: nothing is deleted, ask again with the new plan.
- `selection_deletion_plan` funzione: What Elimina would delete, for the confirmation: only frames in "scartate", their size, folders, and whether each root has the computer's trash (asked to its disk now; in doubt, none). Writes nothing.
- `selection_draft` funzione: Replaces the group's draft; the frames change only at Applica. 404 `group_not_found`; 409 `worker_busy`; 422 `ExpressionRefusal` for a formula that does not read; 422 `{code: "rule_not_allowed", measure}` for a row the board does not have (eccentricity downward, a relative row without its k); 422 `{code: "rule_repeated", measure}` for a row given twice. A null `expression` keeps the draft's formula.
- `selection_expression` funzione: Reads a formula while it is typed, writing nothing: the board's problem and its word, or null when it reads. The draft takes it only once it reads.
- `selection_group` funzione: One group: its rows (the draft's when there is one) with their written bound or why they are silent, the formula, the stats, every frame with its state, the draft's beside and why. Not paged: the chart draws the whole group (ADR 0011). 404 `group_not_found`.
- `selection_move` funzione: Sposta in "scartate": every file of each frame to `<root>/scartate/<same path>`, never over another file. Out of hours and counts everywhere until Riporta. 409 `worker_busy`; a frame that fails is in `failed` with why (`exists`, `other_disk`, `read_only`, `in_use`, `detached`, `missing`, `not_in_selection`).
- `selection_return` funzione: Riporta indietro: each file back where it was; a vanished folder is made again, a taken place is `exists`. 409 `worker_busy`; `not_moved` for a frame not in "scartate".
- `selection_view` funzione: The page for the `night` evenings chosen (none: the last with frames): the calendar, the summary per object and setup, Da scartare, what remains, In "scartate" per folder, the filter tabs. Sums of the written states, sizes and exposures of the chosen frames; no bound redone.

## backend/astrolog/api/selection_preview.py

- `_ROW` costante: A frame's written preview at a version: its file fingerprint, own curve and group curve.
- `frame_preview` funzione: The frame's picture as WebP: `own` stretched on its own curve, `same` on its group's reference curve, `tiles` the 3 x 3 sheet of corners, edges and centre at 100 %, three tiles a side, top row first. The page reads it with its token; 304 when it has it already.

## backend/astrolog/api/selection_starts.py

- `StartExpressionOut` classe: A setup's saved discard formula: its text and whether it is on.
- `StartFilterOut` classe: A filter of a setup in the selection's starts: its key, name, passband, FWHM unit.
- `StartRowsOut` classe: A setup and filter's start rows and the setup's formula, as read or just saved.
- `StartRuleOut` classe: A setup and filter's start row on one measure, beside the app's own start.
- `StartSetupOut` classe: A setup in the selection's starts: its key, name, filters, and whether a start was saved.
- `StartSetupsOut` classe: Answer of `GET /selection/starts`: the setups with groups in the selection, with filters.
- `_known` funzione: Refuses a setup (and filter) the selection does not hold: 404 `setup_not_found`.
- `_rows` funzione: A setup and filter's start rules and its formula.
- `selection_start_expression` funzione: Saves the setup's formula, for every filter (`filter` only picks the rows answered); a blank text leaves none. 404 `setup_not_found`; 409 `worker_busy`; 422 `ExpressionRefusal`.
- `selection_start_rows` funzione: The rows of a setup and filter with the app's start beside, and the setup's formula. 404 `setup_not_found`.
- `selection_start_rule` funzione: Saves one row for the setup and filter; every group that follows it is judged again at once. 404 `setup_not_found`; 409 `worker_busy`; 422 `{code: "rule_not_allowed", measure}`.
- `selection_starts` funzione: The setups of the selection's groups with their filters. Not paged: one per setup and filter (ADR 0011).
- `selection_starts_reset` funzione: Rimetti i valori di partenza: every filter of the setup and its formula back to the app's starts; the rows a group changed on the page stay. 404 `setup_not_found`; 409 `worker_busy`.

## backend/astrolog/api/services.py

- `put_sky_key` funzione: Tries the key on the sky service (lightpollutionmap.info) and saves it, or removes it when sent empty. Spaces and line breaks of a paste are trimmed.

## backend/astrolog/api/settings.py

- `_after_commit` funzione: What follows the written keys outside their transaction: selection, sky, orbits.
- `_missing` funzione: Codes, not sentences. A home site is never elected silently: nights need one, and a site nobody declared is invented data.
- `_moon_rule_changed` funzione: A rule that holds (`config.moon_rule_holds`) rewrites at once what it judged: the Moon calendar and the forecast of the home site.
- `_out` funzione: The settings for the API: values with secrets hinted, missing ones, factory values, ranges, choices and the theme shown now.
- `_solver` funzione: The plate solver's state: path and source in use, declared path, an environment variable that stops it, databases beside it, whether the admin set it.
- `_theme_now` funzione: In automatic mode, the theme shown now at the site and until when; else None.
- `_what_follows` funzione: In the writing transaction: what the written keys judged or named, rewritten.
- `forecast_follows` funzione: The home site's forecast written again: its planets culminate from `planner_alt_deg`.
- `moon_rule_follows` funzione: What the Moon rule judged, rewritten at once: the settings page and a restored backup.
- `read_settings` funzione: The preferences as saved, each secret shown only by its hint (`config.hint`), never whole; whether the first start is over (`wizard_done`); and the codes of what the app still lacks (`missing`): no home site, no solver, or a solver without its star database. Always 200.
- `read_solver` funzione: Where the app takes the solver from, and through which channel.
- `search_solver` funzione: *Find it for me*: what the app would find **ignoring the preference**.
- `stamp_wizard` funzione: The first start is over: completing or skipping the wizard is the same stamp. Reopening the wizard from Settings does not rewrite it: the stamp keeps the first time. Returns the settings.
- `write_settings` funzione: Writes the given keys and returns the settings as they now are. Either all pass or nothing does: half the preferences written would be worse than none, and whoever got one key wrong must not guess which ones went in.

## backend/astrolog/api/settings_nina.py

- `CameraStart` classe: A Gear camera's N.I.N.A. starting gain, offset, binning for broadband and narrowband.
- `CameraStarts` classe: Answer of `/settings/nina/cameras`: every camera's starts that Crea's rows begin from.
- `StartIn` classe: Request writing one camera's start for one band whole; a null field clears it.
- `_CAMERAS` costante: Gear's cameras by name: id, name, whether colour.
- `_FIELDS` costante: the numbers a camera's band start holds
- `_STARTS` costante: Every written start: camera name, band, gain, offset, binning.
- `_WRITE` costante: Writes one camera's band start whole, replacing what was there.
- `_list` funzione: Every Gear camera with its broadband and narrowband start, null where nothing is written.
- `camera_starts` funzione: One row per camera of Gear, broadband and narrowband, null where nothing is written.
- `starts` funzione: (camera name, band) -> gain, offset, binning: the start of Crea's rows.
- `write_camera_start` funzione: Writes one camera's band whole: a null clears it. 404 `camera_not_found`.

## backend/astrolog/api/sites.py

- `_FILE_NAME` costante: as a project name (models_projects)
- `_HORIZON` costante: route of a site's horizon file
- `_SELECT` costante: The nights shown: one all set aside is not (selezione.md, "Le ore").
- `_TEXT_BODY` costante: OpenAPI request body of the horizon put: the file's raw text, required.
- `_dew_follows` funzione: The dew threshold reads the home site's elevation: a new one rewrites its forecast.
- `_enough_or_raise` funzione: Refuses a site whose sky the frames have not measured yet: 409 `site_sky_not_measured`.
- `_horizon` funzione: A site's imported horizon, its columns taken out of the row: file, points, when, profile in degrees; None without one.
- `_make_default` funzione: Taken from the others before it is given, in the caller's transaction: the unique index does not tolerate even an instant with two homes.
- `_measured` funzione: Proposed when the measure is enough, of another class than the site's (none included), and not the class the user dismissed.
- `_name_taken_or_raise` funzione: Only the name index is the user's 409; any other broken rule is a fault, and stays one.
- `_out` funzione: Bortle is derived here from the brightness and never stored: a convention, not a datum.
- `_put_horizon` funzione: Its own connection, off the event loop, like every streamed body.
- `_row` funzione: A site's full row by id; 404 `site_not_found`.
- `_sky_key` funzione: Without the sky service's key nobody is asked: the sky is measured or chosen.
- `ask_service_sky` funzione: From the map (Dalla mappa): the sky service's brightness becomes the site's sky. Returns the site as it now is; on any refusal the sky stays as it was.
- `create_site` funzione: A new site, enriched by what its coordinates can tell, returned as it is now saved.
- `delete_horizon` funzione: Takes the horizon away: only the minimum altitude counts again. Returns the site as it now is.
- `delete_site` funzione: A site that has nights is not lost by mistake: the app refuses and says how many. If it was the home one, the app does not elect another by itself: it asks.
- `dismiss_measured_sky` funzione: Keep Bortle b0: the site stays as it is, and the measure is proposed again only when its class changes. Returns the site as it now is.
- `edit_site` funzione: What is sent wins, even when empty: sending a field empty means deleting it, and a field not sent stays as it was. Returns the site as it now is.
- `list_sites` funzione: The sites, the home one first and then by name, each with its number of nights and the codes of what is not known about it (`unknown`).
- `preview_point` funzione: What a point would be as a site -- its zone, offset and terrain elevation -- for the New site card before saving. Writes nothing; without network the elevation is None.
- `put_horizon` funzione: Imports or replaces the site's horizon: the body is the N.I.N.A. horizon file itself (`.hrz`, UTF-8 or UTF-16 with its mark), `name` its file name. The projects' hours, good months and next nights follow at once. Returns the site as it now is.
- `search_places` funzione: The places bearing that name, to fill in the coordinates without typing them by hand. It does not touch the database: searching creates nothing, and without network it returns an empty list -- the manual way always stays open. No pages: the cap is `place.search`'s.
- `set_default` funzione: "This is my home site": it decides the time zone of the nights. Returns the site as it now is.
- `use_measured_sky` funzione: Use Bortle b: the sky measured on the frames becomes the site's, with its nights. Returns the site as it now is.

## backend/astrolog/api/tonight.py

- `_HERE` costante: Only the rows written for where the site is now: a moved site has none until the round rewrites.
- `_here` funzione: The site's id, latitude and longitude, the parameters of the `_HERE` condition.
- `_next` funzione: First night from `night` on with that Moon event at the site, in the written calendar.
- `_site_sky` funzione: The site's name and sky brightness, mag/arcsec^2, with its Bortle class.
- `moon_calendar` funzione: The home site's Moon calendar as the background round wrote it (`spine/moon_calendar.py`): this month and the next, each night with its Moon, its dark hours, those without the Moon (the next nights say them even without a forecast), its step on the settings' Moon rule, whose two bounds travel along for the legend, and the nights shot that day from any site (SQL sums). Nothing is computed here: before the round has run, `nights` is empty.
- `tonight` funzione: Tonight's Moon from the home site, with the night's sky bands and its forecast summary.

## backend/astrolog/api/tonight_sky.py

- `COLUMNS` costante: Columns of `tonight_sky`: where and for which night the sky was computed, and the reply.
- `_highest_in` funzione: The highest point of a track inside the chart window; None if none falls in it.
- `_highest_planet` funzione: The planet highest in the chart window among those risen; None if none rises.
- `_iso` funzione: An instant as ISO 8601 text, None kept.
- `_moon_in_dark` funzione: The Moon up in the dark hours: its level, from when to when, whether it covers the start or the end of the dark; None if it never is.
- `_nights` funzione: Tonight and the next: at the site's noon the next is already written.
- `_planet` funzione: A planet's night: its name, its track, and its rise, set and highest point inside the chart window.
- `_shooting` funzione: Moonless and Moon-up stretches in time order, each with its band; neighbours of one band join, so a dim Moon rising adds no seam.
- `_sky_band` funzione: A band of the night's sky (day, a twilight, dark) for the reply, with start and end.
- `_sky_point` funzione: A track point for the reply: instant and altitude in degrees.
- `_written` funzione: Nights whose sky is written for where the site is now and in its zone.
- `follows` funzione: After the sites changed, outside their transaction: a sky that fails is logged and left to the round, it does not undo the saved site.
- `rebuild` funzione: The same two nights again, at once: what the Moon rule judged moves with it. Only this site's rows stay, so a former home site leaves nothing behind.
- `sky_of` funzione: The route's reply minus what it reads (site, weather, next phases); phase at midnight, not noon. `None` when the zone composes no midnight: the computation would raise.
- `step` funzione: Rewrites only when tonight or the next night is missing for where the site is now; True when it did. Without a site or a zone there is no sky to compute.

## backend/astrolog/api/weather.py

- `FULL_NIGHTS` costante: no source says from which day an hourly forecast stops being worth reading.
- `MAX_NIGHTS` costante: the current night and the six after; one more sometimes comes, not shown
- `REMOVED` costante: the Meteoblue key's status once the user removed it
- `_ARRIVED` costante: Per sky source, its last fetch of a site's nights from a night on.
- `_LAST_FETCHED` costante: When a site's nights of one kind were last fetched from the sources matching a pattern.
- `_NIGHTS` costante: A site's forecast nights of one model from a night on: hours and summary, in date order.
- `_SKY_SOURCES` costante: the sources, constants
- `_last_request` funzione: The site's last forecast request: when it was tried and how it went; None if never.
- `_night` funzione: A forecast night for the API: hourly in the first full nights, then a trend without hours, usable hours, upper wind, events, setups, measures but the Moon; planets named in `language`.
- `_same_key_status` funzione: The key already saved, last heard ok or limited: nothing to ask, the brake stays.
- `_scales` funzione: The Moon's steps are the settings' rule, the others fixed: a lookup, not a computation.
- `_seeing` funzione: Meteoblue's last attempt only with a key: it is what lets the page say why there is no seeing.
- `brief_of` funzione: One night's summary from the chosen model, as written; Tonight reads it.
- `next_good_of` funzione: After `night`, the first of the Meteo's nights judged `go`, as written: a choice among written verdicts, nothing computed.
- `put_meteoblue_key` funzione: Tries the key on the account and saves it, or removes it when it is sent empty. A pasted key carries spaces and line breaks along: an invisible character at the end would give a refusal nobody can explain, so they are trimmed.
- `refresh` funzione: Asks for the forecast now. If the service is silent the previous one stays, and the reply says why.
- `weather` funzione: The coming nights of the home site, from the model chosen in the preferences, as the forecast wrote them: changing model is reading another row.
- `weather_round` funzione: A weather round, then each running project's exposure tonight on the new hours: the weather does not know the spine (pyproject, the layers), so the two meet here.

## backend/astrolog/api/work.py

- `_same_pictures` funzione: End-of-job hook: the pipeline behind redraws the "same for all" previews, unless stopped.
- `after` funzione: True if the run started.
- `busy` funzione: Called before opening the transaction: the user's job, not the folders' round.
- `start` funzione: Raises `WorkerBusyError` while a job runs. Its end redoes the "same for all" pictures: a group stage moves references, and no round may come (ADR 0051).

## backend/astrolog/api/year.py

- `this_year` funzione: The current year up to tonight at home (`site_of.home_tonight`).

## backend/astrolog/astap.py

- `BLIND_RADIUS_DEG` costante: Search radius of a blind solve, without pointing hints: the whole sky, degrees.
- `CANDIDATES` costante: Where it installs itself on the three targets, when not in PATH.
- `DB_KINDS` costante: Star catalogue codes from the author's download list: current and old ones, which ASTAP still reads where they were never removed.
- `DB_NAME` costante: By name, since the extension changes with the format; the code is checked against the list, or any `x99_1.zip` would be a false "you have it". A new catalogue reads missing until listed.
- `ENV_EXE` costante: environment variable with the ASTAP executable's path
- `EXE_NAMES` costante: `astap_cli` first: it opens no window, the only one that works on a headless NAS.
- `FZ_SINCE` costante: hnsky.org says 2026.07.16: GUI only.
- `Launcher` classe: The launches of one pass, each child known: a stop kills them all, and none starts after. A `Run`, as `_run` is.
- `Launcher.__call__` metodo: Runs one command under the timeout and returns its code and output; -1 once stopped. A child past the timeout is killed and the timeout raised.
- `Launcher.__init__` metodo: Sets up the lock guarding the live children and the stop flag.
- `Launcher.kill` metodo: Stops the pass: kills every live child and refuses any later launch.
- `Launcher.running` metodo: How many launched ASTAP children are alive now.
- `Reason` classe: Why ASTAP gave no solution: no stars, no match, timeout, program, file or star database missing, unreadable or unsupported file (.fz, path), internal error.
- `SEARCH_RADIUS_DEG` costante: speed depends on field, not radius.
- `Search` classe: Where and how ASTAP looks: header's hints, its own downsampling.
- `Solution` classe: One ASTAP solve: centre, scale, rotation, CD matrix and warning, or the reason it failed.
- `Solver` classe: Which ASTAP and how it runs: one value for every launch.
- `Source` classe: Where the ASTAP program was found: user setting, environment variable, PATH or install folder.
- `TIMEOUT_S` costante: a free-field blind search that finds nothing runs past it (285 s measured).
- `_CATALOGUE` costante: Printed first on every launch (CLI-2025.11.19); the .ini does not say it.
- `_ERROR_WORDS` costante: Compared lowercase and by containment: the exact text changes, the key words do not.
- `_POLE_DEG` costante: Declination of a celestial pole, degrees.
- `_TEXT` costante: Lines of words, not numbers, in ASTAP's result file.
- `_VERSION` costante: Release date in ASTAP's `-h` help, `version CLI-2025.11.19`: year, month, day.
- `_cleaned` funzione: A written path without surrounding spaces and quotes.
- `_exe_folder` funzione: Folder holding the executable, links resolved; None when unknown or unreadable.
- `_in_code_page` funzione: Whether text encodes in the Windows ANSI code page without substitutions.
- `_reason_of` funzione: Failure code from the ERROR line of ASTAP's result; unknown words: no solution.
- `_run` funzione: Runs a command to the end within a timeout: exit code and standard output.
- `_search` funzione: ASTAP executable and its channel: a written path (preference, else variable) decides alone, (None, None) if not a file; else the PATH and the known install folders.
- `_short_name` funzione: Windows 8.3 short form of a path; None off Windows or when the volume keeps none.
- `_spawn` funzione: Own process group or session: the console's Ctrl+C would kill it before the app's stop, and a launch killed so is written `crashed`. Only the app kills it.
- `catalogue_folder` funzione: Where ASTAP reads its catalogues: the folder said, else beside the executable.
- `catalogues_in` funzione: Catalogue codes found in folder, sorted; none readable: empty.
- `code_page_path` funzione: ASTAP on Windows gets its command line in the ANSI code page: other letters turn `?` (measured, CJK). Then the 8.3 short name; None if volume keeps none.
- `command` funzione: Built without running it, so a test proves the forbidden flags are absent and the units are the ones ASTAP wants. No `-wcs`: nobody reads the .wcs, ASTAP writes one anyway.
- `find_exe` funzione: Calls `_search`, not `where_exe`: the suite's fence replaces both public ones, and one going through the other would pick up the stub even when captured on purpose beforehand.
- `from_ini` funzione: Also the cache's path. A half-written result can say `PLTSOLVD=T` without the numbers: it counts as no solution, so the cache reader drops it and solves again.
- `half_written` funzione: `PLTSOLVD=T` without the centre: cut mid-write, not a sky that fails.
- `read_ini` funzione: Its keys are a FITS header's (`PLTSOLVD`, `CRVAL1`, `CD`), so the existing WCS reader reads it unchanged. A missing file is an empty dict.
- `read_ini_text` funzione: ASTAP writes `KEY=value` lines both in the result file and on screen: one reader.
- `solve` funzione: Writes `<out_base>.ini` and `.wcs` where we say, never beside the user's FITS. Never raises for the solver's fault: a missing or hung ASTAP is a frame without sky and its reason.
- `star_databases` funzione: Only beside the resolved executable, not in known install folders, which would show another program's catalogue. Looked at, not asked: asking ASTAP means running it.
- `version` funzione: Release date from `-h` help (`version CLI-2025.11.19`). Unread: None.
- `where_exe` funzione: The channel is shown because the automatic search is wrong exactly when it finds something (an old ASTAP in PATH). The user's choice beats the variable, except on a NAS (`solve`).
- `wrong_env` funzione: `ASTROLOG_ASTAP` as written when it leads to no file: without a preference the run stops on it (`_search`), so the screen names it.

## backend/astrolog/catalog/__init__.py

- `CatalogEntry` classe: A row of `catalog_entries`, without the unit vector only the cone search reads.
- `NamedEntry` classe: Found by a designation: `is_primary` says whether it is the entry's own name.
- `NearEntry` classe: Found by the cone, with its distance from the centre.

## backend/astrolog/catalog/bundle.py

- `DATA` costante: folder of the shipped `catalogo-*.json` file
- `path` funzione: Two files in the folder are a fault, not a choice: loading the first in alphabetical order would silently use an old catalogue.
- `read` funzione: Version and entries of the catalogue file; missing, unreadable or empty: (None, []).

## backend/astrolog/catalog/designation.py

- `CODES` costante: Every catalogue code `parse` can return.
- `_AS_WRITTEN` costante: The code the shipped file uses where the user knows the extended spelling.
- `_CATALOGS` costante: Code -> spellings, tried in order (it matters where one prefixes another). Written out: `Sh2` carries a digit, and `Lynds` is left out because it could be LBN or LDN.
- `_DIGITS` costante: Leading zeros do not count (`NGC 0224`); up to two trailing letters do (`NGC 7331A` is another). The number starts at a non-zero digit: `0*(\d+)` splits zeros many ways, quadratic backtracking.
- `_FLAGS` costante: regex flags of every designation pattern
- `_NUMBER` costante: the number after a catalogue code, spaces or hyphens between
- `_PATTERNS` costante: code, compiled name pattern
- `_PK` costante: Perek-Kohoutek has no number but a galactic coordinate (`PK 205+14.1`).
- `_SH2_SPACED` costante: SIMBAD writes `Sh 2-155`; detached from `Sh`, the 2 needs a separator after it (`Sh 21` is none).
- `_pattern` funzione: Inside an extended form space and hyphen are the same and may be missing: `Wolf-Rayet`, `Wolf Rayet` and `WolfRayet` are one catalogue.
- `key` funzione: `NGC 224` -> `NGC|224`: one key written at load and searched here, instead of normalising columns inside the query, so the index is really used.
- `parse` funzione: `(catalogue, number)`: `M31`, `M 31`, `M 031` and `Messier 31` are the same object.
- `sort_key` funzione: Sort key of a designation: catalogue code, then its number by value, then the text.

## backend/astrolog/catalog/family.py

- `Family` classe: What kind of thing, by family (archivio.md): the catalog's code is too fine to choose by.
- `TYPE_FAMILY` costante: The catalog's codes (schema.sql, catalog_entries.type_code); one missing here reads "other".
- `family_sql` funzione: The family of a `type_code` column, in SQL; constants only, so no placeholder.

## backend/astrolog/catalog/fuzzy.py

- `loose` funzione: Case, accents and spaces folded, both on the query and on the names it meets.
- `within_one_edit` funzione: Levenshtein distance at most 1, in one pass: one substitution, insertion or deletion.

## backend/astrolog/catalog/load.py

- `LIKE_THE_MOON` costante: from here "like the full Moon"
- `MOON_ARCMIN` costante: the one full Moon of the rigs' fields
- `MORE_MOONS` costante: from here "more than N Moons"
- `NO_PARSECS` costante: from here only light years
- `PARSEC_LY` costante: Light years in one parsec.
- `PARSEC_STEP` costante: parsecs to the ten
- `_designations` funzione: Main designation first, each as `[catalogue, number]`.
- `_entry_row` funzione: One `catalog_entries` row from a file entry: position, unit vector, derived columns.
- `_kinds` funzione: Two fields in the file: `kind` is the main family and every entry has it, `k` holds only the extra ones, so both are read.
- `_name_rows` funzione: An unreadable code still loads but is logged, since its designations are unreachable. A designation claimed twice keeps the first; the primary is chosen after the drop, not before.
- `beside_the_moon` funzione: `(more|like|less, whole Moons with more)` against the full Moon.
- `extent_ly` funzione: How big it really is, small angle, two figures: the catalog's numbers are not finer.
- `load_catalog` funzione: Entries loaded: zero if this version is already in, or if the file is missing or unreadable, and the app starts anyway.
- `loaded_version` funzione: Version of the catalogue now in the database; None before the first load.
- `parsecs` funzione: To the ten, half up as the board; none for the far ones, read in light years.
- `unit_vector` funzione: On the unit sphere a cone search is a box on three indexed axes, and the right ascension wrap at 0/360 disappears instead of being a case to remember.

## backend/astrolog/catalog/lookup.py

- `_FIELDS` costante: columns read into a CatalogEntry
- `_columns` funzione: SELECT list of the entry columns, each with an optional table prefix.
- `by_designation` funzione: Also `is_primary`, whether the name searched is the entry's own: `NGC 224` and `M 31` are one object, and identify tells `exact_name` from `historic_name` by it.
- `by_slug` funzione: The catalogue entry with this slug; None if absent.
- `in_cone` funzione: Nearest first, each with its `sep_deg`: choosing the subject needs the offset, not only the list.
- `names_by_slug` funzione: The names of many entries in one query; a slug that is gone is missing.

## backend/astrolog/catalog/sesame.py

- `Found` classe: A name resolved by Sesame: main name, coordinates, object type and the resolver that answered.
- `Resolver` classe: The Sesame service that answered a name: SIMBAD, NED or VizieR.
- `URL` costante: oxp: XML in degrees; SNV: Simbad, then NED, then VizieR .
- `_GALAXIES` costante: SIMBAD's object types in the catalog's codes : the whole `G` branch is a galaxy; a candidate (`?`) or anything else is no code.
- `_TYPES` costante: SIMBAD object type -> the catalog's type code.
- `_found` funzione: One Sesame resolver's answer as a found object; None without a known resolver or position.
- `_number` funzione: Text as a float; empty or not a number: None.
- `_resolver_of` funzione: By containment: a CDS cache hit says `Sca=Simbad (CfA, via client/server)`.
- `resolve` funzione: `None`: Sesame answered and nobody knows the name. An empty name never goes out.
- `type_code_of` funzione: The catalog's type code of a SIMBAD object type; None when unknown or absent.

## backend/astrolog/clock.py

- `NIGHT_SQL` costante: The frame's night in SQL, for a `GROUP BY`: the column `scan` writes with `night_date` in the site's zone.
- `_START_HOUR` costante: A night is looked at from noon of its day, in the site's zone.
- `_day_of` funzione: The calendar day of a `YYYY-MM-DD` night name.
- `_in_zone` funzione: Without an offset it is UTC, as the standard says of `DATE-OBS`.
- `elapsed_s` funzione: Seconds: a test read lasts three seconds, and zero minutes would say nothing happened. `None` for a run still open or an end before the start: a negative is worse than a blank.
- `iso_z` funzione: UTC, to the millisecond, with the Z.
- `local_iso` funzione: ISO with its offset, in UTC without a zone: the page only cuts it, the writer picks the zone.
- `midnight_of` funzione: Midnight the day after the night's name, since the Moon moves through it; `None` without a zone, because UTC would be another place's sky.
- `night_date` funzione: Noon to noon in the given zone, because the same instant falls on two nights in Rome and in Arizona. Without a zone it is read in UTC, the only zone the file knows.
- `night_of` funzione: `night_date` of an instant already in the site's zone.
- `night_span` funzione: Noon to noon around an aware instant, in its own zone; end excluded.
- `night_window` funzione: (start, true hours): a clock-change night lasts 23 or 25 (`seconds_between`).
- `now_iso` funzione: The current instant in the database's form: UTC, milliseconds, Z.
- `parse_iso` funzione: An ISO instant as a datetime, a trailing Z read as UTC; empty or malformed: None.
- `relative_day` funzione: The civil day of an instant by the site's clock, said as today or yesterday; None for older days or without a zone. Civil, not `night_date`: past midnight it is today.
- `seconds_between` funzione: In UTC: two instants in one zone subtract by the wall clock, an hour off the night it changes.
- `spans_s` funzione: How long stretches last together, each by `seconds_between`.

## backend/astrolog/db/config.py

- `AHEAD_KEYS` costante: What its group and next night are computed from, besides its months (`spine/project_ahead.py`).
- `CHOICES` costante: Keys whose value must be one of a closed list.
- `KEYS` costante: Every preference key: its type, factory value and where that value comes from.
- `Key` classe: One preference key: the type of its value, the factory value and where that value comes from.
- `LANGUAGE` costante: Its change renames the Moon's and the planets' objects (`spine.body_names`).
- `LANGUAGES` costante: The languages the app is translated into (`frontend/src/i18n/lingue.ts`).
- `MOON_FLOORS` costante: Altitudes the Moon may count from, degrees.
- `MOON_KEYS` costante: The Moon's rule, read together: a change rewrites what it judged (`moon_rule`).
- `OutOfRangeError` classe: The right type, outside `RANGES`: the screen can say the range, not "wrong type".
- `Preferences` classe: One field per key of `KEYS`, in its order: the settings page lists them so. The two without `None` have a factory value, and a stored NULL falls back to it.
- `RANGES` costante: A number outside its range would make every night good, or none; the planner's are the bounds of the board (Impostazioni.dc.html, Planner).
- `SEASON_KEYS` costante: What a project's good months are computed from (`spine/project_seasons.py`).
- `SECRETS` costante: Service keys leave the app only as a `hint`, never whole.
- `SELECTION_KEYS` costante: What the selection's starts read (`selection.rules.starts_of`): a change rewrites its bounds.
- `STEPS` costante: Crea splits the hours in half hours: a start off the step never sums.
- `THEME_ACCENTS` costante: Accent colours the theme offers.
- `THEME_MODES` costante: Automatico: dark from sunset to sunrise at the home site (`spine/theme.py`).
- `TRIED_ELSEWHERE` costante: Written only after a check against the account, by their own route, not by the generic write.
- `TWILIGHTS` costante: Darkness narrowband may start from: astronomical dark or nautical twilight.
- `VIEW_KEYS` costante: What the forecast view is written from besides the Moon rule: a planet culminates from it.
- `WEATHER_MODELS` costante: A weather model outside this list would give an empty page with no reason.
- `_YOURS` costante: source of a factory value no convention fixes
- `_fraction` funzione: ING writes the Moon as a lit fraction: 25 -> "0,25", Italian comma.
- `ahead_values` funzione: The `AHEAD_KEYS` values in key order: a project's group and its tonight are rewritten when they change.
- `defaults` funzione: Factory value of every preference key.
- `hint` funzione: The last four characters: enough to answer "is it the one I entered?".
- `moon_avoidance` funzione: (distance at full Moon, days to its half) for `vocab.filters.MoonBand`.
- `moon_rule` funzione: Altitude 0 is the rise, where refraction and radius already lift the Moon: -0.833.
- `moon_rule_holds` funzione: Marginal never under good, or a night would be marginal and good at once.
- `read` funzione: Every key: the saved value in the key's type, or the factory one.
- `write` funzione: `KeyError` for an unknown key, `ValueError` for a value of the wrong type: rejected here, where the API can answer 422, not on read.

## backend/astrolog/db/connect.py

- `SCHEMA_PATH` costante: the database's only schema
- `StaleSchemaError` classe: The database was made by another schema.sql: no migrations, it is made again (ADR 0040).
- `_set_aside` funzione: Renames the database with its `-wal` and `-shm`, first free number: never deleted.
- `_shape` funzione: Tables with their columns, plus the names of views, triggers and indexes.
- `connect` funzione: `check_same_thread=False` is for a connection used, one at a time, from a thread other than the one that opened it: the worker and each API request.
- `create_database` funzione: Raises if the file exists and is not empty: recreating is an explicit act (`tools/reset_db.py`), never a side effect.
- `ensure_database` funzione: Creates it if missing; one not of schema.sql (later `no such column`) is refused, or with `set_aside` (a NAS: no terminal for tools/reset_db.py, #97) renamed and made again.
- `schema_sql` funzione: Text of schema.sql, the script that creates every table, view, trigger and index.

## backend/astrolog/db/declared.py

- `declared` funzione: The row's presence wins over what was detected.
- `declared_by_key` funzione: `declared` of every key at once: a page with many questions reads its answers in one go.

## backend/astrolog/db/derived_fresh.py

- `ARCHIVE` costante: One sign for the options and the rows: one writer, the same inputs (schema.sql, derived_fresh).
- `is_fresh` funzione: Whether the Archive's derived tables are current with their inputs.
- `mark_fresh` funzione: Inside the writer's BEGIN IMMEDIATE, after the tables: no write can fall in between.
- `mark_stale` funzione: For an input a trigger cannot watch: a table its writer rewrites whole every round.

## backend/astrolog/db/idlist.py

- `IN_LIST` costante: SQL subquery of the listed ids, for `id IN ...`.
- `TABLE` costante: temp table holding the ids of one query
- `grouped` funzione: One query for many ids, split by `key`; `sql` carries `{listed}`, plus its values when it has other placeholders. No ids, no query.
- `holding` funzione: Yields the SQL for "among these ids": `WHERE id IN {listed}`.

## backend/astrolog/db/inserted.py

- `inserted_id` funzione: The id of the row an INSERT just wrote; sqlite3 types `lastrowid` as optional.

## backend/astrolog/db/night_weather.py

- `GIVEN_UP` costante: `n` is `nights`: refused alone on enough days, asked no more. three different days: not a bad afternoon of the service
- `OF_THE_NIGHT` costante: `w` is `weather_nights`, `n` is `nights`; the one parameter is the row's `kind`.

## backend/astrolog/db/paths.py

- `APP_NAME` costante: folder name under the platform's user data directory
- `_subdir` funzione: A named folder inside the data folder, created if missing.
- `cache_dir` funzione: Folder of rebuildable files: ASTAP's results, downloaded orbits.
- `data_dir` funzione: The app's data folder, created if missing: `ASTROLOG_DATA_DIR`, else the platform's.
- `data_root` funzione: The canonical root the FITS folders must live under (the mounted volume on a NAS); None means no confinement, as on a desktop.
- `db_path` funzione: Path of the SQLite database file in the data folder.
- `log_dir` funzione: Folder of the app's log files.

## backend/astrolog/db/replace_table.py

- `replace_rows` funzione: Table, columns and condition are the caller's constants, never user values: those travel in `args`. `rows` are tuples in `columns` order.

## backend/astrolog/db/transaction.py

- `transaction` funzione: Writer takes lock at start, so busy_timeout waits. Deferred, a read then a write fails at once if another writer committed between (WAL, stale snapshot): Behind writes beside the app.

## backend/astrolog/ephemeris/__init__.py

- `CALENDAR_STEP_MIN` costante: The Moon calendar counts dark hours on samples: two months of nights in one call per body.
- `CEILING_STEP_DEG` costante: The night chart's ceiling rises in round ticks, so nearby sites share the same scale.
- `GRID_STEP_MIN` costante: Crossings are interpolated, so the step sets how dense the search is, not the error.
- `MAX_DECLINATION_DEG` costante: Upper bound, rounded up: a bound too low clips the curve.
- `SYNODIC_MONTH_DAYS` costante: Mean synodic month: the age's scale.
- `TRACK_STEP_MIN` costante: drawn curve needs far fewer points than the search. Multiple of GRID_STEP_MIN: the stride is an integer division, so the points would drift off the step.

## backend/astrolog/ephemeris/bodies.py

- `_TARGET` costante: DE421 has the giants only as barycentres; their moons move them by milliarcseconds.
- `_altaz` funzione: Topocentric (the Moon's parallax is nearly a degree), geometric: no refraction.
- `_timescale` funzione: Skyfield's time scale, built once from its bundled tables.
- `as_times` funzione: One `Time` for the whole list. An instant without a zone is refused, never read as UTC. Nutation IAU 2000B: half the cost of 2000A, within 1 mas (IERS Conventions 2010, 5.5.1).
- `astrometric` funzione: Light time in, aberration not: from the site (lat, lon East +) when given, else geocentric.
- `body_altitudes` funzione: Refraction lives in `RISESET_DEG`, a threshold, not in the altitude.
- `body_azimuths` funzione: Degrees east of north.
- `covered` funzione: The span every DE421 segment holds, a day in from each edge for the light time. Outside it the kernel raises: a caller asks only inside.
- `covers` funzione: A frame's date comes from its header, and a wrong clock says 1970 or 2099.
- `kernel` funzione: DE421 from the skyfield-data wheel: no download, no folder. Path built by hand, since `get_skyfield_data_path` warns about a file of the wheel the app never reads.
- `observed` funzione: Apparent: aberration and light bending in too. The call every altitude and phase goes through.
- `sampled_night` funzione: The grid of a night and the body's altitude on it, in UTC: the one costly step.
- `tt_times` funzione: Julian days in TT, the scale of orbital elements: no zone to check.

## backend/astrolog/ephemeris/frames.py

- `MoonAndSun` classe: Moon and Sun at a frame's time: Moon altitude, distance from the centre, lit fraction, Sun altitude.
- `_from_site` funzione: The Moon seen from the site (parallax nearly a degree). Separation without aberration on both sides: a catalogue star has none, and the Moon's light time is in.
- `directions` funzione: Unit vectors on ICRS axes, (3, n); an unknown centre points anywhere, its answer is None.
- `moon_and_sun` funzione: One per frame: its instant, its site (lat, lon East +), its centre (RA, Dec J2000). None: an instant outside DE421, a header's wrong clock, so one frame never sinks the others.

## backend/astrolog/ephemeris/grid.py

- `between` funzione: The instant at `fraction` of the way from `t0` to `t1`: crossings are interpolated.
- `first_crossing` funzione: Interpolated between samples, so the step isn't the error. None, not a made-up time, when there is no crossing (above the polar circle the Moon can miss the horizon).
- `night_grid` funzione: Instants every `step_min` minutes for `hours` real hours, both ends included. Built in UTC: wall-clock arithmetic across a DST change would bend the grid and invent crossings.
- `require_zone` funzione: Read as UTC, a naive instant would put a distant site's night half a day off.

## backend/astrolog/ephemeris/horizon.py

- `FULL_TURN` costante: Azimuth of a full turn, degrees.
- `HorizonError` classe: Fewer than two azimuth-altitude pairs: the file says nothing about the horizon.
- `HorizonFile` classe: A parsed horizon file: how many pairs it held and its points by azimuth, edges closed.
- `MIN_POINTS` costante: Fewest azimuth-altitude pairs a horizon file needs.
- `_NUMBER` costante: Plain decimals only: float() would also take nan, inf, 1_0 and non-ASCII digits.
- `_SPLIT` costante: Separators between azimuth and altitude on a horizon line.
- `_close_edges` funzione: Missing 0 and 360: the point nearer an edge stands for both; one of them: it copies.
- `_pair` funzione: One line as (azimuth, altitude) degrees; comment, wrong count or out of range: None.
- `altitude_at` funzione: On the straight line between the two points around `azimuth`, taken modulo a turn.
- `parse_hrz` funzione: A `.hrz` horizon as azimuth-altitude points, edges 0 and 360 closed; too few: error.

## backend/astrolog/ephemeris/in_field.py

- `BodySeen` classe: The Sun, Moon or a planet at a frame's time, with its astrometric position.
- `FIELD_BODIES` costante: The Sun is never in a solved night field; Pluto goes with the comets (MPC 134340).
- `NEEDS_SITE` costante: Without a site the Moon is off by up to its parallax, nearly a degree: not placed.
- `bodies_seen` funzione: One list per frame (site: lat, lon East +, or None). Empty outside DE421: a header's wrong clock, so one frame never sinks the others.
- `mid_exposure` funzione: Start plus half the exposure; exposure unknown: the start.
- `mid_instant` funzione: `mid_exposure` as an instant: a header's time without zone is UTC (FITS standard 4.0, DATE-OBS).

## backend/astrolog/ephemeris/kepler.py

- `DAY_S` costante: Seconds in a day.
- `MU_SUN` costante: au^3 / d^2
- `_ITERATIONS` costante: cap; a solved body stops moving long before
- `_LAGUERRE_N` costante: Laguerre-Conway converges from a crude start on every conic (Conway 1986); order 5 is his.
- `_SERIES_BELOW` costante: |z| where the closed forms lose digits to cancellation
- `_SQRT_MU` costante: square root of the Sun's GM, au^1.5 / d
- `_TOLERANCE` costante: relative step on the universal variable
- `_start` funzione: Vallado's first guess for an ellipse; elsewhere the circular-speed one: Laguerre does the rest.
- `hop` funzione: At most half a day: second order in the Sun's pull. The jerk term, the first left out, stays under 2" for a comet at 0.3 au (12k exact solves of `propagate` cost 200 s).
- `propagate` funzione: Heliocentric state after `dt_days` (one per body, negative backwards).
- `stumpff` funzione: C(z) and S(z): trigonometric for an ellipse, hyperbolic for a hyperbola, series near 0.

## backend/astrolog/ephemeris/many.py

- `Sky` classe: Instants by objects, in degrees: geometric altitude, azimuth east of north, hour angle from -180 to 180.
- `_BLOCK` costante: instants x objects per block: a few float64 arrays of it stay near 10 MB each.
- `_WRAP_DEG` costante: An hour angle jumping by more than this between two samples is the wrap at 180, not a transit.
- `_at` funzione: The altitude straight between the two samples around `at`.
- `_horizontal` funzione: North, east, up components as altitude, azimuth and hour angle in degrees.
- `_inner_top` funzione: The top sample strictly inside (lo, hi), moved onto its parabola when it is a peak.
- `_motion` funzione: Per instant: observer's velocity over c (aberration) and the ICRS to north-east-up turn. Outside DE421 (a wrong clock) no aberration, under 21": the Earth still turns (ADR 0046).
- `_positive` funzione: How much of a straight stretch from `start_m` to `end_m`, `width` long, is above zero.
- `_seconds` funzione: Seconds of each instant since the first.
- `_unit` funzione: Unit vectors of many sky positions in degrees, stacked as rows x, y, z.
- `fixed_altaz` funzione: One object: the catalogue and a single target count with the same code.
- `fixed_altaz_many` funzione: Points fixed on the ICRS sky (J2000 catalogue coordinates, no proper motion).
- `fixed_altaz_paired` funzione: Point k at instant k, one site: the frames of a site, each at its own time; 1-D arrays.
- `highest_many` funzione: Per object, the highest inside the allowed sky: the edges of each stretch, the samples inside, and a parabola through the top one, which on a 3-minute grid sits up to a sample off.
- `horizon_many` funzione: `horizon.altitude_at` on an array: the same broken line, modulo a turn.
- `transits` funzione: Per object, the local hour angle passing zero from east to west, interpolated; None if it does not inside the instants.
- `visible_s_many` funzione: Seconds with a positive margin inside the allowed sky, per object: the margin straight between samples, as `target._above` interpolates its edges.

## backend/astrolog/ephemeris/minor.py

- `ACTIVE_AU` costante: Water ice stops driving a comet beyond this distance: past it no jets push it off its orbit.
- `Cone` classe: A circle on the sky searched for comets and asteroids: centre and radius in degrees.
- `MEASURED_Q_AU` costante: closest perihelion the one-day N-body step was checked on, au
- `MinorSeen` classe: A comet or asteroid inside a searched circle: designation, position and estimated magnitude.
- `_ECLIPTIC` costante: MPC elements are ecliptic J2000; skyfield's matrix turns ICRS into that ecliptic.
- `_HG` costante: Coefficients (A, B) of the two phase terms in the asteroid H, G magnitude.
- `_Sky` classe: What one frame sees of a group's bodies at its instant.
- `_Sky.__init__` metodo: Keeps orbits, times and observer positions; turns each circle into a centre vector and cosine.
- `_Sky._magnitude` metodo: Apparent magnitude of one body: comet total from H, K, asteroid from H, G; None without H.
- `_Sky.look` metodo: The bodies of a group inside circle k, positions corrected for light time, orbits valid then.
- `_apparition` funzione: Per instant, whether a comet's elements still hold: own apparition, no perihelion crossed, or one crossed with the instant inside its active span. Far or unbound: always.
- `_groups` funzione: Bodies sharing an epoch integrate together; a body valid at no frame is dropped.
- `_observers` funzione: Heliocentric observer, (instants, 3): the Earth's centre, or the site on it.
- `_radec` funzione: RA in [0, 360): a tiny negative angle modulo 360 rounds to 360.0.
- `_states` funzione: `(frame, r, v)` for the group at every frame instant: integrated from the epoch, or two-body for the MPC's unperturbed fits, which is how the MPC made them.
- `comet_magnitude` funzione: Total magnitude as the MPC's H and K mean it: m = H + 5 log Delta + 2.5 K log r (B. Gray, Project Pluto; the BAA's K1 is 2.5 K). A forecast: comets miss it by magnitudes.
- `magnitude_hg` funzione: Asteroid apparent magnitude from H and G, Sun and observer distances in au, with phase.
- `minor_seen` funzione: One list per frame: the bodies inside its cone. A frame outside DE421 gets none.
- `perihelion_states` funzione: Position and velocity at perihelion, ICRS axes.
- `valid` funzione: A comet only in its elements' apparition, at any distance: another perihelion between them and the frame pushed it (46P 2018, 2025 elements: 216'). Asteroids always.

## backend/astrolog/ephemeris/moon.py

- `CalendarNight` classe: One night of the Moon calendar: phase, lit percent, dark and moonless dark seconds, Sun-down span.
- `DarkSpans` classe: The dark split by the Moon: below the rule's floor, and above it.
- `MoonNight` classe: A None rise or set means "not in this window", not "never"; `highest` is always there. `grid` is every sample, unrounded; `track` picks from it.
- `MoonPhase` classe: In the order of the lunar month: the closed list of what this module can answer.
- `PHASES` costante: every phase name, in the order of the lunar month
- `Phase` classe: The Moon's phase name and lit percent at one instant.
- `PhaseEvent` classe: A new or full Moon and the instant it happens.
- `TrackPoint` classe: One sample of an altitude track: the instant and the altitude in degrees.
- `_COMPASS` costante: The sixteen compass points, clockwise from north.
- `_MAIN_PHASES` costante: Main phases are instants: the night holding one takes its name, between them half lit splits.
- `_WAXING` costante: Phases lit on the right as seen from the northern hemisphere.
- `_ecliptic_longitudes` funzione: Degrees, one per instant asked, on the true ecliptic of date: in the Moon-Sun difference the equinox, true or mean, cancels out.
- `_join` funzione: Appends a stretch, merging it into the last one when they touch.
- `_lit` funzione: Illuminated fraction from elongation: 0 with Moon and Sun together, 1 when opposite.
- `_moon_sides` funzione: Each step in UTC, cut where the Moon crosses the floor; True below it.
- `_night_skies` funzione: Dark, moonless dark (read as Tonight reads them, #141) and the Sun-down span; one ephemeris call per body, the Moon only on steps touching the dark: it costs three times the Sun (#87).
- `_offsets_and_elongations` funzione: Per instant, Moon minus Sun ecliptic longitude and their separation, degrees, geocentric.
- `_split` funzione: Moon steps (instant, altitude, next instant, altitude) against the dark, in UTC: the hour the clocks repeat has two instants with one wall-clock key. Answered in `zone`.
- `_sun_down` funzione: From sunset to sunrise; the window's edges where the Sun never rises.
- `_touching_dark` funzione: Both ends of each step with the Sun at or below the dark's floor at either end.
- `_track` funzione: A window's Moon from its sampled altitudes: rise, set, highest, thinned curve, full grid.
- `age_days` funzione: Days since new Moon, from the phase angle on the mean synodic month: good to about half a day, and the screen says whole days.
- `ages_days` funzione: `age_days` for many instants, one ephemeris call.
- `altitudes` funzione: The Moon's altitude from the site at each instant, degrees.
- `avoidance_deg` funzione: Target Scheduler's Lorentzian (planner.md, "Luna per oggetto"): the full distance at full Moon, half of it `half_days` away from full.
- `azimuth_deg` funzione: The Moon's azimuth from the site at an instant, degrees.
- `calendar_nights` funzione: For each night (date, window start, hours): the Moon at midnight, and how long the sky is astronomically dark with the Moon below `floor_deg`. One call per body for all.
- `compass` funzione: The sixteen points, each 22.5 degrees wide and centred on its direction.
- `dark_seconds` funzione: For each night: seconds of astronomical dark, and of those with the Moon below the floor.
- `dark_spans` funzione: The dark split where the Moon crosses `floor_deg`, the crossing interpolated as the Sun's band edges are: the one home of the moonless dark (#141).
- `distance_km` funzione: Between the centres (geocentric), the figure the almanacs publish.
- `lit_fractions` funzione: 0-1, unrounded: the light of `phases` without the name. Empty in, empty out.
- `lit_side` funzione: `"left"` or `"right"`: waxing is lit on the right, mirrored from the southern hemisphere, where the Moon is seen upside down.
- `main_phases` funzione: New and full Moon between two instants: the phase angle crossing 0 and 180, on an hourly grid and interpolated. In UTC.
- `midnight_phases` funzione: Each (night, zone) at its midnight (effemeridi.md), one ephemeris call; none without a zone or outside the ephemeris (a header's wrong clock).
- `moonless_dark_left_s` funzione: For each track point: dark with the Moon below `floor_deg` from there to the end, read off `dark_spans` so both numbers of Tonight are one.
- `night_track` funzione: The Moon over one window from the site: rise, set, highest point and altitude curve.
- `night_tracks` funzione: Each window (start, hours) from one sampling for all: one ephemeris call per night, forty nights one by one, took seconds with astropy (#87).
- `phase` funzione: Geocentric, so it takes no site.
- `phase_name` funzione: Moon-Sun longitude difference at night's start and end (end excluded), lit at the instant. Public so rule is tested directly.
- `phases` funzione: All in one ephemeris call, with each instant's night ends. Empty in, empty out: nothing to ask the ephemeris.
- `separations_deg` funzione: Moon to a J2000 point, from the site: the Moon's parallax is nearly a degree. Astrometric, so both sit in ICRS like the catalogue.
- `separations_many_deg` funzione: The same, one instant and many points: the catalogue at midnight.
- `sky_ceiling` funzione: The night chart's top: the highest the Moon can ever reach from this latitude, rounded up to the tick, capped at the zenith. It depends on the site only, so nights compare at a glance.

## backend/astrolog/ephemeris/mpc.py

- `Kind` classe: Which kind of minor body an MPC orbit describes: comet or asteroid.
- `Orbit` classe: Heliocentric osculating elements, ecliptic and equinox J2000, times in TT Julian days. `slope` is G for an asteroid, K for a comet; `perturbed` False: the MPC's own two-body fit.
- `_CENTURY` costante: Century of a packed date's first letter.
- `_PACKED_DIGITS` costante: Packed month and day digits: the position of the character is the value.
- `_number` funzione: A fixed-width column as a float; blank: None.
- `asteroid` funzione: One line of MPCORB; `None` for a header line or one without its readable name.
- `comet` funzione: One line of AllCometEls; `None` for a line too short to hold the elements.
- `julian_day` funzione: Gregorian date to Julian Day: Meeus, *Astronomical Algorithms*, 2nd ed., ch. 7.
- `packed_epoch` funzione: "K2669" -> 2026 June 9.0 TT.

## backend/astrolog/ephemeris/nbody.py

- `STEP_DAYS` costante: Runge-Kutta step of the integration, days.
- `_GM` costante: GM of each planet with its moons, au^3/d^2.
- `_PLANETS_GM` costante: GM of each planet with its moons, km^3/s^2.
- `_accel` funzione: Sun plus planets, with the indirect term: the Sun itself is pulled too.
- `_one_side` funzione: `at_instants` for the instants on one side of the epoch: Runge-Kutta steps away from it, a two-body hop from the nearest node to each instant.
- `_planets` funzione: Heliocentric planets, shape (nodes, 8, 3).
- `at_instants` funzione: `(index into wanted, r, v)` for every instant, in no fixed order: the node nearest each instant, then a two-body hop of at most half a step.

## backend/astrolog/ephemeris/planets.py

- `PLANET_RISESET_DEG` costante: A point source rises at refraction 34' alone, no radius.
- `Planet` classe: The four bright planets the night chart draws: Saturn, Jupiter, Mars and Venus.
- `PlanetNight` classe: One planet's altitude track through the night, for the chart.
- `PlanetSpan` classe: A planet inside a stretch: its first rise and set there (None: not there), and its top.
- `night_tracks` funzione: Sampled straight at the curve's step: no rise or set is searched, so the fine grid the Moon needs would cost five times more for nothing. Answered in `start`'s zone.
- `within` funzione: On the drawn track, interpolated: the chart and its legend read the same curve.

## backend/astrolog/ephemeris/sun.py

- `ChartWindow` classe: The span a night chart covers, with dark start and end and every dark stretch in order.
- `FLOORS` costante: Brightest to darkest, each with the floor that holds it up; below the last floor it is dark.
- `Sky` classe: How dark the Sun leaves the sky: day, civil, nautical or astronomical twilight, or dark.
- `SkyBand` classe: A stretch of the night under one sky state, from start to end.
- `SunEvents` classe: None: not in this night. Evening is the first crossing down, morning the last up: a dark broken by twilight does not make a second evening.
- `_AROUND_MIDNIGHT` costante: minutes; equation of time stays within 17
- `_EVENING` costante: by floor crossed
- `_HAIR` costante: A threshold is the floor of the band above and `_band_of` compares with `>`: rising, the band above is asked for by stepping just over the threshold.
- `_HALF_HOUR` costante: chart margin, Design board v37
- `_MORNING` costante: Names of the morning Sun events, indexed by the band floor the Sun crosses while rising.
- `_RANK` costante: brightest first
- `_YEAR` costante: any latitude gets dark within a year, poles included
- `_band_of` funzione: Sky band of a Sun altitude in degrees: the first whose floor it is above, else dark.
- `_crossings` funzione: Every threshold crossed between two samples, in crossing order: a coarse step can jump a whole band, and a rule that holds only on a fine grid is not a rule.
- `altitudes` funzione: The Sun's altitude from the site at each instant, degrees.
- `at_least` funzione: A sky at least as dark as `darkest_from`: the same test `sky_spans` cuts with.
- `chart_window` funzione: From half before the sunset's hour to half after the sunrise's nearest hour: whole hours sit mid-column (board v37), so both stay inside. Without a sunset or a sunrise, the whole window.
- `dark_returns` funzione: The first night from `night` on with astronomical dark: the Sun's lowest point is near solar midnight, sampled around it. None if it never comes within a year.
- `night_bands` funzione: The bands of a whole night, back in the zone they were asked in.
- `sky_at` funzione: The band of each instant, without paying for a sampled night.
- `sky_bands` funzione: Read from altitudes, not crossings, so polar cases come out by themselves. The first band starts and the last ends at the window's edges: an unfinished dark still counts.
- `sky_spans` funzione: The stretches with a sky at least as dark as `darkest_from`, touching bands joined: the dark, or the dark with the twilights a filter allows (planner.md, "Crepuscolo ammesso").
- `sun_events` funzione: Read off the band edges, so the Sun is sampled once (contract: one body, one sampling).

## backend/astrolog/ephemeris/target.py

- `Highest` classe: The highest point a target reaches in the allowed sky: the instant and the altitude.
- `Night` classe: A night's window (`clock.night_window`) at a site.
- `Target` classe: ICRS J2000, as catalogues give them.
- `TargetNight` classe: One target over a night: transit, highest point, visible spans and their total seconds.
- `_above` funzione: Stretches with a positive margin, edges interpolated between samples.
- `_floor` funzione: Lowest usable altitude at an azimuth: the minimum, or the site horizon there if higher.
- `_intersect` funzione: Overlaps of two lists of time spans, sorted.
- `_local` funzione: A span moved into the zone of `start`.
- `target_night` funzione: `sky` are the stretches the shooter accepts (`sun.sky_spans`). Visible means inside them and above the higher of the minimum and the horizon in that direction (planner.md).

## backend/astrolog/events.py

- `receipt` funzione: The board stops at the first event with `done`.

## backend/astrolog/fits/header_keys.py

- `HeaderLike` classe: The cards of an ASTAP `.wcs`: only `.get`.
- `HeaderLike.get` metodo: The value of a header key, or the default when the key is absent.
- `as_float` funzione: A header value as a finite float; missing, not a number, NaN or infinite: None.
- `first` funzione: The first present, non-blank value among `keys`, raw.

## backend/astrolog/fits/header_wcs.py

- `ROTATION_KEYS` costante: header keys of the old-style rotation angle, first wins
- `_CD_KEYS` costante: Header keys of the CD rotation-scale matrix.
- `solved` funzione: `PLTSOLVD` true, `WCSAXES`, or the CD matrix. A bare `CRVAL1` is the mount's pointing, not a solution.
- `wcs_rotation_deg` funzione: CROTA2 convention in [0, 360). A matrix without `CD1_2` reads 0 (WCS Paper I); with `CD1_2` and `CD2_2` both zero it is degenerate and the angle stays unknown.
- `wcs_scale` funzione: Arcseconds per pixel, binning included: from the CD matrix (a missing cell reads 0, WCS Paper I), falling back to `CDELT1`.

## backend/astrolog/frame_previews.py

- `COLOURS` costante: preview outcome: a matrix not R G B (CYGM), no superpixel for it
- `FREE_BYTES` costante: under 1 GiB free on the volume nothing is written: the DB comes first
- `VERSION` costante: Raised when the pictures change (curve, side, format): every frame gets them again, its measure untouched.
- `View` classe: Which preview of a frame to draw: its own stretch, the group's shared one, or the tiles.
- `_KEPT` costante: A frame Elimina took keeps its rows, its files only 'gone': its pictures go with them.
- `folder_here` funzione: The connection's own folder; an in-memory database has none.
- `folder_of` funzione: One folder per database: two databases side by side never share it.
- `is_fingerprint` funzione: Only a sha256 in hex names a file: no '../' reaches the folder's path.
- `path_of` funzione: File of one preview view of a frame; ValueError for a value that is no fingerprint.
- `read` funzione: Bytes of one preview view of a frame; None when not written.
- `room` funzione: Enough free space on the folder's volume to write a preview.
- `sweep` funzione: Files no row keeps (a frame deleted, an older VERSION, a .tmp left) gone; only after a deletion or a new version, never each round. Returns how many.
- `write` funzione: Written whole or not at all; False when the volume is short or the file is held (a reader on Windows): the next round writes it.

## backend/astrolog/frame_type.py

- `FrameType` classe: What a frame is: light, dark, flat, bias, test snapshot, or unknown and asked later.

## backend/astrolog/group_key.py

- `GroupKey` classe: Object, setup, filter, exposure, gain, offset, binning (DSPX's group, ADR 0050).
- `GroupKey.of` metodo: The key of a frame row read with `units.EXPOSURE_MS` and the frame's own columns.

## backend/astrolog/levels.py

- `IDEAL_HIGH_PX` costante: Upper edge of the ideal star FWHM, pixels; past it oversampled.
- `IDEAL_LOW_PX` costante: Lower edge of the ideal star FWHM, pixels: under it undersampled (three classes, #141).
- `MOON_BRIGHT_PCT` costante: Moon lit percent from which the time is bright, past grey.
- `MOON_GREY_PCT` costante: The Moon's lit percent: dark time under 0.25, grey to 0.65, then bright
- `MoonRule` classe: The broadband Moon rule, one for the app (ADR 0034): good under `good_pct`, marginal under `limit_pct`, then narrowband; counts above `floor_deg`. User's: `config.moon_rule`.
- `SHOWN_DIGITS` costante: Arcsec as the page shows them, so "limite 0,7" and an hour at 0,7 agree.
- `SamplingClass` classe: How a rig's image scale samples the seeing: under, ideal or over.
- `TILT_GOOD_PCT` costante: Tilt across the field, percent, up to which it is good.
- `TILT_PROBLEM_PCT` costante: Tilt across the field, percent, from which it is a problem.
- `Verdict` classe: Go, marginal or no-go: one word for a measure, a weather hour and a frame alike.
- `broadband_dark_s` funzione: The dark good for broadband: all of it under the rule's limit (grey time is still broadband, ING TN 127), past it only the dark with the Moon under the floor.
- `moon_level` funzione: The Meteo's Moon scale, the hour's and the Moon calendar's night alike: broadband good, marginal, narrowband only. Both bounds belong to the step above.
- `sampling_class` funzione: ADR 0022: a frame's FWHM in px, or a night's median of it.
- `sampling_of` funzione: Ideal inside the band the rig's scale is best for, edges included (ADR 0021); all as shown, to a tenth: Meteo and the Planner judge alike.
- `tilt_level` funzione: ADR 0044: a frame's tilt, or a night's median of it.

## backend/astrolog/log.py

- `JsonLines` classe: Log formatter writing each record as one JSON line, extra fields included.
- `JsonLines.format` metodo: The record as JSON: UTC time, level, logger, message, extra fields and traceback.
- `_STANDARD` costante: Attributes every log record has: the rest came with `extra` and go in the JSON line.
- `setup_logging` funzione: Sends the root log to a rotated JSON-lines file in `log_dir`, replacing the app's old one.

## backend/astrolog/measure_list.py

- `Entry` classe: One measure of the list: column, table, unit, group and why it may be NULL.
- `Group` classe: The brief's groups (handoff/design-v59.md, 1.1), the tiles' among them.
- `MEASURES` costante: Every measure a frame has: column, table, unit, group and why it may be NULL.
- `NOT_MEASURES` costante: Columns that are no measure: keys, outcomes, words, times; the route sends the words apart.
- `SIDES` costante: The eight sky sides in order, clockwise from North, 45 degrees each.
- `STARTS` costante: Brightness ladder (pipeline/transparency.py): windows of 50 ranks by decreasing flux, from these.
- `Silent` classe: Why a measure has no value: its stage's outcome, or the measure's own reason.
- `Table` classe: The pipeline table a measure is stored in: measures, sky or SQM.
- `Unit` classe: The unit a measure is stored and shown in, from pixels to magnitudes per square arcsec.
- `_BG` costante: Short name of Group.BACKGROUND in the MEASURES list.
- `_FIELD` costante: Short name of Group.FIELD in the MEASURES list.
- `_K` costante: Short name of Table.SKY (pipeline_sky) in the MEASURES list.
- `_M` costante: Short name of Table.MEASURES (pipeline_measures) in the MEASURES list.
- `_NONE` costante: written on every row its stage wrote whole
- `_Q` costante: Short name of Table.SQM (pipeline_sqm) in the MEASURES list.
- `_SHAPE` costante: Short name of Group.STARS_SHAPE in the MEASURES list.
- `_SIG` costante: Short name of Group.SIGNAL in the MEASURES list.

## backend/astrolog/measure_read.py

- `Value` classe: A measure read for one frame: its entry and the value, or why it is silent.
- `_ADMITTED` costante: One row: the frame's card and filter, whether sky brightness is for it. SQM_SHOTS a constant.
- `_BY_KEY` costante: measure entry by its column
- `_FROM_PX` costante: Sky columns turned from a pixel one (sky_measure.py): NULL there, the pixel one's reason.
- `_ROW_SILENT` costante: outcome -> NULL reason
- `_SQM_SILENT` costante: SQM row outcome -> why the whole row has no value.
- `_STAGE_SILENT` costante: A measure row with no pixels read; too_few_stars keeps what it has, the rest silent with it.
- `_measure_silent` funzione: Why the pixel measures row has no values at all; None when pixels were read.
- `_rows` funzione: The frame's row in each measure table; None where its stage wrote none.
- `_sqm_silent` funzione: The whole row's reason; None when it is measured.
- `_value` funzione: One measure's value, or why it has none: the whole row's reason first, then its own.
- `_why` funzione: Why a written row holds NULL for this measure: stage outcome, pixel source, no solution, below the horizon, missing bias, else the measure's own reason.
- `sqm_silent` funzione: Why the frame has no sky brightness, as its measures say it; None with a value.

## backend/astrolog/net.py

- `Failure` classe: How a network call failed: refused, rate limited, or the service unreachable.
- `TIMEOUT_S` costante: rounds nobody watches
- `USER_AGENT` costante: The services' policy demands that the caller name itself, and blocks it otherwise.
- `WATCHED_TIMEOUT_S` costante: A call someone watches: Nielsen, *Response Times: The 3 Important Limits*, 1993.
- `_LIMIT` costante: Too many requests or credits run out: the key holds, a later try may pass.
- `_REFUSALS` costante: What a service answers when the request is not valid, the key first. The rest (a 500, a 503) is the service down, and says nothing about the key.
- `_SAID` costante: Log line of each failure kind.
- `ask` funzione: A service's answer; None when it fails, the reason only in the log.
- `ask_why` funzione: Of a refusal only the code is logged: the text is the service's, and may repeat the request with the key inside.
- `download` funzione: To a file, in chunks: the MPC's 95 MB of orbits never pass through memory. The timeout is per socket read, not for the whole file.
- `fetch` funzione: GET with the app's User-Agent: the body as JSON, or as text when it is not JSON.
- `service_of` funzione: The query may carry the user's personal key, and the log is the file attached to a report.

## backend/astrolog/optics_limits.py

- `DIFFRACTION_FWHM_PER_LAMBDA_D` costante: Airy FWHM in lambda/D.
- `PIXEL_FWHM_PER_PIXEL` costante: A square pixel blurs as variance p^2/12; as FWHM 2 sqrt(2 ln 2) / sqrt(12) = 0.68 p.
- `V_BAND_NM` costante: Johnson V, where seeing and stars meet.
- `seeing_floor_arcsec` funzione: F: diffraction and pixel in quadrature (ADR 0039).

## backend/astrolog/orbits/fetch.py

- `ALWAYS_KEPT` costante: in_field leaves Pluto to the minor bodies
- `ASTEROIDS_URL` costante: Download of the MPC's asteroid elements, gzipped.
- `BRIGHT_AT_OPPOSITION` costante: The BAA charts "minor planets that reach magnitude 12.0 or brighter at opposition", from H, G.
- `COMETS_URL` costante: Download of the MPC's comet elements, one comet per line.
- `DEFAULT_G` costante: Asteroid phase slope G used when the MPC gives none.
- `EVERY_DAYS` costante: once turned on, again every month
- `NEAR_EARTH_Q_AU` costante: Near-Earth objects stay out: their brightness is in the encounter, not measured here.
- `Outcome` classe: How a round of orbit downloads ended when no network failure stopped it: ok or a bad answer.
- `RETRY_DAYS` costante: a failed round is not repeated every hour
- `SETTING` costante: preference key that turns the orbit downloads on
- `_COUNT` costante: stored bodies per kind
- `_LAST` costante: last round's times
- `_RECORD` costante: Writes the outcome of the last round, the counts and when the next is due.
- `_UPSERT` costante: Writes one orbit, touching the row only when its element line changed.
- `_record` funzione: Writes the round's outcome and counts; next round in a month, or a day after a failure.
- `_write` funzione: Upserts the orbits read in one transaction; rows new or changed.
- `asteroids` funzione: The header and the blank separators are skipped; the rest is read, then filtered. `ValueError` when no line reads: a changed format, as for the comets.
- `comets` funzione: `ValueError` on a line that does not read, or on none at all: a changed format, or an empty answer, is not written.
- `due` funzione: Never fetched, or its written `next_at` has come.
- `enabled` funzione: Whether the user turned the orbit downloads on.
- `refresh` funzione: Rows new or changed, or `None` when the round failed and nothing was written.
- `step` funzione: One round if the user turned the orbits on and one is due (or asked now).
- `worth_keeping` funzione: An asteroid that reaches the BAA's limit at its best opposition: Sun at q, Earth one au nearer, phase zero. Pluto always.

## backend/astrolog/pipeline/airmass.py

- `SEEING_POWER` costante: Seeing at the zenith = measured / airmass^0.6 (Kolmogorov).
- `airmass_of` funzione: Pickering 2002 on the apparent altitude ; finite at the horizon, None under it.
- `apparent_altitude` funzione: Raised by the refraction, Saemundsson at 1010 hPa and 10 C ; under -1 degree no lift: the formula bends, all is set.
- `at_zenith` funzione: FWHM or HFD as at the zenith: value / X^0.6.

## backend/astrolog/pipeline/altitude.py

- `Observed` classe: Where a frame pointed at its time: altitude, azimuth and hour angle.
- `_DEG_PER_HOUR` costante: Degrees of hour angle in one hour.
- `observed` funzione: Per point (RA, Dec J2000), instant, site (lat, lon East +); one ephemeris call per site. Naive instant and lists of different length refused.

## backend/astrolog/pipeline/background.py

- `BANDING_REACH` costante: Row medians detrended by the median of the same parity's within this many rows.
- `Banding` classe: Row and column banding of a frame, in noise units.
- `EDGE_SHARE` costante: ]
- `MAX_TILES` costante: Most tiles per side of the background grid.
- `MEDIAN_SE` costante: Standard deviation of the median of n normal values, sqrt(pi / 2) sigma / sqrt(n).
- `MIN_TILE_PX` costante: Smallest side of a background tile, px.
- `SURFACE_SAMPLES` costante: the surface's extremes read on 257 x 257 points of [-1, 1]
- `_edges` funzione: Tile edges along one image side, in pixels: up to MAX_TILES tiles of MIN_TILE_PX or more.
- `_excess` funzione: Each row's valid median less the median of its parity's within BANDING_REACH rows; their MAD as sigma less what the noise gives a median of n, n the mean valid pixels a row.
- `banding` funzione: Eq. 15 on the rows, then the columns. None: noise zero.
- `gradient` funzione: Eq. 13-14: quadratic surface by Tukey's biweight on tile medians, centres over [-1, 1]; peak-to-peak over the noise. None: noise zero, or under six tiles with valid pixels.
- `valid_pixels` funzione: Mask of the open range (min + e, max - e); all of them when none is inside it.

## backend/astrolog/pipeline/behind.py

- `AFTER_FALLEN` costante: Log: post-sky stages raised.
- `Behind` classe: The only thread that works: the user's jobs first (a reading, the stages after an answer), then the folders' round; kicked folders wait their turn, a stop kills ASTAP, a kick goes on.
- `Behind.__init__` metodo: Keeps the database, work folder and ASTAP; starts with no thread, no queued roots, no jobs.
- `Behind._after_the_sky` metodo: Runs the stages given to follow the sky, then rebuilds the night measures; a fall is logged.
- `Behind._followed` metodo: Rewrites what the app derives from the sites, in one transaction; a fall is logged.
- `Behind._loop` metodo: The thread's body: queued jobs first, then the kicked roots, then a sky asked again. Ends, clearing the thread, when nothing is left.
- `Behind._rebuild_sky` metodo: Measures the sites' sky again on its own connection, then what follows the sites.
- `Behind._run` metodo: One round over the kicked roots: measures them, then the stages after the sky. Roots a user's job interrupted go back to the queue.
- `Behind._same_job` metodo: Draws the "same for all" previews again and deletes the files of frames gone.
- `Behind._serve` metodo: A job ends its own run (`Board._run`): one fallen does not hold the next.
- `Behind._start` metodo: Under the lock.
- `Behind.close` metodo: The app closes: no job is taken any more, the round stops. A job taken still runs, and a board stopped first ends it at once with its `on_finish`.
- `Behind.join` metodo: Waits for the working thread to end, if one runs, up to the timeout.
- `Behind.kick` metodo: Queues root folders for a round and starts the thread; a stopped round makes way for them.
- `Behind.refresh_previews` metodo: A gesture moved a group's reference (Elimina, an answer): the "same for all" pictures written again as a job (ADR 0051). False once closed. A Stop before does not hold it.
- `Behind.refresh_sky` metodo: Sites, an answer on coordinates or a backup changed where frames go: the sites' sky is written again here, the door the app already has (ADR 0030). Not a scan: a stop holds.
- `Behind.scan_now` metodo: The user's scan in the caller's thread, the reading door's while a job of this thread waits on it: no round runs meanwhile.
- `Behind.scanning` metodo: A user's scan holds the root: a second one is refused. Solving does not count.
- `Behind.solving_since` metodo: The round's instant while one runs: its solutions carry it as `tried_at`.
- `Behind.stop` metodo: Does not wait: a request asks it, the app's close then joins.
- `Behind.submit` metodo: A user's job, on this thread before the queue: the round in course yields (its ASTAP killed, its roots back in the queue). False once closed: the job never runs.
- `JOB_FALLEN` costante: Log line: a queued job raised.
- `_BIASES_FALLEN` costante: Log: SQM biases not inherited.
- `_GUSTS_FALLEN` costante: Log: setup wind gusts not rebuilt.
- `_JUDGMENTS_FALLEN` costante: Log: group judgments not rebuilt.
- `_SAME_FALLEN` costante: Log text when the group-wide preview curves fail to refresh.
- `_SELECTION_FALLEN` costante: Log: frame selection not rewritten.
- `_SUGGESTIONS_FALLEN` costante: Log: frame suggestions not rebuilt.
- `_end_of_round` funzione: On the setups and cameras the stages after the sky just wrote; each apart, one fallen does not stop the others.
- `_same_for_all` funzione: After rewrite chose each group's reference (ADR 0051): the pictures on its curve.
- `_swept` funzione: After a gesture that deletes (Elimina): the files of the frames gone (ADR 0051).

## backend/astrolog/pipeline/board.py

- `Board` classe: `launch` puts a job on the thread that runs it: Behind's in the app (`Behind.submit`).
- `Board.__init__` metodo: Starts idle, with no stages, error, stop request or times.
- `Board._apply_progress` metodo: Writes a stage's progress event on its record: current, total and tally.
- `Board._finish` metodo: Ends the job in the given state, stamping the end time and keeping the error if any.
- `Board._finish_from_stages` metodo: Ends the job as completed, or completed with errors when any stage had errors.
- `Board._finish_stage` metodo: Closes a stage's record from its last event: error if aborted, else completed, with errors flagged.
- `Board._record` metodo: The record of the stage with this name, or None; the caller holds the lock.
- `Board._run` metodo: Runs the stages in order until a stop, then sets the final state; a fall ends in error. Every stage's finish runs anyway.
- `Board._run_stage` metodo: False when stopped. The generator is closed, then released, and only then is the terminal state published.
- `Board._set_stage_state` metodo: Sets one stage's state under the lock.
- `Board._snapshot_locked` metodo: The board's state as a snapshot; the caller holds the lock.
- `Board._stop_requested` metodo: Whether a stop was asked for the running job.
- `Board._update` metodo: Under the lock, held by the caller.
- `Board.is_running` metodo: Taken and not ended: also while it waits for its thread.
- `Board.join` metodo: Waits for the job taken, not for the thread that runs it.
- `Board.reset` metodo: Clears the board back to idle and returns the clean snapshot; raises while a job runs.
- `Board.snapshot` metodo: The board's state now: job state, running stage, times, stage records and error.
- `Board.stage_record` metodo: The record of this stage in the current job (NOT_RUN if not started yet); None when the board has no stage of that name.
- `Board.start` metodo: Raises `WorkerBusyError` while a job is taken, or when its thread is closed.
- `Board.stop` metodo: Picked up at the next boundary between items.
- `Board.stop_requested` metodo: For a stage's `on_finish`: a run the user stopped starts nothing after it.
- `ON_FINISH_FALLEN` costante: Log: a stage's on_finish raised.
- `RUN_FALLEN` costante: Log: a run stopped on an error.
- `STRUCTURAL_KEYS` costante: The position keys of an event; everything else is the tally, carried without knowing its names.
- `Snapshot` classe: The board at one instant, for the scan page: job state, running stage, times, records, error.
- `Stage` classe: `factory` gives a fresh generator per run, yielding progress and ending with `{done: True}`; `on_finish` runs exactly once, even if the stage never starts: a lock must not be orphaned.
- `Stage.__init__` metodo: Keeps the stage's name, generator factory and finish callback; not finished yet.
- `Stage.finish` metodo: Idempotent.
- `StageRecord` classe: Replaced whole under the lock, never changed in place: a reader outside it holds a copy.
- `State` classe: The state of a board job or one of its stages, from idle to completed, stopped or error.
- `TERMINAL_STATES` costante: Stage states after which a stage runs no more in this pipeline run.
- `WorkerBusyError` classe: A job is already running: the caller is told, rather than queued invisibly.
- `_BUSY` costante: Refusal: another job is running.
- `_CLOSING` costante: Refusal: the job thread is closed, app shutting down.
- `_RESET_BUSY` costante: Error: board reset while a job runs.
- `_own_thread` funzione: A board alone (tools, its own tests): the job on a thread of its own.
- `tally_of` funzione: The counters of a progress event: every key but the position ones.

## backend/astrolog/pipeline/capacity.py

- `ASTAP_RAM_BYTES` costante: Bytes per ASTAP
- `CORE_SHARE` costante: one worker per CORE_SHARE physical cores
- `RAM_SHARE` costante: workers get at most 1/RAM_SHARE of the RAM
- `THREADS_PER_CORE` costante: unknown physical cores: SMT's two threads, the safe guess
- `_CGROUP` costante: Linux cgroup root, where a container's limits are read
- `_MemoryStatus` classe: The MEMORYSTATUSEX record Windows fills, read for the physical memory total.
- `_linux_cores` funzione: Distinct cores among the CPUs this process may use (a container's cpuset).
- `_read` funzione: A cgroup file's text, stripped; None when it cannot be read.
- `_sysctl` funzione: A macOS sysctl integer by name; None off macOS, on failure or when zero.
- `_windows_cores` funzione: One record per physical core (RelationProcessorCore = 0), each with its own size.
- `_windows_ram` funzione: Total physical RAM in bytes on Windows; None elsewhere or when the call fails.
- `capacity` funzione: How many ASTAP or frame measures run at once on this machine, from its cores and RAM.
- `cgroup_cpus` funzione: The container's `--cpus`, rounded up: v2 `quota period`, else v1's two files.
- `cgroup_memory` funzione: The container's `--memory`: cgroup v2, else v1 (older NAS kernels). None: no limit.
- `physical_cores` funzione: None when the system does not say.
- `total_ram` funzione: Bytes; on Linux the container's limit when lower (Docker on a NAS).
- `workers` funzione: At least one, `each` bytes apiece. Unknown cores: the logical ones halved; unknown RAM: cores alone.

## backend/astrolog/pipeline/card.py

- `Card` classe: Fields named and ordered as pipeline_cards columns. None: not known.
- `Conditions` classe: N.I.N.A. weather source at capture; units CFitsioFITS.cs. Named as pipeline_conditions.
- `PierSide` classe: PIERSIDE as ASCOM names it (Image Analysis par. 2.1.1: East 0, West 1).
- `_CALIBRATION_WORDS` costante: Calibration words an OBJECT may say, without separators; offset, zero: no source (#141).
- `_DATE_OBS` costante: DATE-OBS as both programs write it: start of exposure, UTC, no zone (FITS 4.0 sec. 9.1.1). fromisoformat alone takes date only (midnight), week dates, compact forms.
- `_PLACEHOLDERS` costante: N.I.N.A. default names, fixed not translated: SimpleSequenceVM.cs, FlatWizardVM.cs. No object.
- `_SEPARATORS` costante: Separators a spelling may put inside the word: space, dash, underscore.
- `_SNAPSHOT_NAME` costante: N.I.N.A. default target of a snapshot (AnchorableSnapshotVM.cs)
- `_WRITTEN` costante: What N.I.N.A. and ASIAIR write, casefolded. DARKFLAT: N.I.N.A. < 3.0, "really just DARKs".
- `_calibration_object` funzione: OBJECT a whole calibration word in any spelling: `Dark Frame`, `dark_frame`, `darks`, `Flat Field` (SBFITSEXT 1.0; ). Whole, never a piece: `Dark Nebula` is an object.
- `_strict_time` funzione: Both programs' form, no zone; else None.
- `_wind_direction` funzione: WINDDIR in degrees within [0, 360), 360 folded to 0; None outside 0-360 or not a number.
- `_word` funzione: A header text value trimmed and casefolded for matching; None when not text.
- `bayer` funzione: Raw frame is Bayer mosaic. N.I.N.A. omits BAYERPAT only for mono or pattern None (CFitsioFITS.cs); ASIAIR without it: no case, not known.
- `camera` funzione: INSTRUME as written. CAMERAID no: USB path, changes with port.
- `clock_offset_min` funzione: DATE-LOC minus DATE-OBS: PC clock zone (CFitsioFITS.cs ToLocalTime), not site's. Zones (IANA tz database) are whole quarters, -12 h to +14 h: else not same instant.
- `exposure_s` funzione: EXPTIME only: EXPOSURE always equal.
- `focal_mm` funzione: Hint on both: N.I.N.A. from profile; ASIAIR whole mm, on darks too, so not frame's own solve (700 real files: up to 1 mm apart in one folder, 4 in one night).
- `focuser_position` funzione: [step]; N.I.N.A. writes FOCPOS and FOCUSPOS equal, ASIAIR FOCUSPOS only.
- `focuser_temp_c` funzione: Focuser temperature in degrees C, from FOCTEMP or else FOCUSTEM.
- `frame_type` funzione: N.I.N.A. writes SNAPSHOT as LIGHT (CFitsioFITS.cs): known by its default name only. The file name speaks only where IMAGETYP says no known word (ADR 0026).
- `iso` funzione: ASIAIR with DSLR writes ISO as string: '800'.
- `mount` funzione: ASIAIR writes mount in TELESCOP; N.I.N.A. never names it.
- `object_name` funzione: OBJECT as written, every frame type. Mosaic panel kept whole: grouped by sky later.
- `optics` funzione: TELESCOP as written (SBIG). ASIAIR writes mount there: not known.
- `pier_side` funzione: Same rule for both programs: N.I.N.A. writes East or West, ASIAIR nothing; other word: not known.
- `pixel_um` funzione: XPIXSZ as written, binning included: physical pixel is XPIXSZ / XBINNING.
- `read_card` funzione: A frame's FITS header, as the writing program fills it, turned into its Card.
- `read_conditions` funzione: None when header writes none: most files.
- `site` funzione: SITELAT/SITELONG degrees, East positive (archive). 0/0: N.I.N.A. factory profile (AstrometrySettings.cs), only sea there. Longitude 180 is -180.
- `start_utc` funzione: No fallback (MJD-OBS, DATE-AVG, file time): no file lacks DATE-OBS. Past 6 decimals cut.

## backend/astrolog/pipeline/changes.py

- `Changes` classe: Paths relative to root, with `/`, each list sorted.
- `Changes.to_read` metodo: The files to read, sorted: new, changed, and those whose last read failed.
- `LEFT_OUT_KEPT` costante: paths per list in each receipt
- `PASSING` costante: Skip reasons that pass (file locked, copy running): read again every scan.
- `_OPEN` costante: Opens a scan receipt for a root, every count at zero and not finished.
- `_OWN_GESTURE` costante: A receipt opens its gesture.
- `_emptied` funzione: Opens with no entry at all, though files were there: unmounted NAS (Docker mount point stays, empty). Counts as silent root, never as every file gone.
- `_held` funzione: Date past SQLite INTEGER (NTFS 1601, year 2300): pinned to edge; file still read.
- `_judge` funzione: Sorts each file on disk into new, changed, to reread or unchanged against the present rows, by size and mtime in ms; marks the known ones seen by this scan.
- `_left_out` funzione: First LEFT_OUT_KEPT paths per list, and how many more: receipt stays small.
- `_mark_gone` funzione: Present before, not seen now. Only in cloud, not looked at, under folder not answering or hidden since: stays as was. Bin holds files under new path: those gone.
- `_ms` funzione: Date compared to the millisecond (spina.md:40): a remounted NAS truncates the rest. Toward zero like SQLite integer division in scan.MOVED, before 1970 too.
- `_on_disk` funzione: rel path -> (size, mtime_ns), plus files not looked at (passing NAS error, rights, gone since walk, name not text: DB stores UTF-8): not judged, and said.
- `_readable` funzione: JSON readable opening the database, accents as written; a name not UTF-8 (surrogates, which SQLite refuses) stays a `\udcxx` escape, read back the same.
- `_replace` funzione: Placeholder's gesture taken, placeholder gone: the scan's row is born now, so its id stays after any round of Behind on the same root since the gesture.
- `_under` funzione: Whether a root-relative path is one of the folders or inside one.
- `_write_counts` funzione: Writes the scan's file counts and left-out path lists on its receipt.
- `finish_scan` funzione: After last read, caller's transaction: gone marked only now, so a stopped scan leaves gone and new for next one to pair (moved).
- `open_receipt` funzione: The user's gesture, before the folder's turn: a placeholder, not read. `gesture` None: first of its gesture, the gesture is its id.
- `record_changes` funzione: Compares folder with last reads; writes verdicts and receipt (`receipt`: the gesture's placeholder, replaced). Walk outside transaction: slow disk never holds lock.

## backend/astrolog/pipeline/cores.py

- `CORES` costante: numpy and ndimage free the GIL on whole frames: 2.1-3.6x on 4 threads (sonde 26.57, gil57).
- `MEDIAN_SAMPLE` costante: values sorted to bracket the middle
- `MEDIAN_SAMPLE_SIGMAS` costante: the bracket misses once in ~1e9 frames, then np.median
- `MIN_PARALLEL_VALUES` costante: fewer: one partition is quicker than the threads
- `MIN_STRIP_ROWS` costante: thinner strips spend more on margins and threads than they save
- `SHM_DIR` costante: Linux shared-memory mount: its free space caps the arrays shared with worker processes.
- `STARS_A_CORE` costante: per-star windows: fewer a thread cost more in threads than they save
- `Shared` classe: An array in shared memory, for processes to read without a copy; closed on exit. OSError when it does not fit: a full tmpfs kills the writer with SIGBUS, no exception.
- `Shared.__enter__` metodo: Returns this Shared itself, so the with block can pass its `ref` to the workers.
- `Shared.__exit__` metodo: Closes and frees the shared memory block.
- `Shared.__init__` metodo: Copies the image into new shared memory; keeps its name, shape and dtype as `ref`. OSError when the room left is too small.
- `_END` costante: sentinel: the items to work ahead are over
- `_bracketed` funzione: Count of values under lo, the values within [lo, hi], count over hi.
- `_die_with_parent` funzione: In a worker: a watcher thread ends it when the app dies, even killed (no atexit then).
- `_exit_after` funzione: Waits for the parent process to end, then ends this worker at once.
- `_middle_sorted` funzione: One partition, as np.median: a NaN sorts last and makes both NaN.
- `_select` funzione: Quickselect (Hoare 1961): a[k] the k-th smallest, none above it before, none under after.
- `_shared_room` funzione: Bytes free in /dev/shm (Linux; Docker's is 64 MB); None elsewhere, the pagefile backs it.
- `ahead` funzione: (item, fn(item)) in the items' order, `width` worked at once on threads; a stop starts none more, those begun still come.
- `attached` funzione: `fn` on the shared array `ref` names, in a worker; detached after.
- `by_strips` funzione: `fn` on row strips, each with `margin` rows more a side, cut back and joined. Exact for a filter reaching under `margin` rows that keeps the shape.
- `compiled` funzione: `fn` compiled to machine code, serial and off the GIL: our threads spread it (in_parts, by_strips), no numba threading layer (Mac has no OpenMP). Cached on disk after the first.
- `each` funzione: `fn` on every item, CORES threads at most, results in order.
- `forget` funzione: Drop `broken`, a worker of it dead: the next processes() starts a new one. A newer pool, started meanwhile by another plane, stays.
- `in_parts` funzione: `fn(start, stop)` on CORES slices of range(size), `least` long at least, side by side, results in order.
- `in_process` funzione: `fn(image)` in one of the processes, off this one's GIL; here when they cannot.
- `inlined` funzione: A helper of compiled code, copied into each caller: a call per pixel costs its body.
- `maximum` funzione: np.maximum of two values.
- `median` funzione: float(np.median(values)), the same value: a sample brackets the middle, the cores count under it and gather between, a small partition ends it; NaN or a miss, np.median's own.
- `median_in_place` funzione: np.median of a float32 array, reordered in place: the middle pair added and halved in float32, as np.mean of two; empty or a NaN, NaN.
- `middle` funzione: The two values at the middle ranks (n - 1) // 2 and n // 2, the same for odd n; NaN, np.median's.
- `minimum` funzione: np.minimum of two values: a NaN either side wins.
- `processes` funzione: The processes per-star work goes to, one per physical core, started once (spawn: the same on Windows, Mac and Linux).
- `shared_work` funzione: `work(pool, ref)`, `ref` naming `image` in shared memory for the processes; None, logged as `what`, when the memory does not fit or a worker died (then a fresh pool next frame).
- `side_by_side` funzione: Each call on its own thread, results in order; an exception raises here.
- `started` funzione: `call` begun now on its own thread; the function returned waits for its result, and raises its exception.

## backend/astrolog/pipeline/debayer.py

- `BORDER` costante: the 5x5 window: two rows and columns copied from the nearest computed
- `COLOURS` costante: Channel (0 R, 1 G, 2 B) at [row % 2][col % 2].
- `K1` costante: threshold k1 min + k2 (max - min); equal gradients all pass, flat sky too
- `K2` costante: threshold k1 min + k2 (max - min); equal gradients all pass, flat sky too
- `STRIP` costante: output rows per pass: memory a few MB, whatever the sensor
- `_GREEN` costante: green centre: the diagonals weigh all four terms 1
- `_GREEN_SUMS` costante: Region of each direction, averaged per channel: Chen's table, a green centre's from US 6421084; the directions they omit by symmetry.
- `_OTHER` costante: red or blue centre
- `_OTHER_SUMS` costante: red or blue centre
- `_STRAIGHT` costante: N E S W NE SE NW SW: (a, b, weight) on the 5x5 window, row-major, centre 12. Formulas as printed by Chen, Stanford Psych 221 (1999), 1-based there; SE "|B25 - R13|" is R25.
- `_filled` funzione: VNG on the inner rows a strip per core into `planes`: three R G B, or one the intensity; the two border rows and columns copied from the nearest computed.
- `_gradients` funzione: The eight directions' gradients into `gradient`; the threshold k1 min + k2 (max - min).
- `_odd` funzione: Whether a header value is an odd number (a Bayer offset that shifts the pattern).
- `_pixel` funzione: One pixel's R G B from its 5x5 window (Chang 1999): gradients, the threshold, the mean step of each colour over the directions under it, added to the centre.
- `_rows_copied` funzione: The BORDER top and bottom rows of each plane copied from the nearest computed row.
- `_strips` funzione: Inner rows in even-sized strips from row 2: a strip's row parity is the frame's.
- `_tables` funzione: Per centre parity (row % 2 * 2 + col % 2), padded: its colour; each direction's pairs, float32 weights and their number; its region's pixels by colour, in order, and how many.
- `_vng` funzione: Rows `span` (inner), every inner column: R G B into three planes, or the intensity into one. float32 sums as numpy's on float32, the step over the count in float64 as theirs.
- `debayered` funzione: The intensity plane of the VNG image, pixel by pixel: never three full planes.
- `intensity` funzione: HSI intensity (min + max) / 2, the plane SubframeSelector measures a colour frame on (sonde 26.48, pi_plane: its counts on RGB are those on this plane).
- `pattern_of` funzione: BAYERPAT with an odd XBAYROFF swapping columns, an odd YBAYROFF rows; ROWORDER not read. None: no RGB Bayer matrix.
- `vng` funzione: (3, rows, cols) float32 R G B; `top`: the full scale the interpolated channels clip at.

## backend/astrolog/pipeline/detect.py

- `APERTURE_PX` costante: Its threshold on the synthetic frames holds within 1.18x over FWHM 1.5-6; 1 px 1.48x, 3 px 1.64x.
- `APERTURE_SNR` costante: Star: best 2x2 sum on the raw residual over the noise of 4 pixels, its half-found amplitude on synthetic stars of known profile, Gaussian sigma 1-4 and Moffat (misure.md)
- `BRIGHT_LEVEL` costante: Share of the ceiling over which pixels take no part in the local-maximum test.
- `CLIPPED_PIXELS` costante: Saturated: one sensor pixel at the ceiling.
- `Detections` classe: The stars a detection found: centres, saturation flags, fluxes and boxes, one per star.
- `FLUX_GROW` costante: Moments of the flux ellipse on the star grown by this: Gaussian sigma 1.2-3.5, bright and faint.
- `GROW_MARGIN` costante: A grown pixel's nearest star lies within FLUX_GROW, and so does that of each neighbour the transform passes it through: strips this much wider grow as the whole frame.
- `MAX_DISTORTION` costante: A star covers over (1 - maxDistortion) of a disc's pi / 4 of its square: his cut at b/a 0.3-0.4 (misure.md, 14 synthetic frames) agrees; 0.6 of the square would drop b/a under 0.76.
- `MIN_COVERAGE` costante: Least share of its bounding square a star's pixels must cover.
- `MIN_PIXELS` costante: No star of his on fewer pixels, 205 frames, minStructureSize off.
- `MIN_RING` costante: fewer free sky pixels: the frame's noise, the sky at zero
- `PEAK_RADIUS` costante: One 5x5 local maximum per structure, else a multiple source (allowClusteredSources off); pixels over BRIGHT_LEVEL of the ceiling take no part.
- `PREFILTER_SNR` costante: Speed: candidates under it never reach the local test.
- `RING_GROW` costante: (2x2 - 2 b) / n, b and n median and MAD of the box grown by RING_MARGIN less every structure grown by RING_GROW (PJSR sensitivity), probed around his structures.
- `RING_MARGIN` costante: Sky ring box past the star's box, px.
- `STRUCTURE_BLUR` costante: Gaussian sigma of the structure blur, px.
- `STRUCTURE_CUT` costante: Share of its peak where the structure blur kernel is cut.
- `STRUCTURE_LAYERS` costante: Scales up to 2^5 = 32 px: a nebula core or a coma wider than that is no structure of a star.
- `STRUCTURE_REACH` costante: Structure: median copy less its Gaussian blur, kernel 2^L + 1 px cut at 1% of its peak (sigma 5.27 px at 5 layers); his map's saturated areas, layers 3 to 6 (misure.md).
- `STRUCTURE_SIGMA` costante: Pixels over this many structure-noise sigmas, closed 3x3: his map, sparse fields.
- `Structures` classe: The structure map's labels and what each holds, before the MRS noise: detect's first half.
- `_EIGHT` costante: 3x3 structuring element: pixels touching by a side or a corner belong together.
- `_clear` funzione: Whether no labelled pixel lies in the square of half-side `grow` around (r, c), cut at the image edges.
- `_coverage` funzione: Each structure's pixels over its circumscribed square, the bounding box's longer side.
- `_over_local_sky` funzione: (2x2 - 2 b) / n >= APERTURE_SNR for each candidate, b and n from its ring (RING_GROW).
- `_peaks` funzione: Structure pixels (`pixels`, rows and columns) at the top of their 5x5 on the whole residual, sky pixels too (plan 26.48.3, probe on his singles); a plateau counts one.
- `_rings` funzione: Per window (r0, r1, c0, c1), its pixels with no label within `grow` (labels' maximum filter zero, edges mirrored): their median, median absolute deviation from it, and count.
- `_tops` funzione: Each pixel no lower than any within `reach` (a square), the frame's edge cutting it: the pixel equal to its maximum filter, outside -inf.
- `detect` funzione: `filtered` the residual's 3x3 median; `noise` MRS and the map's (structure_noise), one for both on white noise; `clip` sensor and ceiling, `level` plane and ceiling. One star each.
- `selected` funzione: detect's second half: the structures over PREFILTER_SNR and APERTURE_SNR of `noise`.
- `structure_map` funzione: Structure pixels: `filtered` less its blur over STRUCTURE_SIGMA `noise`, closed 3x3.
- `structures` funzione: `images` residual and its 3x3 median; the rest as detect's.

## backend/astrolog/pipeline/field.py

- `Elongation` classe: The dominant direction of star elongation and how aligned the stars are.
- `MESH_PX` costante: the reduced frame: one value a mesh
- `PLANE_EXPLAINS` costante: The bright side only when a plane holds more of the map's variance than it leaves.
- `PSFSW_C1` costante: PSF signal weight = c1 sum(F) mean(F) / (c2 sigma M*): c1, the numerator constant.
- `PSFSW_C2` costante: Denominator constant c2 of the PSF signal weight.
- `PSF_SNR_C3` costante: PSF SNR = c3 F^2 / (c4 sigma^2), F the fitted stars' summed signal (psf_fit.py), sigma the noise.
- `PSF_SNR_C4` costante: Denominator constant c4 of the PSF SNR formula.
- `Photometry` classe: ImageAnalysis PSFFlux, PSFTotalMeanFlux, PSFCount, in the plane's units.
- `TILT_MIN_STARS` costante: Fewest fitted stars for the FWHM tilt and curvature.
- `Tilt` classe: FWHM tilt and curvature across the field, from the fitted FWHM surface.
- `bright_side` funzione: Sky map at mesh centres, its least-squares plane's uphill when it explains the map (vignetting: no side). Our convention, no program has one (misure.md).
- `elongation` funzione: ImageAnalysis eq. 28-29: doubled angles weighted by the eccentricities; his counterclockwise from +x, ours towards +y with rows down, so 180 less ours. None: round stars or none.
- `fwhm_tilt` funzione: ImageAnalysis eq. 26-27: every fit's FWHM fitted by Tukey's biweight to a + b u + c v + d (u^2 + v^2), u v from the centre over the half diagonal R. None under TILT_MIN_STARS.
- `photometry` funzione: None without a fit: no flux to sum.
- `psf_signal_weight` funzione: ImageWeighting eq. 21-22: c1 sum f sum f-bar / (c2 sigma_n M*); the units cancel.
- `psf_snr` funzione: ImageWeighting eq. 7 and 23-24: the units cancel, ADU or SubframeSelector's [0, 1] alike.

## backend/astrolog/pipeline/file_name.py

- `_ASIAIR` costante: Real names: pixls.us t/36633, AstroBin forum 62638. Exposure in s or ms (flats).
- `kind` funzione: The type's word, casefolded, as IMAGETYP would say it. Prefix alone is not enough: `Dark_Nebula_LDN1234.fit` is an object.
- `target` funzione: Only a light names what it took; a calibration has no object.

## backend/astrolog/pipeline/filters.py

- `FORMS` costante: Written forms, normalized (filter_key). ASCII only: FITS header has no Greek alpha, beta. Duals: no common form, reached by answer only. Others asked (O3, S2, Hb, Lum: no source).
- `StandardFilter` classe: The standard filter a frame's filter name maps to: LRGB, narrowband, duoband, UV/IR or none.
- `_ANSWER` costante: An answer naming a filter gone (or not yet renamed to): the name is a question again.
- `_NAMED` costante: Your filters a name means: band known, not "no filter". Standard rows too, by the name shown.
- `_filter_named` funzione: Filter whose name has this key. Key from name every time: rename never stale.
- `filter_key` funzione: No case, no blanks at ends, inner blanks one: 'Ha 7nm' is 'ha 7nm'.
- `refresh` funzione: Every written name again, after a filter or an answer changed: few names, one per wheel slot, never per frame. An L answered later: its shots now count for the site's sky.
- `resolve` funzione: Writes what written name is: standard, then your filter's name, then answer; none: to ask. Name of your filter means that filter, whatever answer came first.
- `standard_of` funzione: The standard form a written name is, or None.

## backend/astrolog/pipeline/fingerprint.py

- `BLOCK` costante: FITS block size, bytes
- `CARD` costante: header card length, bytes
- `FINGERPRINT_BYTES` costante: image centre, away from borders
- `FrameIdentity` classe: A file's fingerprint and whether the file holds every byte its header announces.
- `Header` classe: A FITS header read for the fingerprint: its cards, where the data starts and how long it is.
- `_BYTES` costante: Bytes per pixel
- `_MAX_AXES` costante: most axes a header may declare
- `_MAX_BYTES` costante: past any file system; seek offsets stay in a signed 64-bit integer
- `_shape` funzione: Fallback identity text: width x height, BITPIX and DATE-OBS when written.
- `_shot` funzione: Start without fraction of second: short shots share it, pixels decide (archive: none).
- `_side` funzione: Side 0 unknown, as on card.
- `data_length` funzione: FITS 4.0 sec. 4.4.1.1: |BITPIX|/8 * GCOUNT * (PCOUNT + prod NAXISn), whole blocks; also tile-compressed table (heap in PCOUNT). No NAXIS: no data. Broken: None.
- `frame_identity` funzione: Same shot is same frame: .fits and fpack copy, ':00.4' and ':00.400'. Shot incomplete: size, BITPIX, start and FINGERPRINT_BYTES from data centre (as before); no data: header.

## backend/astrolog/pipeline/footprint.py

- `Footprint` classe: A solved frame's shape on the sky: scale, mirroring, skew, size in degrees and corners.
- `_corners` funzione: The sky positions of the image's four outer corners through the TAN projection; None without the image size.
- `_tan_inverse` funzione: Pixel to sky: intermediate coordinates from CD (Paper II x, y), then deprojection.
- `footprint` funzione: `bottom_up`: ROWORDER holds 'BOT'. Rows from top (N.I.N.A., ASIAIR: measured on mirrored copies) give det > 0 on a normal frame; from bottom, rule reversed.
- `position_angle` funzione: A direction on the file's pixels (from +x toward +y, rows as stored) as a position angle on the sky, [0, 360) from North toward East: the CD matrix maps it to (east, north), Paper II.

## backend/astrolog/pipeline/frame_card.py

- `_FIRST` costante: Present file with a card, first seen; .fz after any plain: fpack keeps the header, fewer readers open it.
- `_HELD` costante: The card held, `kept` NULL when its file no longer stands: gone, left the shot, lost its card.
- `_READ_FROM` costante: A moved file is the same file: what was read from it stays, under its new row.
- `_STALE` costante: Shots whose card no longer stands, any root: a file gone or moved out leaves its shot here.
- `follow_moves` funzione: Before settle_stale: a moved original keeps its card and what was read from it.
- `settle` funzione: Caller's transaction; returns shots whose card changed. Held card stays; new one: shot measured again (measure, sky, SQM used old card's facts: pipeline_sky, pipeline_sqm cascade).
- `settle_stale` funzione: Picks the card file again for every shot whose card no longer stands; shots changed.

## backend/astrolog/pipeline/frame_judgments.py

- `Judgment` classe: `pipeline_frame_judgments.judgment`.
- `_COLUMNS` costante: Columns of pipeline_frame_judgments written by rebuild.
- `_FOR_THE_OBJECT` costante: Judgments over the object's group across all nights: SNR under, HFD over the bounds.
- `_FRAMES` costante: measured originals of an object, not deleted (as the Selezione, #141); few stars: no HFD or SNR
- `_Group` classe: An object's group (ADR 0050) in one night; `night` None for the object's judgments over every night. Two setups in one night never mix.
- `_IN_THE_NIGHT` costante: Judgments within one night's group: focus worse by HFD, SNR under the low bound.
- `_Shot` classe: A row of `_FRAMES`, by name once (mutmut upper-cases keys written in functions).
- `_Shot.group` metodo: The frame's group: object, rig, filter, exposure, gain, offset and binning, in the night given; None groups it across all nights.
- `_Shot.of` metodo: Reads one frame row of the judgments query into a shot, field by field.
- `_TABLE` costante: Table the frame judgments are rewritten into.
- `_by` funzione: Shots grouped by the key's group, in their order.
- `_floor` funzione: FWHM and F on the frame's solved scale: the same ruler on both sides.
- `_judged` funzione: (frame id, judgment) for each shot a rule flags among its group's measured values.
- `rebuild` funzione: Every judgment again, in one transaction: a group is judged on all its frames.

## backend/astrolog/pipeline/frame_row.py

- `ARCHIVED` costante: frame types the archive holds: calibration frames stay in the pipeline (SQM bias, darks)
- `COLUMNS` costante: columns the card decides; a change sends the frame back through every stage
- `LEFT_OUT` costante: shots of a root the archive could hold and does not: kept out by a folder answer since changed
- `STAGES` costante: a frame is born with every stage of the old chain pending: spine/stages.STAGES (test: same)
- `_BAYER` costante: A colour filter array pattern as headers write it; anything else is not kept.
- `_CARD` costante: A shot's card file: card, header, program, file and root, by pipeline frame id.
- `_FOLDER_SAYS` costante: the user's answer on the folder holding the file (spine/typeless.answer_at, same key)
- `_JUDGED` costante: want the vocabulary: NULL until normalize judges them (spine/header_asks.fill)
- `_NIGHT` costante: frames columns of the local night, filled from night_columns
- `_kept_out` funzione: A file that does not say its type, in a folder the user called calibration: it does not enter (docs/domini/spina-scan.md); a frame already in the archive stays and waits.
- `_quoted` funzione: A column name in SQL double quotes.
- `_text` funzione: A header value as trimmed text; None when missing or blank.
- `_upsert` funzione: True when born. A card that changed what the frame says sends it back to every stage.
- `folder_key` funzione: spine/frame_folder.key_of_path: forward slashes, the folder holding the file.
- `left_out` funzione: Shots of the root without their row: a folder answer kept them out and may have changed since (the file is not read again, so the scan asks here).
- `night_columns` funzione: The night columns: zone of the site, else of home (place.timezone_of_frame); no instant, no night. `written`, the file's date, gives only the copy's night, a proof (#141).
- `software_text` funzione: The acquisition program's name as written: the key the scan recognised it by (`scanner.program_of`), else the first written one.
- `values_of` funzione: The old scan's raw columns, from the card and, where it kept the raw text, the header.
- `write` funzione: Caller's transaction. Frame without a standing card (every file gone): row kept, its hours too. Returns the frames born now.

## backend/astrolog/pipeline/frame_suggestions.py

- `GroupNote` classe: `pipeline_group_notes.rule`.
- `Rule` classe: `pipeline_frame_suggestions.rule`.
- `_CLEAR` costante: Empties the frame suggestions and the group notes before a rebuild.
- `_FRAMES` costante: originals of a setup with their measures, not deleted (as the Selezione, #141); a copy votes twice
- `_Group` classe: DSPX groups: same camera settings, filter and exposure (pre-processing.html 9.2.4), every night together: a whole bad night stands out against the good ones.
- `_NOTE` costante: Writes a note on a whole setup group: rule, rig, filter, exposure, gain, offset, binning.
- `_NO_SETTINGS` costante: a setup's note: no filter, exposure, gain, offset, binning
- `_SUGGEST` costante: One rule suggested on one frame.
- `_Shot` classe: A row of `_FRAMES`, by name once: mutmut upper-cases a key written in a function, and `sqlite3.Row` ignores case.
- `_Shot.group` metodo: The frame's group across nights: rig, filter, exposure, gain, offset and binning.
- `_Shot.of` metodo: Reads one frame row of the suggestions query into a shot, field by field.
- `_eccentricity` funzione: By setup over every night (ADR 0039: the shape of the stars is the setup's).
- `_low_signal` funzione: By DSPX group; a frame already suggested keeps its first suggestion.
- `_suggest` funzione: Writes the rule's suggestion on frames not already taken; the frame ids written.
- `rebuild` funzione: Every suggestion and note again, in one transaction: a group is decided on all its frames.

## backend/astrolog/pipeline/inspection.py

- `Inspection` classe: ASTAP-style sensor tilt and off-axis aberration of a frame, with the tilt's level and medians.
- `OUTER_SHARE` costante: Outer ring: "75% or more distance from centre. (100% is the distance to a corner.)"
- `THIRDS` costante: The frame in thirds, nine areas; centre the middle one, corners the four outer ones.
- `_third` funzione: 0, 1, 2 for each third; -1 on a border, which ASTAP's strict tests leave out.
- `inspect` funzione: `hfd` px at `x` `y` px (0-based, y the row). Tilt needs a star in each of the nine areas, the off-axis aberration one in the centre and one in the ring; else None, as ASTAP.

## backend/astrolog/pipeline/measure.py

- `BYTES_PER_PIXEL` costante: peak of one measure, tracemalloc on 3 cameras of 18-26 MP (plan 40.12): 84-85 B/px
- `FRAMES_AT_ONCE` costante: plan 40.12, 24 frames on 12 cores: x1.17 with 2, x1.23 the top from 3
- `MeasureResult` classe: What the measure stage did: shots measured, and those not measured counted by outcome.
- `PENDING` costante: Light shots without a row read from their card, or last unreadable: the card's file, any root (frame_card.py); a copy, plain before .fz, only while the card does not read.
- `UPSERT` costante: Only an unreadable row is written over: the others stay (misure.md), an older version's goes.
- `VERSION` costante: Raised when the numbers measure_frame writes change: every shot is measured again, once.
- `_CARD_SKIPPED` costante: Card file skipped by the scan or last read unreadable (root off): a copy stands in meanwhile.
- `_CORNERS` costante: HFD columns of the four image corners, in pixels
- `_INSPECTION` costante: Measured
- `_LADDER` costante: brightness ladder column per start
- `_NUMBERS` costante: TooFewStars: no hfd_px
- `_PREVIEW` costante: not a column: the preview's own row, written beside (ADR 0051)
- `_SHAPE` costante: Star shape columns: FWHM, eccentricity, angle, their spreads and the PSF fit residual.
- `_WRITTEN` costante: Every pipeline_measures column a measure writes, in UPSERT's order
- `_measured` funzione: The row to write for `row`'s file, from its pixels, and its preview pictures written in `folder`; no database here (another thread).
- `_shape_values` funzione: The star-shape columns of a measure: PSF kind, FWHM, eccentricity, angle, their spreads.
- `_write` funzione: Writes one frame's measure and preview, first dropping a copy's or older version's row (not when unreadable: the earlier measure stays); returns the outcome.
- `frames_at_once` funzione: Two frames, within half the physical cores and a quarter of the RAM (D7, ADR 0033), for frames of `pixels`; one when their size is unknown.
- `measure_root` funzione: Frames measured side by side, written in order on this thread (one writer), a write each; a stop starts none more.

## backend/astrolog/pipeline/median.py

- `_med3` funzione: The middle one of three values, without branches.
- `_median3x3` funzione: Rows span; the edge pixel repeated (numpy pad 'symmetric'). NaN as np.minimum's.
- `median3x3` funzione: Exact 3x3 median, edges mirrored: vertical triples sorted once, then the median of the nine is med3(max of lows, med3 of mids, min of highs) (Paeth, Graphics Gems 1990).

## backend/astrolog/pipeline/mmt.py

- `Background` classe: The MMT local background of a frame: median and noise of its residual, M* and N*.
- `LAYERS` costante: Dyadic layers 1, 2, ..., 128 px: the residual left is the model at 256 px.
- `SN_HALF_NORMAL` costante: Factor turning the Sn scale of the residual into a normal sigma.
- `_bilinear` funzione: Each full-size index's left cell and float32 weight: bilinear from the cells' centres, (k + 1/2) cell - 1/2; past the outer centres the slope goes on, to the edge.
- `_median` funzione: 3x3 median, the border extended odd (2 x0 - x1): a sloped sky stays a plane at the edge, where a mirror would bend it a coarse cell deep.
- `_pyramid` funzione: MMT residual at 256 px, as a median pyramid: each dyadic scale a 3x3 median on the plane halved by 2x2 means (plan 26.51, misure.md). The last scale's plane and its cell, px.
- `_under` funzione: R* of rows span: model - x where 0 < x < model, the model bilinear on `_bilinear`'s weights, rows first, in its order.
- `background_residual` funzione: ImageWeighting eq. 12: R* = {r - x | 0 < x < r}, r the MMT residual layer.
- `mstar_nstar` funzione: ImageWeighting eq. 13 and 15; None when no pixel lies under the model (an empty frame).

## backend/astrolog/pipeline/night_measures.py

- `JOINS` costante: Joins of frame `f` to its pipeline frame `b` and its measure, sky and SQM rows.
- `NEVER` costante: Why a frame of `f` will never be measured, or NULL: only broken files present.
- `PER_FILTER` costante: Each filter its own scale: across filters these compare only per filter
- `TREND` costante: points of the line under each tile
- `TREND_MIN` costante: fewer values draw no line
- `VALUES` costante: Every measure of a frame `f`, `b` its pipeline frame while it lends: the night's read uses them.
- `_ALIAS` costante: SQL alias of each measure table
- `_FILTER_ID` costante: Measure group row keys.
- `_FRAMES` costante: The frames the Nights page counts (spine/counts.py), with their measures while they lend.
- `_GROUP_STATS` costante: A set's group columns: frames, those still waiting, setup changes, pier side counts
- `_Group` classe: One measure group's frames gathered before writing: counts, setups, values per measure, filters, pier sides and SQM silences.
- `_KEYS` costante: column of every measure, in the list order
- `_LENDS` costante: A file of a frame keeps lending its measures while present: unreadable, incomplete, fault are tried again; a broken one keeps its frame (scan.KEEPS_FRAME) and lends none until it changes.
- `_NIGHT_KEY` costante: A night's set: the night, its object or all, its filter or all, frames naming no filter
- `_OBJECT_KEY` costante: An Archive row (object outside mosaics, mosaic, or panel), its production or all, night, filter
- `_OFFSETS` costante: A camera's offsets (ADR 0048, 0049): the bias belongs to the camera as the files write it, so a camera of the page reaches it through its frames' files.
- `_PROJECT_FRAMES` costante: FWHM (arcsec, px), eccentricity and SQM of every project frame, originals only, not set aside.
- `_PROJECT_KEYS` costante: A project's four medians, every filter together (planner.md, "La pagina Progetti").
- `_SETUP` costante: the same three, or background and noise do not compare
- `_SQM_SET_SILENT` costante: Why a set has no sky brightness, in the board's order: no frame for it, then the bias
- `_STATS` costante: Statistic columns of one measure in a night or Archive row group: spread, trend, verdict.
- `_UNFILTERED` costante: Measure group row keys.
- `_VERDICTS` costante: The median judged by the frame's own rule, the same function the pipeline calls.
- `_add` funzione: Counts a frame in a set: pier side, waiting, setup and each measure value with its filter.
- `_differs` funzione: What changes, with its values: numbers from the largest, names in order.
- `_group_rows` funzione: Per set: frames, waiting ones, setup fields that change with their values, pier counts.
- `_keys_of` funzione: The night whole, per object, per filter, per object and filter; NULL: all of them. A frame naming no filter goes in the set of those, not only in the whole.
- `_measure_rows` funzione: Per set and measure: counts, median, quartiles, range, trend, verdict, or why silent.
- `_project_rows` funzione: Per project with any value: frames, medians of FWHM (arcsec, px), eccentricity and SQM, and the sampling class of the FWHM.
- `_row_keys_of` funzione: Archive row of the frame (mosaic, else object), its production and all, night and all, filter and all; a mosaic's panel too, of all productions (`spine/counts.py`).
- `_set_silent` funzione: A frame still waiting may be the one with a value: no reason for the set yet.
- `_sqm_why` funzione: The frame's own reason, read once for all its sets; None with a value or still waiting.
- `_trend` funzione: Stretch i: values n*i/24 to n*(i+1)/24, at least one; under 24 values, points repeat.
- `_waits` funzione: Whether the frame is still to be measured: no outcome yet, or unreadable.
- `every_filter` funzione: A written measure group over every filter: no filter, not the frames naming none.
- `rebuild` funzione: All of it, in one transaction: whoever changes frames, files or nights calls it at its end (pipeline/run.py, spine/group.py, a camera's bias). The nights' and the Archive rows'.
- `write` funzione: `rebuild` inside the caller's transaction: a project gesture moves frames in and out of the projects' medians and the Archive's object rows (`counts.ALONE`).

## backend/astrolog/pipeline/noise.py

- `B3` costante: Five-tap smoothing kernel of the starlet transform
- `BIAS` costante: Divisor that unbiases the sigma of the pixels outside the support
- `K_SIGMA` costante: Support threshold, in each layer's sigmas
- `LAYERS` costante: Wavelet layers whose support masks the pixels out of the noise
- `MAX_ROUNDS` costante: a frame that has not converged by then keeps the last sigma
- `MEDIAN_LAYER2_GAIN` costante: Structure noise: the median copy's second layer, k-sigma clipped, over its spread on white noise. Sees noise correlated at the structures' scale (Debayer), which MRS's first layer misses.
- `Mrs` classe: Multiresolution support noise of a frame: sigma in ADU and the share of pixels it used.
- `NOISE_FLOOR_ADU` costante: Noise never under one ADU step's own: a quantized sky has MAD 0, and then every step is a star.
- `TAPS` costante: B3's three distinct taps in float32: the sums as numpy's on float32 planes, to the bit.
- `TOLERANCE` costante: relative change that stops the iteration; the paper gives none
- `UNIT_SIGMAS` costante: each layer's sigma for unit Gaussian noise
- `_along` funzione: B3 along axis 1 on the rows of `span` into out[1]; out[0] less it into out[2].
- `_down` funzione: B3 along axis 0 on the rows of `span`, its five taps `step` apart.
- `_fixed_point` funzione: Std of the values whose key is under k sigma, again on the new sigma, until it settles; and how many values the last one took. Summed in float64 (np.std of float32: float32).
- `_key_and_detail` funzione: Flat: each pixel's largest |w_j| / sigma_j, and I - c_p, on all cores (_support).
- `_mirror` funzione: Index reflected without repeating the edge (numpy pad 'reflect', ndimage 'mirror').
- `_quiet` funzione: Count, sum and squares about `mean` (NaN: skipped) of the values in `span` keyed under.
- `_smoother` funzione: B3 down the columns, then along the rows; and smooth less it, the layer.
- `_support` funzione: On `span`: each pixel's largest |w_j| / sigma_j over the layers, in float64 as numpy's float32 / float64; and the image less the smooth plane, in float32.
- `_unit_sigmas` funzione: Each layer's sigma for unit Gaussian noise: the L2 norm of its impulse response (as Duchamp app-waveletNoise; 0.8908 at the first layer).
- `mrs` funzione: Sigma of I - c_p over the pixels in no layer's support (|w_j| >= k sigma sigma_j), iterated to a fixed point, over 0.974. The start, which the paper leaves open: the first layer's MAD.
- `starlet` funzione: A trous B3 transform, borders mirrored: w_j = c_{j-1} - c_j, the kernel's taps 2^j apart.
- `structure_noise` funzione: The frame's sigma as the structure map sees it: `filtered` the 3x3 median copy (plan 26.48.2; his threshold over it and over MRS on 21 frames: misure.md, Stelle).

## backend/astrolog/pipeline/pixel_stats.py

- `BWMV_MADS` costante: Biweight midvariance reach, in MADs from the median
- `BWMV_NORMAL` costante: Factor on sqrt BWMV that gives Sigma
- `ENTROPY_BINS` costante: Histogram bins per Sigma for the standardized entropy
- `PixelStats` classe: Pixel statistics of a frame: median over the pedestal, sigma, entropy, spread under and over.
- `SCALE_REJECTION` costante: Noise scale rejection: values farther from the median than this many spreads drop out
- `SCALE_ROUNDS` costante: Times the noise scale is computed again after rejection
- `_away` funzione: Writes into `out` each value's absolute distance from the centre, over `span`.
- `_biweight` funzione: Numerator and denominator sums of the biweight midvariance over `span`, within `reach`.
- `_entropy` funzione: ImageAnalysis eq. 11: -sum p log2 p over bins of sigma / 16, less log2 16.
- `_histogram` funzione: Counts of the values of `span` in `bins` bins of `width` from `low`.
- `_inside` funzione: Marks in `out` the values of `span` strictly between low and high.
- `_scale` funzione: Std of one side of the median, the median itself on neither (his SNR within 1e-4, sonde 26.5), then twice more within 4 of it from the median.
- `_side` funzione: Count, sum and squared deviations from `mean` of one side's values within reach, over `span`; values equal to the centre on neither side.
- `_side_std` funzione: np.std of the side's values within `reach` of the centre, two passes; NaN when none.
- `_sigma` funzione: ImageAnalysis eq. 9-10, the biweight midvariance about the median (Wilcox 2017, ch. 3).
- `_valid` funzione: background.valid_pixels compared in float64: the open range (min + e, max - e).
- `pixel_stats` funzione: `full_scale`: what [0, 1] maps to (the ceiling, ADR 0041). `pedestal`: PEDESTAL, DN, negative accepted. Every value read as float64; float32 kept, not copied (cores.compiled).
- `snr` funzione: ImageAnalysis eq. 16: ((sigma_L + sigma_H) / (2 sigma_n))^2; units cancel.

## backend/astrolog/pipeline/pixels.py

- `MIN_IMAGE_SIDE_PX` costante: Below this side an image has no surface for a pixel statistic: not measured.
- `Pixels` classe: A frame's image read for measuring: float32 data, saturation level and the type's top.
- `Unmeasurable` classe: A frame whose pixels cannot be read for measuring, with the reason.
- `Why` classe: The words are the measures' own (`Silent`): one vocabulary from outcome to page.
- `_TYPES` costante: BITPIX -> big-endian type; floats never reach here (scanner skips them as rewritten).
- `_number` funzione: A header number as float; `otherwise` when missing, boolean or not a number.
- `_shape` funzione: (rows, columns) of a 2D image at least MIN_IMAGE_SIDE_PX a side; else None.
- `read_pixels` funzione: A 2D integer FITS image as float32 ADU (BSCALE, BZERO applied) with its saturation and full scale; why not, for .fz, other shapes or types, unreadable or short files.

## backend/astrolog/pipeline/preview.py

- `Curve` classe: Shadows and midtone on x = ADU / the type's top: the same curve fits any frame of the group (same camera), as the "same for all" stretch needs.
- `IDENTITY` costante: MTF at 0.5 leaves x as it is: a flat frame gets no curve
- `LONG_SIDE_PX` costante: the board's side, 26 KB in WebP
- `QUALITY` costante: WebP, a quarter of JPEG 85 measured
- `SAMPLE_STEP` costante: median and MAD on one pixel in 16 a side: the curve, not a measure
- `SHADOWS_CLIP` costante: Shadows at the median minus 2.8 sigma, background to 0.25, a curve per channel unless -linked. the autostretch it cites, its two defaults
- `TARGET_BACKGROUND` costante: Level the stretch brings the sky background to, on [0, 1].
- `TILE_PX` costante: 3:2 as the board, at 100 %
- `_oriented` funzione: First stored row on top only when ROWORDER says TOP-DOWN (as N.I.N.A. writes it); else bottom-up, as FITS viewers draw it.
- `_shrunk` funzione: Block means down to no less than LONG_SIDE_PX a side: the picture then fits it exactly.
- `_stretched` funzione: The planes through their curves, stacked as 8-bit channels (rows, cols, planes).
- `_webp` funzione: An 8-bit grey or RGB picture as WebP bytes, shrunk to fit a `fit` pixel square if given.
- `curve_of` funzione: A plane's autostretch: shadows below the sampled median, midtone that lifts it to the target background; identity when flat.
- `curves_of` funzione: The autostretch curve of each plane, unlinked.
- `mtf` funzione: Midtones transfer function: 0 -> 0, midtone -> 0.5, 1 -> 1 (ADR 0051).
- `planes_of` funzione: R, G, B at half size from the Bayer matrix (superpixel, as measure), or the mono plane.
- `thumbnail` funzione: The whole frame, long side LONG_SIDE_PX at most, stretched with `curves`.
- `tile_sheet` funzione: Corners, edges and centre at 100 % in one 3 x 3 sheet, rows top to bottom as shown (the 3 x 3 mosaic of ADR 0051).
- `tile_size` funzione: (width, height) of one tile: TILE_PX, or a third of the side when the frame is small.

## backend/astrolog/pipeline/preview_stage.py

- `Made` classe: What the preview stage did for one frame: its outcome and the stretch curve as JSON.
- `WRITTEN` costante: preview outcome: the frame's pictures are on disk
- `_CARDS` costante: Card and header columns a preview needs: fingerprint, Bayer matrix and offsets, row order
- `_PENDING` costante: Measured frames of a root without a preview of this version (an unreadable one is tried again): the file measure read, where it is now (Sposta rewrites rel_path in place).
- `_SAME` costante: Frames whose "same" picture is not on the curve rewrite wants, files present, roots in use.
- `_UPSERT` costante: Writes a frame's preview row, replacing the earlier one and clearing its "same" curve
- `_WRITTEN` costante: The root's written rows: a picture gone from the folder (emptied, deleted) is made again.
- `_forget_lost` funzione: Rows whose files are no longer in the folder: own or tiles lost, the row goes and `_PENDING` takes the frame; same lost, `refresh_same` writes it again.
- `_same_written` funzione: Writes the frame's "same for all" picture on its group's wanted curve; whether it did. The reference copies its own picture; others are read and stretched again.
- `decoded` funzione: Stretch curves back from their JSON [[shadows, midtone], ...].
- `encoded` funzione: Stretch curves as JSON [[shadows, midtone], ...], one pair per plane.
- `made_from` funzione: `make` for a measure row: a colour matrix not R G B has no picture.
- `made_safely` funzione: `made_from` on pixels already read, or read here; a failure leaves no row: tried again.
- `make` funzione: The frame's own picture and sheet from its pixels; None when not written now (no room, a file held): the stage tries again.
- `preview_root` funzione: Previews of the root's measured frames still without one; returns how many written.
- `refresh_same` funzione: The "same for all" pictures not on the curve rewrite chose; returns how many written.
- `top_down` funzione: Whether the header's ROWORDER says TOP-DOWN: first stored row drawn on top.
- `write_row` funzione: Records a frame's preview outcome and curve for this preview version.

## backend/astrolog/pipeline/psf_fit.py

- `APERTURE_FWTM` costante: Flux measurement region, in FWTM: the transparency's flux (transparency.py).
- `BETA` costante: Moffat exponent of the fitted PSF
- `CHUNKS_PER_CORE` costante: uneven stars even out over several chunks a process
- `CONVERGED` costante: Solver status codes that mean the fit converged.
- `EDGE_PX` costante: ImageWeighting par. 2.2.1 says "too close", no number
- `EVALUATIONS_PER_PARAMETER` costante: a star that does not converge stops there
- `Fitted` classe: Per fitted star, brightest first, the refused left out; residual NaN without signal.
- `Fitted.brightest` metodo: The fits among the MAX_FITS brightest tried, as Image Analysis measures the shape.
- `GROW_PX` costante: PSF.signal sums the pixels over B within the tenth ellipse grown by this, each semi-axis.
- `LM_TOLERANCE` costante: Least-squares stop tolerance on cost, step and gradient.
- `MAX_FITS` costante: Brightest stars whose PSF fits make the shape measures.
- `MAX_FLUX_FITS` costante: PSF flux on more: its PSFCount reaches 23263 on the bench. ImageWeighting 3.1.1 says "24K".
- `MAX_HALF_PX` costante: a region still falling past 129 px across sits on a nebula: stops there
- `MEDIAN_DROP` costante: Region grows while its median falls by at least this.
- `POOL_STARS` costante: fewer fit in 0.3 s on one core: not worth the processes
- `WINSOR` costante: Share clipped at each end in the fit residual's Winsorized mean.
- `_HALF` costante: Moffat (r / alpha)^2 at half maximum: gives the FWHM.
- `_TENTH` costante: Moffat (r / alpha)^2 at a tenth of the peak: the FWTM ellipse.
- `_aperture` funzione: Sum of v - B over the ellipse of semi-axes APERTURE_FWTM times the FWTM, past the sampling region if it reaches further; the frame's edge cuts it.
- `_finite` funzione: The value itself; FloatingPointError when not finite, so the fit gives up on the star.
- `_fitted` funzione: (x, y, box, star, rank) each: the fit's row, star and rank after its first seven.
- `_jacobian` funzione: _model's, analytic (MINPACK lmder).
- `_model` funzione: B + A (1 + u^2/sx^2 + v^2/sy^2)^-beta, u v the pixel's offset turned by theta.
- `_one` funzione: One star's Moffat fit: FWHM, eccentricity, angle, residual, fluxes, aperture flux and centre, in pixels and plane units; None when the fit fails or lands off the star.
- `_placed` funzione: Centre inside the detected structure and EDGE_PX inside the region (ImageWeighting 2.2.1).
- `_pooled` funzione: `_fitted` interleaved over the processes, the bright, wide regions shared out; None when the shared memory does not fit or a worker died (then a fresh pool next frame).
- `_residual` funzione: ImageAnalysis eq. 24 on values scaled alike: the ratio does not see the scale.
- `_residuals` funzione: Moffat model minus the pixel values, the vector MINPACK minimizes.
- `_signal` funzione: ImageWeighting eq. 7: sum of v - B over the pixels with v > B, in the tenth ellipse grown by GROW_PX (PSF.signal, misure.md).
- `_widths` funzione: sx^2, sy^2; FloatingPointError where numpy's errstate would raise: exp overflowing, or flushed to zero and divided by.
- `fit_stars` funzione: `plane` the measured pixels with their sky (the median needs its level); `box` per star (x0, x1, y0, y1); the MAX_FLUX_FITS brightest by `flux` fitted.
- `folded` funzione: Into [0, 180): -1e-15 % 180 rounds to 180.0, which the schema refuses.
- `region` funzione: Square on the star, half side its structure's larger side, a pixel a side per step while the median falls by MEDIAN_DROP or more (PJSR PSF, Adaptive sampling region); edges cut it.
- `winsorized_mean` funzione: Mean with the lowest and highest `share` set to the nearest kept value.

## backend/astrolog/pipeline/psf_flux.py

- `LOCAL_SKY_PX` costante: Local sky ring, from just past the structure: a median, not sep's mean (neighbours stay out)
- `MIN_AXIS_PX` costante: a lone bright pixel: sep needs axes over 0
- `RING_OUTER` costante: the local sky: the ring from the window (or aperture) to 1.5 times it
- `SUBPIX` costante: Subpixel sampling per side when summing the flux ellipse
- `TENTH` costante: Share of the peak that bounds a star's flux ellipse
- `TENTH_RADIUS` costante: Flux ellipse size in Gaussian sigmas: where the profile falls to TENTH of its peak
- `_rings` funzione: The stars of `span`: median of the pixels whose distance from the centre is in [inner, outer), into `sky`; offsets start + k as np.ogrid's, the hypotenuse as np.hypot's.
- `ring_sky` funzione: Median of the pixels between `inner` and `outer` (RING_OUTER times inner if not given).
- `tenth_flux` funzione: `pixels`: rows, columns, star of each structure. Ellipse from its second moments (SExtractor A, B, THETA); a centre outside its own tenth is no star, 0 (misure.md).

## backend/astrolog/pipeline/reading.py

- `_CALIBRATION` costante: a frame of the pipeline, not of the archive; a typeless one without its row: the folder said calibration, as frame_row._kept_out and docs/domini/spina-scan.md tell
- `_DONE` costante: Sentinel the scan thread queues last: no more events.
- `_DUPLICATES` costante: read now, a present file of its frame first: this scan, lower id (two copies born now: one duplicate), or earlier and frame not born now (copy of one held out: new only)
- `_ERROR_OF` costante: Read and failed: the receipt's error for each.
- `_LEFT_OUT` costante: A folder's present files left out of reading, with why, by path.
- `_SKIP_OF` costante: Read and not a frame: the receipt's reason for each.
- `_close_closed` funzione: Closes a scan whose events stopped being read: its result's receipt once it ends, else the run said stopped.
- `_close_empty` funzione: Closes the run with this status and reason and no counts; its judgement left blank.
- `_close_failed` funzione: A database that does not answer is not an unreadable file.
- `_close_stopped` funzione: Drops the open transaction and closes the run as stopped on request, with no counts.
- `_counts` funzione: The old receipt's counts from the new scan (step 40.4: each its definition in the plan).
- `_same` funzione: Read again at a path that held its frame: unchanged, unless the frame entered now.
- `_unlooked` funzione: Receipt error of a file the walk could not look at: name not UTF-8, else unreadable.
- `close` funzione: The receipt: the event the worker stops on. `run_id`: the folder's placeholder; the event names the row that replaced it.
- `direct` funzione: A runner on its own connection, in the caller's thread: tests and tools, no Behind.
- `scan_events` funzione: One event per file read, then the receipt. The scan runs where `runner` puts it; a close of this generator (the worker's Stop) stops it between two batches.
- `scan_once` funzione: Same scan, here and now, without events: tests and tools.

## backend/astrolog/pipeline/receipts.py

- `COUNTS` costante: The run's counts, as the worker's events carry them (`spine/chain` sums them per gesture).
- `FileError` classe: Why a file did not enter: the system will not open it, it is not a FITS, its name cannot be written, or an unexpected fault (the trace is in the log).
- `FolderNotFoundError` classe: An engine guard, not a user case.
- `SELECT_RUN` costante: The folder path is what the user recognises. The join is inner because a folder is retired, never deleted: `pipeline_scans.root_id` references it and the schema stops the delete.
- `ScanReason` classe: Why a scan ended early: root unreachable, stop asked, internal or database error.
- `ScanStatus` classe: How a scan ended, as its receipt says: ok, stopped, aborted or error.
- `SkipReason` classe: Why a scan receipt counts files apart: calibration, processed elsewhere, unsupported program, or still being written.
- `TALLIES` costante: What only the receipt writes; the scan's own columns (unchanged, gone, left_out) stay its own.
- `_BLANK` costante: what the page shows of a scan's own judgement: unchanged, and the paths left out
- `_CLOSE` costante: Closes a receipt: end time, status, reason, tallies, skip reasons, unread files
- `_DISCARD` costante: Deletes a scan placeholder whose folder was never read (still open, not reached).
- `_DROP_UNREAD` costante: Clears the unread-file list of the folder's earlier receipts, but the one kept
- `_FOLDER_ROOT` costante: A folder's path and when it was retired
- `_GESTURE_OF` costante: The scan gesture of a receipt.
- `_KEEP_UNREAD` costante: The folder's last receipt that ended ok before the one being closed
- `_LAST_GESTURE` costante: The newest gesture whose receipts have all closed: one still reading, or left open by a dead process, does not hide the one before.
- `_OUTCOMES` costante: Every receipt of one scan gesture, oldest first, without the unread-file list.
- `_TARGET` costante: The row a close writes: the placeholder if the folder was never read, else the one row of the gesture being read (one folder at a time), whatever root a merge moved it to.
- `blank_judgement` funzione: A reading that broke or stopped with no result shows nothing it had seen: only its reason, as the receipt always said.
- `discard_run` funzione: For a placeholder whose folder was never read. Only placeholders still open, so it cannot take away the story of a folder already read.
- `finish_run` funzione: `run_id`: the folder's placeholder, gone once its scan began (`gesture` read before). Returns the row closed (None: already closed). Status, reason and file reasons are closed codes.
- `folder_root` funzione: A scanned folder's path and retirement time (None: in use); FolderNotFoundError if none.
- `gesture_of` funzione: The gesture of a receipt: of the placeholder before its scan, which replaces it, then of the scan's row.
- `last_gesture` funzione: The newest fully closed scan gesture: when it ended, frames new, files not read.
- `run_outcomes` funzione: Without the unread-file list, which can hold thousands per receipt: it is asked at every status poll. Placeholders discarded do not come back.
- `shown` funzione: Python carries a non-UTF-8 name as surrogates, which sqlite3 and JSON refuse: `?`.

## backend/astrolog/pipeline/recognise.py

- `SAMPLE_FILES` costante: Enough to tell a copy of the archive from another one with the same names; each costs a header read, which on a NAS is the slow part.
- `_KNOWN` costante: Fingerprint of the frame a present file of the root, at this path, belongs to
- `_restored_sample` funzione: The sample a backup brought back (ADR 0017), read only while the root has no shots.
- `same_files` funzione: The first `SAMPLE_FILES` under `root` the root holds a shot for; fewer than it can ask, or one different: not it. `None`: `deadline` passed first.

## backend/astrolog/pipeline/rewrite.py

- `ACQUISITION_KEYS` costante: Who ACQUIRED the file and who WROTE it: the second is the only trace of a processing program. SWMODIFY: *FITS File Header Definitions*, Diffraction Limited (MaxIm DL help). : source
- `RewriteMark` classe: The words of `frames.rewrite_mark`.
- `WRITER_KEYS` costante: Header keys naming the program that last wrote the file.
- `_CALIBRATION_LETTERS` costante: CALSTAT is letters (B bias, D dark, F flat); CALIBRAT is a FITS logical, where `F` means false. *FITS File Header Definitions*, Diffraction Limited (MaxIm DL help). : the source
- `_SEPARATORS` costante: spaces, underscores, dashes in a CALSTAT value
- `_YES_WORDS` costante: Calibration words read as yes, casefolded.
- `_as_flag` funzione: A number or a missing key is a flag; a word goes to the key's own rule. It arrives as `text`, with wrapping quotes removed: otherwise `'T'` and `'F'` swap answers.
- `_calibration_letters` funzione: Closed alphabet: true only for convention letters alone (spaces, `-`, `_`; not `BDX`, not `B,D,F`) or a logical yes. A letter found anywhere would read `uncalibrated` as calibrated.
- `_named` funzione: The non-empty program names the header writes under these keys, in key order.
- `rewrite_mark` funzione: `calibrated`, or `rewritten` when two programs the names tell apart are named and one is a writer key: one name alone is how some acquiring programs sign their raw.
- `says_calibrated` funzione: A wrong mark is worse than none: it would pass a real frame off as a copy.
- `text` funzione: Strips only the quote pair wrapping the value: quotes inside belong to the name, as in `Barnard's Loop`.

## backend/astrolog/pipeline/roots.py

- `Declared` classe: What a backup brings back of a root (ADR 0017).
- `Root` classe: A watched root folder: its id and stored path.
- `RootOverlapError` classe: Folder inside (`inside`) or around an active root: files would count twice.
- `RootOverlapError.__init__` metodo: Names the active root this folder would be inside or around, with its id.
- `RootTakenError` classe: Path is already another root's (written or real key): two rows, one folder.
- `RootTakenError.__init__` metodo: Keeps the id of the root that already holds this path.
- `_Place` classe: Path as stored, its keys and what the disk says of it (None: not answering).
- `_active` funzione: Roots not retired, by id: id, path, written key.
- `_ancestors` funzione: 'device:inode' -> folder, for every folder holding path: share and letter agree there.
- `_give_back` funzione: Files of retired `around` under `root` pass to it, prefix cut. IGNORE: one it holds stays.
- `_inside` funzione: On key text. Parent ending in bar (drive root, share written with one): no bar added. Another drive never inside.
- `_keys` funzione: (as written, real) comparison keys; computed once, on this path only.
- `_place` funzione: A folder path normalised, with its written and real keys, disk identity and ancestors.
- `_prefix` funzione: Bars at the joint off: a path kept as written may end with one (backup of another system).
- `_refuse_overlap` funzione: RootOverlapError when the folder is inside or around this root, by written or real key or by disk identity among the ancestors.
- `_register` funzione: `register` in the caller's transaction: the same root's id, else a new root that absorbs the roots written inside it.
- `_same_root` funzione: Id of root that is this folder, retired too; an active one inside or around it (text or disk), not `held`: RootOverlapError. Disk id survives rename: match while path still is it.
- `_still` funzione: Stored root path is still this folder; only asked when ids match. Not answering: no.
- `_take_over` funzione: Same rows, paths prefixed. IGNORE: a file both held present is the outer's already, the inner's copy stays with it as history.
- `_unquoted` funzione: Windows 'Copy as path' wraps it in quotes: one pair off, only when path as written is not there (Linux name may hold quotes).
- `above` funzione: Letter mapped below a share (or link): what holds it shows only on the real path.
- `absorb` funzione: Roots inside, retired too, give files, receipts, moves (prefixed) and retire; a retired one around gives back files under it. New root or one coming back: same rule (step 38).
- `add_root` funzione: `register` in its own transaction.
- `held` funzione: Active roots `path` would hold, as written: adding it takes them.
- `holder` funzione: Active root `path` is inside, as written: its files are read already.
- `identity` funzione: Volume and folder id from disk: same in every spelling (letter, share, `\\?\`). Digits: Windows volume serial is unsigned 64 bit, past SQLite INTEGER. Silent disk: None.
- `ignores_case` funzione: Asks the disk: same folder under swapped case (macOS APFS default, Windows). Path not there yet: its nearest folder that is.
- `is_text` funzione: Linux name in another encoding comes as lone surrogates (Python, PEP 383).
- `move` funzione: Same id, new place: files are relative, they follow. Path another root's: RootTakenError.
- `normalized` funzione: Absolute, normalised; NotADirectoryError: relative, name not text, or a file. A folder not answering passes (NAS switched off): registering is permissive.
- `register` funzione: Same folder another way, retired too: its id. Overlap with an active root on disk or as written, not around it: RootOverlapError. Around roots as written: takes them (`absorb`).
- `restore` funzione: By path, even if not here; another system's (`D:/Astro` on NAS) as written, keys from text. One database's rows: no overlap asked. Name not text: None, left out.
- `retire` funzione: `at` None: back in use.

## backend/astrolog/pipeline/run.py

- `_measures_of_nights` funzione: Rewrites the nights' measure sets; a failure is logged, not raised.
- `run_roots` funzione: One event per root, then `done`; the solver or its exe; the launch folder, the stop. Retired, or folder not there: skipped, said in the log.
- `sky_of_sites` funzione: Rewrites each site's sky in one transaction; a failure is logged, not raised.

## backend/astrolog/pipeline/scan.py

- `BATCH` costante: write lock short, a stop loses one batch at most
- `KEEPS_FRAME` costante: file of known frame not read (locked, damaged): frame stays, never "not found" (spina-scan.md)
- `MIN_AGE_S` costante: A copy may preallocate the final size: header whole, pixels still zero. Young file waits.
- `MOVED` costante: by frame inside root: index pipeline_files_frame, else quadratic on big moves
- `Read` classe: A file read: header, and its card and conditions when it is a frame.
- `ScanResult` classe: What one scan of a root found: changes, frames, duplicates, moves, skips and frames born.
- `ScanRunningError` classe: Same root already scanning or solving in this process: a second scan would mark the first's files gone, a second solve pass would launch ASTAP twice on each shot.
- `UNKNOWN_KEPT` costante: receipt stays small, readable on screen
- `UNKNOWN_TRACKED` costante: memory bound on distinct keys; past it unknown_more = at least
- `Watch` classe: What the caller follows: stop between batches, a call per file read, the clock. The app's scans wait MIN_AGE_S; a bare call (tests, tools) reads at once.
- `_ROOTS_GUARD` costante: guards _RUNNING, the table of per-root locks
- `_RUNNING` costante: app is one process: a lock per root
- `_by_count` funzione: Most files first; same count: by name, never by hash order.
- `_column` funzione: Start as fixed-form text: order and equality on text (schema).
- `_count_unknown` funzione: Keys by name: same keys tracked every run. New key past UNKNOWN_TRACKED not counted.
- `_drop_if_unused` funzione: Frame left by every file, present or gone: phantom shot. Gone file keeps its own. A file rewritten in place (header fixed: new fingerprint) hands the user's answers to its heir.
- `_duplicates` funzione: Frames with more than one present file in the root, with those files' paths, sorted.
- `_frame_of` funzione: Id of the pipeline frame with this fingerprint, created now if new.
- `_insert` funzione: Columns named as dataclass fields (tests).
- `_left_unread` funzione: Gone before read: not looked at, said once in receipt, not also new or changed.
- `_lost` funzione: Root lists nothing any more (share down, mount point left empty): scan aborts, says so, marks no file gone (spina-scan.md). Asked only when a file went missing.
- `_moved` funzione: Gone this scan, paired one to one with file of same frame arrived after gone one was last seen: holds across stopped scans and silent roots. Further arrival: copy (duplicate).
- `_read` funzione: Unexpected fault skips this file, never the scan, read again next time; log gets one trace per type per run, not a thousand (docs/domini/spina-scan.md).
- `_row_for` funzione: Present row of path; else gone one of same shot (back; shotless row of still-copying file gives way). Gone with another shot: history, new file gets own row.
- `_scan_root` funzione: Files opened outside any transaction, saved per batch: lock held only to write; stopped scan keeps saved batches, unread files keep old size and date, so read next time.
- `_store` funzione: File's size and date written with its read, frame and header together: skipped file loses both, unless locked or damaged file read before. Returns shots touched.
- `_vanished` funzione: Gone between walk and read (folder renamed meanwhile): nothing stored, row keeps its frame, next scan finds it gone and pairs the move.
- `_write_file` funzione: `read`: frame, skip reason. Back from gone: arrived now, so move pairing sees it.
- `_young` funzione: Written in the last seconds (either side: float rounding of the clock): not read now, row keeps old size and date. Date further ahead (camera PC, NAS clock) says nothing: read.
- `busy` funzione: One scan or solve pass per root at a time; other roots run side by side.
- `scan_root` funzione: One scan per root at a time (ScanRunningError, `busy`); `watch.stop` ends it between batches. `receipt`: the gesture's placeholder (changes.open_receipt), replaced by this row.

## backend/astrolog/pipeline/scan_history.py

- `DirLeftOut` classe: Folders the page names; links are not among them, the walk follows them.
- `Gesture` classe: One scan gesture of the history: times, outcome, reason, folders, new frames, files left out.
- `LEFT_OPEN` costante: The reason a gesture closed without a receipt saying why: the process died while it read.
- `LeftOut` classe: Why files found did not become frames, in the order the page lists them.
- `Outcome` classe: How a scan gesture ended: completed, stopped by the user, blocked, or still running.
- `UNREAD_SHOWN` costante: Files unread shown with the scan; the rest on request, they can be thousands.
- `_BROKEN` costante: receipt statuses that block a gesture
- `_COUNT` costante: how many scan gestures exist
- `_DIR_LISTS` costante: The list of `pipeline_scans.left_out` each one comes from (`pipeline/changes._left_out`).
- `_GESTURES` costante: One page of scan gestures, newest first.
- `_NO_DIR` costante: empty left-out folder lists, as JSON
- `_NO_FILE` costante: empty unread-file list, as JSON
- `_OF_GESTURE` costante: a gesture's receipts, by id
- `_Receipt` classe: The columns of `SELECT_RUN` this module reads, by name once: mutmut upper-cases a key written in a function, and `sqlite3.Row` ignores case.
- `_Receipt.of` metodo: Reads one scan receipt row into a receipt, field by field.
- `_Receipt.unread` metodo: The files the scan could not read, from the receipt's JSON detail.
- `_Receipt.unread_lost` metodo: Files unread whose list only the folder's last scan keeps.
- `_dirs` funzione: The first paths of each list (ADR 0038); a name that is not UTF-8 shown with `?`.
- `_gesture` funzione: A gesture summed over its receipts: times, outcome and cause, folders, counts, unread.
- `_left_out` funzione: Files found that became no frame, summed per reason over the receipts; zeros dropped.
- `_outcome` funzione: Worst first, as `pipeline._state_of`: a lost folder is not covered by one read well.
- `count` funzione: How many scan gestures the history holds.
- `one` funzione: One scan gesture from its receipts; None when it has none.
- `page` funzione: Newest first. `live`: the gesture the worker is still reading, so an open receipt of it is running and any other open one was left by a process that died.
- `unread_files` funzione: Every unread file of the gesture, folder by folder; None when a receipt with unread files no longer keeps their list (only the last scan of each folder does).

## backend/astrolog/pipeline/scanner.py

- `ASIAIR_KEYS` costante: Partial: ZWO publishes no list; keys of 696 real ASIAIR files.
- `Extracted` classe: Every key of file; `unknown`: those outside program's known list.
- `MAX_HEADER_BLOCKS` costante: 288 KB; real files use 2-4
- `NINA_KEYS` costante: Complete for uncompressed: writers FITS/FITSHeader.cs, FITS/CFitsioFITS.cs (BSCALE, checksums via cfitsio); user-defined keys not N.I.N.A.'s own.
- `Skip` classe: Why the scan did not take a file: unsupported, rewritten, unreadable, incomplete, broken, fault.
- `Skipped` classe: A file the scan read but did not take as a frame, with the reason.
- `_AXIS` costante: frame axes, plain or tile-compressed
- `_COMMENTARY` costante: FITS 4.0 4.4.2.4 free text; format notes, dropped
- `_COMPRESSION` costante: Tile-compressed image page (FITS 4.0 sec. 10): its Z keys and the binary table's column keys.
- `_COMPRESSION_KEYS` costante: Header keys of a compressed or extension HDU: XTENSION, EXTNAME, PCOUNT, GCOUNT, TFIELDS, THEAP.
- `_HIERARCH_NAME` costante: A HIERARCH card's long key name.
- `_INTEGER` costante: FITS 4.0 sec. 4.2.3-4.2.4: Python also takes NaN, inf, 1_000; FITS does not.
- `_KEY` costante: FITS 4.0 sec. 4.1.2.1 keyword; HIERARCH name: same words, blank-separated.
- `_REAL` costante: lower e: Python read it already
- `_REWRITE_MARKS` costante: Key neither program writes, left by processing program that rewrote file.
- `_SIP` costante: SIP distortion terms of ASIAIR plate solve: A_ORDER, A_0_2, AP_1_0, ...
- `_STRUCTURE` costante: FITS structure keys both programs write
- `_SUM_COUNTS` costante: Frames summed: STACKCNT (Siril), NCOMBINE (IRAF), SNAPSHOT (SBFITSEXT 1.0)
- `_TABLE_GEOMETRY` costante: Geometry keys of the compressed page that describe its table, not the frame: dropped.
- `_axes_are_counts` funzione: FITS 4.0 sec. 4.4.1.1: NAXIS, NAXISn written are non-negative integers; else no image. Compressed frame: same for ZNAXIS, ZNAXISn (sec. 10).
- `_card_images` funzione: The header's 80-character cards up to END; None when the file ends first or the header runs past MAX_HEADER_BLOCKS.
- `_close` funzione: Chain ends: its string is the joined pieces.
- `_continues` funzione: Whether a string value ends in `&`: CONTINUE cards carry the rest (long strings).
- `_extract` funzione: No END: copy cut in header changes size or date once done, read then.
- `_floating` funzione: Floating-point pixels: N.I.N.A. saves integers (BaseImageData.SaveFits), ASIAIR 16 bit; so calibrated or registered elsewhere, header kept. Compressed: frame's is ZBITPIX.
- `_integrated` funzione: Only raw lights enter (#141): more than one frame summed, or a master; count 1 is a frame.
- `_key_and_field` funzione: Keyword and value field of card; None for commentary, valueless or malformed key.
- `_parse` funzione: CONTINUE pieces gathered, joined once at chain end: linear, not quadratic.
- `_quoted` funzione: Long string convention (FITS 4.0 sec. 4.2.1.2): quoted text only.
- `_string` funzione: Quoted FITS string: '' is a quote, trailing blanks don't count; unquoted: its text.
- `_utf8` funzione: Text read latin-1 whose bytes are valid UTF-8 (ASIAIR on Linux): read as UTF-8. Else latin-1 stays (N.I.N.A. on Windows). FITS 4.0 wants ASCII: nothing lost either way.
- `_value` funzione: String, logical, integer or real as FITS writes them; else keeps its text.
- `_writes` funzione: Whether the program writes this header key (tile compression keys too when compressed).
- `program_of` funzione: The acquisition program that wrote the header (N.I.N.A. by SWCREATE, ASIAIR by CREATOR), by the one rule of the frame's software (`normalize_software`).
- `read_header` funzione: Frame header (primary, plus image page if compressed) and where its data lies, from one open file. Latin-1 or UTF-8 text; CONTINUE joins strings. None without END.
- `scan_file` funzione: One open per file. `size`: from scan's stat (changes._on_disk), no extra access.

## backend/astrolog/pipeline/setup_gusts.py

- `_CLEAR` costante: empties the per-setup gust limits
- `_FRAMES` costante: originals only: a copy is the same sky, it would vote twice; arcsec, so a setup's binnings agree
- `_HALF_HOUR` costante: to the nearest whole hour
- `_HOURS` costante: Observed hourly weather of each site's nights, per source
- `_WRITE` costante: One setup's gust limits: calm FWHM (arcsec), uncertain and unusable gust (km/h), hours used
- `_fwhm_by_hour` funzione: Each frame at the nearest hour of its site, by its mid exposure.
- `_gusts` funzione: The archive's gust is the hour's instant (); the first source of a night wins an hour.
- `rebuild` funzione: Every setup again, in one transaction; a setup the fit does not hold has no row.

## backend/astrolog/pipeline/setup_rules.py

- `ELONGATED_ECCENTRICITY` costante: Median star eccentricity above which a setup's stars count as elongated
- `FOCUS_BEST_PERCENTILE` costante: Percentile of the night's HFD taken as its best focus.
- `FOCUS_WORSE_SHARE` costante: Focus worse: HFD past 5% over the night's best, the best its 10th percentile (misure.md).
- `GROUP_SHARE` costante: Share of a group flagged past which a rule describes the group and says nothing.
- `GustLimits` classe: A setup's wind limits from its frames: FWHM in calm air and the gusts at which seeing turns uncertain or unusable.
- `JUDGEABLE_FLOOR_ARCSEC` costante: Largest setup FWHM floor the setup-limit rule still judges, arcsec.
- `LOW_SIGNAL_SHARE` costante: Low signal (DSPX's clouds, low sky too): PSF signal weight under half the group median, or stars under the relative low bound; a rule over a third of the group says the group, not accidents.
- `UNCERTAIN_SHARE` costante: Time doubles where wind adds the calm FWHM^2 once (FWHM x sqrt 2), the frame is lost where it adds it three times (FWHM x 2): the seeing rule against the setup floor
- `UNUSABLE_SHARE` costante: Wind-added FWHM^2, in calm FWHM^2, that loses a frame.
- `_theil_sen` funzione: Median of the pairwise slopes, then the median intercept: a cloudy frame does not tilt it.
- `at_setup_limit` funzione: Stars under F, the setup's own floor; a floor over 3" judges nothing (ADR 0022).
- `eccentricity_outliers` funzione: Indexes over median + 2.5 Qn of the setup; rounder stars are never out. Empty under 10.
- `elongated_stars` funzione: The setup's median eccentricity over 0.6; None under 10 frames.
- `focus_worse` funzione: Indexes past 5% over the night's best tenth (N.I.N.A.'s refocus trigger). Empty under 10.
- `gust_limits` funzione: FWHM^2 = calm^2 + c v^4 fitted on (gust km/h, FWHM) points, one per weather hour (the gust is hourly). None, and 25 km/h stays: under 10 points, no growth, or past the strongest gust.
- `low_signal_outliers` funzione: Indexes of a group's frames with a PSF signal weight under half its median, or with stars under its relative low bound; a frame without weight counts by its stars. Empty under 10.
- `over_high_bound` funzione: Indexes over median + 2.5 Qn (ADR 0039). Empty under 10 or with Qn zero.
- `too_many_to_say` funzione: Over a third of the group flagged: the rule says nothing, the group is like that.
- `under_low_bound` funzione: Indexes under median - 2.5 Qn (ADR 0039). Empty under 10 or with Qn zero.

## backend/astrolog/pipeline/shape.py

- `DIRECTION_ALPHA` costante: One direction where the axial Rayleigh test rejects a uniform spread at this level.
- `DIRECTION_ECCENTRICITY` costante: Frame eccentricity from which an elongation direction is given.
- `DOUGHNUT_SIGMA` costante: Centre this far under its ring: a doughnut, out of focus.
- `FIT_SHARE` costante: Fits that hold at least half the stars, else the moments speak: their median is then theirs.
- `MIN_STARS` costante: Fewer stars: a median (HFD, shape) says nothing. At 5 the lowest and highest hold the median with 94% (1 - 2 / 2^5), the first n over 90%.
- `SIGMA_TO_FWHM` costante: Gaussian FWHM per sigma.
- `Shape` classe: Star shape of a frame: kind, stars used, FWHM, eccentricity, angle, PSF residual and spread.
- `ShapeKind` classe: How the star shape was got: a Moffat fit, moments when the fit failed, or unmeasurable.
- `Spread` classe: Qn of the stars' values (ImageAnalysis Sigma columns); the residual's only when fitted.
- `UNMEASURABLE_ECCENTRICITY` costante: Frame eccentricity from which the star shape is not measurable.
- `WINDOW_FWHM` costante: Doughnut window: a circle of 2 FWHM, never under 3 px, its sky the ring out to RING_OUTER.
- `WINDOW_MIN_PX` costante: Smallest doughnut window radius, px.
- `_direction` funzione: Axial mean: angles doubled on the circle, so 179 and 1 agree ; one direction only where the Rayleigh test rejects no direction (Zar eq. 27.4).
- `_doughnut` funzione: Centre darker than the ring around it, on the residual less the ring's median sky; the inner disc holds the centre pixel at least.
- `_frame` funzione: Biweight and Qn over the stars, as Image Analysis aggregates them (par. 2.1.6).
- `_moments` funzione: sep's second moments of the detections, on the median copy: the fallback (ADR 0022).
- `estimated_fwhm` funzione: FWHM guessed from sep's second moments: windows, edges, neighbours, apertures.
- `shape_of` funzione: `images`: the residual and its median copy; `chosen`: indices in sep's `objects`, for doughnuts and moments; `fitted`: psf_fit's stars and how many were tried. None: too few.

## backend/astrolog/pipeline/shots.py

- `first_per_shot` funzione: The query's order kept: a shot's plain file before its copies.
- `is_fz` funzione: Whether a file name is a tile-compressed FITS (.fz, any case).

## backend/astrolog/pipeline/site_sky.py

- `COLUMNS` costante: Columns of a site's measured sky level: nights, months, SQM, span and monthly marks.
- `GOOD` costante: The frames that count, with a sky brightness and the camera bias known
- `MAX_HOLE_MONTHS` costante: Longest run of months without frames the window allows.
- `MIN_MONTHS` costante: Enough to separate the level from the season
- `MISSING_COLUMNS` costante: Columns of a site's row saying why it has no sky level
- `MOON_BELOW_DEG` costante: "No-Sun no-Moon": "Sun below -18 deg and Moon below -5 deg" (Sun: astronomical night, `twilight.ASTRO_DEG`); Moon light still reaches the sky just under the horizon
- `NO_BIAS` costante: Would count with the camera bias: the reason a site without nights gives
- `SKY_LOW_DEG` costante: Lowest altitude a frame's sky counts at: airmass 2, the sky background brightens with airmass
- `SkyLevel` classe: A site's measured sky brightness: SQM over the nights and months counted, monthly marks.
- `WINDOW_MONTHS` costante: Months back from the last one a site's sky level is read on.
- `YEAR_DAYS` costante: One wave a year, "m0 + A sin[2 pi (t - t0)]" without the trend
- `_FRAMES` costante: SQM_SHOTS is a constant: nothing from outside in the text
- `_annual` funzione: Least squares of level + one yearly wave, then the median of the nights without the wave (sito.md: the median of the nights; a cloudy night over town does not move it).
- `_longest_hole` funzione: Empty months in a row, around the circle: the fit is periodic, December touches January.
- `_month_index` funzione: Months since year 0 of the date's month: consecutive months, consecutive numbers.
- `_nights_per_site` funzione: Frames go where their nights go (`site_of.site_at`); a site without a zone has no nights.
- `level_of` funzione: Night date -> its median. The 12 calendar months up to the last night: an old archive counts as well (sito.md).
- `rebuild` funzione: All sites at once, in the caller's transaction.

## backend/astrolog/pipeline/sky.py

- `PointingSource` classe: Where a frame's pointing came from: a plate solve, the mount, or the planned target.
- `_J2000_PRECESSION` costante: Bias-precession matrix at J2000.0, the far end of an of-date to J2000 rotation
- `_SEXAGESIMAL` costante: Sign, then degrees or hours, minutes and seconds apart by single spaces
- `_asiair_target` funzione: ASIAIR RA/DEC: 'Object Right Ascension', of date (JNow): 1.2' from its solve once precessed, 17.7' not. No date, no precession: not known.
- `_sexagesimal` funzione: Sign on whole value: '-00 30 00' is -0.5.
- `_sky` funzione: Degrees J2000 in range; RA 360 is 0.
- `_solve_centre` funzione: Linear TAN at centre of solved image (Calabretta & Greisen 2002, sec. 5.1.3). SIP left out: few pixels, hint only. Solved image may be smaller than saved one.
- `_target` funzione: OBJCTRA 'HH MM SS', OBJCTDEC '+DD MM SS'; both zero: N.I.N.A. placeholder.
- `_written` funzione: RA/DEC as written; both zero: placeholder, as for target and site (archive: never).
- `deproject` funzione: Gnomonic (TAN) inverse, Calabretta & Greisen 2002 sec. 5.1.3: radians off centre to RA, Dec degrees, RA in [0, 360).
- `pointing` funzione: Where frame looks, J2000: solve, then mount, then target; each out of range falls to next. Computed in order, first found wins: target precession never paid for nothing.

## backend/astrolog/pipeline/sky_measure.py

- `AXIS_SPLIT_DEG` costante: Nearer to East-West than to North-South: along RA. the two axes split at half a right angle
- `LIGHT` costante: Named as MoonAndSun's fields and as their columns.
- `OnSky` classe: Where the frame pointed and what lit it, at mid exposure (Image Analysis par. 2.1.1). None: no centre (pointing values), or no site or time (all).
- `PENDING` costante: Measured shots without a row, or with one before their solution came. Site and time from the card of the file measured: the shot's own (frame_card.py), a copy only if it could not be read.
- `SkyResult` classe: What the sky stage wrote: how many frames got a sky row.
- `UPSERT` costante: Writes a frame's sky row, replacing the earlier one
- `_COLUMNS` costante: Columns of a frame's sky row past its id: pointing, seeing, angles, Moon and Sun.
- `_centre` funzione: The frame's centre (RA, Dec) in degrees: the solution's, else the header's pointing.
- `_on_sky` funzione: All but the altitude: what the solution alone gives.
- `_turned` funzione: A pixel angle on the sky; no matrix or no angle: None.
- `_with_altitudes` funzione: Altitude, air mass, zenith values; azimuth, hour angle, Moon and Sun.
- `apparent_altitude_of` funzione: The pointing's altitude with refraction added, in degrees; None without a pointing.
- `on_sky` funzione: Centre solved, else the card's pointing; the card's site; mid exposure; two ephemeris calls per site. The comparison tool calls it too, on a card.
- `sky_axis` funzione: 'ra' along East-West, 'dec' along North-South: the nearer one.
- `sky_root` funzione: No pixels read: the root's sky in two ephemeris calls per site, then one write.
- `sky_side` funzione: A position angle (North toward East, footprint.position_angle) as one of eight points, each 45 degrees wide and centred on its direction.

## backend/astrolog/pipeline/software.py

- `SOFTWARE_PATTERNS` costante: Lowercase substring and the program it names, searched in this order
- `Software` classe: The capture programs whose files the app reads: N.I.N.A. and ASIAIR.
- `normalize_software` funzione: The verified program a written software name contains, case ignored; None for others.
- `telescope_is_mount` funzione: The ASIAIR writes the mount in `TELESCOP` and the optics nowhere: whoever reads `TELESCOP` asks here, or one place takes it for optics and another for a mount.

## backend/astrolog/pipeline/solve.py

- `CD_COLUMNS` costante: WCS CD matrix of a solution, deg per px.
- `OUTCOMES` costante: The outcome a shot's solve writes, per reason the solver failed.
- `PASSES` costante: Tries a timed-out or crashed file gets before it waits.
- `PENDING` costante: plain file before its fpack copy: ASTAP before astap.FZ_SINCE reads no .fz
- `SCALE_TOLERANCE` costante: solved scale against the card's, either way round
- `SETTLED` costante: final outcomes: the shot is not tried again
- `SISTER_POINTING` costante: Measured centre of a solved shot of the same OBJECT, never of a session (spina-solve.md); a frame answered calibration lends nothing (the archive's `frame_sky`).
- `SISTER_SCALE` costante: Measured scale of a solved shot of the same setup: same camera, binning and optics.
- `STOPS` costante: The whole pass would fail the same way: stop at the first.
- `SolveResult` classe: What the solve stage did: frames solved, failures and waits by outcome, what stopped it.
- `Step` classe: Ladder climbed only on no solution. Blind last: N.I.N.A. failover (ImageSolver.cs), same parameters without pointing. z1 and fov0: measured.
- `UPSERT` costante: Writes a shot's solve attempt and its WCS, counting attempts; a settled row stays
- `WAITING` costante: tried at next pass once more, then wait for another ASTAP or catalogue
- `_Flock` classe: Launches side by side; the caller's thread alone reads hints and writes (one writer).
- `_Flock._fill` metodo: Launches queued rows until every worker is busy, the first alone; a row needing a sister waits.
- `_Flock._land` metodo: Writes one finished solve and counts it; a stopping reason stops the pass instead.
- `_Flock.fly` metodo: Solves the rows on parallel workers, landing each as it ends; a stop kills ASTAP.
- `_Hint` classe: Where the search starts, and where each half came from (ADR 0026): `card` or `sister`.
- `_Pass` classe: What this pass knows of ASTAP: same for every shot.
- `_Pass.version` metodo: ASTAP's release as dotted text with two-digit parts; None when unknown.
- `_Tried` classe: One solve attempt for a frame: ASTAP's answer, the step tried, durations and the hint.
- `_borrows` funzione: Lacks pointing or field, and a sister could lend it (same OBJECT, same camera).
- `_climb` funzione: Up the ladder while no solution; other ends stop it. Timeout after no solution: no solution. Fresh base per launch: crash writes no .ini, old one read as solved.
- `_hint` funzione: The card's own first; what it lacks, from a shot solved earlier in this pass or before.
- `_installed` funzione: Where ASTAP reads its catalogue: folder said, else beside it (Windows; Mac not).
- `_ladder` funzione: Same launch twice never: unknown field, `any_field` repeats `first`, skipped.
- `_launch` funzione: Base without a dot: ASTAP cuts the name at it. No .ini or half written: crash.
- `_measured` funzione: Footprint of a solution: the sky's rectangle, written once, never redone by a reader.
- `_readable_name` funzione: Name ASTAP can read: as is, 8.3, else copy in launch folder (N.I.N.A. solves a copy too). Never a hard link: shares read-only flag, cleanup clears it on user's file.
- `_scale_check` funzione: The card's pixel and focal against the sky: far off is said, the solution stays (D8).
- `_solve_root` funzione: `solve_root` under the root's lock: the pass's ASTAP, catalogue, time limits and shots to solve, then launched side by side; stops early without ASTAP or a usable work folder.
- `_try` funzione: One shot's solve up the ladder from its hint, with time taken; a .fz the ASTAP cannot read is not launched.
- `_write` funzione: Outcome written; None: another pass settled it meanwhile.
- `forget` funzione: On request (header fixed, new catalogue): the shot is solved again at the next pass. False: nothing to forget. Its measures on the sky go too: they wait for the new one.
- `solve_root` funzione: Shots without a settled row, or waiting ones whose turn came; no catalogue folder: ASTAP looks in its own. One pass per root (`scan.busy`), launches side by side (capacity.py).

## backend/astrolog/pipeline/sqm.py

- `ANNULUS_RADIUS` costante: Flux calibration for extended objects: whole star flux inside a 14 px annulus.
- `BOXED_SHARE` costante: Share of the box a star's lit pixels fill before the box stops shrinking.
- `Calibration` classe: A frame's SQM zero point: the magnitude, the catalogue stars that set it and the sky level.
- `DISK_SHARE` costante: Least share of its square a star's lit pixels fill: under it, not a disk.
- `DROP_OFF` costante: Share of the fullest ring's lit pixels under which a ring marks the star's edge.
- `EDGE_HEIGHT` costante: Shares of width and height cut from each side before the background histogram.
- `EDGE_WIDTH` costante: Shares of width and height cut from each side before the background histogram.
- `EXTINCTION_MAG` costante: Ozone 0.016 [Schaefer 1992] + Rayleigh 0.1451 + aerosol 0.120 per air mass; 0 at the zenith.
- `FLUX_BIAS_MAG` costante: Reference magnitude the flux ratios and the zero point are scaled to.
- `Flux` classe: One star measured for the SQM: HFD, SNR, flux and centre.
- `HISTOGRAM_TOP` costante: Background histogram ceiling, ADU: brighter pixels are left out
- `MAX_HFD` costante: HFD range of a star kept for the zero point, px.
- `MEAN_OVER_MODE` costante: Background: the mean instead of the mode when over this many times the mode
- `MIN_HFD` costante: HFD range of a star kept for the zero point, px.
- `MIN_SNR` costante: Least SNR of a catalogue star for the zero point
- `OUTLIER_SIGMA` costante: Star flux ratios farther than this many sigmas from their median are left out of the mean.
- `OUTSIDE_PX` costante: Catalogue stars this far off the frame still taken, px.
- `SATURATION_MARGIN` costante: ADU under the data top a star's peak must stay: nearer, it counts as saturated.
- `SIGNAL_SIGMA` costante: Lit pixel: over sky noise sigmas.
- `SIXTEEN_BIT` costante: top of a 16 bit pixel
- `STARS_PER_PIXEL` costante: Stars tried: 730 on a 2328 x 1760 frame, the brightest; fainter ones add noise.
- `STAR_FLOOR_SIGMA` costante: Least summed star signal, in sky noise sigmas.
- `WIDE_RANGE` costante: Data top at or under this, or over this many times 16 bit: rescaled to 16 bit
- `Wcs` classe: A solved frame's linear WCS: reference point and CD matrix, with projections both ways.
- `Wcs.scale_arcsec` metodo: Pixel scale in arcsec/px as ASTAP's cdelt2, from CD1_2 and CD2_2 only.
- `Wcs.to_pixels` metodo: Gnomonic projection to pixels counted from 0; SIP not used.
- `Wcs.to_sky` metodo: Inverse gnomonic projection: pixels counted from 0 to RA and Dec in degrees.
- `ZENITH_EXTINCTION_MAG` costante: Extinction subtracted so the correction is zero at the zenith, mag.
- `_catalogue_stars` funzione: Up to four areas, each read bright to faint until its quota of stars on the frame.
- `_centre` funzione: Centre of gravity of the lit pixels; the box shrinks until the star fills 2/9 of it.
- `_radius` funzione: Where the lit pixels per ring drop under 10% of the most: the star's radius.
- `_ring_sky` funzione: Sky around a star from the one-pixel ring just past radius rs: median, and MAD sigma at least 1.
- `_subpixel` funzione: value_subpixel: bilinear; 0 next to the border.
- `as_sixteen_bit` funzione: The image and its top as ASTAP loads it: 0..1 or far over 16 bit rescaled to 65535.
- `best_mean` funzione: get_best_mean: outside 1.5 sigma (from the MAD) out, the rest weighted by SNR.
- `calibrate` funzione: Zero point from the catalogue stars, sky from the histogram; colour on 2x2 blocks. None: no star calibrates.
- `scale_arcsec` funzione: ASTAP's cdelt2 from the matrix (new_to_old_WCS), in arcseconds: the port keeps ASTAP's axis, not `units.scale_from_cd` (Issue #141, wanted variant).
- `sky_brightness` funzione: ZP - 2.5 log10((sky - pedestal - bias) / scale^2) + extinction; nothing left: None.
- `sky_mode` funzione: get_hist and get_background: the histogram's mode from 1 to the mean, borders left out; the mean if over 1.5 times the mode.
- `smedian` funzione: ASTAP's SMedian: odd and over 3, the mean of the three middle values.
- `star_flux` funzione: HFD with the full flux (aperture 99): sky from a one pixel ring, centre of gravity, the star's radius where its lit pixels drop, flux and SNR in ADU. None: no star there.
- `superpixel` funzione: Each 2x2 block as its mean, same size and WCS; and as its maximum, for saturation. ASTAP's loop steps by one over a quarter of the frame: its intent is ported, not the slip.
- `zero_point` funzione: MZERO and the stars behind it: plot_and_measure_stars in calibration mode.

## backend/astrolog/pipeline/sqm_measure.py

- `BIAS` costante: The declared bias, ADU, of a camera at an offset
- `INSERT` costante: Writes a shot's sky brightness row: outcome, zero point, sky, bias, SQM, time taken
- `PENDING` costante: SQM_SHOTS is a constant: nothing from outside in the text
- `SqmResult` classe: What the SQM stage wrote: how many frames got a sky brightness row.
- `_BIASED_SHOTS` costante: Measured sky brightness rows of a camera at an offset, with what recomputing them needs
- `_FORGET_BIAS` costante: Drops the bias of a camera at an offset
- `_HEIRS` costante: Spellings without a bias whose siblings (same camera of the page, same offset) have one bias
- `_REWRITE_SQM` costante: Writes a shot's bias and the sky brightness computed with it
- `_WRITE_BIAS` costante: Declares the bias of a camera at an offset
- `_brightness` funzione: Colour without bias: none, up to 0.9 mag off; mono without: written, 0.03-0.18 off.
- `_measured` funzione: A shot's sky brightness row from its pixels and the catalogue: zero point, sky, bias and SQM in mag/arcsec^2, or why not (no altitude, unreadable, calibration failed).
- `_set_bias` funzione: Under the caller's transaction.
- `_wcs` funzione: The shot's solved WCS: centre, reference pixel, CD matrix.
- `declare_bias` funzione: The camera's bias at that offset; its shots' sky brightness written again, and the sites'.
- `inherit_biases` funzione: A new spelling of a camera takes the bias its siblings at that offset agree on (drivers rename, the camera stays: ADR 0048); how many did. Siblings that disagree: none, it waits.
- `sqm_root` funzione: One shot at a time, a write each. No Gaia BP catalogue in `catalogues`: all wait.

## backend/astrolog/pipeline/star_catalogue.py

- `Area` classe: One area file of an ASTAP star database: number, name and edges in degrees.
- `CODES` costante: Gaia BP catalogues in ASTAP's own order (select_star_database). v50 is Johnson V: another band.
- `DEC_EDGES` costante: Ring edges, polar caps half a ring
- `DEC_STEP` costante: Degrees per unit of a record's Dec.
- `HEADER_BYTES` costante: Size of a catalogue area file's header, bytes.
- `MAGNITUDE_RECORD` costante: RA value of a record that carries the magnitude of the stars after it.
- `MAX_FIELD_DEG` costante: Wider fields are cropped: an area beyond the next one would be missed.
- `MIN_SHARE` costante: Least share of the field a catalogue area must cover to be read.
- `RA_STEP` costante: Degrees per unit of a record's RA.
- `RING_CELLS` costante: Cells per ring from the South pole
- `RING_DEG` costante: Dec height of a ring
- `Stars` classe: Catalogue stars read from the database: RA, Dec and magnitude arrays.
- `area_of` funzione: area_and_boundaries1476: the area and how far its edges are.
- `catalogue_in` funzione: The first Gaia BP catalogue there, as ASTAP looks for it; none: None.
- `decode` funzione: One area file, bright to faint as stored. Records of 5 or 6 bytes; colour, 6th, unread.
- `find_areas` funzione: Up to four areas under the field's corners, each with its share of the field.
- `read_area` funzione: The stars of one catalogue area file (`<code>_<area>.1476`) in the catalogue folder.
- `window` funzione: readdatabase1476's square: |dRA| cos(Dec0) and |dDec| under half the field.

## backend/astrolog/pipeline/stars.py

- `APERTURE_FWHM` costante: Aperture radius in estimated FWHM: a Moffat beta 2.5 holds 99% of its flux there.
- `Across` classe: What every frame with a sky has, stars or not (field.py).
- `DEBLEND_LEVELS` costante: Its thresholds still build a tree, and a frame-wide faint web overflows it: one, no tree.
- `Estimates` classe: Noise and PSF signal Image Analysis reads; a colour frame's from Debayer, per CFA channel off the raw data (ImageAnalysis par. 2.1.4-2.1.5).
- `GRID` costante: Stars spread over the field, not the brightest: a 3x3 grid, 60 a cell, across the flux ranking.
- `MIN_AXIS_RATIO` costante: Least minor-to-major axis ratio for a star to count in the HFD; the shape and inspection use the others too.
- `Measured` classe: A frame's star measures: counts, median HFD, background, noise, shape and inspection.
- `NO_DEBLENDING` costante: sep deblend contrast that turns deblending off
- `PER_CELL` costante: Stars taken per grid cell.
- `RADII` costante: radii sampled per star; half flux interpolated between two
- `ROOM_FWHM` costante: Distance a star keeps from the edge and from neighbours, in FWHM.
- `SATURATED_SHARE` costante: Share of saturation a kept star's peak stays under.
- `SUBPIX` costante: Subpixel samples per pixel side in the aperture sums.
- `THRESHOLD_SIGMA` costante: Star detection threshold, in noise sigmas over the sky
- `TooFewStars` classe: A frame with too few stars kept for an HFD: counts, background, noise and shape only.
- `_SepStars` classe: sep's stars on the sky, for the HFD and the shape.
- `_Sky` classe: sep's sky and the images on it; the structure map's noise.
- `_alone` funzione: No other detection within `room` of each candidate. Neighbours from a strip sorted on x: memory linear in the detections, not a table of every pair (dense fields hold 20k+).
- `_by_channel` funzione: The three channels' estimates side by side, mid-ranged.
- `_channel_stars` funzione: A channel's MRS noise, stars, M* N* and scales; M* N* and scales beside the stars.
- `_channels` funzione: R, G, B planes at half resolution, a channel's samples averaged per 2x2 quad (Debayer's channels: noise 1.000, flux 0.99-1.01 of its properties, sonde 26.56).
- `_estimates` funzione: One channel's plane as the mono chain measures it: MRS noise, stars fitted, M* N*, scales; all but the fits in a process, off the measured plane's GIL.
- `_first_pass` funzione: sep's sky map of the raw frame: background, global level, the residual and its 3x3 median copy, and the structure noise floored at NOISE_FLOOR_ADU.
- `_flux` funzione: PSF SNR, PSFFlux, PSFTotalMeanFlux, PSFCount, PSFSignalWeight, MStar, NStar from the estimates; `stars` the measured plane's, MIN_STARS.
- `_found` funzione: Detections on the filtered copy: hot pixels gone, stars kept (ADR 0022, point 8). No deblending: it hands contested pixels out at random, and the same frame measured otherwise.
- `_found_aside` funzione: _found in a process: sep holds the GIL, and the structures beside it would wait.
- `_hfd` funzione: HFD of each of `keep` on the raw residual less the ring median on the filtered copy. No segment mask: a masked nebula empties the ring (Rosette).
- `_kept` funzione: Indices of stars fit to measure: whole, unsaturated, alone, off the edge.
- `_ladder` funzione: Each fitted star's aperture flux; saturated, its structure's highest pixel at SATURATED_SHARE of the plane's (ImageAnalysis par. 2.1.7).
- `_mid_range` funzione: ImageAnalysis par. 2.1: each estimate (min + max) / 2 over the channels; a channel with no fit or no M*, none. PSFCount half up, as his (2079.5 -> 2080, sonde 26.56).
- `_peaks` funzione: Highest raw pixel near each centre: a clipped core stays flat at the ceiling.
- `_pixel_values` funzione: ImageAnalysis Median, Sigma, Entropy of the measured plane; NoiseRatio, SNR from the estimates.
- `_round` funzione: Round enough for the HFD; the shape takes them all, else a trailed frame has none.
- `_sep_stars` funzione: Stars found on the median copy: noise, objects, the usable ones, HFDs of the round ones spread over the field, and the field inspection from the usable ones.
- `_sigma` funzione: Noise sigma of the sky residual from its MAD, as for a normal.
- `_sky_field` funzione: ImageAnalysis Gradient, RowBanding, ColumnBanding on the measured plane's `valid` pixels, in units of the noise written.
- `_spread` funzione: At most PER_CELL kept stars per grid cell, evenly along the cell's flux ranking.
- `_star_field` funzione: FWHMTilt, FWHMCurvature, ElongationAngle, ElongationCoherence on the shape's fits.
- `_stars` funzione: Image Analysis's stars on the MRS noise, fitted on the plane with its sky (the sampling region's median needs the level, psf_fit.py); Trails off them.
- `measure_frame` funzione: `pattern`: Bayer matrix, VNG intensity as WBPP; None mono. `saturation`: full scale, the ceiling (ADR 0041), debayer clips there. `pedestal`: DN, off the median only (eq. 8).

## backend/astrolog/pipeline/timeouts.py

- `FLOOR_S` costante: least learnt time limit, seconds
- `LEVEL` costante: one-sided level of the time bound
- `MIN_SOLVED` costante: fewest successes before a limit is learnt
- `Mode` classe: How ASTAP is launched, each with its own learnt time limit: with a position hint, or blind.
- `RECENT` costante: latest successes only: a new ASTAP or catalogue moves the times
- `_FAILED_BLIND` costante: Longest blind launch, seconds, that found no solution on this machine
- `_SOLVED` costante: the launch that decided is blind when it had no pointing: step blind, or no hint at all
- `_t_cdf` funzione: P(T <= t) for t >= 0: (1 + A(t|df)) / 2, A as the finite sums of A&S 26.7.3 and 26.7.4.
- `_t_quantile` funzione: `t_quantile` computed: bisection on the CDF, cached per level and degrees of freedom.
- `limit_of` funzione: Too few successes: the default. Else the bound, never under the floor, never over the slowest blind search that found nothing here.
- `limits` funzione: Read once per pass, by the pass that launches. No machine name: nothing matches.
- `prediction_limit` funzione: Upper bound for one more launch: mean + t(n-1) s sqrt(1 + 1/n) on the logs ; times are lognormal (ADR 0039).
- `t_quantile` funzione: One-sided Student t quantile, by bisection on the exact CDF .

## backend/astrolog/pipeline/trails.py

- `ANGLE_STEP_DEG` costante: Hough transform angle step, degrees.
- `BINNED_SIDE` costante: Target largest side of the binned frame trails are searched on, in pixels
- `BRIGHT_SCALE` costante: Star mask disk scale for the brightest stars.
- `BRIGHT_SHARE` costante: Disks proportional to the stars, three times larger for the brightest 2% (spikes).
- `BinnedSky` classe: The binned copy with its tile background off: all the count needs but the stars.
- `CHORD_SHAPES` costante: frame shapes whose chords stay kept, 17 MB each at 26 MP
- `EXAMINED_REACH` costante: degrees, px: one candidate's neighbours are not examined again
- `FINE_ANGLE_DEG` costante: refinement steps over one Hough step each way
- `FINE_SHIFT_PX` costante: over 1.5 binned px each way
- `FLAGGED_SHARE` costante: Least share of flagged samples along a trail run.
- `FLAG_SIGMA` costante: A binned pixel is flagged this many sky sigmas over the background
- `INVALID_REACH` costante: Binned pixels this near an invalid one are unusable too
- `MAX_CANDIDATES` costante: examined, accepted or not
- `MAX_TRAILS` costante: Most trails accepted on one frame.
- `NEAR_PX` costante: Distance from a line within which a flagged pixel votes for it, binned px.
- `PEAK_SIGMA` costante: Least rise of a trail's profile peak over each side, in sky sigmas.
- `REMOVED_PX` costante: an accepted trail's flagged pixels this near go
- `RUN_SIDE_SHARE` costante: Shortest trail run, as a share of the binned frame's smaller side.
- `RUN_WINDOW` costante: Share over a sliding window: one over the whole run grows it twice its length on noise flags.
- `SHOULDERS` costante: Offsets across a trail where its shoulders are read, binned px.
- `SIDES` costante: a side: the mean profile from 4 to 6 binned px away
- `STAR_PAD` costante: binned px past half the structure box's larger side
- `STRADDLE_PX` costante: Offset each side of a line sampled for a straddling flagged pixel, binned px.
- `TILE_PX` costante: Background tile side, in binned pixels
- `_EIGHT` costante: 3x3 ones kernel: a flagged pixel plus its eight neighbours, diagonals included; over 1 means not alone.
- `_Frame` classe: A frame prepared for the trail search: binned residual, flagged and open pixels, noise, run length.
- `_Hough` classe: Votes of the flagged pixels per (angle, distance), summed over distance +-NEAR_PX, and how many a line of the flagged density would get.
- `_Hough.__init__` metodo: Votes the flagged pixels into the line space and sets the votes a chance line would get.
- `_Hough._score` metodo: (n - e) / sqrt(e), Poisson on the expected count; -inf where no run can pass.
- `_Hough._votes` metodo: Votes per angle and distance of the given pixels, each summed over its NEAR_PX neighbours.
- `_Hough.best` metodo: The most significant line not examined yet; None: none could pass.
- `_Hough.examined` metodo: Neighbours of a candidate are the same line; across 0 / 180 degrees distance flips.
- `_Hough.remove` metodo: An accepted trail's votes out; what was examined stays examined.
- `_Line` classe: A straight line in the binned frame: the angle of its normal and its distance from the origin.
- `_accepted` funzione: Whether a candidate line is a trail: a long enough flagged run, thin across.
- `_background` funzione: Tile medians, bilinear between the tile centres, flat past the outer ones.
- `_binned` funzione: Means of factor x factor blocks; usable: every sample valid, 3 binned px from any not.
- `_chord` funzione: Length of x cos a + y sin a = distance inside [0, cols - 1] x [0, rows - 1].
- `_chords` funzione: _chord on every Hough line of a shape: the same for every frame of it, kept, read only.
- `_count` funzione: Trails in the frame: Hough candidates best first, refined and tested, each accepted one's pixels removed; at most MAX_TRAILS out of MAX_CANDIDATES.
- `_lines` funzione: The Hough's normal angles, and the offset and count of its distances, for a frame's shape.
- `_refined` funzione: The angle and distance with the most flagged pixels within NEAR_PX; ties: the nearest.
- `_run` funzione: Positions along the line of the longest run, open samples only; None: under min_run.
- `_star_mask` funzione: Disks of half the box's larger side plus STAR_PAD, BRIGHT_SCALE times the brightest.
- `_thin` funzione: Mean profile across the run: peak on the line PEAK_SIGMA over both sides, the shoulders nearer their side than the peak.
- `binned_sky` funzione: trails' first half, before the stars; None: nothing usable, or a flat sky (no trail).
- `counted` funzione: trails' second half: the stars masked, the trails counted.
- `trails` funzione: Count on a binned copy: tile background off, pixels over 2 sigma flagged off the stars, Hough candidates by significance, accepted on a long run and a thin profile.

## backend/astrolog/pipeline/transparency.py

- `Extinction` classe: One frame's extinction: relative to the series, and from clouds after Bouguer's law.
- `MAG` costante: Magnitudes per decade of flux.
- `MAX_SATURATED` costante: The median holds the same stars while under 40% of its window saturate.
- `MIN_FIT_FRAMES` costante: Fewest frames with an air mass for the extinction fit.
- `MIN_SPAN` costante: Least air mass range for a fitted slope; narrower, only the constant is fitted.
- `SATURATED_SHARE` costante: Saturated: peak at 3/4 of the frame's highest pixel or more.
- `SeriesFrame` classe: One frame of a transparency series: its flux ladder, exposure and air mass.
- `Transparency` classe: A series' transparency: the window used, the extinction coefficient and each frame's extinction.
- `WIDTH` costante: Windows of 50 consecutive ranks by decreasing flux, from STARTS.
- `_bouguer` funzione: Delta m = a + k X on the frames with both, residuals the clouds (eq. 31).
- `brightness_ladder` funzione: Per star its flux (NaN or <= 0: no rank) and saturation. The windows the frame holds, each the median log10 flux, saturated stars over every other of their window.
- `transparency` funzione: ImageAnalysis eq. 30-31: one window for the series, the one most frames have, the brightest on a tie; fluxes per second when every frame has its exposure.

## backend/astrolog/pipeline/values.py

- `COLDEST_C` costante: below it: broken value
- `SQLITE_MAX` costante: Range of an integer SQLite can store.
- `SQLITE_MIN` costante: Range of an integer SQLite can store.
- `_without_float32_tail` funzione: Driver float32 printed at 15 digits (DBL_DIG): 3.75999999046326 is 3.76. Only when number is that float32; true double untouched.
- `as_celsius` funzione: A header temperature in degrees C; None when not a number or below absolute zero.
- `as_count` funzione: Past SQLite INTEGER (64 bit): unknown, else whole scan fails.
- `as_name` funzione: Stripped, no control character (Unicode Cc: NUL, tab), one visible at least (not format Cf, not separator Z*: zero-width space, BOM): else broken value.
- `as_number` funzione: bool is an int to Python: `T` is not 1. float32 tail cut (_without_float32_tail).
- `as_percent` funzione: ASCOM ObservingConditions: 0.0 - 100.0.
- `as_positive` funzione: 0.0 and 0 too: unknown.
- `frame_size` funzione: (width, height) as written. Compressed: ZNAXISn (FITS 4.0 sec. 10).

## backend/astrolog/pipeline/walk.py

- `EntryKind` classe: What walk does with listing entry.
- `FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS` costante: Windows attribute of a file whose data downloads when read.
- `FILE_ATTRIBUTE_RECALL_ON_OPEN` costante: Online-only placeholder downloads when opened. Windows, *File Attribute Constants* (Microsoft): RECALL_ON_OPEN shows only in listing: flag read from it, not from separate stat.
- `FITS_EXTENSION_RE` costante: SBIG convention extensions, plus tile-compressed `.fz` (fpack)
- `ICLOUD_STUB_RE` costante: Before macOS Sonoma iCloud left hidden `.Name.fits.icloud` stub, no flag (The Eclectic Light Company, *How iCloud Drive works in macOS Sonoma*): matched by name on any system.
- `LONG_PATH_THRESHOLD` costante: under MAX_PATH 260 (Microsoft)
- `PLATFORM` costante: Tests set it to exercise every branch on any machine.
- `SERVICE_FOLDERS` costante: Bins and snapshots that carry no dot nor attribute (NAS over Docker, Windows disk on Linux): by documented name, owner's exception to ADR 0031. Bin holds deleted frames, snapshot copies.
- `SF_DATALESS` costante: Mac, in `st_flags`
- `Walk` classe: What walk saw: FITS on disk and what it left out, each sorted. `unreachable`: folders not opening, links with target gone (file or folder: unknowable).
- `_NOT_ON_DISK` costante: Per system: stat field, bits meaning "not on disk". Linux has none.
- `_PACKED` costante: `.fits.gz` names its content too
- `_apple_double` funzione: `._M42.fits` twin macOS writes beside each file on stick or NAS: Finder metadata, not FITS. Without this, every frame passed through a Mac counts unread.
- `_dangling` funzione: Symlink with target gone (unplugged disk): `is_dir` False (Python, `os.DirEntry.is_dir`); junction still True, fails at `scandir`.
- `_extension` funzione: A file's extension casefolded, both parts for a packed one (`.fits.gz`).
- `_hidden` funzione: Trash, service folders, hidden files: out on all three systems; trash holds frames user DELETED. Property first; NAS ones by documented name. Root user picks never passes here.
- `_kind` funzione: Linked folder (symlink, Windows junction) walked too, after real ones: `is_dir` follows it. Entry not answering: looked at as file.
- `_list_folder` funzione: Sorts one folder's entries into `result`; returns subfolders and linked ones to walk.
- `_online_only` funzione: Flag comes with listing (free on Windows, lstat on Mac); system without one: not asked. Unreadable flag: on disk.
- `absolute` funzione: abspath (GetFullPathName) strips trailing dots and spaces: there normpath keeps them.
- `long_path` funzione: Network folder needs `\\?\UNC\server\share\...`, not `\\?\\\server\share`; with prefix, forward slashes aren't separators (Windows, *Maximum Path Length Limitation*).
- `plain` funzione: Undoes long_path: `\\?\UNC\srv` is `\\srv` (Maximum Path Length).
- `real_key` funzione: A path's comparison key on this disk: links resolved, case folded by os.path.normcase (Windows only); roots._keys folds the rest.
- `relative` funzione: Walk builds every path from root: cut it, `/` between. relpath strips a trailing dot.
- `subfolders` funzione: The subfolders the walk enters, links too, sorted; a folder that does not open raises.
- `trailing_dot_or_space` funzione: 'night.' made on Mac or Linux: Win32 strips the dot and opens 'night' (Naming Files).
- `walk_dir` funzione: Missing root: nothing found. Folder reached again via link: walked once, real path first, links by name. Past `deadline` (`time.monotonic`) folders not seen go in `unvisited`.

## backend/astrolog/place.py

- `CoordsSource` classe: Where the site's coordinates come from, said beside them (tavola v82, Impostazioni).
- `ELEVATION_URL` costante: Elevation: Copernicus 90 m terrain model, free, no key, to be credited. Sky: World Atlas artificial zenith brightness, free personal key (500 requests a day), to be credited.
- `ElevationSource` classe: Where a site's elevation came from: written by the user or asked to the service.
- `Located` classe: Anything with coordinates: a site, or a candidate place.
- `Located.latitude` metodo: The latitude in degrees, or None when unknown.
- `Located.longitude` metodo: The longitude in degrees, or None when unknown.
- `Place` classe: A place found by name: a candidate, not a site.
- `SEARCH_MIN_INTERVAL_S` costante: The search service's policy allows one request a second: a condition of the service, so it holds for every caller, not only the route.
- `SEARCH_URL` costante: places by name, OpenStreetMap
- `SKY_URL` costante: artificial sky brightness at a point
- `SkyKeyCheck` classe: The answer of a sky brightness key check: ok, refused, unreachable, bad answer, spent today.
- `SkySource` classe: How a site's sky brightness is known: SQM written by the user, the light-pollution service, the Bortle class chosen, or the measure on the frames adopted.
- `_KEY_PROBE` costante: Any point answers a number with a good key; this one is not a user's place.
- `_KM_PER_DEGREE` costante: A degree of arc on the mean-radius Earth, not a measure of the place.
- `_ZONES` costante: known time zone names, read on first use
- `_ask` funzione: A service's answer through the given call or the module's; None when it fails.
- `_bare_number` funzione: The service answers a bare number: anything else is a fault.
- `_sky_point_url` funzione: Query of the World Atlas 2015 sky brightness at a `lon,lat` point, with the user's key.
- `_wait_turn` funzione: Clock and wait come from outside: a test must not stop a second to prove a rule.
- `by_distance` funzione: Sorted on the true distance: rounded ones would tie two near sites, and comparing the rows on a tie would raise instead of sorting. Sites without coordinates stay out.
- `check_sky_key` funzione: One request of the day's 500. A bad key gets a 200 with a sentence, not a number ("Invalid authentication.").
- `coordinates_key` funzione: Two decimals, about a kilometre: the same scale as the same-place tolerance. Two frames either side of a boundary become two questions instead of one; nothing is lost.
- `distance_km` funzione: The flat formula: it decides whether two coordinates are the same place, and at those distances it differs from the spherical one by metres.
- `elevation_from` funzione: Never an elevation without its source: an old number left on new coordinates would be indistinguishable from a measure.
- `elevation_of` funzione: Terrain elevation of a point from the elevation service, metres; None when unknown.
- `search` funzione: Empty when nothing is found or the service is silent: the manual way stays open.
- `sky_of` funzione: In order of trust: the measure is a fact; the chosen class beats the service because who chooses it is looking at that sky, while the service looks at a 2015 map.
- `sky_sqm_of` funzione: Without a key nothing is asked: the app works anyway, the sky is measured or chosen.
- `timezone_of` funzione: From the real boundaries, offline, so it works at a dark site without network.
- `timezone_of_frame` funzione: The header coordinates' zone, or home's (`None`, i.e. UTC, without a home).
- `utc_offset_minutes` funzione: The zone's offset on that day: summer time moves it, so it is never a column.
- `valid_timezone` funzione: Looked up in the list, not opened: "Europe" (a folder of the zone database) and a made-up name fail with different exceptions, and a guard chasing them gets them wrong.

## backend/astrolog/robust.py

- `BIWEIGHT_C` costante: Biweight: values over 6 MAD from the centre weigh nothing, at most 20 steps.
- `BIWEIGHT_FIT_C` costante: Biweight regression: residuals over this many sigmas (MAD) weigh nothing; 95% efficient.
- `BIWEIGHT_FIT_ITERATIONS` costante: a fit still moving stops there
- `BIWEIGHT_ITERATIONS` costante: Most steps of the biweight location.
- `BIWEIGHT_TOLERANCE` costante: Biweight stops when its estimate moves less than this, relative (MADs for the location).
- `Bounds` classe: A relative bound: the median, its Qn and the low and high limits around it.
- `CHAUVENET_EXPECTED` costante: Robust Chauvenet, two-sided: median and 68.3-percentile deviation, then mean and standard deviation; a value goes when N P(>|z|) < 0.5.
- `CHAUVENET_MIN` costante: Under this many values nothing is rejected: the factors run away (N = 2: 6.5).
- `DEVIATION_PERCENTILE` costante: Share of absolute deviations whose largest is the median stage's sigma.
- `EVEN_TERMS` costante: Over 12, the polynomial p of the small-sample factor for even n.
- `EXACT_FIT` costante: a thousand times double precision's 2.2e-16
- `MEAN_CORRECTION` costante: Correction factors (a, b) of the mean-standard deviation stage.
- `MEDIAN_CORRECTION` costante: Correction factors (1 - a N^-b)^-1: Median-Technique 1, then Mean-Standard Deviation.
- `MIN_VALUES` costante: Fewest values for a relative bound.
- `ODD_TERMS` costante: Over 12, 1/(1 + p(1/n)/n)
- `QN_CONSTANT` costante: 1/(sqrt 2 Phi^-1(5/8)), 6 digits; 2.2219 of the first papers is a typo (robustbase Qn.Rd)
- `RELATIVE_QN` costante: Half-width of the relative bounds around the median, in Qn.
- `SMALL_SAMPLE` costante: Small-sample factors for n = 2..12, the ones that go with 2.21914; n = 2 is sqrt(pi)/2/2.21914
- `SN_HALVINGS` costante: bisection steps for each inner median, past double precision
- `SN_OUTER` costante: Sn's outer median over this many evenly spaced order statistics: 1e-5 of his on 13 M values.
- `WINDOW_PER_VALUE` costante: pairs left per value when the bisection stops and picks among them
- `_count` funzione: Pairs of the sorted x whose difference is at most `gap`.
- `_deviation_683` funzione: The 68.3-percentile of the absolute deviations: Maples' robust sigma, technique 1.
- `_kth_gap` funzione: k-th smallest |x_i - x_j| without the n^2 matrix: bisection on the value, then a pick.
- `_median_stage` funzione: The median stage on the values sorted (ties by index): the farthest from the median is an end of what is kept, so the kept are a run, its median and 68.3% deviation read off it.
- `_pair_spans` funzione: Per value of the sorted x, where its pairs with a difference up to `gap` start and end.
- `_pick` funzione: The rank-th smallest difference among the pairs over `low` and up to `high`.
- `_standard_deviation` funzione: Sample standard deviation from deviations off the mean, n - 1 in the denominator.
- `biweight_fit` funzione: Tukey's biweight from least squares, sigma median |residual| (Holland & Welsch 1977; IA eq. 13, 26). `upper`: only residuals over it weigh less, MAD scale (par. 2.1.7).
- `biweight_location` funzione: Tukey's biweight from the median, weights (1 - u^2)^2 with u the distance over BIWEIGHT_C MADs, until it moves less than BIWEIGHT_TOLERANCE MAD or BIWEIGHT_ITERATIONS; None if empty.
- `qn` funzione: Qn = d c_n {|x_i - x_j|; i < j}_(k), k = C(h, 2), h = n // 2 + 1; None under two values.
- `relative_bounds` funzione: Median +- 2.5 Qn (ADR 0039); None, the bound silent, under 10 values or at Qn zero (half the pairs tied: the bound would be the median itself).
- `robust_chauvenet` funzione: Which values stay: one rejected per pass, the farthest, each stage until none goes; the factors' table for N <= 100 is not in the text, the N > 100 law serves there too.
- `small_sample_factor` funzione: c_n of robustbase, so that Qn of a normal sample is sigma on average at every n.
- `sn` funzione: Sn = lomed_i himed_j |x_i - x_j|, no consistency factor (Rousseeuw & Croux 1993, eq. 2.1); the inner median exact over all n, the outer over SN_OUTER order statistics. None if empty.
- `winsorized` funzione: Rejected values replaced with the nearest kept one (ImageWeighting par. 2.2.1).

## backend/astrolog/selection/aside.py

- `SetAside` classe: How a frame is set aside by the app: moved to the discard folder, or deleted.
- `_ASIDE` costante: frames out, and how
- `_MARK` costante: Deleted until a file of the frame comes back after (restored from the trash: its move row says where it is). Moved while a file went there and no present one is anywhere else.
- `mark` funzione: Caller's transaction. True: a frame left the hours, came back, or turned moved <-> deleted (a deleted one leaves the Misure's medians too, #141).

## backend/astrolog/selection/disk.py

- `DiskError` classe: Raised when a file move on the disk fails; carries the failure's reason.
- `DiskError.__init__` metodo: Keeps the failure, its code as the message.
- `Failure` classe: Why a file move on the disk failed: a file in the way, other disk, read only, in use, gone.
- `_NO_LINKS` costante: a disk without hard links (FAT, exFAT, some shares): the move falls back to a rename
- `_POSIX` costante: POSIX errno of a failed move, as the failure the page says.
- `_WINDOWS` costante: access denied 5, not same device 17, write protect 19, sharing violation 32, lock violation 33
- `_move_no_replace` funzione: Moves a file without ever replacing an existing target: rename on Windows, else hard link then unlink, or rename where the disk has no links.
- `failure_of` funzione: The reason a disk operation failed, from its Windows error or errno; `failed` if unknown.
- `move` funzione: Raises DiskError. The target's folders are made; nothing is ever overwritten.
- `prune` funzione: Empty folders from `folder` up, `stop` included; a full one or `stop`'s parent halts.

## backend/astrolog/selection/files.py

- `FOLDER` costante: <radice>/scartate/<same path>: WBPP's "+ Directory" goes down into it
- `Outcome` classe: `done`: frames all of whose files went; `failed`: the first reason of each other one.
- `Plan` classe: What Elimina would delete: the confirmation's frames, bytes, folders, trash per root.
- `Refusal` classe: Why a file gesture refuses a frame: not a light of the selection, or not in the discard folder.
- `TrashChangedError` classe: The trash of a root is not the one the user confirmed: nothing was deleted.
- `TrashChangedError.__init__` metodo: Keeps the deletion plan just recomputed, each root's trash as it is now, to ask again.
- `_DELETED` costante: Records a frame deleted from disk, at the latest scan, to the trash or for good.
- `_FILES` costante: A frame's present files: root, path, size, and where Riporta takes each back if moved.
- `_File` classe: A frame's file on the disk: its root, relative path, size and where it was before a move.
- `_File.path` metodo: The file's full path: root and relative path joined.
- `_GONE` costante: A deleted file's row marked gone, as of the last scan.
- `_IN_SELECTION` costante: Whether a frame is in the applied selection, not only in a draft.
- `_MOVED` costante: A file's new path in its root.
- `_MOVE_DROPPED` costante: Forgets a move undone.
- `_MOVE_KEPT` costante: Records a move to "scartate".
- `_SET_ASIDE` costante: A frame's set-aside state.
- `_bring_one_back` funzione: Moves one file back where it was; its move row goes, empty "scartate" folders are pruned.
- `_delete_one` funzione: The row is gone at once: Riprova skips it, and one put back from the bin is new to a scan.
- `_detached` funzione: Whether the file's root folder is missing: its disk is unplugged or unreachable.
- `_files` funzione: A frame's files present on the disk, with their root and where they were before a move.
- `_frame` funzione: Each file in turn; the first failure stops the frame, the files gone stay gone.
- `_in_selection` funzione: Whether the frame is in the applied selection (not only in a draft).
- `_move_one_out` funzione: Moves one file into "scartate" on its root; its row takes the new path, the move is kept.
- `_rewrite` funzione: After a gesture on the files: set-aside marks and selection groups written again.
- `_set_aside` funzione: Whether a frame is set aside (`moved`, `deleted`); None if not, or no such frame.
- `bring_back` funzione: Riporta indietro: the path backwards; a vanished folder is made again.
- `delete` funzione: Raises TrashChangedError when a root's trash is not the confirmed one: ask again.
- `deletion_plan` funzione: Only frames in "scartate"; the others are not in it. Asks each root's disk.
- `move_out` funzione: Every present file of each frame to `<root>/scartate/<same path>`, on its own root.

## backend/astrolog/selection/formula.py

- `Expression` classe: A formula that reads: `evaluate` says True (goes), False (stays) or None (no say).
- `Expression.evaluate` metodo: Runs the formula on one frame's values: True goes, False stays, None no say.
- `ExpressionError` classe: A formula that does not read: the problem and the word or sign it is about.
- `ExpressionError.__init__` metodo: Keeps the problem and the word it was found at.
- `GroupStat` classe: Group statistic after `_`: dispersion is Qn (ADR 0039), `_mad` its old name.
- `MAX_DEPTH` costante: parentheses or minus signs one inside the other; Python's stack holds ~90
- `Measure` classe: Frame measures the formula reads; columns live in selection.measures.
- `NAMES` costante: Italian names and SubframeSelector names, lower case, as the board reads them (v63 2.1).
- `Problem` classe: Why a formula does not read; the page says it with the board's words.
- `SUFFIXES` costante: Suffixes after `_` naming a group statistic, as the user types them.
- `_COMPARE` costante: glifo-ok: the board's signs
- `_DIGRAPHS` costante: glifo-ok: the board's signs
- `_NUMBER` costante: a number, decimal point or comma
- `_Node` classe: A number (`num`) or a comparison (`test`), never both.
- `_ONE_CHAR` costante: glifo-ok: the board's signs
- `_PRODUCT` costante: Operators of the two precedence levels: product binds tighter.
- `_Parser` classe: Recursive descent, the board's order: o < e < compare < + - < * / < unary minus.
- `_Parser.__init__` metodo: Starts at the first token, with no measure used yet.
- `_Parser._atom` metodo: Parses a number, a measure or a bracketed formula; raises when the text ends or a token is wrong.
- `_Parser._binary` metodo: Parses a left-to-right chain of operands joined by the given arithmetic operators.
- `_Parser._both` metodo: Parses comparisons joined by "e" (and).
- `_Parser._comparison` metodo: Parses a sum, compared with a second one when a comparison operator follows.
- `_Parser._is` metodo: Whether the current token is this operator.
- `_Parser._joined` metodo: Parses operands joined by a logic word; raises when one side is not a comparison.
- `_Parser._op` metodo: The operator under the cursor, None at the end or on a number or measure.
- `_Parser._product` metodo: Parses factors joined by multiplication or division.
- `_Parser._sum` metodo: Parses terms joined by addition or subtraction.
- `_Parser._unary` metodo: Parses a minus sign before an atom, any number of times.
- `_Parser.either` metodo: Parses the whole formula: alternatives joined by "o" (or), the lowest precedence.
- `_SIGNS` costante: glifo-ok: the board's signs
- `_SUM` costante: Operators of the two precedence levels: product binds tighter.
- `_Token` classe: One token of a formula: an operator, a number, or a measure with its group statistic.
- `_WORD` costante: glifo-ok: accented letters of Italian words
- `_arith` funzione: Sum, difference, product or quotient of two terms; None if a term is missing or on x/0.
- `_check_depth` funzione: The parser's nesting counted on the tokens before any recursion: the verdict never spends the stack, whatever wraps each call (mutmut, a debugger).
- `_compare` funzione: Comparison of two terms (less, greater, or equal-to variants); None on a missing term.
- `_logic` funzione: `e` (and) or `o` (or) of two comparisons; None when either has no say.
- `_measure` funzione: A measure term: the frame's value, or its group's statistic, as the lookup gives it.
- `_negate` funzione: Unary minus of a term; None stays None.
- `_number` funzione: A comparison where a number goes: one comparison at a time (the board's message).
- `_tokens` funzione: The formula split into signs, numbers and words; an unknown sign is an ExpressionError.
- `_word_token` funzione: A formula word as a token: `e`/`o` (and/or), or a measure with its group statistic.
- `parse` funzione: Read a formula or raise ExpressionError with the board's problem.

## backend/astrolog/selection/gestures.py

- `CHOICE_FIELD` costante: declaration field of a frame's Scarta/Tieni by hand
- `Choice` classe: A frame's choice by hand in the selection: discard or keep.
- `Draft` classe: A group's draft of the selection: its rules and the formula text with its switch.
- `_APPLIED_EXPRESSION_GOES` costante: On Applica: the applied formula is deleted when the draft has one.
- `_APPLIED_RULES_GO` costante: On Applica: the applied rules of the measures the draft names are deleted.
- `_DRAFT_EXPRESSION` costante: Inserts a group's draft formula: group keys, text, on/off.
- `_DRAFT_RULE` costante: Inserts a group's draft rule: group keys, measure, on/off, kind, comparison, amount.
- `_FINGERPRINT` costante: Fingerprint (header identity) of a frame in the applied selection: the key its Scarta/Tieni is declared on.
- `_WHERE` costante: SQL condition: one group's rows
- `_drop` funzione: Deletes a group's draft rows, or its applied rows, from the tables given.
- `apply` funzione: The draft becomes the group's rows; the rows it does not name stay.
- `key_text` funzione: A group's keys as the page's key: a JSON array, accents kept; `keys_of` reads it back.
- `keys_of` funzione: The page's key: a JSON array of the three; None when it does not read.
- `save_draft` funzione: Replaces the group's draft; raises ExpressionError for a formula that does not read.
- `set_choice` funzione: False when the frame is not in the selection; None takes the hand back.

## backend/astrolog/selection/hours.py

- `rewrite` funzione: After the caller's transaction: each writer takes its own, as `group` does at its end.

## backend/astrolog/selection/preview_read.py

- `COLUMNS` costante: Columns `of` reads, for a query that joins pipeline_previews AS pv, selection_references AS sr and the frame's card file AS pf.
- `JOINS` costante: Joins of a frame (`f`) to its preview row and its group's reference curve, for `COLUMNS`.
- `PreviewReason` classe: Why a frame has no preview: compressed, colour matrix not RGB, unsupported, unreadable, gone.
- `PreviewState` classe: Whether a frame's preview is ready, will be written next round, or never.
- `_REASONS` costante: a preview outcome that will never be written, as the reason the page says
- `_never` funzione: A preview that will never come: state and "same for all" none, with the reason.
- `of` funzione: {state, reason, same}: `same` is ready only when the "same for all" picture is on the curve rewrite chose for the frame's group. A dict, not a sqlite3.Row: exact key names.

## backend/astrolog/selection/read.py

- `AIRMASS` costante: chart only, beside the rows' measures
- `CHART` costante: the chart's measures: the board's rows and the two sizes
- `GroupRow` classe: A selection group's row with its setup's title, for the group list.
- `GroupRow.keys` metodo: The group's rig, filter and group keys.
- `GroupRow.summary` metodo: The group as the page shows it: object, setup, filter, exposure, camera settings and counts.
- `SKY_BRIGHTNESS` costante: chart only, beside the rows' measures
- `_BOUNDS` costante: A group's written bounds per measure, applied or draft.
- `_BY_ID` costante: Selection groups in creation order.
- `_DISCARDS` costante: Per rule, how many frames of a group its verdicts take, those at the limit left out.
- `_FRAMES` costante: A group's frames, applied and draft rows, in shooting order: state, night, file, preview.
- `_GROUPS` costante: Selection groups with object names, filter name and frames discarded by the rules.
- `_IN_NIGHTS` costante: Condition on `_GROUPS`: groups with a selection frame in the given night dates.
- `_ONE_GROUP` costante: One selection group by its setup, filter and group keys.
- `_STATS` costante: A group's statistics per measure, as `rewrite` wrote them.
- `_VERDICTS` costante: Every verdict on a group's frames, applied and draft: rule, at limit, value and bound.
- `_rule` funzione: A rule row for the page: measure, on/off, kind, comparison, amount, where it comes from.
- `_values` funzione: A frame's chart values: the known measures, airmass and sky brightness.
- `discards` funzione: Per row and for the formula, the frames it takes: the verdict rows already written (the draft's when there is one), counted, not judged.
- `expression` funzione: The formula holding for the group: its draft's if it has one, else its own applied one, else the setup's; None if none.
- `frames` funzione: Each frame with its state, the draft's beside, why, and the written measures.
- `group` funzione: One selection group by its three keys, with its setup's title; None if not there.
- `groups` funzione: Every group, or the ones with a frame in the given nights (evening dates).
- `rules` funzione: The rows in the board's order, the draft's when there is one, with their written bound: rewrite writes one for every row, off ones too.
- `stats` funzione: The group's written statistics per measure: median, dispersion, min, max, count.

## backend/astrolog/selection/reference.py

- `_COLUMNS` costante: columns of `selection_references`
- `_chosen` funzione: `held` while within one Qn of the median (none under MIN_VALUES: the nearest), else the nearest, the lower id on a tie.
- `_held` funzione: The reference most of the group's frames had before; None if none had one.
- `rows_for` funzione: (frame_id, reference_id, curve) for each frame with a preview of a group that has a reference; read before the table is written again.
- `write` funzione: Replaces every frame's "same for all" reference and curve with the rows given.

## backend/astrolog/selection/rewrite.py

- `DISCARD_STATES` costante: to discard: rows, formula or hand
- `EXPRESSION_RULE` costante: the `rule` of a verdict the user's formula gives
- `Stats` classe: One measure's statistics in a group: median, Qn dispersion, minimum, maximum and count.
- `_BOUNDS` costante: Columns of `selection_bounds`: each row's bound in a group, or why it is silent.
- `_Bound` classe: A row's bound in a group; None with why it is silent.
- `_FRAMES` costante: Columns of `selection_frames`: each frame's state in its group, applied and draft.
- `_GROUPS` costante: Columns of `selection_groups`: a group's keys, settings, frame counts and FWHM floor.
- `_Group` classe: A selection group being rewritten: key, shots, arcsec flag, statistics per measure.
- `_Judging` classe: One pass on a group: rows switched on with their bounds, its formula, applied or draft.
- `_Out` classe: The rows a selection rewrite writes at its end: groups, statistics, frames, verdicts, bounds.
- `_STATS` costante: Columns of `selection_group_stats`: a group's statistics per measure.
- `_VERDICTS` costante: Columns of `selection_verdicts`: why a frame goes or is at the limit, row by row.
- `_arcsec` funzione: Whether the group's FWHM reads in arcsec: every measured frame has it so.
- `_bound` funzione: A row's bound in the group: its value, or median +/- k Qn (eccentricity on the setup).
- `_choices` funzione: Scarta/Tieni by hand, by frame fingerprint.
- `_expression_says` funzione: Whether the formula discards the frame, on its values and its group's statistics.
- `_floor` funzione: The setup's seeing floor for FWHM, arcsec, from aperture and median scale; None in px.
- `_group` funzione: A group with its statistics per measure over the measured frames.
- `_has_draft` funzione: Whether the group has a draft rule or a draft formula.
- `_judge_group` funzione: The group's frames judged once; returns how many are to discard, hand included.
- `_judge_shot` funzione: Verdict rows of one measured frame; True if any row or the formula discards it.
- `_parsed` funzione: A written formula read; None if there is none or it no longer reads.
- `_rule_verdict` funzione: One row's verdict on a frame (discard or at limit, value, bound); None if it says nothing.
- `_setup_eccentricity` funzione: Eccentricity statistics per rig over all its measured frames, every group together.
- `_state` funzione: A frame's state: the hand's choice first, then not measured, then discard or kept.
- `_takes_all` funzione: FWHM upward by value under the setup's F: every frame is over it (board, ADR 0050).
- `_write` funzione: Groups go first: stats and frames point at them; the old children go with them.
- `rewrite` funzione: Every group again, in one transaction: a group is judged on all its frames. A frame out of the hours or back (gesture, or scan finding a file moved by hand): the hours written again.
- `stats_of` funzione: Median, Qn dispersion (from 10 values on), min, max and count; None without values.

## backend/astrolog/selection/rules.py

- `AT_LIMIT_QN` costante: Width of the "at limit" band on the good side of a relative bound, in Qn.
- `Comparison` classe: The comparison operator of a selection rule: over, under, or either with equal.
- `Comparison.upward` metodo: Whether the comparison is over (> or >=): a relative bound then sits above the median.
- `Kind` classe: How a selection rule's threshold is set: relative to the median in Qn, or a fixed value.
- `MOON_SEPARATION_START` costante: Start bound of the Moon separation rule, degrees: discard closer than this.
- `Origin` classe: Which layer a row comes from: the page says "cambiata per questo gruppo" for `group`.
- `Outcome` classe: What a selection rule says of a frame: discard it, or keep it at the limit of the bound.
- `RELATIVE_START` costante: Start k of a relative rule: discard beyond median +/- k Qn.
- `Rule` classe: One row; amount is k for a relative rule, the value else.
- `STARTS` costante: The board's rows in its order; starts equal for every setup (ADR 0032, 0039, v63 2.1).
- `TABLES` costante: Where a setup's starts and a group's rows and drafts are written: rules, then formula.
- `Written` classe: The formula that holds for a group, as written, with its layer.
- `_ALTITUDE_START` costante: Factory altitude row; `starts_of` reads the saved `planner_alt_deg`.
- `_EXPRESSION` costante: The setup's formula, then the group's, then the draft's if asked: the last one holds.
- `_ROWS` costante: A setup and filter's rule rows, then its group's, then the draft's if asked: last one wins.
- `_SETUP_ONLY` costante: `layered`'s arguments for the setup's own rows: no group key, not the draft.
- `_beyond` funzione: Whether the value is past the bound in the rule's direction (over, under, or equal-to).
- `_origin` funzione: The layer a written row comes from: draft, group, or setup.
- `allowed` funzione: The rows the schema and the board allow: a known row, eccentricity only upward, a relative row with its k.
- `expression_for` funzione: The formula text that judges, None when there is none or it is off.
- `expression_layer` funzione: The group's formula (its draft if asked), else the setup's; None when there is none.
- `judge` funzione: Discard past the bound; at limit on the good side within 1 Qn, relative rules only.
- `layered` funzione: Starts, then the setup and filter's rows, then the group's, then its draft if asked.
- `relative_bound` funzione: median + k Qn upward, median - k Qn downward.
- `rules_for` funzione: The rules that hold for a group, every layer applied (its draft if asked), by measure.
- `setup_layered` funzione: The setup and filter's rows over the starts: what Impostazioni shows, Ripristina's.
- `starts_of` funzione: The starts; Moon illumination from `moon_limit_pct`, altitude from `planner_alt_deg`: one Moon rule, one minimum altitude for the app (Issue #141).
- `stored_amount` funzione: What a written row keeps: None when it has its start's amount, so it follows the setting.

## backend/astrolog/selection/shots.py

- `PERCENT` costante: moon illumination is stored 0..1, the rows read percent (v63 2.1)
- `Shot` classe: A frame as the selection judges it: group, measured values, FWHM and HFD in px and arcsec, rule keys, and air mass and sky brightness for the chart.
- `Shot.value` metodo: The frame's value of a measure; FWHM and HFD in arcsec or pixels as asked.
- `_COLUMNS` costante: Measure -> SQL; FWHM and HFD come in both units, the group picks one (`Shot.value`).
- `_FRAMES` costante: Light originals with object and setup, not deleted: group keys, units, sky and every measure.
- `_MEASURE_SQL` costante: The select list of every measure, each named by its formula word.
- `_OF_GROUP` costante: Condition on `_FRAMES`: only the applied frames of one written group.
- `_group_key` funzione: The group key of selection rows: object, exposure ms, gain, offset, binning joined by `|`.
- `_object_key` funzione: A frame's object as a rule key: its catalog slug, else its primary name, prefixed.
- `_shot` funzione: A frame row as a Shot: group, rule keys, measures if measured, airmass and sky always.
- `load` funzione: Every frame of the selection, or the ones a written group holds.

## backend/astrolog/selection/starts.py

- `Starts` classe: A setup's selection starting rules in the board's order, and its formula with its switch.
- `_CHANGED` costante: Setups with a start saved in Impostazioni: a setup rule row or a setup formula.
- `_EXPRESSION_GOES` costante: Deletes the setup's formula.
- `_EXPRESSION_IN` costante: Writes the setup's formula, applied: text and on/off.
- `_KNOWN_FILTER` costante: Whether a setup and filter have a selection group.
- `_KNOWN_RIG` costante: Whether a setup has any selection group.
- `_RULE_GOES` costante: Deletes a setup and filter's row for one measure.
- `_RULE_IN` costante: Writes a setup and filter's row, applied: measure, on/off, kind, comparison, amount.
- `_SETUPS` costante: Each setup and filter of the selection's groups: rig id, filter name, passband, whether arcsec.
- `_SETUP_EXPRESSION` costante: A setup's applied formula for all its filters and groups.
- `known` funzione: Whether the setup (and filter, when given) has a group in the selection.
- `reset` funzione: Rimetti i valori di partenza: every filter of the setup and its formula, the groups' own rows apart.
- `save_expression` funzione: The setup's formula, for every filter; blank leaves none. ExpressionError: not saved.
- `save_rule` funzione: The row replaces the setup and filter's; one equal to the code's start leaves no row.
- `setups` funzione: Every setup of the selection's groups with its filters; changed: a start saved here.
- `starts` funzione: The rows for the setup and filter in the board's order, the setup's formula.

## backend/astrolog/selection/trash.py

- `DRIVE_FIXED` costante: removable, remote, RAM have none
- `MNT_LOCAL` costante: a local volume, not a share
- `_BIT_BUCKET` costante: Registry key of the Recycle Bin's settings, one subkey per volume GUID.
- `_POLICY` costante: NoRecycleFiles
- `_StatFs` classe: The macOS statfs record, read for the flag saying a folder is on a local volume.
- `_existing` funzione: The path itself or its nearest parent that exists; None if none does.
- `_mac_local` funzione: Whether the folder is on a local macOS volume, not a share: then it has the Trash.
- `_top` funzione: The mount point: the highest folder on the same device.
- `_value` funzione: A whole-number registry value; None if the key or value is missing or not a number.
- `_windows` funzione: Whether the folder's volume has a Recycle Bin, on and big enough for `total` bytes.
- `_xdg` funzione: freedesktop.org Trash spec 1.0: the home trash on the home's disk, else the volume's `.Trash/$uid` (sticky, not a link) or `.Trash-$uid`.
- `has_trash` funzione: `total`: bytes to delete there; past the bin's size Windows empties the oldest for good.
- `send` funzione: Raises OSError when the system refuses.
- `windows_verdict` funzione: The bin of a fixed volume, switched on, big enough: Explorer's own settings per volume.

## backend/astrolog/selection/view.py

- `HAND_STATES` costante: frame states the user's hand sent to discard
- `_BANDS` costante: each filter's passband, by id
- `_NIGHTS` costante: Every evening with an applied selection frame, and how many frames it has.
- `_RANK` costante: a passband's place in the tab order
- `_ROWS` costante: Applied selection frames of the given nights: state, group, seconds, bytes, folder, past folder.
- `_Row` classe: One frame of a selection tab: state, group, exposure, size, set-aside flag and folders.
- `_Row.came_from` metodo: The folder the frame was moved from, or None if the app did not move it.
- `_Row.discard` metodo: Whether the frame is to discard and not yet set aside.
- `_Row.folder` metodo: The frame's folder on the disk now, or None without a root.
- `_Row.kept` metodo: Whether the frame is kept and not set aside.
- `_Tab` classe: Frames of one tab, over one or more groups.
- `_Tab.first` metodo: The tab's first group.
- `_VARIES` costante: A tab's flag and the group column it shows when tabs of one filter differ in it.
- `_blocks` funzione: Per object and setup (their ids: two names can be alike), a row per filter tab; the flags of the block's own tabs.
- `_count` funzione: Beside `_tab_out`, which says the frames.
- `_flags` funzione: Per tab: which of exposure, gain, offset, binning tell it from a tab of the same filter.
- `_folders` funzione: Discard: the folder and where it goes; aside: the folder in "scartate" and where it was.
- `_order` funzione: Sort key of a tab: passband order, then filter name, then longest exposure first.
- `_rows` funzione: The applied selection frames of the given nights, in shooting order.
- `_tab_out` funzione: A tab for the page: filter, passband, exposure s, gain, offset, binning, frames, groups.
- `_tabs` funzione: Groups with frames in the nights, gathered into filter tabs, in tab order.
- `_target` funzione: Where Sposta takes a frame's folder: the same path under "scartate" on its root.
- `chart` funzione: The frames of one tab in the chosen nights, each with its group; None: no such tab.
- `chosen` funzione: The nights asked, in order; none asked: the last one with frames (the board's start).
- `nights` funzione: Every evening with a frame of the selection, for the calendar.
- `tab_key` funzione: One tab: filter, exposure, gain, offset, binning (ADR 0050 without the object and setup).
- `view` funzione: The selection page for the chosen nights: blocks per object and setup, what goes and what remains, what is set aside, and the filter tabs.

## backend/astrolog/site_of.py

- `COORDINATES` costante: The user's answer "these coordinates are that site", as `spine.declarations` writes it.
- `COORDINATES_SITE` costante: field of that answer holding the site's name
- `SAME_PLACE_KM` costante: Below this the header's coordinates and the site's are the same place: two decimals already move a coordinate by 1.1 km, and a consumer GPS errs by metres. Beyond it, ask.
- `Site` classe: A declared site as the rules read it: the columns of `_SITE`.
- `Site.horizon_at` metodo: The horizon as altitude by azimuth from the imported points, or None without a horizon.
- `Site.of` metodo: A site from its database row, the horizon decoded from JSON.
- `Site.place` metodo: What a night's sky here is computed from: a key for the rows written from it.
- `SiteMiss` classe: Why a place has no site: the same codes the nights use.
- `_SITE` costante: Reads sites as `Site` wants them, the horizon's points as JSON.
- `_said_name` funzione: A declared site name, only when it is a non-empty string.
- `_site` funzione: A site from a `_SITE` row; None for no row.
- `coordinates_answers` funzione: `site_for_coordinates` of every place at once, for a page that asks about many.
- `home_site` funzione: The default site, home; None before one is declared.
- `home_timezone` funzione: The night zone of a frame that does not say where it was taken.
- `home_tonight` funzione: Tonight's date at home, noon to noon: at two in the morning it is still last night. Without a home or its zone, today in UTC: the archive does not depend on the site.
- `known_sites` funzione: Home and all: read once per round, nobody writes sites during one.
- `named` funzione: `site_by_name` among sites already read.
- `site_at` funzione: Home within 1 km (or anywhere without coordinates), then the user's answer for those coordinates, then the nearest within 1 km. True: the user said it. `said`: answers read once.
- `site_by_name` funzione: By NAME: the user's answer travels on it, because ids are reused.
- `site_for_coordinates` funzione: Name of the site the user said these coordinates belong to; None without an answer.
- `sites` funzione: Every declared site.

## backend/astrolog/solver.py

- `NO_SOLVER` costante: The word `GET /settings` lists among what is missing.
- `NO_STAR_DATABASE` costante: ASTAP without its star catalogue starts and recognises nothing: one word for the reason and for the `missing` line that warns before a whole scan.
- `databases_next_to` funzione: The executable is passed because the question is also asked of a proposed one.
- `declared_path` funzione: The path written in Settings; on a NAS (a data root) none: anyone on the LAN writes Settings, so only whoever starts the container picks the solver, with `ASTROLOG_ASTAP` (#95).
- `solver_found` funzione: What the search finds ignoring the preferences; why it only proposes: `api/settings`.
- `solver_path` funzione: The declared path wins over the automatic search.
- `solver_where` funzione: `(path, channel)`, so the user can say "not that one" (`astap.where_exe`).
- `solver_wrong_env` funzione: The variable that stops the run; a written preference beats it, so then none.

## backend/astrolog/spine/added_objects.py

- `OnlineNotFoundError` classe: Nothing to add: never asked, not found, or found as a catalog entry (answered by slug).
- `_ADD` costante: Writes an added object, replacing the one with its key.
- `_BY_KEY` costante: An added object's name, place and type, by its key.
- `add` funzione: Its app key. Only an answer that found it (with its place: `online_lookups` CHECK), and landed on no catalog entry.
- `entry` funzione: As a catalog entry by its designation: what the deciders read. No constellation, size or magnitude: Sesame does not give them.
- `name_of` funzione: Name of the added object behind an `added:` slug; None for other slugs or unknown keys.

## backend/astrolog/spine/archive.py

- `BASE` costante: The row columns as a SELECT list on alias `r`.
- `Criteria` classe: What the bar asks: q, key, catalogs, constellations, types, forms, projects ask the row; filters and `scope` its frames. Values of one field are either, fields hold together.
- `FOLDED` costante: SQL template: column `{}` lower case without spaces matches a `LIKE` pattern.
- `Form` classe: How many productions a row has, or whether it is a mosaic (sheet, "Produzioni").
- `LEFT` costante: Frames, seconds and untimed of the unresolved frames, counted live.
- `NAMED` costante: Any name of object `{o}`, its own or its catalog's designations; the search bar asks it too.
- `Named` classe: What a name found, as the search bar reads it (`search._named`): objects and mosaics.
- `OF_NAME` costante: SQL: the written name of a declared mosaic target, NULL if it is a slug or blank.
- `OF_SLUG` costante: SQL: the catalog slug of a declared mosaic target, NULL if it is a written name or blank.
- `ORDERS` costante: By name is catalog then number, or `M 13` would follow `M 103`; `NOCASE` or `vdB` follows `WR`. The row key always closes, or two consecutive pages could repeat or skip a row.
- `Order` classe: How the archive list is sorted: by name, by hours, or by most recent night.
- `PAIR` costante: How many optics and camera pairs the row's frames have, as `productions.py` groups them.
- `PRODUCTIONS` costante: SQL: how many optics-camera pairs (`PAIR`) row `r`'s frames have, `{scope}` narrowing them.
- `PROJECT_STATES` costante: SQL condition for each project state of the 'Progetto' filter.
- `ProjectState` classe: Whether the row has a finished project (tavola v83, filter 'Progetto'): an open one has left the Archive.
- `ROWS` costante: Archive rows counted live from the frames: objects alone plus confirmed mosaics, as `r`.
- `ROW_COLUMNS` costante: What a row says of itself, live in `ROWS` or written in `archive_rows` (ADR 0048).
- `ROW_OF_FRAME` costante: The row a frame belongs to, as `ROWS` keys it.
- `SHOT` costante: Frames that belong to a row: an object's alone, or a mosaic's even on a panel without one.
- `STAT_COLUMNS` costante: What a row counts of its frames: frames, seconds, untimed frames, latest night.
- `TOTALS` costante: Frames, seconds, untimed and nights of every frame that belongs to a row, counted live.
- `UNRESOLVED` costante: Light frames that no object and no mosaic took: unsolved, or solved on a sky with nothing named.
- `_ASCII_LOWER` costante: ASCII only, as SQLite's `LOWER()`: half of a rule that lives on both sides.
- `_ENTRIES` costante: `catalog_entries e2`: the panel table of `_FROM_PANELS` for constellation and type.
- `_ENTRY_LINK` costante: `e2` to panel object `o2`'s catalog entry
- `_FINISHED` costante: SQL: the row has a finished project.
- `_FORMS` costante: SQL condition for each form: mosaic, one production, several; `{scope}` narrows the frames.
- `_FROM_PANELS` costante: For a mosaic, start from its frames (`CROSS JOIN` fixes the order), or SQLite would start from the chosen catalog's thousands of entries, for every mosaic.
- `_IN_ROW_PANELS` costante: SQL: object `o2` is a panel of row `r`'s mosaic.
- `_IN_SCOPE` costante: Narrowed by period, site or gear, a row passes with a frame of its own in it; an object never shot has none, and goes.
- `_KEY` costante: A row's key, read as `key` and narrowed by `Criteria.key`: a mosaic's, else `objects.stable_key`.
- `_LAST_NIGHT` costante: The latest night of the frames the row counts: the order "Piu' recenti".
- `_LEFT_BY_FILTER` costante: Template: unresolved frames per filter, live or written, in filter order.
- `_LIVE_LEFT_BY_FILTER` costante: Unresolved frames per filter, counted live from the frames.
- `_MOSAICS` costante: Grouped first, so the answer is found by mosaic key on the `declarations` index. Constant fragments of the spine, hence the `
- `_NAME` costante: The user's target, slug or written name; as in `read_target`, a blank target is not one.
- `_NAMED_ROW` costante: SQL: row `r` is a mosaic so named, or holds an object so named; JSON lists of keys, of ids.
- `_NAMES` costante: `catalog_names c2`: the panel table of `_FROM_PANELS` for the catalog criterion.
- `_NAME_LINK` costante: `c2` to panel `o2`'s primary name
- `_OBJECTS` costante: Rows say only who they are; hours are counted after the filter, or the count would pay for them. The `NOT IN` uses the partial index; `object_id IS NOT NULL` since one NULL in it fails them all.
- `_PANELS` costante: By framing, with the centre `group` wrote, counted like every row, longest first.
- `_PANEL_OBJECTS` costante: The objects of each panel of the listed mosaics.
- `_ROW_FRAMES` costante: An object row's objects are itself, even without frames, or a catalog filter would lose it; panels are looked up only for a mosaic, elsewhere the search would find nothing new.
- `_ROW_OBJECTS` costante: SQL: object `o2` is the row's own object or one of its mosaic's panels.
- `_ROW_OR_PANEL` costante: (row column, panel table, panel link, panel column): the row's own value, or a panel's.
- `_SEARCHED` costante: SQL: row `r` matches the search text by a name of its objects, its own name or designation.
- `_SLUG` costante: The user's target, slug or written name; as in `read_target`, a blank target is not one.
- `_WHOLE` costante: The same, as `archive_rows.write` left them.
- `_WITH_FILTER` costante: One frame is enough: the question is "what did I shoot in Ha", not "mostly in Ha". `{scope}` asks it of the frames the row counts: "Lum in 2025" is one frame, not one of each.
- `_WRITTEN` costante: The rows written by `archive_rows`, stats included, as `r`.
- `_WRITTEN_BARE` costante: Narrowed, the written rows without their stats: those of the scope are counted.
- `_WRITTEN_LEFT` costante: Frames, seconds and untimed of the unresolved frames, as written in `archive_whole`.
- `_WRITTEN_LEFT_BY_FILTER` costante: Unresolved frames per filter, as `archive_rows.write` left them.
- `_WRITTEN_STATS` costante: Written stats, SELECT list on `r`.
- `_forms` funzione: Either form: each with its own sub-select, each with the scope's values.
- `_row_or_panel` funzione: SQL and values: the row's own catalog, constellation or type is chosen, or a panel's.
- `_rows` funzione: The written rows while fresh, else counted from the frames (ADR 0048).
- `_searching` funzione: SQL and values of the text search over every name of the row; empty for a blank text.
- `folded` funzione: The `LIKE` pattern for `FOLDED`; `None` for blanks, or `LIKE '% %'` would find nothing. `%` and `_` are escaped: who types them is looking for those signs.
- `found` funzione: Objects and mosaics apart: the on-screen count does not call a mosaic an object.
- `like_escaped` funzione: For `LIKE ... ESCAPE '\'`: `%` and `_` as letters.
- `page` funzione: The rows and how many pass `Criteria(**conditions)`: the page decides on it whether another follows. Hours, and the order by hours, are the scope's.
- `panels` funzione: `{mosaic key: [panel]}`, two queries per page; no object, null `object`, no invented name. A `scope` keeps the panels shot in it, counted like their row.
- `plain` funzione: The typed text as `FOLDED` folds a column: ASCII lower case, no spaces.
- `stats` funzione: Frames, hours, untimed and last night of the frames a row counts; the scope's values go four times.
- `totals` funzione: The whole archive, whatever the bar asks: rows, mosaics among them, frames, nights.
- `unresolved` funzione: The frames without an object, counted like a row, with filters; None if none.
- `where` funzione: The one rule a row passes by: the page, its count and every option's count ask it.

## backend/astrolog/spine/archive_criteria.py

- `Key` classe: In the sheet's order (Archivio.dc.html 133, 'Progetto' last since v83).
- `_A_MOSAIC` costante: the key `archive.ROW_OF_FRAME` gives a mosaic
- `_FRAME_FACTS` costante: (value, label, order, owner, link) of what the frames carry: the small table that holds the value, and how a frame `f` reaches it.
- `_IN_CRITERIA` costante: Field of `Criteria` each other key chooses.
- `_IN_SCOPE` costante: Field of `Criteria.scope` each period, site or gear key chooses.
- `_ON_FRAMES` costante: Asked of a frame of the row: one pass over the frames, by option and row (`_frame_counts`).
- `_ORDERS` costante: Fixed option order of the keys with a closed vocabulary; the rest go by name.
- `_PANEL_FRAMES` costante: A row's own value, and its panels' for a mosaic, as `archive._row_or_panel` asks them. `CROSS JOIN` starts from the mosaics' frames, or SQLite walks every object's frames.
- `_ROWS` costante: The Archive rows counted live from the frames, as `r`.
- `_ROW_FACTS` costante: (row column, panel column, panel join) of what a row says of itself, per key.
- `_SHOT_GROUPS` costante: The frames of the rows, one line per row, night, rig and filter: everything a frame-level option asks, read once for the ten criteria instead of once per criterion.
- `_form` funzione: The form, as `archive._FORMS` says it; `made` (the productions) asked once.
- `_frame_branch` funzione: Every option of a frame-level key, over `shot`: an option's frames of a row are the scope `where` would narrow to, so filter and form are asked of them, as `where` asks them.
- `_frame_counts` funzione: The five frame-level keys in one statement, over the frames read once; a key with nothing else chosen reads `written` when there is one.
- `_frame_universe` funzione: From the small table: a value is held as soon as one frame of a row reaches it. `written`: the held values are `archive_options`', label and order still the small table's.
- `_options` funzione: The options the archive holds, in order, and each one's rows under `criteria`.
- `_row_counts` funzione: Every option of a row-level key in one query: rows passing the others, by their values.
- `_row_values` funzione: `(row_key, value)` of every row, for a row-level key; the form reads the scope.
- `_written` funzione: `archive_options` by key, or `None` if a write since has made it stale (ADR 0048).
- `choosing` funzione: `criteria` with `values` in place of what `key` chose: ids read as numbers.
- `chosen_of` funzione: The values `key` has chosen in `criteria`, as text.
- `offered` funzione: `[{key, options: [{value, label, passband, rows, chosen}]}]`: a chosen option nobody holds stays listed, chosen, at zero, or it could not be taken off.
- `write` funzione: Whole, nothing chosen, with `archive_rows`: after a round moving frames, rows or names, inside BEGIN IMMEDIATE (no writer between the reads). Frame-level value held by none: zero.

## backend/astrolog/spine/archive_finished.py

- `Done` classe: When a frame's holder finished: its project's end day, or for an offered pair the last night read before the answer (shown as month only); the project id, None for a pair.
- `FINISHED_ROWS` costante: a row with a production all finished: the label, and the criterion 'progetto finito'
- `Seen` classe: A frame of the Archive and who holds it: a project, a pair of the offer, or nobody.
- `_COLUMNS` costante: Columns of `archive_finished`: a row's setup, when its project finished, whether all done.
- `_PRODUCTIONS` costante: Finished productions of the listed rows, latest end first.
- `_done` funzione: When a frame's holder finished: its project's end day, or its pair's night; None if open.
- `_ends` funzione: When each finished project ended, and when each offered pair was answered.
- `_out` funzione: A written finished setup as the API says it: day, month only, project.
- `_pair_nights` funzione: A Finito's day: the last night read before the answer; later frames do not move it.
- `of_productions` funzione: `{(row key, optics id, camera id): {on, month_only, project_id}}`, the latest setup's.
- `of_rigs` funzione: `{rig id: {on, month_only, project_id}}` of the row's finished setups, for its window.
- `of_row` funzione: The row's label: how many of its productions are finished, and the latest one's end.
- `rows_of` funzione: One row per (row, rig): finished when every frame is, on the latest end among them.
- `write` funzione: Whole; the Archive's counts go stale when it moves (the criterion 'Progetto').

## backend/astrolog/spine/archive_rows.py

- `_FROM_SHOT` costante: The archived frames with their rig as `pr`.
- `_PER_PRODUCTION` costante: A production: the optics and camera pair.
- `_PRODUCTIONS` costante: Ties broken by the ids, as the live query's grouping leaves them.
- `_PRODUCTION_FILTERS` costante: Written frames, seconds and untimed per filter of each production of the listed rows.
- `_ROW_FILTERS` costante: Written frames, seconds and untimed per filter of the listed rows.
- `_TABLES` costante: Each written Archive table (name, columns, SELECT that fills it): written whole, from the frames, as the live reads count them.
- `filters_of` funzione: As `filters_used.of`, by row key, read from what is written.
- `productions_of` funzione: As `productions.of`, by row key, read from what is written.
- `write` funzione: Every table whole; the caller holds BEGIN IMMEDIATE and leaves the sign after.

## backend/astrolog/spine/backup.py

- `BackupError` classe: The file is not a backup this app can read.
- `FILE_NAME` costante: Name of the answers file, next to the database.
- `VERSION` costante: Format version of the answers file; another version is not read.
- `_ANSWERS` costante: Sections of the file that hold answers: any one filled makes a backup worth offering.
- `_BANDS_IN` costante: Inserts one band, with its width in nm, on a filter.
- `_BANDS_OUT` costante: Drops a filter's bands.
- `_FILTER` costante: A filter's columns in the file: name, maker, standard, band, colour and specs.
- `_FILTERS` costante: Filters table, restored by name.
- `_GOAL` costante: A project goal's columns in the file: panel, role, filter, hours and camera settings.
- `_GOAL_DEFAULTS` costante: Goal values a file older than the column lacks.
- `_HOME` costante: The home site's id.
- `_INSTRUMENT` costante: The whole card (ADR 0021), in one home: a field added to the card travels without a second list. A camera's file-told fields are columns the next scan rewrites: the user's word is a declaration.
- `_KEEP_OUT` costante: Forgets a site's dismissed Bortle class.
- `_NONE_MOVES` costante: Clears "no filter" from the other filters: the file's one wins.
- `_PROJECT` costante: A project's columns in the file, keyed by object and setup.
- `_PROJECT_COLUMNS` costante: "rows" is a word of SQL
- `_PROJECT_DEFAULTS` costante: a file written before a column was added: its value as the schema's default
- `_ROOTS` costante: Every scanned folder, retired ones included, with its saved sample.
- `_SAMPLE` costante: one shot per path: the one on disk, else the last gone (a shot back reuses its older row)
- `_SELECTION` costante: (table, columns) of the keyed answers: selection rules and formulas, offer answers, N.I.N.A.
- `_SITE` costante: A site's columns in the file: place, sky, horizon, default.
- `_SITES` costante: "Keep Bortle b0" travels with its site: the class not wanted, or nothing
- `_SITE_WHERE` costante: A site's coordinates and time zone, by name.
- `_STANDARD_MOVES` costante: Clears a standard from the other filters: one filter per standard.
- `_STAYS_HERE` costante: Not in the export: a declared solver path beats the search, and wrong elsewhere it stops it.
- `_Table` classe: A table the backup is offered back into: its name, columns and the key a row is updated on.
- `_WRITING` costante: The user's requests and the end of a scan both write the file, from different threads.
- `_filter` funzione: A filter for the file: its card fields and its bands.
- `_folder` funzione: With the files that tell it apart on another machine; a folder not yet read keeps the sample it came back with.
- `_projects` funzione: Keyed by object and rig, each with its goals: the row id stays here.
- `_restore_answers` funzione: The answers keyed by what they answer, not by a row id.
- `_restore_config` funzione: Settings back from the file: known keys only; raises if the moon rule no longer holds.
- `_restore_filter` funzione: A filter back by name, bands replaced; the file's "no filter" and standard win.
- `_restore_folder` funzione: Back even if the path is not here: on another machine the move recognises it by its sample (`pipeline/recognise.same_files`). A path not usable here is left out.
- `_restore_projects` funzione: Same object and rig: the file's framing and goals win, goals it does not name stay.
- `_restore_site` funzione: The zone is computed again, offline: it follows the coordinates, which are in the file.
- `_restore_sites` funzione: Home read before the file and after it: the old home may come first in the file (#122).
- `_upsert` funzione: Row id after inserting, or updating on its key, the columns the row carries.
- `checked` funzione: The data itself if it is a backup of this version; otherwise raises `BackupError`.
- `collect` funzione: Declared tables by stable keys; `this_machine=False`: no service keys, no solver path (ADR 0017). `photos`: the previews' folder, for an export carrying the photos themselves.
- `has_answers` funzione: Whether the backup holds at least one answer of any kind.
- `json_text` funzione: The backup as JSON text, non-ASCII letters kept.
- `load` funzione: A backup parsed from JSON text; text that is not one raises `BackupError`.
- `path_for` funzione: The answers file beside a database file.
- `read` funzione: `None` when there is no file; a file that is not a backup raises.
- `restore` funzione: Adds and updates, never deletes; ids and rigs re-linked by name. `this_machine=False`: what the export leaves out stays out (ADR 0017). Previews come back only with `db_path`.
- `summary` funzione: What the offer says: when, and how many of each.
- `write` funzione: Whole and atomic: a crash mid-write leaves the previous file, never half of one. One writer at a time, read included: a scan's older read cannot land after the user's answer.
- `write_if_new_sample` funzione: After a scan: rewritten only when a folder's sample is not the file's, so another machine recognises a folder read but never answered on. No file, or not a backup: left alone.
- `write_quietly` funzione: After the user's answer is saved: a backup that cannot be written is logged, and the answer stands.

## backend/astrolog/spine/body_names.py

- `_ADD` costante: Gives a body object a new primary name of catalog origin.
- `_BODIES` costante: Solar system body objects, by slug prefix.
- `_DEMOTE` costante: Takes the primary mark off an object's current main name.
- `_MINOR_NAME` costante: A minor body's name, by its MPC designation.
- `_PRIMARY` costante: An object's primary name, by object id.
- `_PROMOTE` costante: Makes an existing name of the object its primary, of catalog origin.
- `_TAKEN` costante: Log message: the body's name already belongs to another object.
- `builtin_name` funzione: The name of an app key: a body in the app's language, a minor body as the MPC writes it, an added object as its header did. `None`: not one, or one the local tables do not hold.
- `follow_language` funzione: Each body object's primary name in the current language; the old one stays beside it. Returns how many moved. A name another object holds is left there, and logged.
- `name_now` funzione: A body's name in the app's current language.

## backend/astrolog/spine/camera_sky.py

- `CAMERA_FRAMES` costante: SQL: every camera with its frames, so one without frames forgets what they said; rewritten copies do not vote, they are not another frame. A caller may narrow `f` with more `AND`.
- `_SKY_VOTES` costante: Each camera's solved scales, with the focal and binning they were taken at.
- `write` funzione: The median, to the hundredth of a micron as makers declare it: further digits would be measurement noise.

## backend/astrolog/spine/camera_specs.py

- `_colour` funzione: A tie gives none: between two values of the same weight none is picked at random.
- `_voted` funzione: Per camera, from `normalize_store.camera_votes`: colour, physical pixel, whole sensor.
- `_whole_sensor` funzione: The file's size times its binning: an unknown binning is not 1, so it does not vote.
- `ahead` funzione: `{camera name: colour}` as the run's end will vote it, queued frames with the camera this pass gives them. Unqueued matrix-less frames of a camera changing colour are requeued.
- `from_files` funzione: Redone after every pass that worked a frame, so the first file does not decide for good. A colour other than the one the frames chose with requeues the camera's matrix-less frames.

## backend/astrolog/spine/catalog_sky.py

- `BANDS` costante: Moon choices a part is computed for.
- `NO_MOON` costante: the Criteri's "does not count": no Moon rule, then each `MoonBand`
- `Objects` classe: Catalogue entries and added objects: keys with RA and Dec arrays in degrees.
- `Part` classe: A matrix of one night or of the year, objects on the last axis.
- `SECTORS` costante: How many direction sectors the sky is cut into, from north.
- `SECTOR_DEG` costante: Width of one direction sector, degrees.
- `STEP_DEG` costante: Step between the Criteri's minimum altitudes, degrees.
- `TOP_DEG` costante: Highest minimum altitude the Criteri offer, degrees.
- `TRACK_EVERY` costante: Grid steps between two points of an altitude track.
- `VERSION` costante: Raised when a number here is computed another way: every part is rewritten.
- `_ADDED` costante: Count of added objects and the latest `added_at` among them.
- `_BASIS` costante: What a written part was computed from.
- `_DROP_PART` costante: Deletes one stored part of the catalogue sky, by part name.
- `_DROP_SKY` costante: Deletes every stored part of the catalogue sky.
- `_DROP_TONIGHT` costante: Drops tonight's per-object points.
- `_Night` classe: One night's sky for the catalogue: instants, positions, floor, twilight bands, Moon. Also the Moon's distance to each object and the site's zone.
- `_OBJECTS` costante: Every catalogue entry and added object: key, RA and Dec in degrees, by key.
- `_READ` costante: One stored part of the catalogue sky, by name.
- `_TONIGHT` costante: One object's points tonight: highest, culmination, Moon distance, each band's rule.
- `_VERSION` costante: The bundled catalogue's version.
- `_WRITE` costante: Writes one compressed part, replacing the old one.
- `_basis_of` funzione: The basis a written part was computed from; None if not written.
- `_catalogue` funzione: Catalogue version, count and latest time of added objects: what makes a part stale.
- `_cropped` funzione: Only the samples around the Sun under the horizon: day hours never count (a culmination by day is none, as on the Dashboard), and cost half. From a quarter hour, as the track.
- `_floor` funzione: The site's horizon altitude at each azimuth, degrees; None without a horizon.
- `_hours` funzione: Bands by directions by altitudes by objects, visible minutes.
- `_kind` funzione: The darkest sky a Moon band requires, per the settings.
- `_margin` funzione: Above the higher of the minimum and the horizon in that direction (planner.md).
- `_minutes` funzione: Skies by directions (all, then the eight sectors) by altitudes by objects. Each margin is made once and counted on every sky.
- `_near` funzione: Nearer the Moon than the band's Lorentzian at midnight: only the moonless dark counts.
- `_nearest` funzione: The sample closest to `at` on the even grid: enough to say a direction.
- `_night` funzione: One night at the site: objects' altitude and azimuth with the Sun down, Sun, Moon.
- `_pack` funzione: A matrix's raw bytes, zlib-compressed.
- `_season` funzione: The night's month in each object's year, as a project's: last good month of the season it is in, and the first of the next one out of it (`project_ahead`); 0 for none.
- `_sector_margin` funzione: Degrees inside the sector, negative outside: zero on its edges, like an altitude's.
- `_skies` funzione: The allowed sky, whole and with the Moon under the rule's floor (ADR 0034).
- `_tonight` funzione: Tonight's parts (hours, tracks, horizon, windows, points) if stale; whether it wrote.
- `_windows` funzione: First and last sample above the minimum and the horizon in the astronomical dark, any direction, the Moon not counted (tavola Planner v84:1027); -1: none. On the 3-minute grid.
- `_write_part` funzione: Stores a part, matrix compressed with its dtype and shape.
- `_write_points` funzione: Per object: highest in the dark as `target_night`, the culmination with the Sun under the horizon as the Dashboard (planner.md), the Moon at midnight and each band's rule on it.
- `_year` funzione: The 15th of each month, the Moon not counted: as projects' months, astronomical dark, or the nautical twilight for an object whose projects all count it (#141).
- `_year_basis` funzione: JSON of what the year's parts depend on: year, site, settings, catalogue, the objects counted in the nautical twilight.
- `altitudes_of` funzione: The Criteri's steps and the Impostazioni's own altitude, which may sit between two.
- `follow` funzione: Only what is stale; whether anything was written. Without a home site or its zone, no sky is known and none is kept.
- `objects` funzione: Catalogue entries and added objects: keys with RA and Dec arrays, degrees.
- `read_part` funzione: A written part, matrix unpacked; None if not written.
- `tonight_basis` funzione: JSON of what tonight's parts depend on: night, site, settings, catalogue.

## backend/astrolog/spine/chain.py

- `ORDER` costante: The pipeline stages in the order they run.
- `Reading` classe: The scan's work, and who hears when a folder's reading begins.
- `_AFTER_THE_SKY` costante: what a sky sends back (schema `asks_type_sky_*`), in the order the worker runs them
- `_detach_waiting` funzione: Here because the scan cannot reach the other stages' stores.
- `_scan_one` funzione: One folder's scan events; `on_folder` called before the first, not at all without one.
- `_then_detach` funzione: The detach runs before `done` (`events.receipt`).
- `_with_conn` funzione: A stage factory running `work` on its own connection, closed at the end.
- `after_the_sky` funzione: After a round of the pipeline's solve, on its thread (ADR 0030): the stages its skies sent back, then what the sky derives (camera pixel, rig fields, typeless folders). A stop ends it.
- `queue` funzione: The only door: callers say what they need, never the order. Who pulls whom is the graph's (`stages.downstream`), so an answer on a filter also requeues names and nights.
- `queue_folders` funzione: One `scan` stage reading the `(folder_id, run_id)` pairs in turn, then the chain once: what follows works on the database, which knows nothing of folders. `on_folder` precedes each.

## backend/astrolog/spine/coordinates.py

- `_ROWS` costante: Each way in (stopped there, or in a declared night) uses its index, unioned: an `OR` across two tables walks every frame. The id breaks ties so the coordinates do not depend on the plan.
- `_rows` funzione: The stopped frames, and those an answer already settled.
- `frames_at` funzione: Ids of the unclear-site frames at one coordinates key.
- `unclear_coordinates` funzione: One row per place, never per frame: the answer is a fact about the place, valid for every night shot there, including future ones. Nights are in the zone of those coordinates.

## backend/astrolog/spine/copies.py

- `_COPY_OF` costante: Frame row keys: its id, the frame it copies.
- `_ID` costante: Frame row keys: its id, the frame it copies.
- `_shot` funzione: What makes two files the same shot: start time, camera as written, exposure.
- `decide` funzione: `(copy of, twins to redo)`; `rows`: broods sorted by shot, with the scan's mark. Twins done pointing elsewhere are redone: a raw arriving after its copy would count twice.

## backend/astrolog/spine/counts.py

- `AGGREGATE` costante: The same count when grouping, and the order: most time first.
- `ALONE` costante: Frames no confirmed mosaic took and no open project holds: a mosaic's frames count in its row.
- `CARRIED` costante: Kinds the frame carries in a column of its own; forgetting one where hours are tied or a piece is detached makes a merge crash.
- `CHOSEN_ONLY` costante: Kinds no capture software writes: on the frame only by the user's choice on its rig.
- `COUNTED` costante: SQL: frame `f` counts: not a copy, not set aside.
- `COUNTING` costante: SQL: panel `p` counts in its mosaic.
- `ON_THE_FRAME` costante: Kinds the frame names itself, each with its `<kind>_raw`; a copy of this list elsewhere would let a new kind be created but never renamed, so it is reborn as a duplicate.
- `ORDER_BY_TIME` costante: SQL: most integration first.
- `OUT_OF_PROJECTS` costante: Frames no open project holds (archivio.md: the Archive shows finished work).
- `PIECE_FRAMES` costante: SQL: every (piece, frame) pair, through the rig or the frame's own columns.
- `SHOWN_NIGHT` costante: A night on `n` whose frames the Selection all set aside leaves the lists; one with no frame yet (declared, waiting for a stage) stays as before.
- `Scope` classe: Which frames count when the user narrows by years (night dates), site or gear: a row tells what was asked. Values of one field are either; fields hold together.
- `Scope.sql` metodo: `(" AND ...", values)` on frames `f`, or `("", [])` when nothing narrows.
- `Subject` classe: What a count is grouped by: object, night, archive, rig, filter, mosaic, proposal, row, instrument.
- `UNTIMED` costante: SQL aggregate: how many frames lack an exposure time, as `untimed`.
- `_OF_MOSAIC` costante: SQL: frame `f` belongs to row `r`'s mosaic.
- `_ONE_COLUMN` costante: The column is derived from the link, so it can never be written differently from its `WHERE`.
- `_SPACERS` costante: A spacer no frame carries: it reaches the frames of the rigs that declare it (`rig_spacers`). A row value against the whole table, not a sub-select searched per (frame, piece).
- `_SUBJECTS` costante: Each subject needs its table already in the caller's `FROM`, except `archive`.
- `_THROUGH_RIGS` costante: (piece, frame) pairs, so all pieces are counted at once by grouping instead of one correlated sub-select per piece; `UNION` drops a frame reaching the same piece twice.
- `_WITH_RIGS` costante: For callers with `rigs g` already joined: the same link, without a correlated sub-select per pair.
- `_piece` funzione: A frame reaches a piece through its rig, which depends on the caller's `FROM`, or through the columns it carries, which never change.
- `column_of` funzione: Raises for links that are not one column (the whole archive, a piece reached two ways): grouping them on a column would count other frames.
- `counts_on` funzione: The three sub-selects `frames`, `integration_s`, `untimed` for that subject. `narrowed` is a `Scope`'s SQL: its values go three times, once per sub-select.
- `marks` funzione: `?, ?, ?` for the bar's choices: one criterion holds a few dozen at most.
- `of` funzione: Asked, never rewritten, so that whoever counts something else on the same frames ties them the same way.

## backend/astrolog/spine/declarations.py

- `ALIAS_KINDS` costante: The kinds the spine creates from a header: without a rule, a renamed piece comes back doubled on the next night. `filter` and `object` stay out: they map a spelling, never merge two.
- `CAMERA_SPECS` costante: Camera fields the files can also tell: the user's word lives here, since the column is detected and the spine recomputes it.
- `CameraType` classe: The words of the `instruments.camera_type` CHECK: the sensor. What sat in front when the file is silent is the signature's answer (`spine/signature.py`).
- `EntityType` classe: The words of the `declarations.entity_type` CHECK.
- `FOLDER_TYPE` costante: Whether frames that do not say what file they are are a light or a calibration.
- `FRAME_OBJECT` costante: Field of a frame's answer on what object it shows.
- `MOSAIC_FIELD` costante: Field of the user's answer on a proposed mosaic.
- `MosaicAnswer` classe: A no is an answer, or accepting would silence a wrong proposal; a yes is written as the target (`object_answer.target_value`). Not in `mosaic`: proposals must not import geometry.
- `NAME_KEYED` costante: Answer tables keyed by name, each with the key columns it carries.
- `NAME_KEYED_DERIVED` costante: Derived, keys written in: a rename requeues nothing, so they follow at once too. `project_offers` is not here: a merge would collide on its key, and `project_frames` rewrites it.
- `NOT_SAME_AS` costante: The "not the same piece" answer on a camera: one field per other camera, its name in field and value, so it follows a rename or merge (`follow_not_same_as`).
- `SIGNATURE_GEAR` costante: The field of each entity type's answer.
- `SpellingTakenError` classe: That name is already a spelling of another filter of yours: the scan takes it there.
- `TypeAnswer` classe: The user's answer on frames that do not say their type: lights or calibration.
- `UnknownTargetError` classe: The answer points at a catalog entry that does not exist.
- `_BOTH` costante: Both name keys: the setup's and the filter's.
- `_FORGET_FILTER` costante: Forgets every header spelling tied to a filter.
- `_RENAME` costante: Points a kind's header spellings at a new name.
- `_named` funzione: The name a rule gives a header value, else the value itself trimmed.
- `alias_target` funzione: `header_value` already keyed by `answer_key`.
- `answer_key` funzione: A filter matches exact, case and blanks aside (ADR 0031): `Filter (2)` is not `Filter`. Instruments drop dots and ASCOM indexes (`normalize_header_value`).
- `declare_coordinates` funzione: The site's name, not its id: ids are reused. A rename carries it along (`follow_site_rename`); a deleted site leaves it hooking nothing, and the app asks again.
- `declare_instrument_spec` funzione: Writes the user's value of one field on an instrument's card.
- `filters_changed` funzione: A filter or a filter answer changed: the written names are read again (`resolve`).
- `follow_filter_key` funzione: Moves the answers keyed by a filter's name to its new name.
- `follow_key` funzione: `column` is `rig_key` or `filter_key`. The kept key's own rows win, as for the name: a project merged onto a kept one goes, its goals with it.
- `follow_not_same_as` funzione: Without it the pair would ask again under the new name. A no already pointing at the new name is kept, and the old one goes.
- `follow_site_rename` funzione: A rename is another word, not another place (`domini/sito.md`).
- `forget` funzione: How many went: the question opens again.
- `forget_filter` funzione: The answers naming a filter that goes: its spellings are questions again.
- `instrument_id` funzione: Here, not in `gear`: `rigs` needs it too, and `gear` imports `rigs`.
- `instrument_ids` funzione: `instrument_id` of one name per kind, in one query; a kind with no piece is left out.
- `instrument_key` funzione: An instrument's declaration key: `kind|name`.
- `instrument_name` funzione: Learned rule, else the name as written. `normalize` and the gear question both read it: two readings would propose a renamed piece's old name and give birth to a second one.
- `instrument_namer` funzione: `instrument_name` for many raw values: the camera and optics rules read in one query.
- `instrument_names` funzione: `instrument_name` of one raw value per kind, the rules read in one query.
- `learn` funzione: Keyed once here, as the readers expect: a raw spelling would never match. A filter's target is your filter's name or a standard form; a standard spelling needs no answer.
- `name_keyed_rigs` funzione: Every setup key that some name-keyed answer or derived row still uses.
- `not_same_as` funzione: The declaration field saying a camera is not the same piece as `other_name`.
- `refuse_filter_key_taken` funzione: Two filters on one key (`Antlia 3nm`, `ANTLIA 3nm`) would split its frames: refused.
- `rename` funzione: Unlike `learn`, the rules leading to the old name follow: a rule points at a name, and one left behind points at nobody. Rename and merge are the same gesture here.
- `renamed_rig_key` funzione: The key with the piece renamed; `None` when the piece is not its optics or camera.
- `rig_key` funzione: A setup's key by name: `optics|camera|focal mm`, blanks for the missing parts.
- `rig_key_parts` funzione: `None` when unreadable: a name with a bar in it makes more than three parts, and where to cut is not guessed.
- `write_declaration` funzione: The one home for writes that replace the value; rewriting updates it.

## backend/astrolog/spine/filters_used.py

- `_RANK` costante: SQL `CASE` arms: each passband's place in `DISPLAY_ORDER`.
- `of` funzione: `{subject id: [{name, passband, frames, integration_s, untimed}]}`, in `DISPLAY_ORDER`. `alone`: frames outside mosaics (`counts.ALONE`); `scope`: the row's frames.
- `order_by` funzione: The `ORDER BY` terms for filters aliased `x`, in `DISPLAY_ORDER`, then by name; a band outside the vocabulary goes with the unknown.

## backend/astrolog/spine/folder_move.py

- `_FOLLOW` costante: OR REPLACE: a stale answer of another folder on the new key yields to this folder's
- `_FRAMES` costante: 0: no folder
- `_ROOT_KEY` costante: A folder's key, by id.
- `absorb` funzione: In caller's transaction, after `roots.absorb` moved the files: the typeless folders.
- `follow_answers` funzione: In caller's transaction, after `roots.move` (answer triggers match `root_key`): answers under old root take the new prefix; a folder registered inside did not move, its stay.
- `frames` funzione: Present files of a frame: what the user sees the folder hold.

## backend/astrolog/spine/frame_filter.py

- `BROAD_WORDS` costante: Words the app itself knows as a broad band: the list's forms and the rows' names. On colour they stay OSC even when a rename made them a rule (spina-normalize.md: colour camera).
- `NONE` costante: Standard form meaning "no filter".
- `OSC` costante: Standard form of the colour matrix as filter: no header writes it, so not a `StandardFilter`.
- `STANDARD_ROWS` costante: The row a standard form means, as it is born: the names the app showed before the one list.
- `Spelled` classe: What the scan wrote of a filter name: standard form, name, and whether an answer said it.
- `_ADOPT` costante: Gives a filter a standard.
- `_BROAD` costante: Standard forms of the broad bands, which become OSC on a colour camera.
- `_BY_NAME` costante: A filter and its band, by name.
- `_BY_STANDARD` costante: The filter holding a standard.
- `_S` costante: The standard forms a header can write, as the spine reads them.
- `_SPELLING` costante: What the scan wrote of the name, and whether an answer said it: an answer stays yours on colour.
- `_TAKEN` costante: A filter already named so, with its band, standard and "no filter" mark.
- `_said` funzione: Filter row of the spelling's standard or name, and whether its band is known.
- `by_name` funzione: Standard row, your filter, else a row with the band unknown: the question. `raw` says something (`unfiltered.says_no_filter`).
- `is_broad_word` funzione: On a matrix this is OSC, asked or not: no order of scans makes it a question.
- `on_colour` funzione: The matrix is the filter: a broad band becomes OSC, a screw-on one stays itself, an answer on a word the app does not know stays yours (spina-normalize.md: colour camera).
- `spelled` funzione: What the scan wrote of a filter name: standard form, name, whether an answer said it.
- `standard_row` funzione: Found by `standard`, not by name: renamed, it is still the one. Born when first used; a row already called so, with no standard and no other band, is the same filter.

## backend/astrolog/spine/frame_folder.py

- `COLUMNS` costante: SELECT list: the frame's root and subfolder.
- `JOIN` costante: Joins frame `f` to its first present file `p` and that file's folder `d`.
- `KEY` costante: SQL: the frame's folder key, root then subfolder.
- `KEY_OF_FRAME` costante: For a query that already has `frames f`.
- `_AFTER_EVERY_PATH` costante: `night/` runs to `night0`, `0` being the character right after the slash. Under the root, an empty BLOB, which SQLite sorts after every text.
- `_FIRST_FILE` costante: Sub-select: the frame's first file still on disk in a folder not retired.
- `_INSIDE` costante: The subfolder without its edge slashes.
- `_IN_FOLDER` costante: Searched from the folder, by index on its files: starting from the frames would rebuild the folder of every frame in the archive at each answer.
- `_ROOT_KEY` costante: Root path, forward slashes, none trailing.
- `_SUB` costante: `rtrim` strips from the right every character that is NOT a slash, i.e. the file name, leaving `night/M51/`; a file in the root has no slash and leaves it empty.
- `counted` funzione: Largest first. A folder left at zero asks nothing: only copies are there, and a question on zero frames makes no sense.
- `folder_key` funzione: Also what is shown. Always forward slashes: Windows accepts them, and the system separator would make two machines disagree.
- `frames_in` funzione: Copies included, with the file type: the answerer picks which to requeue.
- `group_of` funzione: Created with `fields` the first time.
- `key_of_path` funzione: Without the DB, for the scan that decides before writing the frame.

## backend/astrolog/spine/frame_proofs.py

- `FrameRig` classe: Optics and camera of some frames, as the user calls them: either can be missing.
- `Proofs` classe: Evidence beside a To-confirm question: the nights of a group's frames and their optics-camera pairs with frame counts, most used first.
- `_OF_OBJECTS` costante: What the triggers keep per object, night and rig (`object_proofs`): no frame is walked (#16).
- `_WAITING_SKY` costante: A frame back in line for the solver: the sky has not looked at it yet.
- `_assembled` funzione: Per owner: nights in order, optics-camera pairs by frames, most used first.
- `_sql` funzione: SQL counting frames per owner, night, optics and camera.
- `of` funzione: `owner` is a column of `f` (or of `source`); `where` an `AND ...`. Rigs most used first.
- `of_objects` funzione: `of(conn, "f.object_id")`, read from what is written.
- `waiting_for_sky` funzione: The objects with some frame the solver has not looked at yet.

## backend/astrolog/spine/gear.py

- `FILTER_FIELDS` costante: Every field a filter card accepts from the user.
- `FILTER_FRAMES` costante: Frames shot through a filter.
- `FILTER_SPECS` costante: A filter card's physical fields: size, thickness, mounted, made for fast optics.
- `INSTRUMENT_FIELDS` costante: Closed like the preference keys: a field that is not here does not get in.
- `MergeRefusedError` classe: A merge the spine refuses, with its reason: the route maps it to 422. Any other `ValueError` is a fault and stays one.
- `_DELETE_FILTER` costante: Deletes a filter, by id.
- `_FILTER_BY_ID` costante: A filter's row, by id.
- `_FRAMES_OFF_FILTER` costante: Unlinks every frame from a filter (filter_id set NULL), by filter id.
- `_SAVED_BANDS` costante: The bands saved on a filter.
- `_STANDARD_MOVES` costante: Gives a filter a standard.
- `_detach_from_frames` funzione: Without it the foreign key keeps the row from being deleted, and the whole Apply fails, taking the good answers with it.
- `_detach_rigs` funzione: Rigs are detected: `normalize` remakes them, identical or better, on the next pass.
- `_move_instrument_declarations` funzione: On a rename what moves wins: the new name holds only leftovers. On a merge the kept piece's card wins, and the absorbed one fills only what it left empty.
- `_rigs_using` funzione: The rigs whose key carries that piece's name.
- `_saved_band` funzione: What the filter's saved bands say, else unknown.
- `_set_fields` funzione: Updates a row's allowed fields among those given; whether any was there to write.
- `band_unknown` funzione: The "which filter is it?" question of the review page.
- `camera_specs` funzione: `{id: {field: value}}` of every camera: field by field, the user's word beats the files.
- `declare_filter` funzione: The canonical band derives from the bands it passes. Returns the frames to requeue: the band changes the answers downstream.
- `declare_instrument` funzione: A camera's pixel and colour go among the declarations: the column belongs to the files, and the spine rewrites it.
- `files_told` funzione: `{camera id: [field]}` the files said and you did not overwrite: only a camera's specs come from the files, every other card field is yours.
- `filter_mergeable` funzione: Never from "no filter" (a rule on "none" answers every camera); a standard row only into one of its band with no standard. The page offers these, `merge_filter` refuses the others.
- `filter_target` funzione: Whether a filter can receive a merge or be chosen as "one of yours": one home for the dropdowns and for whoever merges.
- `merge_filter` funzione: `into_none`: the answer "no filter" given when that row exists, the spelling joins it.
- `merge_instrument` funzione: The rule is learnt, the absorbed row and the rigs using it go, and the frames are requeued: `normalize` hooks them to the right piece.
- `mergeable` funzione: Only kinds with spellings to merge: without the rule the next scan would recreate the old one. The page offers these merges and `merge_instrument` refuses the others.

## backend/astrolog/spine/gear_create.py

- `create_filter` funzione: `is_none` for the "no filter" row, one in the archive; `standard` the form it means.
- `filter_declared` funzione: Named as a standard form (`Blue`, `Ha`), it is that row: mono frames writing it come here. A taken name is refused. `card`: brand, model and sheet (`gear.FILTER_FIELDS`).
- `filter_id_by_name` funzione: A filter's id by its exact name; None if no filter is called so.
- `instrument` funzione: Name only: `camera_specs` writes a camera's pixel and colour at the end of the pass, the rest is filled by whoever declares.

## backend/astrolog/spine/gear_delete.py

- `InRigError` classe: The optics or camera of a rig without frames: the rig is made of it.
- `InRigError.__init__` metodo: Keeps the rigs made of the piece.
- `InUseError` classe: Frames carry it: the route says how many and of which rigs.
- `InUseError.__init__` metodo: Keeps how many frames carry the piece and through which rigs.
- `_FILTERS` costante: Table of the filters.
- `_OWN_FILTER` costante: A real filter's name.
- `_drop` funzione: The derived rows go too, and the rigs' parts and numbers are written again.
- `_instrument_frames` funzione: Every frame holding it, copies too, by the link the hours use: through the rig, the columns the frame carries, and the spacers its rig mounts.
- `_users` funzione: Counted as the page counts them, written copies out; refused even on copies alone.
- `delete_filter` funzione: "No filter" is not a filter you own: not found. Raises LookupError, InUseError.
- `delete_instrument` funzione: Its card and its choices on the rigs go with it: born again with the name, it starts empty. Raises LookupError, InUseError, InRigError.

## backend/astrolog/spine/gear_numbers.py

- `_BINNINGS` costante: Each rig's light binnings, most frames last: the last row of a rig wins.
- `_COLUMNS` costante: Columns of a piece's or rig's numbers.
- `_GUIDES` costante: Part kinds that guide: scope or OAG, one guide per rig.
- `_ONE_OF_A_KIND` costante: The parts a number reads, besides optics, camera and the guide.
- `_PARTS` costante: Each rig's parts with a piece, no software, filter or spacer, in card order.
- `_binnings` funzione: Each rig's most used binning over its lights; a tie goes to the smaller.
- `_cards` funzione: Every piece's card, a camera's file-told fields under the user's word.
- `_labels` funzione: What names a rig away from Gear: the Weather reads it here, it does not know the spine.
- `_rig_card` funzione: A rig's cards together: optics, camera, guide, spacers and its one-of-a-kind parts.
- `_used` funzione: Per rig and kind, the part a number reads: the one you chose, else the most used. The guide is one, scope or OAG: the chosen one, else the most used of the two.
- `write` funzione: Rewrites `gear_numbers` whole: each piece's numbers, each rig's numbers, pieces, label.

## backend/astrolog/spine/gear_usage.py

- `BAR_FLOOR_PCT` costante: A bar is never thinner than this, or a short one would vanish. board Attrezzatura, v82
- `PART_KINDS` costante: Every kind of part a rig card lists, in the card's order: the words of the `rig_parts.kind` CHECK.
- `USAGE` costante: What a usage row counts: frames, seconds, frames without exposure time.
- `UsageRow` classe: A `gear_usage` row but its position, in the table's column order.
- `UsageSubject` classe: The words of the `gear_usage.subject` CHECK.
- `_ADD_ROW` costante: Writes one usage row; a rig's takes the next place in the rigs' order.
- `_ALWAYS` costante: Optics, camera and spacers always have hours: they pass through the rig, which the spine derives from every frame. For the others it depends on the archive (`_with_hours`).
- `_BARS` costante: Rigs and filters each one group, pieces by kind: the board's bars, on the most used of the group.
- `_COLUMNS` costante: The `gear_usage` columns written whole.
- `_COUNTS` costante: Frames grouped once per list, not a correlated subselect per row, with `counts`'s link.
- `_FILTERS` costante: Usage of every real filter, most integration first.
- `_INSTRUMENTS` costante: Usage of every instrument through its frames.
- `_PARTS` costante: SELECTs of a rig's parts and their frame counts, one per kind.
- `_PART_COLUMNS` costante: Columns of `rig_parts`: the part, its frames, whether chosen, its card order, filter ring share.
- `_PIECE_KINDS` costante: Piece kinds a frame links in a column of its own, in the rig card's order: mount, then the kinds the frame names, then those only the user chooses.
- `_PIECE_PART` costante: What a rig's frames used besides optics and camera, in the card's order. Written copies do not count, as in the hours; "no filter" is not a filter you own.
- `_RIGS` costante: Usage of every rig, most integration first.
- `_SKY` costante: Plate scale and field of each solved frame of the listed rigs.
- `_SKY_FIELDS` costante: A rig's measured sky: plate scale in arcsec per pixel, field width and height in degrees.
- `_SPACER_USAGE` costante: Usage of every spacer, through the frames of the rigs that carry it.
- `_USED` costante: SELECT list of a piece's usage, zero when no frame used it.
- `_add_row` funzione: A rig goes at the bottom of its list, which runs from the most used: at the top, with zero hours, it would lie.
- `_filters` funzione: Every filter's usage but "no filter", most used first.
- `_instruments` funzione: Every piece's usage; NULL hours for a kind no frame names.
- `_parts` funzione: Kind by kind in the card's order, each from the most used; the position runs per rig. A part the user chose says so, and is listed even before a frame carries it.
- `_rigs` funzione: Every rig's usage, most used first, with the median scale and field of its solved frames.
- `_ring` funzione: Each filter's slice of the rig's ring, in percent of its filtered frames; none without.
- `_row` funzione: A usage row from a counted row: counts NULL when not `known`, sky only if given.
- `_with_hours` funzione: A kind the frame names itself counts only if some frame names it: a wheel no file ever wrote has not done zero hours, it has hours the app cannot know.
- `add_new` funzione: A filter's or rig's hours are always known: the frame names its filter and its rig.
- `add_piece` funzione: Only its own row: recounting the whole archive inside the request that creates it would cost seconds.
- `restore_rigs` funzione: Your rigs a merge deleted come back with their usage row, or the page would not list them.
- `write` funzione: Redone whole: a frame changing rig moves four rows, one by one would get one wrong. Only rigs keep a position (`counts.ORDER_BY_TIME`); the page orders the rest on its own.
- `write_bars` funzione: After every write of the usage: one row moving changes the bars of its whole group.
- `write_fields` funzione: The rigs' fields on the comparison frame: one rig measured anew moves every box.
- `write_parts` funzione: Alone after a choice on a rig, so the page reads it before the frames are reworked. The rig's numbers come after: they read the parts.
- `write_spacer_usage` funzione: After a rig's spacers change: theirs are the rig's hours, so only they are recounted, not the archive inside the request.

## backend/astrolog/spine/group.py

- `COUNTS` costante: What the group stage counts in its done event.
- `GroupReason` classe: Why a frame stays out of a session: a code, never a sentence.
- `_MOON_FALLEN` costante: Log: the nights' Moon rows not written.
- `_Placed` classe: Where a frame goes: the site, its night in the site's zone, whether the user said it.
- `_lend_to_earlier` funzione: Earlier frames without a place near this round's nights: a site lent, or taken back. Detached first, or one now waiting keeps its old night; counted apart, the receipt counts this round.
- `_lent` funzione: The site of the frames of its night that say where, if they name one (ADR 0026); each night is tried in its own site's zone. None: home, as for any frame without a place.
- `_night` funzione: `declared` when the site came from the user's answer, even "I was home": such a night is moved by nobody, neither a home move nor the sweep, unless its site's zone changed (#16).
- `_one_frame` funzione: Puts one frame in its night and session, or marks it waiting with the reason.
- `_session` funzione: Id of the session of that night, object and rig, created and counted if new.
- `_sweep` funzione: At the end, unlike `identify` which frees unique names: here sweeping first would delete a night and recreate it with a new id. Sessions first, or an emptied night stays a whole run.
- `_where` funzione: What the frame lacks before what the app lacks, or the user fixes the wrong thing. The user's answer for those coordinates beats a nearer site declared later.
- `_with_timezone` funzione: The frame placed at the site on its night in the site's zone; a reason if no zone.
- `group_frames` funzione: One event per frame, then the receipt.

## backend/astrolog/spine/group_store.py

- `_DROP_EMPTY_NIGHTS` costante: Deletes nights no session or frame holds, unless declared and cut in their site's zone.
- `_FRAME` costante: What grouping reads of a frame: date, object, rig, place.
- `_LENDING` costante: Site and date of nights between two dates with a frame that says where it was shot.
- `_NEAR_LENDERS` costante: Earlier frames without a place, one day around the nights this round's placed frames touched; only the waits a lent site can end, or a whole round of `waiting` would be counted again.
- `_NO_PLACE` costante: SQL: frame `f` does not say where it was shot.
- `_PLACED` costante: SQL: frame `f` says where it was shot.
- `_RECUT` costante: Records the time zone a night is now cut in, by night id.
- `create_night` funzione: Cut with the site's zone of now, written beside it (`cut_tz`).
- `create_session` funzione: Id of a new session for that night, object and rig.
- `detach` funzione: Whoever requeued these frames said the old night and session no longer hold.
- `drop_empty_nights` funzione: A night the user declared stays while empty, its frames may wait for another stage; unless cut with a zone its site no longer has: that cut is wrong, the answer lives in declarations.
- `drop_empty_sessions` funzione: Deletes sessions no frame points to; how many went.
- `frame` funzione: What grouping reads of a frame: date, object, rig, coordinates.
- `lending_nights` funzione: Nights between two dates with at least one frame that says where it was shot.
- `near_lenders` funzione: Ids of `_NEAR_LENDERS`; one without a readable date is always among them, it has no day.
- `night` funzione: A site's night on a date, with the zone it was cut in; None if not there.
- `placed_first` funzione: Frames that say where first: their nights exist when the others look for one.
- `recut` funzione: Records the zone a night is now cut in.
- `session` funzione: A missing rig compares as the schema's key does, or two rigless frames would not meet in the same session.
- `set_frame_group` funzione: Links a frame to its night and session.

## backend/astrolog/spine/header_asks.py

- `_JUDGE` costante: Writes a frame's three judgements.
- `_RAW` costante: The raw header columns the judgements read.
- `_UNJUDGED` costante: Frames with a judgement still missing, and their header words.
- `_judged` funzione: A frame's row with its three judgements added.
- `fill` funzione: Frames the scan left unjudged (NULL), or whose header it rewrote.
- `names_the_optics` funzione: `TELESCOP` written, by a software that does not put the mount there: the same reading as `normalize_rig.rig_for_frame`.
- `of` funzione: From the raw header, 0 or 1: camera to ask, says no filter, names the optics.

## backend/astrolog/spine/home_nights.py

- `_OF_NIGHTS` costante: Frames on any of the nights in a JSON list.
- `_OF_PLACE` costante: Frames at given coordinates whose written zone is not the given one.
- `_PLACES` costante: Header coordinates of frames whose written zone is not the given one.
- `_REWRITE` costante: Writes a frame's local night and the zone it was cut in.
- `follow_home` funzione: Into home's zone now (UTC without a home), only where the header's coordinates give no zone; comparing with the written zone makes a second call a no-op. Touched nights are redone.

## backend/astrolog/spine/identify.py

- `CANDIDATES_LIMIT` costante: How many sky candidates a frame lists.
- `COUNTS` costante: What the identify stage counts in its done event.
- `_FILE_OBJECT` costante: Row key of the object read from the file's name.
- `_FINGERPRINT` costante: Frame row key of its fingerprint, the key answers are kept on.
- `_FOUND_KEY` costante: Frame row key of the key the object was found under.
- `_NO_SLUG` costante: Warning text when the user's word points to a catalog slug that does not exist; read by nobody.
- `_OBJECT_RAW` costante: Frame row key of the object name as the header writes it.
- `_TO` costante: Extra key of the `_NO_SLUG` warning: the missing slug.
- `_as_the_user_said` funzione: The decision after the user's corrections, followed as a chain: a later one overrides. Nothing under what was found: the key the frame had without the catalog, `named` (#14).
- `_at_round_end` funzione: Rewrites what a name move affects.
- `_bodies_placed` funzione: The Moon or planet centred in each solved field, and the comet or asteroid pointed at, for the whole round. The site the header says, else the home: `group` lends the night's later.
- `_file_name_kept` funzione: The file name's target, kept only where it cannot mislead (ADR 0026): a moving designation, or an entry the sky also sees. Else the sky decides, or the unnamed group proposes it.
- `_minors_pointed` funzione: Only with the orbits downloaded (`orbits.fetch`); a field of unknown size has no centre.
- `_named_by_rule` funzione: `(name, entry, ruled)` after the learned rules.
- `_one_frame` funzione: The frame's outcome in one transaction: what is done stays done even on a later failure.
- `_said_site` funzione: Latitude and longitude the frame's header gives, degrees; None if either is missing.
- `_sweep` funzione: After the detach and at the start, not the end: the names it frees go to this same pass.
- `_to_minor_key` funzione: A free name that is a designation the local orbits hold goes to that body's key, from the header, a rule or a correction alike: one comet, never a second object beside it.
- `_towards` funzione: The decision moved onto `value`, a catalog slug or a free-text name.
- `_users` funzione: Born from the user's own word: `user`/`user`, which also locks it.
- `_with_added` funzione: An added object the field holds competes first, as its name confirmed by the sky; one outside the field stays out, and the sky disagrees as for a catalog name (ADR 0026).
- `candidates` funzione: Catalog entries competing for this frame, best first, each with `score` and `in_frame`.
- `catalog_entry_of_name` funzione: The entry a name points to as a header name without sky would: learned rules first.
- `identify_frames` funzione: Links every frame waiting on this stage: one event per frame, then the receipt.

## backend/astrolog/spine/identify_bodies.py

- `FAINTEST_TARGET` costante: What a frame aims at, at its instant: brighter than the BAA's lists, per kind. Without a magnitude (an MPC comet with no H) nothing says it was visible: not a target.
- `InField` classe: The Sun, Moon or planet in a frame's field, and whether the site it was placed from is the frame's.
- `MinorPointed` classe: A comet or asteroid in a frame's field and its distance from the centre.
- `POINTED_CAP_DEG` costante: On a wide lens a quarter is degrees, and a comet of magnitude 18 sits in that much sky.
- `POINTED_SIDE_FRACTION` costante: the inner half of the short side, across
- `_off_centre` funzione: Squared tangent-plane distance of a body from the frame centre, degrees squared.
- `in_the_field` funzione: The body whose centre is inside, the nearest the centre if two (a conjunction). A disc only grazing the edge is not the frame's subject.
- `minor_pointed` funzione: The comet or bright asteroid nearest the centre, inside the pointed cone.
- `pointed_radius_deg` funzione: Radius of the pointed cone, degrees: a share of the short side, capped; None without size.

## backend/astrolog/spine/identify_decide.py

- `Branch` classe: Which path the identification took: a body, a moving object, name and sky, sky or name alone.
- `DOUBT` costante: The only confidence that is a QUESTION: `high` is a way of knowing, not a doubt.
- `Decision` classe: A catalog `slug` or a free `name`, never both; `nothing` carries neither. A body is a slug of `vocab.bodies`, named by the language at link time.
- `IdentifyReason` classe: Why a frame got no object: no name and no sky, or the user said it is not an object.
- `IdentityConfidence` classe: How sure a frame's object is: certain, high, low, or said by the user.
- `IdentityMethod` classe: How a frame's object was found: coordinates, name, file name, ephemeris, or the user.
- `_RANK` costante: Confidence ranking, from the best; `user` is absent, it never competes. only the order counts
- `_between` funzione: True angular distance, not the difference of offsets from the center, which can cancel.
- `_from_the_sky` funzione: Decision with sky candidates: name confirmed, name doubted, ambiguous, or sky alone.
- `_the_body` funzione: Certain alone; it asks when the Moon's site is a guess, or a catalog object is also inside the field (which of the two did the user point at?).
- `_the_minor` funzione: A catalog object nearer the centre was the aim, not the comet passing by. Farther out, or with the frame naming another comet, the comet wins but asks, unless the frame names it.
- `confidence_after` funzione: `low` is absorbing (a doubt persists until answered); otherwise the best of the two.
- `decide` funzione: `hit`: catalog entry of `raw_name`; `cands` best first; `body` the Moon or planet centred in the field, else the comet or asteroid pointed at. Only a name the sky confirms beats it.

## backend/astrolog/spine/identify_geometry.py

- `MIN_SEARCH_RADIUS_DEG` costante: At least `identify_score.SCALE_CAP_DEG`: an entry whose ranking scale reaches the pointing must be in the cone.
- `frame_radius_deg` funzione: Half-diagonal of the stored rectangle, not recomputed from the sensor's pixels.
- `frame_shape` funzione: Rectangle with size and rotation known, else circle; None without a centre.
- `in_axes` funzione: `(east, north)` in the axes of a field rotated by `rotation_deg`.
- `in_frame` funzione: `None` without sky; the object's own radius widens the frame.
- `overlaps_frame` funzione: False only for a real miss: a missing size or field keeps the candidate.
- `reach_deg` funzione: Largest center separation at which the object still touches the frame.
- `search_radius_deg` funzione: Never below the floor: on a narrow field a large, off-center subject would otherwise fall outside the search.
- `tangent_offset_deg` funzione: `(east, north)` on the tangent plane at the center, `None` on the opposite side of the sky. True gnomonic projection, not the cos(dec) shortcut.

## backend/astrolog/spine/identify_link.py

- `_name_it` funzione: Names a newborn object; returns how many of its names another object already owns.
- `_restate` funzione: Confidence when another frame links: an existing `user` lock is never touched; otherwise a `user` carried by the NEW frame is always written.
- `entry_for` funzione: The catalog entry the decision picked, taken from what is already in hand.
- `hang` funzione: `(object id, locked)`, where the lock is the user's own word.

## backend/astrolog/spine/identify_score.py

- `AMBIGUOUS_SCORE_RATIO` costante: Ambiguity needs both: a competitive score AND an object distinct from the best.
- `AMBIGUOUS_SEPARATION_DEG` costante: Fallback, only when neither candidate carries a size.
- `CATALOG_PRIORITY` costante: Curated, well-known catalogs beat obscure ones; every code `designation.parse` gives has a tier.
- `CATALOG_PRIORITY_DEFAULT` costante: Only for names the parser cannot read.
- `Candidate` classe: A cone entry competing for a frame; `in_frame` is `None` without sky.
- `NESTED_SCORE_RATIO` costante: Nested pair (one inside the other): asked only this close, else the piece is no rival.
- `SCALE_CAP_DEG` costante: Ceiling of the radius that scales a candidate's separation, deg.
- `SEP_FLOOR_DEG` costante: Floor: the solver's error, below which two candidates can't be told apart. Ceiling: a huge object need not "contain" half a constellation.
- `W_CATALOG` costante: Score weight of the catalog's tier.
- `W_CENTERING` costante: Score weight of nearness to the field centre, within reach.
- `W_CONTAINMENT` costante: Score weight of the separation against the object's own radius.
- `W_MAGNITUDE` costante: Score weight of brightness.
- `W_SIZE` costante: Score weight of apparent size.
- `_is_inside` funzione: Same subject: closer than the larger radius (or the fallback) and within the frame radius, beyond which asking beats linking silently; an unknown field sets no bound.
- `_magnitude_term` funzione: 0..1, brighter is higher; missing is 0: neutral would name M 101 after its HII (ADR 0038).
- `_size_term` funzione: 0..1 on the log of the size.
- `catalog_priority` funzione: Weight of a designation's catalog in the score; the default for unknown or unparsed.
- `centering_term` funzione: How present the candidate is: 1 centered, 0 at the edge of reach, neutral if unknown.
- `is_ambiguous` funzione: Does the second really contend? One inside the other needs a near tie, or a nebula and its own cluster would always go to confirmation.
- `ranking_scale_deg` funzione: The clamped own radius: a scale that ranks candidates, not an acceptance tolerance.
- `score_candidate` funzione: Weighted score of a sky candidate: containment, centering, magnitude, size, catalog.

## backend/astrolog/spine/identify_store.py

- `_DESIGNATED` costante: Whether a minor body is in the local MPC copy.
- `_FRAME` costante: What identify reads of a frame: header and file-name object, fingerprint, found key.
- `_MOMENTS` costante: Solved, dated frames: time, exposure, header coordinates, measured field; ids appended.
- `_ORBITS` costante: Every local MPC orbit line, with its kind.
- `add_name` funzione: True if the object ends up with the name; False only when another object owns it. Kept here so the caller does not repeat the ownership query.
- `create_object` funzione: Id of a new object, with its catalog slug and how it was identified.
- `detach` funzione: Unlinks the object from these frames: a derived value, and the caller has said the old one no longer holds.
- `drop_empty_objects` funzione: Drops objects with no frames (names and sessions follow by CASCADE), `user` ones too: the user's word lives in `declarations`, not in the object.
- `frame` funzione: The header's own object name, and the fingerprint the user's word on the frame hangs on.
- `has_minor` funzione: Whether the local MPC copy holds this designation.
- `minor_orbits` funzione: The local copy of the MPC's orbits (`orbits.fetch` writes it); empty until downloaded.
- `name_owner` funzione: Which object already owns this name, if any: one name, one object.
- `object_by_name` funzione: The object owning one of its names; None if no object has it.
- `object_by_slug` funzione: The object of a catalog slug; None if none.
- `set_empty_cone` funzione: Writes whether the frame's sky had no candidate: 1, 0, or None without a sky.
- `set_found_key` funzione: Writes what identify had found for a frame the user called "not an object".
- `set_frame_object` funzione: Links a frame to its object.
- `set_identity` funzione: Rewrites how an object was identified, how sure, and when.
- `sky_moments` funzione: The solved, dated frames of a round: when, from where the header says, and the field.
- `wcs` funzione: The measured sky, or `{}` if unsolved; a dict, not a Row, because the geometry reads it with `.get()`.

## backend/astrolog/spine/inventory.py

- `COUNTED` costante: the row is there once counted: a LEFT JOIN without it reads not yet
- `_BANDS` costante: Every filter's bands with their width, nm.
- `_BRANDS` costante: "ZWO" and "Zwo" are one maker: the first written spelling stands for both
- `_DECLARED_BIAS` costante: The bias the user declared per camera spelling and offset, ADU.
- `_FIELDS` costante: Widest first: on the frame the narrow boxes sit over the wide ones.
- `_FILTERS` costante: "No filter" is the row marking a frame with no glass in front, not a filter you own.
- `_INSTRUMENTS` costante: Every instrument with its usage, by kind then name.
- `_IN_RIGS` costante: The rigs holding a piece: as a part (`rig_parts`), or as their optics or camera, with the rig's frames. Whoever deletes reads it before the gesture.
- `_MAKERS` costante: Each rig's optics and camera ids: the pieces that make it.
- `_NUMBERS` costante: The written numbers of every piece or every rig.
- `_OFFSETS` costante: A camera's offsets as `night_measures.rebuild` wrote them (ADR 0048, 0049).
- `_PARTS` costante: The name is the piece's now, not the one it had when counted: a rename reads at once.
- `_RIGS` costante: The order the counter wrote (`position`, most used first); a row not yet counted goes last.
- `_USAGE` costante: SELECT list of a piece's written usage: hours, field, bar, whether counted.
- `_biases` funzione: Per camera, each offset its files write with frames and declared bias; no offset first.
- `_in_rigs` funzione: Per piece or filter, the rigs holding it, with their frames and whether chosen.
- `_numbers` funzione: What `gear_numbers` wrote: a row not yet written reads as none, never recomputed here.
- `_refused` funzione: The DELETE's refusal, from the counted frames: `gear_delete` refuses the same way.
- `_row` funzione: A row as a dict, `counted` as a boolean.
- `brands` funzione: The makers already written, for "altra" in the card's Marca.
- `camera_biases` funzione: One camera's offsets, each with its frames and declared bias.
- `camera_spellings` funzione: The camera and offset pairs its files write: where a bias declared on the page goes.
- `fields` funzione: The rigs' boxes on the comparison frame and the Moon on it, as `write_fields` wrote them.
- `filters` funzione: Every owned filter as the Gear page reads it: card, usage, bands, rigs, refusal.
- `instruments` funzione: Every piece as the Gear page reads it: card, usage, numbers, rigs, refusal, biases.
- `no_hours` funzione: A mount, reducer or guide scope without frames is not "the files are silent": no rig carries it yet, even where others of its kind have hours.
- `rigs` funzione: Every rig as the Gear page reads it, most used first: name, usage, parts, numbers.

## backend/astrolog/spine/moon_calendar.py

- `COLUMNS` costante: Columns of a site's Moon night: phase, dark time with and without Moon, its event, Sun down.
- `VERSION` costante: a counter, not a rule
- `_in_zone` funzione: A time span as ISO start and end in the given zone; two None without a span.
- `basis_of` funzione: What a written night depends on beyond its place: formula, zone, the rule (#141).
- `nights_of` funzione: From the first of this month to the last of the next.
- `rebuild` funzione: Replaces all the site's Moon nights with the given dates: phase, dark hours, main phases, step.
- `refresh` funzione: The Moon rule changed: the same nights again, at once. Its floor moves the dark without the Moon, so the sky is recomputed, not only the steps.
- `step` funzione: Rewrites only when a night is missing or the site moved; True when it did. Without a site or a zone there is no sky to compute.

## backend/astrolog/spine/mosaic.py

- `Changes` classe: What a run did to the links: panels that took another rig, and where each panel stood before a merge moved it (None: born in the run), so a split gives the answer back.
- `_BAND` costante: A rig's panels within a declination band.
- `_DROP_DEAD_KEYS` costante: Clears frames' mosaic keys whose mosaic no longer has two panels.
- `_DROP_MOSAIC` costante: Deletes a mosaic.
- `_DROP_PANEL` costante: Deletes a panel.
- `_FOLD` costante: Moves every panel of one mosaic into another.
- `_FRAMES` costante: In shooting order. Copies are not another frame.
- `_GROWING` costante: The listed panels that are in a mosaic and count in it.
- `_KEYS` costante: The keys of the listed mosaics.
- `_LEAVE` costante: Unlinks the listed frames from panel and mosaic.
- `_LIVE` costante: Which of the listed mosaics still exist, by id.
- `_MOSAICS_OF` costante: The mosaics of the listed panels.
- `_NEW_MOSAIC` costante: Id of the mosaic with this key, created if new.
- `_NEW_PANEL` costante: Opens a panel on a rig with its sky and radius.
- `_Opened` classe: A panel, and the fingerprint of the frame that opened it: a new mosaic's last key.
- `_PANELS_IN` costante: A mosaic's panels.
- `_PANELS_LEFT` costante: The panels of the listed frames.
- `_PANEL_COLUMNS` costante: The panel columns the placing reads.
- `_PANEL_RIG` costante: A panel's rig and its mosaic's key.
- `_SET_PANEL` costante: Puts a frame in a panel.
- `_SKY` costante: A frame's or panel's measured sky: centre, field size and rotation, degrees.
- `_SWEEP_MOSAICS` costante: Deletes mosaics without panels.
- `_SWEEP_PANELS` costante: Deletes panels without frames, returning their mosaics.
- `_TAKE_RIG` costante: Gives a panel a new rig once none of its frames is on another.
- `_TWIN_FRAMES` costante: Moves a twin panel's frames onto the panel that absorbs it.
- `_TWIN_MOSAIC` costante: A twin panel's mosaic.
- `_absorb` funzione: The same framing, now in the same mosaic: one panel, not two.
- `_alive` funzione: Whether a mosaic with this key still has a panel.
- `_attach` funzione: Binds what it touches only if it, and every panel counting there, would count; else goes alone beside the longest panel it touches: stray frames never join two mosaics.
- `_band` funzione: The rig's panels within reach in declination, never the archive; right ascension is left to the geometry. The rig's widest radius is asked once per run.
- `_binds` funzione: Whether a touched panel can bind: free, or counting in its mosaic.
- `_group` funzione: A touched panel stands in its mosaic, or alone if free.
- `_groups_around` funzione: The work of every panel of the mosaics touched, and of each free panel touched.
- `_grow` funzione: A panel that started counting, or took another rig, binds the mosaics of that rig it now touches, if no counting panel stops counting in the union.
- `_grow_one` funzione: Merges a panel's mosaic with the touched ones and twins of its rig, if all still count.
- `_join` funzione: The new panel, and the free ones it touches, into the mosaics it touches, or a new one.
- `_live` funzione: The given mosaics that still exist, by id.
- `_merge` funzione: Into the oldest answered mosaic, or the oldest; it takes only the unanswered others: two user answers never merge silently. A panel already in an answered mosaic keeps it.
- `_mosaics` funzione: The mosaics the given panels are in.
- `_mosaics_of` funzione: Asked before the empty panels are removed.
- `_new_key` funzione: The oldest frame's fingerprint, fixed at birth, never a live mosaic's key: a frame that changed rig carries its old mosaic's key, and reusing it would join the two across rigs.
- `_open` funzione: Id of a new panel opened on the frame, joined to the panels it partly overlaps.
- `_stays` funzione: A frame that changed rig stays if its mosaic has an answer, the panel taking the new rig once all its frames have it; otherwise it re-places and joins that rig's mosaic there.
- `_sweep` funzione: An empty panel would still bind its neighbours: the mosaics that lost one are asked again whether they still hold together.
- `_take_free` funzione: Moves the given panels into the target mosaic.
- `_write_key` funzione: Only a yes writes the key, and not on panels that do not count: those frames keep their object.
- `answer_of` funzione: The user's answer on a mosaic, by key; None if unanswered.
- `leave` funzione: The mosaics they leave, to reweigh with `settle`: after the detach nothing says so any more.
- `place` funzione: A panel is measured on the frame that opened it: without a fixed anchor, a chain of steps under the threshold would walk across the sky.
- `settle` funzione: Only the mosaics frames reached or left. Links are looked at again only where a panel left, stopped or started counting (`docs/domini/mosaico.md`), in a fixed order with no loop.
- `write_answer` funzione: `decl.MosaicAnswer.NO` or the target. A mosaic that is gone or down to one panel is a stale page, and raises: an answer to nothing would sit there unseen.

## backend/astrolog/spine/mosaic_describe.py

- `_catalog_name` funzione: The nearest entry the centre falls in, else the nearest.
- `_mean_direction` funzione: The mean of unit vectors, which does not break at RA 0/360.
- `_most_frames` funzione: Name of the object most of the mosaic's counting frames show; empty if none.
- `describe` funzione: The catalog entry the centre falls in, or the nearest within the mosaic; without one, the subject with the most frames.

## backend/astrolog/spine/mosaic_geometry.py

- `Relation` classe: How two solved fields lie: apart, overlapping, or one inside the other.
- `SAME_POINTING_FRACTION` costante: Half-diagonal fraction: degrees would fit one focal length. N.I.N.A.'s dithering example is 1.2%, the narrowest panel step (half a field) 83%: a quarter leaves 20x margin one side, 3x the other.
- `_between_circles` funzione: Without even the sides the radius is unknown, and it overlaps: a wrong proposal costs a click, a lost panel goes unseen.
- `_between_rectangles` funzione: Separating axis theorem on oriented rectangles: rotation alone changes the answer. In A's sensor axes, so B keeps only its relative rotation; four axes are enough.
- `overlap` funzione: `None` without a sky. `nested` is the same shot redone, or dithering, and not a mosaic. On the true tangent plane: near the pole the cosine approximation is far off.
- `same_pointing` funzione: Rectangles cannot tell dithering from adjacent panels. Without sides never the same, as a silent merge is the worst harm; the smaller field decides, where an offset weighs most.

## backend/astrolog/spine/mosaic_proposals.py

- `LIVE` costante: A single panel is a subject shot normally. The rule for readers, answerers and the key sweep.
- `PANEL_FRAMES` costante: The frames of the panels that count: whom a mosaic touches, and whom `mosaic_describe` names it after when the catalog has nothing.
- `Proposal` classe: A mosaic as the page proposes it: the fields of `MosaicCandidate`.
- `_MOSAICS` costante: Every live mosaic with its answer, panels, rig and frame counts.
- `_RIG` costante: A rig changes panel by panel (`mosaic._stays`): the mosaic says the one of its longest panel.
- `_SUBJECTS` costante: Each panel frames a different part of the complex, identified as a different object.
- `candidates` funzione: Oldest first, with the answer given and the name the user said; an answered one stays, so one can change one's mind.

## backend/astrolog/spine/mosaic_split.py

- `MOVE_PANEL` costante: Moves a panel to another mosaic.
- `_HELD` costante: Whether a mosaic key is taken.
- `_KEY_PANEL` costante: The panel of the frame whose fingerprint is the mosaic's key.
- `_NEW_MOSAIC` costante: Opens an empty mosaic row on a key; returns its id.
- `_OLDEST` costante: Fingerprints of the listed panels' frames, oldest first.
- `_PANELS` costante: A mosaic's panels with their sky and whether they count.
- `_fresh_key` funzione: The oldest fingerprint no mosaic holds and no answer was given to: the part is a new question, and must not inherit one.
- `_keeper` funzione: Its own work: panels a merge of this run brought, or born in it, do not take the answer. Even, the part holding the key's frame, as a restored backup would (ADR 0017).
- `_parts` funzione: Connected by the relation `_join` binds with, in the order of their oldest panel.
- `_taken` funzione: Whether a mosaic holds this key or an answer was given to it.
- `split` funzione: The part with the most of the mosaic's own work keeps its row, key and answer; each other part is a new question. Panels that do not count go with the longest panel: they bind none.

## backend/astrolog/spine/mosaic_weight.py

- `Flips` classe: Panels that started (`up`) or stopped (`down`) counting, and the mosaics of the latter.
- `MIN_SHARE` costante: Equal time per panel or seams show (Astrophotography Magazine, Mosaic Images; Smart Scope Tonight, Mosaic Mode Explained; Chaotic Nebula). No number given: 25% of the longest panel doubles noise.
- `Work` classe: A panel's frames, their seconds, and how many of them do not tell their time.
- `_BY_MOSAIC` costante: The work of every panel of the listed mosaics.
- `_BY_PANEL` costante: The work of the listed panels.
- `_COUNTS` costante: Panel row keys.
- `_ID` costante: Panel row keys.
- `_MOSAIC_ID` costante: Panel row keys.
- `_SET_COUNTS` costante: Writes whether a panel counts in its mosaic.
- `_WORK` costante: Template: frames, seconds and untimed frames of each panel, by mosaic ids or panel ids.
- `_by_mosaic` funzione: Work rows grouped by mosaic, then by panel.
- `_rows` funzione: Rows of a work query for the given ids.
- `_work` funzione: A work row as `Work`.
- `counting` funzione: Panels weighing at least `MIN_SHARE` of the heaviest one.
- `holds` funzione: Every panel counting in its group still counts once they are one: else the merge would split again in the same run, and an answer would go with the smaller part.
- `of_mosaics` funzione: The work of each panel of the given mosaics, by mosaic then panel.
- `of_panels` funzione: The work of each given panel, by panel id; panels without frames left out.
- `shares` funzione: Time is weighed, frames only when one frame among them lacks its time, or a panel of such frames would weigh zero.
- `weigh` funzione: Writes each panel's verdict within its mosaic, and says which ones changed.

## backend/astrolog/spine/night_calendar.py

- `_FIRST` costante: Month (YYYY-MM) of the oldest shown night.
- `_LAST` costante: Month (YYYY-MM) of the newest shown night.
- `_MONTH` costante: Shown nights of a month with site, sky verdict and frame counts.
- `_RANK` costante: Night verdicts from best to worst.
- `_SHOTS` costante: Shown nights between two dates, any site, with their frame counts.
- `_best` funzione: The day's colour: its best night's verdict, as the sheet paints it.
- `_next` funzione: First day of the following month.
- `month` funzione: Days in order, each with its nights (two sites, two signs); `good` counts the go ones.
- `newest_month` funzione: First day of the newest night's month; without nights, tonight's.
- `shots` funzione: `{night date: [night]}` from any site, for the Moon calendar's star: where, which objects, how many frames and how long.

## backend/astrolog/spine/night_criteria.py

- `Chosen` classe: What the page asks: the object's text and the choices per criterion.
- `Key` classe: In the sheet's order (Notti.dc.html 249).
- `NO_FILTER` costante: the one value, as the SQL and the readers write it
- `NoFilter` classe: The key of the frames whose header names no filter: a choice of their own, last (sheet: "nessun filtro"); in the OpenAPI so the frontend's copy is checked against it.
- `SKY_UNKNOWN` costante: Sky choice of a night without a weather verdict.
- `Selection` classe: The nights that pass, newest first, and the criteria with their counted options.
- `_FACTS` costante: Constant fragments, hence the `
- `_FILTERS` costante: Every filter's name and band, in display order.
- `_FRAMED` costante: SQL: frame `f` is on a night, not a copy, not set aside.
- `_ORDERED` costante: The shown nights, newest first.
- `_SEARCHED` costante: Nights with a frame whose object has a name matching the typed text.
- `_SITES` costante: Every site's id as text, with its name.
- `_SKY_ORDER` costante: Order of sky choices.
- `_facts` funzione: Per criterion, each night's values: year, site, setups, filters, constellations, sky.
- `_labels` funzione: What a value shows besides itself: a site's name, a setup's name and parts, a filter's band. The order of the dict is the order of the options where the criterion has one.
- `_ordered` funzione: A criterion's options in display order: years newest first, sky by verdict, rest by label.
- `_searched` funzione: Ids of nights with an object matching the text; None for a blank text.
- `select` funzione: Every night's facts in six queries, counted here: a few hundred nights, a few dozen values. A chosen value no night holds stays listed, chosen, at zero.

## backend/astrolog/spine/night_detail.py

- `MILLION` costante: from here a distance reads in millions
- `WHOLE_MILLIONS` costante: from here without the decimal
- `_HOURS` costante: The last end is a start plus its exposure; one without exposure ends where it starts.
- `_OBJECTS` costante: A night's objects with their catalog facts and frame counts, most integration first.
- `_RIGS` costante: A night's frame counts per rig, most integration first.
- `_facts` funzione: An object's facts for the night: key, common name, type, constellation, distance, extent.
- `_rigs` funzione: The night's rigs with the frames and hours each took.
- `detail` funzione: None: no such night. `night` is left to the caller, who reads it as the list does.
- `distance` funzione: Light years whole, or millions with a decimal up to ten million.
- `rigs_with` funzione: The rig as the Gear page reads it, with what it took: rows of `rig_id`, `counts.AGGREGATE` and `counts.UNTIMED`, in the order to show.

## backend/astrolog/spine/night_measures_read.py

- `SERIES` costante: The columns of a frame of the series, `f` with JOINS; the caller adds FROM and WHERE.
- `SERIES_ORDER` costante: The series in shooting order, frames without a start last.
- `SERIES_WHERE` costante: Never measured (a broken file, a program not read, a compressed file): not in the series.
- `_FILTERS` costante: A night's filters among its measure groups, no-filter frames last.
- `_GROUPS` costante: A night's written measure groups.
- `_MEASURES` costante: A night's written measures, per group.
- `_NIGHT` costante: A night's site zone and measured sky brightness (SQM).
- `_OBJECTS` costante: A night's objects among its measure groups, most frames first.
- `_SERIES` costante: A night's measured series, in shooting order.
- `_STATES` costante: Frame outcomes shown as they are; any other reads as pending.
- `_judge_sky` funzione: The night's sets: sky brightness against its one site. Per filter the median mixes scales, no judgement (MisureFrame 242, `!multi`).
- `_stat` funzione: One measure of a group: median, quartiles, range, trend, verdict, or why it is silent.
- `_whole` funzione: Whether a group is the whole night: no object, no filter.
- `filters` funzione: In the app's one filter order; the frames naming none last, as in the Nights.
- `frame` funzione: One frame of the series, in its group, its start in the site's zone.
- `night_measures` funzione: None: no such night.
- `sets` funzione: Every written group with its measures. `column` is the group's own (object or night): with the filter it tells a group's rows among the ones the caller read.
- `sky_verdict` funzione: Sky brightness against the site's class: a class is wide, and a frame out of it has Moon, haze or lights (docs/domini/sito.md). None for other measures or without a site sky.

## backend/astrolog/spine/night_moons.py

- `COLUMNS` costante: Columns of a night's Moon row: what it was computed for, phase, dark time with and without Moon.
- `VERSION` costante: a counter, not a rule
- `_Night` classe: A night whose Moon row is stale: its date and the site's zone and coordinates.
- `_STALE` costante: A row that is missing, or was computed for another formula, place, zone, date or rule floor.
- `_darks` funzione: Dark and dark without the Moon over the floor, one call per site.
- `_phases` funzione: One call to the sky, at midnight in the site's zone; without a zone, or outside DE421 (a header's wrong clock), no Moon.
- `refresh` funzione: Only the stale rows, all at once; how many were written. Nothing stale costs one query.

## backend/astrolog/spine/night_rig.py

- `NIGHT_OF` costante: In SQL, not `clock.night_date`: it must be the grouping key, and with the zone written in the date the two languages disagree.
- `NightRig` classe: The camera a night names, and optics and focal only if the night says one.
- `_IN_NIGHTS_OF` costante: Header camera names of every frame sharing a night with the listed frames.
- `_RAW_OF` costante: The camera name as written in the header of each listed frame.
- `_rig_of` funzione: The night's rig if one camera only; optics and focal only if they agree on every frame.
- `asks_camera` funzione: Normalized as a learned rule is looked up: blanks or a bare ASCOM instance index are not a name.
- `in_nights_of` funzione: Camera-less frames in the nights of these camera-naming frames: their night's rig may have changed, so the caller requeues them.
- `night_rigs` funzione: Nights whose headers name one camera. Optics and focal only if the night says one: the ASIAIR's "no optics" is an answer too. `nights` spares reading the whole archive.
- `rig_of_night` funzione: The rig of the frame's local night, from the nights' rigs; None if that night has none.
- `rigs_by_night` funzione: One row per night and raw values, never per frame. `listed` keeps the nights of a JSON list, which are looked up through the index.

## backend/astrolog/spine/nights.py

- `AnswerAt` classe: Where a frame no night took is answered: one waiting for its site, or one with nothing to answer (no date), sent to the review page would find a list with nothing for it.
- `Empty` classe: Why there are no nights: five reasons, five answers (`docs/domini/notti.md`).
- `Observed` classe: What the weather's writer knows, passed in: the spine and `weather` do not import each other. `kind` of the observed rows; `arrives_on(night_date, zone)`, the day a young night's comes.
- `SiteFrom` classe: Where a night's site comes from: the frames' coordinates, home for frames without them, or the user's answer in To confirm.
- `_ANSWER_AT` costante: Where the user answers each reason a frame waits for its night.
- `_FOLDERS` costante: Whether any folder is declared and not retired.
- `_MONTHS` costante: Per night, for the months of a list: the hours of every night that passes, not of a page.
- `_NO_SKY` costante: Every field, empty, as the response shape wants them.
- `_OBJECTS` costante: Asked for the whole page at once, never per row.
- `_PAGE` costante: The listed nights with site, weather, Moon and frame counts, newest first.
- `_PLACED` costante: How many frames a stage has done.
- `_SLIVER_PCT` costante: Under this a bar would vanish and read as "no time"; the floor is for time, never for none.
- `_STOPPED` costante: `group` is the last stage to look at them: a frame another stage skipped stops here with its code.
- `_TOTALS` costante: Objects with or without a night: `identify` names them before `group` places them.
- `_moons` funzione: As `night_moons` wrote it (with its formula's version); a night without a zone, or outside DE421, is left out.
- `_shooting` funzione: Broadband dark the Moon left and the kind, by `levels.broadband_dark_s` and `shooting`; none without Moon or dark.
- `_site_from` funzione: Where a night's site came from: the user's answer, its frames' coordinates, or home.
- `_weather` funzione: `unknown` without the site's zone (no `arrives_on`, as no Moon); `unavailable` given up; `waiting` when young, with the day it comes, or the history has not reached it.
- `_with_bars` funzione: Each object's hours as a share of the night's longest, the first by `ORDER_BY_TIME`.
- `archive_totals` funzione: Only what lies inside a night, or the top number would not add up with the rows.
- `empty` funzione: What the user fixes first: the site before the answers, the answers before the wait.
- `months` funzione: Newest first: nights and hours of every listed night per month, not of a loaded page.
- `objects_of` funzione: `{night id: [object]}`, the most shot first: Nights and Moon calendar ask it alike.
- `page` funzione: The listed nights, most recent first; the criteria chose them (`night_criteria`).
- `reading_done_pct` funzione: Of the frames `group` has to place, how many it placed, rounded down: 100 only when none is left, and then there is no reading to tell.
- `shooting_of` funzione: `_shooting` for rows carrying their own `illumination_pct` (NULL: no Moon): a project's nights judged as the Nights page judges them.
- `still_reading` funzione: `group`'s residue, not the sum of stages: a frame stuck at `solve` would count three times, and `measure`, which nobody runs yet, would never reach zero.
- `waiting` funzione: By where the answer is given, largest first. An unmapped reason is `never`: better nowhere than the wrong place.

## backend/astrolog/spine/normalize.py

- `COUNTS` costante: Counters of the normalize stage's progress events and receipt.
- `_BAYER` costante: Frame row key: the Bayer pattern.
- `_COPY_OF` costante: Frame row key: the frame it is a copy of.
- `_FILTER` costante: Extra key of the vanished-filter warning (`_FILTER_GONE`): filter name.
- `_FILTER_GONE` costante: and a log line's text and keys, read by nobody
- `_FILTER_RAW` costante: Frame row key: the filter name as the header writes it.
- `_FOCAL` costante: Frame row key: the focal length in mm.
- `_FRAME_ID` costante: Extra key of the vanished-filter warning (`_FILTER_GONE`): frame id.
- `_ID` costante: Frame row key: its id.
- `_ROUNDS` costante: a frame put on a rig reads its camera's pixel: its focal can move it once more
- `_Round` classe: Decided once before writing, so no frame is redone at the end because another moved it.
- `_SOFTWARE_RAW` costante: Frame row key: the capture program as the header writes it.
- `_WAS` costante: Frame columns compared before writing: a change invalidates the frame's later stages.
- `_answered_filter` funzione: (filter id, known) of the filter a signature answer names; a vanished name is logged.
- `_at_round_end` funzione: What the frames moved: camera votes, sky pixels, empty rigs, folders asking for a type.
- `_before_the_round` funzione: Frames whose answers these decisions change join this same round.
- `_camera_of` funzione: Where the header is silent the signature's answer, then the night, name the camera: from the rig alone those frames would get a filter nobody could ask them about.
- `_filter_for` funzione: (filter id, is it known?). A filter with an unknown band exists but is not known: it stays a question until answered.
- `_no_filter` funzione: The "no filter" row, created when an answer first needs it; if its name already belongs to another filter, which one is meant is not guessed and the frame stays to review.
- `_one_frame` funzione: One frame, one transaction, so what is done stays done. True if it is left to review.
- `normalize_frames` funzione: Normalize stage: give ready frames filter, rig, software and copy, in up to two rounds; yields progress events and a receipt.

## backend/astrolog/spine/normalize_rig.py

- `Given` classe: What a frame is given where its header is silent, decided before the round writes: the camera, the signature's answer, the night's rig.
- `Writing` classe: What every write of the round shares.
- `_created` funzione: Create a detected instrument of this kind and name, counted in `instruments`; its id.
- `carried_by_frame` funzione: The file's piece, or the rig's choice (`rigs.OVER_THE_FILE` says which wins). The file's piece is created anyway: the user's word picks what goes on the frame, it deletes no piece.
- `instrument_for` funzione: The caller decides the kind: no list of mount names, which differ per user and would go stale; the software that wrote the file says whether a value is a mount.
- `instrument_named` funzione: Created if missing: a name the user wrote gives birth to a piece just as a header does.
- `instruments_on_frame` funzione: On the frame, not in the rig's fingerprint: files tie them to the single shot, and changing a wheel would otherwise give birth to a second rig. Names and pieces read once for all kinds.
- `rig_for_frame` funzione: Optics + camera at a focal. Where `TELESCOP` is the mount the file gives no optics: the answer's optics, or the night's rig at its focal, fill it. The answer's optics wins.

## backend/astrolog/spine/normalize_store.py

- `CameraFromFiles` classe: What the files say of a camera's card, `None` where they do not agree or say nothing.
- `Normalized` classe: What `normalize` writes on a frame. `on_frame` holds the carried instruments by kind; column `<kind>_id`, kinds from `counts.CARRIED`.
- `_BROODS` costante: Every frame claiming to be the same shot as one given (date, camera, exposure). One without all three has no brood: `NULL = NULL` would tie real frames together.
- `_CAMERA_VOTES` costante: One row per camera and per what its files say (`camera_sky.CAMERA_FRAMES`), listed frames out.
- `_FOCAL` costante: Rig focal (ADR 0016): measured with the card's pixel; else scale x rig camera's pixel (yours over the files') x binning, never the sky's pixel; else FOCALLEN. `focal_from_scale`: db/connect.
- `_OFF_FOCAL` costante: The listed frames' rig focal next to their own focal (`_FOCAL`), `{listed}` a held id list.
- `_SET_NORMALIZED` costante: Writes a frame's normalized filter, rig, software, copy and carried pieces.
- `_WRITTEN_FOCALS` costante: Each camera's rig focals in mm: one per frame on a rig, then each rig's own.
- `broods` funzione: Row by row; the id list stays held until the reading ends.
- `camera_colours` funzione: `{camera id: (name, voted colour)}`, read before a new vote rewrites it.
- `camera_votes` funzione: `leaving_out` are the frames that do not vote with the rig they have now.
- `frame` funzione: One frame's row with its rig focal in mm as `focal_mm`: measured, from scale, or FOCALLEN.
- `none_filter_id` funzione: Found by `is_none`, not by name: the user may have renamed it.
- `off_their_focal` funzione: Of these frames, those whose rig is not at their focal (ADR 0016): one put on a rig only now reads its camera's pixel, and its measured focal can leave the header's.
- `off_their_group` funzione: Frames not on the rig their group picks: the first by id of their optics, camera and focal group (as `rigs.find_rig`). Groups move with new focals, and two rigs can end in one.
- `set_camera_specs` funzione: Write a camera's type, pixel size and sensor size as its files say, only when they differ.
- `set_normalized` funzione: Write a frame's filter, rig, software, copy and on-frame instruments from normalize.
- `written_focals` funzione: Per camera, the focals of the frames on its rigs and of the rigs: groups made on one round alone would change with the order the archive is read in.

## backend/astrolog/spine/object_answer.py

- `Answer` classe: An answer as a card shows it: `value` the slug or the written name, `name` how it reads; both empty for "not an object".
- `CATALOG` costante: the target's kind, at the head of the value
- `CORRECTION` costante: One field carrying the kind in its value: the key is (type, key, field), and two fields would let two contradictory corrections stand on one object.
- `NAME` costante: the target's kind, at the head of the value
- `OutOfArchive` classe: The frames put out under one found key; `name` is the catalog's, None for an unknown key.
- `TargetKind` classe: An answer's kind. `NONE` is "not an object", and also the value written on a frame.
- `WITHOUT_CATALOG` costante: Written beside it with no catalog: only then the key is a name the sky may later replace (#14); with the catalog a name card is other frames, and must not take the sky's.
- `_CARD_FRAMES` costante: Frames of an object card: found under its key unnamed, or already its own.
- `_CardFrame` classe: A row of `_CARD_FRAMES`, in its column order.
- `_LINKED_OUT` costante: Linked frames already answered "not an object", per object: between Apply and `identify`.
- `_OUT` costante: The frames the user put out of the archive, under what `identify` had found for them. Copies count nowhere; a frame still linked waits for `identify` and counts on its object.
- `_SET_FOUND_KEY` costante: Writes the key a frame's object was found under.
- `_card_frames` funzione: Every frame of the card, copies too: those on the object and those put out under its key.
- `_leads_back` funzione: Whether the corrections followed from `start` reach `home`: the new one closed a ring.
- `_one_target` funzione: The slug or the name, never both: two would let the correction pick for the user.
- `_unambiguous_spellings` funzione: Compared cleaned of palette words, the form `identify` looks rules up in: `Snapshot LRGB` and `Snapshot` are one spelling, or the rule would never hook.
- `catalog_entry` funzione: A slug, or a name the catalog knows as a designation: a target written before the catalog came goes to its entry, as `resolved` does at writing (#14).
- `catalog_target` funzione: `is_primary` because a rule points at the ENTRY, not one spelling: the decider says `exact_name` instead of `historic_name`.
- `correct_object` funzione: A correction, not a lock: the user lock guards the object, not the frame, so `identify` would take the frames back; a declaration is read every time and survives a reset.
- `correction_of` funzione: The (kind, target) a found key's object was corrected to, or None if never corrected.
- `declare_found` funzione: The card of what was found, answered with a target: the frames put out come back, and the correction moves them all. Without the object's row only the correction is written.
- `declare_not_an_object` funzione: On each frame's fingerprint, fixed now, read by `identify` before name and sky; `found_key` written now tells it from a group's answer, which a sky with candidates overrides.
- `declare_object` funzione: `key` is the STABLE key, never the row id. The correction moves the frames; the rule is learned only on spellings that point to this object alone, or a placeholder drags others.
- `linked_out` funzione: Object id -> count of its linked original frames already answered "not an object".
- `made_without_catalog` funzione: Whether this key's object correction was written with no catalog loaded.
- `mosaic_word` funzione: A value that is neither word was written elsewhere: taking it would switch a question off.
- `out_of_archive` funzione: Per found key, the frames put out: their card stays on the page so one can change one's mind.
- `read_target` funzione: The prefix is checked, not assumed: cutting a value written elsewhere would mangle a name. A blank target is not a target.
- `refuse_unknown_slug` funzione: Before writing: otherwise the answer points at nothing, and only the stage notices, much later, in a log nobody reads.
- `resolved` funzione: A written name the catalog knows as a designation goes to its entry, or the hours split over two. Only without a slug: with both, "one target" refuses it later.
- `said_not_an_object` funzione: The user's word on this frame itself, from its group or from the card of what was found.
- `shown_target` funzione: A catalog entry that is gone counts as no target: its slug would show a name nobody wrote.
- `shown_targets` funzione: `shown_target` of many values, the catalog names read in one query.
- `target_value` funzione: The kind in the value, so a slug and a name spelled alike stay two things.

## backend/astrolog/spine/object_candidates.py

- `_COLUMNS` costante: Columns of `object_candidates`, in the order rows are built.
- `_FILE_NAME` costante: Candidate sources: the solved sky, the file names.
- `_FILE_NAMES_OF_GROUP` costante: Every counted frame's file name, NULL included: one name for all or no proposal, since the answer covers the whole group. Wider than `by_group` (copies and set-aside out only): stricter.
- `_OUT_SKIES` costante: One measured sky per key: its frames look at the same patch.
- `_SKY` costante: Candidate sources: the solved sky, the file names.
- `_file_name_proposals` funzione: A catalog entry only, read like a header name (learned rules too): a free name is written by hand, it is no click.
- `write` funzione: Most likely first; all or nothing (`replace_rows`).

## backend/astrolog/spine/object_detail.py

- `_FACTS` costante: Keys of an Archive row's catalog facts, all null for an object outside the catalog.
- `_counted` funzione: A night's frames, integration in seconds and untimed frames, as a dict.
- `_panel_slug` funzione: The catalog of a panel's object, if one only; else None, and the mosaic's speaks.
- `detail` funzione: `nights` are `[(night id, its counts)]` in shooting order: the caller reads the nights.
- `facts` funzione: As `catalog/load.py` wrote them, of `slug` or the row's; all null outside the catalog.
- `frames_of` funzione: `(" AND ...", values)` on frames `f`: a mosaic its frames, an object those outside mosaics, as the Archive counts them.

## backend/astrolog/spine/object_measures_read.py

- `_FILTERS` costante: The row's per-filter groups over all nights, with filter name and passband, unfiltered last.
- `_FRAMES` costante: Measure group row keys.
- `_GROUPS` costante: An Archive row's measure groups, `{on_g}` from `_where`.
- `_ID` costante: Measure group row keys.
- `_MEASURES` costante: An Archive row's written measure sets.
- `_NAME` costante: Measure group row keys.
- `_NIGHT` costante: Measure group row keys.
- `_NIGHTS` costante: The row's per-night groups over all filters, with the night date, in date order.
- `_PENDING` costante: Measure group row keys.
- `_UNFILTERED` costante: Measure group row keys.
- `_is_whole` funzione: The object's set over every night and filter.
- `_night_key` funzione: A measure group's night id as text, None for a group over every night.
- `_owner` funzione: (object id, mosaic key) owning a row's measures: the mosaic if it is one, else the object.
- `_productions` funzione: How many productions (optics and camera) have a measure set for the whole row.
- `_series` funzione: The row's frames one by one with their measures, with its night and its site's time zone.
- `_where` funzione: On `object_measures` or its groups, as `g`.
- `object_measures` funzione: `row` is `archive.page`'s; `scope` one of its productions or of its panels, or all.

## backend/astrolog/spine/objects.py

- `NAME_COLUMNS` costante: A name is two steps, not a column: the primary in `object_names`, else the catalog's name for the slug (`docs/domini/spina-identify.md`, the three invariants of an object's name).
- `OWNER` costante: A name is unique across objects (schema), so the owner is one row or none.
- `SUBJECT` costante: SQL: frame `f`'s subject, its object id or why it has none (not yet, not found).
- `SUBJECT_JOIN` costante: The STATE before the object: a requeued, failed or skipped frame keeps its old `object_id`, which the sky did not say. LEFT, so a frame never drops out of its group's count.
- `SkyVoid` classe: A frame's subject when the sky named none: not looked yet, or looked and found nothing.
- `_A_FRAME_OF` costante: The solved sky of an object's first frame that has one.
- `_LIST` costante: The counts the triggers keep per night and rig (`object_proofs`, #16): no frame is walked.
- `_NAMES` costante: Every object's id, slug, identity confidence and names, without counts.
- `a_frame_of` funzione: One frame with a measured sky: an object's frames look at the same patch, and asking the cone for each would pay N times for one answer.
- `by_key` funzione: The object of this stable key (catalog slug, else primary name) with its counts, or None.
- `count_subject` funzione: `subject` is a row's `SUBJECT`: an object id or one of the two blanks.
- `counted` funzione: An object inside a night or a rig, with its weight there: one way to compose its name.
- `display_name` funzione: `None` only for an object with neither catalog nor names, which nothing should create (`docs/domini/spina-identify.md`, invariant 3).
- `frames_of` funzione: Ids of every frame on an object, copies and set-aside included.
- `identities` funzione: Without counting frames, for whoever does not show the numbers.
- `label` funzione: On screen an empty row cannot be read: the stable key stands in for a missing name.
- `listing` funzione: Read whole, since objects are far fewer than frames: what is paged is the answer.
- `raw_names_of` funzione: The distinct header OBJECT spellings of an object's frames.
- `raw_names_with_objects` funzione: Each (header spelling, object) once. Cleaning the spellings is the caller's job: here a palette word means nothing.
- `stable_key` funzione: Never the row id: `identify` deletes frameless objects and rebuilds them with new ids, and an answer hooked to an id would point at nothing, silently.
- `subjects` funzione: Names are read once for every group: an archive has a handful of objects, and the groups can be hundreds.
- `subjects_of` funzione: Owner -> sorted distinct object labels, from `subjects_sql` rows.
- `subjects_sql` funzione: One row per (group, object); `where` is an `AND ...`. Duplicates go before the name lookup and the join drops object-less frames: asking inside makes SQLite leave the narrowing index.
- `together` funzione: Object names joined into one comma-separated text.

## backend/astrolog/spine/online_names.py

- `Lookup` classe: One name asked online: the answer, its coordinates, type and resolver, the catalog entry it hits.
- `POINT_REACH_ARCMIN` costante: An entry without a size still owns its point: two lists' positions of one object disagree by about that much (Sh2-129: 0.8' between Sesame and the catalog).
- `_COLUMNS` costante: Columns of a Sesame lookup row.
- `_READ` costante: Every written Sesame lookup.
- `_WIDEST` costante: half the widest entry, in degrees: no entry holds a place farther from its centre
- `_WRITE` costante: Writes one Sesame lookup, replacing the earlier one for its key.
- `_entry_of` funzione: By Sesame's own name first; else the nearest entry whose extent holds the place.
- `_resolver` funzione: The Sesame resolver a lookup's stored text names, None if empty.
- `ask` funzione: Every call goes out: the click is the request. A network fault writes nothing.
- `key_of` funzione: The catalog's key for a designation, else the header's spelling made plain: one home for the cache, the added objects and the page.
- `read` funzione: Every written Sesame lookup, by its name key.

## backend/astrolog/spine/planner_create.py

- `Ask` classe: What the user asks of a project proposal: scheme, light rows, star rows and panels.
- `Filter` classe: A filter of the setup as the planner uses it: name and passband.
- `Filter.band` metodo: Narrow or broad, from the passband.
- `Filter.key` metodo: The filter's answer key, from its name.
- `GOAL_STEP_S` costante: Step of a goal, in the hours split and in every goal stepper; also the least per filter.
- `Project` classe: The saved project of an object and rig: priority, saved rows, seconds done, panels.
- `Proposal` classe: A project proposal: schemes, rows, star rows, filters to add, times, nights, best month. Also the sky kind and whether it can be saved, or why not.
- `RigFilters` classe: A rig's camera, whether it is mono, and its filters.
- `Row` classe: One filter row of a proposal: goal, exposure, camera settings, time done and frames left.
- `RowAsk` classe: One filter row as the user sends it: goal, exposure, camera settings, frames for star rows.
- `Saved` classe: A saved row of the project: goal per panel (a mosaic's: their mean), exposure, N.I.N.A.
- `Scheme` classe: The filter scheme of a proposal: SHO, HOO, LRGB, multiband on colour, or no filter.
- `Setup` classe: A setup as a proposal reads it: filters, owned filters, camera type, N.I.N.A. starts by band, saved rows, seconds done by filter and visible seconds per month.
- `_CLEAR` costante: Passbands of a clear or colour-camera filter, the no-filter scheme's one slot.
- `_COLOUR` costante: Schemes a colour camera can shoot.
- `_Ctx` classe: What every row of one proposal shares: setup, preferences, panels and picked filters.
- `_Ctx.row` metodo: Exposure and N.I.N.A. numbers as given (a saved or sent row), else the starts.
- `_EMISSION` costante: Catalog types whose mono schemes start with SHO.
- `_FOUND_DONE` costante: A rig with frames and no project (`project_offers`): the hours its project would start from
- `_FOUND_PANELS` costante: and the panels of the grid its frames hold (`project_offers.mosaic_framing`)
- `_MONO` costante: Schemes a mono camera can shoot.
- `_MULTI` costante: Passbands of dual, tri and quad band filters, the multiband scheme's one slot.
- `_NONE` costante: Frames and rows without a filter: key '' as /projects writes filter null.
- `_OWNED` costante: Gear's "No filter" is no owned filter (inventory.py): filter null names it
- `_OXYGEN` costante: Catalog types whose mono schemes start with HOO.
- `_PROJECT` costante: The project of an object and rig, with what `project_read.panels_of` counts its panels from.
- `_RIG` costante: A rig's camera name and type.
- `_RIG_FILTERS` costante: A rig's filters, name and passband, in their position on the rig.
- `_SAVED` costante: A mosaic's panels read as their mean (V9): Crea writes them equal.
- `_SLOTS` costante: Each slot: the passbands that fill it and the Impostazione of its weight (None: alone).
- `_asked` funzione: Proposal rows from the rows the page sent, filters found by name.
- `_exposure` funzione: A filter's default exposure in seconds from the Impostazioni, narrowband or broadband.
- `_keyed` funzione: The filters of `keys`, Gear's order; no filter or gone from Gear: named by the key.
- `_light` funzione: Light rows: as sent; else as saved, in the scheme's order; else, hours done and none saved, the scheme's filters without goals; else split; filters with hours done always in.
- `_nights` funzione: (sky kind, nights to finish, best month 1-12) from visible seconds per month and seconds left; nights counted at the best month's.
- `_order` funzione: The camera's schemes, best first for the object type: emission SHO, oxygen HOO, else LRGB; on colour, multiband first for nebulae.
- `_owned` funzione: The filter of this name in the setup, Gear, the project or no filter; LookupError if none.
- `_reason` funzione: Why the proposal cannot be saved (trial setup, no goal, no hours), None if it can.
- `_scheme_of` funzione: The scheme asked, else the one whose filters are the saved rows', else the suggested one.
- `_schemes` funzione: Schemes the camera can shoot: mono's, colour's, or all when its type is unknown.
- `_split_rows` funzione: A new project's preset hours split by weight in 30-minute steps; a running one keeps its goals, a filter new to it starts without one: the user writes it (#141).
- `_star_rows` funzione: Star rows: as sent, else as saved, else preset frames x star exposure on the star filters; none when stars are off.
- `_stars` funzione: Out of the scheme by nature: never "aggiunto a mano".
- `_weights` funzione: Each picked filter's hours weight from the Impostazioni, 1 for a slot with no setting.
- `_with_done` funzione: Filters with hours done stay in the rows, their goal to write (tavola v84:925).
- `found_done` funzione: Hours per filter of the archive's frames with this rig and no project.
- `found_panels` funzione: 1 without frames or without a grid (the schema's 1 x 1).
- `missing_rgb` funzione: R, G, B the setup lacks: "mancano G, B" (#136).
- `offered` funzione: Whether the setup's filters fill every slot of the scheme; no filter always is.
- `owned` funzione: Every filter of Gear but "No filter", in creation order.
- `pick` funzione: The first filter of each slot in the setup's order; none: everything on its first. No filter, without a clear one in the setup: the row without a filter.
- `project_of` funzione: The project of this object and rig with saved rows and seconds done per filter, or None.
- `propose` funzione: Crea's proposal for a setup and object type: scheme, light and star rows, hours, nights.
- `rig_filters` funzione: None: no such rig.
- `split` funzione: `total` in steps by largest remainder, so the sum holds; a step at least each.
- `star_filters` funzione: Mono: R, G, B, else none ("mancano R, G, B", tavola v93.2 Planner:968). Colour: the project's first broad, else the setup's; none: the row without a filter.
- `star_title` funzione: The star filters' names, a brand they share written once ("Baader R, G, B", tavola v93.2 Planner:966); None: no filter.
- `suggested` funzione: The first scheme, in the object type's order, the setup's filters fill; else the first.
- `trial_filters` funzione: The trial setup has no wheel: the bands its schemes ask, named by passband.

## backend/astrolog/spine/planner_frame.py

- `Fit` classe: Tavola v84 Planner:960: "entra nel campo", "entra se lo ruoti", "esce dal campo".
- `OUTLINE_POINTS` costante: the outline's points: a smooth ellipse at any size on the page
- `Shape` classe: The object: catalogue axes in arcmin, angle from North through East, place; no minor or no angle: a circle of the major (planner.md:180).
- `Shape.axes_deg` metodo: Half axes in degrees and the angle; a circle has angle 0.
- `TURN_STEP_DEG` costante: whole degrees: the page turns by 1, a finer search finds nothing to show
- `_inside` funzione: Whether the object's ellipse, at the framing's angle, lies within a w x h degree field.
- `_screen` funzione: The framing unturned, angle 0: the screen's plane, North up.
- `fit` funzione: One panel's sides; the mosaic's whole field holds the object. "Se lo ruoti": another whole angle holds it with the same centre.
- `outline` funzione: The ellipse around the object's place on the screen; empty without a size or on the far side of the centre. Major axis toward the angle: North (0, -1), East (-1, 0).
- `panels` funzione: Each panel's four corners on the screen, panel 1 first: image corners to the sky with the project's angle, back to the screen with none (no hand-turned matrix).
- `seeing` funzione: Mean forecast seeing, as Meteo's night value, of the hours touching the visible window (first to last visible instant, gaps included; planner.md:176); hours without it skipped.

## backend/astrolog/spine/planner_list.py

- `ArchiveChoice` classe: Which objects the planner's criteria keep by the archive: all, never shot, or shot.
- `CatalogueGroup` classe: The catalogue choices of the planner's criteria: Messier, NGC, IC, Sharpless or other.
- `Criteria` classe: The planner's criteria: altitude, duration, Moon band, directions, types, catalogues, archive, fields, magnitude, surface, size and coordinate ranges.
- `Direction` classe: Sectors of 45 degrees from north, in `catalog_sky`'s order.
- `Entry` classe: A catalogue object as the planner lists it: names, type, position, size, magnitude, catalogues.
- `Entry.known` metodo: A common name or Messier, as the search's order.
- `ListName` classe: Which planner list to show: the best tonight, the projects, or the objects shot.
- `Listing` classe: A planner list as the page gets it: sky state, night, written altitudes, empty archive, rows.
- `Order` classe: The tavola's seven (Planner v84:857-859); hours first.
- `Row` classe: One object of a planner list: entry, minutes visible, highest point, transit, Moon distance, what the archive holds and its project.
- `Shot` classe: What the archive holds of an object: frames, integration, untimed frames and productions.
- `SkyState` classe: Whether tonight's written sky is ready, stale and being rewritten, pending, or has no site.
- `TonightSky` classe: Tonight's written sky for the criteria: state, night, altitudes, visible minutes and points.
- `TypeGroup` classe: The tavola's six kinds (cupola.js:58).
- `_CATALOGUE_GROUP` costante: Catalogue code -> Criteri catalogue choice; any other code is "other".
- `_ENTRIES` costante: Every catalog entry with its catalogues, then the added objects under their prefixed key.
- `_FAMILY_GROUP` costante: Criteri kind of every other galaxy or nebula type, by its family.
- `_ORDERS` costante: Sort key of each list order, missing values last; ties by `_tie`, except catalogue (designation only) and magnitude (then designation).
- `_OWN_GROUP` costante: Catalog types with a Criteri kind of their own, not their family's.
- `_SHOTS` costante: Per catalog object in the Archive: frames, integration s, untimed frames, productions.
- `_TONIGHT` costante: Tonight's written point per object: highest altitude and time, transit, Moon distance.
- `_best` funzione: Migliori di stanotte: entries visible at least the Criteri's minutes and passing them.
- `_catalogue_ok` funzione: Whether an entry passes the Criteri's kind, catalogue, archive, constellation and fields.
- `_groups` funzione: The Criteri catalogue choices an entry's catalogue codes fall in; none: "other".
- `_last` funzione: Missing values last whichever the direction.
- `_limits_ok` funzione: Whether an entry's magnitude, surface brightness, size, Dec and RA are within the Criteri.
- `_minutes` funzione: Visible minutes per object for the choice; chosen sectors add up, each sample in one. Altitude off the written grid (Impostazioni just changed): the nearest written one.
- `_projects` funzione: In corso as the Progetti page; hours at the Criteri's altitude and Moon, any direction.
- `_ra_within` funzione: Circular: from 300 to 30 goes through 0, as the tavola (Planner v84:845).
- `_row` funzione: A list row: the entry with tonight's minutes and point, its shots and its project.
- `_shot_rows` funzione: Objects of the archive in the catalogue (a comet moves: none), longest exposure first.
- `_tie` funzione: Tie-break of the lists: well-known objects first, then brighter, then by designation.
- `_within` funzione: Whether a value lies in the bounds, each optional; a missing value fails any bound.
- `direction_of` funzione: The sector an azimuth falls in, centred on its compass point: 'verso sud-est'.
- `entries` funzione: Catalog entries and added objects the Planner can list, by key.
- `fits` funzione: An angle exists that holds the ellipse (planner.md, "I giudizi"): its box at any angle has sides^2 between b^2 and a^2, summing to a^2+b^2. No angle or minor axis: major, short side.
- `listing` funzione: Every row, in `order`; projects and shots keep their own.
- `rig_field` funzione: The field `gear_numbers` wrote, of the mosaic when asked; None: the rig lacks a datum.
- `shots` funzione: What the Archive holds of each catalog object, by slug: frames, seconds, productions.
- `tonight_sky` funzione: Tonight's written sky for the Criteri: state, altitudes, visible minutes and points.
- `type_group` funzione: None: stars and the rest, in no kind of the Criteri.

## backend/astrolog/spine/planner_object.py

- `Card` classe: One object's planner card for a night: visibility, highest point, transit, Moon, altitude track, months, season and best period.
- `Month` classe: One month on an object's card: its visible seconds and whether it is a good month.
- `Season` classe: Where the object's season stands: Mesi buoni's pill, Salva's toast and summary.
- `TrackPoint` classe: One point of an object's night track: instant, altitude, azimuth and the horizon under it.
- `Where` classe: An instant of an object's night with its altitude, azimuth and compass direction.
- `_BANDS` costante: the columns' order
- `_POINT` costante: Tonight's written point of one object: highest, transit, Moon distance, Moon too near per band.
- `_column` funzione: A written sky part and the object's column in it; None if either is missing.
- `_months` funzione: Visible seconds and good flag per month, then the season's window-until and back months.
- `_track` funzione: Tonight's path of the object: altitude, azimuth and horizon below, degrees, per instant.
- `_where` funzione: A sky position at a time with its compass sector; None if any part is missing.
- `_window` funzione: First and last instant tonight the object is above this written altitude; None: never.
- `card` funzione: None: no such object. Without a home site, or before the sky round, only the catalogue and the archive.
- `season_of` funzione: The season from what `_months` wrote, as `project_ahead` groups a project (#141).

## backend/astrolog/spine/planner_search.py

- `Found` classe: A planner name search's answer: the total matches and the rows shown.
- `MISSPELT_FROM` costante: Least characters of a query or word before one-letter misspellings are matched.
- `Match` classe: How the name was found, strongest first: the order of the list.
- `NAME_FROM` costante: Least characters of a query before common names are searched.
- `NameHit` classe: One object a name search found: key, names, type, position, how it matched, archive, magnitude.
- `_ADDED` costante: The added objects among a JSON list of prefixed keys, in the same columns.
- `_ADDED_BY_KEY` costante: The added object with this key.
- `_ADDED_NAMES` costante: Every added object's key, name and Sesame name.
- `_BY_KEY` costante: Catalogue designations with one of the listed keys.
- `_BY_KEY_START` costante: Catalogue designations whose key starts with the query's, the exact one excluded.
- `_COMMON` costante: Catalogue entries that have a common name.
- `_ENTRIES` costante: The catalogue entries among a JSON list of slugs.
- `_RANK` costante: Each match kind's strength, 0 the strongest.
- `_by_text` funzione: How a name's text holds the query: whole, at its start, at a word's start, inside, or not.
- `_designations` funzione: Catalogue designations, and an added object by its key (`online_names.key_of`).
- `_hits` funzione: The found objects as result rows, with catalogue data and whether the Archive holds them.
- `_misspelt` funzione: Whether the query is one edit from the name or from one of its long enough words.
- `_names` funzione: Every name to read as text: (key, name shown, loose text).
- `_order` funzione: Strongest match; then the archive, the shorter designation while typing, the known objects (a common name or Messier), the brighter (tavola cupola.js:74).
- `_raw_key` funzione: A code the parser does not read is still in the table as `CODE|NUMBER` (catalog/load.py).
- `_texts` funzione: Objects whose common or added name holds the query, best match each; misspelt only if nothing else matched and allowed.
- `find` funzione: `total` counts every hit, the rows are the first `limit`.

## backend/astrolog/spine/planner_setups.py

- `NoFieldError` classe: The rig lacks a datum of its field or scale: the page says which in Attrezzatura.
- `Sampling` classe: A setup's sampling against the seeing: its class, the scale at bin 2, the largest fit pixel.
- `SeeingState` classe: Whether the seeing is known for a setup's judgment, or why not: no sky, not visible, no key, or no forecast for the visible hours.
- `Setup` classe: A setup the planner compares: focal, field, scale, the seeing it suits, focal ratio.
- `Trial` classe: Only to look: never saved (planner.md:89).
- `_RIG` costante: A rig's written Gear numbers and its focal in mm.
- `_setup` funzione: A Planner setup from a rig's numbers: field, scale, seeing range, focal ratio; NoFieldError if field or scale is missing.
- `rig_setup` funzione: None: no such rig. NoFieldError: no field or scale written.
- `sampling` funzione: The setup's sampling judgement: class against the seeing, bin 2 scale, largest pixel in um for this focal (the seeing over `IDEAL_LOW_PX` pixels, the ideal's lower edge).
- `sky_seeing` funzione: The card's night, even a stale one: window and forecast of the same night.
- `trial_setup` funzione: The trial setup's numbers from typed focal, reducer or Barlow factor, pixel and sensor.

## backend/astrolog/spine/previews.py

- `FOLDER` costante: Folder beside the database holding the shrunk production photos.
- `LONG_SIDE` costante: three times the slot's 400 px at 1440: sharp on a 2x screen, a few hundred kB
- `MAX_BYTES` costante: the limit the error text names
- `MAX_PIXELS` costante: checked on the header before decoding: past it a PNG alone takes gigabytes on a NAS
- `PreviewError` classe: The photo is refused; `code` is the route's error code.
- `PreviewError.__init__` metodo: Keeps the route's error code as the message.
- `QUALITY` costante: Pillow's own advice: above 95 the file grows, nothing shows
- `Slot` classe: A production's place for its photo: a mosaic has one, optics and camera `None`.
- `_BOMB` costante: Pillow's own guard (~89 Mpx) trips in Image.open, before MAX_PIXELS: same reason
- `_BROKEN` costante: What Pillow raises on a broken file is not only UnidentifiedImageError
- `_COLUMNS` costante: Columns of `production_previews` a backup carries, in order.
- `_EXIF_ORIENTATION` costante: EXIF tag number of a photo's orientation.
- `_FORMATS` costante: Image formats a production photo is accepted in.
- `_ORIENTATION` costante: > the transpose that stands it up, the same table as PIL.ImageOps.exif_transpose
- `_SLOT` costante: SQL condition picking one slot's row, bound by `_key`.
- `_drop_if_unused` funzione: Delete a photo's file when no slot holds it any more.
- `_eight_bits` funzione: A 16-bit grey PNG (a processing export) to 8 bits by scale: `convert` would clip it white.
- `_is_digest` funzione: An imported name only as `digest_of` writes it: no '../' reaches the folder's path.
- `_keep` funzione: Written once: the same photo twice is one file.
- `_key` funzione: A slot's (owner kind, owner key, optics, camera), the values of `_SLOT`.
- `_other` funzione: The other instrument column of a slot: camera for optics, optics for camera.
- `_shrunk` funzione: Decode a checked image, refuse it past the pixel limit, shrink, stand upright, as JPEG.
- `digest_in` funzione: The digest of the photo in a slot, None if empty.
- `digest_of` funzione: A photo's SHA-256 in hex, its file name in the photos' folder.
- `drop_unused` funzione: Delete the files of these photos that no slot holds any more.
- `drop_unused_here` funzione: As `drop_unused`, beside the connection's own file; an in-memory DB has no photos.
- `folder_of` funzione: The photos' folder beside this database file.
- `follow_instrument` funzione: As the declarations: on a rename what moves wins, on a merge the kept piece's photo.
- `follow_names` funzione: A photo whose key no object holds any more goes to the object carrying that name now: the catalog arrived and `M 31` became `m-31` (#112). Where the target has one, it stays.
- `follow_object` funzione: A corrected object takes its photos along; where the target has one, the target's stays.
- `for_backup` funzione: The slots by their names; `embed_from` (an export) carries each photo too, in base64.
- `in_use` funzione: Digests of every photo some slot holds.
- `of` funzione: `{(kind, key, optics, camera): updated_at}` for the page's rows, as written.
- `put` funzione: Shrinks, keeps the file, writes the slot; the photo it replaces goes if nothing uses it.
- `read` funzione: The kept JPEG bytes of a photo by its digest, None if the file is missing.
- `remove` funzione: Empty a production's photo slot, its file deleted if unused; False if it had none.
- `restore` funzione: Photo checked as an upload; slot without file here or in item skipped. Adds, replaces, never deletes; gives replaced photos, for `drop_unused` after the commit.
- `shrink` funzione: A JPEG of at most `LONG_SIDE` px, upright, in its colour profile and without its EXIF (no GPS leaves in an export). Only the bytes decide the format, never the declared type.
- `updated_at` funzione: When a slot's photo was last written, None if empty.

## backend/astrolog/spine/productions.py

- `_RIG` costante: Optics and camera come through the rig. LEFT JOIN: a frame that does not say its rig, or a rig that knows half of itself, is a production too, and says so with a null.
- `of` funzione: `{subject id: [{optics, camera, frames, integration_s, untimed, filters}]}`, most time first. `alone`: frames outside mosaics; `scope`: the row's frames.
- `with_filters` funzione: Each production with its filters, both keyed by owner and carrying optics and camera ids; `out` changed in place, and returned.

## backend/astrolog/spine/project_ahead.py

- `COLUMNS` costante: Columns of a project's look ahead: when it stalled, its next good night, its window.
- `Group` classe: Where a project stands looking ahead: running, waiting, stalled or finished.
- `HORIZON_NIGHTS` costante: How many nights ahead the next good night is searched.
- `Standing` classe: A project's standing ahead: its group, the month it comes back, and since when it stalled.
- `VERSION` costante: a counter, not a rule
- `_last_passed` funzione: The run that ended last before this month: its first and last month.
- `_months` funzione: Each project's written good-month flags, January first.
- `_next_night` funzione: First night from tonight, within the horizon, visible at least `need_s` seconds: (date, seconds), or ("", 0).
- `_row` funzione: One `project_ahead` row in `COLUMNS` order from a project's standing, night and kind.
- `_runs` funzione: Cyclic runs of good months, 1-12: December and January touch.
- `_since` funzione: A project's last counted night, or its creation night if later.
- `_upsert` funzione: Insert or replace these rows of `project_ahead`.
- `back_month` funzione: Out of season: the first month of the next good run, "in attesa, da". In season or never good: None.
- `best_run` funzione: 'Periodo migliore' (tavola CieloNotte 1033-1035): first and last month of the longest run, the earlier on a tie. Every month or none: None, the words say it.
- `follow` funzione: The good months first, then the rows whose inputs moved, then tonight; how many were written.
- `group_of` funzione: `since`: the last counted night, or the creation. Without months (no home site) only running or finished (planner.md, "Nessun sito").
- `refresh` funzione: Rewrite group, next night, shooting and window of projects whose inputs moved; how many.
- `shooting_of` funzione: The kind of shooting its goal filters ask: "banda larga", "stretta", or both.
- `whole_months` funzione: Calendar months: 2 March to 1 April is none, to 2 April one.
- `window_until` funzione: The last good month of the season this month is in: "finestra fino a". Never good, always good, or out of season: no end to tell.

## backend/astrolog/spine/project_frames.py

- `FRAMING_COLUMNS` costante: a project's framing, as `projects` stores it
- `LAST_NIGHTS` costante: each project's last night of a frame that counts (selezione.md, "Le ore")
- `NO_PANEL` costante: Panel of a frame in a one-panel project, or whose panel cannot be told.
- `RIG_FIELDS` costante: Each rig's measured field width and height, degrees (`gear_usage.write_fields` reads it too).
- `_FRAMES` costante: A confirmed mosaic's frames carry the answer's slug, if the catalog still has it (C4c2a).
- `_NIGHT` costante: the frame's night: its session's, in the site's zone as Notti; before group, the scan's (#141)
- `_NIGHT_JOIN` costante: the session's night row that `_NIGHT` reads
- `_OPEN_HELD` costante: the frames an open project holds: rewritten whole, so a trigger would fire on every round
- `_Project` classe: A project as its frames are assigned: id, framing, and whether it is finished.
- `_home` funzione: Project and panel, or the slug of the offer. Its object's project first (born before the mosaic's yes); then the mosaic's, if the frame is inside; else back to its object (C4c2a).
- `_open_held` funzione: Ids of the frames unfinished projects hold.
- `_panel` funzione: The panel, `NO_PANEL` when it cannot be told, `None` when the frame is outside.
- `_projects` funzione: Every project by (catalog slug, rig key), with its framing and whether it is finished.
- `_seen` funzione: The frame as the Archive has it, with its holder (a closed project's even off its framing); None out of the Archive (set aside, or an open project's outside a mosaic: `counts.ALONE`).
- `write` funzione: Redone whole, after the rigs' fields: a framing, an answer or a solve moves any frame. The frames no project takes make the first reading's question (`project_offers`).

## backend/astrolog/spine/project_offers.py

- `NO_FRAMING` costante: no framing: frames count by name; 1 x 1 at N.I.N.A.'s 20% (`projects` defaults)
- `OVERLAP_PCT` costante: (as `projects.overlap_pct`)
- `Pair` classe: The frames of one object and rig without a project, as the frames' loop meets them.
- `Sky` classe: A solved frame: centre J2000 and the WCS angle (CROTA2, `fits/header_wcs.py`).
- `_CLOSED` costante: A gesture's scans still open and when the last one ended.
- `_FIRST` costante: The first reading is the user's first gesture read to the end in at least one folder.
- `_OVERLAP_AGREE_PCT` costante: Most a grid's overlap measured on its two axes may differ, in percent points.
- `_ROTATION_TOLERANCE_DEG` costante: frames of one grid share its angle
- `_SKY_STAGES` costante: The work after the reading that names objects and places frames on the sky (`chain.py`).
- `_around` funzione: Median of right ascensions on the circle, unwrapped around one of them.
- `_axial_gap` funzione: Degrees between two angles read as axes, modulo 180: 0 to 90.
- `_axial_mean` funzione: Mean of angles modulo 180, doubled then halved (Mardia & Jupp, Directional Statistics, 2000, 9.3): 179 and 1 average to 0, not 90.
- `_axis` funzione: Panels along one axis and the overlap they say: the step is the nearest two groups.
- `_groups` funzione: Positions along one axis; those nearer than `gap` are one, at their mean.
- `_holds` funzione: Each panel near its own cell (a quarter side), one a cell; every frame inside a panel.
- `_overlap` funzione: One overlap for the grid, to 1%; the axes that say one must agree.
- `_panel_centres` funzione: Each panel's centre, the median of its frames (as `framing_of`).
- `asked` funzione: The question is asked once the first reading closed and its sky settled: before, objects are still being named and a framing would be born empty.
- `first_reading_end` funzione: When the first reading closed, every folder of its gesture; `None` before.
- `framing_of` funzione: One field over the frames' median centre, turned as they were; `None` when it cannot hold them all (a mirrored or unturned frame, no rig field, a frame outside), so none lose hours.
- `meet` funzione: One frame into its pair of `slug`: read in the first reading, in a mosaic, counted, solved. A panel only in the pair of the mosaic's catalog answer: a `name:` one stays without a grid.
- `mosaic_framing` funzione: The grid a confirmed mosaic's panels say (DECISIONI v83 43 (c)); `None` when they cannot hold one. Only frames with a panel count: the others neither shape nor cancel it.
- `new_tally` funzione: A filter's frames, seconds and frames without a duration, as `tally` counts them.
- `tally` funzione: One frame into a filter's hours: a frame without a duration adds no seconds, it is said.
- `write` funzione: Whole, with `project_frames`; bodies and comets stay out. A mosaic's pair has the grid of its panels (a `name:` answer none) and is not asked: Da confermare answers the mosaic.

## backend/astrolog/spine/project_panels.py

- `Framing` classe: Angle from North through East, East on the left (planner.md, "Rotazione").
- `MOSAIC_MAX` costante: panels a side, one ceiling for every route
- `OVERLAP_START_PCT` costante: a new framing's overlap, one default for every route
- `_BRANCH_TOLERANCE` costante: plane gap past which `shift` takes asin's other branch
- `_clamp` funzione: A value held within -1 and 1, so rounding never puts asin out of its domain.
- `_turn` funzione: Cosine and sine of the framing's rotation, turned clockwise as N.I.N.A. does.
- `mosaic_side` funzione: The whole mosaic along one side: one panel, then a step for each next one.
- `offsets` funzione: Image offsets of the panel centres in degrees, x right, y down, panel 1 first.
- `panel_centers` funzione: (RA, Dec) of each panel, panel 1 first.
- `panel_of` funzione: The panel, from 1, whose field holds the point; in an overlap the nearer centre wins. `None` outside every panel. The frame's own angle does not count (planner.md).
- `shift` funzione: `ShiftStenographic`: image offset to sky, on the stereographic plane at the centre.
- `unshift` funzione: The inverse: sky to image offset; `None` on the far side, which has no projection.

## backend/astrolog/spine/project_read.py

- `_ALL` costante: Condition: every project.
- `_BY_ID` costante: Narrows the projects read to one.
- `_FILTERS` costante: Every filter's name and band.
- `_FOUND` costante: Every pair of one object, most hours first (the Planner's "your frames").
- `_GOALS` costante: stars have no goal
- `_HOURS` costante: Projects' hours per filter, `{}` a condition.
- `_IN_ORDER` costante: Alta, Media, Bassa first (planner.md, "Crea"), then the order of creation
- `_MEASURED` costante: A project's measure medians.
- `_MEASURES` costante: Columns of a project's written measures.
- `_NAMES` costante: Joins naming a project's object: its catalog entry or its added object.
- `_NIGHTS` costante: A project's nights as `project_frames` wrote them (#141), with site, dark and Moon; newest first.
- `_OBJECT_NAME` costante: its name: the object's primary, else the catalog's, else the added object's
- `_OFFERS` costante: The first reading's question (`project_offers`): the pairs no answer closed, most recent first.
- `_OFFER_HOURS` costante: Hours of the offered pairs.
- `_OF_SLUG` costante: Condition: one object.
- `_ONE` costante: Condition: one project.
- `_PLAN` costante: A project's whole plan: every goal, by role, panel and filter.
- `_PROJECTS` costante: Every project with its object's names, its ahead row and its tonight row.
- `_SEASONS` costante: A project's visible seconds per month, and whether the month is good.
- `_TONIGHT` costante: Columns of a project's tonight row, read with a `t_` prefix.
- `_WAITING` costante: How many asked project offers wait for an answer.
- `_bar` funzione: Every panel of a filter together; its goal from the rows the project's goal counts.
- `_dicts` funzione: A query's rows as plain dicts, keys case-sensitive.
- `_filters` funzione: filter key -> (Gear's name, passband).
- `_framing` funzione: A row's framing (centre, angle, grid, overlap), None without a centre.
- `_hours` funzione: Done and goals per (panel, filter), one list per project: a goal without frames shows.
- `_nights` funzione: The night's kind of shooting, by the Nights page's own rule (`nights.shooting_of`).
- `_offer_hours` funzione: Hours per filter of each (object, rig) with frames and no project, most done first.
- `_plan` funzione: Crea's rows as saved, light first, with Gear's name of each filter.
- `_rigs` funzione: Rig key -> (rig id, its title).
- `_row` funzione: A Progetti row: names, rig, group, hours done and goal, bar, nights, panels, tonight.
- `_stalled` funzione: A stalled project's since date, first and last empty month, and months stalled.
- `_tonight` funzione: A project's written tonight: state, transit, Moon, visible s, exposure; None if unwritten.
- `detail` funzione: A project's row with its filters, nights, saved plan, months and measures; None if gone.
- `done_by_filter` funzione: A project's seconds done per filter key, every panel; a filter only with frames.
- `done_pct` funzione: Rounded, but never 100 before the goal: the ring's tick and the number agree.
- `found` funzione: Each rig with frames of this object and no project, as written now: not waiting for the question, the frames still being read move it. A rig with a project is in `rows`.
- `goal_of` funzione: A project's goal in seconds, summed over the rows that count; None without one.
- `goal_rows` funzione: A mosaic's panel goals replace the whole only when every panel has one (planner.md).
- `offers` funzione: Each pair still asked with its hours per filter; empty until the question is asked.
- `offers_state` funzione: How many pairs wait, and whether "Decido dopo" hid the cards.
- `panels` funzione: Panels 1..count. With no panel goal at all each takes an even share of the whole field's (tavola Progetti); else each its own, null where it has none.
- `panels_of` funzione: A project's panel count: its grid's cells with a framing, else 1.
- `rows` funzione: Progetti rows, all or one project's, by priority then creation.

## backend/astrolog/spine/project_seasons.py

- `COLUMNS` costante: Columns of `project_seasons`, in row order.
- `MID_MONTH` costante: Day of the month whose night stands for the whole month.
- `VERSION` costante: Raised when a month is computed another way: every row is rewritten.
- `_GOAL_FILTERS` costante: the light's filters: frames for the stars do not make a project broadband
- `_PROJECTS` costante: framing centre first, else the catalog's, else the added object's
- `_Project` classe: A project whose seasons are computed: id, target, the brightest sky still counted (dark, or nautical twilight for narrowband) and the basis of its months.
- `_ids` funzione: Integer ids from the database, never user text: safe inside the statement.
- `_months` funzione: The night is the expensive part, shared: twelve per site, not twelve per project.
- `_projects` funzione: Each project with a centre: target, brightest sky still counted, basis of its months.
- `_written` funzione: The basis each project's good months were written with.
- `centres` funzione: A body moves: no centre, no season (planner.md, Sistema solare).
- `darkest` funzione: Nautical only where it is allowed and every goal filter is narrow: a broad one keeps the astronomical dark (planner.md, "Crepuscolo ammesso"). Without goals, broad.
- `goal_bands` funzione: The Moon bands of each project's goal filters; a project without goals is absent.
- `good_months` funzione: Enough hours on the 15th and a share of the best month: both from Impostazioni.
- `nautical_objects` funzione: Catalogue keys whose every project counts the nautical twilight: the Planner's months of that object are its projects' (#141); any other object keeps the astronomical dark.
- `refresh` funzione: Only the stale projects; how many were written. Without a home site, or its zone, no month is known and none is kept.

## backend/astrolog/spine/project_sky.py

- `Ask` classe: What one project's night depends on.
- `Ask.apart_deg` metodo: The most lenient band that night: one of its filters can shoot.
- `Nights` classe: One site's nights, shared by every project of the round: the Sun and the Moon are the expensive part.
- `Nights.__init__` metodo: Keeps the site, the Moon floor, the minimum altitude and the horizon; starts an empty cache.
- `Nights._midnight` metodo: The site's midnight of a night date, or the window's start without a zone.
- `Nights.moon_apart_deg` metodo: At local midnight: the instant the Moon's rule is read at.
- `Nights.of` metodo: A night at the site, computed once: window, twilight bands, Moon track and Moon age.
- `Nights.seen` metodo: Far enough from the Moon at midnight, the whole allowed sky; nearer, only where the Moon is under the rule's floor (ADR 0034).
- `Nights.sun_down` metodo: The Sun under the horizon: civil twilight and darker.
- `ask_of` funzione: What a project asks of a night: its target, darkest twilight allowed, Moon rule per band.
- `running` funzione: The running projects, as `project_ahead` wrote them.

## backend/astrolog/spine/project_tonight.py

- `COLUMNS` costante: Columns of a project's tonight: state, transit, Moon distance, visible and exposure seconds.
- `HALF_HOUR` costante: as weather/nights.py: an hourly value stands for the hour around its instant
- `State` classe: Whether a project's exposure tonight is known, or why not: no forecast, or no place.
- `VERSION` costante: a counter, not a rule
- `_GAP_S` costante: a minute of rounding at the edges, not a rule
- `_HOURS` costante: A night's hourly forecast at a site, from one weather model.
- `_overlap_s` funzione: Seconds a time span shares with the interval lo-hi, 0 if apart.
- `_seen` funzione: A project's night: forecast state, night-time transit, Moon distance in degrees, visible seconds and weighted exposure seconds.
- `_write` funzione: The new rows, the untouched ones kept, every other gone.
- `exposure_s` funzione: Each hour's light (0-100, ADR 0034) times the seconds visible inside it: the Meteo's Ore di posa, on this object's sky. None when a visible second has no light to weigh.
- `forecast_hours` funzione: The night's hours of the weather model the Impostazioni chose, as the Meteo shows them.
- `refresh` funzione: Only rows whose inputs moved; a project no longer running loses its row. How many were written.

## backend/astrolog/spine/project_write.py

- `MOVING` costante: Refusal codes of a new project: a moving object, an object neither in the catalog nor added.
- `NOT_FOUND` costante: Refusal codes of a new project: a moving object, an object neither in the catalog nor added.
- `Origin` classe: `projects.origin`.
- `UNANSWERED` costante: The (object, rig) pairs asked by the first reading's question and not answered yet.
- `_OFFER` costante: The framing of an (object, rig) pair still asked by the first reading's question.
- `all_finished` funzione: Tutti finiti: every pair still asked stays in the Archivio.
- `answer` funzione: `False` when the pair is no longer asked (an old page). A pair with a project keeps it: the project wins over a Finito said before.
- `answer_all` funzione: Each `(slug, rig_key, finished)`; then the derived rows follow once.
- `follow` funzione: Frames, hours, the question and medians, inside the write.
- `insert` funzione: Raises `sqlite3.IntegrityError` when the pair has one: one project per object and rig.
- `refusal` funzione: Why `slug` cannot be a project, or None: a body or a comet moves; neither in the catalog nor added by hand. The Archive's 'in corso' label asks it too.

## backend/astrolog/spine/rewrite.py

- `MARK_WEIGHT` costante: Calibrations applied: pixels changed. Two programs: header touched only, as solvers or metadata fixers do to a raw. Calibrated wins. order only
- `originality` funzione: Lower is more original. The capture software alone is not enough: a processor often keeps the acquiring program's key.

## backend/astrolog/spine/rig_card.py

- `FRAME_ASPECT` costante: board `confronto`
- `FRAME_MARGIN` costante: The comparison frame: the widest field plus 15%, never under 0.9 deg, two thirds as tall. board Attrezzatura v82, `confronto` 323
- `FRAME_MIN_DEG` costante: board `confronto`
- `PIECE_NAMES` costante: SQL: the columns `piece_of` reads, from the optics `o` and camera `c` that `pieces_join` joins.
- `Piece` classe: An optics or camera as the title reads it.
- `Slot` classe: The ten parts of a rig, in the card's order (board v82 `PARTI`).
- `_SLOT_OF_PART` costante: A rig guides with a scope or an OAG (ADR 0021): either fills the one slot.
- `field_boxes` funzione: Each rig's field (width, height in degrees) as a box on one frame, in percent, and the full Moon on that frame. A box never taller than the frame; no fields, no frame.
- `piece_of` funzione: The optics or camera of a rig row read with `<role>`, `<role>_brand`, `<role>_model`.
- `pieces_join` funzione: SQL joining `holder`'s optics as `o` and camera as `c`: a rig `g`, or a production row.
- `short` funzione: The model if written, else the name without its brand, else the whole name. No list of brands: only the one written on the piece.
- `slots` funzione: Which slots hold something, in card order. Filters are not a slot: they sit in the ring.
- `title` funzione: The rig's one name (#141): yours, else its two pieces short, "?" for the missing one (board `corto`).
- `title_of` funzione: The title of a rig row read with its name and its two pieces' brand and model.

## backend/astrolog/spine/rig_numbers.py

- `DAWES_ARCSEC_MM` costante: Dawes resolution limit times aperture: arcsec x mm.
- `FULL_LOAD_PERCENT` costante: Only the percentage, a warning above the payload: no maker publishes a margin.
- `GUIDE_SCALE_RANGE` costante: Guide camera scale range judged good, arcsec/px.
- `RigCard` classe: A rig's pieces as cards: the chosen part, else the most used. `guide` is a guide scope or an OAG, its `kind` says which.
- `SEEING_PER_SCALE` costante: Best sampling is 1/3 to 1/2 of the seeing: read backwards, seeing from 2x to 3x the scale.
- `_EMPTY` costante: Each number's fields, all null when a datum is missing.
- `_MissingError` classe: The first datum a number lacks: kind of piece, and field (None: the piece itself).
- `_MissingError.__init__` metodo: Keeps the kind of piece missing and its field, None for the piece itself.
- `_back_end` funzione: The reducer when there is one, else the optics: its circle and backfocus are the train's.
- `_backfocus` funzione: The train's thickness against the required backfocus, in mm, with the verdict.
- `_backfocus_verdict` funzione: Only with the maker's tolerance: no single convention, it depends on the optics.
- `_carried` funzione: The rig's pieces the mount carries, each card with its kind; the mount not among them.
- `_coverage` funzione: Whether the image circle of reducer or optics covers the sensor diagonal, both in mm.
- `_dawes` funzione: The optics' Dawes limit in arcsec from its aperture.
- `_field` funzione: The rig's field of view, width and height in degrees.
- `_focal` funzione: The rig's focal in mm, or `_MissingError` without one.
- `_focal_ratio` funzione: The rig's focal ratio: its focal over the optics' aperture.
- `_guide_ratio` funzione: Guide scale over imaging scale.
- `_guide_scale` funzione: The guide camera's scale, arcsec/px: on the guide scope's focal, or the rig's for an OAG.
- `_guide_scale_number` funzione: The guide scale in arcsec/px, whether it is in the good range, and the guide's kind.
- `_load` funzione: The carried weight as a percent of the mount's larger payload, in kg.
- `_native_ratio` funzione: The optics' own focal ratio: its focal over its aperture.
- `_need` funzione: A piece's card, or one of its fields; raises `_MissingError` naming what is missing.
- `_one` funzione: One number with `missing` None, or its fields null and the first missing datum named.
- `_sampling` funzione: The imaging camera's scale on the rig's focal, arcsec/px.
- `_sampling_number` funzione: The rig's scale in arcsec/px with the seeing range it samples best.
- `_seeing_floor` funzione: The star the rig draws with no seeing, F: diffraction and pixel in quadrature (ADR 0039), on the frames' binned scale, as the frames' judgments read it.
- `_sensor_mm` funzione: A camera's sensor width and height in mm from pixel size and pixel counts.
- `_sensor_size` funzione: A camera's sensor width and height in mm, as a number.
- `_train` funzione: What sits between the back of the reducer (or optics) and the camera. The filter does not count: its focus shift is not verified (ADR 0021).
- `field_deg` funzione: The sensor's sides on the sky, in degrees: a rig's or the Planner's trial setup, by the frame's own formula (`units.field_deg`).
- `numbers` funzione: Every number of the rig, in the board's reading order.
- `piece_numbers` funzione: The numbers on a piece's own card: Dawes and the native focal ratio on an optics, the sensor on a camera.
- `pieces` funzione: The pieces the numbers read, by id: the optical train draws the same ones.

## backend/astrolog/spine/rigs.py

- `CARRIED_FIELDS` costante: What a rig carries to its frames' new key.
- `GUIDES` costante: A rig guides with a guide scope or an OAG, never both (ADR 0021): choosing one drops the other.
- `KEY_KINDS` costante: Only these kinds are in a rig's key (`optics|camera|focal`). `follow_rename` looks at names, not kinds, and real guide cameras carry camera-family names: called for one, it would move others'.
- `NEEDS_A_RIG` costante: Without frames these say "no rig carries it", not "the files are silent": a rig is the remedy.
- `NotOfKindError` classe: The piece given to a rig as a part is not a piece of that kind.
- `OVER_THE_FILE` costante: Where your word wins over the file's; for the other kinds it only fills the file's silence, since a piece the files name is renamed, never replaced.
- `PART_FIELDS` costante: A part you give a rig is a declaration too: the kind as field, the piece's name as value.
- `RIG_ROWS` costante: Every rig with focal in mm and its optics' and camera's names, brands and models.
- `RigExistsError` classe: You already have that rig: same optics, same camera, focal within `units.FOCAL_TOLERANCE`.
- `RigField` classe: The fields of a rig's declarations.
- `RigNameTakenError` classe: Another rig already has that name, in any case: like two pieces or two filters.
- `SPACER_FIELD` costante: the queries say it as `LIKE 'spacer:%'`
- `VALUE_KINDS` costante: The pieces a rig declaration carries in its value, with the kind as field: the parts you give it.
- `WrongKindError` classe: A rig is made of an optics and a camera you own: another piece does not fit.
- `_CHOSEN` costante: The field is the piece's kind, so a guide camera named like a camera is never taken for it.
- `_SPACERS` costante: Spacers declared on each rig key, by name then id.
- `_rig` funzione: One rig's `RIG_ROWS` row; LookupError if there is no such rig.
- `_rig_or_none` funzione: One rig's `RIG_ROWS` row, None if there is no such rig.
- `carry_declarations` funzione: Copied, not moved: on a change of mind the new rig finds them there.
- `chosen_for` funzione: `normalize` asks it for every frame: a lookup by key, not all the declarations.
- `chosen_parts` funzione: Per rig key, the piece you gave it for each kind.
- `create_declared` funzione: Also written among the declarations: merging its optics or camera deletes the rigs, and `normalize` remakes them only from frames.
- `decl_key` funzione: A rig's stable key from optics, camera and focal: what its declarations hang on.
- `declare_part` funzione: `None` drops the user's word and goes back to the files'. Returns the frames requeued to `normalize`, which writes the part on each: none if nothing changed.
- `declare_rig` funzione: Among the declarations, not in the row a merge can delete: the name comes back by itself when `normalize` rebuilds the same rig.
- `declare_spacers` funzione: The whole list replaces the one there is. No frame carries a spacer: nothing is requeued, and `write_spacers` gives them the rig's hours.
- `drop_empty` funzione: Detected rigs left without frames would look real with zero hours; a hand-written one stays.
- `find_rig` funzione: The unique index is on exact equality: the focal grouping lives here. With the archive's focal groups a rig joins only its own group: the first within tolerance chains 1000 to 1060.
- `follow_piece` funzione: Optics and camera move the rig key and the gear answers, a chosen part the value naming it.
- `follow_rename` funzione: The key carries the piece's name: without following it the rig's name would be orphaned and the rebuilt rig would come back nameless.
- `optics_less_key` funzione: The key the user named or mounted the optics-less rig on, focal by the rigs' rule: the rig may be gone, its declarations are not.
- `restore_declared` funzione: Remakes your rigs a merge deleted: the key already followed the kept piece (`follow_rename`), here the row comes back. Returns the rigs remade.
- `rig_for` funzione: (id, created?). `rigs.focal_mm` is fixed at creation: nearby focals join without moving it, which would rewrite a value the user has already seen.
- `rig_names` funzione: Rig key -> the name the user gave it.
- `rigs_with_keys` funzione: The key read and the key written both come from here, or a rig's name would land on another.
- `spacers` funzione: `{rig id: [spacer id]}` from the declarations: one home for parts, hours and numbers.
- `titles` funzione: Each rig as Gear titles it (`rig_card.title`): where a page names a rig away from Gear.
- `write_spacers` funzione: Before counting: the hours of a spacer are its rigs'.

## backend/astrolog/spine/search.py

- `_ANY_YEAR` costante: leap year, so 29 Feb exists
- `_BY_NAME` costante: Nights with frames of the named objects or mosaics, read from the frames.
- `_DAY_MONTH` costante: Day, month name, optional year: 5 march 2026.
- `_GEAR` costante: Pieces and filters you own, with what the counter wrote; "no filter" is not one.
- `_ISO` costante: A typed ISO date: 2026-3-5.
- `_LATEST` costante: The page's nights first, then their frames: counted for the twenty shown, not for all found.
- `_MONTH` costante: Month name and optional year: march 2026.
- `_MONTHS` costante: The active languages' month names, full: an abbreviation like "mar" or "set" is also a word.
- `_MONTH_DAY` costante: Month name, day, optional year: march 5, 2026.
- `_MONTH_YEAR` costante: A typed month and year: 3/2026.
- `_MOSAIC_NIGHTS` costante: Nights with frames of the named mosaics; `?` the JSON list of their keys.
- `_NAMED_MOSAICS` costante: Confirmed mosaics so named, by the user's free name or their catalog entry (#18); the answer's two forms are the Archive's (`archive.OF_*`).
- `_NAMED_OBJECTS` costante: Objects so named: one of their names `_WHOLE`, or their catalog entry recognised.
- `_NIGHTS` costante: One page of found nights, newest first, with site and frame counts.
- `_NUMERIC` costante: Two numbers and an optional 2- or 4-digit year: 5/6, 5.6.26, 5-6-2026.
- `_RECOGNISED` costante: The keys the Planner's recogniser found, as a JSON list (#141).
- `_SITES` costante: Sites whose name matches the search, with their shown nights, default site first.
- `_WHOLE` costante: A name holding the typed text; ending in a figure, not followed by one: "M 3" is not M 31, and "NGC" still finds NGC 7000. Each `?` is the typed text folded, without `%`.
- `_WHOLE_ARGS` costante: the `?` in `_WHOLE`
- `_WRITTEN_BY_NAME` costante: The same nights, as `archive_rows.write` left them (ADR 0048).
- `_day` funzione: `LIKE` pattern on `nights.night_date`, `_` where not written; `None` if no such day.
- `_examples` funzione: The empty field's hints from your own archive: the most used piece, the default site.
- `_gear` funzione: Most time first, then by name; a piece not yet counted goes last.
- `_named` funzione: Objects and mosaics a name finds, one rule for both groups: a name whole, or the Planner's recogniser; its designation starts aside, as "M 3" is not M 31.
- `_nights` funzione: By date when `q` reads as one, else by the objects shot; `why` says which (Cerca v77).
- `_none` funzione: The empty answer: no objects, gear, sites or nights.
- `_objects` funzione: The Archive's rows of the named objects and mosaics, most time first; the catalog's common name beside the name.
- `_readings` funzione: (year, month, day) the text can mean. `5/6` means both, day/month and month/day: the search does not know where the user learned to write dates.
- `_sites` funzione: Sites whose name matches, default first, with their nights; the first `limit` and total.
- `_whole` funzione: `_WHOLE` on a column lowered and without spaces.
- `_why` funzione: Why nights were found: by the dates read, by the one object found, or by objects.
- `_year` funzione: A typed year as a number, two digits read as 20xx; None if not typed.
- `date_readings` funzione: (year, month, day) of the real dates `q` writes, in the common forms; none if not a date.
- `find` funzione: `{kind: {items, total}}`, at most `limit` per kind, plus `archive_empty` and `examples`. Blank `q`, or no frames, finds nothing of the archive (Cerca v77).
- `night_dates` funzione: `LIKE` patterns of the dates `q` writes; none if it is not a date.

## backend/astrolog/spine/signature.py

- `Answer` classe: NAMES, never row ids: a merge deletes the row, and the answer must survive it.
- `AnswerOnPage` classe: The filter by id, as the dropdown holds it; `None` once that filter is gone.
- `FilterAnswer` classe: The filter words of an answer; "colour" is not one: it is written on the camera's card.
- `Parts` classe: What the header says, spellings normalized as an alias is: a rename leaves the key alone.
- `Parts.same_as` metodo: The focal by the rigs' rule: 800 mm and 803 are one signature, as they are one rig.
- `_FILTER_WORDS` costante: The filter words a stored answer may hold; anything else reads as no filter answer.
- `_SAME_SENSOR` costante: Copies included: whoever answers requeues them too. The sensor narrows by index-free equality.
- `_every_answer` funzione: Also under a key no reader parses: a name followed is never left behind.
- `_read` funzione: A malformed row counts as no answer, and is logged: it is a user's answer being lost.
- `_text` funzione: A stored answer's text trimmed; None if blank or not text.
- `answer` funzione: The gear answer stored for this signature key, None if not answered or unreadable.
- `answer_for` funzione: The first by key: two answers within one focal tolerance are not chosen between at random.
- `answers` funzione: All of them, read once per round or page: an archive has a handful of signatures.
- `as_page` funzione: `ids` from `filter_ids`.
- `declare` funzione: Write the gear answer for this signature key as a declaration.
- `filter_ids` funzione: Every filter by name, for the answers of a whole page.
- `follow_filter` funzione: Renamed or merged, the filter carries the answer along, or its frames lose it.
- `follow_piece` funzione: On the old name the piece would be reborn beside the new one at the next round.
- `frames_of` funzione: Copies and frames an earlier answer settled included: that is how one changes one's mind. Same focal rule as `answer_for`, both ways round: who reads the answer is requeued.
- `key_of` funzione: A header signature's key: its parts as a JSON list.
- `parts_of` funzione: A `TELESCOP` the software calls the mount says nothing of the optics: two mount names of one ASIAIR user would otherwise ask the same camera twice.
- `parts_of_key` funzione: `None` for a key no reader wrote: a malformed answer is no answer.
- `requeue` funzione: Send this signature's frames back to normalize; their ids.

## backend/astrolog/spine/signature_page.py

- `_BY_FRAME` costante: Frames that ask camera, optics or filter, grouped by signature, night, subject; counted frames.
- `_COLUMNS` costante: Grouped in SQL, never a row per frame; the rig's camera says what normalize settled.
- `_NATIVE_FOCALS` costante: Every optics' own focal in mm, by name.
- `_Read` classe: What every card looks up, read once for the page: never a query per row or per card.
- `_Read.of` metodo: Reads what every card looks up once: instrument names, colour, focals, filter ids.
- `_add` funzione: Add a row to its card: frames, subjects, parts asked, spellings, optics and focals seen.
- `_asks` funzione: (camera, optics, filter): what this row needs, answered or not. The night settles a frame with no camera, and its optics too when it names one.
- `_bucketed` funzione: Focals within the rigs' tolerance are one signature, whatever the files' order.
- `_camera_of` funzione: What normalize settled, else what the header, the answer or the night would give.
- `_card` funzione: A new gear card from its first row: header camera, telescope, sensor, nothing counted yet.
- `_native_focal` funzione: Proposed when the frames are silent: without a focal the answer's rig would stay a twin of the detected one forever (`rigs.rig_for`).
- `_only` funzione: With two values in one card nothing is chosen for the user, and a blank means "unknown".
- `_shown` funzione: Complete when every part asked has its answer; the native focal only where frames are silent. A spelling some file calls the mount is never offered as the optics.
- `by_signature` funzione: Largest first. A row that needs nothing is shown only under an answer, which wins over the night. `only` keeps one card: the whole page for each answer of an Apply costs the square.
- `row_of` funzione: The one gear card of this signature key; None if none of its frames asks a part and it has no answer.

## backend/astrolog/spine/site_horizon.py

- `MAX_BYTES` costante: a horizon is a few hundred short lines: N.I.N.A.'s own example is five
- `PROFILE_STEP_DEG` costante: the page draws and reads one direction per degree
- `_BOMS` costante: Byte order marks a horizon file may start with, and the codec each means.
- `_ROUND` costante: hundredths of a degree: below what any horizon measure holds
- `_text` funzione: UTF-8, or UTF-16 with its mark as Windows Notepad saves it.
- `put` funzione: In the caller's transaction, on a site that exists. Raises `HorizonError` when the file holds fewer than two azimuth-altitude pairs.
- `remove` funzione: In the caller's transaction.

## backend/astrolog/spine/site_requeue.py

- `_NIGHTS_FRAMES` costante: Frames on a site's detected nights, or on all its nights when asked.
- `adopt_nights` funzione: The app's guesses follow the new home; declared nights are answers and stay. So does a date the new site already has: failing the move would be worse, and that night moves by hand.
- `requeue_nights_of` funzione: The nights the app gave that site: moved, their coordinates may no longer fall there. With a new zone also the declared ones, cut again with it (#16).
- `requeue_waiting` funzione: Frames stopped on their place: near a touched point, answered with a renamed site, waiting for a home, and always those of a site without a zone, which a moved site may give one.

## backend/astrolog/spine/stage_run.py

- `frame_safely` funzione: None if the frame broke: it is then marked `failed` with its reason and counted.
- `watched` funzione: `at_end()` runs whether the run ends, is stopped or breaks. The status written into the yielded dict goes into the closing log line.

## backend/astrolog/spine/stages.py

- `AFTER_THE_SKY` costante: the stages that wait for it
- `DEPENDS` costante: stage -> the stages it needs
- `FOLDER_SAYS` costante: The answer of a frame's folder; the waiting rule itself is the `frame_waits` view in `schema.sql`.
- `SETTLED` costante: `group` stops frames `identify` skipped with their reason, else they stay pending and the residue never reaches zero.
- `SKY_TRIED` costante: Sky said, or never tried (no file in a live root): a timeout frees `identify` on the header's name, a sky later sends it back (schema `asks_type_sky_*`).
- `STAGES` costante: The stages with a row per frame, the words of the `frame_stages.stage` CHECK.
- `StageName` classe: What the board runs. `scan` reads folders and has no row in `frame_stages`; `solve` is the pipeline's, behind (ADR 0030): its state is `pipeline_solutions`, never a stage row.
- `StageStatus` classe: A frame stage's status: pending, done, failed or skipped.
- `WAITING_FROM` costante: An unknown-type frame waits before `identify` until a solved sky or a folder `light` answer frees it (a `calibration` answer keeps it waiting), or a dark would become hours.
- `WAITING_SQL` costante: a mark on the frame, since `invalidate` resets stage rows; the schema's triggers rewrite it on every write to an input of the rule
- `WAITING_STAGES` costante: Stages a waiting frame does not run.
- `_PENDING` costante: Frames pending in a stage.
- `_READY` costante: Frames pending at a stage.
- `_READY_LIMIT` costante: `_READY` capped at a number of frames.
- `_READY_NOT_WAITING` costante: `_READY` without frames waiting for a type answer.
- `_READY_ONE` costante: `_READY` narrowed to one frame.
- `_READY_ORDER` costante: `_READY` oldest frame first.
- `_READY_SETTLED` costante: `_READY` only for frames an upstream stage left in one of the given statuses.
- `_READY_SKY_TRIED` costante: `_READY` only for frames whose sky was tried or cannot be.
- `_SKY_UNTRIED` costante: the frames the pipeline has still to try: the solve's residue, behind
- `_WAITING` costante: Frames pending in a stage while they wait for a type answer.
- `_blocking` funzione: The upstream stages whose failure holds `stage` for ever, the whole chain up.
- `_not_held` funzione: Without the frames a failed upstream stage holds: no run would ever take them.
- `_pending_sql` funzione: SQL counting a stage's pending frames, leaving out those a failed upstream stage holds.
- `count_pending` funzione: Frames still to work in one stage, those waiting for an answer not counted.
- `downstream` funzione: The stage and every stage that depends on it, directly or not.
- `invalidate` funzione: The only way back to `pending`, for the stage and everything downstream: every user declaration calls it, and the later stages redo themselves.
- `mark_pending` funzione: Queue a new frame as pending in every stage; rows it already has are kept.
- `passed_by` funzione: The frames the stage has already been through, done or skipped: what a change upstream of it sends back (a frame skipped for lack of a name may have one now).
- `pending_by_stage` funzione: Frames waiting for an answer are not work: counted, the residue would never reach zero and every run would restart for nothing.
- `ready` funzione: Settled upstream, oldest first; in `WAITING_STAGES` none waiting for a type. `frame_id` asks if that one is still ready: removing a folder mid-run can send it back.
- `set_status` funzione: Write a frame's status and reason in one stage; ValueError on an unknown status.
- `waiting_sql` funzione: The same predicate as `WAITING_SQL`, or `ready` and this count would disagree. `CROSS JOIN` starts from the marked frames, not from every queued stage row.

## backend/astrolog/spine/theme.py

- `ThemeNow` classe: The theme shown now, dark or light, and the next change in the site's zone.
- `_edges` funzione: When the Sun sets and rises on a site's written night; None if the night is not written.
- `_next_sunset` funzione: First sunset written after now, tonight or later: a midnight sun skips its nights.
- `shown` funzione: None when the night is not written yet (no site, no zone, round still to come).

## backend/astrolog/spine/typeless.py

- `ANSWERS` costante: The words live in `declarations`, because `stages` reads them too to know who is ready.
- `_WRITTEN` costante: The written typeless folders with the type the user answered on each.
- `answer` funzione: A malformed row counts as no answer: the frames wait instead of becoming hours on a guess.
- `answer_at` funzione: The scan asks before writing the frame, so the key comes from the path, not the database.
- `by_folder` funzione: Largest first, as `typeless_folders.write` left them. An answered folder stays, or changing one's mind would be impossible; `only` keeps one folder.
- `declare` funzione: The word, not a row id, keyed on the folder: the answer must survive a reset of what was detected.
- `frames_of` funzione: Copies included: a copy has its own sky, even though on screen it is not counted.
- `row_of` funzione: The one typeless-folder card of this folder key, None if it asks nothing.

## backend/astrolog/spine/typeless_answer.py

- `_WAITING_AND_ATTACHED` costante: What it carries, not the state of `identify`: an `invalidate` meanwhile makes it pending without detaching anything. Without a live folder nothing is detached: nobody could answer.
- `_stop` funzione: Requeue frames from where waiting starts and detach what they gave; then the derived tables are rewritten, unless `rewrite` is off.
- `apply_answer` funzione: Returns the requeued frames. "Photos" go on, their sky back with the waiting mark (schema `frame_sky`); "calibration" stops and detaches them.
- `detach` funzione: Object, night, session, measured sky and mosaic panel. The stages that would redo them no longer take these frames, so without this their hours would stay for good.
- `detach_waiting` funzione: For whoever changes a frame's folder: it reads the waiting mark they already rewrote. Returns the frames stopped and detached; those freed see their sky again (`frame_sky`).
- `rewrite_derived` funzione: No stage works stopped frames any more, so the derived tables they moved are rewritten here: whole, so once after many answers gives what once per answer gave.

## backend/astrolog/spine/typeless_folders.py

- `_ANSWERED` costante: Answered folders inside a live registered root, the deepest root first.
- `_BY_FOLDER` costante: Starless frames are not asked (`typeless`); undecided: tried, no sky, not for lack of stars.
- `_COLUMNS` costante: Columns of the typeless folders' table, in row order.
- `_PROOFS` costante: The proofs next to the question, per folder and night: the skip above is per folder, so apart.
- `_proofs` funzione: `{folder key: (nights, seconds, untimed)}`; a copy's night is its original's.
- `write` funzione: A folder where the sky tells every frame and nobody answered asks nothing. An answered one stays even when its frames left (the scan keeps no calibration): or it could not be undone.

## backend/astrolog/spine/undated.py

- `FOLDER_NIGHT` costante: The night's date the user said, on the folder: the `group` stage reads it.
- `_KEY_OF` costante: The folder key of one frame.
- `_RIG_NIGHTS` costante: The nights a rig already has: "a night with the same setup" is one of these.
- `_UNDATED` costante: `julianday` fails where `clock.night_date` fails on canonical dates; only the calendar's first and last days differ. A frame grouped by the answer keeps a NULL date: the question stays.
- `_night_said` funzione: A stored night answer if it is text; anything else counts as no answer.
- `answer` funzione: The night date the user gave this undated folder, None if not answered.
- `answer_of_frame` funzione: For `group`: the night said on the frame's folder, if any.
- `by_folder` funzione: Largest first. `frame_ids` holds copies too: a copy is grouped like its original.
- `declare` funzione: Written on the folder, then its frames are grouped again.
- `nights_by_rig` funzione: The nights of many rigs in one query, for a page with many folders.
- `nights_of` funzione: Every night of these rigs, once each, most recent first.
- `rig_nights` funzione: Most recent first: the shot without a date is usually a recent one being sorted out.

## backend/astrolog/spine/unfiltered.py

- `_COLOUR` costante: The camera type the files voted for one camera, by name.
- `_COLOURS` costante: The camera type the files voted for every camera.
- `_JUNK` costante: Says nothing: digits, dashes, a camera word; `open` an empty slot, asked by signature like none and no filter (spina-normalize.md)
- `_OF_CAMERA` costante: Frames without a Bayer matrix on rigs with this camera.
- `_voted_colour` funzione: What the FILES voted (`camera_specs`), not what the user wrote on the card.
- `colour_reader` funzione: `is_colour` for many cameras, same rule: the cards and the files' votes read once each.
- `declare_sensor` funzione: A filter answer also writes mono, over an earlier "colour" too, unless the files say colour: there the answer speaks of the filter, and the sensor is theirs to tell.
- `is_colour` funzione: The card first, then the files' vote, as the page shows the card (`gear.camera_specs`). `voted` is the vote normalization takes before its round (`camera_specs.ahead`).
- `requeue` funzione: Copies and frames already answered included, or changing one's mind would move nothing. Frames with a matrix stay out: OSC whatever the answer, reworking them would be dead work.
- `says_no_filter` funzione: Missing, garbage, or the standard form "none".
- `written_colour` funzione: The camera type the user wrote on the camera's card, None if unwritten.

## backend/astrolog/spine/unnamed.py

- `FRAMES_KEY` costante: The head of a group card's key on Da confermare: the page and the candidates' writer share it.
- `Group` classe: A group as the page asks it, with the opener's pointing. `first_frame` and `last_frame` tell two pointing-less targets of one night apart: only frames that say the time count.
- `_ANSWERS_OF_GROUP` costante: Two are enough to tell one answer from a disagreement. `CROSS JOIN` starts from the group's frames, or SQLite would walk every frame answer for each group.
- `_ANSWERS_OF_GROUPS` costante: Each unnamed group's distinct object answers on its asked frames.
- `_ASKED` costante: The frames a group's answer is about: a sky with candidates decides by itself, so those frames neither take the answer nor carry one that counts. Without a sky yet (NULL) they are asked.
- `_BY_GROUP` costante: A sky that says nothing counts as none. Frames waiting on their type stay out: answering with an object would turn a calibration into hours. `EXISTS`, or SQLite starts from every frame's stages.
- `_FINGERPRINTS_OF_GROUP` costante: Fingerprints (header identity) of an unnamed group's asked frames.
- `_FRAMES_OF_GROUP` costante: Copies and frames with a sky included: `identify` makes the choice again.
- `_GROUPS_OF_NIGHT` costante: `IS`, not `=`: "no date" is a group as well.
- `_OF_FRAME` costante: What a frame's unnamed group is chosen from: night, camera, telescope, pointing, sensor.
- `_answers` funzione: `answer` of every group in one query.
- `_field` funzione: The short side of the field, in degrees.
- `_said` funzione: The one answer its frames carry, which newcomers take. Two answers are none.
- `_shown` funzione: Stored group answers as the page shows them, "not an object" included.
- `_written` funzione: A raw header value as the page shows it.
- `answer` funzione: A gone catalog entry is no answer: its frames stay a question.
- `assign` funzione: Chosen on arrival and written on the frame. Compared with the opener's pointing, kept in the key: a fixed grid would split a dithered target, comparing every member would chain.
- `by_group` funzione: Largest first. A group of only copies asks nothing.
- `declare` funzione: On every frame's fingerprint, so a frame that changes group carries it. Rewritable; an unknown slug is refused before writing.
- `key_of_frame` funzione: The unnamed group key written on a frame, None if it has none.
- `named_by_group` funzione: `(name, catalog entry)`, `NONE` for "not an object", `None` for no answer or a vanished slug: the user's word moves frames, it never makes them disappear.
- `requeue` funzione: All of them, copies and frames with a sky included: `identify` redoes the choice, and where the sky has candidates it makes the same one.

## backend/astrolog/spine/year.py

- `FilterRow` classe: One row of the year's filter list: kind, name, passbands, integration, share and how many filters it holds.
- `FilterShare` classe: One filter's share of the year: frames, integration, untimed frames, percent and ring arc.
- `Month` classe: One month of the year: frames, integration and untimed frames, last year's, bar heights. Also whether it is the current month or still to come.
- `RowKind` classe: What a row of the year's filter list stands for: a filter, the others summed, or no filter.
- `Year` classe: A year of the archive: nights, frames, integration, monthly bars, comparison with the last, and the filters' shares.
- `_NAMED_ROWS` costante: At most six rows: past five named, the first four and "altri N" (Dashboard stati H2).
- `_PER_DATE` costante: Same frames as the Nights page: inside a night, copies left out. Two sites on one date make one night, so the year counts dates, not night rows.
- `_PER_FILTER` costante: The year's time per filter, the frames naming none in their own row (`filter_id` NULL).
- `_by_month` funzione: One column per night date summed into twelve months, January first, rounded.
- `_filters` funzione: Each filter's time and share, the most shot first, no filter last (as the night's measures). On exact seconds: rounded one by one, two of 300.6 s make 602 of 601.
- `_months` funzione: The bars on the fullest month of both years: the comparison reads at a glance.
- `_per_date` funzione: Frames, integration seconds and untimed frames per night date, both dates included.
- `_row` funzione: One filter's share as a row of the list beside the ring.
- `_rows` funzione: The list beside the ring: past five named filters the rest in one row, its hours and share summed; the frames naming none stay last.
- `_same_day_before` funzione: The same day a year before; February 29 falls on the 28th.
- `_shares` funzione: Whole percents that add up to 100: the leftover points go to the largest remainders (Hamilton's method), so the list and the ring never say 99 or 101.
- `of` funzione: From January 1 to `today`, the night date of now at home. A night with frames but no timed frame is a night all the same.

## backend/astrolog/sqm_shots.py

- `SQM_SHOTS` costante: Mono behind L, colour behind no filter or a broad one; a filter answered later changes the set. c the card, p the spelling; your filter by its band (`filters.passband`, from its bands).

## backend/astrolog/startup.py

- `AlreadyRunningError` classe: Another copy holds the data folder: two would scan over each other.
- `LOCAL_HOSTS` costante: hosts that mean this machine only: they get a token
- `OWNER_ONLY` costante: File mode of the token: read and write for its owner only.
- `single_instance` funzione: OS lock on a file in the data folder, held while the returned file stays open; a dead process frees it. Taken: AlreadyRunningError.
- `token_for` funzione: Access token for a local host, written to `token` in the data folder; None on a NAS host.

## backend/astrolog/twilight.py

- `ASTRO_DEG` costante: Sun's altitude at the end of astronomical twilight, degrees.
- `CIVIL_DEG` costante: Geometric altitude of the Sun's centre at the end of each twilight.
- `NAUTICAL_DEG` costante: Sun's altitude at the end of nautical twilight, degrees.
- `RISESET_DEG` costante: Rise/set altitude: refraction 34' + apparent radius 16' = 50', for the Moon too.

## backend/astrolog/units.py

- `ARCMIN_PER_DEG` costante: Arcminutes in a degree.
- `ARCSEC_PER_DEG` costante: Arcseconds in a degree.
- `ARCSEC_PER_RAD_PER_1000` costante: Arcseconds in a radian, divided by a thousand: micron -> millimetre inside.
- `BORTLE_BOTTOM` costante: Class 1 is natural sky, 9 open below: the ends of the reverse direction.
- `BORTLE_FLOORS` costante: Bortle gave no bounds: ASTAP's table, as its SQM; strictly above, its 4.5 (>20.49) read as 5.
- `BORTLE_TOP` costante: Class 1 is natural sky, 9 open below: the ends of the reverse direction.
- `EXPOSURE_MS` costante: SQL: exposure of frame `f` to the ms, a group key: two equal exposures stay equal.
- `FOCAL_TOLERANCE` costante: A focal group spreads <= 5 % (max/min <= 1.05): it absorbs header jitter without chaining different optical setups.
- `GARSTANG_OFFSET_MAG` costante: Luminance to sky brightness, V = offset - 2.5 log10(cd/m2); gives Falchi's 174 back as 22.00.
- `MAD_TO_SIGMA` costante: MAD to sigma on a normal law: 1/Phi^-1(3/4).
- `MOON_DIAMETER_DEG` costante: The full Moon beside the rigs' fields, for scale.
- `MS_PER_S` costante: Milliseconds in a second.
- `NATURAL_SKY_CD_M2` costante: Natural night-sky background, else a perfect site has infinite brightness.
- `SECONDS_PER_HOUR` costante: Seconds in an hour.
- `SQM_MAX` costante: Outside the meters' own range an answer is a fault, not a sky. `schema.sql` repeats it in a CHECK.
- `SQM_MIN` costante: Outside the meters' own range an answer is a fault, not a sky. `schema.sql` repeats it in a CHECK.
- `angular_separation_deg` funzione: Through unit vectors rather than right-ascension differences, so the 0/360 wrap is not a case to remember.
- `angular_separations_deg` funzione: The same over numpy arrays, broadcast: one point against a catalogue or a night (#141).
- `believable_sqm` funzione: An absurd estimate is neither saved nor shown: it is treated as no answer.
- `bortle_of` funzione: Bortle class 1-9 of a sky brightness in mag/arcsec2, by ASTAP's floors; None without one.
- `field_deg` funzione: An unknown field is not invented: the solver would rather search by itself than search the wrong field.
- `focal_buckets` funzione: Each group is anchored to its smallest value, so the result does not depend on order and 560 -> 570 -> 580 -> ... cannot chain two different optics. Representative: the median.
- `focal_from_scale` funzione: The focal of the whole optical train, reducer included (ADR 0016); the pixel is the binned one, as `XPIXSZ`. Rounded to the millimetre: the measure spreads 0.2 %, the mm is below it.
- `hundredths` funzione: Beyond the second decimal the page would show digits nobody reads as a measure.
- `in_arcsec` funzione: A length in pixels as arcsec, by the scale in arcsec per pixel; None if either missing.
- `known_focal` funzione: `True` in JSON is an integer, and a zero or negative focal is not a focal: unknown, never invented.
- `median` funzione: Median, not mean: from three measures up one bad solve would move the mean and not the median; with two, the median is their mean. None missing ones; none at all: None.
- `median_of` funzione: The middle value, or the mean of the middle two, as `statistics.median`; empty raises.
- `most_frequent` funzione: `None` on a tie: between two values with the same files nothing is chosen at random.
- `physical_pixel_um` funzione: `XPIXSZ` includes binning (`docs/domini/spina-solve.md`): split in decimal, 11.4 / 3 is 3.8. Float32 tail cut by the header reader (`pipeline/values`), not here.
- `pixel_um_from_scale` funzione: The inverse of `scale_arcsec_px`, divided by binning because the measured scale is of the binned pixels. An unknown binning is not 1.
- `quantile` funzione: `ordered` sorted, not empty; p in 0..1. Between the two neighbours, type 7 of Hyndman & Fan 1996, numpy's and R's default.
- `radius_deg` funzione: Without a size the object is a point.
- `same_focal` funzione: Unknown on one side only is not the same; unknown on both, it is.
- `scale_arcsec_px` funzione: The derived scale knows neither binning nor the real optics: the solver's measured one always wins, this is the answer until a measure exists.
- `scale_from_cd` funzione: Arcsec per pixel of (CD1_1, CD1_2, CD2_1, CD2_2): root of the pixel area, square or not.
- `sensor_side_mm` funzione: One side of the sensor: never written, always derived from pixel and count.
- `separation_deg_from_cosine` funzione: The clamp is not caution: two parallel unit vectors give a dot product like `1.0000000000000002`, and `acos` of that raises.
- `sigma_from_mad` funzione: Robust sigma from a MAD already taken: one multiplication, one home (old/misura.py).
- `sqm_from_brightness` funzione: From artificial light in millicandela per square metre, as the services give it, to magnitudes per square arcsecond. A negative value is not a brightness.
- `sqm_of_bortle` funzione: Centre of class, so reading back gives same class. Class 1: natural sky, open above.
- `whole_minutes` funzione: Half a minute goes up, as the page's `oreEMinuti` (Math.round), not numpy's to-even.

## backend/astrolog/vocab/bodies.py

- `ADDED_SLUG` costante: An object the user added from Sesame's answer (step 41.5): the key of `added_objects` follows.
- `BODY_SLUG` costante: A built-in catalogue of eight, without rows in `catalog_entries`: the key never changes with the language, the name does (`spine.body_names`).
- `MINOR_SLUG` costante: A comet or an asteroid of the MPC's orbits (step 41.4): its designation is the key, its MPC name the name, in every language. Known only if `minor_bodies` holds it.
- `NAMES` costante: One row per body of `ephemeris.in_field.FIELD_BODIES`, one column per `config.LANGUAGES`.
- `_BY_NAME` costante: Body key by any of its names, casefolded.
- `added_of_slug` funzione: The `added_objects` key of an `added:` key; None for any other key.
- `added_slug` funzione: Object key of an object the user added from Sesame: `added:` and its key.
- `body_named` funzione: The whole name only: `Saturn Nebula` is NGC 7009, not Saturn.
- `body_of_slug` funzione: The body of a `body:` key; None for any other key.
- `is_body_slug` funzione: One of the eight: an answer naming another `body:` points at nothing.
- `is_builtin_slug` funzione: A key of the app's own, without rows in `catalog_entries`: a body, a minor body, an added object.
- `minor_of_slug` funzione: The MPC designation of a `minor:` key; None for any other key.
- `minor_slug` funzione: Object key of a comet or asteroid: `minor:` and its MPC designation.
- `moves` funzione: A body or a comet: no fixed project yet (planner.md, Sistema solare); an added object stays put.
- `name_in` funzione: A body's name in one of the app's languages.
- `slug_of` funzione: Object key of the Moon or a planet: `body:` and the body.

## backend/astrolog/vocab/filters.py

- `BANDS` costante: The PHYSICAL bands a filter lets through, the only ones declared: the other PASSBANDS (duo, tri, OSC, no filter) are labels derived from these.
- `DISPLAY_ORDER` costante: Every list of filters in the app, in this order (`docs/domini/notti.md`): broad, narrow, colour, the other known bands, unknown, "no filter" last.
- `MoonBand` classe: The three rows of "Luna per oggetto", strictest first.
- `NARROWBAND` costante: Narrowband (planner.md, "Crepuscolo ammesso", "Luna per oggetto"): the lines alone or together.
- `NO_FILTER_NAME` costante: The "no filter" row is born with it, and translating it is the page's job.
- `PASSBANDS` costante: every passband of the closed domain
- `Passband` classe: The passband a filter lets through: LRGB, narrow lines, dual and multi band, colour, none.
- `SCREW_ON` costante: Screwed in front of a colour camera a narrowband stays itself; a broad band there is the matrix.
- `Shooting` classe: A night's or a project's kind of shooting: broadband, narrowband, or both (#141).
- `_DUO` costante: Pairs with a name of their own in the closed domain; any other pair is MULTI_NB.
- `_NARROW` costante: emission lines
- `band_passbands` funzione: `passband_from_bands` for every set of bands, keyed by the bands sorted and joined with "+": a form colours a filter not saved yet with no rule of its own.
- `moon_band` funzione: OIII alone has its own row; any other narrow filter, dual band too, is "Ha, SII, dual band"; the rest, unknown included, is broadband.
- `passband_from_bands` funzione: The only road from bands to a passband, for whoever declares a filter and whoever reads it back, so a duo is not named two ways. Words that are not physical bands are ignored.
- `shooting` funzione: The night's kind from its two parts, the one writer of it (#141); None without either.

## backend/astrolog/vocab/header_value.py

- `_WS_RE` costante: a run of whitespace, collapsed to one space
- `_strip_trailing_indexes` funzione: `"efw (1) (2)"` -> `"efw"`. A loop, not a regex: `(\s*\(\d+\))+$` is quadratic.
- `normalize_header_value` funzione: `"ZWO Focuser (1)"` -> `"zwo focuser"`, `"ASCOM.ToupTek.AAF"` -> `"ascom touptek aaf"`, None -> "". A value that normalises to "" is not an alias: the writer rejects it.

## backend/astrolog/vocab/instruments.py

- `FilterSize` classe: A filter's size: 1.25 inch, 31 mm, 36 mm, 2 inch, or 50 mm square.
- `InstrumentKind` classe: The kind of piece of gear: optics, camera, mount, reducer, wheel, guiding, focuser, spacer.
- `OpticalDesign` classe: The design of an optics: refractor, Newtonian, SCT, RC, Maksutov, camera lens, or other.
- `RIG_KINDS` costante: The kinds a rig is made of: its key (`optics|camera|focal`), and the pieces its frames reach.

## backend/astrolog/vocab/moving.py

- `_MOVING` costante: Each branch closes a real false positive: no digit after the comet letter (`3C 273`), and a provisional form needs the year (`C 109`) and the end anchor (`2022 IC 1396`).
- `_NUMBERED_ASTEROID` costante: asteroid number in brackets: "(4)"
- `_NUMBERED_COMET` costante: The MPC's own spelling of each form above: "12P", "73P-C", "C/2023 A3", "4", "2023 DZ2".
- `_PROVISIONAL_ASTEROID` costante: Provisional asteroid designation, the whole name: year, two letters, number ("2023 DZ2").
- `_PROVISIONAL_COMET` costante: Provisional comet designation: kind letter, year, half-month code, fragment ("C/2023 A3").
- `designation_of` funzione: The MPC designation a written moving name means, as `minor_bodies` keys it; `None` for a name that is no designation. The case and the separators are the writer's, not the MPC's.
- `is_moving_designation` funzione: A bare-numbered asteroid (`433 Eros`) is not recognised: it has the shape of a Flamsteed name (`104 Herculis`) and of working names (`600 Second Darks`).

## backend/astrolog/vocab/object_label.py

- `PALETTE_NOISE` costante: Palette and processing words dropped from the end of an object name.
- `_strip_palette_suffix` funzione: The name without trailing palette words, its first word always kept.
- `clean_object_name` funzione: Empty or None comes back as is; a non-string raises, since it is not a name.

## backend/astrolog/vocab/sensors.py

- `FILE` costante: the shipped sensor list
- `Group` classe: The sensors of one use, for the sensor picker.
- `Sensor` classe: A known camera sensor: name, pixel size, resolution, colour, uses and its source.
- `Sensor.height_mm` metodo: The sensor's height in millimetres, from pixel size and rows.
- `Sensor.width_mm` metodo: The sensor's width in millimetres, from pixel size and columns.
- `Use` classe: What a sensor is made for: deep sky, planetary, solar, or other.
- `_ORDER` costante: Order of the sensor groups for each use asked.
- `_in` funzione: Whether a sensor belongs to a use's group; `other` holds those with no use.
- `_row` funzione: One sensor from a file row; `other` among its uses is dropped, no use means other.
- `all_sensors` funzione: The shipped sensor list, largest first, read once.
- `groups` funzione: A sensor of two uses sits in both groups; empty groups are left out.
- `read` funzione: Largest first. One bad row spoils the file: a half list would hide sensors silently.

## backend/astrolog/weather/cams.py

- `URL` costante: Open-Meteo air quality, CAMS
- `VARIABLES` costante: Open-Meteo air quality variable -> our hourly field: aerosol optical depth, dust in ug/m3.
- `parse` funzione: Hourly aerosol and dust from the air quality answer; BadAnswerError when incomplete.
- `url` funzione: Request of a site's hourly aerosol and dust, yesterday to seven days ahead.

## backend/astrolog/weather/climate.py

- `BAD_ANSWER_WAIT` costante: A year too short is still short at the next `forecast.RETRY_S` retry: wait a day instead.
- `MIN_NIGHTS` costante: fewer nights would be one season's usual, and better no comparison than a wrong one.
- `URL` costante: The reanalysis archive does not answer at 700 hPa; the historical forecast archive does.
- `VARIABLE` costante: Open-Meteo's hourly upper wind at 700 hPa
- `YEAR_DAYS` costante: one request a year
- `_due` funzione: Whether to ask now: never asked, a year since, the site moved, or a failure's wait over.
- `_moved` funzione: The usual belongs to a place: a site that moved asks again now, not in a year.
- `_night_means` funzione: Mean wind of each whole night, over its verdict window: the day says nothing of the nights one shoots.
- `_percentiles` funzione: The 101 percentiles, interpolated between the two neighbours.
- `_write` funzione: Writes the site's night-wind percentiles; too few nights or a bad answer: BAD_ANSWER.
- `step` funzione: One call if due, and its outcome; `None` when not due.

## backend/astrolog/weather/dew.py

- `CONVECTIVE_MM_DAY_K` costante: Convective heat gain on the air-dew point spread, mm/day per K.
- `CUTOFF_GAIN` costante: Growth of convection past the wind cutoff.
- `CUTOFF_MS` costante: Wind speed past which convection swamps dew, m/s.
- `CUTOFF_POWER` costante: Steepness of the wind cutoff.
- `DEW_POINT_BASE` costante: Dew-point coefficient of the sky factor at sea level, thousandths per degC.
- `DEW_POINT_LINEAR` costante: Change of the dew-point coefficient per km of elevation.
- `DEW_POINT_SQUARE` costante: Change of the dew-point coefficient per km^2 of elevation.
- `ELEVATION_LINEAR` costante: Sky factor per km of elevation.
- `ELEVATION_SQUARE` costante: Sky factor per km^2 of elevation.
- `KELVIN` costante: Kelvin at 0 degC.
- `KMH_PER_MS` costante: km/h in one m/s.
- `OKTAS` costante: Eighths of a whole sky.
- `RADIATIVE_MM_DAY` costante: Eq. 25's elevation polynomial, H in km: NREL pvdeg writes 1.04963*H**2, p. 12 prints H.
- `REFERENCE_K` costante: Reference temperature of the radiative term, kelvin.
- `_sky_factor` funzione: Eq. 25's first bracket: the clear sky's cooling against the site's height and humidity.
- `shown_threshold` funzione: To a tenth, on the side the spread sits: a spread under it never reads as over it.
- `threshold_c` funzione: The spread under which Eq. 25 gives dew; 0 under full overcast. No elevation: sea level.

## backend/astrolog/weather/events.py

- `Group` classe: The family of a night event: Sun, sky, verdict, measure, Moon, shooting or planet.
- `Kind` classe: What a night event is: sunset, dark, clouds, rain, dew, gusts, seeing, Moon or planet moments.
- `NightEvent` classe: `value` is the event's number (Transparency, percent, mm, km/h, arcsec, degrees); `bound` the class edge a cloud event crosses; `until` where a stretch ends; `level` its word.
- `NightSky` classe: A drawn window's sky: Sun bands to the minute, the Moon (None: not asked), the planets, the Moon's lit percentage at its rise. The models of a night share it.
- `_KEY` costante: The phone's short list, "I momenti che contano" (board :497).
- `_ORDER` costante: Same minute: the sky first, then the verdict, then the rest (board :489).
- `_RANK` costante: worse is higher
- `_cloud_bound` funzione: The okta bound that opens `word`, from the clouds' own scale.
- `_clouds` funzione: A change of cloud class between known hours: over the new bound, or under the old one.
- `_condensation` funzione: The first hour at risk of dew, with its spread and the shown threshold; none if no risk.
- `_event` funzione: One night event at a minute, flagged a key moment when its group is one.
- `_extreme` funzione: The night's peak (or best) hour of a measure; none without a number.
- `_moon` funzione: Moonrise, with its light at rise, and moonset, when inside the night.
- `_moon_weighs` funzione: Where the Moon starts and stops weighing inside the dark, if it ever and not always does.
- `_next` funzione: The hour after, as the night has it: clocks jump on change night.
- `_planet` funzione: A planet's rise and set in the night, and its culmination when inside and high enough.
- `_rain` funzione: Where rain starts, with its amount, and where it stops, hour by hour.
- `_span` funzione: Sunset to sunrise; where the Sun does not set, the bands' own reach.
- `_stretches` funzione: Consecutive hours with the same key.
- `_sun` funzione: Sunset and sunrise from the Sun's events; the dark, each dark stretch's edges.
- `_threshold_deg` funzione: The setting's degrees: the horizon counts at refraction, but the page says 0.
- `_verdicts` funzione: One event per stretch of one Transparency word, with its lowest; unknown hours a stretch.
- `night_events` funzione: Dark hours: verdict, clouds, gusts, seeing, Moon; every hour: rain, condensation; planets culminate from `planet_top_deg` (`planner_alt_deg`); sunset to sunrise, by instant.

## backend/astrolog/weather/fetches.py

- `Source` classe: A source's name as written in its rows; the forecast's go by model (`forecast.source_of`).
- `age` funzione: Time since an attempt.
- `failed_recently` funzione: A failed round not long ago: wait before asking the same site again.
- `last` funzione: A source's last attempt for a site: when, how it went, the archive's walk; None if never.
- `record` funzione: Writes a source's attempt for a site, replacing the previous one.
- `record_pass` funzione: The archive's walk past nights it cannot give, after `record`.

## backend/astrolog/weather/forecast.py

- `COLUMNS` costante: `weather_nights` columns, in order
- `Cadence` classe: When the background round is due: at once for a new or changed home site, then every `every_s`, sooner after a failure. A site without timezone is not hurried like a failure.
- `Cadence.__init__` metodo: Sets the interval between rounds; nothing done yet, so the first round is due.
- `Cadence._key` metodo: The site's identity for the cadence: id, coordinates and zone.
- `Cadence.done` metodo: Records a round for the site; the next is due after the interval, sooner after a failure.
- `Cadence.due` metodo: Whether a round is due: the home site is new or changed, or its time has come.
- `KIND` costante: `weather_nights.kind` of a forecast night
- `NightRow` classe: A `weather_nights` row: the fields are the table's columns, in order.
- `Outcome` classe: How a forecast round ended: ok, no site, no time zone, or a bad answer.
- `REFRESH_EVERY_S` costante: global models run every six hours; every three catches each run a few hours after release.
- `RETRY_S` costante: sooner after a failed round, but not every minute: a NAS without network would hammer the service for nothing.
- `_rows` funzione: Each model's nights that carry a value, with each hour's sky band; the judgement is `view`'s, which joins the sky sources first.
- `refresh` funzione: Asks the forecast for the site and writes it; a code says how it went. A silent or nightless answer deletes nothing: the previous forecast stays with its time.
- `source_of` funzione: The source name a forecast model's rows carry: `open-meteo/<model>`.
- `write_rows` funzione: All or nothing for these sources of the site: other sources, other sites and the observed weather stay.

## backend/astrolog/weather/history.py

- `DELAY_DAYS` costante: https://open-meteo.com/en/docs/historical-weather-api
- `KIND` costante: `weather_nights.kind` of an observed night
- `MAX_DAYS` costante: one call, at most a year
- `URL` costante: Open-Meteo's archive of observed weather
- `VARIABLES` costante: The forecast's quantities without the upper wind and the visibility: the archive has neither.
- `_GUSTS_FALLEN` costante: Log: setup gusts not rewritten.
- `_INSERT` costante: The history is final: a night already written is never touched.
- `_MISSING` costante: Nights shot at a site with a zone, with no observed weather and not given up, by site and date.
- `_REFUSED` costante: Counts one more day the archive had nothing for a night, at most once a day.
- `_Round` classe: What a round asks: `alone` after a failed round of many, `skipped_through` the last night failed alone, passed over until the nights after it run out.
- `_count_refusal` funzione: The archive answered and had nothing for the night alone: one more day, once a day.
- `_due_site` funzione: The first site with nights old enough for the reanalysis and no weather, and what to ask.
- `_summary_json` funzione: The score and the clouds' okta word, written once: the Nights read them as they are.
- `_write` funzione: Writes each wanted night the answer covers whole, hours and summary; else BAD_ANSWER.
- `arrives_on` funzione: The day a young night's weather is asked; `None` once it is due, when only the service's answer is missing and a date would be a promise already broken.
- `asked_from` funzione: The first night date (noon to noon, site zone) on which the archive is asked for `night`: a night ends the morning after, and that morning must be five days old.
- `parse` funzione: Hourly observed quantities from the archive's answer; BadAnswerError when incomplete.
- `step` funzione: One call at most: the outcome, or `None` when there was nothing to ask or a failed round is still waiting.

## backend/astrolog/weather/judge.py

- `Curve` classe: How a chart grows with its value: `sqrt` squeezes the high values, the low ones get room.
- `GO` costante: Short name of Verdict.GO, the best verdict.
- `MARGINAL` costante: Short name of Verdict.MARGINAL, the middle verdict.
- `Measure` classe: A weather quantity the night is judged on: clouds, rain, wind, dew, seeing, Moon and more.
- `MeasureNight` classe: Over the night's window: the worst hour's level (the clouds': the verdict) and its hours, each bad word's hours, the night's value, the peak, the known hours and the chart's axis.
- `NEUTRAL` costante: No public threshold: shown as they are, after the judged ones, in the order of the page's cards.
- `NOGO` costante: Short name of Verdict.NOGO, the worst verdict.
- `NightValue` classe: How a measure says the night: the cold and the visibility at their lowest.
- `SCALES` costante: Every judged measure's scale: how to read it, its steps, night value and chart axis.
- `Scale` classe: How a measure reads an hour; `steps` worst first, an hour crossing none is go. Its chart runs from 0 to at least `axis_top` (no further when `axis_fixed`), else over its values.
- `ScaleOut` classe: One quantity's thresholds for the page's scale: its steps and whether lower is worse.
- `Span` classe: The hours with one word: from the first to the end of the last, and how many.
- `Step` classe: From `bound` on the hour has `level` (`None`: no word); `strict` means beyond, not from.
- `_EIGHTHS` costante: okta bounds, source beside them in verdict
- `_RANK` costante: No word sits between: on the aerosol scale it is the hazy middle, worse than clear. order
- `_READ_BY` costante: An hour's fields by the judged measure that reads them; the others have no word to keep.
- `_as_bad` funzione: Whether the hour's verdict on the scale is at least as bad as `worst`.
- `_axis` funzione: From 0 to the floor or the highest value; a line without a floor spans its values.
- `_crosses` funzione: Whether a value is past a step's bound, on the scale's bad side.
- `_field` funzione: Reader of one named quantity of an hour.
- `_moon_steps` funzione: Both bounds belong to the step above, as in `levels.moon_level`.
- `_night` funzione: `after` maps each hour to the next of the whole night: an end is read, not +60 min.
- `_seeing_from_jet` funzione: No seeing number: the jet's no-go hours say poor, as an estimate that does not weigh (the jet does); below 126 km/h unknown, no "good" without a source (ADR 0034).
- `_shown` funzione: To the digits, on the threshold's side of the true value: a jet at 125.6 as "126" would claim it. A scale judged on another quantity just rounds; its threshold is written beside.
- `_spans` funzione: Each unbroken run of a bad word, in time order: two runs are two spans, never one interval wider than its hours.
- `_value` funzione: The night's value of a measure (mean, total or minimum), as shown; None without values.
- `dew_margin` funzione: The spread over its hour's dew threshold (`dew.threshold_c`): under 0, dew.
- `hour_level` funzione: The hour's word, from what the steps judge: the shown value unless the scale says other.
- `hour_levels` funzione: Every judged measure's word for the hour; `None` where the value is missing.
- `level` funzione: A value's verdict on a scale: the first step it crosses, else go; None without a value.
- `measures` funzione: The clouds and the low clouds first, then the judged measures from the worst word, earliest first, then the neutral ones. The Moon is left out when it is never up in the window.
- `scales` funzione: The thresholds the judgement uses, for the page's scale ticks.
- `shown_hours` funzione: From `shown_from` to `shown_until`: the stretch the page draws.
- `shown_values` funzione: An hour's values as the page writes them, like the night's: a judged one to its measure's digits on its word's side of the threshold, any other number to the unit.
- `spread` funzione: Temperature minus dew point of the hour, degC to a tenth; None if either is missing.
- `table` funzione: The scales with the user's Moon rule: the one rule of the calendar and the Nights.

## backend/astrolog/weather/meteoblue.py

- `CALLS_PER_YEAR` costante: seeing calls a free year pays for
- `CREDITS_PER_CALL` costante: Credits one seeing call spends.
- `FREE_YEAR_CREDITS` costante: https://docs.meteoblue.com/en/weather-apis/free-weather-api/overview
- `MIN_GAP_H` costante: twice a day at most, since one answer already brings seven nights; never more than the cap.
- `URL` costante: Meteoblue's hourly seeing package
- `USAGE_URL` costante: the account's credit use; costs no credits
- `check_key` funzione: Asks the account's usage, which costs no credits.
- `drop_seeing` funzione: The seeing of a key that no longer holds must not pass for tonight's; a night gone by keeps the seeing it had, for the statistics.
- `due` funzione: A failed attempt counts too: retrying at once would spend credits.
- `forget` funzione: Key removed or changed: the coming seeing and the last attempt no longer hold.
- `last_attempt` funzione: The last Meteoblue call for a site and how it went; None if never.
- `parse` funzione: The declared `utc_timeoffset` is removed even though UTC is asked: if the parameter were ever ignored, nothing slips.
- `record` funzione: Writes a Meteoblue call for a site and its outcome.
- `url` funzione: Request of a site's hourly seeing for seven days in UTC, with the user's key.

## backend/astrolog/weather/nights.py

- `HourSky` classe: The band at the hour's instant; the share of the hour in the dark, with the Sun below -12 and with the Sun set.
- `_EDGES` costante: Grid points across an hour, as offsets from its instant: both edges included.
- `_STEP_MIN` costante: An hourly value stands for the hour around its instant; its shares are read on this grid.
- `_share` funzione: Share of the hour with a sky at least as dark as `darkest_from`.
- `covered` funzione: From `first` on. `whole` stops at the first incomplete night; otherwise a night enters with whatever hours the series has.
- `empty` funzione: No hour carries a value: such a night is not written.
- `hours` funzione: `sky` adds each hour's band and shares, looked up by instant.
- `hours_json` funzione: A night's hours as the JSON `weather_nights.hourly_json` holds.
- `sky` funzione: Every hour's band and shares in a single ephemeris call. Without `shares` the band stands for the whole hour: twelve times fewer Sun lookups, for whoever reads only the band.

## backend/astrolog/weather/openmeteo.py

- `BadAnswerError` classe: The service answered, but not a forecast.
- `FORECAST_DAYS` costante: the night under way and seven more
- `FORECAST_URL` costante: Open-Meteo's hourly forecast
- `MODELS` costante: The first is Open-Meteo's own pick for the place, and the default. The list lives with the config choices, which refuse a model not asked here.
- `PAST_DAYS` costante: one day back: before noon the night under way began yesterday; eight ahead for it and the six or seven after.
- `VARIABLES` costante: Open-Meteo variable -> our name. Total cloud is the model's, never recomputed from the layers.
- `_hourly` funzione: The hourly block and its instants.
- `_km` funzione: Cut down to the tenth, never rounded up: 999 m stays under the kilometre of fog.
- `forecast_url` funzione: Request of a site's hourly forecast, every model, past and coming days.
- `parse` funzione: One time axis for every model.
- `parse_single` funzione: An answer with a single series and no models (the archive, CAMS air).
- `url` funzione: Every Open-Meteo service: the place, the hourly quantities in UTC, then its own `params`.

## backend/astrolog/weather/position.py

- `percentiles` funzione: `None` when missing or measured elsewhere: a moved site is not held to its old usual.
- `tenths_below` funzione: How many nights in ten of the last year had less wind than `value`.

## backend/astrolog/weather/rounds.py

- `refresh` funzione: Only the forecast's outcome comes back; the sky sources' outcomes are dropped.

## backend/astrolog/weather/score.py

- `AOD_FACTOR` costante: e^(-2 (AOD - 0.1)), 550 nm at the zenith
- `CLEAR_AOD` costante: The aerosol scale's "clear" step: the haze starts where its word stops.
- `GOOD_FROM` costante: Transparency from which the night is good.
- `UNCERTAIN_FROM` costante: Transparency from which the night is uncertain, not bad.
- `_BLOCKING` costante: The rules that zero an hour: their "no" is the judge's, one home for the thresholds.
- `_FACTORY` costante: the factory Moon rule, for nights without the user's
- `_seconds` funzione: Transparency 0-100 times hours of window, as whole seconds of Ore di posa.
- `_split` funzione: The exposure by the Moon's band, only where the hours know the Moon (the forecast does, the history does not). The broadband part is the rest: the two add up, second for second.
- `assess` funzione: Verdict, Transparency, exposure `None` unless every window hour has clouds. Without the Moon (the history) any rule says the same: the factory one by default.
- `hourly_exposure` funzione: Each window hour's Ore di posa in whole seconds, weighed as `assess` weighs it: the sum may miss the night's by a few seconds. Hours outside the window, or without clouds, are absent.
- `narrowband_only` funzione: The Moon up and past the rule's limit (ING 65% of factory): the hour is narrowband only.
- `shown_clarity` funzione: Whole, as pages show it, on its verdict's side: 69.97 is "69", not a "70" saying good.
- `transparency` funzione: 0-100: zero when a rule blocks the hour, else the light the clouds and the aerosol leave.
- `verdict_of` funzione: Verdict of a Transparency 0-100: good, uncertain or bad; None without one.

## backend/astrolog/weather/setups.py

- `MARGINAL_PER_FLOOR` costante: Seeing as F: star FWHM^2 doubles, exposure x2 for stars.
- `NOGO_PER_FLOOR` costante: Seeing as sqrt(3) F: star FWHM doubles.
- `Rig` classe: A rig judged against the night's seeing: names, frames, scale, ideal seeing band and floor.
- `_FRAMES` costante: Frames per rig, copies and set-aside frames left out.
- `_NIGHTS` costante: every written night's summary
- `_RIGS` costante: Every rig's id and its derived numbers JSON from `gear_numbers`.
- `_level` funzione: Verdict of the night's worst seeing against a rig's floor; None if either is missing.
- `judged` funzione: Empty without a number of seeing: nothing to judge with, the page shows no card.
- `rigs` funzione: The rigs with a scale; the floor may lack its aperture and says so.
- `seeing_of` funzione: The seeing among a night's measures; None if absent.
- `step` funzione: Every written night follows the setups as they are now: a card, a part or a name changed reaches the Weather at the next round. True if something was written.

## backend/astrolog/weather/sky.py

- `ALL_SOURCES` costante: Every sky source; seeing comes only from Meteoblue, with the user's key.
- `SOURCES` costante: The keyless sources -> the module that asks and reads each.
- `_meteoblue` funzione: The outcome, recorded with its attempt; `None` without a key or before it is due.
- `_one` funzione: Asks one keyless sky source for the site and writes its nights; the outcome.
- `_parsed` funzione: A source's answer read as hourly series; None, logged, when it is not one.
- `_write` funzione: Replaces a source's forecast nights for the site, tonight on; nothing usable: BAD_ANSWER.
- `refresh` funzione: `{source: outcome}`; Meteoblue is there only when it was asked.

## backend/astrolog/weather/verdict.py

- `CLOUD_GO_MAX_PCT` costante: go to FEW 2/8, marginal to SCT 4/8. https://codes.wmo.int/49-2/CloudAmountReportedAtAerodrome
- `CLOUD_MARGINAL_MAX_PCT` costante: Cloud cover up to which the sky is marginal, percent: 4 oktas.
- `Hour` classe: An hour: local instant, sky band, quantities by our names. `dark`/`nautical`/`down`: share of the hour around `at` with the Sun below -18, -12 and the horizon; else the band stands in.
- `Hour.dark_share` metodo: Share of the hour with the Sun below -18 degrees, else 1 or 0 from its sky band.
- `Hour.down_share` metodo: Share of the hour with the Sun below the horizon, else 1 or 0 from its sky band.
- `Hour.nautical_share` metodo: Share of the hour with the Sun below -12 degrees, else 1 or 0 from its sky band.
- `Hour.row` metodo: As written in `hourly_json`: a source without sky bands has no `sky` key.
- `SkyWord` classe: The night's sky in words, from the mean cover in the dark in okta (WMO 2700, METAR classes; docs/domini/meteo.md): 0 clear, 1-4 scattered (FEW and SCT), 5-7 broken, 8 overcast.
- `Summary` classe: `usable_*` is the clear hours as an interval and a count; `shown_*` runs from the last hour of day before twilight to the first after dawn, the stretch the page draws.
- `Window` classe: The part of the night the verdict judges: dark, past nautical twilight, or Sun down.
- `_STEPS` costante: Each window with the bands it takes, darkest first: the first that has an hour is the night. An hour without a band is not day, as it always was here.
- `_mean` funzione: Mean to a tenth; None when empty.
- `_share` funzione: Share of the hour inside a window: dark, Sun below -12 or Sun down.
- `_values` funzione: A quantity's known values over the hours.
- `cloud_word` funzione: The clouds' own word, on the okta classes: no longer the night's verdict (`score`).
- `is_clear` funzione: An hour the clouds call clear: one rule for the clear hours and the clear stretch.
- `mean_of` funzione: Mean of a quantity's known values over the hours, to a tenth; None if none known.
- `shown` funzione: First and last hour the chart shows: the night's, one daylight hour either side.
- `shown_cloud_pct` funzione: The whole percent beside the sky word, on its class's side: 0.3 is "1%", not a clear "0%".
- `sky_word` funzione: The nearest eighth of the sky, then its class; 0 and 8 only for a bare or full sky (WMO).
- `weighted` funzione: Every hour holding some of `window`'s step, with its share: one step for both, so the weight never shrinks below the window. Only the score weighs edge hours.
- `when` funzione: Start of the first hit hour, end of the last, and the count, so a patchy window does not look full. The end is the next hour of the night, not +60 min: clocks jump on change night.
- `window` funzione: The dark, else the Sun below -12 (ADR 0035), else the hours with the Sun below the horizon, and which; none where the Sun never sets. Afternoon clouds never weigh on the night.

## backend/astrolog/weather/view.py

- `COLUMNS` costante: `weather_view` columns, in order.
- `SKY_FIELDS` costante: What the sky sources may bring: every hour carries them, `None` where no source gave a value.
- `SKY_SOURCES` costante: sources of the sky aloft joined to each hour
- `_IN_MODELS` costante: the models, constants
- `_IN_SKY` costante: the sources, constants
- `_MODEL_ROWS` costante: A site's forecast nights of every model: hours as written, with source and fetch time.
- `_MODEL_SOURCES` costante: Source names of the forecast models' rows, `open-meteo/<model>` for each model in MODELS.
- `_NOT_VALUES` costante: The keys of a written hour that are not its quantities.
- `_NO_SKY` costante: Summary's Moon and twilight fields of a night with no sky computed.
- `_Night` classe: One forecast night as read for the page: model, fetch time, hours and summary.
- `_SKY_ROWS` costante: A site's forecast hours from the sky sources.
- `_WINDOW_SKY` costante: The darkest sky each window of the Meteo holds (ADR 0035): the kind is read in it.
- `_agreement` funzione: How many models say go, marginal, nogo or do not know; a model that wrote nothing that night does not know, it is not one model fewer.
- `_dew_top` funzione: The night window's highest dew threshold, written on the side of its hour's spread.
- `_hours_json` funzione: Each hour with its words, whether the page draws it and whether it is one of the clear hours of the night, the same the usable hours count.
- `_lit` funzione: The night's lit percent at its midnight; None where the ephemeris has none.
- `_moon_by_hour` funzione: The Moon's lit percentage for the hours it counts (above the rule's floor), else `None`: one per night, at its midnight, as Tonight and effemeridi.md (#141); altitude by the hour.
- `_moon_night` funzione: The Moon over the drawn hours, every quarter hour, and its first crossing: up at the start it sets or stays (`up`), down it rises or stays (`down`).
- `_rows` funzione: One `weather_view` row per model night: hours with their words, summary with agreement, usual wind, measures, sky, events and setups.
- `_skies` funzione: Each drawn window sampled once; the Moon of all windows in one ephemeris call.
- `_sky_by_hour` funzione: Every sky source's known values by local instant; an hour a source does not give is absent, never filled in.
- `_sky_fields` funzione: The Moon, the twilight bands and the night's events (step 13.1) as the summary has them; the kind as Tonight and Nights write it, from the night's lit at midnight (#141).
- `_tenths` funzione: Rounded to a tenth; None stays None.
- `rebuild` funzione: All of the site's nights or none; other sites stay.

## frontend/src/Anno.tsx

- `Anello` componente: Ring of the year's filter shares, the leading filter's percentage in its middle.
- `Anno` tipo: The year's totals from /api/v1/year, already counted, that the Dashboard's year section draws.
- `AnnoCheNonRisponde` componente: Tavola v80, stato K e R: l'anno non arriva, l'avviso sta nella sua carta e il resto c'e'.
- `AnnoDellaDashboard` componente: L'anno della Dashboard (tavola v79): "Il 2026, fino a oggi", una barra per mese col 2025 tratteggiato, e "Filtri del 2026" con l'anello; sul telefono in una carta sola. Tutto dall'API.
- `CartaTelefono` componente: La carta "Il 2026" del telefono: titolo, riga sotto se c'e', e Statistiche (tavola 249-250).
- `Desktop` componente: Year cards on desktop: total integration, averages, month bars vs last year, filter ring.
- `FILO` costante: Dashboard `filterRing`: the paper thread between two slices, in percent
- `Mese` tipo: One month's bar: its hours, the same month a year before, both bar heights.
- `Mesi` componente: Bars of integration month by month, with last year's bar behind when it is known.
- `Riga` tipo: One filter row beside the ring: at most six, `others` and `no_filter` last.
- `Statistiche` componente: Round arrow link from the year card to the Statistics page.
- `Telefono` componente: Year card on phone: total integration, nights and averages, month bars, filter shares.
- `VUOTO_TELEFONO` costante: board inline style of the phone's "Nessuna posa"
- `altezza` funzione: L'altezza di una barra fra il 14 e l'86% della colonna; un mese senza ore non ha barra (tavola v80, stato J "zeri").
- `barra` funzione: Una barra del mese (tavola `months`): altezza dall'API.
- `nomeDellaRiga` funzione: Label of a filter-share row: the filter's name, or "others" with how many they are.
- `pallinoDellaRiga` funzione: Il pallino di una riga; "altri N filtri" e' una torta del primo colore di ognuno (tavola v81).
- `scarto` funzione: La differenza col segno della tavola, meno tipografico o piu': "+4 h".
- `useAnno` funzione: Query of this year's totals (/api/v1/year): integration, months, filter shares.

## frontend/src/App.tsx

- `App` componente: Root of the app: first-start wizard until done, then the routed pages, in the chosen language.
- `Wizard` funzione: only the first start opens it: out of every other download

## frontend/src/Archivio.tsx

- `Archivio` componente: L'**Archivio** (tavola v78, `docs/domini/archivio.md`): cosa hai ripreso, a carte o in elenco, con la testa di tutto l'archivio, la ricerca e i nove criteri. Qui non si calcola: righe, conte di ogni voce, ordine, totali e frame senza oggetto arrivano dal backend. Cio' che stai guardando sta nell'indirizzo: un archivio ristretto si manda a qualcuno, e il tasto indietro torna alla scelta di prima.
- `CHIAVE` costante: Le forme che la rotta accetta; un valore storto nell'indirizzo non stringe.
- `ICONA` costante: Le icone delle due viste (tavola, `visT`).
- `ID` costante: A numeric id, the only form the criteria chosen by id accept.
- `OrdineEVista` componente: Ordine in tendina e vista a due icone (tavola v56.11, 29 e 35), desktop e telefono.
- `PER_ID` costante: Archive criteria whose address values are ids: site, optics, camera.
- `Scelte` tipo: The values chosen for each archive criterion, read from the address.
- `VISTE` costante: The archive's two views: cards or list.
- `Vista` tipo: The view shown, kept in the address: cards or list.
- `chiedi` funzione: One page of the archive from /api/v1/archive for the given filters and search.
- `scelteDa` funzione: The archive criteria chosen in the address; ids must be numeric, empty values dropped.
- `scheletro` funzione: Lo scheletro della tavola (`SK`): la testa, poi le carte.

## frontend/src/ArchivioAnteprime.tsx

- `Anteprima` tipo: A place for the user's photo on an archive card: one per production, one for a mosaic.
- `CAMERA` costante: Icons of the board (Archivio.dc.html, `CAM` and `MAT`): camera to add, pencil to change.
- `ERRORI` costante: Text key for each preview upload refusal: unreadable image, or too big.
- `FotoParte` componente: One photo part of an archive card, its preview image as background once loaded.
- `FotoParti` componente: The photo parts of the card: one per production, one for a mosaic (board v56.13).
- `FotoTasti` componente: The round buttons over the photo, outside the card's link: add or change, with the reason of a refusal in a row notice under the card.
- `MATITA` costante: Pencil icon path, on a preview that already has a photo: change it.
- `PATH` costante: API path of an archive preview photo: read it, or upload a new one.
- `domanda` funzione: The query of the address the API gave: the page reads it, never builds it.
- `useFoto` funzione: The photo read with the page's key and shown from memory: an `<img>` sends no header.

## frontend/src/ArchivioDati.ts

- `CRITERI` costante: I criteri nell'ordine della tavola (Archivio.dc.html 133): anche l'indirizzo li scrive cosi'.
- `ChiaveCriterio` tipo: Which criterion: year, type, constellation, filter, form, site, optics, camera, ...
- `Criterio` tipo: A criterion the archive bar narrows by, with its counted options.
- `Elenco` tipo: One page of `GET /archive`: the rows that pass the criteria, `total` counting them all.
- `Fuori` tipo: Light frames no object and no mosaic took, shown as one extra card.
- `Intero` tipo: The whole archive whatever the bar asks: the page's head.
- `ORDINE` costante: Text key of each archive sort order's name.
- `ORDINI` costante: Archive sort orders: by name, by hours of integration, most recent first.
- `Ordine` tipo: The archive's chosen sort order.
- `PUNTO` costante: Il punto in mezzo che separa i pezzi di una riga (tavola).
- `Pezzi` tipo: A card's or list row's texts already worded: name, subtitle, hours, frames, badges, filters.
- `Riga` tipo: An archive row: an object or a confirmed mosaic, with its frames, hours, filters, productions.
- `SINTESI` costante: Text key of the summary beside the search without criteria (shown of total), per sort order.
- `Voce` tipo: One option of a criterion, counted with the other choices on.
- `mostra` funzione: "Mostra N oggetti" del telefono, sotto i criteri.
- `nomeCriterio` funzione: Il nome di un criterio, come titolo del suo gruppo.
- `nomeVoce` funzione: La parola di una voce: famiglia e forma si traducono, i nomi degli strumenti arrivano col dato.
- `parolaOrdine` funzione: Name of an archive sort order, in the user's language.
- `pezzi` funzione: Cio' che carta ed elenco dicono di una riga, gia' in parole (tavola, `carte`, 166-170).
- `pezziFuori` funzione: La carta dei frame senza oggetto: "Non risolti" senza ASTAP, se no "Senza oggetti identificati" (tavola, stato "nessun oggetto identificato").
- `sintesi` funzione: Accanto alla ricerca: quanti con i criteri, o quanti ne vedi su quanti e in che ordine.
- `testa` funzione: La testa: "240 oggetti, di cui 3 mosaici" e "486 ore, 18 430 frame, 212 notti".

## frontend/src/ArchivioProgetto.tsx

- `FONDO` costante: Riepilogo.dc.html 41-42: una riga in fondo al setup, col filetto sopra.
- `FRECCIA` costante: glifo-ok: segno della tavola
- `Fine` tipo: A finished project: closed with Segna come finito, or a Finito of the first reading.
- `FineDellaRiga` tipo: A row's finished label: the latest finished production and how many are finished.
- `PILLOLA` costante: Archivio.dc.html 60 e 68, misure 113-114: desktop 30 e 28 px, telefono 44.
- `PillolaFinito` componente: "Progetto finito 12 feb 2026" sulla carta (sotto i filtri) e nell'elenco (sotto il nome comune): un link suo a Progetti; il Finito della prima scansione non ha dove portare.
- `ProgettoDelSetup` componente: In fondo a un setup della finestra: finito (con "Apri in Progetti") o il gesto "E un progetto in corso", che apre il Planner su oggetto e setup (passo 44.3).
- `SPUNTA` costante: glifo-ok: segno della tavola
- `SetupDellOggetto` tipo: A setup of the object's row, with whether its project is finished; ProgettoDelSetup's input.
- `TAGLIO` costante: Text that does not fit is cut with an ellipsis.
- `progetto` funzione: Address of the finished project in Projects, or null when it has none.
- `quando` funzione: Quando: il giorno del gesto, o il mese della prima scansione (tavola v83).

## frontend/src/ArchivioRighe.tsx

- `CarteArchivio` componente: La vista a carte (tavola, 52-65): anteprima 3:2 col nome finche' non c'e' una foto, il segno delle produzioni o del mosaico, ore, frame e la barra dei filtri.
- `ElencoArchivio` componente: La vista a elenco (tavola, 67-77): il nome apre la finestra e si stende su tutta la riga.
- `Mostrata` tipo: One archive card or list row as drawn: its texts, filter bar, photo places, finished label.
- `mostrate` funzione: Archive cards to show: the frames without object first when any, then one per row.

## frontend/src/Attrezzatura.tsx

- `Attrezzatura` componente: **Attrezzatura** (board v82): what you shot with, and how much. The index on top (*Setup* as cards, *Componenti* as pills), the detail of what you choose below; on the phone the index is the first screen and the detail opens full page, with the way back to it. - **No pagination**: anyone's gear fits in one screen. - **"Aggiungi strumento" stays on top** even with nothing: empty-handed is when it serves most. - **A piece opens from the address** (`?pezzo=`, used by search): its group, its row marked.
- `Dettaglio` componente: The detail of what is chosen: a rig, or a group with its rows and the one form open.
- `MISURE` costante: Attrezzatura.dc.html `L` (210-213): the page measures per format
- `Proposta` tipo: "Seleziona montatura": the rig to open, and the mount its part starts on.
- `SCHELETRO` costante: Attrezzatura.dc.html `SK` (404-405): the loading skeleton
- `sceltaDa` funzione: `?pezzo=strumento-12` / `?pezzo=filtro-3` (search): the group that holds it

## frontend/src/AttrezzaturaIndice.tsx

- `CartaSetup` componente: Card of a setup in the Gear index: title, optics and camera, integration, focal length, bar.
- `DA_INDICARE` costante: glifo-ok: the board's "to say" sign (riga-11)
- `GRUPPI` costante: Attrezzatura.dc.html `GRUPPI` (426) and `ICT` (423): order, title and icon of each group
- `Gruppo` tipo: A group of the gear index: one per piece kind, plus the filters.
- `Indice` componente: The index of the Gear page (board v82): *Setup* as cards, with hours, focal, bar and the ten parts as ticks, and *Componenti* as pills, one per group. On the phone nothing is marked chosen: the detail opens full page.
- `MISURE` costante: Attrezzatura.dc.html `L` (210-213): the index measures per format
- `Pagina` tipo: Answer of `GET /gear` that the index counts its groups and rigs from.
- `Pezzo` tipo: A piece of gear, counted into its kind's group in the index.
- `Scelta` tipo: What the detail shows: a rig by id, or a group by kind (`filter` for the filters).
- `Schema` tipo: Every OpenAPI schema; the gear index picks GearList and InstrumentOnPage from it.
- `anello` funzione: `indC.sh` (388): the chosen card has the accent ring, not a full background (v54)
- `esiste` funzione: Is `scelta` still on the page (a rig merged away, a group emptied)?
- `gruppiDi` funzione: The groups that have something, in board order; an empty group is not drawn.
- `primaScelta` funzione: The first thing the detail shows: the most used rig, else the first group (board `preset`).

## frontend/src/Backup.tsx

- `Conti` tipo: When the backup was written and its sites, folders, pieces, filters, answers: the offer's text.
- `ImpostazioniBackup` componente: La sezione **Backup** (tavola Impostazioni v82, `SezioneServizi`): il file delle risposte, quando e' stato scritto, e i due gesti per un altro computer. L'Esporta non porta le chiavi dei servizi (ADR 0017); il file accanto al database si' (Marco 16/11).
- `Rifiuto` classe: A refusal of the file itself: said under the buttons, not a "Ripristino non riuscito".
- `RipristinoProposto` componente: Il database e' nuovo e accanto c'e' il file delle risposte: si chiede se rimetterle, prima del primo avvio. Rimesse, si rileggono le cartelle: frame, setup e notti li rifa' la scansione.
- `Stato` tipo: The backup file beside the database and whether to offer restoring it.
- `kb` funzione: A size in bytes as whole kilobytes, at least 1, formatted.
- `quando` funzione: Day and time the answers file was written, or "" when it never was.
- `useBackup` funzione: Lo stato del file delle risposte, letto una volta per tutta l'app (ADR 0017).

## frontend/src/Bottone.tsx

- `Bottone` componente: Button of the app in one of its strengths, or a link styled as one when given an address.
- `Comune` tipo: The props every button takes, pressed or link: strength, size, spoken name, content.
- `Portato` tipo: A button that goes to an address (`a`): drawn as a link, never disabled nor a toggle.
- `Premuto` tipo: Un gesto che si preme, oppure uno che porta a un indirizzo: mai tutti e due, e lo dice il tipo. **`disabled` e l'interruttore stanno solo da una parte**: un collegamento spento non esiste -- l'attributo su un `<a>` non fa niente, e il gesto resterebbe premibile mentre sembra spento -- e un collegamento non apre un pannello, ci porta.
- `VERSI` costante: Un bottone: cosa si puo' fare, e con quanta forza lo si propone. Stessa ragione di `Campo`: `as-bottone*` era scritta a mano in **dodici file**. Qui la classe sta in un posto solo, e chi la usa sceglie il **verso** -- non il nome della classe. - **primario**: l'azione che la riga propone (unisci, applica). Uno per riga, o non e' primario. - **tenue**: l'alternativa, o cio' che apre un pannello. - **nudo**: cio' che si fa raramente e non deve tirare l'occhio ("non e' in elenco"). - **errore**: l'azione che **non e' andata**, e che si puo' riprovare. Porta il `!` e il bordo d'allarme, ma la parola dice da se' cos'e' successo ("Non salvato -- riprova"): il colore da solo non dice niente (WCAG 2.2, 1.4.1), e qui non deve, perche' un bottone rosso somiglia a un bottone che cancella. - **distruttivo**: il gesto che toglie qualcosa. Non si preme per sbaglio, perche' sta in un dialogo che ha gia' detto cosa succede -- e la parola e' il gesto, non "Conferma". Il tipo e' sempre `button`: dentro una pagina che non ha `<form>`, un bottone senza tipo e' un `submit` che ricarica la pagina. **Con `a` diventa un collegamento** e non un bottone: un gesto che porta altrove e' un indirizzo -- si apre in una scheda nuova, si copia, il tasto indietro funziona -- e il foglio lo prevede (`.as-bottone` dichiara `text-decoration: none` apposta). `a` e `onClick` si escludono a vicenda, e lo dice il tipo: scriverli insieme non compila.

## frontend/src/Campo.tsx

- `Campo` componente: Un campo: la sua parola e cio' in cui si scrive. Nasce dal difetto che questa fetta stava riparando, ricreato mentre la si riparava: le classi `as-campo*` erano finite scritte a mano in **sette file, quarantasette righe**, esattamente come `as-riga__conteggio` prima che diventasse `Dettaglio`. Il giorno che il design rinomina una di quelle classi sono settanta correzioni, e nessuna macchina che segnali le dimenticate. - **L'etichetta e il controllo stanno insieme**, in una griglia: separati finiscono affiancati dentro `.as-riga__risposte`, che e' un flex allineato a destra, e lo stesso campo si dispone in due modi nella stessa pagina. - **L'etichetta nomina la riga, non solo il campo**: due cartelle aperte sono due campi "Nome", e due campi che si chiamano uguale non si distinguono -- ne' per chi ascolta, ne' per chi ci scrive dentro. Per questo `etichetta` e' un testo che chi la usa compone col nome del gruppo. - **L'errore si annuncia da se'** (`role="alert"`): legarlo al controllo basta a chi ha il fuoco li' dentro, ma un motivo che compare dopo un clic -- il fuoco e' sul bottone -- non lo sentirebbe nessuno. - **L'errore sta sotto il campo che lo riguarda, non in un avviso staccato.** Un motivo scritto altrove lo legge chi guarda la pagina intera; chi arriva col tabulatore sente l'etichetta e basta. Per questo il testo si **lega** al controllo (`aria-describedby`) e il controllo dichiara di essere quello rotto (`aria-invalid`): due cose che il CSS non puo' fare.

## frontend/src/CampoDelSetup.tsx

- `Campo` componente: Field of view of a setup: sides and sky-measured scale, its frame beside the others and the Moon.
- `CampoDelSetup` componente: La colonna destra del dettaglio di un setup (tavola v82, 77-97): il **Campo** misurato sul cielo col confronto fra i setup e la Luna, i **Dati del setup** dalle schede, l'anello dei **Filtri**. Riquadri, Luna e fette arrivano in percento dall'API: qui si disegnano.
- `Dati` componente: Numbers card of a setup: each measured value with its verdict pill, note or what is missing.
- `FILO` costante: Attrezzatura.dc.html `anello` (443): the paper thread between two slices, in percent
- `Filtri` componente: Filters card of a setup: the filters with their band colour and a ring of their share.
- `LUNA` costante: `lunaBg` (328): the full Moon on the comparison, per mode

## frontend/src/CampoDiRicerca.tsx

- `CampoDiRicerca` componente: Il campo di ricerca del foglio (v32, `53-campo-cerca`): un pozzo con la lente, e in coda cio' che lo accompagna (il tasto, o il segno dell'attesa). E' un mattone perche' lo usano la ricerca nella barra in alto e la barra dell'Archivio: la sua classe si scrive qui e basta (`tools/controlli_veste.py`, `MATTONI`). Non e' `Campo`, che e' il campo dei moduli: quello ha un'etichetta a vista e un errore sotto. - **Il nome lo porta l'input** (`aria-label`): la tavola non ha un'etichetta a vista, e la lente da sola non dice niente a chi ascolta. - `nellaBarra` e' il posto del campo nella barra dell'Archivio, che lo fa crescere.
- `Cerco` componente: Il segno dell'attesa con la parola: cio' che hai scritto e' partito e la risposta non c'e'.

## frontend/src/CartaPrimaLettura.tsx

- `CartaPrimaLettura` componente: La domanda della prima scansione fuori da Da confermare (DECISIONI 130, 286; ADR 0052): *Tutti finiti*, *Scelgo io* verso la sezione, *Decido dopo* toglie la carta. La mostra chi la chiama finche' `offers.asked > 0` e non c'e' *Decido dopo*.
- `SCELGO` costante: Dashboard.dc.html 23, 173: "Scelgo io" apre Da confermare sulla sezione
- `TONDO` costante: the board's "?" circle (`sSeg['?']`, 615)

## frontend/src/CieloCriteri.tsx

- `CATALOGHI` costante: Catalogues the Planner list can be narrowed to.
- `CieloCriteri` componente: **Criteri** of Migliori di stanotte (tavola v84 CieloCriteri): what the user chooses goes to `GET /planner/list` as it is; the count and the list come back from there.
- `DURATA_MAX` costante: Longest session the Planner criteria allow, in minutes.
- `DURATA_MIN` costante: half an hour to eight, by half hours
- `DURATA_PASSO` costante: Step of the session length buttons, in minutes.
- `ETICHETTE_ALTRI` costante: Label key and placeholder of each numeric Planner criterion (magnitude, size, Dec, RA).
- `ORDINI` costante: Sort orders of the Planner list, each with its label key.
- `Order` tipo: The Planner list's sort: hours first, then altitude, catalogue, size, magnitude, ...
- `TIPI` costante: cupola.js 58-59: the six kinds of the sky and their colours on the map
- `TypeGroup` tipo: One of the six object kinds the Criteri narrow the Planner list by.
- `scambia` funzione: The list with the value removed if present, added at the end if not.

## frontend/src/CieloFasce.tsx

- `Confine` tipo: An edge between two bands: its x on the chart, its time, strong at the dark's ends.
- `FasceDelCielo` componente: Inside the chart's svg (1000 x 200): the bands, their edges and the grid.
- `Fascia` tipo: A stretch of night with one sky (day, twilights, dark), from `/tonight` or the forecast.
- `LIVELLO` costante: The band's step of darkness, as the sheet's `--banda-N`.
- `OreDeiConfini` componente: The edges' times over the chart, on two rows so neighbours do not overlap.
- `ScalaDelCielo` componente: The left scale: top, middle and floor.
- `confiniDi` funzione: Every edge between two bands, strong where the dark begins or ends.

## frontend/src/CieloLista.tsx

- `CieloLista` componente: **CieloLista** (tavola v84): one of the three lists, rows as the backend sends them in its order. The number in the circle is the row's place, the marks on the map arrive with step 45.
- `QualeLista` tipo: Which Planner list: the best tonight, the projects, or the objects already shot.
- `RIGHE_DELLA_LISTA` costante: twelve rows, then "Mostra tutti"
- `TITOLI` costante: Title key of each Planner list: best tonight, projects, shots.
- `produzioni` funzione: "1 production" or "N productions", in the user's language.
- `riga` funzione: What a row says on its right and under its name, by list (tavola v84 Planner 863-868).

## frontend/src/CieloNotte.tsx

- `BANDE` costante: Filter bands judged against the Moon: broadband, OIII, narrowband.
- `CieloNotte` componente: **CieloNotte** (tavola v84): the chosen object's night with the site's horizon and its year, month by month on the 15th. Curve, window, highest and meridian come from the backend.
- `H` costante: Height of the night altitude chart, in its own units.
- `OreSottoLaCurva` componente: The hours under a night curve; the sky's glass passes its smaller type and colour.
- `TACCHE` costante: CieloNotte v84 1025: the altitude scale's marks
- `W` costante: CieloNotte v84 1016 and Planner v84 1038: the night curve's box, 600 x 200
- `Y` funzione: Vertical position on the night chart of an altitude in degrees, clamped to -5..90.
- `buioSulGrafico` funzione: The dark band on the night curve's box: where it starts and how wide, 0 without a dark.
- `dueRighe` funzione: A month's label in two lines, its last word below: "2 h" over "45", "19" over "min".
- `lunaPerFiltro` funzione: "Luna, per il filtro": lit part and distance, then each band with or without the Moon.
- `meridianoDi` funzione: "Passa al meridiano": hour, altitude and direction, or not tonight.

## frontend/src/ComingSoon.tsx

- `ComingSoon` componente: La pagina di una voce che c'e' nel telaio e non ancora nell'app (Marco, 7/10/2026): la voce resta al suo posto, e chi la apre legge che la pagina arriva, invece di un vuoto muto.

## frontend/src/Confermare.tsx

- `Accumulo` tipo: Le risposte in mano, una voce per sezione, coi nomi dell'API: cosi' l'Applica le manda come sono, e una sezione nuova e' una riga qui e non uno stato in piu' da tenere in pari.
- `Confermare` componente: Da confermare: le domande che l'app ha su cio' che ha letto, e le risposte (tavola v82). Tre regole che valgono per tutta la pagina (Marco, 14/9/2026): - **le risposte si accumulano** e partono con un solo *Applica*: una sola attesa e un solo ricalcolo, invece di uno per risposta; - le **sezioni vuote si nascondono**, col conto in cima: una pagina di undici titoli vuoti sembra rotta, e il giorno che hai finito vuoi vederlo; - dopo *Applica* **si ricarica dicendo cosa e' cambiato**, coi numeri della ricevuta: l'elenco di prima direbbe cose non piu' vere, perche' la risposta rifa' il lavoro sui frame toccati. *Applica* scrive solo le risposte: una domanda guardata e lasciata li' resta aperta (ADR 0014).
- `LaPagina` componente: Body of the To confirm page: count, sections with open questions, answers in hand, Apply.
- `PER_NOME` costante: `?sezione=` coi nomi dei collegamenti delle altre pagine (tavola v82, `componentDidMount`)
- `RIFIUTI` costante: I rifiuti che l'*Applica* puo' ricevere, detti per nome. Non e' una cortesia: `POST /review/apply` e' **una transazione sola**, quindi uno qualunque di questi annulla anche le risposte buone. Un "non ha funzionato" generico lascerebbe l'utente senza sapere ne' cosa e' stato scritto ne' cosa riparare -- e le riparazioni sono diverse: si cambia bersaglio, si ricarica la pagina, si aspetta.
- `Schema` tipo: Every OpenAPI schema; Accumulo picks the answer shape of each Da confermare section from it.
- `TUTTE` costante: Every section of the To confirm page, in display order.
- `VUOTO` costante: No answers in hand yet: every section empty, as at start and after Apply.
- `sezioneChiesta` funzione: La sezione chiesta dall'indirizzo: l'ancora nell'hash, o `?sezione=`.

## frontend/src/ConfermareGuscio.tsx

- `CartaDelConto` componente: Il conto vivo, una tacca per domanda, e la regola finche' qualcosa aspetta.
- `CasoAccanto` componente: Domanda prima e Domanda dopo, sempre tutti e due: ai bordi spenti.
- `Esito` componente: L'esito dell'Applica: fatto (si chiude) o rifiutato col motivo.
- `FRECCIA` costante: Da confermare.dc.html:39 il tondo della freccia, scritto in linea dalla tavola
- `FormatoConf` costante: Il formato della pagina, per le domande e le sezioni: una casa, non un ascoltatore per riga.
- `Guscio` componente: Il guscio: a sinistra il conto e l'indice (se ci sono), a destra il resto.
- `Indice` componente: L'indice delle sezioni: quante aspettano, e la corrente. Spento mentre Applica lavora.
- `MISURE` costante: Da confermare.dc.html `L` (176-177) e `piede` (283): le misure della tavola v82
- `Misure` tipo: Le misure che la tavola passa con `style=`, per formato.
- `PAROLE` costante: Da confermare.dc.html `PL` (178-180): la parola di ogni stato
- `PILLOLE` costante: Da confermare.dc.html `PL` (178-180): segno e colori di ogni stato, mai il colore da solo
- `Piede` componente: Il piede: quante modifiche partono, l'avviso dell'unione, Applica.
- `Pillola` componente: Pill coloured by answer state, its sign before the given words.
- `PillolaDi` componente: La pillola con la parola del suo stato.
- `SCHELETRO` costante: Da confermare.dc.html `SK` (299-300): lo scheletro con le carte della pagina
- `SezioneChiusa` componente: Una sezione con tutte le risposte, chiusa in una riga: porta l'ancora, l'indice arriva qui.
- `StatoParte` tipo: Lo stato di una parte di una domanda: come una risposta, o ancora da indicare.
- `StatoRisposta` tipo: Come sta una risposta: senza, in mano da applicare, salvata, salvata e cambiata in mano.
- `TACCHE` costante: Look of a question's tick in the count card, by answer state.
- `TIPI` costante: Text key of "N unanswered / in hand / saved / changed" on a section of the phone's type list.
- `TipiDiDomanda` componente: Il telefono, prima di un caso: i tipi di domanda coi loro stati.
- `VoceIndice` tipo: One entry of the desktop section index: which section, how many wait, whether it is open.
- `VoceTipo` tipo: One question type on the phone's list: its section and how many cards are in each state.
- `spenta` funzione: Cio' che non si tocca mentre Applica lavora (tavola `fz`).
- `statoDi` funzione: State of an answer from whether one is saved and whether one is in hand.

## frontend/src/Dashboard.tsx

- `AnnoVuoto` componente: The year before the first scan: twelve empty months (board `monthsEmpty`).
- `DaRiprendere` componente: What is left half answered: the cases to confirm and the frames outside every night.
- `Dashboard` componente: Dashboard page: tonight, Moon, weather, running work, first steps, next nights, the year.
- `Passo` tipo: A step of Per cominciare (site, folder, project): title, text, link, scan progress bar.
- `PassoDelVia` componente: A step of Per cominciare: the first one full, the second in outline (board v55.4).
- `PerCominciare` componente: "To get started" card of the Dashboard: the numbered first steps still to do.
- `Riga` tipo: A Da riprendere row: cases to confirm or frames outside every night, with where to go.
- `SCHELETRO_DESK` costante: the skeleton's cards at the real ones' sizes (board v79, `SK`)
- `SCHELETRO_TEL` costante: Loading skeleton of the Dashboard on phone: its cards stacked in one column.
- `useArchivio` funzione: The archive in one line: the latest night and the totals. While the spine reads, it rereads.
- `useCartelle` funzione: The archive folders chosen: the same query as the Settings.

## frontend/src/DashboardDati.ts

- `Breve` tipo: A forecast night in brief, as `/tonight` carries it: sky, models' agreement, upper-air wind.
- `NotteMeteo` tipo: One forecast night of `/weather`, with its measures and hours: the Dashboard's weather card.
- `bandeDellaPosa` funzione: "3 h 06 in banda larga, 1 h 30 consigliata banda stretta", "consigliata banda stretta" or nothing (board `posaBande`).
- `cieloDellaNotte` funzione: "Sereno, 4%", "Coperto, 96%, pioggia dalle 17".
- `esitoDellaNotte` funzione: The outcome pill of a forecast night, or "senza meteo".
- `latiDellaRipresa` funzione: The two Moon tiles: hours of each band in the dark and their stretches.
- `nomeDellaBanda` funzione: A dark stretch's band words: "banda larga" or "consigliata banda stretta".
- `oreDellaNotte` funzione: "8 h 24 di posa, 21-06", "nessuna ora di posa", "9 h di buio, tendenza".
- `orePosa` funzione: "4 h 36" or "Nessuna ora" (board `posaOre`: under 0,05 h nothing is written).
- `pillolaDellaNotte` funzione: The head's pill: sign, then "notte buona".
- `prossimaBuona` funzione: "la prossima notte buona \u00e8 venerd\u00ec 2, con 8 h 24 di posa": without hours on a trend night.
- `ripresaDellaNotte` funzione: The next nights' shooting sign: the kind the forecast wrote, beside its exposure split.
- `ripresaDiStanotte` funzione: The night's Moon in one line under the big number (board `lunaNotte`): kind and words.
- `sottoDellaNotte` funzione: The head's line under the number: next good night (nogo), bands, dark, Transparency, models, wind.

## frontend/src/DashboardLuna.tsx

- `Calendario` tipo: Answer of `GET /moon/calendar`: this month and the next, with the Moon rule's bounds.
- `DashboardLuna` componente: Moon card of the Dashboard: tonight's phase and pills, details, month calendar with shot nights.
- `GiornoDetto` tipo: A calendar day: phase, lit fraction, dark with and without Moon, verdict, nights shot.
- `cosaRipreso` funzione: "Casa: M 31, M 33, 180 frame", for each night shot that day.
- `soglieDellaLuna` funzione: The Moon scale's two bounds from the forecast's scales (Meteo, ING 25/65).
- `useCalendario` funzione: This month and the next as the background round wrote them; empty until it has run.

## frontend/src/DashboardMeteo.tsx

- `Carta6` tipo: One of the Dashboard's six weather cards, worded: value, unit, hour bars, note, verdict.
- `Codice` tipo: Which weather measure: picks the card and its scale.
- `Curva` componente: A next night's line: its Transparency, dark without the Moon and the Moon's rise or set, then, where the forecast has hours, the small chart with the sky and the Moon by hour, the dark's edges and midnight.
- `Mancanza` tipo: What the weather card says when there is no forecast to show, and why.
- `MeteoDellaNotte` componente: Tonight's weather card of the Dashboard: the six measure cards, or why the forecast is missing.
- `Misura` tipo: One weather measure of a forecast night (cloud, seeing, wind, ...) as the backend judged it.
- `ProssimeNotti` componente: Next three nights card of the Dashboard: forecast curves, or only their dark hours without one.
- `SEI` costante: The six cards of the night, always in their place (board v79, `defs`).
- `cartaDi` funzione: A card's numbers from the measure the backend wrote; the bars are the shown hours.
- `giudizioDi` funzione: The pill, as the Weather words it; the Dashboard's missing word starts upper case.
- `mancanzaDelMeteo` funzione: Why there is no forecast to show (no time zone, first fetch, service down), or null if there is.
- `sottotitolo` funzione: "Previsione del 30 settembre, 18:05 (2 ore fa)" and the other heads of the card.

## frontend/src/DashboardNotte.tsx

- `COLORE_PIANETA` costante: Line colour of each planet on the tonight chart.
- `DashboardNotte` componente: Tonight card of the Dashboard: verdict head, Night or Solar System chart, shooting windows.
- `LUNA` costante: Line colour of the Moon on the tonight chart.
- `NEUTRA` costante: Pill colours of the night head when there is no verdict.
- `PIANETI` costante: Planets drawn on the tonight chart's Sun view.
- `Serie` tipo: One line on the tonight chart: name, points, colour, dashed or not, hover text per point.
- `TRATTEGGIO` costante: Hatch of a narrowband shooting window under the tonight chart.
- `Testa` tipo: The chart's head for the shown tab: label, big value, coloured pill, subline.
- `Vista` tipo: The tonight chart's tab: Night (transparency and Moon) or Solar System (planets and Moon).
- `W` costante: Width of the tonight chart in its own units: the night from start to end.
- `notaDelBuio` funzione: The legend's dark: "20:48-05:48, senza Luna 20:48-23:40".
- `quandoDelPianeta` funzione: "Giove sorge alle 22:10" in the head, "sorge 22:10" in the legend.
- `quandoDellEvento` funzione: "sorge 09:49" or "sorge domani 09:49": after the night's date it is tomorrow.
- `quandoDellaLuna` funzione: "sorge 23:40, tramonta domani 15:17" in time order, or the Moon that does not rise or set.
- `sottoOrizzonte` funzione: An altitude as rounded degrees, or "below the horizon" when negative.
- `testaDelSole` funzione: The head of the Solar System view: the highest planet tonight and the others' rise or set.
- `testaDellaNotte` funzione: The head of the Night view: exposure hours, or what is known without the forecast.

## frontend/src/DashboardProgetti.tsx

- `Anello` componente: Progress ring of a running project, filled by its done hours, its figure in the middle.
- `Barra` componente: Bar of a project's hours by filter in band colours, the missing hours left empty.
- `DashboardProgetti` componente: **Progetti in corso** (Dashboard.dc.html:85-98, phone :218-226): each running project with its ring, its filters, and tonight's exposure, transit and Moon distance as the backend wrote them. Without a forecast only "Per ore" is offered; the rows open the project in Progetti.
- `RigaDesktop` componente: Desktop row of a running project: ring, name, filter bar and hours, tonight's exposure, transit and Moon distance; opens the project in Projects.
- `RigaTelefono` componente: Phone row of a running project: ring, name, tonight's exposure, bar, one line of the rest.
- `sottoTitolo` funzione: "banda stretta, 14 h 20 di 20 h, finestra fino a marzo": the pieces it knows.
- `stanotteDi` funzione: Tonight's three cells as words ("4 h 06", "22:10", "74 deg"), or what is missing.

## frontend/src/DettaglioSetup.tsx

- `Aperto` tipo: What is open in the rig's detail: its name, or one of its parts.
- `Carta` componente: Head card of a setup's detail: name, rename, integration, focal length, ratio, mount, its pieces.
- `DettaglioSetup` componente: Il **dettaglio di un setup** (tavola v82, 51-100): a sinistra la carta col nome, le ore e i due strumenti, poi le Parti; a destra il Campo col confronto, i Dati del setup e i Filtri. Sul telefono una colonna sola. Un solo modulo aperto alla volta: il nome o una parte.
- `Rinomina` componente: Form that renames a setup; an empty name is refused.

## frontend/src/Domanda.tsx

- `Campi` componente: I campi di una parte (tavola 60): etichetta sopra, aiuto sotto.
- `CampoConf` tipo: Un campo da scrivere di una parte.
- `Domanda` componente: Una domanda di *Da confermare* (tavola v82, 51-65): **chiusa** e' una riga (di cosa si parla, la risposta in breve, lo stato, il gesto che la apre); **aperta** e' la scheda con le prove e le parti. - **I controlli esistono solo da aperta**: cio' che la sezione tiene in mano vive nella sezione. - **Il gesto dice di quale riga**: a vista tutti i bottoni si chiamano "Rispondi" o "Cambia".
- `DomandaAperta` costante: Context of the To confirm page: which question is open, one at a time, and how to open one.
- `Nota` componente: Una nota sotto le scelte (tavola 63).
- `Parte` componente: Una parte di una domanda (tavola 56-64): il capo, lo stato se la parte ne ha uno, il resto.
- `Prova` tipo: Una riga delle prove: la parola, e il dato in una o piu' righe. `tenue` e' cio' che manca.
- `Risposte` componente: Le scelte di una parte, a risposta: il gruppo porta il nome della domanda.
- `STATI` costante: Text key of each answer state, as said on a question's row.
- `Sotto` componente: Le scelte che una risposta apre sotto di se' (tavola 62), col loro titolo se ne hanno uno.
- `UnCaso` costante: Sul telefono si vede **un caso alla volta**: quale caso della sezione. `null` sulla pagina larga.
- `fuocoSu` funzione: After the gesture that opens a question: its row unmounts with the button that had the focus, so the focus goes to the open question's title instead of falling back to the page's body.
- `provaDellaDurata` funzione: La durata nelle prove: le ore, anche 0 h, e quanti frame non la dicono (glossario, #141).
- `rigaDeiFrame` funzione: La riga dei frame sotto il nome (tavola `frameL`, 246): pannelli, frame, ore, senza durata.
- `righeDelleNotti` funzione: Le notti nelle prove: una si scrive intera, di piu' una riga per mese (`ago 2025: 12, 13`).
- `sensore` funzione: Il sensore come si legge nelle prove: lati in px, poi il pixel; `null` se i file non lo dicono.
- `titoloDi` funzione: Quale domanda e' aperta: **una sola in tutta la pagina**. Lo tiene la pagina e lo leggono le domande e le sezioni, senza passarlo di mano in mano per cinque file.
- `voce` funzione: Una voce di una scelta a risposta: la parola, cosa comporta, se e' scelta, se si puo' scegliere.

## frontend/src/Elenco.tsx

- `Altre` componente: Il bottone che allunga l'elenco. Compare solo se c'e' dell'altro, e si spegne mentre chiede: due clic di fila chiederebbero due volte la stessa pagina.
- `Pagina` tipo: La forma che una pagina qualunque ha: cio' che serve per sapere se ce n'e' un'altra.
- `paginaDopo` funzione: L'inizio della pagina dopo, o `undefined` quando si e' arrivati in fondo.

## frontend/src/EliminaDelModulo.tsx

- `EliminaDelModulo` componente: **Elimina** in fondo al modulo di uno strumento (tavola v82, `elimina`; contratto: solo uno strumento senza frame). Spento col perche' quando l'API dice che resta; la conferma nella stessa carta, con i setup da cui esce. Un rifiuto arrivato al gesto (uno strumento non ancora contato) si scrive uguale.
- `NelSetup` tipo: A rig holding the piece, named in the delete confirmation it leaves.
- `Rifiuto` tipo: Why a piece cannot be deleted: in a rig, or with frames; the rigs it sits in.
- `inFila` funzione: "a, b e c" (tavola `nomi`).
- `percheNo` funzione: Il perche' di Elimina spento, dal rifiuto che l'API ha gia' letto (`delete_refused`).

## frontend/src/FiltriUsati.tsx

- `BarraDeiFiltri` componente: La barra dei filtri di una notte (v29): ogni pezzo pesa le sue ore, e la legenda sotto ne dice nome, frame e ore. In una notte senza tempo pesano i frame (`perFrame`): e' la sola misura che c'e', e il foglio lo prevede.
- `Filtro` tipo: A filter used in a night or archive row: its time and untimed frames, one bar segment.
- `SENZA_FILTRO` costante: La chiave dell'API per i frame che non nominano un filtro (Notti e misure della notte).
- `VARIANTE` costante: Dalla banda canonica alla variante che il foglio disegna (v30, `65-filtri`): **una per banda**, e le bande con piu' righe sono le strisce delle loro righe. Accorparne due darebbe a un filtro il colore di un altro, e due pezzi affiancati della barra si confonderebbero. Scritte per esteso perche' una classe composta a pezzi nessuna guardia la vede; che qui ci sia ogni banda del vocabolario **e che ogni classe esista nel foglio** lo prova `frontend/tests/filtri-usati.test.ts`.
- `nomeDelFiltro` funzione: Il nome di un filtro a schermo: la chiave dei frame senza filtro diventa parole.
- `quanto` funzione: Cosa dice un filtro nella legenda: frame, e ore se i frame le dicono.
- `varianteDi` funzione: La classe del colore di una banda; una banda che non conosciamo e' tratteggiata.

## frontend/src/FinestraDellOggetto.tsx

- `Aperto` tipo: The object whose window is open: its archive key and name.
- `FinestraDellOggetto` componente: The object window the shell holds, for who opens it outside the Archive: the search and the Nights' objects. The Archive keeps its own, with the arrows of its order.
- `TuttoDellOggetto` funzione: downloaded the first time a window opens: the frame does not carry it

## frontend/src/FramePerFrame.tsx

- `Comandi` componente: Chart view controls: bars or lines, by time or by value, measured or at zenith, Moon on/off.
- `Finestra` componente: Scroller of a chart with too many frames: overview strip, previous/next, jump to an object.
- `FramePerFrame` componente: Frame by frame section: view controls, filter choice, one measures chart per chosen filter.
- `ICONE` costante: Icon paths of the two chart views: bars and lines.
- `Legenda` componente: Sotto i grafici: come si leggono, e i segni che ci sono (tavola 312-313).
- `Oggetti` componente: I nomi degli oggetti sotto l'asse, dove ne comincia uno; uno che non ci sta salta.
- `Riquadro` componente: Tooltip of the frame under the pointer: its number, object, time and measured values.
- `SQM_TACE` costante: MisureFrame.dc.html 311: perche' manca la luminosita' del cielo
- `Svg` componente: SVG drawing of a measures chart: axis, object separators, bars or lines, Moon, highlight.
- `UnGrafico` componente: Measures chart of one filter: legend and medians, bars or lines per frame, hover box, window.
- `Vista` tipo: The chart's view switches: lines or bars, by value or by time, at zenith, Moon altitude.
- `framesDi` funzione: I frame di un filtro nella scelta: in ordine di ripresa, o misurati dal valore piu' basso.
- `nota` funzione: La nota accanto al filtro: la luminosita' del cielo, fondo e rumore non confrontabili.

## frontend/src/FramePerFrameDati.ts

- `DELLE_TESSERE` costante: Measure keys of the tiles, pixel and zenith variants included: on the axis without unit.
- `DUE` costante: Measures written with two decimals on the chart axis.
- `Disegno` tipo: The drawn chart: frames in view, window, bars of both measures, lines, marks, separators.
- `Geometria` tipo: The chart's size in its own units: width, plot edges, height, top and axis, px per bar.
- `INTERI` costante: Measures written as whole numbers on the chart axis.
- `MISURATO` costante: Frame states that carry values: measured, or estimated.
- `Rettangolo` tipo: One bar as SVG rect attributes, already written as strings with one decimal.
- `Richiesta` tipo: What `disegno` draws from: frames, one or two measures with scales, geometry, window start.
- `ZENIT` costante: FWHM e HFD allo zenit, quando la notte le ha (tavola, "Misurata").
- `chiaveGrafico` funzione: La colonna della misura nel grafico: con "allo zenit" FWHM e HFD passano alla loro.
- `disegno` funzione: Barre, linee e segni dei frame in vista: oltre `passo` px per barra, una finestra.
- `frameMostrato` funzione: I frame della scelta e quello aperto in *Il frame*: lo scelto, o il primo misurato.
- `geometria` funzione: Le misure del disegno, desktop e telefono (tavola 267, 272).
- `haZenit` funzione: La misura ha il suo valore allo zenit in questo insieme.
- `n1` funzione: A number as SVG text with one decimal.
- `rettangolo` funzione: A chart bar centred on x, from y down to the axis, rounded ends; never shorter than its width.
- `scala` funzione: La scala di una misura sui filtri dei grafici: gli estremi dell'API, col 15% d'aria.
- `segno` funzione: Il segno sotto l'asse di un frame senza misure: x poche stelle, cerchietto in corso.
- `striscia` funzione: La striscia di tutti i frame sotto la finestra: una riga per frame misurato, 0-100 per 0-24.
- `sullAsse` funzione: Un numero sull'asse: le tessere senza unita' (tavola `fAx`), le altre misure con la loro.

## frontend/src/GestiDelPezzo.tsx

- `AggiungiUnPezzo` componente: Il gesto *Aggiungi strumento* (tavola v82 `modulo`, k `nuovo`): prima il tipo a tasselli, poi "Tipo: ... Cambia" col modulo del tipo -- uno strumento, un filtro (`NuovoFiltro`) o un setup (`NuovoSetup`). - **Il tipo si sceglie dentro il gesto**, non fuori: un tipo senza strumenti non compare nell'elenco, quindi un *aggiungi* per gruppo non farebbe mai nascere la prima guida. - **Quali campi chiedere non si decide qui**: li manda l'API per tipo (`cards`), ed e' la stessa tabella su cui *Da confermare* costruisce le sue domande.
- `DaScrivere` tipo: oltre agli strumenti, cio' che si scrive a mano dallo stesso gesto: un filtro e un setup
- `TIPI` costante: Attrezzatura.dc.html `TIPI` (425): the tiles' order; the icons are the groups' (`ICT`)
- `icona` funzione: Icon of a kind of gear to add: its group's icon, the setup icon for a setup.

## frontend/src/GruppoDellAttrezzatura.tsx

- `BANDE_VERE` costante: only a real band is shown as one: UNKNOWN, OSC, DUO_HAOIII are codes, not words
- `GruppoDellAttrezzatura` componente: Il **gruppo di un tipo** nell'Attrezzatura (tavola v82 `grp`): ogni strumento con la scheda intera, le ore con la barra o perche' mancano, "inserito manualmente", e il suo modulo che si apre nella riga; un modulo aperto alla volta.
- `Riga` componente: One row of the group (board `grp.voci`): the sign, Modifica, name, card, use, and its form.
- `SENZA_SETUP` costante: "Nessun setup lo porta", per genere: l'aggettivo segue lo strumento.
- `Segno` componente: A status round followed by its words, as in a gear row's use ("counting", "no hours").
- `Uso` componente: How much it served (board `usoT`): hours with the bar, or why there are none.
- `VoceConPallino` tipo: A filter card entry, with the band's colour dot when the entry is a band.
- `sottotitolo` funzione: Brand and model under a piece's name, the model left out when it is the name itself.
- `vociDelFiltro` funzione: The filter's card in one row: the bands with their colour, then its sheet (board `voce`).

## frontend/src/Icons.tsx

- `Icon` componente: One shell icon by name, drawn from the page's sprite.
- `IconName` tipo: The name of one shell icon (navigation, pages) in the sprite.
- `IconSprite` componente: Lo sprite, una volta per pagina.
- `MISURE` costante: I segni delle misure (`i-m-*`, tavole del Meteo): portano il loro tratto, come il segno del sito.
- `PATHS` costante: Shapes of the app shell's icons (navigation, pages), by name.
- `SegnoDellaMisura` tipo: Il nome di un segno nello sprite, da dare a `<use href="#i-...">`.

## frontend/src/Impostazioni.tsx

- `Cartelle` funzione: Downloaded when opened; Generale, Scansioni, Servizi and Backup stay, the frame imports them.
- `Impostazioni` componente: Settings page: one section at a time, tabs on desktop, an index of sections on phone.
- `Indice` componente: The phone's first screen: every section with its line, Generale and Siti with what they hold (tavola `RIAS`).
- `Luna` funzione: Moon settings section, loaded when opened.
- `Meteo` funzione: Weather settings section, loaded when opened.
- `Nina` funzione: N.I.N.A. settings section, loaded when opened.
- `PilloleSiti` funzione: Site pills and "Add site" of the Sites section, loaded when opened.
- `Planner` funzione: Planner settings section, loaded when opened.
- `Riconoscitore` funzione: Plate solver settings section, loaded when opened.
- `SEZIONI` costante: **Impostazioni** (tavola v82): one section at a time, under tabs on the desktop and from an index on the phone. - **Every section has its own address** (`/impostazioni/<key>`, the board's keys): back works and the link can be sent. A section without `elemento` does not exist. - **The page's address** opens Generale on the desktop, the index on the phone.
- `SelezioneDeiFrame` funzione: Frame selection settings section, loaded when opened.
- `Siti` funzione: Sites settings section, loaded when opened.
- `useRiassunti` funzione: One-line summary per settings section for the phone index: name and theme, sites and home.

## frontend/src/ImpostazioniCartelle.tsx

- `Aggiungi` componente: Aggiungi una cartella: on a NAS browse the data root, else write the path; Verifica looks in without writing, the outcome carries the gesture that registers.
- `CartaCartelle` componente: Card of the watched folders in Settings: one row each, one row open at a time.
- `Cartella` tipo: A registered folder: root, name, whether it answers now, frames present.
- `Cartelle` componente: **Cartelle e scansione** (tavola Impostazioni v82, 108-129 and 307-330): the folders with Sposta and Togli in their row, Aggiungi una cartella with Verifica, and the Scansione card. - **Where the files are is not a choice**: the app knows it (`data_root`), so the board's "Su questo computer / Sul NAS" is out; on a NAS the folders are browsed. - **Togli is a retirement**: the frames stay, as the confirmation says.
- `Riga` componente: Row of a watched folder: path and frames, Move and Remove with its confirmation.
- `Sfoglia` componente: The NAS's folders under the data root: where you are, up, the subfolders, Seleziona.
- `Sposta` componente: The new path of a folder whose files moved: Verifica asks the backend without writing, Usa questo percorso moves.
- `Stato` tipo: The folder hook shared with the Wizard: probe, chosen path, add and move gestures.
- `esitoDellaSonda` funzione: What the probe saw, as the board's outcome: found, partial count, unreachable, or the files of a registered folder that moved here. A refused registration says why.

## frontend/src/ImpostazioniGenerale.tsx

- `Generale` componente: **Generale** (tavola Impostazioni v82): the user's name, the language, the theme. The name lives here too, because the first start does not reopen (Marco 21/10/2026, Issue #19).
- `Lingua` componente: Card of the app language in General settings, a choice saved at once.
- `Nome` componente: Card of the user's name in General settings, saved when changed and not empty.
- `SalvataggioFallito` funzione: "Impostazione non salvata": a failed write hands its retry to the page's notice (tavola `salvaErr`).
- `Tema` componente: Card of the theme in General settings: mode and accent colour, saved at once.
- `useScriviImpostazioni` funzione: One write of the settings, shared by every card of Generale: the answer replaces the cache, a failure goes to the page's notice with its retry.

## frontend/src/ImpostazioniLuna.tsx

- `CartaLuna` componente: Moon card in Settings: broadband good and marginal illumination, altitude the Moon counts above.
- `FONTI` costante: Where each altitude comes from (tavola `lunaR`); the registry holds the same sources.
- `Luna` componente: **Luna** (tavola Impostazioni v82, 183-189 and 392-398): the Moon's rule for broadband, read by every page (ADR 0034). The backend rewrites calendar, forecast and nights on a change; the second percentage cannot sit under the first, so a wrong number is not sent.
- `Valori` tipo: The Moon rule's saved values: good and limit lit percent, the altitude from which it counts.
- `altezza` funzione: The altitude as the board writes it: the horizon in words, the others in degrees.

## frontend/src/ImpostazioniMeteo.tsx

- `Meteo` componente: **Meteo** (tavola Impostazioni v82, 131-138 and 332-341): where Meteo opens, and the sources. Deep sky is the only page there is: Sole stays off until the Sun arrives (DECISIONI 9.8), so there is nothing to save yet. The Meteoblue key lives in Servizi only.

## frontend/src/ImpostazioniNina.tsx

- `BANDE` costante: Label key of a camera row's band: broadband or narrowband.
- `Banda` tipo: Which start of a camera is written: broadband or narrowband.
- `CAMERE` costante: Query key of the cameras' starting gain, offset and binning.
- `Camera` tipo: One Gear camera's starting gain, offset, binning for broadband and narrowband.
- `Camere` tipo: Answer of `/settings/nina/cameras`: every Gear camera's starts that Crea's rows begin from.
- `Campo` componente: Whole-number cell of the cameras table: gain or offset.
- `CartaCamere` componente: "Camere" (tavola v93.2 SezioneServizi:46-55): its states inside the card.
- `CartaSequenze` componente: "Sequenze del Planner": dithering every N frames, a setting of AstroLog.
- `DITHER` costante: Setting of N.I.N.A.'s dithering: every how many frames.
- `Nina` componente: **N.I.N.A.** (tavola Impostazioni v93.2, `SezioneServizi` sezione `nina`): how the Planner prepares N.I.N.A.'s sequence (dithering) and each camera's gain, offset and binning to start Crea's rows from. "Postazioni" comes with their keys (piano 44.5).
- `Partenza` tipo: N.I.N.A.'s gain, offset, binning of one start; null means as in N.I.N.A.
- `TabellaCamere` componente: One row per band, one for a colour camera; a change writes that band whole.

## frontend/src/ImpostazioniPlanner.tsx

- `BANDE` costante: The board's `luna.bersaglio` rows, one per `vocab.filters.MoonBand`.
- `CartaLuna` componente: Moon per object card: per filter band, distance at full Moon and days to halve it.
- `CartaNotte` componente: Night of the plan card: twilight fixed for broadband, chosen for narrowband.
- `CartaRighe` componente: A card of the board's `plCarte`: rows label, control, source; a note at the foot.
- `CartaSoglie` componente: Planner thresholds card: a field per threshold with default and source, and a reset.
- `Dati` tipo: What every Planner settings card gets: values, factory values, ranges, and the save.
- `Errore` componente: Error under a Planner settings field, announced; nothing when there is none.
- `NOMI_CREPUSCOLO` costante: Label key of each twilight choice: astronomical or nautical.
- `Planner` componente: **Planner** (tavola Impostazioni v82, 191-203 and 400-412): the thresholds of good months and next nights, the Moon per filter band, the narrowband twilight. Ranges, factory values and choices come from the backend (`config.KEYS`); a change rewrites the projects there.
- `Riga` componente: Line of a Planner settings card: label, control, then its default or note.
- `SOGLIE` costante: Planner thresholds in Settings: altitude, time above it, good months, new project's hours, subs.
- `Scrivi` tipo: Saves some settings at once (`PATCH /settings`); projects, tonight, planner, weather and selection then read again.
- `Soglia` tipo: A threshold of the board's `SG`: hours are stored in minutes, so `scala` 60. `passo` is the stored multiple the backend wants (`config.STEPS`).
- `TWILIGHT` costante: Setting of the twilight allowed for narrowband in the Planner's night.
- `Testa` componente: Title of a Planner settings card, its subtitle beside it on desktop only.
- `Valore` tipo: A saved setting as `GET /settings` sends it; missing or null when never written.
- `fuori` funzione: "Un numero da 0,25 a 12." in the field's unit.
- `letto` funzione: What was typed, rounded to the stored step (1,33 h is 80 min); NaN outside the range.
- `nelCampo` funzione: A stored value as written in its field, in the field's unit (minutes shown as hours).

## frontend/src/ImpostazioniRiconoscitore.tsx

- `CATALOGHI` costante: What each star catalogue is for (tavola `CD`, ADR 0036); a code without a line shows none.
- `CartaASTAP` componente: ASTAP plate solver card in Settings: where it is found, its path field, search and adopt.
- `Cataloghi` componente: The catalogues found next to ASTAP, one a row; none is a row of its own.
- `Esito` tipo: The notice under the ASTAP path field: its sign, title and optional explanation.
- `Riconoscitore` componente: **ASTAP** (tavola Impostazioni v82, 140-149 and 343-358): where it comes from, the path with Verifica percorso and Cercalo tu, the catalogues found by file name. - **Verifica percorso writes it**: the backend tells whether the program is there only of the path it has; a wrong path stays declared and the outcome says so. - **Cercalo tu proposes, it does not write**: Usa questo percorso is a gesture of its own.
- `Solver` tipo: Where the app takes ASTAP from and how it knows: path, source, the path the user declared.
- `Voce` componente: Labelled line of the ASTAP card: the label on the left, its content beside it.
- `esitoDelPercorso` funzione: The outcome under the path: of the write just made, else of where the app takes ASTAP now.

## frontend/src/ImpostazioniScansione.tsx

- `CartaScansione` componente: **Scansione** (tavola Impostazioni v82, 123-128 and 324-329): the last scan or the running one, and the same gesture as Scansiona in the gear menu (the backend's `action`).

## frontend/src/ImpostazioniScansioni.tsx

- `CartaScansione` componente: Card of one past scan: when, how long, outcome pill, folders, frames entered and left out, why.
- `Gesti` componente: Interrompi while it runs, Riprova on the newest blocked one: the gear menu's gestures.
- `NonLeggibili` componente: The first five unread files come with the scan; "Mostra tutti" asks the rest.
- `PILLOLE` costante: Pill colour and sign of a scan by outcome: completed, stopped, blocked, running.
- `Riga` componente: Labelled line of a scan card, its value inline or stacked in a column.
- `Scansione` tipo: One past scan as the user made it, however many folders it read: a row of the scans list.
- `Scansioni` componente: **Scansioni** (tavola Impostazioni v82, `SezioneServizi`): the scans as the user made them (`GET /scans`), newest first. While one runs the list follows it.
- `Sezione` componente: The sections' frame (tavola `SezioneServizi`): the sheet's `al-imp-sezione`, desktop and phone.
- `esitoDetto` funzione: Outcome of a scan in words, with its percentage while it runs.
- `quando` funzione: When a scan started, as day and time, or "now" while it runs.

## frontend/src/ImpostazioniSelezione.tsx

- `COME` costante: "How they work" notes of the frame selection rules, each with its sign.
- `FONTI` costante: La fonte accanto a ogni partenza (tavola `SELM`, v75); la dispersione e' Qn (ADR 0039).
- `Formula` componente: Selection formula field with its switch: checked while typing, saved only when it reads.
- `PARTENZE` costante: Query key of the frame selection's starting rules, per setup and filter.
- `Partenze` componente: Starting rules card, opened on the chosen setup and filter (the first ones by default).
- `Riga` tipo: One start row on one measure, beside the app's own start.
- `RigaPartenza` componente: Row of a starting rule: on/off, comparison, threshold, value or relative, default and source.
- `Righe` tipo: A setup and filter's start rows and formula (`GET /selection/starts/rows`).
- `Scheda` componente: Frame selection card of one setup and filter: setup and filter choice, a row per rule, formula.
- `SelezioneDeiFrame` componente: **Selezione dei frame** (tavola Impostazioni v82, 151-172 and 360-381): the starts of the thresholds per setup and filter, and the formula per setup. Each change is saved at once and every group that follows the start is judged again by the backend; the page changes one group.
- `Setup` tipo: A setup in `GET /selection/starts`: key, name, filters, whether a start was saved.
- `fonte` funzione: "partenza > 2,5 rispetto al gruppo, Rousseeuw & Croux 1993" (tavola `fonte`).
- `perGruppo` funzione: Words of a relative rule: relative to the setup for eccentricity, to the group otherwise.
- `usePartenze` funzione: Query of the setups and filters that have frame selection starting rules.
- `useRighe` funzione: Query of the starting rules of one setup and filter; the old ones stay while the new load.

## frontend/src/ImpostazioniServizi.tsx

- `CIELO` costante: page where the light pollution map key is asked
- `CartaServizio` componente: Card of one service key: what it gives, where to get it, the key's end, change, remove, check.
- `Esito` tipo: How saving a service key went, for either service: ok, removed, refused, or a trouble.
- `METEOBLUE` costante: Where the keys are asked: addresses, not texts to translate (tavola `SezioneServizi`).
- `SEGNI` costante: Sign before the outcome of a service key check: accepted, refused, or a trouble.
- `SERVIZI` costante: External services with a key: meteoblue for the weather, the light pollution map for sites.
- `Servizi` componente: **Servizi** (tavola Impostazioni v82, `SezioneServizi`): the services' keys in one place. A key is tried before it is saved; only its end comes out. "Ultimo tentativo", AAVSO and TNS stay out (lista fissa 14/11): the row is simulated, and no page reads those keys yet.
- `Servizio` tipo: An external service's card: its texts, where to get the key, how to send it, what rereads.

## frontend/src/ImpostazioniSiti.tsx

- `PilloleSiti` componente: The pills of the sites and "+ Aggiungi sito": in the shell's title row on the desktop, on top of the section on the phone (tavola 20, 246).
- `Siti` componente: **Siti** (tavola Impostazioni v82, 43-105 and 245-305): the chosen site in two cards, Il sito Il cielo del sito and L'orizzonte a 360 gradi, or the Nuovo sito card.
- `anello` funzione: The tavola's `pill`: the choice wears the accent ring, the others the line.
- `useScriviSito` funzione: A write of a site: the answer refreshes the list; a fault goes to the page's notice with its retry; expected refusals stay with the caller. `casa`: the write touches the home site, so tonight and the Moon calendar (which read home) are read again -- only then, because `GET /tonight` redoes the ephemerides and is the dearest route of the app.
- `useSitoScelto` funzione: The chosen site lives in the address (`?sito=<id>`, `?sito=nuovo`): the shell's pills and the section read the same one, and the search opens a site by link.

## frontend/src/ImpostazioniSitiCielo.tsx

- `CampoSqm` componente: SQM a mano: written when the field is left or Invio is pressed, if the number is believable (the range is the API's).
- `CieloDelSito` componente: **Il cielo del sito** (tavola 65-90): the proposal of the measures, the sky now, the four ways and the twelve months. A way writes when its gesture says a sky: a class, an SQM, the map, the measures; opening a way alone writes nothing.
- `Mesi` componente: The twelve months up to the last measured night (tavola `mesi`, `mesiT`).
- `Proposta` componente: The measures' proposal, with Usa and Lascia (sito.md, Marco 5/11/2026).
- `VIE` costante: The four ways to give a site its sky, in the order of their tabs.
- `Via` tipo: The four ways are the four sources the API writes (sito.md): the chosen way is the source of the saved sky, until the user opens another.
- `Via` componente: What a way shows under the pills: the nine classes, the SQM field, the note, Apri Servizi.
- `classe` funzione: A Bortle class as "class N, its sky name".
- `ora` funzione: "Ora": the saved sky and where it comes from (tavola `CV`).
- `sqm` funzione: "SQM 21,6", "SQM 21,37": up to two decimals, the trailing zeros fall (tavola `AL.virg`)

## frontend/src/ImpostazioniSitiNuovo.tsx

- `NuovoSito` componente: **Nuovo sito** (tavola 91-105): by name or by coordinates, then the name, the zone and the elevation of the terrain model, which can be changed. The sky is chosen afterwards.
- `Per` tipo: How a new site is found: by searching a place name, or by typing coordinates.
- `PerNome` componente: The search by name: the service's candidates, one chosen. Without network the list comes back empty (sito.md), and a fault is not "no place".
- `punto` funzione: A point written by hand, read back: `NaN` when it is not a point on the Earth.
- `useAnteprima` funzione: What the point would be as a site: zone, offset, terrain elevation (`GET /places/point`).

## frontend/src/ImpostazioniSitiOrizzonte.tsx

- `C` costante: Centre of the horizon drawing: the zenith.
- `CARDINALI` costante: Cardinal points around the horizon drawing, each with its azimuth.
- `GRADO` costante: glifo-ok: the tavola's degree sign
- `NOME_MAX` costante: the API's cap on the file name (api/sites.py, _FILE_NAME)
- `Orizzonte` tipo: The site's imported N.I.N.A. horizon file: an altitude at each whole degree of azimuth.
- `OrizzonteA360` componente: **L'orizzonte a 360** (tavola 79-90 and 282-288): the shape, the Planner's minimum dashed, the direction under the pointer or the arrows read aloud.
- `PASSO` costante: the tavola's: one degree per arrow, fifteen with Shift
- `PASSO_LUNGO` costante: Degrees an arrow key moves with Shift held.
- `RAD` costante: Radians per degree.
- `RR` costante: Radius of the horizon drawing's rim, altitude 0.
- `RigaOrizzonte` componente: **Orizzonte** in Il sito (tavola 51-58): the file and its points, or none, or the file that does not read; Importa file, or Sostituisci and Togli.
- `S` costante: The tavola's drawing (Impostazioni.dc.html 680-700): seen from above, the rim is 0 deg, the centre the zenith, north up and east right.
- `altezzaA` funzione: Horizon altitude at an azimuth in whole degrees, wrapped to 0-359; 0 where unknown.
- `punto` funzione: Point of the horizon drawing at an azimuth and altitude, north up and east right.
- `raggio` funzione: Distance from the centre of an altitude in degrees, clamped between horizon and zenith.
- `sagoma` funzione: SVG path of the hidden sky: the rim circle and the horizon profile, filled even-odd between.
- `sopra` funzione: Where the shape rises past the minimum: the thick stroke of the tavola.
- `sottotitolo` funzione: "N points read today / yesterday / on day" under the horizon card's title.

## frontend/src/ImpostazioniSitiSito.tsx

- `IlSito` componente: **Il sito** (tavola 45-64): the name with Rinomina, where each number comes from, the default, and Elimina, spent while the site holds nights or is the default.
- `Nome` componente: The name, and Rinomina in place: the taken name is the API's 409, said under the field.
- `Riga` componente: Line of a site card: label, value in bold, where it comes from underneath.
- `fuso` funzione: The zone row, shared with Nuovo sito's preview.
- `righe` funzione: Lines of the site card: coordinates, elevation, time zone, nights, each with its source.
- `scarto` funzione: "UTC+1", "UTC+5:30", "UTC-3": the offset the API gives, as the tavola writes it.

## frontend/src/Layout.tsx

- `GRANAGGIO` costante: Gear-wheel icon path of the desktop head's Settings button.
- `Layout` componente: App frame around every page: skip link, theme, desktop or phone head, main, phone tail.
- `SEGNO_DA_CONFERMARE` costante: Telaio.dc.html:30 the Da confermare sign of the narrow head
- `SUL_MAC` costante: Telaio.dc.html: Ctrl K (Cmd K on a Mac) is the key the Cerca button declares
- `TestaDesktop` componente: La testa del desktop, sopra il corpo nella colonna del telaio (Telaio.dc.html:14-41).
- `useComandi` funzione: Lo stato dei menu del telaio e i tasti della tavola (`componentDidMount`): Esc, frecce, Ctrl K, clic fuori, e il fuoco sulla prima voce di un menu appena aperto.

## frontend/src/Menu.tsx

- `ICONE` costante: the board's icons (Menu.dc.html `IC`), by address
- `Menu` componente: Un menu del telaio, col suo posto e le sue voci; `posto` lo mette altrove (il Planner sul telefono lo apre sopra il cielo).
- `POSTI` costante: where each menu opens (Menu.dc.html `P`): under its button on the desktop, over the bubble on the phone
- `SCANSIONA` costante: Circular arrow icon path of the menu's Scan item.
- `TipoMenu` tipo: I tre menu della tavola (`tipo`).
- `VoceDesktop` componente: Una voce di pagina del desktop: icona, nome e sottotitolo.

## frontend/src/Meteo.tsx

- `LeNotti` componente: The head card: title, when the forecast arrived, the model, Aggiorna, the service's row and the strip of the seven nights (board v82, `Le notti`).
- `MenuDelModello` componente: The model, chosen from a list where each entry says what it is (board v82 `models`).
- `Meteo` componente: Weather page: the chosen night's sky chart, its verdict, the measure cards, model and source.
- `Piede` componente: The sources, with the words the services ask for (board v82 footer).
- `SCHELETRO_DESK` costante: the skeleton's cards at the real ones' sizes (board v82, `SK`)
- `SCHELETRO_TEL` costante: Loading skeleton of the Weather page on phone: its cards stacked in one column.
- `Sguardo` tipo: What the page keeps while it is open: the chosen night and how its parts are looked at.

## frontend/src/MeteoCampionamento.tsx

- `CAMPIONE` costante: the sampling's pill (board v82, DECISIONI v16): ideal is good, under and over uncertain
- `Campionamento` componente: **Campionamento** (board v82, after Altre misure): each setup's scale against the night's forecast seeing, and the seeing against the setup's floor. Absent when the night has no setups: the backend sends none without a number of seeing, for a trend night, or without a setup.
- `CampionamentoTel` componente: The phone's: at the bottom of the card of the other measures (board v82, line 152).
- `Pillole` componente: Pills of a setup's sampling verdict and, when known, the chosen night's seeing verdict.
- `SEEING` costante: Text key of the seeing pill beside a setup's sampling: good, marginal, poor.
- `Setup` tipo: A setup against the night's forecast seeing: its sampling, and the worst hour against its floor.
- `limite` funzione: Beside the sampling (Marco, 24/11/2026): the seeing against the setup's floor, or what it lacks.
- `nome` funzione: Name of a setup, or its optics and camera when it has none.
- `ottimo` funzione: "Optimal with seeing between A and B" for a setup's sampling.
- `scala` funzione: Image scale of a setup, in arcseconds per pixel.

## frontend/src/MeteoCielo.tsx

- `Accesa` tipo: A measure on the chart: humidity in % on the left scale, one judged measure on the right.
- `MeteoCielo` componente: Sky chart of a night: twilight bands, cloud layers, Transparency, chosen measures, hour thread.
- `STRATI` costante: Cloud layers of the sky chart, high to low, with fill opacity, line opacity and width.
- `UMIDITA` costante: Colour of humidity on the sky chart and its legend.
- `W` costante: Width of the night's sky chart in its own units, from shown_from to shown_until (night plus one daylight hour each side).
- `area` funzione: SVG path of the filled area under a percentage curve, one piece per unbroken stretch.
- `linea` funzione: SVG path through the hourly points, broken where a value is missing.
- `oreSotto` funzione: The hours under the chart: every two hours, every four on the phone.
- `y` funzione: Vertical position on the sky chart of a percentage, 0 at the bottom.

## frontend/src/MeteoDati.ts

- `ALTRE` costante: weather measures outside the fixed cards: temperature, dust, 700 hPa wind
- `AvvisoDiPagina` tipo: The page notice where there is nothing to show (board `av`).
- `CARTE` costante: The cards, always in their place (contract, Marco 13/10/2026; board v82 `ORDER`).
- `Campo` tipo: The hourly forecast field a card reads its numbers from.
- `Codice` tipo: Which weather measure: cloud, seeing, jet, wind, condensation, aerosol, Moon, ...
- `FORME` costante: hourly field, unit and subline of each weather measure card
- `Forma` tipo: How each card shows a measure: the hour's field, the unit and the line under the value.
- `Livello` tipo: A judged measure's verdict: go, marginal or no-go.
- `Misura` tipo: One judged or neutral measure of a night: level, value, peak, bad spans, chart axis.
- `Notte` tipo: One forecast night of the Weather page: verdict, measures, hours, events, setups.
- `Ora` tipo: One forecast hour of a night, with every hourly field the cards and charts read.
- `Protagonista` tipo: The night's big number block: value, verdict pill, shooting advice, subline, layout flags.
- `Scala` tipo: A judged measure's thresholds, worst first, as the judgement uses them.
- `accordo` funzione: "n of total" forecast models agreeing with the night's verdict
- `arrivo` funzione: "Previsione Open-Meteo del 30 settembre, 18:05 (2 ore fa) \u00b7 Seeing Meteoblue del ... \u00b7 ora locale del sito", and its short phone form "Open-Meteo 2 ore fa \u00b7 Meteoblue 14 ore fa".
- `avvisoDellaPagina` funzione: weather page notice when there is no forecast: no site, no time zone, failed request, no nights
- `capiDellaFinestra` funzione: The night's edges for the facts: "20:48\u201305:48" of the judged window (the backend's flag on each band), or of the astronomical dark alone.
- `cifre` funzione: A value with its unit, or the word that says the service did not give it. A card's number as written: the condensation's spread and threshold always to the tenth.
- `conUnita` funzione: a measure's value with its unit, or "unknown" when the service gave none
- `disegnate` funzione: The hours the page draws.
- `giornoDellaNotte` funzione: The day the "Come va" card names: "stanotte", or "domenica 4".
- `giudizioDi` funzione: The pill of a measure: its word, or the bounds a value with no word sits between.
- `intervalli` funzione: "dalle 21:00 alle 23:00, 2 ore", runs joined; "tutta la notte" when the backend says they cover the window (`all_night`).
- `livelloDellOra` funzione: The hour's word on a measure: the backend's level, or neutral where the measure has none.
- `lunaDellaNotte` funzione: The night's Moon for broadband (board `lunaNotte`): "Luna al 62% dalle 23:40 \u00b7 banda larga fino alle 23:40", and its short form for the strip. From the Moon measure the backend wrote.
- `nomeDellaNotte` funzione: "Notte di mercoled\u00ec 30 \u00b7 stanotte", "\u00b7 tendenza" from the fourth.
- `parola` funzione: A judgement's word: Moon and aerosol have their own, the others the verdict's.
- `picco` funzione: The peak with its hours, or what the card says in its place.
- `protagonista` funzione: The big number of the night (board `hv`): Ore di posa, or the dark of a trend night.
- `quandoDellaMisura` funzione: The hours that carry the measure's word for the night.
- `quota` funzione: How high a value sits on the scale the backend wrote, 0 (floor) to 1 (top).
- `rigaDelServizio` funzione: The row under the head when the last request failed but the forecast still holds.
- `ripresaDi` funzione: the Moon's shooting advice with its short text, for a strip tile
- `ripresaLuna` funzione: the Moon's shooting advice (wide, narrow, mixed) with its long text, for the main card
- `senzaPrevisione` funzione: No forecast worth reading: never arrived, or without nights.
- `sotto` funzione: The line under the value: what the number says, and over which hours.
- `tessera` funzione: A night's tile in the strip (board `tiles`).
- `tondo` funzione: Visibility from 10 km on is said in whole kilometres.

## frontend/src/MeteoEventi.tsx

- `RaccontoDellaNotte` componente: The night's story under the other factors (board v82 `pesa.ev`): every event on the desktop; on the phone the moments that matter, the whole night a tap away. A tap moves the chart.
- `SEGNI` costante: sign inside a verdict event's dot; the unknown one is a question mark
- `stileDelPunto` funzione: The dot's look by kind (board `dBg`, `dFg`, `dSh`): a verdict's strong ink with the card's sign, the unknown neutral, the Sun and the Moon their colour, the rest a grey ring.

## frontend/src/MeteoEventiDati.ts

- `Evento` tipo: One event of the night's story to the minute: verdict change, clouds, Moon, planet, wind.
- `Punto` tipo: How the dot beside the time looks: the verdict's word, the unknown, the Sun, the Moon, a ring.
- `RigaDellEvento` tipo: An event as the story's row shows it: time, sentence, subline, dot, label for who listens.
- `intero` funzione: the board writes gusts whole (MS dec: 0), as the Wind card says its gusts; condensation keeps its tenth
- `nome` funzione: the sentence naming a night event, with its bound or value filled in
- `oraDellEvento` funzione: The drawn hour holding the event, for the chart's thread: the last one starting by then.
- `pianeta` funzione: the planet a rise, set or culmination event is about, named by the backend
- `punto` funzione: which dot a night event gets: verdict level, unknown sky, Sun, Moon or plain ring
- `rigaDellEvento` funzione: one row of the night's event list: time, name, subline, dot and spoken label
- `sotto` funzione: the line under a night event's name: until when, how much, or empty

## frontend/src/MeteoMisure.tsx

- `Carta9` tipo: One Weather page measure card, worded for the night or the pointed hour: value, bars, verdict.
- `ComeVa` componente: The card beside the night (board v82 `Come va`): the other factors, two in view, the facts.
- `Dettaglio` componente: The phone's open card, below its pair: bars to tap for an hour, the pill, and the chart.
- `Fattore` tipo: A row of "what weighs" beside the verdict: measure, pill word, sentence, plottable on the chart.
- `LeMisure` componente: The measures of the night, always in their place, then the other measures (board v82).
- `PLOTTABILI` costante: weather measures that can be switched onto the night chart
- `Stato` tipo: A card that cannot show its measure, and the words it says instead.
- `cartaDi` funzione: A card's numbers at the night, or at the hour the thread or its own bars point to.
- `fattori` funzione: What weighs beside the verdict, worst first as the backend sorts them (board v82 `pesa`).
- `quandoLaLuna` funzione: "Luna al 55% dalle 23:00 \u00b7 banda larga fino alle 23:00": the hours it is up, what is left.
- `statoDellaCarta` funzione: Why a card has no number: no key, a refused key, the seeing not asked yet, under the clouds, or the service did not send it (board v82 `avc`).

## frontend/src/MeteoNotte.tsx

- `ChiaveDelleFasce` componente: The bands' key under the chart: "giorno \u00b7 tramonto 19:11", civil, nautical, astronomical, "buio 20:48\u201305:48", "alba 07:25" (board v82 `bandKey`).
- `LaNotte` componente: The night's card (board v82 `La notte`): the objective, the big number, the sky and its scale.
- `Obiettivo` tipo: The Weather page's target switch: deep sky, or the Sun (its card says it is not available).
- `SCALA` costante: The measures the scale switches on, in the board's order (`SC`).
- `Scala` componente: The legend of what is on the chart, and the ticks that switch measures on (board `legend`, `scaleP`).
- `nomeDellaMisura` funzione: translated name of a weather measure
- `spenta` funzione: Why a measure cannot go on the chart, or `null`: the reasons the board gives.
- `strato` funzione: the cloud layers' swatch: the protagonist's ink at the chart's opacity

## frontend/src/MisureDati.ts

- `ALTRE` costante: Le altre misure, a gruppi come la tavola (`AMG`), coi nomi tecnici come le tessere.
- `CIELO` costante: Lo SQM sul Bortle del sito, dall'API (tavola `MS.cielo`: buono o avviso).
- `DAL_SETUP` costante: Le misure che dipendono da camera, guadagno e posa (tavola, `perF`, `mixPo`).
- `EsitoDelGruppo` tipo: L'esito di un gruppo accanto alla sua riga (tavola, MisureFrame 333): la notte dell'oggetto.
- `FORMATI` costante: Come si scrive il valore di ogni misura, dalla tavola (`MET[k].fmt`, `AMG`).
- `FrameMisurato` tipo: One frame in shooting order with its measured values and state, a bar of Frame per frame.
- `Gruppo` tipo: One group the measures compare: an object of the night or a night of the object, with counts.
- `Insieme` tipo: The statistics of a set of frames: all, a group, a filter, or a group in a filter.
- `Misure` tipo: Frame measures of a night or an object: `/nights/{id}/measures`, `/objects/{key}/measures`.
- `NOMI` costante: display name of every frame measure, tiles and other measures, by id
- `PILASTRO` costante: Il lato del pilastro: un fatto dell'header, non una misura; niente grafico ne' confronto.
- `Scelta` tipo: Il gruppo (oggetto della notte, notte dell'oggetto) e il filtro scelti; `null`: tutti.
- `Statistica` tipo: One measure over a set of frames: median, extremes and the rest of the tiles' numbers.
- `TESSERE` costante: Names: the reference programs' technical terms, untranslated (misure.md).
- `Tessera` tipo: Una tessera: il suo nome, la misura che la regge e quella in pixel quando c'e' la scala.
- `Tipo` tipo: Cosa si confronta (MisureFrame `tipo`): gli oggetti di una notte, le notti di un oggetto.
- `bortleDelSito` funzione: La classe del sito della notte; `undefined` nella finestra dell'oggetto, che non ne ha una.
- `chiaveDi` funzione: La chiave della misura dietro una tessera o un'altra misura.
- `chiaveIn` funzione: Come `chiaveDi`, ma FWHM e HFD senza scala nell'insieme passano ai pixel (tavola, `noScala`).
- `conSegno` funzione: a value with d decimals and a plus sign when positive
- `diversi` funzione: Cosa cambia fra i frame, a parole: "camera e guadagno".
- `diversiCoiValori` funzione: Cosa cambia coi suoi valori (tavola MisureFrame `nonConf`); null se un valore manca.
- `filtriDi` funzione: I filtri che hanno frame nel gruppo scelto, nell'ordine dell'app.
- `insieme` funzione: L'insieme per gruppo e filtro, `null` = tutti.
- `intero` funzione: a measure value rounded to a whole number
- `latoDelPilastro` funzione: Il lato del pilastro dell'insieme dai suoi conti (tavola MisureFrame 248).
- `linea` funzione: La riga sotto una tessera, dai 24 punti della notte: un disegno, non un conto (tavola, `spark`).
- `medianeInTesta` funzione: FWHM e SNR mediani in testa alla finestra (tavola, Riepilogo 165): la FWHM in secondi d'arco, in pixel solo senza scala; con piu' produzioni insieme ne' l'SNR ne' i pixel (ADR 0022).
- `nomeDelGruppo` funzione: Il nome di un gruppo: l'oggetto della notte, la notte dell'oggetto (*Mercoledi' 16 settembre*, Riepilogo 121).
- `nomeDi` funzione: Il nome di una misura, tessera o altra.
- `pallinoDi` funzione: Lo stile di un pallino di filtro: fondo e, per ignoto e senza, il filo.
- `posizione` funzione: Dove sta un valore sulla scala comune di *A confronto*, in %.
- `quartili` funzione: Il primo e il terzo quartile, col trattino lungo fra i due.
- `scritto` funzione: Il valore di una misura per lo schermo, o la lineetta.
- `statistica` funzione: the statistics (median, quartiles, trend, verdict) of one measure in a frame set
- `tintaDi` funzione: Il colore del filtro, dai token della barra delle Notti: ignoto e senza filtro sono un filo.

## frontend/src/MisureDeiFrame.tsx

- `MisureDeiFrame` componente: "Misure dei frame" panel: measure tiles by group and filter, comparison and frame-by-frame chart
- `RICORDA` costante: browser storage key of the last "other measure" picked
- `TACE` costante: la tavola dice "in questa notte": nella finestra dell'oggetto la frase resta senza il luogo
- `Tace` tipo: Why a tile has no median: still measuring, no value, SQM not for this filter, no camera bias.
- `UnaTessera` componente: one clickable measure tile: name, median, subline, verdict pills and night sparkline
- `letta` funzione: the "other measure" remembered in the browser, if any
- `ricorda` funzione: remembers the picked "other measure" in the browser
- `sotto` funzione: a measure tile's subline: zenith FWHM, saturated stars, SQM unit, or the quartile range
- `valore` funzione: Il valore di una tessera: FWHM e HFD in secondi d'arco e pixel, senza scala solo in pixel.

## frontend/src/MisureSezioni.tsx

- `AConfronto` componente: "A confronto" section: one measure's median and quartiles per object or night on a shared scale
- `COLONNE` costante: Le colonne della tabella, come la tavola (`PFK`).
- `Cella` componente: one cell of the per-filter table: median with sampling, noise or verdict pill
- `GiudizioDelCielo` componente: pill with the sky-darkness verdict of an SQM value
- `IlFrame` componente: "The frame" section: one measured frame's tiles, with previous and next to step through
- `PerFiltro` componente: "Per filter" table: the main measures' medians, one row per filter
- `Riquadro` tipo: One tile of the open frame: name, value, subline, tag, tilt or sky pill, big for the FWHM.
- `campionamento` funzione: the FWHM sampling verdict in words (ideal, under, over), or empty
- `due` funzione: a frame's measure in arcseconds and pixels, or pixels only when there is no scale
- `nota` funzione: La nota sopra le tessere: forma stimata, senza scala del cielo, senza sito.
- `riquadri` funzione: Le tessere di un frame misurato, quelle che il frame ha (tavola, `FX.tiles`). `sito`: la classe del sito della notte, `null` se non ne ha; nella finestra dell'oggetto `undefined`, e tace.

## frontend/src/ModuloDelFiltro.tsx

- `Bozza` tipo: The filter form's fields as typed, all strings until `scritta` reads them.
- `ModuloDelFiltro` componente: Il **modulo di un filtro** (tavola v82 `modulo`, k `mod` su un filtro): il disco del suo colore, nome e modello, le bande con la larghezza, misura, montato, per ottiche veloci, spessore; "Unisci a" ed Elimina come per uno strumento.
- `NuovoFiltro` componente: Un **filtro nuovo** (tavola v82 `modulo`, k `nuovo` col tipo Filtro): "Tipo: Filtro ... Cambia", gli stessi campi del modulo di un filtro, il disco quando la banda c'e'. La banda e' cio' che sblocca i frame: senza, Salva resta spento.
- `SI_NO` costante: the bands and the filter sizes are the app's one lists (`bande.ts`) yes and no pills of the filter form's boolean fields
- `Scritta` tipo: Body of `PATCH /gear/filters/{id}`: only the changed card fields, or a merge (`merge_into`).
- `VUOTO` costante: A filter not written yet: one band to choose.
- `bande` funzione: The bands written, a band without its name left out (board `bandeV`).
- `daSiNo` funzione: a yes/no pill's value back to a boolean, undefined when unset
- `gusciDelFiltro` funzione: What a filter's form shell takes from its draft, new or not: name and brand, the two counts, the bands rule, model, and the technical fields.
- `iniziale` funzione: the filter form's starting draft from the stored filter, numbers as the fields write them
- `rifiutoDelFiltro` funzione: the error code in an API refusal's detail, undefined when there is none the message for a refused filter write; a taken name is said as a filter's (board ERR, name taken by a filter)
- `scritta` funzione: Only what changed leaves, as for a piece.
- `siNo` funzione: a stored yes/no as the pill's value, empty when unknown

## frontend/src/ModuloDelGesto.tsx

- `RIFIUTI` costante: text key for each reason the backend refuses a gear write
- `Rielaborati` funzione: Who shows "{n} frame da rielaborare": the Gear page; elsewhere nobody.
- `Scritto` tipo: What a gear write answers: how many frames went back to be read again.
- `rifiutoDetto` funzione: The refusal in words, for the delivery's Modulo; null without one.
- `useScrittura` funzione: Manda la scrittura, rilegge la pagina e chiude. La pagina si rilegge **dall'API**: cio' che si vede dopo e' cio' che il backend ha scritto davvero, non cio' che abbiamo mandato.

## frontend/src/ModuloDelPezzo.tsx

- `Bozza` tipo: The piece form's fields as typed, by card field name, all strings.
- `CHI` costante: the first block's fields; the API sends them in every kind's card
- `CampoDelPezzo` componente: One field of a piece's form: pills for a closed choice, else text.
- `INTERI` costante: gear-form fields that take whole numbers only
- `LARGHI` costante: gear-form fields laid out full width
- `ModuloDelPezzo` componente: Il **modulo di uno strumento** (tavola v82 `modulo`, k `mod`): nome e modello, dati tecnici coi campi che l'API chiede per il suo tipo, "dai file" o "inserito" accanto, i valori calcolati dal backend (si aggiornano dopo Salva), il bias per offset, "Unisci a" ed Elimina.
- `NuovoPezzo` componente: Uno **strumento nuovo** (tavola v82 `modulo`, k `nuovo` col tipo scelto): "Tipo: ... Cambia", nome e modello, i dati tecnici che l'API chiede per il tipo. Niente calcolati: li da' l'API dopo Salva. La bozza la tiene chi lo apre, perche' sopravviva a "Cambia".
- `PILLOLE` costante: gear-form fields answered with pills (design, mono or colour, cooled, size) and their choices
- `SCHEMI` costante: Attrezzatura.dc.html `SCHEMI` (427): the pills, in the board's order
- `Scritta` tipo: Body of `PATCH /gear/instruments/{id}`: only the changed card fields, or a merge.
- `TESTI` costante: gear-form fields sent as free text, not numbers
- `etichetta` funzione: a gear-form field's label, worded for the piece's kind where it differs
- `iniziale` funzione: What the card holds now, as the fields write it: the comma, yes/no, "W x H".
- `scritta` funzione: Only what changed leaves: sending back what the files said would make it yours.
- `tecniciDi` funzione: The fields of a kind's card that go in "dati tecnici", cooling only for a cooled camera.
- `valore` funzione: A changed field as the API takes it; undefined: nothing to send (empty, or not a number).

## frontend/src/ModuloDellaRiga.tsx

- `ALTRA` costante: The "altra" value of the Marca drop-down: a maker not written yet.
- `Conto` tipo: A block's count, "{n} di {m} scritti".
- `ModuloDellaRiga` componente: Il **guscio del modulo di una riga** dell'Attrezzatura (tavola v82 `modulo`, k `mod`), comune a uno strumento e a un filtro: nome e marca in testa a "nome e modello", i due blocchi (sul telefono uno aperto alla volta, `passo`), "Unisci a" con le sue righe, i rifiuti prima di Salva, ed Elimina in fondo. I campi propri del tipo li porta chi lo usa.
- `RIELABORA` costante: glifo-ok: board glyph

## frontend/src/Notti.tsx

- `CIELO` costante: word for each sky outcome in the Nights criteria
- `CalendarioDelMese` componente: month calendar of the Nights page: each day's night with its outcome, month to month
- `Criterio` tipo: A criterion the Nights bar narrows by, with its counted options.
- `DOVE` costante: Where each wait is answered: Da confermare, its section without a date (`?sezione=`), Settings
- `IN_STRISCIA` costante: la striscia porta le ultime 7 notti (tavola v76) how many recent nights the strip shows
- `Notti` componente: Le **Notti** (tavola v76, `docs/domini/notti.md`): la notte protagonista, le ultime sette, il calendario del mese, i criteri, l'elenco a confronto e tutto l'archivio. Qui non si calcola: esiti, ore di posa, ripresa, conteggi dei criteri e mesi arrivano dal backend.
- `RigaDiStato` tipo: A status row atop the Nights: a sign, the sentence, and where to answer it.
- `Righe` componente: status rows of the Nights page, each with its action link
- `SCHELETRO_DESK` costante: Le carte dello scheletro con le misure di quelle vere (tavola v76, `SK`, 288-291).
- `SCHELETRO_TEL` costante: loading skeleton cards of the Nights page on phone
- `Scelte` tipo: The values chosen per Nights criterion, read from the address; a missing key is no choice.
- `TutteLeNotti` componente: "All nights" button back to the full Nights page
- `VUOTI` costante: title, text and action of the empty Nights page, by why it is empty
- `Vuoto` componente: page notice shown when there are no nights yet, with the step that fixes it
- `chiedi` funzione: fetches the nights list from the API with the given query
- `inStriscia` funzione: a night as a strip tile: day, month tag when it changes, sky outcome, Moon, hours, site
- `nomeDellaScelta` funzione: the label of a criterion option: constellation, sky word, setup, filter or plain name
- `righeDiStato` funzione: Le righe in cima, una per motivo: il sito, le risposte, la data, la scansione.
- `vociFuori` funzione: frames outside any night (to review, no site, no date) with where to answer them

## frontend/src/NottiCarte.tsx

- `AConfronto` componente: *A confronto*: le notti per mese, 20 alla volta.
- `COLONNE` costante: column headers of the nights comparison list
- `FUORI` costante: label and explanation of each kind of frames outside any night
- `PIN` costante: SVG path of the map pin beside the site name
- `Protagonista` componente: La notte protagonista: titolo, sito, ore, cielo, Luna, oggetti e filtri.
- `Riga` componente: Una riga di *A confronto*.
- `Sito` componente: a night's site with a pin and how it was known: from frames, home site or an answer
- `Tacche` componente: one tick per dark hour, filled ones for exposure hours, in the outcome's ink (tavola: `t.pills[e][1]`); a night with no weather has none
- `TuttoLArchivio` componente: *Tutto l'archivio*: i totali e le voci fuori da ogni notte.
- `VoceFuori` tipo: Frames outside every night for one reason (to review, no site, no date): count and link.
- `meseMaiuscolo` funzione: "Month year" capitalised, from a YYYY-MM month

## frontend/src/NottiDati.ts

- `Cielo` tipo: A past night's sky in words: verdict pill, title, subline, strip, dark ticks, A confronto label.
- `Elenco` tipo: Answer of `GET /nights`: a page of nights with criteria, month sums, totals, what waits.
- `FONTI` costante: words for how a night's site was known: frames, home site, answer
- `LunaDellaNotte` tipo: The night's Moon as drawn: lit percent, lit side, phase name, lit text.
- `Mese` tipo: A month of the Nights' calendar: its days with nights, good nights, hours.
- `Notte` tipo: One night of the Nights page, with what was shot in it, its sky, Moon and site.
- `OGGETTI_IN_VISTA` costante: Quanti oggetti per notte si nominano: gli altri si contano ("e 2 altri").
- `ORA_S` costante: one tick per hour of dark: the ticks count hours, they do not write them
- `OggettoDellaNotte` tipo: One of a night's first objects: name, hours, and its bar's width.
- `PAROLE` costante: word for each night outcome, silent sky included
- `cielo` funzione: Il cielo di una notte passata: verdetto dalla Trasparenza, nuvole in classi okta.
- `conAerosol` funzione: a sky text with "no aerosol" appended when the night lacks it
- `esitoDi` funzione: night outcome of a sky verdict, -1 when there is none
- `filtri` funzione: I pezzi della barra dei filtri di una notte o di una riga dell'Archivio: stessa forma, stessa barra.
- `fonteDelSito` funzione: how a night's site was known, in words
- `giornoBreve` funzione: \u00ABmer 30\u00BB: il giorno breve della striscia.
- `luna` funzione: the night's Moon: illumination, lit side, phase name and lit text
- `numeri` funzione: Il numero grande della protagonista e la riga sotto.
- `oggetti` funzione: the night's first objects with hours and bar width, and "and n more" for the rest
- `oggettiInFila` funzione: I nomi degli oggetti in fila, per la riga dell'elenco.
- `parolaDi` funzione: word of a night outcome
- `ripresa` funzione: Cosa lasciava la Luna: il segno e le ore di banda larga, o \u00ABconsigliata banda stretta\u00BB.
- `segnoDi` funzione: sign of a night outcome
- `sommaDelMese` funzione: \u00AB2 notti \u00B7 5 h 10\u00BB, o \u00ABnessuna notte\u00BB; senza ore se nessun frame le dice.
- `testaDelCielo` funzione: Sky column head: says no-aerosol when a listed night has none.
- `titoloDi` funzione: a night's title: its date written in full

## frontend/src/NuovoSetup.tsx

- `NuovoSetup` componente: Un **setup** scritto a mano (tavola v82 `modulo`, tipo Setup): ottica e camera fra i tuoi strumenti, a pillole, e la focale effettiva, che senza farebbe nascere un doppione il giorno che i file la dicono. E' quello che la scansione trovera': il setup e' la sua impronta.

## frontend/src/OggettoOnline.tsx

- `FONTI` costante: Come il CDS chiama le sue liste: nomi propri, non si traducono.
- `OggettoOnline` componente: **Cerca online** (passo 41.5; parole della tavola del Planner, 727-729): sulla scheda di un nome che il catalogo dell'app non ha. Il nome esce solo al clic, e ogni clic chiede di nuovo; senza rete la scheda tiene la risposta di prima.
- `Trovato` tipo: What Sesame of the CDS answered for an object card's name: name, list, coordinates, as clicked.
- `dettagli` funzione: an online-found object's type and sky position, joined by a dot
- `nomeTrovato` funzione: Il nome della scheda e quello di Sesame, se e' un altro (`UGC 12158`, poi `Z 452-45`).
- `proponeCoordinate` funzione: Le coordinate si propongono come risposta solo se Sesame le ha e nessuna voce del catalogo le copre: allora la proposta e' la voce, fra le altre.

## frontend/src/PaginaCheNonCe.tsx

- `PaginaCheNonCe` componente: La pagina di un indirizzo che non esiste -- scritto a mano, o tenuto nei preferiti da una pagina che non c'e' piu': dice cos'e' successo e riporta alla Dashboard, invece di un vuoto senza uscita.

## frontend/src/PannelloDaConfermare.tsx

- `POSTO` costante: DaConfermare.dc.html: under its pill, as wide as the board
- `PannelloDaConfermare` componente: Il pannello di *Da confermare* (tavola `DaConfermare` v76): quante domande aspettano, e le sezioni che ne hanno, ognuna col suo *Rispondi* che apre la pagina su quella sezione. Il totale e i conti arrivano dal backend (`to_confirm`, `sections`): qui non si somma niente.
- `SezioneAperta` tipo: A Da confermare section with open questions and how many: one row of the panel.

## frontend/src/PartiDelSetup.tsx

- `APRI` costante: glifo-ok: the board's arrow to a detail
- `DA_INDICARE` costante: glifo-ok: the board's "to say" sign (riga-23)
- `Genere` tipo: The kind of piece "Aggiungi" creates from a part; null for the guide, which has two.
- `Nome` tipo: A name a part holds: the piece's name, its frames or "chosen by hand", the piece to open.
- `PARTI` costante: Attrezzatura.dc.html `PARTI`, `ICT`, `TPARTE` (423-427, 562): what each part holds and draws a part named as its kind reads the kind's word; guide, spacers and software have their own
- `Pagina` tipo: Answer of `GET /gear`, where a part's choices are looked up among the pieces.
- `Parte` tipo: One of the ten parts of a rig (board v82 `PARTI`).
- `PartiDelSetup` componente: Le **Parti** di un setup (tavola v82, 67-75): le dieci, ognuna con gli strumenti che i file nominano o che hai scelto, "da indicare" se vuota. Ogni strumento si apre fra i componenti; "Seleziona" apre il modulo nella riga. Il programma di ripresa lo dicono solo i file: non si seleziona.
- `Pezzo` tipo: A piece that can fill a part, offered in the part's drop-down.
- `SENZA_DAI_FILE` costante: the board writes "(vuoto: dai file)" where the files can name the part (`vociParte`, 242)
- `Sceglibile` tipo: The kinds `PUT /gear/rigs/{id}/parts/{kind}` takes: one piece each; spacers go apart.
- `Scelta` tipo: The kind of a piece the files name or you chose in a rig: mount, wheel, focuser, spacer, ...
- `Schema` tipo: The API shapes a rig's Parti read: gear page, rig, piece, the rig's named parts.
- `Seleziona` componente: dialog to choose a setup part's pieces, or the way to add one when none exists
- `Setup` tipo: The rig whose parts are shown and edited.
- `manda` funzione: The write: the spacers as a list, one kind for the others. A guide is one, scope or OAG: the backend takes off the other kind (`rigs.declare_part`).
- `nomiDi` funzione: The names a part holds: the files' ones with their frames, the ones you chose said so.
- `sceltiDi` funzione: The pieces you chose for the part, by id.
- `vociDi` funzione: The pieces you own that fit a part: a guide is a guide scope or an OAG.

## frontend/src/Pigre.tsx

- `Confine` classe: Error boundary around lazy pages: a file that did not arrive becomes a retry notice.
- `Confine.componentDidUpdate` metodo: another page clears a kept error: the new page gets its own try
- `Confine.getDerivedStateFromError` metodo: keeps the error a child threw, so render shows the notice instead
- `Confine.render` metodo: the children, the not-loaded notice for a missing file, or the error rethrown
- `Dati` tipo: The boundary's props: the current path, the window's close if any, first start or not.
- `NonCaricata` componente: notice that a page failed to download, with a retry that reloads
- `Pigre` componente: Dove vanno a schermo i componenti di `pigra`: mentre il file arriva resta il telaio, e se non arriva un riquadro lo dice, invece della pagina bianca (passo 6.17.1). Con `onChiudi` chi l'ha chiesto e' una finestra: il riquadro e' una finestra anch'esso, sopra la pagina, e si chiude. Riprova ricarica l'app: dopo un aggiornamento il file ha un altro nome, e solo la pagina nuova lo conosce (vite.dev/guide/build, "Load Error Handling"). Un'altra pagina toglie il riquadro.

## frontend/src/Planner.tsx

- `ALTEZZA` costante: Planner v84 1079: the sky's height by format
- `ALTEZZA_INQUADRA` costante: Planner v84 1079 `altD`: the Inquadratura on desktop, minus the frame the app keeps (padding 40+24 above and below, head and gap): the ruler stays above the fold
- `AlCentro` componente: a message centred over the Planner sky, such as while it loads
- `LISTE` costante: Planner list shortcuts: best tonight, projects in progress, objects already shot
- `MODI` costante: Planner mode switch (deep sky, solar system, events), each with whether it is available
- `Planner` componente: **Planner > Cielo profondo** (tavola v84), the Cielo mode: search, Criteri, the three lists, the chosen object's card, its night and its year. The sky map is step 45: until then the controls sit on the sky's ground without the drawing (planner.md, "La carta"). - **Nothing is counted here**: hours, windows, highest, months come from `/planner/*`. - **The chosen object is in the address** (`?sel=`), as the tavola's `sel`.
- `TUTTE` costante: "Mostra tutti": the route has no ceiling, this one is above any catalogue's rows
- `impostazione` funzione: A setting's number: the user's, else the factory's, else 0 while settings load.

## frontend/src/PlannerCerca.tsx

- `FONTI` costante: display name of each online database Sesame answers from
- `PAUSA_ONLINE_MS` costante: typing pause before Sesame is asked: one question per word, not per letter
- `PlannerCerca` componente: The search over the sky (tavola v84 Planner 41-52, phone 301-312): names of the catalogue and of the added objects, then Sesame online when the catalogue has none.
- `RISULTATI_TELEFONO` costante: six results on the phone; the desktop's seven are the route's default
- `ScorciatoiaLista` tipo: A list shortcut in the open search: which list, its count when known, whether it is shown.
- `useDopo` funzione: the value once it has stayed unchanged for ms milliseconds (debounce)

## frontend/src/PlannerDati.ts

- `CAMPI_ALTRI` costante: Planner "other criteria" fields: magnitude, surface brightness, size, Dec and RA bounds
- `CATALOGHI` costante: Planner v84 886: the catalogues' own names, never translated
- `CRITERI_DI_PARTENZA` costante: Planner criteria at start: none set, broadband Moon, all of the archive, ordered by hours
- `CampoAltro` tipo: One "other criteria" field: a magnitude, surface brightness, size, Dec or RA bound.
- `Criteri` tipo: The Criteri the user chose; null fields are the Impostazioni's (planner.md, "Trova").
- `DIREZIONI` costante: Planner v84 734: the Criteri's eight sectors, in catalog_sky's order
- `Direction` tipo: A 45-degree sector of the sky from north, as the Criteri's direction filter sends it.
- `ORE_PIENE_S` costante: CieloNotte v84 1037: a month's bar at 12 h fills 80%
- `Punto` tipo: One point of the object's track tonight, every 15 minutes while the Sun is down.
- `altezzaDelMese` funzione: A month's bar height, its visible hours on a 12 h scale, never under `minimo` percent.
- `altriScritti` funzione: How many "Altri criteri" are written (CieloCriteri "Altri criteri , n").
- `asseDellaNotte` funzione: The night's frame of a curve: x of an instant over the track's span, 0..larghezza.
- `campoScritto` funzione: A field as the tavola writes it (947): "1,2\u00b0 \u00d7 0,8\u00b0", from the backend's degrees.
- `datiDelCatalogo` funzione: "magnitudine 3,4 , grande 3,2 deg": what the catalogue says, as the tavola writes it (789).
- `decimale` funzione: a number with at most one decimal
- `domanda` funzione: The query of a list from the Criteri: what the user chose, nothing derived.
- `letto` funzione: A number the user wrote, comma or point; blank or unreadable: not a criterion.
- `misuraAngolare` funzione: Planner v84 786: a degree from 60 arcmin up, whole arcmin from 10
- `nomeDelCatalogo` funzione: a catalogue's own name (Messier, NGC, IC, Sh2), or "other"
- `oreDellAsse` funzione: Every `ogni`-th whole hour of the track, as a label at its share of the width.
- `percorso` funzione: An SVG path through the points; `dentro` keeps only the stretch the backend called useful.
- `periodo` funzione: The best period as the tavola names it (CieloNotte 1033-1035), from the backend's run.
- `puntoDiAdesso` funzione: The track's point nearest the computer's clock, or null outside the night it covers.
- `riassunto` funzione: The Criteri's one line under the list (Planner v84 874), without the Moon's degrees.
- `tipoECostellazione` funzione: "nebulosa a emissione , Cygnus": the catalogue's type word and the constellation's name.
- `verso` funzione: The word of the backend's sector ("sud-est").

## frontend/src/PlannerInquadra.tsx

- `BottoneAdatta` componente: "Adatta": the whole field back in the middle.
- `BottoneSetup` componente: "Setup {nome} {campo}" with its caret, the Setup popover's opener.
- `CartaPose` componente: The `Pose` card, its skeleton or its error.
- `Disegno` componente: The schema with its note or skeleton, inside the gesture area; the same on the phone.
- `POSTO_TEL` costante: where each Inquadratura popover sits on the phone: setup, trial setup, mosaic
- `PillolaDeiFrame` componente: "Inquadratura dai tuoi frame", confirmed or moved (44.3 c).
- `PillolaOggetto` componente: The object's pill: id, common name, altitude now (tavola v84 152, phone 360).
- `PlannerInquadra` componente: **Planner > Inquadratura** (tavola v84 143-249), desktop: the object in the field of a setup without the sky map (planner.md, "Schema senza carta"). State and names: `useInquadra`.
- `Popover` componente: Setup, Setup virtuale and Mosaico, whichever is open.
- `SOTTO_BARRE` costante: Planner v84 433, 438, 449: the phone's popovers, under the top bars or above the ruler

## frontend/src/PlannerInquadraColonna.tsx

- `CartaDeiMesi` componente: **Mesi buoni** (tavola v84 224-231, 1047-1064) from the card's months, season and best month.
- `CartaDelProgetto` componente: **Progetto** (tavola v84 222-223): the name, as in Progetti, and the setups with frames.
- `Stagione` tipo: Where the object's season stands, as the backend wrote it (#141).
- `pillolaDellaStagione` funzione: The season's pill: good, waiting until a month, never, no site.
- `stagioneBreve` funzione: The good months in short (tavola v84 1052-1058 `breve`): "Ott - feb", "Mai", "Senza sito".

## frontend/src/PlannerInquadraComandi.tsx

- `BottoneMini` componente: One glass pill of the folded ruler: a 16 px icon and its value.
- `CartaDelloSchema` componente: The **Schema** card (tavola v84 188-194): grid, why there is no image, legend and fit; the keys' hint and the compass beside it.
- `GIRO` costante: 0-180: a field turned by a half turn covers the same sky
- `PX_PER_GRADO` costante: Planner v84 964: the ruler moves 5 px a degree
- `RigaDellaRotazione` componente: **Rotazione e mosaico** (tavola v84 178-185): the ruler, by drag or keys, and the mosaic tile.
- `RotazioneMini` componente: The phone's folded ruler (tavola v84 369-372): the angle, which opens the ruler, and the mosaic.
- `SOPRA_ACCESSO` costante: Planner v84 369-373: on the phone the ruler and its pill sit 126 px above the bottom

## frontend/src/PlannerInquadraPagine.tsx

- `AiutoDeiGesti` componente: "Come si inquadra" (tavola v84 458-462), the first time on the phone: only gestures the app has.
- `AltroSulCielo` componente: The Altro menu over the sky (tavola v84 456): over the bubble, with the veil; Esc closes it.
- `GESTI_VISTI` costante: first framing on this browser: the help shows once (tavola v84 577 `astrolog-planner-gesti`)
- `PillolaDellePagine` componente: The app's pages over the sky (tavola v84 385-387, 1142-1145): the bubble is the Planner, a tap opens the tabs of the phone's bubble (`schedeDelTelefono`), Altro opens its menu over the sky.
- `useAiuto` funzione: Whether the help is still due and how to dismiss it for good on this browser.

## frontend/src/PlannerInquadraPose.tsx

- `AGGIUNTO_S` costante: tavola v84 939: a filter added by hand starts at one hour
- `CartaDellePose` componente: The exposures card (tavola v84 232-241, 916-993): scheme, rows with exposure and goal, added filters, total and priority, all from Crea (`POST .../create`). A gesture sends the rows back; Crea answers.
- `PICCOLO` costante: class suffix for small buttons outside the phone sheet
- `PRIORITA` costante: project priorities offered when creating one, highest first
- `Priorita` tipo: The priority Salva gives the new project: high, medium or low.
- `SCHEMI` costante: text key of each filter scheme: SHO, HOO, LRGB, multiband, no filter
- `Schema` tipo: A proposal's filter scheme: SHO, HOO, LRGB, multiband on colour, or no filter.
- `nomeDi` funzione: A row's name: Gear's; the trial setup's passband as the tavola writes it (tema.js `FD`).
- `richiestaDi` funzione: A row as Crea takes it back: Gear's name, or the trial setup's passband.
- `sottoDi` funzione: The line under a row's name (tavola v84 929-930): hours done, what is left, the frames.

## frontend/src/PlannerInquadraSalva.tsx

- `AvvisoDelSalva` componente: The toast with Annulla or Riprova (tavola v84 246, phone 457): not an Avviso, announced.
- `BarraInCorso` componente: The running project's bar, linked to Progetti (tavola v84 244, phone 394).
- `Bottone` tipo: Words of the button: full, short (phone sheet, tavola v84 974-977), aria; `no` disabled.
- `CartaDelSalva` componente: The foot of the plan (tavola v84 243-246, 966-993, 263-265): the note on the setup's project, the running project's bar, the summary, Salva, its toast with Annulla, "Prima di salvare".
- `DatiSalva` tipo: What `useSalva` needs from Inquadra: Crea's proposal, the season, what Salva would send.
- `IconaSalva` componente: The button's icon: the bookmark, the check once saved.
- `Salva` tipo: Salva's state as the desktop column and the phone sheet share it: button, click, toast.
- `Salvato` tipo: A save that went through: the project's id, whether it updated one, what it was before.
- `TOAST_MS` costante: tavola v84 971: the toast stays four and a half seconds
- `bottoneDi` funzione: the save-project button's words and state: new, saved, update, save anyway, or disabled why
- `doveDi` funzione: Where it goes: a setup for a new project, an id for one that is there.
- `firmaDi` funzione: What a save writes, the same for POST and PATCH: Crea's answer after the save keeps it.
- `useSalva` funzione: Salva's state (tavola v84 966-993): the button's words, the click, the toast with Annulla, "Prima di salvare". One per page: the phone has two buttons on it.

## frontend/src/PlannerInquadraSchema.tsx

- `ALTO` costante: Planner v84 531-532: the free box of the desktop sky, between the controls and the ruler
- `BASSO` costante: px kept free under the field on the desktop sky, for the ruler
- `COPIATO_MS` costante: Planner v84 1132: "Copiato" with its check for 2 s
- `Copia` componente: "Copia" (tavola v84 151): the centre and the angle with its sense, to paste in N.I.N.A. or ASIAIR. Without a clipboard (http page, as a NAS over Tailscale) no button: it would do nothing.
- `Disposizione` tipo: A layout of the backend's plane (arcmin, x toward West, y toward South) on the box.
- `Foglio` tipo: The phone's sheet: closed, half, full; `mos` while the Mosaico card is open.
- `LATI` costante: px kept free each side of the field on the desktop sky
- `LATI_TEL` costante: px kept free each side of the field on the phone
- `OLTRE` costante: Planner v84 1087: the handle 34 px past the field's edge
- `PASSI` costante: Planner v84 1091: grid steps in arcmin (6' to 10 deg), the first at least 70 px apart
- `PASSO_PX` costante: least px between two framing grid lines
- `PlannerInquadraSchema` componente: **Schema senza carta** (planner.md, "La carta"; tavola v84 147-150): the object's ellipse, the field or the mosaic's panels and the second setup dashed, as the backend drew them on the plane, with a grid and the rotation handle. Nothing is computed: the shapes are the route's.
- `Punto` tipo: An [x, y] point of the framing plane in arcmin, x toward West, y toward South: outline, panels.
- `TELEFONO` costante: Planner v84 533: on the phone the field follows the sheet: centre y and box height as fractions of the height, then a zoom factor; 30 px a side
- `disponi` funzione: Where the plane sits: the field's centre in the free box, the whole drawing inside it at any angle (its farthest point as radius), times the zoom. Layout only.
- `passoDellaGriglia` funzione: The grid's step as the Schema card writes it: "griglia di 30 arcmin".
- `poligono` funzione: SVG polygon points of plane outline points, placed on the box by the layout

## frontend/src/PlannerInquadraSetup.tsx

- `Campo` tipo: The field and scale shared by a rig's field and the trial setup's: what campoEScala writes.
- `FATTORI` costante: Planner v84 952: the reducers and Barlows offered
- `FIT` costante: pill outcome of how the object fits the field: fits, fits rotated, out, unknown
- `Fit` tipo: How the object fits a setup's field: fits, fits rotated, out, or unknown.
- `PillolaDelCampo` componente: The fit as a pill: word and sign, never the colour alone.
- `Prova` tipo: The trial setup as typed: focal, reducer or Barlow factor, chosen sensor, mono or colour.
- `RigaSetup` tipo: A rig in the Setup popover: its field on the object, its project and frames, if chosen.
- `Riquadro` componente: The veil and the box of a popover: a click on the veil closes, Esc too, Tab stays inside.
- `SOVRAPPOSIZIONI` costante: and the tavola's other two (959)
- `Scelta` componente: A choice among few (the tavola's `pillC`), as the shared radio pills.
- `SceltaDelMosaico` componente: **Mosaico** (tavola v84 213-219): columns, rows, overlap; the whole field and the fit.
- `SceltaDelSetup` componente: **Setup** popover (tavola v84 196-201): each rig with its field, fit and sampling.
- `SetupVirtuale` componente: **Setup virtuale** (tavola v84 202-212): focal, reducer, sensor, camera; never saved.
- `Use` tipo: What a sensor is made for (deep sky, planetary, solar, other): groups the trial's sensors.
- `campionamento` funzione: The sampling word as Meteo says it, and the advice of planner.md "I consigli".
- `campoEScala` funzione: Field and scale written, the setup's and the trial's.
- `frameDelSetup` funzione: "i tuoi frame: 9 h 10, 412 frame".
- `notaDelSeeing` funzione: The seeing's line under the setups, one per state of the route.
- `rigaDelCampo` funzione: Field, scale and focal ratio, as the setup's card (ADR 0021).

## frontend/src/PlannerInquadraStanotte.tsx

- `Colori` tipo: The altitude chart's colours: dark band, faint lines, area, curve, now; paper or sky glass.
- `Curva` componente: The curve with the dark, the minimum altitude and now, then its hours.
- `PlannerInquadraStanotte` componente: **Stanotte** over the Inquadratura (tavola v84 166-177): the object's curve with the dark, the minimum altitude and now, the useful window and the highest. All from the object's card.
- `Riga` tipo: A label and value row under the curve: tonight's window, the highest point.
- `Righe` componente: Label on the left, value on the right, one line each.
- `SUL_VETRO` costante: altitude chart colours over the sky's dark glass
- `SU_CARTA` costante: Planner v84 1043 on paper, 166-177 on the sky's glass
- `SezioneStanotte` componente: **Stanotte** in the phone's sheet (tavola v84 399-410, 1043-1044): the curve on paper, window and highest, then the Moon per filter and the meridian.
- `Y` funzione: y on the altitude chart of an altitude in degrees, clamped from horizon to zenith
- `curvaDi` funzione: The curve's pieces on the 600 x 200 box: dark band, line of now, path.
- `righeDiStanotte` funzione: Window and highest (tavola v84 1043 `R2`); no site or never up: one row that says so.

## frontend/src/PlannerInquadraStato.ts

- `Cambi` tipo: The framing moved by hand: rotation, mosaic grid, overlap; unset keeps the saved framing's.
- `Inquadra` tipo: Inquadratura's state and gestures, handed to the desktop page and the phone sheet alike.
- `Pop` tipo: Which popover is open: Setup, the trial setup, the mosaic, or none.
- `ZOOM` costante: Planner v84 539: zoom bounds of the plane, here around the fitted scale
- `giro` funzione: a framing rotation rounded to whole degrees and wrapped into one half turn
- `haCampo` funzione: the field the backend writes from focal and sensor, not the one measured on solved frames
- `useInquadra` funzione: State and names of Planner > Inquadratura, shared by the desktop page and the phone sheet: shapes, fits, months and Crea come from `/planner/object/{key}`, its `frame` and `create`.

## frontend/src/PlannerInquadraStelle.tsx

- `Controlli` componente: Exposure, frames with minus and plus, and N.I.N.A.'s numbers, read only.
- `Numero` componente: whole-number field of a Crea row, sized for the phone sheet or the desktop
- `PASSO_STELLE` costante: tavola v93 Planner:966: five frames a step, five at least
- `Posa` componente: The exposure in seconds: written freely, sent when it is a number above 0.
- `RGB` costante: tavola v93 Planner:965: R, G and B in one dot
- `RigaNina` componente: Gain, offset and binning of a row (tavola v93 Planner:238, 961): they start from Impostazioni > N.I.N.A. and change for the project; the row's start, from Crea, tells which.
- `Stelle` componente: "Frame per le stelle" (tavola v93.2 Planner:239-241, 964-970): a switch, then one row for the star filters, moved together: frames per filter and their exposure. Crea counts the hours and names the filters; a mono setup without R, G and B gets the row that says so.
- `valoreDi` funzione: a number as text, or a dash when unset

## frontend/src/PlannerInquadraTelefono.tsx

- `Altezza` tipo: How far the phone's plan sheet is open: folded, half, or full.
- `BarraDiAccesso` componente: The access bar (tavola v84 381-384): open the plan by a tap or a pull, and the round Salva.
- `DOPO_TIRA_MS` costante: ms a tap on the access bar waits after a pull before it counts
- `Foglio` componente: The sheet (tavola v84 388-431): handle, head with Salva, tabs that follow the scroll.
- `LINGUETTE` costante: tabs of the phone plan sheet: tonight, season, frames
- `NIENTE` funzione: no-op handler
- `NotaDelloSchema` componente: "Schema" over the sky (tavola v84 367): the grid, the compass, the fit, why there is no image.
- `PlannerInquadraTelefono` componente: **Planner > Inquadratura** on the phone (tavola v84 348-463): the schema over the whole screen, the bars over it, the ruler, the access bar and the plan in a sheet at three heights. State and names: `useInquadra`, as on the desktop.
- `RIGHELLO_DOPO_MS` costante: ms before the phone ruler folds again after a drag
- `RIGHELLO_MS` costante: Planner v84 563, 559: the ruler opens full, folds after 4,5 s; after a drag 3,5 s
- `SICURO_BASSO` costante: CSS bottom safe-area inset of the phone screen
- `SPIA_FERMA_MS` costante: ms a tab's scroll keeps the scroll spy from moving the active tab
- `SPIA_PX` costante: Planner v84 1150-1151: the spy reads 40 px under the top; a tab's scroll holds it 700 ms
- `Sezione` tipo: A tab of the phone's plan sheet: tonight, season, frames to shoot.
- `TIRA_PX` costante: px of upward pull on the access bar that opens the sheet halfway
- `TIRA_TUTTO_PX` costante: px of upward pull past which the sheet opens full
- `TOCCO_PX` costante: Planner v84 1147-1148: a tap on the handle (under 8 px) toggles; a pull of 10 px opens the sheet from the access bar, past 140 px all of it; the tap after a pull waits 400 ms
- `accessoDi` funzione: Words of the access bar (tavola v84 1066 `accT`): the season in short and where it stands.
- `useRighello` funzione: The ruler full or folded: full at the start and while Mosaico is open, folded later.

## frontend/src/PlannerScheda.tsx

- `H` costante: height of the object card's altitude curve box
- `PlannerScheda` componente: The card of the chosen object (tavola v84 Planner 62-98): its kind, the catalogue, my shots, the night's curve and two rows. Without the time bar (step 45) it says the night's highest.
- `W` costante: Planner v84 791: 300 x 90, from -10 to 90 degrees
- `Y` funzione: y on the card's altitude curve of an altitude in degrees, clamped to -10..90

## frontend/src/PrimoAvvioCornice.tsx

- `AvvioInAttesa` componente: Settings still unread (`appCar`): the board's skeleton, inside the first run's page.
- `AvvioNonRisponde` componente: Settings that do not answer (`appErr`): nothing is guessed, and the retry is there.
- `AvvisoDiAvvio` componente: A page notice in the first start's frame (`appErr`): its margins, not the edges of the window.
- `CampoAvvio` componente: A field of the board (`F`): label, input, the reason under it once there is one.
- `Comando` componente: A command of the board (`B`): a `<a role="button">`, its spinner and word while it works.
- `CorniceAvvio` componente: The first run's frame (tavola v82 `Primo avvio`): title and steps on the side, the step in a card with its name and reason, the gestures at the card's foot or, on the phone, in a bar.
- `Fondo` componente: The page of the first run: dark sheet of the saved theme, no frame around it.
- `MISURE` costante: Primo avvio.dc.html `L` (282-283): the measures of tavola v82
- `Misure` tipo: The board's `L`, per format: what `Primo avvio` passes with `style=`.
- `PAROLA` costante: spoken word of each first-run step state: done, skipped, here, later
- `Passo` tipo: One step in the side list: its name, how it stands, and its number.
- `Tappa` tipo: How a step stands: given, skipped, the one on screen, still to come.
- `Tappe` componente: first-run step list with "step n of total": numbered dots on phone, side list on desktop
- `VERSO` costante: button style classes of a first-run command: full, muted, inverted, outline
- `segno` funzione: A round sign of the board (`sg`): word or number inside, and never the colour alone.

## frontend/src/Progetti.tsx

- `CORTO` costante: Progetti.dc.html:42, inline in the board: a long name ends in dots
- `CampoCerca` componente: search field that filters the project list
- `MISURE` costante: Progetti.dc.html `L` (302-303): the page measures per format
- `NOME_GRUPPO` costante: title of each project group: running, waiting, stalled, finished
- `NOTA_GRUPPO` costante: note under each project group's title
- `ORDINI` costante: project list orders: by date, by what is missing, by name
- `Progetti` componente: **Progetti** (board v82): every project in its group, from the good months the backend wrote; the card of the chosen one beside it on the desktop, in its place on the phone. - **Nothing is counted here**: percentages, bars, groups, nights and medians come ready. - **The chosen project is in the address** (`?p=`): the Dashboard's rows open it.
- `RIGHE_CHIUSE` costante: Progetti.dc.html `gruppi` (216): a closed group shows three rows
- `RigaProgetto` componente: A list row (`riga`, 202-209): ring, name, rig, the filters' bar, state; hours on the right.
- `SCHELETRO` costante: loading skeleton of the Projects page: list and detail on desktop, list on phone
- `TendinaOrdine` componente: dropdown choosing the project list's order
- `VUOTO_GRUPPO` costante: text of a project group with no projects

## frontend/src/ProgettiDati.ts

- `COLORE_ANELLO` costante: The ring's colour per group (`RC`, 199).
- `GRUPPI` costante: Progetti.dc.html `GR` (189): the groups in the board's order; Sistema solare comes with 45.1
- `Gruppo` tipo: The Progetti group a project falls in: running, waiting, stalled, or finished.
- `Ordine` tipo: The order inside a group: last night first, most missing first, or by name.
- `OrdineStanotte` tipo: The Dashboard's two orders (Dashboard.dc.html:511): most hours done, or most exposure tonight and the earliest transit; what tonight does not know goes last.
- `Riga` tipo: A project in the Progetti list: object, rig, group, hours against goals, season, tonight.
- `anelloDi` funzione: The ring's text: the percentage, a tick from the goal on, a dash without one.
- `conSenzaDurata` funzione: A text with its frames without a duration after it, as the Archive says them (#141).
- `corsaDi` funzione: The stalled run as the board writes it: "marzo-giugno 2026", the year once when it is one.
- `durataDi` funzione: "1 anno e 5 mesi", from the whole months the API counted.
- `fatteDi` funzione: A filter's done hours with its untimed frames after them; all untimed: "senza durata" (#141).
- `nomeDi` funzione: The project's name: the user's, or its object.
- `ordina` funzione: Order inside a group: last night first, most missing first, or by name.
- `ordinaStanotte` funzione: projects sorted by hours done, or by tonight's exposure then earliest transit
- `riempimento` funzione: The ring as a conic fill: the group's colour over the track.
- `sottoDi` funzione: The right column's small line (`subDi`, 201).
- `statoDi` funzione: The list row's state line (Progetti.dc.html `statoDi`, 191).
- `trova` funzione: Search on the name and the common name (`trova`, 214).

## frontend/src/ProgettiModifica.tsx

- `Esito` tipo: How Modifica's save went: done, or the 409's code and the seconds it would lose.
- `ProgettiModifica` componente: Modifica (`ed`, 280-289): the name, the rig, a goal per filter. A rig that drops hours asks first with the hours the backend counted on the real frames; one project per object and rig.

## frontend/src/ProgettiNotti.tsx

- `CAMPIONE` costante: Progetti.dc.html `RIP` (261): the shooting's swatch, the same three as the Nights
- `ProgettiNotti` componente: "Le notti": the rows, then the calendar of the nights shot, one month at a time.
- `RIPRESA` costante: word for a night's shooting kind: broadband, mixed, narrowband
- `Voce` tipo: A row of "Le notti": label, date, and the line under it.
- `voci` funzione: The rows of "Le notti" (`notti`, 256-260): last night, then what the group says next.

## frontend/src/ProgettiScheda.tsx

- `AvanzamentoDi` componente: The ring and the bars (`Avanzamento`), the same as the Dashboard's.
- `CAMPIONAMENTO` costante: word for each sampling verdict: under, ideal, over
- `MISURE` costante: Progetti.dc.html `L` (302-303)
- `Misure` componente: The three medians (`mis`, 252-255): numbers, the sampling in words; no verdict (v77 n.11).
- `ProgettiScheda` componente: The card of a project (`s`, 222-299): its group, the one full action, the menu, the ring and the bars, the mosaic, the nights and the medians. Every number from the API.
- `Sotto` componente: Mosaic, nights and measures: the cards under the head.
- `giornoMeseAnnoDi` funzione: day, month and year of an ISO date, or empty when there is none
- `inquadratura` funzione: a project's framing in words: mosaic panels or single frame, with rotation; or none
- `pillola` funzione: The group's pill: sign, words and ground (`GRd`, 230); never colour alone.

## frontend/src/Ricerca.tsx

- `AIUTO` costante: L'aiuto del campo vuoto: cosa si cerca, con un esempio; attrezzatura e sito dal tuo archivio.
- `DESKTOP` costante: Cerca.dc.html:72-73 the two layouts, desktop window and phone page
- `MENU` costante: DOM id of the search results list, prefix of each result's id
- `Ricerca` componente: Cerca (tavola `componenti/Cerca` v77; contratto in `docs/domini/navigazione.md`): sul desktop una finestra al centro sopra un velo, sul telefono una pagina intera con Annulla. - **L'indirizzo di una voce nasce qui**: la rotta dice chi e', le pagine stanno nel frontend. - **Il fuoco resta nel campo**: le frecce spostano `aria-activedescendant`. - **Chi chiude con Esc, Annulla o il velo ritrova il fuoco sul bottone; chi apre una voce no**.
- `TELEFONO` costante: search panel layout on the phone: full page, sizes of field, list and rows
- `muovi` funzione: Muove un elemento come la tavola (`an`): niente col movimento ridotto o senza `animate`.
- `notaDi` funzione: La riga in testa ai trovati (tavola, `nota`): una sola, la piu' urgente.

## frontend/src/RiepilogoComune.tsx

- `CORTE` costante: Chiusa, la carta mostra solo questi (tavola v56.5, `CORTE`).
- `Croce` componente: round close button of a summary window
- `CroceDegliStati` componente: La x sopra caricamento, errore e non trovato: la finestra si chiude anche senza dati.
- `FiltriInTesta` componente: I filtri della testa: tondo del colore, nome, frame.
- `FinestraRiepilogo` componente: Larga 1180 sul desktop, pagina intera sul telefono; si chiude con x, Esc o fuori.
- `MISURE` costante: v77: sizes live in the sheet under data-formato; only the Scheletro gap stays here
- `NumeriInTesta` componente: I numeri della testa: ore (o frame), mediane, cielo della notte se c'e', filtri. Il telefono li mette in griglia, il desktop in riga.
- `PEZZI` costante: L'ordine e l'icona degli strumenti come la tavola (`dati.js`, la lista dei setup); i filtri stanno nella testa.
- `Parte` tipo: The kind of a setup's extra piece: reducer, wheel, spacer, mount, focuser, guide, software.
- `RigaDiTesta` componente: La riga in cima: le frecce a sinistra, le pillole dei siti e la x a destra.
- `RigaSetup` tipo: One row of the setup card: key for the folded view, label, value, piece icon.
- `SCHELETRO` costante: loading skeleton of a summary window (night or object)
- `SETUP_IN_LETTERE` costante: Spelled out up to nine, like the board's "Due setup".
- `Setup` tipo: A setup that took the night or the object, named as Gear names it, with its frames and parts.
- `Setups` componente: `piede`: una riga in fondo a ogni setup, solo dove la finestra la vuole (l'oggetto aperto dall'Archivio, v83).
- `Tondo` componente: round previous/next arrow button of a summary window, disabled without a handler
- `inCatalogo` funzione: Il catalogo sa dire qualcosa dell'oggetto: per la notte e per l'oggetto, una regola.
- `righe` funzione: a setup's rows in train order: optics, parts, camera, then field of view and scale

## frontend/src/Riga.tsx

- `Dettaglio` componente: Il dettaglio secondario di una riga: quanti frame, che fuso ci si aspettava, cosa si e' gia' risposto. Scritto piccolo e tenue, accanto al nome. Sta qui e non in dodici file perche' la classe e' una sola: scriverla a mano ogni volta voleva dire dodici posti da correggere il giorno che il foglio la rinomina.
- `Prova` componente: La **prova che viene dai file**: la sigla dell'header da cui la domanda nasce (`TELESCOP = "80/480"`, `DATE-OBS` contro l'ora locale). E' cio' che rende una domanda verificabile invece che un'imposizione, e per questo si scrive col carattere delle cifre su un fondo incavato: si vede che e' un pezzo di file, non una frase dell'app.
- `Riga` componente: Una riga di elenco: un nome, cio' che si sa di lui, e cosa si puo' farci. Esiste perche' le dodici sezioni di *Da confermare* la scrivevano dodici volte -- e' li' che serve tutta, con le risposte e il perche'. Una riga con il solo nome resta una riga valida, ma chi elenca dentro il corpo di una carta non la usa: il padding sarebbe doppio. - **Il nome viene per primo, e nient'altro prima di lui.** Le prove trovano una riga dal testo con cui comincia (`tests/banco.tsx`), e chi usa un lettore di schermo la riconosce allo stesso modo: un conteggio o un'icona messi davanti la renderebbero irriconoscibile a tutti e due. - **Fra il nome e il primo dettaglio c'e' uno spazio scritto**, non solo il `gap` della griglia: a vedersi sarebbero uguali, ma nel testo della riga -- che e' cio' che leggono le prove e chi ascolta -- senza quello spazio il nome e il conteggio si attaccano (`46.10,12.00391 frame`). - **Lo stato non e' solo un colore** (WCAG 2.2, 1.4.1): *risposta* e' una **barra piena** a sinistra, una forma, non una tinta. Gli altri due stati che il foglio conosce -- l'errore a righe oblique e il caricamento velato -- nascono quando una sezione ne avra' bisogno: scriverli adesso vorrebbe dire tre rami che nessuno percorre. - **Le risposte stanno nella loro colonna**: `.as-riga` e' una griglia, e cio' che si puo' fare va dentro `.as-riga__risposte` o finisce in mezzo alla prosa. - **Il perche' e' un contenitore, non un paragrafo**: ci sta della prosa, ma anche un elenco di esempi presi dai file -- e un `<ul>` dentro un `<p>` il browser lo butta fuori dal paragrafo.
- `Stato` tipo: "errore" nasce con la sezione Cartelle: una riga che dice **non si raggiunge** porta il filo d'allarme a sinistra, e il colore non e' l'unico segno -- accanto al nome c'e' la parola.

## frontend/src/RigaDellArchivio.tsx

- `TIPI` costante: Che cosa e' un oggetto, dal codice del catalogo alla parola che l'utente legge. I codici sono quelli che il catalogo usa davvero (contati sul catalogo vero, non immaginati); uno che non fosse in elenco non arriva a schermo come sigla tecnica: dice "non si sa".
- `tipoDi` funzione: La parola per un tipo di catalogo, o niente se il codice non lo conosciamo: l'Archivio, la finestra della notte e quella dell'oggetto dicono lo stesso tipo con la stessa parola.

## frontend/src/Scansiona.tsx

- `AvvisiDellaScansione` componente: Cio' che la scansione non ha potuto fare, come riga di stato in testa alla pagina: un rifiuto, una cartella caduta mentre la si leggeva, le cartelle saltate. Ognuno porta dove si ripara.
- `Azione` tipo: The scan button's verb as the API decides it: start, stop or resume.
- `DI_CARTELLE` costante: I rifiuti che si riparano nelle Cartelle: solo questi portano li' con *Dettagli*.
- `FASI` costante: Le fasi nelle parole di chi guarda. Aperta: una fase nuova si scrive com'e', un degrado onesto.
- `GESTO` costante: mutation key of the scan start, stop and resume commands
- `PAROLE_ARIA` costante: Come si dice lo stato accanto a un nome ("Impostazioni, scansione in corso"); a riposo niente.
- `RIFIUTI` costante: I rifiuti che il backend puo' mandare a questo gesto, con la loro frase.
- `Relativo` tipo: A scan's end day said in words by the site's clock: today, yesterday, or null for the date.
- `Rifiuto` classe: Un rifiuto del gesto, con la chiave della sua frase: serve a sapere dove porta *Dettagli*.
- `Rifiuto.constructor` metodo: keeps the phrase's key beside its translated message
- `RiquadroDellaScansione` componente: Il riquadro della scansione accesa, in testa al menu dell'ingranaggio e al menu Altro del telefono: titolo, fase, barra, quanto ha letto, il gesto, e da bloccata *Dettagli*.
- `SALTI` costante: Perche' una cartella e' stata saltata. Chiusa: un motivo nuovo qui non compilerebbe.
- `STATO` costante: the App asks it beside the settings, before the shell mounts
- `SegnoDellaScansione` componente: Il segno della scansione: l'anello che gira mentre lavora, "!" ambra interrotta o bloccata. Le misure sono quelle della tavola, per l'ingranaggio (`tondo`) e per la scheda Altro.
- `Stato` tipo: Answer of `GET /pipeline/status`: worker, scan running, frames waiting, the button's verb.
- `StatoScansione` tipo: Lo stato della scansione come lo disegna la tavola (`scansione` del Telaio).
- `VoceScansiona` componente: *Scansiona* a riposo, voce del menu dell'ingranaggio col suo percorso (Menu v76).
- `conSaltate` funzione: whether a scan command's answer carries the skipped folders
- `detto` funzione: Cio' che il riquadro dice in ogni stato acceso: titolo, fase, riga, la parola del bottone.
- `giornoDetto` funzione: Oggi o ieri come li dice l'API (fuso del sito), se no la data.
- `letti` funzione: I numeri della scansione: file letti su quanti, e il tempo che resta quando c'e'.
- `nomeConScansione` funzione: Il nome di un bottone che porta il segno della scansione.
- `percentualeDi` funzione: La percentuale del lavoro in corso, quella del backend (`pct`); `null` a riposo o senza.
- `rigaUltima` funzione: La riga sotto *Scansiona* a riposo: quando, quanti file nuovi, e se qualcuno non si e' letto.
- `statoDi` funzione: Lo stato della tavola dai campi del backend: bloccata prima di tutto, poi il verbo.
- `useFineDelLavoro` funzione: Il timbro di fine corsa cambia una volta per corsa: quando cambia, cio' che le pagine mostrano va riletto. Lo monta il telaio, che c'e' su ogni pagina.
- `useGesto` funzione: sends a scan command (start, stop, resume) and rereads the pipeline status after
- `useStato` funzione: Lo stato del lavoro di sottofondo: il telaio e la Dashboard leggono questo.

## frontend/src/SchedaDelPezzo.tsx

- `CampoScheda` tipo: One field a piece's card asks for, as `GET /gear` lists them per kind in reading order.
- `GENERE` costante: Come si chiama **uno** strumento di ogni genere -- al singolare: e' il nome di una cosa sola, non del gruppo che la pagina Attrezzatura intitola. Un `Record` sul tipo generato: un genere nuovo nello schema fa fallire la compilazione invece di sparire in silenzio.

## frontend/src/Selezione.tsx

- `Passo` tipo: One undoable gesture for Annulla: each frame it touched with the choice it had before.
- `Piena` componente: frame selection with data: night calendar, measure chart, thresholds, frame preview and files
- `REGOLE` costante: measures a selection threshold can be set on from the chart
- `STORIA` costante: how many manual keep/discard steps Undo remembers
- `Scelta` tipo: A frame chosen by hand: discard, keep, or null to give it back to the rows.
- `SceltaVista` componente: switch between bar and line view of the selection chart
- `Selezione` componente: frame selection page: the chosen nights' frames, loading, failure or empty notice
- `Testa` componente: frame selection page head: title, lead line and link to its settings
- `Vuoto` componente: page notice when there are no nights to select frames from, linking to folder settings
- `perTenere` funzione: Tieni (tavola, `tieni`): a mano se le soglie lo scarterebbero, se no torna alle soglie.
- `scrivi` funzione: Scelte a mano, una richiesta per frame; ritorna lo stato di prima per Annulla.

## frontend/src/SelezioneAnteprima.tsx

- `CELLE` costante: the 3 x 3 sheet's cells, top row first (ADR 0051): where each sits in the sheet
- `Celle` componente: La foto nelle sue celle: una per Intero e Centro, nove per gli angoli.
- `FULL` costante: SVG path of the full-screen icon
- `Foto` tipo: A fetched preview ready to show: its object URL and aspect ratio.
- `Ingrandimento` tipo: The preview's zoom: the whole frame, its centre, or its four corners.
- `Nota` componente: Il perche' al posto della foto (tavola, `.provvisorio`).
- `PATH` costante: API route of a frame's preview image in one view
- `PreviewOut` tipo: Whether a frame's previews are ready, coming later or never, and why.
- `Quadro` componente: Il riquadro della foto, nella pagina: tocca e scorri di lato per il frame dopo.
- `SWIPE_PX` costante: px of horizontal swipe that moves to the next or previous frame
- `SchermoIntero` componente: Il frame a schermo intero (tavola, `PVF`): frecce, S, T, Esc per tornare.
- `Strato` componente: I tondi sull'immagine: le tre viste e lo schermo intero.
- `TENUTE` costante: foto in memoria: il blink a 0,1 s e il frame dopo, senza rileggere
- `View` tipo: Which preview picture to fetch: the frame's own stretch, the group's shared one, or the tiles.
- `ZOOM` costante: preview zoom choices with their icons: whole frame, centre, corners
- `fatte` costante: previews already decoded, by the same key, for showing them at once
- `firmaDi` funzione: Ogni lettura dei frame (`giro`) richiede la foto: ready resta ready anche se la curva cambia, e l'ETag del backend risponde 304 quando e' la stessa.
- `leggi` funzione: downloads a frame preview, decodes it once and returns its object URL and aspect ratio
- `memoria` costante: preview loads by frame, view and signature, oldest first, for the in-memory cache
- `prendi` funzione: Una foto per chiave, letta una volta; le piu' vecchie oltre TENUTE si lasciano.
- `useFoto` funzione: La foto chiesta, e `manca` quando la rotta non l'ha data (cartella svuotata, errore).
- `usePrecarica` funzione: Il frame dopo si legge prima, nella vista di adesso: il blink non aspetta la rete.
- `vistaDi` funzione: La vista che serve: `tiles` per centro e angoli, se no la foto dello stretch scelto.

## frontend/src/SelezioneDati.ts

- `ALTRE_MISURE` costante: Le altre, in tendina (tavola, `MKN`).
- `CHIAVE` costante: query key prefix of every frame selection read, to reread them together
- `CLASSE_STATO` costante: La classe del segno (tavola, `SG`).
- `CONFRONTI` costante: I confronti di una riga, con la parola della tavola.
- `Dettaglio` tipo: Answer of `GET /selection/group`: one group's rows, formula, statistics and all its frames.
- `Esito` tipo: How moving, returning or deleting frames' files went: done, failed, size, folders.
- `Forma` tipo: Come si scrive un valore: intero, a due decimali, in gradi, in percento (tavola, `fmtS`).
- `FrameG` tipo: A frame on a tab's chart: values, state, verdicts, and the key of its group.
- `Giudizio` tipo: What one row says of a frame: out, at the limit, in, or the row is switched off.
- `Grafico` tipo: Answer of `GET /selection/frames`: a tab's groups and frames in the chosen nights.
- `Gruppo` tipo: A selection group (object, setup, filter, exposure, camera settings) with discard counts.
- `Linguetta` tipo: A filter tab: filter, exposure, gain, offset, binning; flags say which tell it apart.
- `MISURE` costante: Le misure in linguette (tavola, `MK0`).
- `Misura` tipo: A selection measure as the page writes it: API key, name, number format, unit.
- `Motivo` tipo: A row or the formula that takes a frame, to discard or at the limit, with value and bound.
- `PILLOLA_GIUDIZIO` costante: pill outcome, sign and word of a rule's verdict on a frame: in, at limit, out, off
- `Piano` tipo: What Elimina would delete, for its confirmation: frames, size, folders, trash per root.
- `Regola` tipo: A group's discard row on one measure: setting, written bound, frames it takes, origin.
- `SEGNO` costante: Il segno del confronto a schermo (tavola: `> \u2265 < \u2264`).
- `SEGNO_STATO` costante: sign of each frame state: arrow for set aside, cross for discard, check for kept
- `Stato` tipo: Lo stato del frame a schermo: segno, parola, la classe del segno (tavola, `ST`).
- `StatoFrame` tipo: A frame's selection state: kept or discarded by the rows or by hand, or not measured.
- `TUTTE` costante: every selection measure, tabs and dropdown, by key
- `Vista` tipo: Answer of `GET /selection/view`: calendar, summary, discard, remain, set aside, filter tabs.
- `cifre` funzione: I decimali di una misura a schermo (tavola, `fmtS`). L'SNR della tavola era intero (393); quello della PSF che l'app misura sta sotto 1: tre decimali sotto 10, uno fino a 100.
- `confrontiDi` funzione: Quelli che la riga ammette (`rules.allowed`): eccentricita' solo verso l'alto.
- `daScartare` funzione: whether a frame state means it goes to discard, by thresholds or by hand
- `giudizioDi` funzione: Il giudizio di una riga sul frame, dai motivi scritti: null quando la riga non lo dice (frame non misurato, misura che manca, soglia che tace).
- `m` funzione: a selection measure from its key, number format and unit; the name key follows the key
- `misuraDi` funzione: a selection measure by key; an unknown one gets two decimals and no unit
- `motiviCheScartano` funzione: I motivi che scartano, senza quelli al limite.
- `motivo` funzione: Un motivo: "FWHM > 4,29"" (tavola v56.31, solo il valore); la formula col suo nome.
- `nomeGruppo` funzione: Il gruppo per esteso, nel piede delle soglie: "M 31 - setup - L - 300 s - guadagno 100".
- `nomeLinguetta` funzione: Il nome di una linguetta: "L - 300 s - guadagno 0", solo cio' che la distingue (tavola `cfO`).
- `nomeMisura` funzione: a selection measure's translated name, or its key when unknown
- `sceltaDi` funzione: La scelta a mano che il frame porta: da riprendere con Annulla.
- `statoDi` funzione: a frame's on-screen state: set aside, kept or discarded by hand or by thresholds, unmeasured
- `unitaDi` funzione: L'unita' accanto al campo di una soglia a valore; `""` per nessuna.
- `useDettaglio` funzione: reads one selection group's detail: its threshold rules, expression and what they discard
- `useGrafico` funzione: reads the frames of one selection tab, with their measures, for the chart
- `useVista` funzione: reads the frame selection view: nights to pick from, chosen ones, discard and remain totals
- `valore` funzione: Un valore con la sua unita', come la tavola: `4,29"`, `2,1 px`, `780 ADU`, `65%`, `SQM 19,62`.

## frontend/src/SelezioneFile.tsx

- `Avanzamento` tipo: The progress bar of a file operation run in lots: frames done out of the total.
- `Avvisi` componente: the frame selection's last file message as a notice block, or nothing
- `Azione` tipo: What is done to the files: moved to "scartate", returned from it, or deleted.
- `Barra` componente: progress bar of frames being moved, done of total
- `BarraSelezione` componente: toolbar of selected frames: how many, their actions, and clear selection
- `ChiediElimina` componente: dialog confirming deletion from disk of the set-aside frames, per the backend's plan
- `ChiediSposta` componente: dialog confirming the move of the frames to discard into "scartate"
- `DaScartare` componente: card of frames to discard by filter and by hand, what remains, Undo and move to "scartate"
- `InScartate` componente: card of frames already in "scartate" by folder: bring back, or delete from disk
- `LOTTO` costante: frames per request: the bar moves on a slow NAS, the rewrite runs per lot
- `cartelle` funzione: "1 folder" or "n folders"
- `perche` funzione: Perche' un frame non e' andato, con la cartella o il file (tavola, `perche`).
- `useGestiFile` funzione: I tre gesti, coi loro esiti. `dove` e `nome` dicono la cartella e il file di un frame, per il perche' di un errore.

## frontend/src/SelezioneGrafico.tsx

- `Geometria` tipo: The selection chart's size in its own units: width, chart height, plot edges, top and axis.
- `Giudizio` tipo: The pill under the hovered frame: the row's verdict as outcome, sign, text with the bound.
- `Grafico` componente: frame selection chart: one bar or point per frame, threshold line, marks and "Use" pill
- `IN_USO` costante: style of the threshold pill when that value is already in use
- `PILLOLA` costante: the board's "Usa ..." pill is inline there (riga 134): no class in the sheet
- `USA` costante: style of the chart's "Use as threshold" pill
- `Usa` tipo: The "Usa ..." pill: the hovered value as the group's bound, where it goes, and the click.
- `campo` funzione: Il campo dei valori con un margine del 15 %, la soglia dentro (tavola, `lo`/`hi`).
- `circ` funzione: SVG path of a circle centred on x, y
- `classeBarra` funzione: CSS classes of a frame's bar in the chart: state, current frame, selected
- `classePunto` funzione: CSS classes of a frame's point in the line chart: state, current frame
- `geometria` funzione: chart box size and plot margins, for phone or desktop and one or two measures
- `segnetto` funzione: the small mark under a chart frame: dot if kept by hand, cross to discard, dash if set aside

## frontend/src/SelezioneRiquadro.tsx

- `Gioca` componente: play/stop blink through the frames, with a button cycling the speed
- `IlFrame` componente: one frame of the selection: preview with stretch and blink, state, rule verdicts, keep/discard
- `Riga` componente: a frame's measure row: name, value and the rule's verdict pill
- `SoglieApplicate` componente: Sul telefono, al posto dei gesti: le righe accese e quanti scartano (tavola, `TS`).
- `VELOCITA` costante: blink speeds in seconds per frame, cycled by the speed button
- `sottoDi` funzione: Il sottotitolo dello stato (tavola, `ST`): perche' e' cosi'.

## frontend/src/SelezioneScelta.tsx

- `Calendario` componente: month calendar of the nights with frames; tapping a night adds or removes it from the choice
- `LaScelta` componente: "Your choice" card: start from nights, their calendar, and the summary of what they hold
- `Mese` tipo: The month the selection's night calendar shows.
- `Resoconto` componente: summary of the chosen nights: per object, setup and filter, frames kept and hours
- `chiaveMese` funzione: a month as one sortable number, for comparing months
- `meseDi` funzione: year and zero-based month of a YYYY-MM-DD date

## frontend/src/SelezioneSoglie.tsx

- `AGGIUNGI` costante: words the selection formula can insert, grouped: measures, stars, signal, pixels, sky, signs
- `Accensione` componente: L'interruttore di una riga: il nome della misura, "Accendi ..." / "Spegni ..." per chi ascolta.
- `Bozza` tipo: A group's draft as sent when a threshold changes: its rows and, if sent, its formula.
- `Confronto` componente: a threshold rule's comparison sign, opening a list of the comparisons it allows
- `ErroreFormula` tipo: a formula that does not read: the check's answer with its problem
- `Formula` componente: the selection formula row: switch, text field, insert menu, frames it discards and its error
- `Lettura` tipo: The check of a formula while typed: why it does not read and the word at fault, or none.
- `RigaSoglia` componente: one threshold row: on/off switch, comparison, value, errors or silence, and frames it discards
- `Soglie` componente: thresholds card of a selection group: setup choice, rule rows, formula, apply
- `nelCampo` funzione: Il valore nel campo: la soglia calcolata per una riga dalla mediana (tavola v56.31), il valore scritto per una a valore.
- `riga` funzione: a threshold rule as the API takes it back, with the given changes applied

## frontend/src/Sezione.tsx

- `PerGruppo` tipo: Cio' che una sezione per gruppo riceve: le voci, le risposte in mano, chi le scrive.
- `Sezione` componente: Una sezione aperta di *Da confermare* (tavola v82, 47-48): titolo, quante domande, il perche' e le domande in fila. - **Il titolo nomina la sezione** (`aria-labelledby`); nome e ancora vengono da `sezioniDaConfermare`, dove li legge anche l'indice. - **Il perche' si legge dove si lavora**: la sezione con la domanda aperta, e sul telefono il caso. - **Sul telefono una voce sola**, quella del caso: dove si e' e come si va avanti li disegna la pagina, sopra e sotto la colonna delle sezioni.

## frontend/src/SezioneAttrezzatura.tsx

- `ALTRA` costante: La scelta che apre i campi da scrivere, nella camera e nell'ottica.
- `FILTRI` costante: Cosa c'era davanti, sul tipo generato: una risposta nuova non compila finche' non ha un nome.
- `Mano` tipo: Cio' che l'utente ha scelto o scritto sulla scheda, parte per parte.
- `PARTI` costante: question asked for each missing gear part: camera, optics, filter
- `Parte` tipo: Which part of a gear card is asked: camera, optics, or filter.
- `RigaAttrezzatura` componente: review card of one header group missing gear: asks camera or setup, optics, filter
- `Risposta` tipo: The answer on a gear card: a known rig or a written camera, the optics, the filter.
- `Scheda` tipo: A card of frames whose files leave out camera, optics or filter, one per header signature.
- `Setup` tipo: One of your rigs with a camera, offered as the answer to "which camera took these".
- `SezioneAttrezzatura` componente: **L'attrezzatura da completare** (ADR 0014, S1; tavola v82, 200-209): una scheda per gruppo di file che scrivono le stesse intestazioni, quando non dicono la camera, l'ottica o il filtro. - **Chiede solo le parti che mancano**, una alla volta: una parte non toccata non si manda, e la sua risposta di prima resta. - **La camera e' un setup dell'elenco oppure scritta con la sua focale**. Con l'ottica data a parte nello stesso Applica, il setup parte **per strumenti scritti** (camera, focale, ottica): un setup dell'elenco e un'ottica insieme il backend li rifiuta (Issue #20). - **Il filtro si sceglie quando la camera si sa**: "a colori" si scrive sulla sua scheda. - **Una scheda risposta resta in pagina**; conta fra le cose da confermare finche' non ha tutte le parti che chiede.
- `campoDa` funzione: a number as a form field writes it, empty when missing
- `partenza` funzione: Da dove si parte: dalla risposta in mano, se c'e' (la sezione si rimonta), poi dalla salvata.
- `setupDi` funzione: a setup's name as "optics, middle dot, camera"
- `toccateDi` funzione: Le parti toccate di una risposta in mano: solo quelle ripartono, le altre tengono la loro.

## frontend/src/SezioneFiltri.tsx

- `Filtro` tipo: A filter whose passband is unknown, asked in Da confermare: bands, frames, objects, rigs.
- `MODI` costante: I due modi di rispondere, esclusivi: se ne vede uno alla volta.
- `Modo` tipo: The way a filter card is answered: one of your filters, or a new filter's bands.
- `Nuovo` tipo: Cio' che si scrive per un filtro nuovo: nome, bande nell'ordine dell'elenco, larghezze.
- `RigaFiltri` componente: review question for one unrecognised header filter: an existing filter, or a new one
- `Risposta` tipo: The answer on a filter card: its bands, a merge into one of yours, or "it is no filter".
- `SezioneFiltri` componente: I filtri che l'app ha trovato negli header e **non riconosce** (Marco, 25/9/2026): "che filtro e' H?". Quelli che riconosce non sono una domanda e qui non arrivano. **Due strade, e si sa sempre in quale sei** (Marco, 14/9/2026; tavola v82, 190-199; il catalogo dei modelli e' uscito con l'ADR 0031): - **filtro esistente**: uno dei filtri con la banda nota; la grafia dell'header diventa quello. - **nuovo filtro**: nome, una o piu' bande (i filtri doppi ne hanno due), la larghezza facoltativa. Parte solo intero: un filtro a meta' non e' una modifica. Il filtro **esiste gia'**: nasce dagli header con banda `UNKNOWN`. Qui gli si da' un'identita'.
- `diNuovo` funzione: Il filtro nuovo come risposta, o `null` finche' non e' intero (nome, una banda, larghezze lette).
- `modoDi` funzione: Il modo da cui riparte una domanda gia' in mano (la sezione si rimonta), o quello consigliato: un filtro proprio se ce n'e' uno fra cui scegliere.

## frontend/src/SezioneLuoghi.tsx

- `Posto` tipo: Frames stopped because their header coordinates say another place, grouped by coordinates.
- `RigaLuoghi` componente: review question for frames shot outside any site: pick the site for those coordinates
- `Risposta` tipo: The answer about a place: the frames at these coordinates are of this site.
- `SezioneLuoghi` componente: I frame ripresi a coordinate che non cadono in nessun sito dichiarato: **una domanda per posto** (le coordinate arrotondate al chilometro), non per notte: la risposta vale anche per le notti che verranno. - **I siti arrivano dal piu' vicino**, nell'ordine dell'API; il primo **non e' scelto**: una notte attribuita male e' un dato falso che nessuno rilegge. - **Senza nessun sito** non si risponde: la frase approvata (Marco, 17/10/2026) e le Impostazioni. - La distanza dal sito predefinito **solo se c'e'**: senza, non e' zero.

## frontend/src/SezioneMosaici.tsx

- `Mosaico` tipo: A region shot in side-by-side panels, proposed as a mosaic: panels, frames, subjects.
- `PAROLE` costante: Il si' e il no, sul tipo generato (`MosaicAnswer` nel backend).
- `Parola` tipo: Yes, those panels are a mosaic; or no.
- `RISPOSTE` costante: the mosaic question's yes and no as answer pairs
- `RigaMosaici` componente: review question for a sky region shot in panels: is it a mosaic, and its name
- `Risposta` tipo: The answer about a proposed mosaic, sent with the mosaic's key read from the page.
- `SezioneMosaici` componente: Le regioni riprese a **pannelli affiancati**: l'app le propone come mosaico, **non le fonde**. - **Si risponde con la chiave del mosaico**, che non cambia quando cambia la camera. - **Un no e' una risposta come un si'**, e resta. Ridare la risposta salvata non manda niente. - **Il si' dice di cosa**: il campo arriva compilato col nome proposto dal backend. - **La domanda dice la regione**: lo stesso soggetto in due parti sono due proposte.

## frontend/src/SezioneOggetti.tsx

- `ALTRI` costante: how many more identified objects each "show more" adds
- `ALTRO_NOME` costante: Le due risposte che non sono una voce del campo. Una voce si riconosce dalla sua sigla.
- `ELENCO` costante: open-question key meaning the identified objects list is open
- `FIDUCIE` costante: words for the identification confidence: low, or high when high or certain
- `Identificati` componente: Gli oggetti identificati: si aprono, si correggono, una scheda alla volta.
- `Identificato` componente: Un oggetto identificato: la riga, e sotto la scheda che lo corregge.
- `METODI` costante: Come l'app ha deciso, a parole (Marco, 12/11/2026): il metodo, e la fiducia.
- `NON_OGGETTO` costante: choice value of the "not an object" answer
- `ONLINE` costante: "Usa queste coordinate": la risposta di Sesame diventa un oggetto aggiunto
- `PRIMI` costante: Da confermare.dc.html `ricN` (254-260): 5 in vista, poi 50 alla volta
- `RigaOggetti` componente: review card "which object is it" for one frame group: a found entry, a typed name, or none
- `Risposta` tipo: The answer on an object card: catalogue slug, written name, not an object, or Sesame's place.
- `SezioneOggetti` componente: **Che oggetto e'**: una scheda per gruppo di frame (ADR 0014, S3; tavola v82, 210-213) -- un oggetto su cui l'app ha un dubbio, o frame che non dicono cosa e' stato ripreso e di cui il plate solving non dice niente. - **Una risposta sola fra tre**: una voce trovata nel campo, un nome scritto, "non e' un oggetto". - **Un nome vuoto non e' una risposta**; ridare la risposta salvata non manda niente. - **Gli oggetti identificati non sono domande**: chiusi in fondo, nell'ordine dell'API (piu' frame prima), 5 e poi 50 alla volta; si correggono a scheda sotto la riga, e la correzione parte con Applica (tavola 254-260).
- `proveDi` funzione: Le prove di una scheda: perche' l'app dubita di un nome, o cosa si sa dei frame senza nome.
- `salvataDi` funzione: Cosa dice una risposta salvata, nella forma di una scelta: una sigla, o una delle due.
- `stessoNome` funzione: "m31" and "M 31" are one name to whoever types it: not a correction to send.

## frontend/src/SezioneProgettiFiniti.tsx

- `ALTRE` costante: how many more rows each "show more" adds
- `ORDINI` costante: orders of the finished-projects rows: latest night, object name, hours done
- `Ordine` tipo: The rows' order: latest night, object name, or hours done.
- `PRIME` costante: Da confermare.dc.html 234, 244: 12 righe, poi 50 alla volta
- `Risposta` tipo: The first reading's answer: finished stays in the Archivio, running becomes a project.
- `SezioneProgettiFiniti` componente: Da confermare > Progetti finiti (tavola v72, `fin`, 67-72 e 231-245; ADR 0052): una riga per oggetto e setup della prima scansione, Finito, In corso. - **Finito resta in Archivio**; **In corso** diventa un progetto con le ore fatte, l'obiettivo da scrivere. Le risposte partono con l'Applica della pagina, come le altre. - **Tutti finiti** mette Finito su chi non ha In corso (allora si chiama *Gli altri finiti*). - **Decido dopo** chiude la sezione: restano in Archivio, la domanda resta qui.
- `chiaveDi` funzione: La chiave di una riga: oggetto e setup, come li risponde l'API.

## frontend/src/SezioneSenzaData.tsx

- `Cartella` tipo: A folder of frames that do not say when they were taken, with the setup's nights to pick from.
- `Modo` tipo: How the evening is given: a written date, or one of the setup's nights.
- `RigaSenzaData` componente: review question for a folder of undated frames: the shooting night, typed or picked
- `Risposta` tipo: The answer about an undated folder: the evening, the night's date on the site.
- `SezioneSenzaData` componente: I frame che non dicono **quando** sono stati ripresi (Marco, 6/11/2026: si risponde qui), una domanda per cartella. Si risponde con la sera della ripresa: scritta, o scelta fra le notti con lo stesso setup. La data del file sul disco e' della copia: e' una prova, mai una risposta. - **Una data scritta parte solo se e' un giorno vero**: il 30 febbraio il backend lo rifiuta, e con lui tutto l'Applica. - **Una cartella risposta resta in pagina**, e ridare la data salvata non manda niente.
- `dataScritta` funzione: `gg/mm/aaaa` come data `YYYY-MM-DD`, o `null` se non e' un giorno del calendario.
- `nelCampo` funzione: Una data `YYYY-MM-DD` come si scrive nel campo.

## frontend/src/SezioneSenzaTipo.tsx

- `Gruppo` tipo: A folder of frames that do not tell what file they are, where the sky cannot tell either.
- `PAROLE` costante: Le due risposte, sul tipo generato: una nuova non compila finche' non ha un nome.
- `RigaSenzaTipo` componente: review question for a folder whose files do not say their type: Light or Calibration
- `Risposta` tipo: The answer about such a folder: sky pictures or calibration files.
- `SCELTE` costante: the file-type question's two answers as pairs
- `Scelta` tipo: The folder's file kind: a sky picture (`light`) or a calibration file.
- `SezioneSenzaTipo` componente: I file che non dicono **che file sono**: una domanda per cartella, quella che li contiene. La risposta vale anche per i file che arriveranno li' dentro. - **Due risposte e basta**, Light e Calibrazione; non c'e' un "non lo so": non saperlo e' gia' lo stato di partenza. - **Una cartella risposta resta in pagina** con la sua risposta, e si cambia scegliendo l'altra. Riscegliere quella salvata toglie la risposta in mano: rimandarla non cambierebbe niente. - **E' memorizzata**: ogni risposta, in qualunque sezione, riscrive l'accumulatore della pagina.

## frontend/src/SezioneStessoPezzo.tsx

- `Coppia` tipo: Two spellings that look like the same piece, asked "are they the same piece?".
- `RigaStessoPezzo` componente: review question for two look-alike gear spellings: same instrument (merge) or distinct
- `Risposta` tipo: The answer to that: yes merges `id` into `into_id`, no stops proposing the pair.
- `SezioneStessoPezzo` componente: Due grafie che hanno tutta l'aria di essere lo stesso strumento: "sono lo stesso?". L'app non puo' saperlo -- due camere dello stesso modello sono due strumenti -- quindi chiede. - **Si' unisce, no non la ripropone**; un'unione non si disfa, per questo niente e' preselezionato. - **Quale grafia resta lo dice l'API** (`into_id`, quella con piu' frame): qui non si sceglie. - **E' memorizzata**: ogni risposta, in qualunque sezione, riscrive l'accumulatore della pagina.

## frontend/src/Soggetti.tsx

- `PRIMI` costante: Quanti oggetti si nominano: oltre si dice quanti altri, perche' una camera copre anni di notti.
- `Soggetti` tipo: What the sky found in a group's frames: objects most taken first, not found, not yet looked.
- `Soggetto` tipo: An object the sky found in a group's frames, and in how many.
- `Strumenti` tipo: Optics and camera of some of a group's frames, as the user calls them, and how many.
- `nominati` funzione: Gli oggetti nel campo, gia' in ordine dall'API: i primi per nome, poi quanti altri.
- `provaDegliOggetti` funzione: "Oggetti nel campo" da un elenco di oggetti; nessuna riga se l'elenco e' vuoto.
- `provaDegliStrumenti` funzione: "Ottica e camera" dei frame: una riga per coppia, nell'ordine dell'API.
- `provaDeiSoggetti` funzione: **Cosa hai ripreso** in un gruppo di frame, come righe delle prove: per rispondere senza andare a memoria. I due vuoti restano due frasi: "non ha trovato niente" e "non ha ancora guardato" non sono la stessa cosa. Uno zero non fa una riga.

## frontend/src/Stanotte.tsx

- `PannelloStanotte` componente: Il pannello di Stanotte (Telaio v76, `al-c-telaio__notte`): sotto la pastiglia sul desktop, sotto la testa sul telefono.
- `PastigliaDetta` tipo: Cio' che la pastiglia dice: il sito (la freccia la disegna il telaio), o "Aggiungi sito"; vuoto finche' non si sa.
- `Riga` tipo: A row of the Tonight panel (site, Moon, weather): label, value, subline, optional link.
- `STANOTTE` costante: the App asks it beside the settings, before the shell mounts
- `Tratto` tipo: One unbroken stretch of tonight's astronomical dark, with or without Moon: start, end.
- `VERDETTI` costante: I tre segni del verdetto, come le pillole degli esiti (`Pillola`): il colore non e' mai solo.
- `buioDellaNotte` funzione: Il buio della notte e i suoi tratti senza Luna: "buio 20:48-05:48, senza Luna 20:48-23:40".
- `fraseDellaLuna` funzione: La frase della Luna per la banda larga, dal gradino che il backend ha gia' deciso.
- `quandoNelBuio` funzione: Quando la Luna sta nel buio, nelle parole della risposta di Marco (10/11): dopo, fino, dalle-alle, tutta la notte.
- `righeDi` funzione: Le tre righe del pannello: sito, Luna, meteo (Telaio v76, `sn.righe`).
- `rileggiOgni` funzione: Ogni quanto rileggere Stanotte: spesso solo mentre c'e' una notte da dividere e la sua previsione non e' ancora arrivata; senza fuso non arrivera' mai, e con la previsione basta la scadenza.
- `trattiDelBuio` funzione: I tratti del buio, uniti come la lingua unisce; `null` senza buio. Il crepuscolo puo' romperlo.
- `trattiSenzaLuna` funzione: I tratti senza Luna: "20:48-23:40", o tutta la notte se la Luna non sale mai nel buio.
- `tratto` funzione: a night stretch as "from-to" in the site's time
- `usePastiglia` funzione: La pastiglia dalla risposta di stanotte: senza sito porta ad aggiungerlo, finche' non si sa (o se non si legge) apre il pannello che lo dice.
- `useStanotte` funzione: reads tonight's sky from the API: Moon, dark stretches, forecast, exposure hours
- `verdettoDelMeteo` funzione: Il verdetto della notte con le ore di posa, o la frase che dice che la previsione non c'e'.

## frontend/src/TelaioComune.tsx

- `Aperto` tipo: Cio' che il telaio v76 apre, uno alla volta.
- `Comandi` tipo: Il telaio condiviso fra desktop e telefono: cosa e' aperto, come si apre, a chi torna il fuoco.
- `Conto` componente: Il conto di Da confermare, col battito e l'alone della tavola (`alPulse`, `alHalo`).
- `LENTE` costante: SVG path of the search magnifier icon
- `Tratto` componente: Un'icona a tratto della testa o di un menu (`menu`), come nella tavola.
- `titoloDi` funzione: Il titolo della pagina aperta; sul telefono i nomi lunghi si accorciano come nella tavola.

## frontend/src/TelaioTelefono.tsx

- `Bolla` componente: La bolla di vetro: la pagina, e toccata le cinque schede (Telaio.dc.html:148-177).
- `CodaTelefono` componente: Il telefono sotto il corpo: menu Altro e bolla di vetro.
- `ICONE` costante: Telaio.dc.html `NV`: the tab icons, by address
- `POSTO_BOLLA` costante: Telaio.dc.html: the bubble sits 28 px over the bottom, 64 px tall, glass over the page
- `TestaTelefono` componente: Il telefono sopra il corpo: testa, Cerca e Stanotte sotto la testa. Il corpo e' del telaio (`Layout`), nello stesso posto del desktop: cambiare forma non rimonta la pagina (Issue #61).
- `VETRO` costante: frosted-glass backdrop filter of the phone's tab bubble
- `nomeDellaScheda` funzione: A tab's name: the page's, or Altro.
- `schedeDelTelefono` funzione: The bubble's tabs for a page: the five, and a page outside them first (the sixth). The Planner's framing on the phone draws the same tabs over the sky.

## frontend/src/TiltCurvatura.tsx

- `ANGOLI` costante: Angoli ai pixel (1,1) (W,1) (W,H) (1,H), come li scrive la pipeline; il sensore si disegna con la riga 1 in basso, come lo standard FITS. Posti sulla tavola 300 x 200 (336).
- `Cerchio` tipo: One HFD circle on the sensor drawing: a corner or the centre, sized by its HFD, with its label.
- `Disegno` componente: sensor outline with HFD circles at centre and corners, labelled when drawn large
- `Giudizio` componente: pill with the tilt verdict, or nothing
- `Sensore` tipo: The sensor drawing of a set: five circles, tilt and curvature written, verdict, spoken label.
- `TiltCurvatura` componente: "Tilt and field curvature" section: sensor drawing for the chosen set, small ones per filter
- `sensore` funzione: Il disegno del sensore di un insieme; null se le mediane degli angoli non ci sono.
- `valoreCurvatura` funzione: field curvature as the signed median off-axis value in pixels, with arcseconds when known

## frontend/src/TrenoOttico.tsx

- `Legenda` componente: numbered legend of the optical train's pieces, two columns, each going to its piece
- `TrenoOttico` componente: Il **treno ottico** del setup (tavola v82, 63-66): l'esploso a linee, le pillole coi nomi sopra e sotto legate allo strumento da un filo; strumento e pillola si accendono insieme e il tocco apre lo strumento fra i componenti. Sul telefono, o quando i nomi di una riga non entrano, le pillole portano il numero e sotto c'e' la legenda.
- `VE` costante: SVG vector effect keeping strokes the same width at any drawing scale
- `trenoDelSetup` funzione: Gli strumenti che i conti leggono (`pieces`), con le voci della scheda che il disegno usa. Senza ottica non c'e' treno (tavola `trenoDi`, 333).

## frontend/src/TuttoDellOggetto.tsx

- `Dettaglio` tipo: Answer of `GET /objects/{key}`: the Archive row, nights, sites, rigs, whether plannable.
- `Domanda` tipo: Which part of the object the window asks for: a production, or a mosaic's panel.
- `InCielo` componente: "In the sky" card: type, constellation, distance and size of the object, or why unknown
- `LeNotti` componente: the object's nights card: each night with its sky outcome, frames and hours
- `Linguetta` tipo: Una linguetta in testa: una produzione, o in un mosaico il tutto e i suoi pannelli.
- `NonTrovato` classe: Thrown on a 404 for the object: not retried, the window says the object is gone.
- `Produzione` tipo: The object shot with one optics and one camera: one tab of the window.
- `Testa` componente: object summary head card: name, production tabs, period, hours or frames, filters, numbers
- `TuttoDellOggetto` componente: object summary window: head, setups and projects, sky facts, frame measures, its nights
- `chiaveDi` funzione: La produzione come la chiede la rotta: `ottica:camera`, `none` per uno strumento che non si sa.
- `dettaglio` funzione: fetches an object's detail for one production from the API; a missing object throws NonTrovato
- `esitiDelleNotti` funzione: L'esito di ogni notte, lo stesso di *Le notti*, accanto alla sua riga in *Le notti a confronto*.
- `lingueDi` funzione: Le linguette della riga intera: i pannelli di un mosaico (tavola 116), o le produzioni se piu' d'una; null: nessuna.
- `lune` funzione: an object's apparent size against the Full Moon: more than n, like, or less
- `misure` funzione: fetches an object's frame measures for one production from the API
- `nomeDelPannello` funzione: Sotto il nome di un mosaico, col pannello scelto: quale, e il suo oggetto (tavola 141). La riga e' gia' ristretta: la sua panel_list porta il solo pannello scelto.
- `periodo` funzione: the object's shooting period: first to last night, how many nights, and sites if several
- `primi` funzione: Interi come la tavola; sotto i 10 primi un decimale, o una nebulosa planetaria direbbe zero.

## frontend/src/TuttoDellaNotte.tsx

- `Dettaglio` tipo: Answer of `GET /nights/{id}`: the night's row, first and last frame, rigs, objects' facts.
- `NonTrovata` classe: Thrown on a 404 for the night: not retried, the window says the night is not there.
- `Oggetti` componente: the night's objects card: each with type, constellation, distance, size, frames and link
- `Testa` componente: night summary head card: time span, hours or frames, sky pill, filters and key numbers
- `TuttoDellaNotte` componente: night summary window: head, setups, objects shot and frame measures; gone or failed notices
- `dettaglio` funzione: fetches a night's detail from the API; a missing night throws NonTrovata
- `distanza` funzione: an object's distance in light years or millions of them, or "unknown"
- `estensione` funzione: an object's real size in light years, or "unknown"
- `misure` funzione: fetches a night's frame measures from the API

## frontend/src/Vuoto.tsx

- `AzioniDelVuoto` componente: I gesti di uno stato vuoto, nella loro riga.
- `NotaDelVuoto` componente: La riga tenue sotto lo stato vuoto: quella che toglie la paura invece di chiedere qualcosa ("non cancella niente", "l'app funziona lo stesso").
- `Vuoto` componente: Uno **stato vuoto**: non un elenco senza righe, ma cosa fare perche' una riga nasca. Stessa ragione di `Bottone` e `Campo`: le classi `as-vuoto*` erano scritte a mano in tre sezioni, quattro righe identiche ognuna, e il giorno che il design ne rinomina una sarebbero state tre correzioni di cui nessuna macchina avrebbe segnalato le dimenticate. Il **titolo** e il **perche'** sono chiavi, non testo: un letterale qui non passerebbe dal dizionario e resterebbe italiano in ogni lingua. Cio' che cambia da una sezione all'altra -- un gesto da proporre, una nota che rassicura -- si passa come figli, e va **dopo** il perche', che e' l'ordine che il foglio disegna.

## frontend/src/Wizard.tsx

- `Cartelle` tipo: The registered folders (`GET /folders`), read from the cache to tell the folders step is done.
- `Manca` tipo: What the app lacks, with the API's generated codes.
- `NOMI` costante: name of each first-run step: name, site, theme, folders, services, solver
- `PASSI` costante: tavola v82 order: the theme after the site, ASTAP last and only when missing
- `PERCHE` costante: text saying why each first-run step is asked
- `Passo` tipo: A first-run step: name, site, theme, folders, services, or ASTAP when it is missing.
- `RICONOSCITORE_NON_PRONTO` costante: the recognizer is not ready: no program, or the program without its star catalogue
- `Wizard` componente: The first run (tavola v82 `Primo avvio`): name, site, theme, folders, seeing, and ASTAP to whom lacks it; then it gets out of the way. Decisions in `docs/domini/sito.md`. - **The steps are fixed on entry**: writing the solver path drops `no_solver`, and a live list would pull the last step from under whoever is on it. - **Skip from every step**, without asking; skipping and finishing write the same stamp. - **A step stands done or skipped** by what the API holds when one moves on, never by colour. - **A failed write is said**, and one stays on the step.
- `sitoDiCasa` funzione: The home site as the database has it, for the closing. `undefined`: the read failed.

## frontend/src/WizardChiusura.tsx

- `AVVISO` costante: warning colours of a first-run summary row that needs attention
- `Chiuso` tipo: What the closing tells, read from the database once the stamp is written.
- `ChiusuraAvvio` componente: "Primo avvio completato" (tavola v82 `chiusura`): only what is true, given or not given.
- `PUNTO` costante: glifo-ok: punto della tavola
- `Riga` tipo: A row of the first-run summary: step, what was given, whether given, needs attention.

## frontend/src/WizardFolders.tsx

- `Cartelle` tipo: The folder hook shared with Impostazioni, as the first run's folders step uses it.
- `Sfoglia` componente: The NAS's folders under the data root (tavola `V.nas`): where you are, Seleziona la cartella, up, back to the data root, the subfolders with Apri. Where you are is what was clicked, not the answer still on its way: falling back to it, Seleziona would register the folder before.
- `WizardFolders` componente: The folders step (tavola v82 `Primo avvio`, `V.pc`, `V.nas`, `C`). **As many folders as you want**: adding one does not close the first run, Fine does. Where the app has a data root (the NAS in Docker) folders are chosen, since the path inside the container cannot be guessed; on the computer the path is written. Looked at before registering: the probe counts without writing.
- `esitoDellaSonda` funzione: The probe's outcome (tavola `EC`): found, partial count, unreachable, inside or holding listed folders, the files of a registered folder that moved here; a refused registration says why. The command that registers sits in it.
- `quanti` funzione: How many FITS the probe saw, or its floor when the count stopped at its time limit.

## frontend/src/WizardSeeing.tsx

- `ESITI` costante: tavola `EK`: the backend sends the code, here only the sentence and its sign
- `Esito` tipo: How saving the Meteoblue key in the first run went: saved, removed, or why not.
- `WizardSeeing` componente: The seeing step (tavola v82 `Primo avvio`, `V.seeing`, `K`): the Meteoblue key is tried on the account and kept only if it holds. It never comes back whole: its last four characters say whether it is the one you put. Removing it is a gesture, and the seeing goes with it.

## frontend/src/WizardSite.tsx

- `CercaPerNome` componente: Search by name. Without network `GET /places` answers an empty list on purpose (sito.md), and a fault is not "no place": it says so, with the way to the coordinates inside.
- `SceltaBortle` componente: Bortle from 1 to 9 (tavola `bortle`, `bL`): nine radios, the chosen one again clears it. One tab stop, the arrows move inside the scale and never wrap: a turn would jump from city centre to full dark with one key, and left on 1 would clear the choice in silence.
- `Sito` tipo: The site step's state held by the shell: fields, failed write, saving, save and forget.
- `WizardSite` componente: The site step (tavola v82 `Primo avvio`, `V.sito`): search by name, coordinates written by hand (also without network), Bortle, and Salva sito under the fields. A field's reason shows once the field is left: an empty field is not wrong yet.
- `chiave` funzione: Two places are the same place by name and point: by name alone "Verona" would light both.
- `useSitoDelPasso` funzione: The site step's state, held by the shell: the first site is the home one (without it no night is born), and a failed write keeps the user on the step. Saved, the form stays as the board keeps it: going back, Salva sito with nothing changed moves on, a change edits the same site. A first run reopened before its stamp starts from the home site the database holds (#124).

## frontend/src/WizardSolver.tsx

- `Catalogo` componente: Where the star catalogue is taken, and which one (ADR 0036).
- `WizardSolver` componente: The ASTAP step, shown **only** when the recognizer is not ready (tavola v82 `Primo avvio`, `V.astapNo`, `V.astapCat`, `A`). Which of the two cases is decided on entry by whoever mounts the step: a live answer would change the screen under the user's hands. - **Not a fault, a thing to do**: without ASTAP the app catalogues and counts the hours. - **The app downloads and runs nothing by itself**: it gives the address. - **ASTAP there, catalogue missing**: the path is not asked, it is already right.

## frontend/src/anelloDeiFiltri.ts

- `A_COLORI` costante: a gradient is not a colour inside conic-gradient: the colour stripes become three slices
- `Fetta` tipo: A slice of a filter ring as the API sends it: where it starts and ends, in percent.
- `anello` funzione: L'anello dei filtri (Dashboard `filterRing`, Attrezzatura `anello`): i pezzi dall'API, separati da un filo di carta largo `filo` percento.
- `tinte` funzione: I colori del pezzo d'anello: senza filtro un grigio (nel pallino e' un filo), a colori R, G, B.

## frontend/src/api/client.ts

- `CHIAVE_HEADER` costante: Il client dell'API, tipizzato sullo schema **generato** dal backend. `paths` viene da `schema.d.ts`, che nessuno scrive a mano: lo produce `tools/tipi.py` dallo schema OpenAPI, e il cancello si accorge se ha smesso di corrispondere. Chiedere una rotta che non esiste, o leggere un campo che l'API non manda, non compila. Vincolo non ovvio: il nome dell'intestazione e' scritto **anche** nel backend (`astrolog/api/app.py`, `TOKEN_HEADER`) e nessuna macchina tiene insieme le due case -- non viaggia nello schema, quindi non si puo' generare. Se una cambia, l'altra tace.
- `api` costante: Typed API client: every request of the app goes through it, with the token when there is one.
- `chiave` costante: The access token the page carries, or null when it carries none (as on the NAS).
- `rifiuto` funzione: Un rifiuto con un corpo che dice perche', come quelli del backend.

## frontend/src/api/motivo.ts

- `codiceDi` funzione: The code an API refusal carries (`detail.code`), or undefined when it has none.
- `motivo` funzione: Il perche' di un rifiuto dell'API, ridotto a un testo che si puo' leggere. Il backend manda un **codice** (`{"detail": {"code": "worker_busy"}}`), non una frase: cosi' la stessa ragione si legge in ogni lingua. Qui il codice diventa una chiave del dizionario. Vincolo non ovvio: un codice che non conosciamo ricade sul messaggio generico invece di finire a schermo com'e'. `worker_busy` non e' una frase che qualcuno debba leggere, e un codice nuovo del backend non deve arrivare all'utente in inglese e in minuscolo.

## frontend/src/api/planner.ts

- `CreateIn` tipo: Body of `POST .../create`: a rig (`rig_id`) or the trial setup, plus scheme and edited rows.
- `ErroreCampo` tipo: Why the field has no answer: the object is gone, a rig lacks its field, or the backend.
- `FrameIn` tipo: Body of `POST .../frame`: rigs or trial setup, angle, mosaic grid, centre, altitude.
- `ListQuery` tipo: Query of `GET /planner/list`: which list, the Criteri's filters, order, altitude, Moon band.
- `ListRow` tipo: One object of a Planner list: catalogue data, visibility tonight, frames shot, its project.
- `MoonChoice` tipo: The band whose Moon rule counts for the object's card; `none`: the Moon does not count.
- `NameRow` tipo: One hit of the name search (`GET /planner/search`): designation, type, position.
- `PlannerCreate` tipo: Answer of `POST .../create`: Crea's proposed rows, hours and project, nothing written.
- `PlannerFrame` tipo: Answer of `POST .../frame`: the object's outline and each setup's field, for Inquadra.
- `PlannerList` tipo: Answer of `GET /planner/list`: tonight's rows of one list, its state; CieloLista draws it.
- `PlannerObject` tipo: Answer of `GET /planner/object/{key}`: the object's card tonight and over the year.
- `SensorOut` tipo: A sensor offered for the trial setup (`GET /planner/sensors`): pixels, size, colour.
- `SetupFrame` tipo: One setup's field on the object: sizes, scale, focal, fit, panel corners, sampling.
- `TrialIn` tipo: Inquadra's trial setup: focal, factor, pixels, aperture; only to look, never saved.
- `inPreparazione` funzione: The sky round rewrites these: read again until ready (as Notti while scanning).
- `useAggiungi` funzione: "Vola fin l\u00ec" on an object found online: adds it, the answer is its key.
- `useCampiDeiSetup` funzione: One field per setup of the list, as `useCampoPlanner` (the Setup popover: each row its own field).
- `useCampoPlanner` funzione: The object in the field of each setup at the angle and mosaic asked (`POST .../frame`).
- `useCercaNome` funzione: Objects by name, the Criteri do not count (`GET /planner/search`). Blank: nothing asked.
- `useCercaOnline` funzione: Sesame of the CDS for a name the catalogue lacks; asked only when `chiedi`.
- `useCreaPlanner` funzione: Crea's proposal for this object and setup (`POST .../create`): name, best month, rows.
- `useListaPlanner` funzione: A list of tonight, as the sky round wrote it (`GET /planner/list`).
- `useOggettoPlanner` funzione: One object's card tonight and over the year (`GET /planner/object/{key}`).
- `useSensori` funzione: Our sensors for the trial setup, deep sky first (`GET /planner/sensors`).
- `useSetupDellAttrezzatura` funzione: Attrezzatura's rigs, as Progetti's Modifica reads them.

## frontend/src/api/previsione.ts

- `Esito` tipo: How Aggiorna's forced forecast went: arrived (`ok`), or why not (no site, unreachable, ...).
- `PREVISIONE` costante: the Stanotte pill reads it from the cache, without asking
- `useAggiorna` funzione: Aggiorna: chiede la previsione subito e rilegge. Lo usano il Meteo e la Dashboard.
- `usePrevisione` funzione: La previsione del sito predefinito: la leggono il Meteo e la Dashboard. Fuori dalla pagina Meteo, o la Dashboard se la scaricherebbe tutta.
- `useRileggi` funzione: Rilegge la previsione e Stanotte, che dice la notte in corso dalla stessa previsione.

## frontend/src/api/progetti.ts

- `useDomandaDeiFiniti` funzione: I gesti della domanda della prima scansione fuori da Da confermare (ADR 0052): *Tutti finiti* chiude la domanda, *Decido dopo* toglie le carte, *Riapri* le riporta. Dopo, si rileggono progetti e domande: il conto della barra e la sezione cambiano con loro.
- `useProgetti` funzione: I progetti come li scrive il backend: li leggono Progetti e la carta della Dashboard.

## frontend/src/api/revisione.ts

- `REVISIONE` costante: the App asks it beside the settings, before the shell mounts
- `useRevisione` funzione: Le domande da confermare: la pagina, e il conto nella barra e nella Dashboard.

## frontend/src/api/rilettura.ts

- `ATTESA_DELLA_PAROLA_MS` costante: ms after the last key before a search asks: one request per word, not per key
- `MENTRE_GIRA_MS` costante: ms between scan status reads while the pipeline runs: the spine and the scans list
- `MENTRE_LEGGE_MS` costante: Mentre la scansione mette i frame nelle notti le pagine si rileggono: non al ritmo della scansione. Fuori da Notti.tsx, o chi la legge si porterebbe dietro tutta la pagina.

## frontend/src/api/salvataggio.ts

- `Esito` tipo: How a save ended: saved (with what Annulla puts back), asked first, or already there.
- `ProgettoCambiato` tipo: Body of `PATCH /projects/{id}`: sent fields win, missing ones stay; also Annulla's undo.
- `ProgettoNuovo` tipo: Body of `POST /projects` from Planner's Salva: object, rig, name, framing, goal, star rows.
- `RigaConObiettivo` tipo: What a goal row needs, shared by a saved plan's row and Crea's proposed filter row.
- `Salvataggio` tipo: Planner's Salva: a new project, or the one of this object and setup.
- `comeEra` funzione: The project as it was, as a PATCH that writes it back (rows Gear no longer names stay out).
- `dettaglioDi` funzione: Code and lost seconds a 409 on PATCH carries in its detail, or nothing.
- `obiettivoDi` funzione: One goal row as the project writes it, for `panel` (0 the whole field).
- `useAnnullaSalvataggio` funzione: The toast's Annulla: a new project goes away, an updated one gets back what it had.
- `useSalvaProgetto` funzione: Salva (POST or PATCH `/projects`); 409s come back as an answer, not as an error.

## frontend/src/api/siti.ts

- `useSiti` funzione: I siti dichiarati: li leggono Stanotte e le Impostazioni, con la stessa chiave della cache.

## frontend/src/api/tipi.ts

- `Band` tipo: A filter's passband letter: L, R, G, B, HA, HB, OIII, SII.
- `CreateRow` tipo: One filter row of Crea's proposal: goal, exposure, camera settings, done and left.
- `FilterCandidate` tipo: One of the user's filters with a known band, offered as an answer in Da confermare.
- `FilterOnPage` tipo: An owned filter on the Gear page, with the band it lets through.
- `FilterRowIn` tipo: A filter row as Inquadra sends it back to Crea after an edit.
- `GearList` tipo: Answer of `GET /gear`: pieces, rigs, filters, each kind's card fields; the Gear page's data.
- `GoalIn` tipo: A project's goal row as sent, for a panel; camera settings left out keep the row's.
- `InstrumentKind` tipo: Which kind of piece: optics, camera, mount, reducer, focuser, guide scope, ...
- `InstrumentOnPage` tipo: A piece of gear on the Gear page: its card, how much it served, what it took.
- `ObjectCard` tipo: A Da confermare card asking which object a group of frames shows.
- `PlaceOut` tipo: A place found by name when creating a site: a candidate, not yet a site.
- `ProbeOut` tipo: Answer of `POST /folders/probe`: reachable, FITS counted, overlaps, a moved folder found.
- `ProjectDetail` tipo: A project's card in Progetti: its row plus hours per filter, nights, plan, months, measures.
- `ProjectOffer` tipo: An object and rig of the first reading without a project: Finito or In corso, in Da confermare.
- `Range` tipo: The allowed values of a setting's number, both ends included; the settings forms check it.
- `RigNumbers` tipo: A rig's derived numbers: focal ratio, sampling, field, coverage, guiding, backfocus, load.
- `RigOnPage` tipo: A rig on the Gear page: its parts, how much it served, how much sky it frames.
- `RuleIn` tipo: A discard row as sent: measure, kind, comparison; for a group's draft or a setup's start.
- `Schemi` tipo: The schema shapes read by more than one file, under their schema names: one alias each.
- `SiteOut` tipo: An observing site in Impostazioni: coordinates, elevation, time zone, sky, horizon.
- `TonightOut` tipo: Answer of `GET /tonight`: the night date, site, Moon and sky bands; Dashboard and Planner.
- `WeatherOut` tipo: Answer of `GET /weather`: the home site's next nights for a model; Meteo and Dashboard.

## frontend/src/api/token.ts

- `tokenFromPage` funzione: La chiave di avvio, letta dalla pagina che il backend ha servito. "L'app si apre e basta" (Marco, 13/9/2026): e' il backend a mettere la chiave dentro la pagina, in un `<meta>`, a ogni richiesta. Qui si legge e basta -- nessuno la incolla, nessuno la salva, e non deve finire in un indirizzo ne' in una memoria del browser: vale per un avvio solo, e al prossimo la pagina ne ricevera' un'altra. Sul NAS la chiave non c'e' (la rete di casa e' fidata) e la pagina non ne porta nessuna: `null` vuol dire "non serve", non "non l'ho trovata" -- chi chiama non deve inventare un'intestazione vuota, che il backend rifiuterebbe.

## frontend/src/apriOggetto.ts

- `ApriOggetto` tipo: Opens the object window over the page you are on: there is no object route (Marco, 9/11).
- `ApriOggettoContesto` costante: React context carrying the shell's opener of the object window
- `useApriOggetto` funzione: Null outside the shell: there the object stays a name, not a link.

## frontend/src/bande.ts

- `BANDE` costante: Le bande di un filtro, nell'ordine in cui si leggono: le usano *Da confermare* e i moduli dei filtri dell'Attrezzatura, che sono la stessa domanda. Sono il dominio chiuso di `backend/astrolog/vocab/filters.py`, che arriva qui nel tipo generato: il compilatore controlla che non ne manchi nessuna e che non ce ne sia una in piu'.
- `MISURE_DEL_FILTRO` costante: Le misure di un filtro, nell'ordine della tavola (Attrezzatura.dc.html `MISURE`, 427-429): le usano il modulo del filtro e quello della ruota, che sono la stessa domanda.
- `Mancanti` tipo: The backend's bands missing from BANDE: must stay `never`.
- `Misura` tipo: A filter's mounting size as the backend's closed list names it ("1.25in", "2in", ...).
- `MisureMancanti` tipo: The backend's filter sizes missing from MISURE_DEL_FILTRO: must stay `never`.
- `SCRITTE` costante: glifo-ok: board text
- `_tutte` costante: se il backend aggiunge una banda, questa riga non compila finche' non entra nell'elenco
- `_tutteLeMisure` costante: se il backend aggiunge una misura, questa riga non compila finche' non entra nell'elenco
- `nomeDellaBanda` funzione: Una banda come si legge: H-alfa con la lettera greca, `OIII` com'e'.

## frontend/src/cartelle.tsx

- `RIFIUTI_SPOSTA` costante: text key for each reason the backend refuses moving a registered folder
- `esitoDellaSovrapposizione` funzione: The probe's overlap notices, same on both pages: a folder inside a listed one is refused with it; one holding listed folders offers to replace them all. `fatto` hears whether it was added.
- `esitoDelloSpostamento` funzione: The probe's move notices, same on both pages: a refused move says why; a registered folder's files found here offer to move it. `fatto` hears whether it moved.
- `percorsoDellaSonda` funzione: The folder the probe looked at, as the backend will register it (`root_path`), same on both pages: never the path as typed.
- `sposta` funzione: La cartella registrata `id` ora sta in `percorso`. Torna il perche' del rifiuto, o niente.
- `useCartelle` funzione: Le cartelle che l'app legge: chiederle, guardarci dentro, registrarle. Sta in un modulo suo perche' lo fanno in due -- il primo avvio e la sezione Cartelle delle Impostazioni -- e la sostanza e' la stessa. Scritta due volte, i **perche'** qui sotto sarebbero rimasti in una casa sola, e chi tocca l'altra non li vedrebbe. - **Si guarda prima di registrare.** La sonda dice quanti FITS ci sono senza scrivere niente: e' cosi' che si capisce di aver puntato la cartella giusta, invece di scoprirlo a scansione finita. E una cartella che non si raggiunge **non si puo' nemmeno aggiungere**: offrire il tasto sarebbe un invito a sbagliare. - **Si registra il percorso su cui si e' guardato**, non quello che torna dalla sonda: in DB finirebbe la stessa stringa -- `POST /folders` canonicalizza da se' -- ma cosi' la scrittura non dipende da un campo della risposta, che domani potrebbe sparire in silenzio. - **Durante la registrazione il tasto e' bloccato**: un doppio clic manderebbe due richieste, e la seconda tornerebbe 409 -- cioe' un avviso di fallimento su una scrittura riuscita. - **L'elenco arriva dall'API**, non da una lista tenuta qui: due verita' sulle stesse cartelle divergerebbero al primo errore di rete. - **Una cartella spostata non si registra di nuovo**: se la sonda la riconosce, il tasto la sposta, e le risposte date sulle sue cartelle la seguono. Registrata di nuovo, ogni frame avrebbe due posti e le risposte resterebbero sul percorso vecchio.

## frontend/src/colonna.ts

- `Misura` tipo: The callback ref that starts watching an element's width and returns the stop.
- `useLarghezza` funzione: La larghezza misurata di un contenitore, e il `ref` da dargli. Sotto `tolleranza` px di scarto resta la misura di prima (una barra che compare non ridisegna).

## frontend/src/componenti/Avanzamento.tsx

- `Avanzamento` componente: A project's progress (v82 `Avanzamento`): the ring of hours done over the goal, and a bar per filter. Two sibling blocks (the wrapper is `display: contents`): the page lays them in its grid.
- `BarraAvanzamento` tipo: One filter's bar, already written by the page.

## frontend/src/componenti/Avviso.tsx

- `A_CAPO` costante: a path or a name without spaces wraps instead of pushing the page sideways (to Design for the sheet)
- `Avviso` componente: A notice of page, block or row, with its sign and its action (v58 `Avviso`). The sign is aria-hidden: the title says it in words, so colour never speaks alone.
- `ContenutoAvviso` tipo: A notice as a page keeps it before drawing it with `Avviso`.
- `NonDisponibile` componente: A load that failed (Marco 11/12/2026): "X non disponibile", under it why, and Riprova.
- `SegnoAvviso` tipo: "!" something failed, "?" a datum is missing, check mark: done (first start's outcomes).
- `TONDI` costante: The delivery colours the round inline from tema.js; these are the same values as sheet tokens.
- `TipoAvviso` tipo: How much a notice takes: the whole page, a block in it, or one row.

## frontend/src/componenti/BarraFiltri.tsx

- `BarraFiltri` componente: Hours per filter (v76 `BarraFiltri`): coloured pieces, an unknown filter dashed, and with `righe` a line per filter with name, frames and hours.
- `PezzoFiltro` tipo: One filter of the night, as the app sends it.

## frontend/src/componenti/CalendarioDelProgetto.tsx

- `CalendarioDelProgetto` componente: A project's nights in a month (v82 `CalendarioNotti`, `tipo="luna"` with `buone`): the days a night was shot are lit and can be chosen, the others plain; one legend line.
- `GiornoRipreso` tipo: A shot night of the project, as the page writes it.

## frontend/src/componenti/CalendarioLuna.tsx

- `CalendarioLuna` componente: The month's Moon (v79 `CalendarioNotti`, `tipo="luna"`): each day its step on the Moon scale and the dark hours without the Moon, a star where a night was shot, the two events. The whole month: the Moon looks ahead too.
- `FONDO` costante: Background of a Moon calendar day by step: full, hatched, plain.
- `GiornoLuna` tipo: A day of the Moon calendar, as the page writes it from the API.
- `GradinoLuna` tipo: The Moon's step on a day: 0 broadband good, 1 broadband marginal, 2 narrowband only.
- `SEGNI_EVENTO` costante: Sign of a new or full Moon day in the Moon calendar.
- `SEGNI_GRADINO` costante: Sign of a Moon calendar day by step: broadband good, marginal, narrowband only.
- `TESTO` costante: Text colour of a Moon calendar day by step.
- `TRATTEGGIO` costante: Hatch of a marginal day in the Moon calendar.

## frontend/src/componenti/CalendarioNotti.tsx

- `CalendarioNotti` componente: The month's nights (v76 `CalendarioNotti`, `tipo="notti"`): a day per cell, its nights' signs, coloured by the outcome the app chose. In the current month the grid stops at today's week.
- `CorniceCalendario` componente: The month frame both calendars share (v79 `CalendarioNotti`): arrows and title, what goes above the grid, the weekdays with the blanks before day one, the day cells, the legend.
- `GiornoNotti` tipo: A day with nights, as the app sends it.
- `LEGENDA` costante: Legend of the nights calendar: each outcome with its words.
- `MISURE` costante: Sizes of the nights calendar on phone and desktop: gaps, buttons, cells, fonts.
- `NavigaMese` tipo: The month arrows and the form, the same for both calendars.
- `SETTIMANA` costante: Weekday heads of the nights calendar, Monday first.
- `TINTE` costante: Day colours of the nights calendar by outcome; no weather is the plain paper.
- `VoceLegenda` tipo: A legend entry: sign on its ground, then the words.
- `cellaDi` funzione: A day cell's size on each form.
- `colonna` funzione: Monday-first column of a date: grid geometry, not a judgement.
- `giorniNelMese` funzione: Days in a month (0-11): calendar geometry.

## frontend/src/componenti/CampoIntero.tsx

- `BINNING` costante: as the schema's guard (`settings_nina.Start.binning`, `FilterRowIn.binning`)
- `CampoIntero` componente: A whole number written freely, digits only, sent on leaving the field or on Enter when it changed; empty sends null (gain, offset: "as N.I.N.A.'s profile").
- `NIENTE` costante: A number not written.
- `SceltaBinning` componente: Binning 1 x 1 to 4 x 4, or the dash: as N.I.N.A.'s profile, always there to go back to.
- `binningDi` funzione: A binning as "N x N" (times sign), or a dash when not written.
- `intero` funzione: What a field holds: empty is null, "as N.I.N.A.'s profile" for gain, offset and binning.

## frontend/src/componenti/CardMeteo.tsx

- `AVVISI` costante: Each missing state of a weather card: its sign, whether it shows a text, whether an action.
- `CardMeteo` componente: A weather measure over the night (v82 `CardMeteo`): name, number, an hour per bar in the outcome's fixed colours, a note, the peak and the pill. Desktop, phone and the phone's compact tile that opens; `mancante` is the dashed box of a forecast that did not come. The Weather adds the ring and tag of a measure on the chart, the bars that fix the card to an hour and its \u00d7.
- `CellaMeteo` tipo: An hour's bar: its height in percent and its outcome; `null` outside the dark or unknown. The Weather's cards also dim it (`op`), point it (`on`) and fix the card to it (`click`).
- `ParoleDellAvviso` tipo: The words of a missing state the page writes itself (the Weather's jet estimate).
- `StatoMeteo` tipo: Where the measure is not there, and why (v79 `CardMeteo`, `stato`).
- `chiaveDi` funzione: Text key stem of a missing state: its words joined by hyphens.
- `ferma` funzione: Stops a click inside the card from following the link and from reaching the card.
- `tintaDellaBarretta` funzione: A bar's fill: hatched when the hour is unknown, off without a verdict, else the verdict's ink.

## frontend/src/componenti/Carta.tsx

- `Carta` componente: The bento card (v58 `Carta`): ground, corners, grid columns, and an entrance that starts when the card reaches the screen, once. Without `ritardo` there is no entrance.

## frontend/src/componenti/Filtri.tsx

- `Filtri` componente: The criteria (v76 `Filtri`) in three parts: `bottone` opens them, `togli` clears them, `corpo` holds search field and groups. Which options combine is the page's, not this.
- `GruppoFiltri` tipo: A group of criteria: its name and its options, as PillolaScelta takes them.

## frontend/src/componenti/Finestra.tsx

- `DENTRO` costante: CSS selector of the controls a keyboard can reach inside a window.
- `Finestra` componente: A window above the page (v58 `Finestra`): title, x, body, actions in `al-finestra__gesti`. Esc, the x or a click on the veil close it; the focus goes in on opening, turns inside, and goes back where it was on closing. On the phone it is a sheet from the bottom, by the sheet alone.
- `Larghezza` tipo: A dialog panel's width: narrow, medium, wide, or the whole screen.
- `PANNELLI` costante: The sheet dresses only narrow and full screen; medium and wide keep the panel's own measure.
- `trattieni` funzione: Tab turns among the window's controls and never slips behind the veil.
- `useApertura` funzione: A window's panel: the focus goes in on opening and back on closing; Esc closes it.

## frontend/src/componenti/IconaATratto.tsx

- `IconaATratto` componente: A line icon from one SVG path: the stroke takes the text colour, the shape is aria-hidden.

## frontend/src/componenti/Luna.tsx

- `Luna` componente: The Moon (v76 `Luna`): phase disc, and beside it title and line when given. The lit side comes from the app (`lit_side`), so the southern hemisphere draws right too.

## frontend/src/componenti/Modulo.tsx

- `BloccoDelModulo` componente: Un blocco del Modulo col titolo e il riassunto ("3 di 4 scritti"). Sul telefono si piega: aperto il primo, gli altri si aprono toccando il titolo; sul desktop restano aperti (tavola `blocco`).
- `CalcolatoDelModulo` componente: Un valore che il Modulo non chiede: lo calcola il backend; senza i dati, cosa manca.
- `CampoDelModulo` componente: Un campo del Modulo: l'etichetta col suo controllo; `largo` prende la riga intera. `origine`: "dai file", "inserito" o "calcolato" accanto all'etichetta.
- `Modulo` componente: Il **Modulo** della consegna (v82 `componenti/Modulo`): titolo, i campi, l'errore, Salva e Annulla col perche' accanto quando Salva e' spento. `dentro` e' quello aperto in una carta, con l'anello nell'accento; senza, quello in testa alla pagina. Sul telefono la riga dei bottoni resta attaccata al fondo mentre si scorre. `blocchi`: i figli sono gia' `BloccoDelModulo` (nome e modello, dati tecnici); senza, un blocco solo senza titolo. `elimina` sta in fondo, sotto i bottoni. Un modulo nuovo sceglie prima il tipo a tasselli (`tipi`), poi lo dice con "Cambia" (`tipo`).
- `RigaDelModulo` tipo: A warning line under the blocks (`m.righe`), also the line atop the search results.
- `TendinaDelModulo` componente: La tendina del Modulo, con la freccia della consegna.
- `TestoDelModulo` componente: Il campo di testo del Modulo.
- `TipoDelModulo` tipo: A kind of a new form: its word and its icon's path (`m.tipi`, `m.tipo`).

## frontend/src/componenti/Pagina.tsx

- `Pagina` componente: A ported page inside the v76 frame: the sheet's tokens (`Tema`) and the format for its `[data-formato]` rules. The column is the frame's (desktop `colonna-1`, phone `colonna-3`): no box of its own, the cards sit in the frame's gap.

## frontend/src/componenti/Pillola.tsx

- `DIMENSIONI` costante: Extra class of a pill for each size; the medium one has none.
- `Dimensione` tipo: A pill's size, from medium down to the micro one inside dense rows.
- `Esito` tipo: The outcome as the app sends it: 0 good, 1 uncertain, 2 not suitable, or the delivery's word.
- `Pillola` componente: The outcome with colour, sign and word (v58 `Pillola`): it shows, never judges. `forma="segno"` is the round alone, aria-hidden, beside a text that already says it.
- `TONI` costante: Tone of a pill for each way an outcome is written: index, Italian word, or state.
- `Tono` tipo: The pill's look, one per outcome family: the many spellings of Esito fold into these.
- `VESTI` costante: Signs from the delivery's tema.js (SEGNI); neutral, warning and off carry only the given text. The round of an uncertain outcome is the warning one; neutral and off have no round class.

## frontend/src/componenti/PillolaScelta.tsx

- `FONDI` costante: Extra class of a choice for the background it sits on.
- `FORME` costante: Classes stay literal in these maps; className={`${...}`} below only lets the sheet guard read it.
- `FormaScelta` tipo: How a choice is drawn: pills, segmented bar, tabs, ticks, answer cards, or a switch.
- `OpzioneScelta` tipo: One option of a choice control as the caller fills it: word, chosen, click, extras per form.
- `PillolaScelta` componente: The choices (v58 `PillolaScelta`): pills, segmented, tabs, ticks, answers, switch. The roles follow the form: pills pressed, segmented tabs selected, `ruolo="radio"` a radiogroup.
- `Tinta` componente: Colour dot of an option (a filter's tint), and its line sample when asked.
- `Voce` tipo: An option prepared by `voce`: ARIA chosen and disabled strings plus its guarded click.
- `voce` funzione: An option ready to draw: chosen and disabled as ARIA strings, and its click (none if disabled).

## frontend/src/componenti/Quartili.tsx

- `Quartili` componente: La misura di molti frame su una riga (tavola v76, `componenti/Quartili.dc.html`): traccia, banda dal primo al terzo quartile, segno della mediana. Le posizioni arrivano in %; colori e misure stanno nel foglio.

## frontend/src/componenti/Ripresa.tsx

- `Ripresa` componente: The night's shooting with the Moon (v76 `Ripresa`): sign and words. `segno` is the small form beside a pill; `riga` the line under a big number. The sign takes the text colour, never the accent: shape and word say the kind.
- `TIPO_RIPRESA` costante: The kind the backend writes (`vocab.filters.shooting`) as the sign's type.
- `TipoRipresa` tipo: What the night allows with the Moon: broadband, only narrowband, or broadband then narrowband.

## frontend/src/componenti/SceltaTema.tsx

- `MISURE` costante: SceltaTema.dc.html `L`: the layout per format
- `NOMI_ACCENTO` costante: Text key of each accent colour of the theme.
- `NOMI_MODO` costante: Text key of each theme mode: light, dark, automatic.
- `SceltaTema` componente: **SceltaTema** (v82 component): the mode and the five accents, each accent with its swatch in the mode worn now (`useTema`). The swatch wears the sheet's tokens under its own `data-accento`. - **Automatico** follows the home site's sunset and sunrise: without a site (`sito` null) it is off and the note says why; chosen, the note names the site.

## frontend/src/componenti/Scheletro.tsx

- `Blocco` componente: One grey skeleton block with its height, width, flex and corner radius.
- `BloccoScheletro` tipo: A grey block; a circle is `{ h, w, r: "50%", flex: "none" }`.
- `CartaScheletro` tipo: One loading card: its grid column, height, padding and the blocks inside it.
- `Figlio` componente: Inside a group: a word, a block, or a stack of blocks (the delivery goes no deeper).
- `GruppoScheletro` tipo: Blocks side by side (`riga`), stacked (`colonna`) or on a grid (`griglia` with `figli`).
- `PRIMA` costante: Default skeleton when the page passes none: one card with a title bar and a body.
- `Pezzo` componente: A piece of a skeleton card: a word, a block, or a row, column or grid of pieces.
- `PezzoScheletro` tipo: A string is a real word shown while loading (a section title).
- `PilaScheletro` tipo: Cards piled in the same column.
- `Scheletro` componente: The loading skeleton, card by card (v58 `Scheletro`): the page passes the shape of what is coming. It says "Caricamento" to who listens; the blocks are only seen.
- `figliDi` funzione: The pieces inside a skeleton group, whether laid as a row, a column or plain children.
- `gruppo` funzione: Whether a skeleton piece is a group of pieces rather than a word or a single block.

## frontend/src/componenti/Striscia.tsx

- `CellaStriscia` tipo: One hour of the night's spark line: height in %, and the outcome; null outside the dark.
- `NotteStriscia` tipo: A night of the strip, written by the app; the keys are the delivery's.
- `Striscia` componente: The strip of nights (v76 `Striscia`, without the header): one tab per night, the chosen one ringed and brought into view when it changes.

## frontend/src/componenti/Tema.tsx

- `ACCENTI` costante: The five accent colours of the theme.
- `Accento` tipo: The five accents of the v58 sheet (`data-accento`); the sheet's default is amber.
- `Contesto` costante: The theme in force where a component sits, as the nearest Tema set it.
- `Formato` tipo: Desktop or phone: the delivery's components take it as a parameter, never guess it.
- `Modo` tipo: The two modes of the v58 sheet (`data-modo`).
- `ModoScelto` tipo: What the user picks: a mode, or Automatico, which wears the one the API says is in force.
- `PARTENZA` costante: Theme worn before any choice and in place of an unknown one: dark, amber.
- `SCELTE` costante: The theme modes a user can save: dark, light, automatic.
- `Salvata` costante: The user's saved choice (Impostazioni, Tema): what a `Tema` without props wears.
- `Scelta` tipo: What the user saved: Automatico stays itself, unlike the `Veste` worn.
- `Tema` componente: The wrapper of a v58 page: the sheet's tokens hang from `data-modo` / `data-accento`, and its :root is the old sheet's while both live together (step 33). No box of its own.
- `Veste` tipo: The theme actually worn: a resolved mode (never Automatico) and an accent.
- `VesteSalvata` componente: The saved mode and accent, for every `Tema` below that does not name its own.
- `sceltaDa` funzione: The saved values; an unknown one stays the sheet's default.
- `useTema` funzione: Mode and accent of the nearest `Tema`; dark and amber without one.
- `vesteDa` funzione: The saved values as the `Veste` worn. Automatico wears `ora`, the mode in force from the API (`theme_now`), and scuro while it is not known (board v82).

## frontend/src/componenti/disegno.ts

- `TRATTEGGIO` costante: The hatch of a bar that is off (board `hatch(t.sparkOff)`).
- `VIA` costante: Starts the grow-in the sheet keeps paused, once the card is on screen.
- `pc` funzione: Dove sta x sul disegno, in % della larghezza.
- `puntoDellaLinea` funzione: One step of an SVG line: on from the last point, or a new start where the line breaks.
- `tratteggio` funzione: The board's hatch (`hatch()`) in one tint: what is missing or still to come.

## frontend/src/componenti/esito.ts

- `ESITO` costante: The outcome's index on the board: 0 good, 1 uncertain, 2 not suitable.
- `EsitoNotte` tipo: A night's outcome in the calendar: 0 good, 1 uncertain, 2 not suitable, -1 no weather.
- `Livello` tipo: A verdict as the API writes it: good, uncertain, not suitable.
- `PAROLA` costante: Text key of each outcome.
- `SEGNO` costante: Sign of each outcome, from the delivery's tema.js (SEGNI); "?" for no weather.
- `TINTA` costante: Background and ink of each outcome.

## frontend/src/componenti/formato.ts

- `SOTTO_PX` costante: the delivery's switch (tema.js `telefono`): under 700 px the phone form
- `campata` funzione: Grid columns or nothing: a bare whole number spans that many, anything else stays as written; empty or missing gives undefined.
- `misura` funzione: A CSS length or nothing: a bare number, decimals too, becomes pixels; empty or missing gives undefined.
- `useFormato` funzione: Desktop or phone, as the delivery picks it: `?formato=` first, else the window's width.

## frontend/src/componenti/gesto.ts

- `gesto` funzione: A click on a delivery `<a href="#">`: no navigation, then the action if there is one.

## frontend/src/componenti/testoInAttesa.ts

- `useTestoInAttesa` funzione: A typed text read after a pause: the saved one comes back, unless newer keys still wait.

## frontend/src/contiDelSetup.ts

- `CAMPI_DETTI` costante: the fields a number can lack, with their article; any other one is "un dato"
- `Conto` tipo: One row of "Dati del setup": the value with its line, the verdict pill, or what is missing.
- `GRADI` funzione: a field of view as width by height in degrees
- `Manca` tipo: What keeps a rig number from being computed: a missing piece, or a field of one.
- `PX` funzione: a sampling in arcseconds per pixel, two decimals
- `Riga` tipo: A Conto before its key and label are added: value, subline, verdict pill.
- `SCARTO` funzione: a backfocus difference in mm with its sign
- `backfocus` funzione: backfocus row: train length against required, verdict exact, in tolerance, short or long
- `campionamento` funzione: sampling row: arcsec per pixel, with sky scale and the seeing range it suits
- `campo` funzione: field-of-view row: sensor field in degrees, with the field measured on sky
- `carico` funzione: mount-load row: percent of payload used, pill says if within capacity
- `contiDelSetup` funzione: Le righe di "Dati del setup", nell'ordine della tavola: ognuna col suo valore, o con cio' che le manca. I numeri arrivano gia' fatti (`numbers`); qui si scrivono.
- `copertura` funzione: coverage row: sensor diagonal against image circle, pill says if it covers
- `guida` funzione: guide-scale row: guider arcsec per pixel, OAG or guide scope, in or out of range
- `mancanza` funzione: "manca il pixel della camera", "manca la montatura": il campo, poi di chi (tavola `conti`).
- `riga` funzione: one setup-figures row from value, subline and optional verdict pill

## frontend/src/costellazioni.ts

- `COSTELLAZIONI` costante: Il nome di una costellazione a partire dalla sua sigla IAU: il **nome latino ufficiale**, uguale in ogni lingua e mai tradotto (Marco, 27/9/2026) -- e' quello dei cataloghi, e vale per tutti. Fonte: la tabella delle 88 costellazioni dell'IAU, https://www.iau.org/IAU/IAU/Astronomy-FAQs/Constellations.aspx (letta il 27/9/2026). Piu' `Se1` e `Se2`, le due parti di Serpens che il catalogo usa accanto a `Ser` (guida di OpenNGC, `NGC_guide.txt`: Serpens Caput e Serpens Cauda). Che ogni sigla del catalogo abbia il suo nome lo prova `frontend/tests/costellazioni.test.ts`, contro il catalogo impacchettato.
- `costellazione` funzione: Il nome della costellazione, o la sigla stessa se non la conosce: meglio la sigla che niente.
- `inOrdineDiNome` funzione: Le sigle in ordine di **nome**, che e' come si leggono e si cercano a schermo: in ordine di sigla "CVn" verrebbe dopo "Cep", e Canes Venatici dopo Cepheus.

## frontend/src/dati.ts

- `FRESCHI_MS` costante: Quanto un dato letto resta buono: una pagina riaperta entro questo tempo non lo richiede. Chi scrive dall'app invalida cio' che ha cambiato, e la fine di ogni corsa del lavoro di sottofondo invalida cio' che la corsa riscrive (`useFineDelLavoro`). Resta cio' che cambia da fuori, un'altra scheda o un altro dispositivo: lo stesso minuto del battito da fermo dello stato.
- `PER_VOLTA` costante: Rows a list asks at a time (tavole: Archivio "Mostra altri 20", Notti "Carica altre", Scansioni)
- `nuoviDati` funzione: La casa dei dati che arrivano dall'API: l'app ne ha una, ogni prova la sua con le stesse regole.

## frontend/src/disegnoDelTreno.ts

- `ALTO` costante: train roles whose label always goes above the drawing
- `Asse` tipo: The 3D axis a cylinder runs along: x the train, y up (a Newtonian's focuser side).
- `C` costante: isometric projection factor for x and z, 1/sqrt(2)
- `CameraDellOag` tipo: Where the guide camera sits on the OAG's prism, sideways on a Newtonian; null without OAG.
- `Disegno` tipo: The finished train drawing: viewBox, axis, pieces back to front, labels, legend, width.
- `E` costante: mm between two pieces, along the axis
- `Etichetta` tipo: A piece's name pill: above or below, its number, position and leader line to the piece.
- `Gruppo` tipo: One drawn piece: its paths, depth for the drawing order, and bounding box.
- `N` costante: segments in a full circle of the drawn cylinders
- `Ottica` tipo: The drawn optics' sizes (length, radius, dew shield, focus point) and design flags.
- `P` funzione: projects a 3D point in train mm to the isometric 2D drawing
- `PI` costante: pi, short for the drawing formulas
- `PILLOLA_PX` funzione: La pillola larga quanto il nome, in unita' del disegno; sul telefono il solo numero.
- `Pezzo` tipo: Uno strumento del treno con i campi della scheda che il disegno legge; `null` se non scritti.
- `Punto` tipo: A 2D point of the isometric drawing, or a (y, z) offset from the axis.
- `Q` costante: isometric factor of the screen's vertical coordinate, applied to (x + 2y - z): 1/sqrt(6)
- `Quaderno` classe: Il quaderno del disegno: gruppi, tratti e ingombri, come le funzioni della tavola.
- `Quaderno.add` metodo: appends one SVG path to the open group
- `Quaderno.anello` metodo: the projected circle of radius r across the axis at `s`, N segments
- `Quaderno.arco` metodo: the visible half of a ring on the surface: its normal looks at the viewer, d = (-1, 1, 1)
- `Quaderno.bb` metodo: grows the whole drawing's box and the open group's box to hold the points
- `Quaderno.box` metodo: a box from a corner by its three sizes: the three faces the viewer sees, filled
- `Quaderno.cyl` metodo: a cylinder from s0 for len: filled outline of both ends, plus the end ring that shows
- `Quaderno.faccia` metodo: a faint closed ring on a face, as a lens or a front cell
- `Quaderno.grp` metodo: opens a new piece's group, where later shapes go; its 3D centre only sets the drawing depth
- `Quaderno.pt` metodo: projects a point at `s` along the axis, offset (a, b) around the centre `c`
- `Ruolo` tipo: A piece's place in the optical train: sets how it is drawn and where its label goes.
- `Tratto` tipo: One SVG path of a piece: filled (hides what is behind) or a line, with its opacity.
- `Treno` tipo: A rig's pieces by slot: optics, focuser, reducer, OAG, spacers, wheel, cameras, guide scope.
- `Voce` tipo: A piece behind the optics with its drawn length, radius, kind and sideways offset.
- `disegnoDelTreno` funzione: Il disegno del treno. `larghezzaPx` e' quella misurata del riquadro (tavola `trW`): le pillole si spingono di lato in pixel veri; senza misura vale 800 (330 sul telefono).
- `entrano` funzione: names that don't fit in a row push the first pill out of the box on the left (Marco, 14/11)
- `esploso` funzione: the train in exploded view, along the axis; a Newtonian's goes up from its focuser
- `etichette` funzione: name pills of the drawn pieces, above and below, spread apart, with leader lines and legend
- `inviluppo` funzione: convex hull of the points (monotone chain)
- `ottica` funzione: optics, from the back to the front; unknown design draws as a refractor (board default)
- `pezziDelTreno` funzione: Gli strumenti nell'ordine dei numeri (tavola `pezziTreno`, 446).
- `sopra` funzione: focuser, guide scope on top with its camera, or the guide camera on the OAG's prism
- `spingi` funzione: labels side by side, never touching: pushed right, then back left from the drawing's edge
- `tracciato` funzione: SVG path through the points, closed on request
- `voci` funzione: pieces behind the optics in train order (reducer, OAG, spacers, wheel, camera) with drawn size

## frontend/src/disegnoDellaLuna.ts

- `RAGGIO` costante: Il raggio del disco nel suo `viewBox`, che e' `-12 -12 24 24` come nel foglio.
- `ZENIT_DEG` costante: Lo zenit, il bordo alto dei grafici dell'altezza della Luna.
- `quotaSulloZenit` funzione: L'altezza in centesimi dello zenit; sotto l'orizzonte `-1`, che i grafici posano sul fondo.
- `tracciatoDellaLuna` funzione: Il tracciato della parte illuminata, o `null` quando non c'e' niente da illuminare. Due archi: il bordo del disco, e il **terminatore**, che e' una mezza ellisse la cui larghezza viene dalla frazione illuminata -- piatta al quarto, larga come il disco alla piena. **Da che parte sta il lembo illuminato lo dice il backend** (`lit_side`), che conosce la fase **e** l'emisfero: una crescente e' illuminata a destra da noi e a sinistra in Australia.

## frontend/src/i18n/en-archivio.ts

- `enArchivio` costante: The **Archive** page texts (board v78): what you have imaged, as cards or as a list. A translation, not a source. Own file for the same reason as the Nights: `en.ts` is at the line ceiling, split by area.

## frontend/src/i18n/en-attrezzatura.ts

- `enAttrezzatura` costante: I testi inglesi della pagina **Attrezzatura**: una **traduzione**, non una sorgente. Si scrive in `it-attrezzatura.ts` e si porta qui, con le stesse chiavi e gli stessi segnaposto. In inglese la pagina si chiama *Equipment*, come la voce della barra (`nav.gear`), mentre *rig*, *instrument* e *frames* restano le parole gia' scelte in `en.ts`.

## frontend/src/i18n/en-componenti.ts

- `enComponenti` costante: The texts of the v58 **components** (`src/componenti/`): the words a component writes by itself when its caller passes none. Outcomes as in the glossary and the Weather page.

## frontend/src/i18n/en-dashboard.ts

- `enDashboard` costante: The Dashboard's texts in English, from board v79 and the vocabulary of `docs/domini/meteo.md`.

## frontend/src/i18n/en-guscio.ts

- `enGuscio` costante: I testi del **guscio**: il nome dell'app e le voci della barra. File suo perche' non appartengono a nessuna pagina: vivono in `Layout.tsx`, che le pagine le contiene. Toglierle da `en.ts` gli ha dato aria -- ogni file di testi nuovo gli costa due righe, e il tetto e' vicino -- ma il tetto non era sfondato: e' un riordino, non una riparazione. Le voci ci sono **tutte**, anche quelle delle pagine che non esistono ancora: la barra ne mostra solo quelle nate (`docs/domini/navigazione.md`).

## frontend/src/i18n/en-impostazioni.ts

- `enImpostazioni` costante: Settings texts.

## frontend/src/i18n/en-letture.ts

- `enLetture` costante: Texts of **Settings > Scans** (board v82, `SezioneServizi`): past scans, what went in, what was left out and why. Its own file because most of them are **translations of codes** sent by the backend (`GET /scans`).

## frontend/src/i18n/en-meteo.ts

- `enMeteo` costante: I testi inglesi della pagina **Meteo**: una **traduzione**, non una sorgente. Si scrive in `it-meteo.ts` e si porta qui, con le stesse chiavi e gli stessi segnaposto.

## frontend/src/i18n/en-misure.ts

- `enMisure` costante: I testi inglesi di **Tutto della notte** e delle misure dei frame: una **traduzione**, non una sorgente. Si scrive in `it-misure.ts` e si porta qui, con le stesse chiavi e gli stessi segnaposto.

## frontend/src/i18n/en-notti.ts

- `enNotti` costante: I testi inglesi della pagina **Notti**: una **traduzione**, non una sorgente. Si scrive in `it-notti.ts` e si porta qui, con le stesse chiavi e gli stessi segnaposto.

## frontend/src/i18n/en-oggetto.ts

- `enOggetto` costante: The texts of the **object window** (Archive): a translation, not a source. It is written in `it-oggetto.ts` and brought here, with the same keys and the same placeholders.

## frontend/src/i18n/en-planner.ts

- `enPlanner` costante: The English texts of the **Planner** page: a translation of `it-planner.ts`, same keys.

## frontend/src/i18n/en-progetti.ts

- `enProgetti` costante: The English texts of the **Projects** page: a translation of `it-progetti.ts`, same keys.

## frontend/src/i18n/en-selezione.ts

- `enSelezione` costante: I testi inglesi della **Selezione dei frame**: una traduzione di `it-selezione.ts`, stesse chiavi. \u00abscartate\u00bb e' il nome di una cartella su disco: resta cosi' anche in inglese.

## frontend/src/i18n/en-sito.ts

- `enSito` costante: I testi di **un sito**: i campi, la ricerca del posto, le coordinate. File suo perche' li usano in due -- il primo avvio, dove il sito nasce, e le Impostazioni, dove si corregge. Erano sotto `wizard.site.*`, che sulla pagina delle Impostazioni sarebbe stato un nome che mente.

## frontend/src/i18n/en-solver.ts

- `enSolver` costante: I testi del **riconoscitore**: cosa cambia senza, dove si prende, e dove dirgli che sta. File suo perche' li usano in due -- il primo avvio, che li mostra **solo** a chi ASTAP non ce l'ha, e la sezione *Il riconoscitore* delle Impostazioni, dove si guarda e si corregge sempre. Erano sotto `wizard.solver.*`, che fuori dal primo avvio sarebbe stato un nome che mente.

## frontend/src/i18n/en-stanotte.ts

- `enStanotte` costante: The sidebar foot: where you observe from, and what the Moon is doing.

## frontend/src/i18n/en-telaio.ts

- `enTelaio` costante: The **v76 frame**'s texts, translated from `it-telaio.ts`.

## frontend/src/i18n/en-wizard.ts

- `enWizard` costante: I testi del **primo avvio**, inglesi. Stanno in un file loro perche' sono un terzo di tutto il dizionario: il primo avvio e' la schermata che parla di piu' -- ogni passo dice cosa chiede e perche' -- e chi va a correggere una di quelle frasi non deve scorrere i testi di tutte le altre pagine per trovarla.

## frontend/src/i18n/en.ts

- `en` costante: English dictionary: every page's texts merged into one key-to-text map

## frontend/src/i18n/index.ts

- `ARTICOLO_ELISO` costante: Articolo davanti a un numero che si legge con vocale (otto, undici, uno, ottanta): 110 e 1.000 no.
- `Asse` tipo: L'asse su cui si sta leggendo: decide quali lettere hanno senso.
- `CARICA` costante: loader of each language's dictionary; English is fetched as a separate chunk
- `Chiave` tipo: A text key of the Italian source dictionary: `t` takes only these, so a typo does not compile.
- `DIZIONARI` costante: Only the source ships in the first download: a language arrives when chosen (caricaLingua).
- `MENO` costante: Il meno vero (U+2212), come la tavola (`AL.virg`): il trattino e' piu' corto della cifra.
- `POSA_MINIMA_S` costante: Under a twentieth of an hour the Ore di posa are not written (board `posaOre`, 0,05 h).
- `SPAZIO_SOTTILE` costante: Spazio sottile non separabile (U+202F): la cifra non va a capo a meta'.
- `VERSI` costante: Le lettere che questo lato **accetta**, un asse per volta: la `O` dell'italiano e la `W` dell'inglese stanno insieme perche' chi compila non sa in che lingua gli e' stata proposta la casella, e rifiutare "45 W" a un italiano vorrebbe dire rifiutare cio' che ogni catalogo del mondo scrive cosi'. **Divise per asse, e non tutte in un mucchio**: `"45 W"` scritto nella latitudine, letto da una tabella sola, diventava 45 gradi **sud** -- un numero giusto su un emisfero che nessuno aveva chiesto, salvato senza una parola. Una lettera dell'altro asse adesso non e' un numero.
- `alPiu` funzione: Un numero con `d` decimali, che cadono solo se sono tutti zero: `4,40`, `5,6`, `55`. I conti del setup (tavola Attrezzatura v82, `VG`).
- `annoIso` funzione: The parts of an ISO date or instant, read from the string as `oraDelSito()` does. `2026-09-16...` -> `2026`.
- `caricaLingua` funzione: Scarica i testi di una lingua, una volta sola; una che l'app non ha resta la sorgente. L'App la aspetta prima di montare le pagine: finche' non arriva, `t()` scrive la sorgente.
- `cielo` funzione: Un punto del cielo come si legge accanto a un gruppo: `RA 98 Dec 4,9`, al decimo di grado. Dove puntava la montatura, o il centro di un mosaico, si riconosce a colpo d'occhio: non si misura.
- `cieloOre` funzione: Un punto del cielo come lo scrive la tavola del Planner (`sky.pointHm`): ore e minuti, gradi e primi, al minuto arrotondato (21h 11,8m e' 21h 12m). Il segno della declinazione c'e' sempre.
- `cieloSecondi` funzione: Il centro di un'inquadratura come lo prendono N.I.N.A. e ASIAIR (tavola Planner v84 `hms`, `dms`): ore, minuti e secondi; gradi, primi e secondi, il segno sempre.
- `coordinataDa` funzione: Una coordinata **scritta a mano**, riletta come numero: l'inverso di `coordinate`. Esiste perche' `Number("46,4843")` e' `NaN`, e l'app scrive la virgola mentre chi copia da un catalogo scrive il punto: accetta tutti e due, e il meno vero come il trattino. Accetta anche la lettera del verso -- `46,4843 N`, come il disegno la mostra e come `coordinate` la scrive -- cosi' cio' che si legge a schermo si puo' riscrivere nel campo senza tradurlo. **La lettera comanda sul segno**: "45 S" e' sud, e "-45 S" pure, perche' due modi di dire la stessa cosa non fanno un nord. Cio' che non e' un numero resta `NaN`, compreso il campo vuoto: `Number("")` fa zero, e zero-zero e' un punto nel Golfo di Guinea.
- `coordinate` funzione: Le coordinate di un posto, come si leggono accanto al suo nome: `46,4843 N - 12,0561 E`. Il verso si scrive con la lettera e non col segno meno: una latitudine negativa e' l'emisfero sud, e "-33,86" chiede a chi legge di saperlo. Quattro decimali, che a queste latitudini sono una decina di metri: piu' di cosi' finge una precisione che il posto non ha, e meno non distingue due siti di osservazione vicini. Sta qui e non nella pagina del sito perche' e' formattazione di numeri, come `numero` e `ore`, e la vorra' anche chi mostrera' il sito nella barra.
- `dataLunga` funzione: Il titolo di una notte (tavola v76): *Domenica 20 settembre 2026*, l'iniziale maiuscola.
- `dateLette` funzione: Le date che la ricerca ha letto, unite come la lingua unisce: *5 giugno e 6 maggio*, *maggio 2024*. Anno e giorno mancano dove chi cercava non li ha scritti.
- `decimali` funzione: Un numero con `d` decimali fissi, all'italiana: `0,45`. Le misure dei frame (tavola v76, `ALsoglie.num`).
- `dueCifre` funzione: A whole number with two digits, as minutes, months and days are written: `05`.
- `durata` funzione: Quanto e' durata una cosa, come si legge: `4 s`, `2 min 14 s`, `1 h 12 min`. Non e' `oreEMinuti()`, che serve alle **ore di integrazione**: una lettura dura secondi, e "0 h" direbbe che non e' successo niente. **L'unita' piu' piccola cade quando quella grande e' abbastanza grande**: sotto il minuto i secondi sono tutto; sopra il minuto dicono ancora se vale la pena aspettare la prossima; sopra l'ora sono rumore. E un resto **zero non si scrive**: "2 min 0 s" non aggiunge niente a "2 min". Un tempo **vero** sotto il secondo non si scrive zero, come in `oreEMinuti()`: una cartella piccola si legge in decimi, e "0 s" e' cio' che scriverebbe una corsa mai partita. Lo zero vero resta zero. `undefined` per una durata che non c'e' -- una corsa ancora aperta -- cosi' chi chiama mostra il suo "sta leggendo" invece di uno zero che direbbe "finita in un istante".
- `elisione` funzione: "al 83%" -> "all'83%", "il 8 dicembre" -> "l'8 dicembre": la chiave non sa il numero.
- `estremi` funzione: Due notti diverse come estremi, il comune detto una volta: *16* e *27 settembre 2026*, *30 aprile* e *2 maggio 2024*. Le parti a mano: l'ICU scrive *02 maggio* in un intervallo.
- `eufonica` funzione: "a agosto" -> "ad agosto": la chiave non sa il mese che riceve. Solo i mesi: un nome di strumento o di sito si scrive com'e'.
- `fa` funzione: Quanto tempo fa, come lo dice la lingua: *2 ore fa*, *ieri*. L'eta' di un istante la sa solo chi guarda, adesso: il backend non puo' mandarla scritta.
- `formatta` funzione: Un numero per lo schermo. In italiano virgola decimale, meno vero e migliaia staccate solo da 10 000 in su: 1,8 \u00B7 1366 \u00B7 10 000 (glossario). L'inglese resta come lo scrive `Intl`.
- `giorno` funzione: Il giorno di un **istante**, nel fuso di chi guarda. Non e' `notte()`: quella formatta una **data** gia' data, e la legge in UTC apposta. Qui arriva un istante UTC -- quando una cosa e' stata fatta -- e il giorno giusto e' quello dell'orologio di chi l'ha fatta: una cartella aggiunta all'una di notte, letta in UTC, si racconterebbe col giorno prima.
- `giornoBreve` funzione: Il giorno di un istante col mese per esteso e senza anno, nel fuso di chi guarda come `giorno()`: *30 settembre*. E' la forma della previsione nel Meteo e nella Dashboard.
- `giornoDelMese` funzione: Il giorno col mese, senza il giorno della settimana: *4 gennaio*.
- `giornoDellaSettimana` funzione: Che giorno della settimana era quella notte: *sabato*, *venerdi'*. In UTC come `notte`, o a ovest di Greenwich uscirebbe il nome del giorno prima.
- `giornoEMese` funzione: Il giorno di una notte col mese, come lo scrive la Dashboard: *sabato 19 settembre*. In UTC come `notte`, per la stessa ragione.
- `giornoENumero` funzione: Il giorno di una notte col suo numero, come la chiama il Meteo: *sabato 3*, o breve *sab 3*. In UTC come `notte`, per la stessa ragione.
- `giornoIso` funzione: `2026-09-16T...` -> `2026-09-16`.
- `giornoMeseAnno` funzione: Il giorno col mese e l'anno: *27 settembre 2026*; `breve`, *27 set 2026*.
- `gradi` funzione: Un angolo intero coi gradi attaccati: "47 gradi".
- `lingua` costante: La lingua di adesso: quella delle preferenze, scelta dall'App prima di montare le pagine.
- `linguaDa` funzione: the chosen language if the app has it, else the source language
- `maiuscola` funzione: La prima lettera maiuscola: un titolo che comincia con un giorno o un mese.
- `meseEAnno` funzione: Un mese col suo anno, da `YYYY-MM`: *settembre 2026*.
- `meseIso` funzione: `2026-09-16...` -> `2026-09`.
- `mesiBrevi` funzione: I dodici mesi in breve, senza punto: *gen*, *feb*.
- `mesiIniziali` funzione: Le iniziali dei mesi (tavola v80, `MC`): `G F M A ...` quando il grafico e' stretto.
- `mezzanotteUtc` funzione: Una data `YYYY-MM-DD` come istante: mezzanotte **UTC**, che e' il solo modo di rileggerla senza farla scivolare di un giorno. Chi la mostra tiene `timeZone: "UTC"` anche nel formato, o la riporterebbe nel fuso del browser dall'altra parte.
- `nessunaDurata` funzione: True when no frame says its time (glossario `integration_s`, `untimed`): zero seconds alone is a measure, "0 h"; only untimed frames with nothing summed leave the hours out.
- `nomeDelMese` funzione: Il nome di un mese, 1-12: *novembre*.
- `notte` funzione: La data di una notte, come si legge a schermo. Arriva `YYYY-MM-DD` gia' nel fuso del sito: e' una **data**, non un istante. Letta con `new Date(data)` diventa mezzanotte UTC, e mostrata nel fuso del browser scivola al giorno prima per chiunque stia a ovest di Greenwich -- in Arizona, o sul NAS di casa guardato dagli Stati Uniti. Quindi si legge **e si scrive in UTC**: il giorno esce identico a quello del database.
- `nottiPerMese` funzione: Le notti raggruppate per mese, come si leggono in un elenco lungo: il mese una volta, poi i giorni. In UTC come `notte`: sono date, non istanti. Nell'ordine in cui arrivano.
- `numero` funzione: Un conteggio come lo scrive la lingua di adesso (le migliaia, soprattutto).
- `numeroDelGiorno` funzione: `2026-09-16` -> 16, the day of the month.
- `numeroDelMese` funzione: `2026-09-16` -> 9, the month 1-12.
- `numeroNelCampo` funzione: Un numero dentro un campo da correggere: tutte le cifre, la virgola in italiano, il trattino che la tastiera scrive. `numero()` arrotonderebbe a tre decimali, e salvare toglierebbe cifre.
- `oraDelSito` funzione: L'ora di un istante **nel fuso del sito**, come `15:49`. Si legge dalla stringa, non da `Date`: l'ISO che arriva porta gia' l'ora del posto e il suo scarto, e passare da `Date` la rimostrerebbe nel fuso del browser -- cioe' sbagliata per chiunque guardi l'archivio da fuori casa. E' la stessa ragione per cui `notte()` legge in UTC.
- `orario` funzione: L'ora di un **istante**, nel fuso di chi guarda: `00:30`. Non e' `oraDelSito()`, e la differenza si vede a schermo: quella **taglia** la stringa perche' l'ISO delle effemeridi porta gia' l'ora del posto col suo scarto, mentre un istante scritto dal backend (`clock.now_iso`) e' in UTC -- tagliato, mostrerebbe l'ora di Greenwich a chiunque non ci abiti. Va **in coppia con `giorno()`**, che legge nello stesso fuso: uno locale e l'altro in UTC fanno una riga che nomina due momenti diversi.
- `oreEMinuti` funzione: Le ore di una notte come le scrive la tavola v76 (`tema.js`, `ore`): `2 h 18`, `45 min`, `< 6 min` sotto il decimo d'ora; "0 h" solo lo zero vero (#135).
- `oreOSenzaDurata` funzione: Frames' hours where one word fits, as the Archive: `oreEMinuti`, or "senza durata" (#141).
- `peso` funzione: Quanto pesano dei file, come la tavola della Selezione (`MB`): `52 MB`, `1,04 GB` da mille MB; multipli decimali (SI), come li scrivono i dischi. Un file vero non e' mai "0 MB".
- `singolare` funzione: La forma singolare, se il conto `n` e' 1 e la chiave ne ha una (`<chiave>.one`): la sceglie qui, una volta, invece che ogni pagina a mano. Il numero puo' arrivare gia' scritto per lo schermo, e 1 si scrive "1" in ogni lingua che l'app ha. Il suffisso `.one` vuol dire solo questo.
- `t` funzione: translated text of a key in the current language, placeholders filled, plural and elision applied
- `unDecimale` funzione: Un numero con un decimale fisso, all'italiana: `4,0`. Le ore di posa (tavola v76, `posaN`).
- `unite` funzione: Parti unite come la lingua unisce: *12:00-12:41 e 14:07-12:00*.
- `usaLingua` funzione: Sceglie la lingua dei testi; una che l'app non ha resta la sorgente. Chi la chiama rimonta le pagine (`App`, `key`): `t()` non e' reattivo.
- `valoreEUnita` funzione: Un valore gia' scritto con la sua unita': il percento attaccato ("40%", glossario), le altre staccate ("12 km/h").

## frontend/src/i18n/it-archivio.ts

- `itArchivio` costante: I testi della pagina **Archivio** (tavola v78): cosa hai ripreso, a carte o in elenco. File suo per la stessa ragione delle Notti: `it.ts` e' al tetto di righe, e si spezza per area.

## frontend/src/i18n/it-attrezzatura.ts

- `itAttrezzatura` costante: I testi della pagina **Attrezzatura**: i pezzi che possiedi, e quanto ti sono serviti. File suo per la stessa ragione delle altre pagine: `it.ts` e' al tetto di righe, e si spezza per area.

## frontend/src/i18n/it-componenti.ts

- `itComponenti` costante: I testi dei **componenti** della consegna v58 (`src/componenti/`): le parole che il componente scrive da se' quando chi lo usa non ne passa altre. Gli esiti sono quelli del glossario.

## frontend/src/i18n/it-dashboard.ts

- `itDashboard` costante: I testi della **Dashboard**, dalla tavola v79 e dal vocabolario di `docs/domini/meteo.md`.

## frontend/src/i18n/it-guscio.ts

- `itGuscio` costante: I testi del **guscio**: il nome dell'app e le voci della barra. File suo perche' non appartengono a nessuna pagina: vivono in `Layout.tsx`, che le pagine le contiene. Toglierle da `it.ts` gli ha dato aria -- ogni file di testi nuovo gli costa due righe, e il tetto e' vicino -- ma il tetto non era sfondato: e' un riordino, non una riparazione. Le voci ci sono **tutte**, anche quelle delle pagine che non esistono ancora: la barra ne mostra solo quelle nate (`docs/domini/navigazione.md`). `app.title` porta lo stesso valore in ogni lingua: e' il nome del prodotto, cioe' identita' che non si traduce. Vive nel dizionario lo stesso, perche' una sola regola -- ogni testo passa da `t()` -- e' piu' facile da tenere di una regola con un'eccezione.

## frontend/src/i18n/it-impostazioni.ts

- `itImpostazioni` costante: I testi di **Impostazioni**. File suo: `it.ts` e' al tetto di righe, e si spezza per area.

## frontend/src/i18n/it-letture.ts

- `itLetture` costante: I testi di **Impostazioni > Scansioni** (tavola v82, `SezioneServizi`): le scansioni passate, cosa e' entrato, cosa e' rimasto fuori e perche'. File suo perche' sono quasi tutti **traduzioni di codici** che il backend manda (`GET /scans`): chi va a correggerne uno non deve scorrere i testi di tutta la pagina.

## frontend/src/i18n/it-meteo.ts

- `itMeteo` costante: I testi della pagina **Meteo** (tavola v82): le prossime notti del sito predefinito, ora per ora. Vincolo non ovvio: un numero che il modello non da' si scrive con una parola, mai con un trattino ne' con uno zero -- zero nuvole e' un cielo sereno, non un dato che manca. Le unita' fuori dall'ASCII si scrivono col loro codice.

## frontend/src/i18n/it-misure.ts

- `itMisure` costante: I testi di **Tutto della notte** e delle misure dei frame, dalla tavola v76 (`componenti/Riepilogo.dc.html`, `componenti/MisureFrame.dc.html`). File suo: `it.ts` e' al tetto di righe, e si spezza per area.

## frontend/src/i18n/it-notti.ts

- `itNotti` costante: I testi della pagina **Notti**, dalla tavola v76 (`handoff/design/pagine/Notti.dc.html`). File suo: `it.ts` e' al tetto di righe, e si spezza per area.

## frontend/src/i18n/it-oggetto.ts

- `itOggetto` costante: I testi della **finestra dell'oggetto**, dalla tavola v76 (`componenti/Riepilogo.dc.html`, tipo `oggetto`). I pezzi comuni con la notte (setup, tessere del catalogo) stanno in `it-misure.ts`.

## frontend/src/i18n/it-planner.ts

- `itPlanner` costante: I testi della pagina **Planner**, Cielo profondo, dalla tavola v84 (`handoff/design/pagine/Planner.dc.html`, CieloCriteri, CieloLista, CieloNotte).

## frontend/src/i18n/it-progetti.ts

- `itProgetti` costante: I testi della pagina **Progetti**, dalla tavola v82 (`handoff/design/pagine/Progetti.dc.html`).

## frontend/src/i18n/it-selezione.ts

- `itSelezione` costante: I testi della **Selezione dei frame**, dalla tavola v82 (`Selezione dei frame.dc.html`) e dai sei casi che la tavola non dice, scelti da Marco l'1/12/2026 (errori dei file, cestino cambiato, soglia che tace coi valori uguali, archivio vuoto).

## frontend/src/i18n/it-sito.ts

- `itSito` costante: I testi di **un sito**: i campi, la ricerca del posto, le coordinate. File suo perche' li usano in due -- il primo avvio, dove il sito nasce, e le Impostazioni, dove si corregge. Erano sotto `wizard.site.*`, che sulla pagina delle Impostazioni sarebbe stato un nome che mente.

## frontend/src/i18n/it-solver.ts

- `itSolver` costante: I testi del **riconoscitore**: cosa cambia senza, dove si prende, e dove dirgli che sta. File suo perche' li usano in due -- il primo avvio, che li mostra **solo** a chi ASTAP non ce l'ha, e la sezione *Il riconoscitore* delle Impostazioni, dove si guarda e si corregge sempre. Erano sotto `wizard.solver.*`, che fuori dal primo avvio sarebbe stato un nome che mente.

## frontend/src/i18n/it-stanotte.ts

- `itStanotte` costante: I testi di **Stanotte** che le pagine condividono col telaio: il cielo del sito, la Luna, il meteo che manca (quelli della pastiglia v70 stanno in `it-telaio.ts`). File suo per la stessa ragione del primo avvio: `it.ts` e' al tetto di righe, e si spezza per area.

## frontend/src/i18n/it-telaio.ts

- `itTelaio` costante: I testi del **telaio v76** (`Layout.tsx`, `TelaioTelefono.tsx`, `Menu.tsx`, `Stanotte.tsx`, `PannelloDaConfermare.tsx`, `Scansiona.tsx`): le parole della tavola Telaio, Menu e DaConfermare, e le risposte di Marco del 10/11 (la riga della Luna, la scansione a riposo).

## frontend/src/i18n/it-wizard.ts

- `itWizard` costante: I testi del **primo avvio**, italiani. Stanno in un file loro perche' sono un terzo di tutto il dizionario: il primo avvio e' la schermata che parla di piu' -- ogni passo dice cosa chiede e perche' -- e chi va a correggere una di quelle frasi non deve scorrere i testi di tutte le altre pagine per trovarla.

## frontend/src/i18n/it.ts

- `it` costante: Italian source dictionary: every page's texts merged into one key-to-text map

## frontend/src/i18n/lingue.ts

- `LINGUA_SORGENTE` costante: La lingua in cui si scrive: i suoi valori sono la sorgente, le altre sono traduzioni.
- `LINGUE` costante: Le lingue attive dell'app, **in un posto solo**. La guardia delle traduzioni legge da qui: aggiungere una lingua e' cambiare questa riga e far girare il `traduttore`, non toccare N file sparsi. Si costruisce in italiano -- e' la lingua sorgente, quella che l'autore scrive -- e una pagina finita si traduce in un colpo. Le altre (de, fr, es) arrivano quando un utente le chiede: e' un giro del traduttore, non un progetto.
- `Lingua` tipo: The code of an active language of the app: "it" or "en".
- `NOMI_LINGUE` costante: Each language by its own name, the same in every language: who cannot read the current one still finds theirs (Impostazioni, Lingua).

## frontend/src/iconeDeiPezzi.ts

- `ICONE` costante: The piece icons of the Gear board v82 (`IC`), circles and boxes already expanded; stroke 1.5.
- `Icona` tipo: The name of a gear piece icon (optics, reducer, wheel, camera, mount, ...).

## frontend/src/main.tsx

- `dati` costante: La casa dei dati che arrivano dall'API: una sola, e le pagine ci chiedono dentro. Senza, ogni schermo si porterebbe il suo stato di caricamento e le sue copie -- e due parti della stessa pagina potrebbero mostrare due versioni dello stesso numero.
- `radice` costante: the page node the app mounts into

## frontend/src/memoriaDelBrowser.ts

- `lettoDalBrowser` funzione: What this browser remembers between visits (localStorage). A private window that refuses it reads nothing and forgets writes: the choice lasts until the page closes.
- `scrittoNelBrowser` funzione: Writes `valore` under `chiave`; null forgets it.

## frontend/src/misureDelSetup.ts

- `MISURE_DETTAGLIO` costante: Attrezzatura.dc.html `L` (210-213): the rig detail's measures per format
- `coppiaDelSetup` funzione: Optics and camera in full, "ottica non indicata" for the missing one (board `defC`).

## frontend/src/pagine.tsx

- `ALTRO_TELEFONO` costante: Il menu Altro del telefono, nell'ordine della tavola (Menu v76, `altro telefono`): non e' quello del desktop, e Da confermare ha la sua icona nella testa.
- `Archivio` funzione: Each page downloads when opened. Impostazioni stays: search reads its sections.
- `Attrezzatura` funzione: Gear page, loaded on first open
- `Confermare` funzione: "Da confermare" review page, loaded on first open
- `Dashboard` funzione: home dashboard page, loaded on first open
- `Meteo` funzione: weather page, loaded on first open
- `Notti` funzione: Nights page, loaded on first open
- `PAGINE` costante: every app page in shell order, with address, nav place and sections; shell and routes read it
- `Pagina` tipo: A page of the app's menu: address, name, place on desktop and phone, element, sections.
- `Planner` funzione: Planner page, loaded on first open
- `Posto` tipo: Dove sta la voce sul desktop: fra le pillole, nel menu Altro, o in un posto suo (la pillola Da confermare, l'ingranaggio).
- `Progetti` funzione: Projects page, loaded on first open
- `Selezione` funzione: frame selection page, loaded on first open
- `Sezione` tipo: Una sezione dentro una pagina: ha il suo indirizzo, come una pagina. Senza elemento non esiste: non e' una rotta e la navigazione a sezioni non la mostra.
- `paginaDi` funzione: La pagina a cui appartiene un indirizzo, **sezioni comprese**: la chiedono le rotte, il titolo del telefono e la voce accesa, e scritta tre volte divergerebbe.
- `pagineDi` funzione: Le pagine di un indirizzo dell'elenco, nell'ordine dato.
- `precaricaPagina` funzione: Scarica il file della pagina di un indirizzo, e della sua sezione, prima che si monti: l'App lo chiede mentre aspetta le impostazioni, invece che dopo.
- `sezioniAperte` funzione: Le sezioni di una pagina che esistono davvero, nell'ordine del contratto.

## frontend/src/pienoDelPasso.ts

- `usePienoDelPasso` funzione: Un passo dice al guscio che **ora ha un comando pieno suo** (aggiungi, verifica e salva): il guscio fa scendere a tenue quello che manda avanti, cosi' il pieno a schermo resta uno solo. Uscendo dal passo lo ritira. Fuori dal primo avvio nessuno ascolta, e non fa niente.

## frontend/src/pigra.ts

- `PaginaNonArrivata` classe: A page's file that did not arrive: `Pigre` tells it apart from a fault of the page itself.
- `PaginaNonArrivata.constructor` metodo: wraps the failed import's error as `cause`, named so it reads apart in the console
- `Pigra` tipo: a failed early download stays silent: the page asks again when it mounts, and Pigre tells it
- `pigra` funzione: Un componente che si scarica la prima volta che va a schermo (React.lazy, react.dev/reference/ react/lazy): il suo modulo esce dal primo caricamento. Chi lo monta sta sotto `Pigre`. Il modulo esporta per nome, e `lazy` vuole il `default`: qui lo si prende per nome, cosi' il modulo resta com'e' e un nome sbagliato non compila. `any` as React.lazy itself: a page's props are its own, never inferred from here

## frontend/src/preferenze.ts

- `DOPO_IL_CAMBIO_MS` costante: past the change by a breath, so the server's clock is past it too
- `SENZA_ORA_MS` costante: Round not written yet for a new site: ask again soon, the board's scuro meanwhile
- `useCambioDelTema` funzione: Automatico (tavola v82): the API says the mode in force and `until` when it changes; the settings are read again then. Mounted once, by the app.
- `usePreferenze` funzione: Le preferenze dell'utente, lette una volta: le chiede l'app all'avvio, per sapere se c'e' il primo avvio da fare, e le rilegge chi mostra una preferenza. Una lettura sola, sotto la stessa chiave, cosi' chi scrive aggiorna tutti insieme.

## frontend/src/radiceDati.ts

- `useRadiceDati` funzione: the data root the app sees inside the NAS container, null on a computer or while unknown

## frontend/src/ricercaVoci.ts

- `Gruppo` tipo: A group of results (objects, nights, gear, ...): title, icon, why, its first entries, total.
- `IMPOSTAZIONI` costante: Le voci delle Impostazioni che si cercano (tavola, `IMPV`), solo dove l'app ha la sezione.
- `PER_GRUPPO` costante: Cerca.dc.html:121 five per group, then "5 di N"
- `Perche` tipo: Why these nights matched: the dates read, the one object shot, or several objects.
- `Pezzo` tipo: A piece or filter you own found by the search; unknown hours arrive null, never zero.
- `SEGNI` costante: Cerca.dc.html:75 the group signs
- `Trovati` tipo: Answer of `GET /search`: objects, nights, gear and sites matching the text, and hints.
- `Voce` tipo: Una voce gia' pronta: cosa dice e quale pagina apre; un oggetto apre la sua finestra.
- `contoDi` funzione: Quante voci il gruppo mostra su quante ne ha: "2 di 7", o il numero solo se le mostra tutte.
- `gruppiDellArchivio` funzione: search groups from the archive's answer: objects, nights, gear, sites
- `gruppiDi` funzione: I gruppi con voci, nell'ordine della tavola; Progetti arriva con la sua pagina.
- `gruppo` funzione: a search results group: title, icon, first rows up to the cap, and the total found
- `percheDi` funzione: Perche' quelle notti: le date lette, l'oggetto ripreso, o piu' oggetti. Lo decide il backend.
- `piega` funzione: Senza accenti, minuscolo, solo lettere, cifre e `/`: "NGC 7000" e "ngc7000" si equivalgono.
- `prende` funzione: Come nella tavola (`prende`): il nome intero o una sua parola comincia col testo scritto. Pagine e voci delle Impostazioni si cercano qui perche' i loro nomi stanno solo nei testi.
- `quanto` funzione: Frame e ore coi minuti come la tavola (`3 h 24`, `< 6 min`); "senza durata" se nessuno la dice. Con frame in parte senza durata, dopo le ore anche quanti.
- `usoDi` funzione: Le ore di uno strumento, o perche' non ci sono: il perche' lo decide il backend.

## frontend/src/riconoscitore.tsx

- `DOVE_SI_SCARICA` costante: Dove si prende il solver. Sta qui e non nel dizionario: e' un indirizzo, non un testo da tradurre, e cambiarlo in una lingua sola vorrebbe dire mandare due utenti in due posti. Lo stesso indirizzo e' in `README.md`, dove dice a chi installa da sorgente cosa gli serve.
- `DoveStaASTAP` tipo: The ASTAP path field's state: typed path, its save, and what the check found there.
- `useDoveStaASTAP` funzione: ASTAP path field state: writes the path to settings and says if solver and star database exist
- `useSolver` funzione: Dove l'app prende ASTAP e da quale canale (`GET /solver`): la sezione e il primo avvio.

## frontend/src/scritto.ts

- `misura` funzione: Una misura vale solo positiva -- uno zero e' un vuoto scritto male -- e un conto solo intero.
- `misuraConVirgola` funzione: La stessa misura scritta all'italiana: la virgola e' il punto decimale.
- `testo` funzione: Un testo che dice qualcosa, o niente: vuoto, o uguale a cio' che c'era, non e' una risposta.

## frontend/src/sezioniDaConfermare.ts

- `QualeSezione` tipo: A Da confermare section by its API name: projects, lookalikes, filters, ..., mosaics.
- `SEZIONI` costante: Le sezioni di *Da confermare*, nell'ordine della pagina: come si chiamano e a che ancora rispondono. Le leggono l'indice e la sezione stessa, cosi' il nome e l'ancora hanno una casa.

## frontend/src/sito.tsx

- `CLASSI` costante: The nine Bortle classes, in reading order: the scale, not a computed range.
- `CampiDelSito` tipo: A site being written at the first run: name, point, sky. - **The manual road is always open**, not only when the search fails: a dark site may have no network. So the **name is a field of its own**. - **A coordinate is read back by `coordinataDa`**, not `Number`: the field takes the comma, and an empty field is no coordinate (`Number("")` is zero, a point in the Gulf of Guinea). - **A sky not declared stays not declared**: class 1 as a default would land in the database as an answer.
- `ClasseDiCielo` tipo: A site's sky as one Bortle class, 1 darkest to 9 inner city.
- `TETTO` costante: latitude up to 90 degrees from the equator, longitude up to 180 from Greenwich.
- `casaDi` funzione: The home site of a list: the default one, else the first.
- `useCampiDelSito` funzione: state of the site form: name, latitude, longitude, sky class, range errors
- `useCercaPosto` funzione: Search by name, first run and Impostazioni: without network `GET /places` answers an empty list (sito.md); a fault, answered or not, is "rotto", not "no place".

## frontend/src/vociDellaScheda.ts

- `Voce` tipo: One entry of a piece's card: the words, and whether the app derived it ("(calcolato)").
- `inBreve` funzione: The first entries of a piece in the rig's card: at most three, never the weight (`chi`, 326).
- `vociDellaScheda` funzione: La **scheda di uno strumento in una riga** (tavola v82 `specs`): una voce solo se c'e' il valore, con le parole dell'app. Le voci ricavate (potere risolutore, sensore in mm, pixel dal cielo) le manda gia' fatte l'API in `numbers` e `pixel_from_sky_um`: qui si scrivono e basta.
