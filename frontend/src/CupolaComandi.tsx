import { type CSSProperties, useState } from "react"

import type { Vista } from "./api/cupola"
import { Filtri, type GruppoFiltri } from "./componenti/Filtri"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Adesso, DatiDellaCupola } from "./CupolaDati"
import { SFUMATURA } from "./cupola/calore"
import type { Giudizio } from "./cupola/conti"
import { VOCI } from "./cupola/segni"
import { type Chiave, gradi, oraDelSito, oraNelFuso, oreEMinuti, t } from "./i18n"
import type { PlannerObject } from "./api/planner"
import { GRUPPI } from "./PlannerInquadraOggetti"
import { Quanti, tinta, vociDeiGruppi } from "./PlannerInquadraQui"

// [T] Planner v139 `viste`: each view with its icon
const VISTE: readonly [Vista, string][] = [
  ["inside", "occhio"],
  ["dome", "cupola"],
  ["sphere", "sfera"],
]
// [T] cupola.js `zoom` from the buttons: a third more or less
const PASSO = 1.35

// each judgement's word and colour
const GIUDIZI: Record<Giudizio, { esito: "buona" | "incerta" | "non adatta"; l: Chiave }> = {
  sotto: { esito: "non adatta", l: "planner.stand.below" },
  coperto: { esito: "non adatta", l: "planner.stand.hidden" },
  basso: { esito: "incerta", l: "planner.stand.low" },
  alto: { esito: "buona", l: "planner.stand.high" },
}

/** How an object stands at the hour shown: high, low, behind the site's edges, under the horizon. */
export function PillolaDiAdesso({ giudizio }: { giudizio: Giudizio }) {
  const { esito, l } = GIUDIZI[giudizio]
  return <Pillola esito={esito} testo={t(l)} dimensione="piccola" classe="al-fisso" />
}

/** Over the sky, top left (tavola v139 Planner 24-34): the view, "Mostra", closer and away. */
export function ComandiDellaCupola({
  c,
  vista,
  onVista,
  onZoom,
}: {
  c: DatiDellaCupola
  vista: Vista
  onVista: (v: Vista) => void
  onZoom: (passo: number) => void
}) {
  const [aperto, setAperto] = useState(false)
  const voci: GruppoFiltri = {
    l: t("planner.dome.show.what"),
    forma: "spunta",
    misura: "piccola",
    opz: VOCI.map((v) => ({
      l: t(`planner.dome.show.${v}` as Chiave),
      sel: c.mostra[v],
      on: () => c.gira(v),
    })),
  }
  return (
    <div className="al-plan__strato-3">
      <PillolaScelta
        forma="segmentato"
        ruolo="radio"
        etichetta={t("planner.dome.view")}
        opzioni={VISTE.map(([v, segno]) => ({
          l: t(`planner.dome.${v}` as Chiave),
          titolo: t(`planner.dome.${v}.what` as Chiave),
          icona: segno,
          sel: v === vista,
          on: () => onVista(v),
        }))}
      />
      <div className="al-plan__mostra">
        <Filtri
          parte="bottone"
          etichetta={t("planner.dome.show")}
          attivi={VOCI.filter((v) => c.mostra[v]).length}
          aperto={aperto}
          onApri={() => setAperto(!aperto)}
        />
        {aperto && (
          <div className="al-pannello al-pannello--sopra al-plan__mostra-pannello al-colonna al-spazio-4 al-entra">
            <Filtri gruppi={[voci, vociDeiGruppi(c)]} />
            <Quanti o={c} />
          </div>
        )}
      </div>
      <div className="al-riga al-spazio-2" role="group" aria-label={t("selection.frame.zoom")}>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          onClick={() => onZoom(PASSO)}
          aria-label={t("planner.dome.away")}
        >
          {"\u2212"}
        </button>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          onClick={() => onZoom(1 / PASSO)}
          aria-label={t("planner.dome.closer")}
        >
          +
        </button>
      </div>
    </div>
  )
}

/** The legend (tavola v139 Planner 96-101): the catalogues lit with their colours, or the scale of
 *  my hours; what did not come says so, with the way to ask it again. */
