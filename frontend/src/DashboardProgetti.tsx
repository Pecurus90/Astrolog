import { type CSSProperties, useState } from "react"
import { Link } from "react-router"

import { Carta } from "./componenti/Carta"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { gradi, nomeDelMese, numero, oraDelSito, oreEMinuti, oreOSenzaDurata, t } from "./i18n"
import { tintaDi } from "./MisureDati"
import {
  type OrdineStanotte,
  type Riga,
  anelloDi,
  nomeDi,
  ordinaStanotte,
  riempimento,
  sottoDi,
} from "./ProgettiDati"

// the ring fills once the card is on screen, as the year's ring (Anno.tsx)
const VIA: CSSProperties = { animationPlayState: "running" }

/** "banda stretta, 14 h 20 di 20 h, finestra fino a marzo": the pieces it knows. */
function sottoTitolo(p: Riga): string {
  const pezzi = []
  if (p.kind === "mosaic")
    pezzi.push(t("dashboard.projects.kind.mosaic", { n: numero(p.panel_count) }))
  else if (p.kind) pezzi.push(t(`dashboard.projects.kind.${p.kind}`))
  pezzi.push(`${oreOSenzaDurata(p.done_s, p.untimed)} ${sottoDi(p)}`)
  if (p.window_until_month !== null)
    pezzi.push(t("dashboard.projects.window", { mese: nomeDelMese(p.window_until_month) }))
  return pezzi.join(" \u00b7 ")
}

/** Tonight's three cells as words ("4 h 06", "22:10", "74 deg"), or what is missing. */
function stanotteDi(p: Riga): { posa: string; sotto: string; transito: string; luna: string } {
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
      sotto: t("dashboard.projects.exposure.needsForecast"),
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

// Progress ring of a running project, filled by its done hours, its figure in the middle.
function Anello({ p }: { p: Riga }) {
  return (
    <span className="al-dash__tondo-6" data-anim="1" style={{ ...VIA, background: riempimento(p) }}>
      <span className="al-dash__tondo-7">{anelloDi(p)}</span>
    </span>
  )
}

// Bar of a project's hours by filter in band colours, the missing hours left empty.
function Barra({ p, telefono }: { p: Riga; telefono: boolean }) {
  if (p.bar.length === 0 || p.done_s === 0)
    return (
      <span className={telefono ? "al-dash__riga-40" : "al-dash__riga-20"} aria-hidden="true" />
    )
  return (
    // pieces weigh their hours, the missing hours an empty piece (as the Progetti list)
    <span className={telefono ? "al-dash__riga-40" : "al-dash__riga-20"} aria-hidden="true">
      {p.bar.map((b) => (
        <span
          key={b.filter_key}
          style={{ flex: b.done_s, background: tintaDi(b.passband ?? undefined).fondo }}
        />
      ))}
      {(p.missing_s ?? 0) > 0 && (
        <span style={{ flex: p.missing_s ?? 0, background: "transparent" }} />
      )}
    </span>
  )
}

// Desktop row of a running project: ring, name, filter bar and hours, tonight's exposure,
// transit and Moon distance; opens the project in Projects.
function RigaDesktop({ p }: { p: Riga }) {
  const s = stanotteDi(p)
  const pannelli = p.panels.map((x) =>
    t("dashboard.projects.panel", { n: numero(x.panel), ore: oreEMinuti(x.done_s) }),
  )
  return (
    <Link className="al-dash__griglia-7" to={`/progetti?p=${p.id}`}>
      <Anello p={p} />
      <span className="al-dash__colonna-11">
        <span className="al-dash__blocco-7">
          <b className="al-dash__testo-20">{nomeDi(p)}</b>
          <span className="al-dash__testo-19">
            {" \u00b7 "}
            {sottoTitolo(p)}
          </span>
        </span>
        <Barra p={p} telefono={false} />
        <span className="al-dash__riga-21">
          {p.bar.map((b) => (
            <span key={b.filter_key} className="al-dash__riga-22">
              <i
                className="al-dash__tondo-8"
                style={{ background: tintaDi(b.passband ?? undefined).fondo }}
              />
              {`${b.filter_name ?? t("projects.noFilter")} ${oreOSenzaDurata(b.done_s, b.untimed)}`}
            </span>
          ))}
          {pannelli.length > 0 && <span>{pannelli.join(" \u00b7 ")}</span>}
        </span>
      </span>
      <span className="al-dash__colonna-12">
        <b className="al-dash__testo-12">{s.posa}</b>
        <span className="al-dash__testo-17">{s.sotto}</span>
      </span>
      <span className="al-dash__colonna-12">
        <span>{s.transito}</span>
        <span className="al-dash__testo-17">{t("dashboard.projects.transit")}</span>
      </span>
      <span className="al-dash__colonna-12">
        <span>{s.luna}</span>
        <span className="al-dash__testo-17">{t("dashboard.projects.moon")}</span>
      </span>
    </Link>
  )
}

// Phone row of a running project: ring, name, tonight's exposure, bar, one line of the rest.
function RigaTelefono({ p }: { p: Riga }) {
  const s = stanotteDi(p)
  return (
    <Link className="al-dash__griglia-18" to={`/progetti?p=${p.id}`}>
      <Anello p={p} />
      <span className="al-dash__colonna-27">
        <span className="al-dash__riga-39">
          <b className="al-dash__testo-36">{nomeDi(p)}</b>
          <span className="al-dash__testo-37">{s.posa}</span>
        </span>
        <Barra p={p} telefono />
        <span className="al-dash__testo-13">
          {t("dashboard.projects.phone", {
            fatte: oreOSenzaDurata(p.done_s, p.untimed),
            obiettivo: sottoDi(p),
            transito: s.transito,
            luna: s.luna,
            sotto: s.sotto,
          })}
        </span>
      </span>
    </Link>
  )
}

/**
 * **Progetti in corso** (Dashboard.dc.html:85-98, phone :218-226): each running project with its
 * ring, its filters, and tonight's exposure, transit and Moon distance as the backend wrote them.
 * Without a forecast only "Per ore" is offered; the rows open the project in Progetti.
 */
export function DashboardProgetti({ righe, formato }: { righe: Riga[]; formato: Formato }) {
  const tel = formato === "telefono"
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
  const ordinate = ordinaStanotte(righe, ordine)
  if (tel)
    return (
      <Carta
        formato="telefono"
        etichetta={t("dashboard.projects.title")}
        ritardo={180}
        padding="20px"
        gap={14}
      >
        <div className="al-dash__colonna-26">
          <span className="al-dash__testo-29">{t("dashboard.projects.title")}</span>
          {scelta}
        </div>
        {ordinate.map((p) => (
          <RigaTelefono key={p.id} p={p} />
        ))}
      </Carta>
    )
  return (
    <Carta
      colonne={8}
      ritardo={180}
      padding="24px 28px"
      gap={0}
      etichetta={t("dashboard.projects.title")}
    >
      <div className="al-dash__riga-18">
        <span className="al-dash__testo-1">{t("dashboard.projects.title")}</span>
        <span className="al-dash__riga-19">
          {scelta}
          <Link
            className="al-dash__tondo-3"
            to="/progetti"
            aria-label={t("dashboard.projects.open")}
            title={t("dashboard.projects.open")}
          >
            {"\u2197"}
          </Link>
        </span>
      </div>
      {ordinate.map((p) => (
        <RigaDesktop key={p.id} p={p} />
      ))}
    </Carta>
  )
}
