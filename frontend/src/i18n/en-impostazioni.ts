/** Settings texts. */
export const enImpostazioni = {
  "settings.sections": "Sections",
  "settings.general": "General",
  "settings.general.sub": "name, language and theme",
  "settings.site.sub": "coordinates, sky and horizon, one per site",
  "settings.folders.sub": "where the files are",
  "settings.solver.sub": "identifying the objects",
  "settings.moon.sub": "the broadband rule, across the app",
  "settings.planner.index": "thresholds, with the source",
  "settings.services.sub": "the service keys, in one place",
  "settings.readings.sub": "past scans and what was left out", // glifo-ok: testo della tavola
  "settings.backup.sub": "the answers file",
  "settings.index.general": "{nome} \u00b7 {modo} mode", // glifo-ok: testo della tavola
  "settings.index.general.noname": "{modo} mode",
  "settings.index.sites": "{n} sites \u00b7 {sito} default", // glifo-ok: testo della tavola
  "settings.index.sites.one": "1 site \u00b7 {sito} default", // glifo-ok: testo della tavola
  "settings.index.sites.nohome": "{n} sites",
  "settings.index.sites.nohome.one": "1 site",
  "settings.saveFailed": "Setting not saved: AstroLog is not responding, try again.",
  "settings.general.name": "User name",
  "settings.general.name.placeholder": "Your name",
  "settings.general.saved": "✓ Saved", // glifo-ok: board sign
  "settings.general.language": "Language",
  "settings.general.language.why": "The app's words. Names read from the files stay as they are.",
  "settings.general.theme.sub": "how the app looks",
  "settings.folders": "Folders and scan",
  // Impostazioni.dc.html, Weather (v82)
  "settings.weather": "Weather",
  "settings.weather.sub": "the forecast",
  "settings.weather.card": "Forecast",
  "settings.weather.opens": "Weather opens on",
  "settings.weather.deepSky": "Deep sky",
  "settings.weather.sun": "Sun",
  "settings.weather.sunOff": "Sun is off: it arrives with the Sun, together with the Solar system.",
  "settings.weather.sources": "Sources: Open-Meteo for the weather, Meteoblue for the seeing.",
  "settings.weather.sources.phone":
    "Sources: Open-Meteo for the weather, Meteoblue for the seeing. The Meteoblue key is in Services.",
  "settings.weather.key": "The Meteoblue key, for the seeing, is in Services.",
  // Impostazioni.dc.html, ASTAP (v82)
  "settings.solver": "ASTAP",
  "settings.solver.sub.card": "the program that identifies the field from the stars (plate solving)",
  "settings.solver.what": "The program that identifies the field from the stars (plate solving).",
  "settings.solver.from": "Where it comes from",
  "settings.solver.channel": "installed separately, from hnsky.org",
  "settings.solver.channel.sub":
    "ASTAP is not in the AstroLog package: it is installed and updated on its own.",
  "settings.solver.channel.admin": "set by whoever runs the NAS",
  "settings.solver.channel.admin.sub":
    "It cannot be changed here: the container's ASTROLOG_ASTAP variable decides it.",
  "settings.solver.path": "Program path",
  "settings.solver.pathHelp":
    "The path must end with the program (astap_cli). \u201cFind it for me\u201d suggests a path, it does not write it.",
  "settings.solver.notThere": "ASTAP not found at this path.",
  "settings.solver.notThere.why": "The path must end with the program (astap_cli).",
  "settings.solver.none": "ASTAP not found.",
  "settings.solver.wrongEnv": "ASTROLOG_ASTAP points to a file that does not exist: {percorso}",
  "settings.solver.wrongEnv.why":
    "Find it for me skips it; analysis stops here until you choose a path.",
  "settings.solver.foundAt": "{percorso} \u00b7 {come}",
  "settings.solver.from.declared": "path entered manually",
  "settings.solver.from.env": "ASTROLOG_ASTAP variable",
  "settings.solver.from.path": "system PATH",
  "settings.solver.from.known_place": "default install folder",
  "settings.solver.search": "Find it for me",
  "settings.solver.searchedFound": "Found at {percorso}",
  "settings.solver.searchedKeeps": "The path does not change until you choose it.",
  "settings.solver.searchedNothing": "ASTAP not found in the PATH or in the default install folders.",
  "settings.solver.adopt": "Use this path",
  "settings.solver.failed": "ASTAP path not available.",
  "settings.solver.cat": "Catalog {nome}",
  "settings.solver.cat.found": "✓ found", // glifo-ok: board text
  "settings.solver.cat.d05": "small, for wide fields",
  "settings.solver.cat.d50": "recommended: fine for almost all fields",
  "settings.solver.cat.d80": "for very narrow fields",
  "settings.solver.cats": "Catalogs",
  "settings.solver.cats.none": "? no catalog", // glifo-ok: board text
  "settings.solver.cats.none.why": "Without a catalog, objects are not identified.",
  "settings.solver.advice":
    "D50 recommended, in the ASTAP folder; D80 for very narrow fields. Catalogs are recognised by their file names.",
  "settings.solver.site": "ASTAP and the catalogs, on the hnsky.org site ↗", // glifo-ok: board text
  "settings.site": "Sites",
  // Impostazioni.dc.html, Moon (v82); sources in the registry (config.py KEYS and MOON_FLOORS)
  "settings.moon": "Moon",
  "settings.moon.good": "Broadband good up to",
  "settings.moon.limit": "Broadband marginal up to",
  "settings.moon.aria": "{riga}, in percent",
  "settings.moon.good.source": "ING rule: dark under 0.25",
  "settings.moon.limit.source": "ING rule: grey up to 0.65",
  "settings.moon.above": "The Moon counts above",
  "settings.moon.above.tess": "TESS network: below \u22125\u00b0 the sky does not feel the Moon",
  "settings.moon.above.horizon": "from the horizon, when it rises",
  "settings.moon.above.none": "no convention: you choose",
  "settings.moon.horizon": "the horizon",
  "settings.moon.range": "A number from {min} to {max}.",
  "settings.moon.atLeast": "It must be at least {n}%.",
  "settings.moon.dark": "Under a dark sky the Moon interferes sooner: lower the percentages.",
  "settings.moon.now": "Now: good up to {buona}%, marginal up to {limite}%, counts above {sopra}.",
  // Impostazioni.dc.html, Planner (v82, 191-203 and 400-412): SG, lbR, notteR
  "settings.planner": "Planner",
  "settings.planner.sub": "thresholds, with the default and the source",
  "settings.planner.alt": "Minimum altitude, deep sky",
  "settings.planner.alt.source": "airmass 2",
  "settings.planner.min": "Minimum time above the altitude",
  "settings.planner.season": "Good months: share of the best month's hours",
  "settings.planner.season.source": "no convention: you choose (two thirds)",
  "settings.planner.month": "Good months: hours visible at least, on the 15th of the month",
  "settings.planner.none": "no convention: you choose",
  "settings.planner.new": "New project: total hours, split across the filters",
  "settings.planner.new.broad": "New project: broadband exposure",
  "settings.planner.new.narrow": "New project: narrowband exposure",
  "settings.planner.new.frame.source": "no convention: depends on sky and camera",
  "settings.planner.start": "default {v} · {fonte}", // glifo-ok: testo della tavola
  "settings.planner.changed": "· changed", // glifo-ok: testo della tavola
  "settings.planner.readers": "The Planner, Projects and the Night plan read these values.",
  "settings.planner.reset": "Restore the default values",
  "settings.planner.range": "A number from {min} to {max}.",
  "settings.planner.hours": "{n} h",
  "settings.planner.pct": "{n} %",
  "settings.planner.seconds": "{n} s",
  "settings.planner.moon": "Moon per object",
  "settings.planner.moon.sub": "by the filter's band · in place of the fixed distance", // glifo-ok: testo della tavola
  "settings.planner.moon.broad": "Moon, broadband (L, RGB, colour)",
  "settings.planner.moon.broad.source": "ACP and Telescopius; days: no convention, you choose",
  "settings.planner.moon.oiii": "Moon, OIII",
  "settings.planner.moon.oiii.source": "Telescopius; days: no convention, you choose",
  "settings.planner.moon.narrow": "Moon, Hα, SII, dual band", // glifo-ok: testo della tavola
  "settings.planner.moon.narrow.source": "Target Scheduler",
  "settings.planner.moon.full": "° at full Moon", // glifo-ok: testo della tavola
  "settings.planner.moon.half": "half at",
  "settings.planner.moon.days": "days",
  "settings.planner.moon.aria.deg": "{riga}, degrees at full Moon",
  "settings.planner.moon.aria.days": "{riga}, days for the half",
  "settings.planner.moon.start": "default {deg}° · half at {giorni} days · {fonte}", // glifo-ok: testo della tavola
  "settings.planner.moon.note":
    "The fuller the Moon, the farther the object must be. Below {sopra} the Moon does not count.",
  "settings.planner.night": "The night of the plan",
  "settings.planner.night.sub": "twilight",
  "settings.planner.twilight.broad": "Twilight allowed, broadband",
  "settings.planner.twilight.narrow": "Twilight allowed, narrowband",
  "settings.planner.twilight.fixed": "fixed",
  "settings.planner.twilight.astronomical": "astronomical darkness",
  "settings.planner.twilight.nautical": "nautical twilight · Sun below −6°", // glifo-ok: testo della tavola
  "settings.planner.twilight.start": "default {v}",
  "settings.readings": "Scans",
  "settings.nina": "N.I.N.A.",
  "settings.nina.sub": "the plugin: cameras, dithering",
  "settings.nina.failed": "The cameras do not load",
  "settings.nina.failed.why":
    "AstroLog is not responding: gain, offset and binning stay as saved, and the Planner still uses them.",
  "settings.nina.empty": "No camera in Equipment",
  "settings.nina.empty.why":
    "Gain, offset and binning are set per camera. Add the camera in Equipment: its row appears here by itself.",
  "settings.nina.empty.gear": "Open Equipment",
  "settings.nina.dither.note":
    "Starts at {n}, like \u{00ab}Dither after exposures\u{00bb} in N.I.N.A.: one dither after every frame.",
  "settings.nina.sequences": "Planner sequences",
  "settings.nina.sequences.sub": "How the Planner prepares the N.I.N.A. sequence.",
  "settings.nina.dither": "Dithering",
  "settings.nina.dither.every": "every",
  "settings.nina.dither.frames": "frames",
  "settings.nina.dither.aria": "Dithering every how many frames",
  "settings.nina.cameras.sub":
    "Starting gain, offset and binning, one for broadband and one for narrowband. In the Planner every filter row starts from here and can be changed for the project.",
  "settings.nina.cameras.table": "Gain, offset and binning per camera",
  "settings.nina.cameras.note":
    "A colour camera has a single row: no separate narrowband filters. Cameras come from Equipment.",
  "settings.nina.col.camera": "Camera",
  "settings.nina.col.band": "Band",
  "settings.nina.col.gain": "Gain",
  "settings.nina.col.offset": "Offset",
  "settings.nina.col.binning": "Binning",
  "settings.nina.band.colour": "colour",
  "settings.nina.gain.aria": "Gain, {c}, {b}",
  "settings.nina.offset.aria": "Offset, {c}, {b}",
  "settings.nina.binning.aria": "Binning, {c}, {b}",
  "settings.services": "Services",
  "settings.services.intro":
    "The service keys in one place: Weather and Sites read them from here. You only see how each key ends; keys never leave the computer and are not included in the exported file.",
  "settings.services.where": "Where to get it ↗", // glifo-ok: board text
  "settings.services.key": "Key",
  "settings.services.paste": "Paste the key",
  "settings.services.aria": "{servizio} key",
  "settings.services.failed": "Services not available.",
  "settings.services.meteoblue": "Meteoblue",
  "settings.services.meteoblue.what": "The night's seeing in arcseconds, in Weather.",
  "settings.services.meteoblue.without": "Without the key, seeing is only an estimate from the upper wind, when it is strong: “poor”.", // glifo-ok: board text
  "settings.services.sky": "Sky service · lightpollutionmap.info", // glifo-ok: board text
  "settings.services.sky.what":
    "A site's sky from the World Atlas of artificial light, without measurements: one of the four ways to set the sky, in Sites. The key is free: you ask for it by email from the site's author; it allows 500 requests per day.", // glifo-ok: board text
  "settings.services.sky.without":
    "Without the key, in Sites the “From the map” way can be chosen but gives no sky until you add it; the other three work.", // glifo-ok: board text
  "settings.services.ok": "Key valid, saved.",
  "settings.services.removed": "Key removed.",
  "settings.services.refused": "Key refused: check the key on the service's site and paste it again.",
  "settings.services.limited": "Meteoblue is not answering for now: credits or requests used up. The key is good, I will try again later.",
  "settings.services.unreachable": "{servizio} is not responding: key not checked and not saved. Try again later.", // glifo-ok: board text
  "settings.services.bad_answer": "Invalid response from {servizio}: key not saved.",
  "settings.services.spent_today":
    "The sky service has used up today's requests: key not checked and not saved. Try again tomorrow.",
  "settings.services.sendFailed": "Key not sent: AstroLog is not responding, try again.",

  // Impostazioni.dc.html, Folders and scan (v82)
  "settings.folders.title": "Folders",
  "settings.folders.frames": "{n} frames in the archive",
  "settings.folders.frames.one": "1 frame in the archive",
  "settings.folders.frames.kept": "{n} frames stay in the archive",
  "settings.folders.frames.kept.one": "1 frame stays in the archive",
  "settings.folders.unreachable.line": "not reachable \u00b7 {frame}",
  "settings.folders.empty": "No folders: the archive is empty.",
  "settings.folders.failed": "Folders not available.",
  "settings.folders.add.title": "Add a folder",
  "settings.folders.label": "Folder path",
  "settings.folders.placeholder": "Data/Astro/2026",
  "settings.folders.help": "Subfolders are read too.",
  "settings.folders.help.nas":
    "Path inside the container, not the one on your computer: choose from the list or type it.",
  "settings.folders.nas.here": "Current folder:",
  "settings.folders.nas.up": "↑ Parent folder", // glifo-ok: board text
  "settings.folders.nas.none": "No subfolders.",
  "settings.folders.nas.select": "Select this folder",
  "settings.folders.lookFailed": "Check failed.",
  "settings.folders.addFailed": "Adding failed.",
  "settings.folders.removeFailed": "The folder was not removed: AstroLog is not responding, try again.",
  "settings.folders.foundTitle": "Files found",
  "settings.folders.found.where": "{file} \u00b7 {percorso}",
  "settings.folders.atLeastTitle": "Partial count",
  "settings.folders.atLeast": "Count stopped at {n}: there may be more.",
  "settings.folders.unreachableTitle": "Folder not reachable",
  "settings.folders.unreachableHelp":
    "Check the path or connect the drive, then try again.",
  "settings.folders.confirm":
    "Remove {percorso}? The frames stay in the archive; the folder is no longer included in scans.",
  "settings.folders.stop": "Remove the folder",
  "settings.folders.move": "Move",
  "settings.folders.move.what":
    "The new path of {percorso}, if the files have moved: the frames stay.",
  "settings.folders.move.label": "New path",
  "settings.folders.move.placeholder": "Data/Astro/Archive",
  "settings.folders.already": "{percorso} is already among the folders above: its files are already read.",
  "settings.folders.move.same": "Same files in {percorso}",
  "settings.folders.move.keeps":
    "Only the path changes: the frames, nights and answers stay.",
  "settings.scan.last": "Last scan {giorno}, {ora}",
  "settings.scan.last.ok": "{nuovi}, no problems",
  "settings.scan.last.unread": "{nuovi} \u00b7 {nonLetti}",
  "settings.scan.never": "No scan so far",
  "settings.scan.never.how": "Scan reads the folders next to it.",
  "settings.scan.never.how.phone": "Scan reads the folders above.",
  "settings.scan.also":
    "Subfolders are read too. It also starts from Scan, in the gear menu.",
  "settings.scan.also.phone":
    "Subfolders are read too. It also starts from Scan, in the More menu.",
  "folders.move.foundTitle": "Folder already registered",
  "folders.move.found":
    "Matches {percorso}: same files. Associated data is kept.",
  "folders.move.notSame": "The files do not match: path not changed.",
  "folders.move.exists": "Path already present.",
  "folders.move.unreachable": "Path not reachable.",
  "folders.move.failed": "Path change failed.",
  "folders.holds.titleOne": "Holds a folder already listed",
  "folders.holds.title": "Holds folders already listed",
  "folders.holds.one":
    "{percorso} holds {cartelle}. Replace it with {percorso}? Its frames and your answers stay; only the new files are read.",
  "folders.holds.many":
    "{percorso} holds {cartelle}. Replace them with {percorso}? Their frames and your answers stay; only the new files are read.",
  "folders.holds.item": "{percorso} ({n} frames)",
  "folders.inside.title": "Already inside a listed folder",
  "folders.inside": "{percorso} is inside {dentro}: its files are read already.",

  // Impostazioni.dc.html, Sites (v82): The site, The site's sky, New site
  "sites.add": "+ Add site", // glifo-ok: board text
  "sites.list": "Sites",
  "sites.card": "The site",
  "sites.name.empty": "Enter a name.",
  "sites.name.taken": "There is already a site with this name.",
  "sites.coords.place": "from the name search",
  "sites.coords.declared": "entered by hand",
  "sites.elevation": "Elevation",
  "sites.elevation.m": "{n} m",
  "sites.elevation.service": "from the terrain model",
  "sites.elevation.declared": "entered by hand",
  "sites.elevation.none.why": "the terrain model did not respond",
  "sites.zone": "Time zone",
  "sites.zone.value": "{fuso} \u00b7 {scarto}",
  "sites.zone.from": "from the coordinates",
  "sites.zone.none": "not recognised",
  "sites.nights": "Nights",
  "sites.nights.none": "none",
  "sites.nights.sub": "shot at this site",
  "sites.default": "Default",
  "sites.default.use": "Use as default",
  "sites.default.what": "The site used for calculations when a night has none.",
  "sites.delete": "Delete the site",
  "sites.delete.hasNights": "It has {n} nights: it cannot be deleted. The nights keep their site.",
  "sites.delete.hasNights.one": "It has 1 night: it cannot be deleted. The night keeps its site.",
  "sites.delete.isDefault": "It is the default site: choose another one first.",
  "sites.delete.free": "It has no nights: it can be deleted without losing anything.",
  "sites.delete.ask": "Delete {nome}? It has no nights.",
  "sites.horizon": "Horizon",
  "sites.horizon.none": "No horizon: only the minimum altitude counts.",
  "sites.horizon.unreadable": "The file cannot be read: it needs at least two azimuth altitude lines.",
  "sites.horizon.read": "{n} points · imported on {giorno}", // glifo-ok: testo della tavola
  "sites.horizon.read.today": "{n} points · imported today", // glifo-ok: testo della tavola
  "sites.horizon.read.yesterday": "{n} points · imported yesterday", // glifo-ok: testo della tavola
  "sites.horizon.import": "Import file",
  "sites.horizon.file": "Site horizon file",
  "sites.horizon.what":
    "N.I.N.A. horizon file: azimuth and altitude in degrees, one pair per line.",
  "sites.horizon.card": "The 360° horizon", // glifo-ok: testo della tavola
  "sites.horizon.card.sub": "seen from above · N at the top, E on the right", // glifo-ok: testo della tavola
  "sites.horizon.reading": "{direzione} {az}°: obstacle up to {h}°", // glifo-ok: testo della tavola
  "sites.horizon.reading.floor": "{direzione} {az}°: obstacle up to {h}° · the minimum altitude counts", // glifo-ok: testo della tavola
  "sites.horizon.legend.shape": "obstacle outline",
  "sites.horizon.legend.floor": "minimum altitude, deep sky: {n}° · from the Planner", // glifo-ok: testo della tavola
  "sites.horizon.legend.over": "thick stroke = the outline exceeds the line: the outline counts",
  "sites.horizon.hint": "Hover over the drawing, or use the arrow keys, to read each direction.",
  "sites.horizon.hint.phone": "Tap the drawing to read each direction.",
  "sites.horizon.aria": "Site horizon, 360°. Arrows: one degree. Shift and arrows: 15°.", // glifo-ok: testo della tavola
  "sites.sky.card": "The site's sky",
  "sites.sky.sub": "four ways, one at a time",
  "sites.sky.now": "Now",
  "sites.sky.from": "Where it comes from",
  "sites.sky.from.group": "Where the sky comes from",
  "sites.sky.class": "Bortle {n} \u2013 {cielo}",
  "sites.sky.none": "none",
  "sites.sky.da.frames": "from the frame measurements: SQM {sqm}, {n} nights",
  "sites.sky.da.scale": "entered by hand",
  "sites.sky.da.measured": "SQM {sqm} entered by hand",
  "sites.sky.da.service": "SQM {sqm} from the sky service map",
  "sites.sky.da.empty": "left empty",
  "sites.sky.way.frames": "From measurements",
  "sites.sky.way.scale": "Bortle by hand",
  "sites.sky.way.measured": "SQM by hand",
  "sites.sky.way.service": "From the map",
  "sites.sky.leaveEmpty": "Leave empty",
  "sites.sky.classes": "Bortle class",
  "sites.sky.sqm": "Site SQM, in magnitudes per square arcsecond",
  "sites.sky.sqm.example": "21.4",
  "sites.sky.sqm.unit": "mag/\u2033\u00b2",
  "sites.sky.sqm.range": "A number from {min} to {max}.",
  "sites.sky.note.frames": "It follows the measurements: when the measured class changes, it says so.",
  "sites.sky.note.frames.few": "Until the measurements are enough, the site has no sky.",
  "sites.sky.note.scale": "From 1, dark sky, to 9, city centre.",
  "sites.sky.note.measured":
    "From an SQM meter, in magnitudes per square arcsecond; the class is derived with the ASTAP table.",
  "sites.sky.note.service":
    "The artificial light map gives the sky without measurements; the frame measurements, when they are enough, suggest correcting it.",
  "sites.sky.note.service.nokey": "It needs the sky service key, in Services.",
  "sites.sky.note.empty":
    "No sky: where it is needed, the calculations say so. Choose one of the four ways.",
  "sites.sky.map.failed":
    "The sky service map did not respond: the sky stays as it was.",
  "sites.sky.prop": "The measurements of {sito} say {classe} (SQM {sqm}, {n} nights in {m} months).",
  "sites.sky.prop.has": "The site has Bortle {b}.",
  "sites.sky.prop.none": "The site has no sky.",
  "sites.sky.use": "Use Bortle {b}",
  "sites.sky.keep": "Keep Bortle {b}",
  "sites.sky.done.use": "Bortle {b} at the site, from the measurements.",
  "sites.sky.done.keep": "It stays Bortle {b}; it is suggested again only if the measured class changes.",
  "sites.sky.done.keepEmpty":
    "The site stays without a sky; it is suggested again only if the measured class changes.",
  "sites.months.aria": "{n} months measured out of the last 12",
  "sites.month.on": "{mese}: measured",
  "sites.month.off": "{mese}: no nights",
  "sites.months.none": "No night measured: measurements come with the nights.",
  "sites.months.noBias": "No night measured: needs the camera bias \u00b7 Bias (ADU) in Equipment.",
  "sites.months.enough": "Measured over {n} nights in {m} months: SQM {sqm}, {classe}.",
  "sites.months.few": "It needs nights in at least 4 months, with no gaps over 3: so far {notti} in {mesi}.",
  "sites.months.rule":
    "Frames count if they have the SQM and the camera bias, Sun below \u221218\u00b0, Moon below \u22125\u00b0, object above 30\u00b0: one median per night, then the median of the nights. At least 4 months with no gaps over 3, within the last 12 up to the last measured night. The app suggests, you choose: it does not change it by itself.",
  "sites.new": "New site",
  "sites.new.sub": "by name or by coordinates",
  "sites.new.how": "How to find the site",
  "sites.new.byName": "By name",
  "sites.new.byCoords": "By coordinates",
  "sites.new.place": "Place name",
  "sites.new.place.example": "for example Monte Grappa",
  "sites.new.chosen": "✓ chosen", // glifo-ok: board text
  "sites.new.choose": "›", // glifo-ok: board text
  "sites.new.none": "No place with this name: try another name or enter the coordinates.",
  "sites.new.lat.example": "45.87 N",
  "sites.new.lon.example": "11.80 E",
  "sites.new.name": "Name",
  "sites.new.elevation": "Elevation, in metres",
  "sites.new.elevation.unit": "m",
  "sites.new.elevation.model": "from the terrain model: you can change it",
  "sites.new.elevation.hand": "entered by hand \u00b7 the terrain model says {n} m",
  "sites.new.preview.failed": "Time zone and elevation not read: AstroLog is not responding, try again.",
  "sites.new.after": "The sky and the horizon are chosen afterwards, in the site.",
  "settings.site.title": "Observing sites",
  "settings.site.what":
    "The default site is used for nights, Tonight and Weather.",
  "settings.site.failed": "Sites not available.",
  "settings.backup": "Backup",
  "backup.intro":
    "Your answers (sites, equipment, what you confirmed) and the settings are kept in a file next to the database: if the database gets damaged, they are restored from there.",
  "backup.when": "Last backup: {giorno}, {ora}",
  "backup.file": "File",
  "backup.written": "Last written",
  "backup.written.when": "{giorno}, {ora} \u00b7 {kb} KB",
  "backup.written.never": "not yet: it is written at the first answer",
  "backup.note":
    "The file holds the answers and the settings. Export does not include the service keys or the ASTAP path; Import does the same restore as the first start.",
  "backup.unreadable.title": "The answers file cannot be read",
  "backup.unreadable.text":
    "{file} is damaged or is not an AstroLog file. The database does not change: a new file is written at the next answer.",
  "backup.notRestored.title": "Restore failed",
  "backup.notRestored.text":
    "No answer and no setting has changed: AstroLog is not responding, try again.",
  "backup.export": "Export",
  "backup.import": "Import",
  "backup.imported": "Answers imported: the folders are read again.",
  "backup.notABackup": "Invalid backup file.",
  "backup.folderRefused": "The file has a folder that cannot be used here: {percorso}. Nothing was imported.",
  "backup.exportFailed": "Export failed.",
  "backup.importFailed": "Import failed.",
  "backup.failed": "Backup status not available.",
  "backup.count.answers": "confirmations",
  "backup.count.sites": "sites",
  "backup.count.folders": "folders",
  "backup.count.gear": "instruments and filters",
  "backup.restoring": "Restoring…", // glifo-ok: ellipsis of the board
  "backup.found.title": "Backup found",
  "backup.found.question": "Restore the saved data? The folders will be read again.",
  "backup.found.restore": "Restore",
  "backup.found.decline": "Start from scratch",
  "settings.selection": "Frame selection",
  "settings.selection.sub": "the threshold defaults, per setup and filter",
  "settings.selection.failed": "Defaults not available.",
  "settings.selection.empty":
    "No setup with measured frames: the defaults are chosen per setup and filter. Scan the folders, then come back here.",
  "settings.selection.setup": "Setup",
  "settings.selection.filter": "Filter",
  "settings.selection.under":
    "{setup} \u00b7 {filtro} \u00b7 they apply to every group of this setup and filter (object, exposure time, gain, offset and binning), until you change them for a group in Selection.",
  "settings.selection.cmp": "Comparison for {misura}",
  "settings.selection.value": "Value for {misura}",
  "settings.selection.kind": "How {misura} is counted",
  "settings.selection.kind.group": "relative to the group",
  "settings.selection.kind.setup": "relative to the setup",
  "settings.selection.kind.value": "value",
  "settings.selection.kind.valueIn": "value, in {u}",
  "settings.selection.start": "default {soglia}{spenta} \u00b7 {fonte}",
  "settings.selection.start.off": ", off",
  "settings.selection.src.qn": "Rousseeuw & Croux 1993",
  "settings.selection.src.eccentricity":
    "only the most elongated: the setup elongates them \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.background": "changes with the Moon \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.altitude": "as in the Planner (factory 30°, airmass 2, AAVSO)", // glifo-ok: degrees
  "settings.selection.src.signal_weight":
    "the weight used when integrating \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.trails": "every trail the app finds (from 0 to 16 per frame)",
  "settings.selection.src.sky_rate":
    "compared across different exposure times \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.moon_altitude":
    "from the horizon, when it rises: like the Moon rule",
  "settings.selection.src.moon_separation": "no convention: you choose",
  "settings.selection.src.moon_illumination": "the Moon limit in Settings (ING rule)",
  "settings.selection.formula.source":
    "for all the setup's filters \u00b7 checked in Selection, on the frames",
  "settings.selection.note":
    "Frame selection starts from these values. There you change them only for the group you are looking at; here they are saved for everyone.",
  "settings.selection.how": "How they work",
  "settings.selection.how.mark":
    "A threshold marks the frame to discard; moving it to \u201cscartate\u201d is up to you, and it can be undone.",
  "settings.selection.how.hand": "A choice made by hand always wins, even if you change the threshold afterwards.",
  "settings.selection.how.group":
    "The group is object, setup, filter, exposure time, gain, offset and binning, with all the nights. Thresholds relative to the group are counted there, on the measured frames; below 10 frames they stay silent and say so.",
  "settings.selection.how.relative":
    "Relative to the group: how far a frame is from the median, in group dispersions; the default is {k}. Eccentricity is counted on the setup and only upwards: the setup elongates the stars.",
  "settings.selection.how.limit":
    "Marginal: on the good side, within one dispersion of the threshold. A threshold on a value has no \u201cmarginal\u201d.",
  "settings.selection.how.here":
    "Here the defaults are saved, for all groups. In Frame selection you change them only for the group you are looking at: there they stay \u201cchanged for this group\u201d, with Restore.",
  "settings.selection.how.formula":
    "The formula reads all the frame measures, even those without a threshold: the \u201cAdd\u2026\u201d list in Selection shows them.",
  "settings.selection.how.unmeasured":
    "Frames not yet measured stay out: the thresholds do not touch them.",
}
