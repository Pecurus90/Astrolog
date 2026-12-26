import { useState } from "react"

import {
  type CorpoDallAlto,
  type OrbitaDellOggetto,
  type OrbitaVista,
  useChiediOrbita,
  useOrbita,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { type Chiave, giorno, t } from "./i18n"
import { VoceDiLegenda, W } from "./RicercaCurva"
import { Attesa } from "./RicercaMisure"

// The drawing's height: the frame's halves, up and down.
const H = 470
// The object's ink: its orbit, its dot, its name.
const INCHIOSTRO = "var(--testo)"

// Each planet with its name, its colour and the size of its dot.
const PIANETI: Record<string, { l: Chiave; colore: string; r: number }> = {
  mercury: { l: "research.planet.mercury", colore: "var(--corpo-mercurio)", r: 2.5 },
  venus: { l: "research.planet.venus", colore: "var(--corpo-venere)", r: 4 },
  earth: { l: "research.planet.earth", colore: "var(--corpo-nettuno)", r: 4.5 },
  mars: { l: "research.planet.mars", colore: "var(--corpo-marte)", r: 3.5 },
  jupiter: { l: "research.planet.jupiter", colore: "var(--corpo-giove)", r: 7 },
  saturn: { l: "research.planet.saturn", colore: "var(--corpo-saturno)", r: 6 },
  uranus: { l: "research.planet.uranus", colore: "var(--corpo-urano)", r: 5 },
  neptune: { l: "research.planet.neptune", colore: "var(--corpo-nettuno)", r: 5 },
}

// Where a place in halves of the frame falls on the drawing, across.
const X = (x: number) => W / 2 + (x * H) / 2
// The same, up.
const Y = (y: number) => H / 2 - (y * H) / 2

/** The Solar system from above around an object (board `Ricerca`, `sistema`), a month at a time.
 *  Every place and orbit comes from the API, in halves of the frame. */
export function IlSistemaSolare({ id, nome }: { id: number; nome: string }) {
  const [mesi, setMesi] = useState(0)
  const letta = useOrbita(id, mesi)
  const o = letta.data?.orbit
  const quando = o?.at ? giorno(o.at) : null
  const titolo = quando ? t("research.orbit.on", { giorno: quando }) : t("research.orbit")
  return (
    <Carta colonne={7} padding="s-6 s-5" gap="s-4" etichetta={titolo}>
      <h2 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {titolo}
      </h2>
      {!letta.data ? (
        <Attesa fallita={letta.isError} riprova={() => void letta.refetch()} />
      ) : o ? (
        <>
          <DisegnoDellOrbita o={o} nome={nome} />
          <div className="al-riga al-a-capo al-spazio-3">
            <Passo l={t("research.orbit.before")} on={() => setMesi(mesi - 1)} />
            <Passo l={t("research.orbit.today")} on={() => setMesi(0)} />
            <Passo l={t("research.orbit.after")} on={() => setMesi(mesi + 1)} />
          </div>
          <span className="al-legenda">
            <VoceDiLegenda colore={INCHIOSTRO}>{nome}</VoceDiLegenda>
            <VoceDiLegenda colore="var(--corpo-nettuno)">
              {t("research.planet.earth")}
            </VoceDiLegenda>
          </span>
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t("research.orbit.source", { giorno: giorno(o.read_at) })}
          </span>
        </>
      ) : (
        <Mancante id={id} stato={letta.data.state} />
      )}
    </Carta>
  )
}

// A step in time.
function Passo({ l, on }: { l: string; on: () => void }) {
  return (
    <button type="button" onClick={on} className="al-bottone al-bottone--contorno">
      {l}
    </button>
  )
}

// Why there is no orbit; one never asked can be asked at once.
function Mancante({ id, stato }: { id: number; stato: OrbitaDellOggetto["state"] }) {
  const chiedi = useChiediOrbita(id)
  if (stato !== "unread")
    return (
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {t(stato === "unknown" ? "research.orbit.unknown" : "research.orbit.unnamed")}
      </span>
    )
  return (
    <>
      <Avviso
        tipo="riga"
        segno="?"
        titolo={t("research.orbit.unread")}
        azione={t(chiedi.isPending ? "research.orbit.asking" : "research.orbit.ask")}
        onAzione={() => {
          if (!chiedi.isPending) chiedi.mutate()
        }}
      />
      {chiedi.isError && <Avviso tipo="riga" titolo={t("research.orbit.failed")} />}
    </>
  )
}

// The points of an orbit as the path of a drawing.
const tratto = ({ path, closed }: CorpoDallAlto): string =>
  path
    .map(([x = 0, y = 0], i) => `${i ? "L" : "M"}${X(x).toFixed(1)} ${Y(y).toFixed(1)}`)
    .join("") + (closed ? "Z" : "")

/** The Sun in the middle, the planets and the object on their orbits. */
export function DisegnoDellOrbita({ o, nome }: { o: OrbitaVista; nome: string }) {
  if (!o.view)
    return (
      <span className="al-testo al-testo--piccolo al-testo--tenue">{t("research.orbit.far")}</span>
    )
  const { body, planets } = o.view
  return (
    <div className="al-ric__grafico al-interno">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        role="img"
        aria-label={t("research.orbit.aria", { nome })}
      >
        {planets.map((p) => (
          <path key={p.key} d={tratto(p)} fill="none" stroke="var(--linea)" />
        ))}
        <path d={tratto(body)} fill="none" stroke={INCHIOSTRO} strokeWidth={1.5} />
        <circle cx={X(0)} cy={Y(0)} r={6} fill="var(--sole)" />
        {planets.map((p) => {
          const come = PIANETI[p.key]
          return come && <Punto key={p.key} p={p} {...come} l={p.named ? t(come.l) : ""} />
        })}
        <Punto p={body} colore={INCHIOSTRO} r={5.5} l={nome} sopra />
      </svg>
    </div>
  )
}

// A body with its name beside it; the object's stands higher, clear of a planet's.
function Punto({
  p,
  colore,
  r,
  l,
  sopra = false,
}: {
  p: CorpoDallAlto
  colore: string
  r: number
  l: string
  sopra?: boolean
}) {
  return (
    <>
      <circle cx={X(p.x).toFixed(1)} cy={Y(p.y).toFixed(1)} r={r} fill={colore} />
      {l && (
        <text
          x={(X(p.x) + 10).toFixed(1)}
          y={(Y(p.y) + (sopra ? -4 : 10)).toFixed(1)}
          className="al-testo al-testo--nota"
          fill={sopra ? INCHIOSTRO : "var(--tenue)"}
        >
          {l}
        </text>
      )}
    </>
  )
}
