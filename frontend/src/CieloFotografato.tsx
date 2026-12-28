import type { CSSProperties } from "react"

import { numero, t } from "./i18n"
import { type Cielo, NOMI } from "./PlannerInquadraCielo"
import type { Inquadra } from "./PlannerInquadraStato"

// Aladin Lite's home, whose link its authors ask to keep beside the logo.
const ALADIN = "https://aladin.cds.unistra.fr/"
// The credit its authors ask, a name in every language.
const AUTORI = "CDS Aladin Sky Atlas, Unistra/CNRS"

/** Aladin's frame under the field, its middle on the field's centre (ADR 0057). Hidden until the
 *  map's first tile: the schema stays in its place. */
export function CieloFotografato({ q }: { q: Inquadra }) {
  const { cielo, d, box } = q
  if (!cielo.attivo || box.w === 0) return null
  const { w, h } = cielo.quadro
  return (
    <iframe
      ref={cielo.cornice}
      src="/cielo.html"
      title={t("planner.sky.frame")}
      tabIndex={-1}
      // no border of its own, or the sky sits 2 px off the field
      frameBorder={0}
      className="al-plan__foto-aladin al-opacita"
      style={
        {
          "--foto-x": `${d.cx - w / 2}px`,
          "--foto-y": `${d.cy - h / 2}px`,
          "--foto-l": `${w}px`,
          "--foto-a": `${h}px`,
          "--opacita": cielo.stato === "arrivata" ? 1 : 0,
        } as CSSProperties
      }
    />
  )
}

/** "Immagine di Aladin": the eight maps (tavola v139 Planner 143). */
export function SceltaDellaMappa({ cielo }: { cielo: Cielo }) {
  if (cielo.scelta === null || cielo.stato === "senza") return null
  return (
    <select
      className="al-tendina al-tendina--tondo al-plan__immagine"
      aria-label={t("planner.sky.choose")}
      value={cielo.scelta}
      onChange={(e) => cielo.scegli(e.target.value)}
    >
      {cielo.mappe.map((m) => (
        <option key={m.key} value={m.key}>
          {t(NOMI[m.key])}
        </option>
      ))}
    </select>
  )
}

/** The fade between DSS2 and the map chosen, whose name is above it. */
export function Dissolvenza({ cielo }: { cielo: Cielo }) {
  const { dissolvenza: x, stato } = cielo
  if (!x || stato !== "arrivata") return null
  return (
    <label className="al-plan__riga-26 al-cliccabile al-filo al-fondo--carta al-angolo-pillola al-testo al-testo--piccolo al-testo--pieno">
      <span>{t("planner.sky.fade.from")}</span>
      <input
        type="range"
        className="al-cursore"
        aria-label={t("planner.sky.fade", { mappa: x.nome })}
        aria-valuetext={`${numero(x.quota)}%`}
        min={0}
        max={100}
        step={5}
        value={x.quota}
        onChange={(e) => x.cambia(Number(e.target.value))}
      />
    </label>
  )
}

/** The sky's bottom right (tavola v139 Planner 165): why DSS2 took the place of the map chosen and,
 *  once the photo is there, Aladin's link with the map's author and licence. */
export function CreditoDelCielo({
  cielo,
  stretto = false,
}: {
  cielo: Cielo
  /** No room beside the ruler: over it. */
  stretto?: boolean
}) {
  const arrivata = cielo.stato === "arrivata"
  if (cielo.stato === "senza" || (!arrivata && !cielo.copre)) return null
  return (
    <span className="al-plan__strato-39" data-stretto={stretto}>
      <span className="al-cliccabile">
        {cielo.copre && <span role="status">{cielo.copre}</span>}
        {arrivata && (
          <>
            {cielo.copre && <br />}
            <a href={ALADIN} target="_blank" rel="noreferrer">
              {AUTORI}
            </a>
            {" \u{00b7} "}
            {cielo.credito}
          </>
        )}
      </span>
    </span>
  )
}
