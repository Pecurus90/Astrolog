import type { Evento } from "./api/eventi"
import { useCampoDelCorpo, useCorpo, useSoleDiOggi } from "./api/solare"
import { oraDelSito, t, unisci } from "./i18n"
import { Etichetta } from "./PlannerEtichetta"
import {
  durataSulDisco,
  momento,
  nomeDellaLuna,
  nomeDelSatellite,
  oraDelMassimo,
  titoloDellEvento,
} from "./PlannerEventiDati"
import {
  type VistaDellEvento,
  avanzamentoDellOmbra,
  lineaSulDisco,
  raggioVisibile,
  sottoLEclisse,
  viaDelSatellite,
  vistaDellEvento,
} from "./PlannerEventiPosti"
import { fasiDellEvento } from "./PlannerEventiTesti"
import { type Punto, angolo, nomeDelCorpo, tintaDelCorpo } from "./PlannerSolareDati"
import { type Misure, useMisure } from "./PlannerSolareGesti"
import { LuneDiGiove } from "./PlannerSolareLune"
import { Globo, Rosa, rosaDa, Sensore, Sole } from "./PlannerSolareScena"

// the clip that keeps the Earth's shadow on the Moon
const RITAGLIO = "eventi-luna"

/** What each drawing over the sky is given. */
interface Disegno {
  e: Evento
  vista: VistaDellEvento
}

/** The way something goes over the disc. */
function Traccia({ da, a }: { da: Punto; a: Punto }) {
  return (
    <line
      x1={da.x}
      y1={da.y}
      x2={a.x}
      y2={a.y}
      stroke="var(--bianco)"
      strokeOpacity={0.8}
      strokeWidth={1.5}
      strokeDasharray="6 5"
    />
  )
}

/** A satellite with the way it goes, over the disc or beside it. */
function Passaggio({ e, vista, sito }: Disegno & { sito: string }) {
  const s = e.satellite
  if (!s) return null
  const { r } = vista.posto
  const via = viaDelSatellite(s, vista.k, r)
  return (
    <>
      <Traccia da={via.da} a={via.a} />
      <path
        d="M-10 -5L0 0L-10 5"
        transform={`translate(${via.a.x} ${via.a.y}) rotate(${via.giro})`}
        fill="none"
        stroke="var(--bianco)"
        strokeWidth={1.5}
      />
      <path
        d="M-.5 -.17H.5V.17H-.5ZM-.1 -.5H.1V.5H-.1Z"
        transform={`translate(${via.p.x} ${via.p.y}) rotate(${via.giro}) scale(${via.lato})`}
        fill={s.inside ? "var(--cielo-segno)" : "var(--bianco)"}
        stroke="var(--bianco)"
        strokeWidth={0.5}
        vectorEffect="non-scaling-stroke"
      />
      <Etichetta x={via.p.x} y={via.p.y + via.fuori * (via.lato / 2 + 18) + 4}>
        {unisci([
          nomeDelSatellite(s),
          angolo(s.size_arcsec),
          s.duration_s !== null && durataSulDisco(s.duration_s),
        ])}
      </Etichetta>
      {!s.inside && (
        <Etichetta x={0} y={-via.fuori * (r + 20) + 4}>
          {t("events.scene.beside", { sito })}
        </Etichetta>
      )}
    </>
  )
}

/** The Earth's shadow on the Moon, with the edges of its two parts. */
function OmbraDellaTerra({ e, vista }: Disegno) {
  const x = e.eclipse
  if (!x) return null
  const dove = { cx: x.cover[0] * vista.k, cy: x.cover[1] * vista.k }
  const bordo = (raggio: number, piena: boolean) => (
    <circle
      {...dove}
      r={raggio * vista.k}
      fill="none"
      stroke="var(--cielo-penombra)"
      strokeWidth={1.5}
      strokeOpacity={piena ? 1 : 0.6}
      strokeDasharray="6 5"
    />
  )
  return (
    <>
      <clipPath id={RITAGLIO}>
        <circle r={vista.posto.r} />
      </clipPath>
      <circle
        {...dove}
        r={x.cover_arcsec * vista.k}
        fill="var(--cielo-eclisse)"
        fillOpacity={0.6}
        clipPath={`url(#${RITAGLIO})`}
      />
      {bordo(x.cover_arcsec, true)}
      {x.penumbra_arcsec !== null && bordo(x.penumbra_arcsec, false)}
    </>
  )
}

