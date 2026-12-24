import { useNavigate } from "react-router"

import type { PianoPagina } from "./api/pianoDellaNotte"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import type { CartaScheletro } from "./componenti/Scheletro"
import { giornoENumero, maiuscola, notte, t } from "./i18n"
import { verdettoDellaNotte } from "./PianoDellaNotteDati"

/** The head the Piano della notte and the Ricerca share: the strip of nights, the site with the
 *  Meteo's verdict, the notice of the other plan, the states without a site or an answer. */

// [T] Piano della notte v100 `skPiano`: the head, the timeline, the totals
export const SCHELETRO_DEL_PIANO: CartaScheletro[] = [
  {
    col: "span 12",
    h: "var(--z-56)",
    pad: "0",
    gap: "var(--s-3)",
    blocchi: [
      { h: "var(--z-18)", w: "40%" },
      { h: "var(--z-14)", w: "60%" },
    ],
  },
  {
    col: "span 12",
    h: "var(--z-220)",
    pad: "var(--s-5)",
    gap: "var(--s-4)",
    blocchi: [
      { h: "var(--z-14)", w: "30%" },
      { h: "var(--z-120)", w: "100%" },
      { h: "var(--z-14)", w: "70%" },
    ],
  },
  {
    col: "span 12",
    h: "var(--z-160)",
    pad: "var(--s-5)",
    gap: "var(--s-4)",
    blocchi: [
      { h: "var(--z-14)", w: "50%" },
      { h: "var(--z-40)", w: "100%" },
      { h: "var(--z-40)", w: "100%" },
    ],
  },
]

// The night strip's label: Stanotte, then the weekday with its number.
const nomeDellaNotte = (n: string, i: number): string =>
  i === 0 ? maiuscola(t("ui.word.tonight")) : giornoENumero(n, true)

/** The strip: tonight and the Meteo's nights after, as tabs. */
export function StrisciaDelleNotti({
  piano,
  scegli,
}: {
  piano: Pick<PianoPagina, "nights" | "night">
  scegli: (n: string) => void
}) {
  return (
    <div
      role="tablist"
      aria-label={t("review.proof.night")}
      className="al-scelta al-scelta--linguette al-scelta--sottili al-scelta--scorre al-piano__testo-8"
    >
      {piano.nights.map((n, i) => (
        <a
          key={n}
          href="#"
          role="tab"
          aria-selected={n === piano.night}
          aria-label={t("review.undated.night", { notte: notte(n) })}
          onClick={gesto(() => scegli(n))}
          className="al-scelta__voce"
        >
          {nomeDellaNotte(n, i)}
        </a>
      ))}
    </div>
  )
}

/** "Cima Ekar, notte buona, 6 h 10 di posa su 9 h di buio" and the way to the Meteo. */
export function SitoDellaNotte({ piano }: { piano: Pick<PianoPagina, "site" | "verdict"> }) {
  const vai = useNavigate()
  const v = verdettoDellaNotte(piano.verdict)
  return (
    <span className="al-riga al-a-capo al-spazio-3 al-testo al-testo--testo">
      <b className="al-testo al-testo--forte al-testo--di-fila">{piano.site}</b>
      <Pillola
        esito={v.esito === -1 ? "mancante" : v.esito}
        testo={v.parola}
        dimensione="piccola"
      />
      {v.sotto && <span className="al-piano__testo-15">{v.sotto}</span>}
      <a
        className="al-bottone al-bottone--tenue al-bottone--icona al-piano__blocco-20"
        href="/meteo"
        onClick={gesto(() => void vai("/meteo"))}
        aria-label={t("dashboard.weather.open")}
        title={t("nav.weather")}
      >
        ↗{/* glifo-ok: segno della tavola */}
      </a>
    </span>
  )
}

/** "Questa notte il setup ha anche un piano Deep sky: il telescopio e' uno.", with the way to that
 *  plan on the same setup and night; nothing when there is one plan alone. */
export function AltroPiano({
  piano,
  verso,
}: {
  piano: Pick<PianoPagina, "other_site_id" | "setup_id" | "night">
  verso: "deepsky" | "ricerca"
}) {
  if (piano.other_site_id === null) return null
  // the Deep sky page has no station in its address
  const pagina =
    verso === "deepsky" ? "/piano-della-notte?" : `/ricerca?sito=${piano.other_site_id}&`
  return (
    <Avviso
      tipo="riga"
      segno="!"
      titolo={t(verso === "deepsky" ? "research.also.deepsky" : "research.also.research")}
      azione={t(verso === "deepsky" ? "research.also.openDeepsky" : "research.also.openResearch")}
      a={`${pagina}setup=${piano.setup_id}&notte=${piano.night}`}
    />
  )
}

/** The plan did not load: a failure with its retry, or no site, which the plan depends on. */
export function PianoNonLetto({ codice, riprova }: { codice: string | null; riprova: () => void }) {
  if (codice === "no_active_site") return <SenzaSito />
  return (
    <Avviso
      tipo="blocco"
      formato="desktop"
      segno="!"
      titolo={t("plan.failed")}
      testo={t("plan.failed.why")}
      azione={t("action.retry")}
      onAzione={riprova}
    />
  )
}

// No site: the plan depends on where one is (board v100 `senzaSito`).
function SenzaSito() {
  const vai = useNavigate()
  return (
    <Carta
      formato="desktop"
      padding="var(--z-36) var(--s-7)"
      gap="s-4"
      allinea="flex-start"
      etichetta={t("plan.noSite.label")}
    >
      <span
        className="al-comune__tondo-12 al-testo al-testo--titolo al-testo--tenue"
        aria-hidden="true"
      >
        ◎{/* glifo-ok: segno della tavola */}
      </span>
      <span className="al-testo al-testo--titolo al-testo--forte">{t("plan.noSite")}</span>
      <a
        href="/impostazioni/siti"
        onClick={gesto(() => void vai("/impostazioni/siti"))}
        className="al-bottone al-bottone--pieno al-bottone--blocco al-bottone--a-sinistra"
      >
        {t("dashboard.start.site.how")}
      </a>
    </Carta>
  )
}
