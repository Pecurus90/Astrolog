import { type ComponentProps, type RefObject, useEffect, useState } from "react"

import type { ListRow, PlannerObject } from "./api/planner"
import type { TonightOut as Stanotte } from "./api/tipi"
import type { Vista } from "./api/cupola"
import type { Cupola as LaCupola, FaseLunare } from "./Cupola"
import { CupolaBarra } from "./CupolaBarra"
import { AvvisoSottoOrizzonte, ComandiDellaCupola, LegendaDellaCupola } from "./CupolaComandi"
import type { DatiDellaCupola } from "./CupolaDati"
import type { Ora } from "./CupolaOra"
import type { Notte } from "./cupola/conti"
import type { Motore } from "./cupola/motore"
import { t } from "./i18n"

// [T] Planner v139 `_sposta`: half the room the list takes on the right, px
const META_DELLA_LISTA = 218

/** The dome's file, three.js with it: asked when the Planner opens, not with the app. */
function useCupolaPigra() {
  const [arrivata, setArrivata] = useState<{ Cupola: typeof LaCupola } | "mancata" | null>(null)
  useEffect(() => {
    let via = false
    import("./Cupola").then(
      (m) => !via && setArrivata(m),
      () => !via && setArrivata("mancata"),
    )
    return () => void (via = true)
  }, [])
  return arrivata
}

/** What stands in the middle of the sky while there is no drawing: why, and how to try again. */
function AlCentro({ detto, onRiprova }: { detto: string; onRiprova?: (() => void) | null }) {
  return (
    <div className="al-plan__strato-2" role="status">
      <span className="al-testo al-testo--testo al-testo--su-cielo-tenue">{detto}</span>
      {onRiprova && (
        <button
          type="button"
          className="al-bottone al-bottone--pieno al-bottone--cielo al-cliccabile"
          onClick={onRiprova}
        >
          {t("action.retry")}
        </button>
      )}
    </div>
  )
}

// the sky's part of the page
interface Props {
  c: DatiDellaCupola
  stanotte: Stanotte | undefined
  vista: Vista
  /** The view changed by itself: a zoom past the dome, the end of a flight. */
  onVista: (v: Vista) => void
  /** The user asks a view. */
  onComando: (v: Vista) => void
  /** The object chosen, once its data is here. */
  oggetto: PlannerObject | null
  /** The column on the right is open: the sky moves aside. */
  lista: boolean
  motore: RefObject<Motore | null>
  onScelto: ComponentProps<typeof LaCupola>["onScelto"]
}

/**
 * The Planner's sky on the desktop (carta.md, "La cupola"): the dome, its controls, the legend, the
 * notice of an object under the horizon and the night's bar. The list and the card are the page's.
 */
export function CupolaCielo({ c, stanotte, ...altro }: Props) {
  const pigra = useCupolaPigra()
  if (pigra === "mancata")
    return <AlCentro detto={t("planner.dome.failed")} onRiprova={() => window.location.reload()} />
  if (c.riprova) return <AlCentro detto={t("state.unreachable")} onRiprova={c.riprova} />
  const { stato, ora, notte } = c
  if (pigra && stato && ora && notte && stanotte)
    return (
      <Acceso {...altro} c={c} pronto={{ Cupola: pigra.Cupola, stato, ora, notte, stanotte }} />
    )
  // no night to turn: the page's own notice says why
  return stanotte && !stanotte.chart ? null : <AlCentro detto={t("planner.dome.loading")} />
}

/** What the drawing cannot do without. */
interface Pronto {
  Cupola: typeof LaCupola
  stato: NonNullable<DatiDellaCupola["stato"]>
  ora: Ora
  notte: Notte
  stanotte: Stanotte
}

// The dome lit, with everything over it.
function Acceso({
  c,
  pronto: { Cupola, stato, ora, notte, stanotte },
  vista,
  onVista,
  onComando,
  oggetto,
  lista,
  motore,
  onScelto,
}: Omit<Props, "stanotte"> & { pronto: Pronto }) {
  const volta = (r: ListRow) =>
    // the sky is at the new hour only after this draw
    requestAnimationFrame(() => motore.current?.volta(r.ra_deg, r.dec_deg))
  return (
    <>
      <Cupola
        carta={stato.carta}
        viaLattea={c.viaLattea}
        stato={stato}
        vista={vista}
        sposta={lista ? META_DELLA_LISTA : 0}
        sito={stanotte.site?.name ?? ""}
        luna={faseDi(stanotte)}
        motore={motore}
        onVista={onVista}
        onCielo={c.guarda}
        onScelto={onScelto}
      />
      <ComandiDellaCupola
        c={c}
        vista={vista}
        onVista={onComando}
        onZoom={(passo) => motore.current?.zoom(passo)}
      />
      {oggetto && vista !== "sphere" && (
        <Sotto c={c} ora={ora} oggetto={oggetto} onVista={onComando} onVolta={volta} />
      )}
      <LegendaDellaCupola c={c} lista={lista} />
      <CupolaBarra ora={ora} notte={notte} stanotte={stanotte} zona={c.zona} />
    </>
  )
}

// The Moon's phase as the dome draws it.
const faseDi = ({ moon }: Stanotte): FaseLunare =>
  moon && {
    pct: moon.illumination_pct,
    lato: moon.lit_side === "right" ? "destra" : "sinistra",
  }

// The notice, while the object is under the horizon; closed by hand, it stays closed for it.
function Sotto({
  c,
  ora,
  oggetto,
  onVista,
  onVolta,
}: {
  c: DatiDellaCupola
  ora: Ora
  oggetto: PlannerObject
  onVista: (v: Vista) => void
  onVolta: (r: ListRow) => void
}) {
  const [chiuso, setChiuso] = useState<string | null>(null)
  const { row } = oggetto
  const qui = c.adesso(row)
  if (qui?.giudizio !== "sotto" || chiuso === row.key) return null
  return (
    <AvvisoSottoOrizzonte
      oggetto={oggetto}
      adesso={qui}
      onOra={(t) => {
        ora.metti(t)
        onVolta(row)
      }}
      onSfera={() => onVista("sphere")}
      onChiudi={() => setChiuso(row.key)}
    />
  )
}