export function LegendaDellaCupola({ c, lista }: { c: DatiDellaCupola; lista: boolean }) {
  // my hours on their way, or none known: nothing to explain
  if (c.stato?.riprese && !c.estremi && !c.senzaOre) return null
  return (
    <div
      className="al-plan__strato-10 al-plan__blocco-13"
      style={
        {
          "--plan-bottom": "var(--z-122)",
          "--plan-max-width": `calc(100% - var(${lista ? "--z-470" : "--z-36"}))`,
        } as CSSProperties
      }
    >
      <div className="al-plan__riga-20 al-fondo--carta al-angolo-pillola al-testo al-testo--nota al-testo--pieno">
        <VociDellaLegenda c={c} />
      </div>
    </div>
  )
}

// What the legend says: what is missing, my hours, or the catalogues.
function VociDellaLegenda({ c }: { c: DatiDellaCupola }) {
  const riprova = c.senzaOre ?? c.senzaOggetti
  if (riprova)
    return (
      <span role="status" className="al-riga al-spazio-3">
        {t(c.senzaOre ? "state.unreachable" : "planner.sky.objects.failed")}
        <button
          type="button"
          className="al-bottone al-bottone--testo al-cliccabile"
          onClick={riprova}
        >
          {t("action.retry")}
        </button>
      </span>
    )
  if (c.estremi)
    return (
      <span className="al-riga al-spazio-3">
        <span>{oreEMinuti(c.estremi.min)}</span>
        <i
          className="al-plan__tondo-6 al-angolo-pillola al-sfondo"
          aria-hidden="true"
          style={{ "--sfondo": SFUMATURA } as CSSProperties}
        />
        <span>{oreEMinuti(c.estremi.max)}</span>
        <span className="al-testo--tenue">{t("meteo.night.label.dark")}</span>
      </span>
    )
  return GRUPPI.filter((g) => !c.scelte.spenti.includes(g)).map((g) => (
    <span key={g} className="al-legenda__voce">
      <i
        className="al-legenda__pallino"
        aria-hidden="true"
        style={{ "--legenda-colore": tinta(g) } as CSSProperties}
      />
      {t(`planner.sky.group.${g}` as Chiave)}
    </span>
  ))
}

/** The object chosen is under the horizon at the hour shown (tavola v139 Planner 52-55): when it
 *  is up, and the sphere, where the ground hides nothing. */
export function AvvisoSottoOrizzonte({
  oggetto,
  adesso,
  onOra,
  onSfera,
  onChiudi,
}: {
  oggetto: PlannerObject
  adesso: Adesso
  onOra: (t: number) => void
  onSfera: () => void
  onChiudi: () => void
}) {
  const nome = oggetto.row.name
  const alto = oggetto.highest
  const sale = alto !== null && alto.altitude_deg > 0 ? alto : null
  // the hours are still being written: what is known is only where it is now
  const mai = !sale && oggetto.state === "ready"
  const ora = sale ? oraDelSito(sale.at) : ""
  return (
    <div
      role="status"
      className="al-pannello al-pannello--sopra al-plan__strato-6 al-entra al-plan__blocco-6"
      style={{ "--plan-left": "calc((100% - var(--z-418)) / 2)" } as CSSProperties}
    >
      <div className="al-riga al-riga--in-alto al-spazio-4">
        <span
          aria-hidden="true"
          className="al-plan__tondo-3 al-testo--piccolo al-peso-700 al-tinta--incerto-testo al-fondo--incerto-fondo al-tondo"
        >
          !
        </span>
        <span className="al-colonna al-spazio-1 al-flessibile">
          <b className="al-testo al-testo--forte">
            {mai
              ? t("planner.below.never", { nome })
              : t("planner.below", { nome, ora: oraNelFuso(adesso.t, adesso.zona) })}
          </b>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {sale && t("planner.below.rises", { alt: gradi(sale.altitude_deg), ora })}
            {mai && t("planner.below.never.why")}
          </span>
        </span>
        <button
          type="button"
          className="al-bottone al-bottone--icona al-bottone--tenue"
          onClick={onChiudi}
          aria-label={t("action.close")}
        >
          {"\u00d7"}
        </button>
      </div>
      <div className="al-plan__riga-12">
        {sale && (
          <button
            type="button"
            className="al-bottone al-bottone--pieno"
            onClick={() => onOra(Date.parse(sale.at))}
          >
            {t("planner.below.go", { ora })}
          </button>
        )}
        <button type="button" className="al-bottone al-bottone--tenue" onClick={onSfera}>
          {t("planner.below.sphere")}
        </button>
      </div>
    </div>
  )
}