/** The Moon on the Sun, or the Earth's shadow on the Moon, at the maximum. */
function Eclisse({ e, vista }: Disegno) {
  const x = e.eclipse
  if (!x) return null
  return (
    <>
      {e.body === "moon" ? (
        <OmbraDellaTerra e={e} vista={vista} />
      ) : (
        <circle
          cx={x.cover[0] * vista.k}
          cy={x.cover[1] * vista.k}
          r={x.cover_arcsec * vista.k}
          fill="var(--cielo-luna-eclisse)"
          stroke="var(--cielo-luna-bordo)"
        />
      )}
      <Etichetta x={0} y={sottoLEclisse(e, vista.k, vista.posto.r)}>
        {t("events.scene.maximum", { ora: oraDelMassimo(e) })}
      </Etichetta>
    </>
  )
}

/** The planet at the Moon's edge, where it vanishes and where it returns. */
function Occultazione({ e, vista }: Disegno) {
  const o = e.occultation
  if (!o) return null
  const r = raggioVisibile(o.planet_arcsec, vista.k)
  const { da, a } = lineaSulDisco(o.vanishes, o.returns, vista.k)
  const parola = (k: "vanishes" | "returns") => {
    const m = momento(e, k)
    // under the horizon it has no hour, as in the Dettagli
    const ora = m && m.altitude_deg >= 0 ? ` ${oraDelSito(m.at)}` : ""
    return `${t(`events.moment.${k}`)}${ora}`
  }
  const capo = (p: Punto, k: "vanishes" | "returns") => (
    <g transform={`translate(${p.x} ${p.y})`}>
      <circle r={r} fill={tintaDelCorpo(o.planet)} stroke="var(--nero)" strokeWidth={0.5} />
      <Etichetta x={p.x < 0 ? -r - 8 : r + 8} y={4} verso={p.x < 0 ? "end" : "start"}>
        {parola(k)}
      </Etichetta>
    </g>
  )
  return (
    <>
      <Traccia da={da} a={a} />
      {capo(da, "vanishes")}
      {capo(a, "returns")}
    </>
  )
}

/** The shadows' ways over Jupiter, each with its moon's name. */
function Ombre({ e, vista }: Disegno) {
  const { r } = vista.posto
  return e.shadows.map((s, i) => {
    const quota = avanzamentoDellOmbra(e, s.moon)
    const { da, a, li } = lineaSulDisco(s.enters, s.leaves, vista.k, quota)
    return (
      <g key={s.moon}>
        <Traccia da={da} a={a} />
        <circle cx={li.x} cy={li.y} r={r * 0.06} fill="var(--nero)" />
        <Etichetta x={0} y={i === 0 ? r + 24 : -r - 14}>
          {t("events.scene.shadow", { luna: nomeDellaLuna(s.moon) })}
        </Etichetta>
      </g>
    )
  })
}

/** Jupiter's moons beside the shadows; a shadow is drawn by its way. */
function LuneAccanto({ e, vista, box }: Disegno & { box: Misure }) {
  const lune = useCorpo(e.body, e.at, e.type === "shadow").data?.face?.moons ?? []
  return (
    <LuneDiGiove
      lune={lune.map((l) => ({ ...l, shadow: null }))}
      k={vista.k}
      r={vista.posto.r}
      rosa={rosaDa(box.w, vista.posto)}
    />
  )
}

/** The main body as it is then; a globe waits for its face. */
function Protagonista({ e, vista, box }: Disegno & { box: Misure }) {
  const sole = useSoleDiOggi(e.body === "sun" ? "white" : null)
  const faccia = useCorpo(e.body, e.at).data?.face
  if (e.body === "sun") return <Sole faccia={e.face} posto={vista.posto} box={box} sole={sole} />
  return faccia && <Globo corpo={e.body} faccia={faccia} posto={vista.posto} box={box} />
}

