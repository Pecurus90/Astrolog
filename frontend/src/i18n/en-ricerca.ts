/** The **Research** section's texts, translated from `it-ricerca.ts`. */
export const enRicerca = {
  "research.filter": "Station and rig",
  "research.site": "Station",
  "research.also.deepsky": "This night the rig has a Deep sky plan too: there is one telescope.",
  "research.also.research": "This night the rig has a Research plan too: there is one telescope.",
  "research.also.openDeepsky": "Open Deep sky",
  "research.also.openResearch": "Open Research",
  "research.list.missing": "The list of eclipsing binaries is missing.",
  "research.list.missing.why":
    "It downloads from Krakow and the GCVS, then updates by itself every month.",
  "research.list.download": "Download the list",
  "research.list.downloading": "Downloading the list…", // glifo-ok: text
  "research.list.failed.unreachable":
    "List not downloaded: the service does not answer. Check the network and try again.",
  "research.list.failed.limited":
    "List not downloaded: the service had too many requests. Try again later.",
  "research.list.failed.refused": "List not downloaded: the service refused the request.",
  "research.list.failed.bad_answer":
    "List not downloaded: the answer is not the expected one. Try again tomorrow.",
  "research.list.credit": "List of {giorno} · Krakow Observatory, GCVS", // glifo-ok: text
  "research.filterNeeded": "A filter for photometry is needed.",
  "research.filterNeeded.why":
    "Minima are shot in V, or in L, G, R. This rig’s wheel has none of them.", // glifo-ok: text
  "research.waiting.why": "A filter of the wheel waits for your answer in Gear.",
  "research.waiting": "To confirm in the wheel: {posti}.",
  "research.waiting.place": "place {n} ({nome})",
  "research.gear": "Open Gear",
  "research.how": "First the star whose last measured minimum is the oldest.",
  "research.none": "No minimum can be shot whole tonight.",
  "research.empty": "Tonight's plan is empty.",
  "research.none.why": "Try another night, or look for a star by name.",
  "research.add": "Add object",
  "research.add.placeholder": "Algol, HAT-P-32b, 29P…", // glifo-ok: text
  "research.minimum": "minimum {ora} · eclipsing binary", // glifo-ok: text
  "research.star": "mag {da}–{a} · last minimum measured in {anno}", // glifo-ok: text
  "research.planned": "✓ in the plan", // glifo-ok: board sign
  "research.clash": "Overlaps {nome}: left out.",
  "research.clash.change": "No time to change over with {nome}: left out.",
  "research.more": "Load more",
  "research.found.none":
    "“{nome}” is not among the binaries, the exoplanets, the variables, the campaigns, the supernovae, or tonight’s asteroids and comets.", // glifo-ok: text
  "research.found.done": "{nome} is already done, on {giorno}: it can be shot again.",
  "research.found.planned": "{nome} is in the plan, {evento} at {ora}.",
  "research.found.tonight": "The {evento} of {nome} is at {ora}.",
  "research.found.clash": "The {evento} at {ora} overlaps {altro}.",
  "research.found.change":
    "Between the {evento} at {ora} and {altro} there is no time to change over.",
  "research.miss.no_minimum": "{nome} has no {evento} this night.",
  "research.miss.day": "The {evento} of {nome} at {ora} is not all in the dark.",
  "research.miss.low":
    "The {evento} of {nome} at {ora} is too low, or behind the site’s obstacles.", // glifo-ok: text
  "research.miss.base":
    "The {evento} of {nome} at {ora} lacks half an hour of baseline before and after it.",
  "research.miss.flip": "The meridian flip falls in the {evento} of {nome} at {ora}.",
  "research.miss.bright":
    "{nome} is too bright for this rig: it saturates even at the shortest exposure.",
  "research.miss.faint": "{nome} is too faint for this rig.",
  "research.miss.short": "The {evento} of {nome} is too short: 50 frames do not fit.",
  "research.unwritten":
    "Exposures kept short to be safe, and bright stars left out. To write in Gear: {cosa}.",
  "research.unwritten.focal_mm": "the focal length",
  "research.unwritten.aperture_mm": "the aperture",
  "research.unwritten.obstruction_pct": "the obstruction",
  "research.unwritten.pixel_size_um": "the pixel size",
  "research.unwritten.adc_bits": "the converter bits",
  "research.unwritten.qe_pct": "the camera efficiency",
  "research.unwritten.full_well_e": "the full well",
  "research.unwritten.e_per_adu": "the electrons per ADU at the gain you use",
  "research.unwritten.e_per_adu.gain": "the electrons per ADU at gain {gain}",
  "research.next": "The next one that can be shot whole is on {giorno} at {ora}.",
  "research.next.none": "In the next twelve months none of its events can be shot whole from here.",
  "research.timeline.how": "Minima and transits at their own hour: blocks do not move.",
  "research.block.aria": "{nome}, {evento} {ora}, from {da} to {a}",
  "research.block.minimum": "{evento} {ora}",
  "research.legend.altitude": "altitude above the horizon",
  "research.legend.minimum": "predicted minimum",
  "research.editor":
    "{evento} {ora} ± {err} min · block {blocco}, fixed hour · altitude {da}°–{a}°", // glifo-ok: text
  "research.exposure": "Exposure",
  "research.exposure.aria": "Exposure of {nome}, seconds",
  "research.series": "{n} frames in {filtro}, no dither",
  "research.series.bare": "{n} frames, no dither",
  "research.series.binning": "binning {n}",
  "research.exposure.frames":
    "Exposure from your frames in {filtro}: zero point, FWHM and noise. If you change it, it holds for this night.",
  "research.exposure.start":
    "Exposure from the rig's data: there are not enough measured frames with this filter yet. If you change it, it holds for this night.",
  "research.exposure.hand":
    "Exposure written by you, it holds for this night. Empty goes back to the computed one.",
  "research.exposure.refused": "The exposure goes from 1 second to 30 minutes.",
  "research.dropped.one": "1 event that can no longer be shot whole left the plan.",
  "research.dropped": "{n} events that can no longer be shot whole left the plan.",
  "research.timeline.howMoving":
    "Minima and transits keep their hour. The other blocks can be dragged.",
  "research.event.minimum": "minimum",
  "research.event.transit": "transit",
  "research.miss.aperture": "{nome} needs a larger telescope than this one.",
  "research.kind.planets": "Exoplanets",
  "research.planets.how": "First those ExoClock wants most, then the least observed.",
  "research.planets.howUnknown":
    "First those that take a smaller telescope: write the diameter of yours in Gear.",
  "research.planets.none": "No transit can be shot whole tonight.",
  "research.planets.none.why": "Try another night, or look for a planet by name.",
  "research.planets.missing": "The list of exoplanets is missing.",
  "research.planets.missing.why":
    "It comes from ExoClock and the NASA archive, then updates by itself every week.",
  "research.planets.filterNeeded": "A red or clear filter is needed.",
  "research.planets.filterNeeded.why":
    "Transits are shot in R, or in L. This rig’s wheel has none of them.", // glifo-ok: text
  "research.planets.credit": "List of {giorno} · ExoClock, NASA Exoplanet Archive", // glifo-ok: text
  "research.transit": "transit {ora} · from {da} to {a}", // glifo-ok: text
  "research.planet": "{priorita} · fades by {prof} mmag · mag {mag}", // glifo-ok: text
  "research.priority.alert": "to measure at once",
  "research.priority.high": "high priority",
  "research.priority.medium": "medium priority",
  "research.priority.low": "low priority",
  "research.priority.unfollowed": "ExoClock does not follow it",
  "research.planet.late": "The last measures find it {min} min late: the block covers both hours.",
  "research.planet.early":
    "The last measures find it {min} min early: the block covers both hours.",
  "research.planet.aperture":
    "It takes a telescope of at least {mm} mm: write the diameter of yours in Gear.",
  "research.legend.transit": "predicted transit",
  "research.kind.binaries": "Eclipsing binaries",
  "research.kind.moving": "Asteroids and comets",
  "research.kind.variables": "Pulsating variables",
  "research.visit": "{tipo} · mag {da}–{a} · period {giorni} days", // glifo-ok: text
  "research.visit.mira": "Mira",
  "research.visit.semiregular": "semiregular",
  "research.visit.now": "Tonight between mag {chiara} and {debole} · a visit every {n} days", // glifo-ok: text
  "research.visit.last": "Last shot on {giorno}.",
  "research.visit.how":
    "First those you already follow, the longest waiting, then those that change the most, each kind in turn. Miras and semiregulars want a filter: with L alone they are not here.",
  "research.visit.none": "No pulsating variable is due tonight.",
  "research.visit.none.why": "Try another night.",
  "research.visit.missing": "The list of pulsating variables is missing.",
  "research.visit.missing.why":
    "It comes from the AAVSO’s VSX, then updates by itself every month.", // glifo-ok: text
  "research.visit.filterNeeded.why":
    "Variables are shot in V, or in L, G, B, R, I. This rig’s wheel has none of them.", // glifo-ok: text
  "research.visit.credit": "List of {giorno} · AAVSO VSX, Gaia, VizieR", // glifo-ok: text
  "research.visit.editor":
    "block {blocco} · altitude {da}°–{a}° · tonight between mag {chiara} and {debole}", // glifo-ok: text
  "research.exposure.most": "At most {s} s a frame.",
  "research.rounds.most": "At most {s} s: over it three rounds of filters do not fit the block.",
  "research.visit.most": "At most {s} s: over it three frames do not fit the block.",
  "research.visit.back": "{nome} was already shot on {giorno}: useful again from {torna}.",
  "research.visit.out": "{nome} cannot be shot tonight: it is too low, too bright or too faint.",
  "research.visit.dropped.one": "1 variable left the plan: it is no longer due that night.",
  "research.visit.dropped": "{n} variables left the plan: they are no longer due that night.",
  "research.legend.variable": "pulsating variable",
  "research.visit.hads": "High amplitude Delta Scuti",
  "research.visit.sxphe": "SX Phoenicis",
  "research.visit.fast": "{tipo} · mag {da}–{a} · a cycle in {ore} hours", // glifo-ok: text
  "research.visit.cycle":
    "A whole cycle, with a maximum in it: the AAVSO asks for one every few years.",
  "research.visit.editor.fast": "block {blocco}, a whole cycle · altitude {da}°–{a}°", // glifo-ok: text
  "research.visit.most.fast": "At most {s} s: over it the curve has too few points.",
  "research.visit.notUp": "The star cannot be shot at that hour: it is low, or it is not dark.",
  "research.visit.cepheid": "Cepheid",
  "research.visit.cepheid2": "population II Cepheid",
  "research.visit.rvTauri": "RV Tauri",
  "research.visit.now.nightly": "Tonight between mag {chiara} and {debole} · a visit every night", // glifo-ok: text
  "research.visit.rrLyrae": "RR Lyrae",
  "research.visit.peak": "{tipo} · mag {da}–{a} · maximum about {ora}", // glifo-ok: text
  "research.visit.around":
    "A series around the maximum, which the AAVSO asks for every few years: its hour may be an hour and a half off.",
  "research.visit.editor.peak": "block {blocco}, around the maximum at {ora} · altitude {da}°–{a}°", // glifo-ok: text
  "research.visit.notPeak": "Its maximum is at another hour: the block stays there.",
  "research.kind.campaigns": "AAVSO campaigns",
  "research.campaign.range": "mag {da}–{a}", // glifo-ok: text
  "research.campaign.bands": "in {filtri}",
  "research.campaign.every": "An observation every {n} days",
  "research.campaign.nightly": "An observation every night",
  "research.campaign.series":
    "A series of {ore} hours: the AAVSO asks to follow it, not for one measure",
  "research.campaign.editor.series": "block {blocco} · altitude {da}°–{a}° · a series in {filtri}", // glifo-ok: text
  "research.campaign.lately": "anybody’s last on {giorno}", // glifo-ok: text
  "research.campaign.priority": "Asked with priority.",
  "research.campaign.note": "The AAVSO writes: “{testo}”", // glifo-ok: text
  "research.campaign.how": "First those with priority, then those nobody has observed for longer.",
  "research.campaign.none": "No campaign is within this rig’s reach tonight.", // glifo-ok: text
  "research.campaign.key": "The Target Tool’s key is needed.", // glifo-ok: text
  "research.campaign.key.why":
    "It is free: ask for it on the AAVSO’s site and paste it in Settings.", // glifo-ok: text
  "research.campaign.key.where": "Open Services",
  "research.campaign.missing": "The AAVSO campaigns are missing.",
  "research.campaign.missing.why":
    "They come from the Target Tool with your key, then update by themselves every day.",
  "research.campaign.filterNeeded.why":
    "Campaigns are shot in V, B, R, I or U; green stands for V. This rig’s wheel has none of them.", // glifo-ok: text
  "research.campaign.credit": "List of {giorno} · AAVSO Target Tool", // glifo-ok: text
  "research.campaign.editor": "block {blocco} · altitude {da}°–{a}° · {filtri} in turn", // glifo-ok: text
  "research.campaign.dropped.one": "1 campaign left the plan: it is no longer due that night.",
  "research.campaign.dropped": "{n} campaigns left the plan: they are no longer due that night.",
  "research.legend.campaign": "AAVSO campaign",
  "research.kind.supernovae": "Supernovae",
  "research.supernova.unknown": "not classified yet",
  "research.supernova.mag": "mag {mag} on {giorno}",
  "research.supernova.peak": "Brightest so far mag {mag}, on {giorno}. A visit every {n} days.",
  "research.supernova.page": "Transient Name Server",
  "research.supernova.alone":
    "It has been gone for a year: its galaxy is shot alone, to subtract from your frames of back then.",
  "research.supernova.galaxy": "Its galaxy without it is already in your archive: {giorno}.",
  "research.supernova.galaxy.later":
    "The app proposes its galaxy alone a year after your last visit.",
  "research.filters": "Filters in the AAVSO report: {filtri}.",
  "research.filters.one": "{nome} ({codice}) {s} s",
  "research.filters.bare": "no filter",
  "research.supernova.how":
    "First those you already follow, then the classified near their maximum, then the brightest.",
  "research.supernova.none": "No supernova is within this rig’s reach tonight.", // glifo-ok: text
  "research.supernova.out":
    "{nome} stays out tonight: too low, too bright or too faint for this rig, or nobody has measured it for a month.",
  "research.supernova.missing": "The list of supernovae is missing.",
  "research.supernova.missing.why":
    "It comes from the Bright Supernova pages, 3 MB, and then updates by itself every day.",
  "research.supernova.filterNeeded.why":
    "Supernovae are shot in V, B, R or I; green stands for V. This rig’s wheel has none of them.", // glifo-ok: text
  "research.supernova.credit": "List of {giorno} · Bright Supernova, D. Bishop", // glifo-ok: text
  "research.supernova.dropped.one": "1 supernova left the plan: it is no longer due that night.",
  "research.supernova.dropped": "{n} supernovae left the plan: they are no longer due that night.",
  "research.legend.supernova": "supernova",
  "research.kinds": "Kinds",
  "research.kinds.none": "No kind chosen.",
  "research.kinds.none.why": "Tick at least one kind above.",
  "research.moving.how": "First who needs measuring, then who sets first.",
  "research.moving.neo": "asteroid",
  "research.moving.comet": "comet",
  "research.moving.mag": "mag {mag}",
  "research.moving.rate": "{moto}\u{2033}/min",
  "research.moving.wanted": "More positions are useful for its orbit.",
  "research.moving.done": "Already shot on {giorno}: still useful, after the others.",
  "research.moving.toConfirm": "To confirm: data for personal use only, not to be published.",
  "research.moving.noRoom": "It cannot be shot in the hours the plan leaves free.",
  "research.moving.planned": "{nome} is in the plan.",
  "research.moving.noRoomFor": "{nome} cannot be shot in the hours the plan leaves free.",
  "research.moving.none": "No asteroid nor comet is within this setup's reach tonight.",
  "research.moving.none.why": "Try another night.",
  "research.moving.noFilter": "NEOs and comets need an L, V, G or R filter in the wheel.",
  "research.moving.noField": "NEOs and comets need this setup's focal length and camera.",
  "research.moving.missing": "NEOs and comets are missing.",
  "research.moving.missing.why":
    "They come from the Minor Planet Center, then update by themselves every 6 hours. To compute the positions it receives the station's coordinates, rounded to about 1 km.",
  "research.moving.download": "Download NEOs and comets",
  "research.moving.downloading": "Downloading NEOs and comets\u{2026}",
  "research.moving.failed.unreachable":
    "NEOs and comets not downloaded: the service does not answer. Check the network and retry.",
  "research.moving.failed.limited":
    "NEOs and comets not downloaded: the service got too many requests. Retry later.",
  "research.moving.failed.refused":
    "NEOs and comets not downloaded: the service refused the request.",
  "research.moving.failed.bad_answer":
    "NEOs and comets not downloaded: the answer is not the expected one. Retry later.",
  "research.moving.credit": "NEOs and comets read {quando} \u{00b7} Minor Planet Center",
  "research.moving.stale": "(the last try failed)",
  "research.moving.aria": "{nome}, {ore}",
  "research.moving.editor":
    "block {blocco} \u{00b7} altitude {da}\u{00b0}\u{2013}{a}\u{00b0} \u{00b7} {moto}\u{2033}/min",
  "research.moving.most": "At most {s} s: over it the object trails, or three frames do not fit.",
  "research.moving.exposure": "The exposure of {nome} goes from 1 to {s} seconds.",
  "research.moving.dropped.one":
    "1 NEO or comet left the plan: it can no longer be shot at that hour.",
  "research.moving.dropped":
    "{n} NEOs and comets left the plan: they can no longer be shot at that hour.",
  "research.refused.noRoom": "No room there: the change needs its time too, clear of the flip.",
  "research.refused.notUp":
    "The object cannot be shot at that hour: it is low, near the Moon, or it is not dark.",
  "research.total": "planned out of {buio} of dark",
  "research.nina": "N.I.N.A. reads this plan with the plugin’s Generate Research sequence button.", // glifo-ok: text
  "research.nina.label": "The plan for N.I.N.A.",
  "settings.night.group.research.u": "NEOs and comets, series",
  "settings.night.streak": "Trail allowed on a frame",
  "settings.night.auto.streak": "from the scale and your frames",
  "settings.night.field": "Part of the field it may cross",
  "settings.night.auto.field": "of the short side",
  "settings.night.unit.px": "px",
  "settings.night.unit.px.long": "pixels",
  "settings.night.unit.pct": "%",
  "settings.night.unit.pct.long": "per cent",
  "settings.night.researchFlip": "Meridian flip during Research series",
  "settings.night.researchFlip.hint":
    "No: the series stops before the flip. Yes: the flip may fall outside the eclipse, never inside.",
}
