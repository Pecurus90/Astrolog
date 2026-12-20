import { useState } from "react"
import { Link } from "react-router"

import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { pc } from "./componenti/disegno"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { type PezzoDelProgetto, RigaProgetto } from "./componenti/RigaProgetto"
import type { Formato } from "./componenti/Tema"
import { gradi, nomeDelMese, numero, oraDelSito, oreEMinuti, oreOSenzaDurata, t } from "./i18n"
import { tintaDi } from "./MisureDati"
import {
  type OrdineStanotte,
  type Riga,
  anelloDi,
  nomeDi,
  ordinaStanotte,
  COLORE_ANELLO,
  sottoDi,
} from "./ProgettiDati"

/** The project's kind: "banda stretta", "mosaico, 2 pannelli", or nothing. */
function tipoDi(p: Riga): string {
  if (p.kind === "mosaic") return t("dashboard.projects.kind.mosaic", { n: numero(p.panel_count) })
  return p.kind ? t(`dashboard.projects.kind.${p.kind}`) : ""
}

/** Tonight's three cells as words ("4 h 06", "22:10", "74 deg"), or what is missing. */
export function stanotteDi(p: Riga): {
  posa: string
  sotto: string
  transito: string
  luna: string
} {
  const s = p.tonight
  const nulla = t("dashboard.projects.none")
  if (!s || s.state === "no_place")
    return {
      posa: nulla,
      sotto: t("dashboard.projects.exposure.sub"),
      transito: nulla,
      luna: nulla,
    }
  const transito = s.transit ? oraDelSito(s.transit) : nulla
  const luna = s.moon_deg === null ? nulla : gradi(s.moon_deg)
  if (s.exposure_s === null)
    return {
      posa: t("dashboard.projects.exposure.unknown"),
      sotto: t("dashboard.legend.needsForecast"),
      transito,
      luna,
    }
  return {
    posa: oreEMinuti(s.exposure_s),
    sotto: t("dashboard.projects.exposure.sub"),
    transito,
    luna,
  }
}

/** The row's filters: words, colour and share of the goal (board v139 `segs`); the API's done
 *  past the goal widens it so the bar stays within 100%. */
function filtriDi(p: Riga): PezzoDelProgetto[] {
  const tutto = p.goal_s === null ? p.done_s : p.goal_s + p.over_s
  return p.bar.map((b) => ({
    l: `${b.filter_name ?? t("projects.noFilter")} ${oreOSenzaDurata(b.done_s, b.untimed)}`,
    c: tintaDi(b.passband ?? undefined).fondo,
    w: tutto ? pc(b.done_s, tutto) : "0%",
  }))
}

/** A running project as the common row: ring, words, filters, tonight's three cells. */
function RigaDesktop({ p, ferma }: { p: Riga; ferma: boolean }) {
  const s = stanotteDi(p)
  const nome = nomeDi(p)
  const fatte = `${oreOSenzaDurata(p.done_s, p.untimed)} ${sottoDi(p)}`
  return (
    <RigaProgetto
      a={`/progetti?p=${p.id}`}
      nome={nome}
      tipo={tipoDi(p)}
      fatte={fatte}
      finestra={
        p.window_until_month === null
          ? ""
          : t("dashboard.projects.window", { mese: nomeDelMese(p.window_until_month) })
      }
      percento={p.done_pct ?? 0}
      anello={anelloDi(p)}
      coloreAnello={COLORE_ANELLO[p.group]}
      aria={`${nome}: ${fatte}`}
      filtri={filtriDi(p)}
      extra={p.panels
        .map((x) =>
          t("dashboard.projects.panel", {
            n: numero(x.panel),
            ore: oreOSenzaDurata(x.done_s, x.untimed),
          }),
        )
        .join(" \u00b7 ")}
      posa={s.posa}
      oreL={s.sotto}
      transito={s.transito}
      luna={s.luna}
      parole={{ transito: t("dashboard.projects.transit"), luna: t("dashboard.projects.moon") }}
      ferma={ferma}
    />
  )
}

/** The order of the running projects and its choice: by hours, or best tonight with a forecast. */
export function useOrdineDeiProgetti(righe: Riga[], formato: Formato) {
  const [scelto, setScelto] = useState<OrdineStanotte>("ore")
  const previsione = righe.some((p) => p.tonight?.state === "known")
  const ordine: OrdineStanotte = previsione ? scelto : "ore"
  const voci: [OrdineStanotte, string][] = [
    ["ore", t("dashboard.projects.order.hours")],
    ...(previsione
      ? [["stanotte", t("dashboard.projects.order.tonight")] as [OrdineStanotte, string]]
      : []),
  ]
  const scelta = (
    <PillolaScelta
      forma="segmentato"
      classe="al-scelta--sottili"
      opzioni={voci.map(([k, l]) => ({ l, sel: k === ordine, on: () => setScelto(k) }))}
      etichetta={t("dashboard.projects.order")}
      formato={formato}
    />
  )
  return { scelta, ordinate: ordinaStanotte(righe, ordine) }
}

/**
 * **Progetti in corso** on desktop (board v139, Dashboard.dc.html 85-91): each running project as
 * the common row; with one or two the rows keep their height and the Planner is offered under
 * them. The phone's card is `ProgettiTelefono`.
 */
export function DashboardProgetti({ righe }: { righe: Riga[] }) {
  const { scelta, ordinate } = useOrdineDeiProgetti(righe, "desktop")
  const titolo = t("dashboard.projects.title")
  return (
    <Carta colonne={8} ritardo={180} padding="s-6 s-7" gap="0" etichetta={titolo}>
      <div className="al-dash__riga-18">
        <span className="al-testo al-testo--titolo al-testo--forte">{titolo}</span>
        <span className="al-riga al-spazio-3">
          {scelta}
          <Link
            className="al-bottone al-bottone--tenue al-bottone--icona"
            to="/progetti"
            aria-label={t("dashboard.projects.open")}
            title={t("dashboard.projects.open")}
          >
            {"\u2197"}
          </Link>
        </span>
      </div>
      {ordinate.map((p) => (
        <RigaDesktop key={p.id} p={p} ferma={ordinate.length <= 2} />
      ))}
      {ordinate.length <= 2 && (
        <div className="al-dash__pochi">
          <Avviso
            tipo="vuoto"
            titolo={t(
              ordinate.length === 1 ? "dashboard.projects.few.one" : "dashboard.projects.few.two",
            )}
            testo={t("dashboard.projects.few.text")}
            azione={t("dashboard.projects.few.how")}
            a="/planner"
          />
        </div>
      )}
    </Carta>
  )
}
