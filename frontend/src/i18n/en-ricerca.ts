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
  "research.none.why": "Try another night, or look for a star by name.",
  "research.add": "Add object",
  "research.add.placeholder": "Algol, U Cep…", // glifo-ok: text
  "research.minimum": "minimum {ora} · eclipsing binary", // glifo-ok: text
  "research.star": "mag {da}–{a} · last minimum measured in {anno}", // glifo-ok: text
  "research.planned": "✓ in the plan", // glifo-ok: board sign
  "research.clash": "Overlaps {nome}: left out.",
  "research.clash.change": "No time to change over with {nome}: left out.",
  "research.more": "Load more",
  "research.found.none": "“{nome}” is not in the list of eclipsing binaries.", // glifo-ok: text
  "research.found.done": "{nome} is already done, on {giorno}: it can be shot again.",
  "research.found.planned": "{nome} is in the plan, minimum at {ora}.",
  "research.found.tonight": "The minimum of {nome} is at {ora}.",
  "research.found.clash": "The minimum at {ora} overlaps {altro}.",
  "research.found.change":
    "Between the minimum at {ora} and {altro} there is no time to change over.",
  "research.miss.no_minimum": "{nome} has no minimum this night.",
  "research.miss.day": "The minimum of {nome} at {ora} is not all in the dark.",
  "research.miss.low": "The minimum of {nome} at {ora} is too low, or behind the site’s obstacles.", // glifo-ok: text
  "research.miss.base":
    "The minimum of {nome} at {ora} lacks half an hour of baseline before and after the eclipse.",
  "research.miss.flip": "The meridian flip falls in the minimum of {nome} at {ora}.",
  "research.miss.exposure": "{nome} is too bright or too faint for this rig.",
  "research.next": "The next one that can be shot whole is on {giorno} at {ora}.",
  "research.next.none": "In the next twelve months none of its minima can be shot whole from here.",
  "research.timeline.how": "Each minimum at its own hour: blocks do not move.",
  "research.block.aria": "{nome}, minimum {ora}, from {da} to {a}",
  "research.block.minimum": "minimum {ora}",
  "research.legend.altitude": "altitude above the horizon",
  "research.legend.minimum": "predicted minimum",
  "research.editor": "minimum {ora} ± {err} min · block {blocco}, fixed hour · altitude {da}°–{a}°", // glifo-ok: text
  "research.exposure": "Exposure",
  "research.exposure.aria": "Exposure of {nome}, seconds",
  "research.series": "{n} frames in {filtro}, no dither",
  "research.series.bare": "{n} frames, no dither",
  "research.exposure.frames":
    "Exposure from your frames in {filtro}: zero point, FWHM and noise. If you change it, it holds for this night.",
  "research.exposure.start":
    "Starting exposure: there are not enough measured frames with this filter yet. If you change it, it holds for this night.",
  "research.exposure.hand":
    "Exposure written by you, it holds for this night. Empty goes back to the computed one.",
  "research.exposure.refused": "The exposure goes from 1 second to 30 minutes.",
  "research.dropped.one": "1 minimum that can no longer be shot whole left the plan.",
  "research.dropped": "{n} minima that can no longer be shot whole left the plan.",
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
