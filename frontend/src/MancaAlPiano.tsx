import { useNavigate } from "react-router"

import type { GearList as Pagina, RigOnPage as Setup } from "./api/tipi"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { elencoDeiDati, type Manca } from "./datiDelPiano"
import { type Chiave, maiuscola, t } from "./i18n"
import type { Parte } from "./PartiDelSetup"

/** "Mancano {n} dati al piano": the sign on a setup, in the index and in its own detail. */
const detto = (n: number) => t("gear.plan.missing", { n })

/** The warning sign of a setup whose night plans lack something; none when nothing does. */
export function PallinoDelPiano({ setup }: { setup: Setup }) {
  if (setup.plan_missing.length === 0) return null
  return (
    // the outline of the board's "da indicare": on the card's own ground a filled one is not seen
    <Pillola esito="contorno" dimensione="micro" classe="al-attr__riga-11">
      <span aria-hidden="true">?</span>
      {detto(setup.plan_missing.length)}
    </Pillola>
  )
}

// one line of the card: whose data they are, which ones, and the gesture that leads there
interface Riga {
  k: string
  chi: string
  cosa: Manca[]
  vai: () => void
}

/** Where a datum no piece's card holds is written. */
type Dove = "notte" | "filtri" | "ruota" | "setup"
// the name of each place, as its page or card calls itself
const CHI: Record<Dove, Chiave> = {
  notte: "nav.plan",
  filtri: "ui.word.filters",
  ruota: "gear.parts",
  setup: "nav.review",
}

/** The camera makes the setup: the files' silence on it is answered in Da confermare. */
function doveSiScrive(m: Manca): Dove {
  if (m.where === "night") return "notte"
  if (m.what === "filter_wheel") return "ruota"
  return m.what === "filters" || m.what === "place" ? "filtri" : "setup"
}

/**
 * What the N.I.N.A. plans of a setup lack (Marco 21/12), each line leading where it is written: a
 * piece's card, a part, the filters, the night in Impostazioni. Without anything missing, no card.
 */
export function MancaAlPiano({
  pagina,
  setup: r,
  onVai,
  onParte,
  onFiltri,
}: {
  pagina: Pagina
  setup: Setup
  onVai: (pezzo: number) => void
  onParte: (p: Parte) => void
  onFiltri: () => void
}) {
  const vai = useNavigate()
  if (r.plan_missing.length === 0) return null
  const ruota = r.plan_missing.find((m) => m.what === "slots")?.piece_id
  // no places to fill until the wheel says how many it has
  const aiFiltri = () => (ruota ? onVai(ruota) : onFiltri())
  const gesti: Record<Dove, () => void> = {
    notte: () => void vai(`/impostazioni/nina?setup=${r.id}`),
    filtri: aiFiltri,
    ruota: () => onParte("filter_wheel"),
    setup: () => void vai("/da-confermare"),
  }
  const righe: Riga[] = []
  for (const m of r.plan_missing) {
    const pezzo = pagina.instruments.find((p) => p.id === m.piece_id)
    const dove = doveSiScrive(m)
    const k = pezzo ? `p${pezzo.id}` : dove
    const gia = righe.find((x) => x.k === k)
    if (gia) gia.cosa.push(m)
    else if (pezzo) righe.push({ k, chi: pezzo.name, cosa: [m], vai: () => onVai(pezzo.id) })
    else righe.push({ k, chi: maiuscola(t(CHI[dove])), cosa: [m], vai: gesti[dove] })
  }
  return (
    <section className="al-attr__colonna-15 al-fondo--carta al-angolo-5" aria-labelledby="dt-manca">
      <h3 className="al-riga al-spazio-3 al-testo al-testo--grande al-testo--forte" id="dt-manca">
        <Pillola forma="segno" esito="mancante" />
        {detto(r.plan_missing.length)}
      </h3>
      <ul className="al-attr__colonna-17" aria-labelledby="dt-manca">
        {righe.map((x) => (
          <li
            key={x.k}
            className="al-attr__colonna-18 al-separato al-separato--riga"
            data-manca={x.k}
          >
            <a className="al-testo al-testo--testo al-testo--forte" href="#" onClick={gesto(x.vai)}>
              {x.chi} <span aria-hidden="true">↗</span> {/* glifo-ok: the board's arrow */}
            </a>
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {elencoDeiDati(x.cosa)}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
