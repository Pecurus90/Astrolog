import type { components } from "./schema"

// The schema shapes read by more than one file, under their schema names: one alias each.
type Schemi = components["schemas"]

// One filter row of Crea's proposal: goal, exposure, camera settings, done and left.
export type CreateRow = Schemi["CreateRow"]
// One of the user's filters with a known band, offered as an answer in Da confermare.
export type FilterCandidate = Schemi["FilterCandidate"]
// An owned filter on the Gear page, with the band it lets through.
export type FilterOnPage = Schemi["FilterOnPage"]
// A filter row as Inquadra sends it back to Crea after an edit.
export type FilterRowIn = Schemi["FilterRowIn"]
// Answer of `GET /gear`: pieces, rigs, filters, each kind's card fields; the Gear page's data.
export type GearList = Schemi["GearList"]
// A project's goal row as sent, for a panel; camera settings left out keep the row's.
export type GoalIn = Schemi["GoalIn"]
// A piece of gear on the Gear page: its card, how much it served, what it took.
export type InstrumentOnPage = Schemi["InstrumentOnPage"]
// Which kind of piece: optics, camera, mount, reducer, focuser, guide scope, ...
export type InstrumentKind = InstrumentOnPage["kind"]
// A Da confermare card asking which object a group of frames shows.
export type ObjectCard = Schemi["ObjectCard"]
// A place found by name when creating a site: a candidate, not yet a site.
export type PlaceOut = Schemi["PlaceOut"]
// Answer of `POST /folders/probe`: reachable, FITS counted, overlaps, a moved folder found.
export type ProbeOut = Schemi["ProbeOut"]
// A project's card in Progetti: its row plus hours per filter, nights, plan, months, measures.
export type ProjectDetail = Schemi["ProjectDetail"]
// An object and rig of the first reading without a project: Finito or In corso, in Da confermare.
export type ProjectOffer = Schemi["ProjectOffer"]
// The allowed values of a setting's number, both ends included; the settings forms check it.
export type Range = Schemi["Range"]
// A rig's derived numbers: focal ratio, sampling, field, coverage, guiding, backfocus, load.
export type RigNumbers = Schemi["RigNumbers"]
// A rig on the Gear page: its parts, how much it served, how much sky it frames.
export type RigOnPage = Schemi["RigOnPage"]
// A discard row as sent: measure, kind, comparison; for a group's draft or a setup's start.
export type RuleIn = Schemi["RuleIn"]
// An observing site in Impostazioni: coordinates, elevation, time zone, sky, horizon.
export type SiteOut = Schemi["SiteOut"]
// Answer of `GET /tonight`: the night date, site, Moon and sky bands; Dashboard and Planner.
export type TonightOut = Schemi["TonightOut"]
// Answer of `GET /weather`: the home site's next nights for a model; Meteo and Dashboard.
export type WeatherOut = Schemi["WeatherOut"]
// A filter's passband letter: L, R, G, B, HA, HB, OIII, SII.
export type Band = Schemi["BandIn"]["band"]
