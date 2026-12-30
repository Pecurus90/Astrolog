/**
 * The English texts of the **Night plan** page: a translation of `it-piano.ts`, same keys.
 */
export const enPiano = {
  "plan.loading": "Loading the night plan…", // glifo-ok: board glyph
  "plan.failed": "The plan does not load",
  "plan.failed.why":
    "AstroLog is not responding. Tonight’s plan stays saved and the plugin reads the last one it asked for: try again soon.", // glifo-ok: board glyph
  "plan.noSite.label": "A site is needed",
  "plan.noSite": "A site is needed: the plan depends on where you are.",
  "plan.proposals": "What to do tonight",
  "plan.proposals.n": "What to do tonight · {n}", // glifo-ok: board glyph
  "plan.proposals.how": "What closes first. +{pct}% for rejects.",
  "plan.proposals.noneHigh": "No project higher than {n} degrees tonight.",
  "plan.proposals.covered": "No project clear of the site\u2019s obstacles tonight.",
  "plan.proposals.noHours": "No project has hours left to shoot.",
  "plan.proposals.tooShort": "Tonight no project reaches the minimum time above the altitude.",
  "plan.left.no_goal": "{nome} is out of the plan: its goal hours are missing.",
  "plan.left.no_framing": "{nome} is out of the plan: its framing is missing.",
  "plan.left.no_filter":
    "{nome}: a row without a filter on a setup with a wheel, N.I.N.A. will use the mounted filter.",
  "plan.noDark": "No dark tonight.",
  "plan.night.label": "The night and the setup",
  "plan.mode": "Setup mode for this night",
  "plan.add": "Add",
  "plan.add.aria": "Add {nome} to the plan",
  "plan.add.noRoom": "There is no room for {nome} tonight: remove or shorten a block.",
  "plan.proposal.closes": "last {n} weeks in the good months",
  "plan.proposal.closesOne": "last week in the good months",
  "plan.proposal.toShoot": "to shoot",
  "plan.proposal.narrowFrom": "narrowband advised from {ora}",
  "plan.proposal.narrowAll": "narrowband advised all night",
  "plan.refused.candidate_not_found": "This project can no longer be planned tonight.",
  "plan.add.inPlan": "{nome} is already in the plan: lengthen or move its block.", // glifo-ok: testo
  "plan.add.notUp": "Tonight {nome} has no suitable hour in the free time.", // glifo-ok: testo
  "plan.refused.bad_rounds": "Frames per round go from {min} to {max}.",
  "plan.refused.bad_span": "The block has no start and end: try again.",
  "plan.refused.nothing_to_undo": "There is nothing to undo.",
  "plan.refused.block_not_found": "The block is gone: the plan has changed.",
  "plan.refused": "The plan did not respond: try again.",
  "plan.setup.blocks": "{setup} · {n} blocks", // glifo-ok: board glyph
  "plan.setup.block": "{setup} · 1 block", // glifo-ok: board glyph
  "plan.proposal.mosaic": "mosaic of {n} panels: all every night, the furthest behind first",
  "plan.proposal.noForecast": "hours of exposure without a forecast",
  "plan.proposal.planned": "in the plan · {ore}", // glifo-ok: board glyph
  "plan.moon.down": "the Moon does not count tonight",
  "plan.moon.one": "Moon at {n}° · {m}° needed", // glifo-ok: board glyph
  "plan.moon.many": "Moon at {n}° · {bande}", // glifo-ok: board glyph
  "plan.moon.yes": "yes",
  "plan.moon.no": "no",
  "plan.band.broad": "broad",
  "plan.band.oiii": "OIII",
  "plan.band.narrow": "narrow",
  "plan.verdict.none": "no forecast",
  "plan.verdict.night": "{esito} night",
  "plan.verdict.noExposure": "no hours of exposure in {b} of dark",
  "plan.count.row": "{f} {n} × {s} s = {h}", // glifo-ok: board glyph
  "plan.count.dither": "dither {n} × {s} s", // glifo-ok: board glyph
  "plan.count.download": "download {n} × {s} s", // glifo-ok: board glyph
  "plan.count.filter": "filter {s} s",
  "plan.count.filters": "filter {n} × {s} s", // glifo-ok: board glyph
  "plan.count.focus": "autofocus {n} × {s} s", // glifo-ok: board glyph
  "plan.count.flip": "flip {s} s",
  "plan.count.idle": "stays empty {h}",
  "plan.why.transit": "at transit {ora}",
  "plan.why.setting": "sinks below {n}° at {ora}", // glifo-ok: board glyph
  "plan.why.horizon": "drops behind the horizon at {ora}",
  "plan.why.ceiling": "rises above the high edge at {ora}",
  "plan.why.twilight": "{f} from nautical twilight, {ora}",
  "plan.why.moonFirst": "{f} before the Moon, {g} from {ora}",
  "plan.why.moonAfter": "{f} with the Moon, {g} after {ora}",
  "plan.conflict.overlap": "Overlaps {nome}.",
  "plan.conflict.below": "Below {n}° from {ora}.", // glifo-ok: board glyph
  "plan.conflict.horizon": "Behind the horizon from {ora}.",
  "plan.conflict.ceiling": "Above the high edge from {ora}.",
  "plan.conflict.moon": "Moon at {n}°: broadband needs {m}°.", // glifo-ok: board glyph
  "plan.conflict.flipPause": "The flip falls in the pause before the meridian.",
  "plan.step.cool": "cooling",
  "plan.step.unpark": "unpark",
  "plan.step.open": "opens the roof",
  "plan.step.slew": "slew and centring",
  "plan.step.focus": "autofocus",
  "plan.step.park": "park",
  "plan.step.close": "closes the roof",
  "plan.step.flat": "flats",
  "plan.step.flats": "flats for {n} filters",
  "plan.step.warm": "warming",
  "plan.part.start": "Start",
  "plan.part.change": "Change",
  "plan.part.close": "Close",
  "plan.totals.label": "Totals",
  "plan.totals.none": "No blocks",
  "plan.totals.plannedWord": "planned",
  "plan.totals.dark": "Dark {h}",
  "plan.totals.noDark": "No dark",
  "plan.totals.planned": "planned {h}",
  "plan.totals.plannedNone": "nothing planned",
  "plan.totals.overhead": "start, changes, close {h}",
  "plan.totals.overheadFlat": "start, changes, close with flats {h}",
  "plan.totals.free": "free {h}",
  "plan.totals.freeNone": "no free minutes",
  "plan.timeline.label": "Timeline",
  "plan.timeline": "The night",
  "plan.redo": "Redo the plan",
  "plan.complete": "Complete the plan",
  "plan.help": "Fixed hours, then what sets first.",
  "plan.conflicts.one": "1 conflict",
  "plan.conflicts.n": "{n} conflicts",
  "plan.row.plan": "Plan",
  "plan.row.weather": "Weather of the night, hour by hour",
  "plan.empty": "Drag a project here.",
  "plan.legend.dark": "dark {ore}",
  "plan.legend.noDark": "no dark",
  "plan.legend.moon": "Moon, dashed where it counts",
  "plan.legend.parts": "start, changes, flip, close",
  "plan.legend.partsFlat": "start, changes, flip, close with flats",
  "plan.legend.pause": "pause before the meridian",
  "plan.now": "now {ora}",
  "plan.transit": "transits {ora}",
  "plan.times.missing": "Enter the times of {setup} in Settings: {elenco}.",
  "plan.times.where": "Settings ↗", // glifo-ok: board glyph
  "plan.time.cool": "camera cooling",
  "plan.time.open": "roof opening",
  "plan.time.close": "roof closing",
  "plan.time.warm": "camera warming",
  "plan.time.filter": "filter change",
  "plan.time.dither": "dither with settle",
  "plan.time.download": "exposure download",
  "plan.time.focusEvery": "one autofocus every",
  "plan.time.flip": "meridian flip",
  "plan.time.flat": "flats and dark flats per filter",
  "plan.time.other": "a setup time",
  "plan.flip": "Flip zone · {ore}", // glifo-ok: board glyph
  "plan.remove": "Remove from the plan",
  "plan.rounds": "Frames per round",
  "plan.rounds.less": "{f}, one frame less per round",
  "plan.rounds.more": "{f}, one frame more per round",
  "plan.rounds.note": "from the hours to shoot · for tonight only", // glifo-ok: board glyph
  "plan.rounds.changed": "changed for tonight: the project does not change",
  "plan.editor.help":
    "Drag the block to move it, the edges to lengthen it. With the keys: ← → by 5 minutes, with Shift by 15; Delete removes it.", // glifo-ok: board glyph
  "plan.nina": "Changed the plan? Generate the sequence again in N.I.N.A.",
  "plan.asked": "Asked by the plugin at {ora}",
  "plan.changed": "Changed after the request: generate the sequence again.",
  "plan.events": "Tonight's events",
  "plan.events.how":
    "From the Planner's Events, for information only: they are not part of the plan.",
  "plan.events.none": "No event tonight.",
}
