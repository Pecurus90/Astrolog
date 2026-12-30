import type { ReactNode } from "react"

import type { EventiDelCielo, Evento, PassaggioDiSatellite } from "./api/eventi"
import { Carta } from "./componenti/Carta"
import { scarica } from "./componenti/scarica"
import { Pillola } from "./componenti/Pillola"
import { dataLunga, giornoIso, gradi, quantoManca, t, unisci } from "./i18n"
import { versoDi } from "./PlannerDati"
import { calendarioDellEvento } from "./PlannerEventiCalendario"
import { chilometri, titoloDellEvento } from "./PlannerEventiDati"
import { OrologioDelComputer } from "./PlannerEventiOrologio"
import { schemaDellaStriscia } from "./PlannerEventiPosti"
import {
  type Dato,
  type Giudizio,
  altezzaDi,
  contattiDellEvento,
  giudiziDellEvento,
  meteoDellEvento,
  noteDellEvento,
  numeriDellEvento,
  oraDetta,
} from "./PlannerEventiTesti"

/** A verdict as a small pill. */
const Verdetto = ({ g }: { g: Giudizio }) => <Pillola {...g} dimensione="piccola" acapo />

/** A label and its value at the two ends of a line. */
function Fatto({ l, children }: { l: string; children: ReactNode }) {
  return (
    <span className="al-riga al-riga--estesa al-tra al-spazio-4 al-testo al-testo--piccolo">
      <span className="al-testo--tenue">{l}</span>
      <span>{children}</span>
    </span>
  )
}

/** The event as a file every calendar opens. */
function AggiungiAlCalendario({ e, sito }: { e: Evento; sito: string }) {
  const salva = () => {
    const file = calendarioDellEvento(e, sito, Date.now())
    scarica(`${e.id}.ics`, new Blob([file], { type: "text/calendar;charset=utf-8" }))
  }
  return (
    <button
      type="button"
      className="al-bottone al-bottone--tenue al-c-planner-eventi__testo-37"
      onClick={salva}
    >
      {t("events.calendar")}
    </button>
  )
}

/** **Quando** (tavola v139 PlannerEventi2 36-41): how far it is, what it is, whether it is seen
 *  from here, how high, under which clouds. */
export function CartaDelConto({
  e,
  dati,
  adesso,
}: {
  e: Evento
  dati: EventiDelCielo
  adesso: number
}) {
  const passato = Date.parse(e.at) < adesso
  const meteo = meteoDellEvento(e)
  return (
    <Carta etichetta={t("solar.when")} padding="s-5" gap="s-4">
      <span className="al-colonna al-spazio-1">
        <b className="al-testo al-testo--numero-enorme">{quantoManca(e.at, adesso)}</b>
        <b className="al-testo al-testo--medio al-testo--forte">{titoloDellEvento(e)}</b>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {unisci([dataLunga(giornoIso(e.at)), oraDetta(e)])}
        </span>
      </span>
      <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
        {giudiziDellEvento(e, dati.min_altitude_deg).map((g) => (
          <Verdetto key={g.testo} g={g} />
        ))}
      </span>
      <div className="al-c-planner-eventi__colonna-14 al-separato">
        <Fatto l={altezzaDi(e)}>{gradi(e.altitude_deg)}</Fatto>
        {!passato && (
          <Fatto l={t("events.clouds")}>
            {meteo ? <Verdetto g={meteo} /> : t("events.clouds.none")}
          </Fatto>
        )}
        {!passato && e.satellite && <OrologioDelComputer />}
      </div>
      {!passato && <AggiungiAlCalendario e={e} sito={dati.site ?? ""} />}
    </Carta>
  )
}

/** **Dove metterti**: how far the centre line is and which way, drawn across the strip. */
function DoveMettersi({ s, sito }: { s: PassaggioDiSatellite; sito: string }) {
  const { mezza, sito: y } = schemaDellaStriscia(s, 40)
  return (
    <div className="al-c-planner-eventi__colonna-16">
      <b className="al-testo al-testo--testo al-testo--forte">{t("events.place")}</b>
      <span className="al-testo al-testo--piccolo">
        {t("events.place.line", { d: chilometri(s.line_km), verso: versoDi(s.line_bearing_deg) })}
      </span>
      <svg viewBox="0 0 360 120" className="al-c-planner-eventi__schema" aria-hidden="true">
        <g transform="translate(0 60)">
          <rect
            y={-mezza}
            width={360}
            height={2 * mezza}
            fill="var(--accento)"
            fillOpacity={0.22}
          />
          <line x2={360} stroke="var(--testo)" strokeOpacity={0.7} strokeDasharray="6 5" />
          <text x={354} y={y > 0 ? -7 : 16} textAnchor="end" fill="var(--tenue)">
            {t("events.strip.line")}
          </text>
          <circle cx={24} cy={y} r={5} fill="var(--testo)" />
          <text x={36} y={y > 0 ? y + 12 : y} fill="var(--testo)" data-peso="forte">
            {sito}
          </text>
        </g>
      </svg>
    </div>
  )
}

/** A moment with its hour and its altitude. */
function Contatto({ k }: { k: ReturnType<typeof contattiDellEvento>[number] }) {
  return (
    <span className="al-c-planner-eventi__griglia-7 al-testo al-testo--piccolo">
      <span className="al-tinta--tenue">{k.l}</span>
      <b className="al-testo al-testo--forte">{k.v}</b>
      <span className="al-testo--a-destra al-tinta--tenue">{k.alt}</span>
    </span>
  )
}

/** A number under its label. */
function Numero({ n }: { n: Dato }) {
  return (
    <span className="al-colonna al-spazio-1 al-riducibile">
      <span className="al-testo al-testo--nota al-testo--tenue">{n.l}</span>
      <b className="al-testo al-testo--medio al-testo--forte">{n.v}</b>
      {n.s && <span className="al-testo al-testo--nota al-testo--tenue">{n.s}</span>}
    </span>
  )
}

/** **Dettagli** (tavola v139 PlannerEventi2 42-60): where to stand, the contacts, the numbers, how
 *  old the orbit is and who to thank. */
export function CartaDeiDettagli({
  e,
  sito,
  credito,
}: {
  e: Evento
  sito: string
  /** Who made the picture of the body. */
  credito: string | null
}) {
  const contatti = contattiDellEvento(e)
  return (
    <Carta etichetta={t("events.details")} padding="s-5" gap="s-5">
      {e.satellite && <DoveMettersi s={e.satellite} sito={sito} />}
      {contatti.length > 0 && (
        <div className="al-colonna">
          {contatti.map((k) => (
            <Contatto key={k.l} k={k} />
          ))}
        </div>
      )}
      <div className="al-c-planner-eventi__griglia-8">
        {numeriDellEvento(e).map((n) => (
          <Numero key={n.l} n={n} />
        ))}
      </div>
      {noteDellEvento(e, credito).map((n) => (
        <span key={n} className="al-testo al-testo--nota al-testo--tenue">
          {n}
        </span>
      ))}
    </Carta>
  )
}