/** The second body of a meeting, and both names. */
function Coppia({ e, vista }: Disegno) {
  const { altro, posto, k } = vista
  if (!e.meeting || !altro) return null
  const r = raggioVisibile(e.meeting.other_arcsec, k)
  const rPrimo = raggioVisibile(e.face.diameter_arcsec, k)
  return (
    <>
      {rPrimo > posto.r && (
        // a planet too small for its globe
        <circle cx={posto.cx} cy={posto.cy} r={rPrimo} fill={tintaDelCorpo(e.body)} />
      )}
      <circle cx={altro.x} cy={altro.y} r={r} fill={tintaDelCorpo(e.meeting.other)} />
      <Etichetta x={altro.x + r + 8} y={altro.y + 4} verso="start">
        {nomeDelCorpo(e.meeting.other)}
      </Etichetta>
      <Etichetta x={posto.cx} y={posto.cy + rPrimo + 20}>
        {nomeDelCorpo(e.body)}
      </Etichetta>
    </>
  )
}

/** The event's moments, under its picture. */
function Momenti({ e }: { e: Evento }) {
  return (
    <div
      className="al-pannello al-pannello--sopra al-c-planner-eventi__strato-8"
      role="list"
      aria-label={t("events.moments")}
    >
      {fasiDellEvento(e).map((f) => (
        <span key={f.l} className="al-c-planner-eventi__colonna-7" role="listitem">
          <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">{f.l}</span>
          <b className="al-testo al-testo--medio al-testo--forte al-testo--di-fila">{f.v}</b>
        </span>
      ))}
    </div>
  )
}

/** The setup's field on the event's body, at its instant; null: no setup, or not yet. */
function useCampoDellEvento(e: Evento, rig_id: number | null) {
  const campo = useCampoDelCorpo(
    e.body,
    {
      at: e.at,
      rig_id,
      trial: null,
      factor: 1,
      filter: "none",
      rotation_deg: 0,
      mosaic: { overlap_pct: 0 },
    },
    rig_id !== null,
  ).data
  // the frame of the body before is not this one's
  return campo && campo.body === e.body ? campo : null
}

/**
 * **The event in the setup's field** (tavola v139 PlannerEventi2 17-20): the disc as it is then,
 * what crosses, hides or covers it where the backend says, the sensor to scale, its moments below.
 */
export function ScenaDellEvento({
  e,
  sito,
  rig,
}: {
  e: Evento
  sito: string
  /** The setup whose field is drawn. */
  rig: { id: number; title: string } | null
}) {
  const { ref, box } = useMisure()
  const campo = useCampoDellEvento(e, rig?.id ?? null)
  const vista = vistaDellEvento(e, campo, box)
  const { posto } = vista
  return (
    <>
      <div
        ref={ref}
        role="img"
        aria-label={t("events.scene", { evento: titoloDellEvento(e) })}
        className="al-c-planner-eventi__strato-4"
      >
        {box.w > 0 && (
          <>
            <Protagonista e={e} vista={vista} box={box} />
            <svg
              width={box.w}
              height={box.h}
              aria-hidden="true"
              className="al-c-planner-eventi__scena"
            >
              <g transform={`translate(${posto.cx} ${posto.cy})`}>
                <Eclisse e={e} vista={vista} />
                <Occultazione e={e} vista={vista} />
                <Ombre e={e} vista={vista} />
                <LuneAccanto e={e} vista={vista} box={box} />
                <Passaggio e={e} vista={vista} sito={sito} />
              </g>
              <Coppia e={e} vista={vista} />
              {vista.campo && <Sensore campo={vista.campo} nome={rig?.title ?? ""} vista={vista} />}
              <Rosa largo={box.w} />
            </svg>
          </>
        )}
      </div>
      <Momenti e={e} />
    </>
  )
}
