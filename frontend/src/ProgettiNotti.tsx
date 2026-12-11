import { useState } from "react"
import { useNavigate } from "react-router"

import { CalendarioDelProgetto } from "./componenti/CalendarioDelProgetto"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { corsaDi, durataDi } from "./ProgettiDati"
import type { ProjectDetail as Scheda } from "./api/tipi"
import {
  type Chiave,
  giornoEMese,
  giornoMeseAnno,
  nomeDelMese,
  numero,
  oreEMinuti,
  oreOSenzaDurata,
  t,
  annoIso,
  giornoIso,
  meseIso,
  numeroDelGiorno,
  numeroDelMese,
} from "./i18n"
import { usePreferenze } from "./preferenze"

// word for a night's shooting kind: broadband, mixed, narrowband
const RIPRESA: Record<string, Chiave> = {
  broadband: "projects.shooting.broadband",
  mixed: "projects.shooting.mixed",
  narrowband: "projects.shooting.narrowband",
}
// [T] Progetti.dc.html `RIP` (261): the shooting's swatch, the same three as the Nights
const CAMPIONE: Record<string, { background: string; boxShadow: string }> = {
  broadband: { background: "color-mix(in srgb, var(--testo) 55%, transparent)", boxShadow: "none" },
  mixed: {
    background:
      "linear-gradient(90deg, color-mix(in srgb, var(--testo) 55%, transparent) 50%, transparent 50%)",
    boxShadow: "inset 0 0 0 1px color-mix(in srgb, var(--testo) 55%, transparent)",
  },
  narrowband: {
    background: "transparent",
    boxShadow: "inset 0 0 0 1px color-mix(in srgb, var(--testo) 55%, transparent)",
  },
}

type Voce = { l: string; v: string; s: string }

/** The rows of "Le notti" (`notti`, 256-260): last night, then what the group says next. */
function voci(s: Scheda, meseBuono: number | null): Voce[] {
  const ultima = {
    l: t("projects.nights.last"),
    v: s.last_night ? giornoEMese(s.last_night) : t("projects.nights.none"),
    s: "",
  }
  switch (s.group) {
    case "running": {
      const n = s.next_night
      return [
        ultima,
        {
          l: t("projects.nights.next"),
          v: n ? giornoEMese(n.night_date) : t("projects.nights.next.none"),
          s: n ? t("projects.nights.next.visible", { ore: oreEMinuti(n.visible_s) }) : "",
        },
      ]
    }
    case "waiting":
      return [
        ultima,
        {
          l: t("projects.nights.months"),
          v:
            s.back_month === null
              ? t("projects.nights.months.never")
              : t("projects.nights.months.back", { mese: nomeDelMese(s.back_month) }),
          s: meseBuono === null ? "" : t("projects.nights.months.rule", { ore: numero(meseBuono) }),
        },
      ]
    case "stalled":
      return [
        ultima,
        {
          l: t("projects.nights.stalled"),
          v: t("projects.nights.stalled.since", { durata: durataDi(s.stalled?.for_months ?? 0) }),
          s: t("projects.nights.stalled.why", { mesi: corsaDi(s) }),
        },
      ]
    case "finished":
      return [
        ultima,
        {
          l: t("projects.nights.finished"),
          v: s.finished_at ? giornoMeseAnno(giornoIso(s.finished_at)) : "",
          s: t("projects.nights.finished.byYou"),
        },
      ]
  }
}

/** "Le notti": the rows, then the calendar of the nights shot, one month at a time. */
export function ProgettiNotti({
  s,
  formato,
  senzaCasa,
}: {
  s: Scheda
  formato: Formato
  senzaCasa: boolean
}) {
  const vai = useNavigate()
  const tel = formato === "telefono"
  const pref = usePreferenze().data
  const meseBuono = pref ? Number(pref.values.planner_month_min) / 60 : null
  const righe = voci(s, meseBuono)
  if (s.group === "running" && senzaCasa)
    righe[1] = { l: t("projects.nights.next"), v: t("projects.nights.next.noSite"), s: "" }
  // months with nights, oldest first (YYYY-MM)
  const mesi = [...new Set(s.nights.map((n) => meseIso(n.night_date)))].sort()
  const [mese, setMese] = useState<string | null>(null)
  const [giorno, setGiorno] = useState<number | null>(null)
  const qui = mese !== null && mesi.includes(mese) ? mese : (mesi.at(-1) ?? null)
  const i = qui === null ? -1 : mesi.indexOf(qui)
  const delMese = s.nights.filter((n) => n.night_date.startsWith(qui ?? "-"))
  const scelta = delMese.find((n) => numeroDelGiorno(n.night_date) === giorno) ?? null
  const cambia = (k: number) => {
    setMese(mesi[k] ?? null)
    setGiorno(null)
  }
  const pad = tel ? "20px" : "24px 28px"
  return (
    <Carta formato={formato} padding={pad} gap={0} etichetta={t("projects.nights")}>
      <span className="al-prog__testo-29">{t("projects.nights")}</span>
      {righe.map((r) => (
        <div
          key={r.l}
          className="al-prog__colonna-17"
          style={{ borderTop: "1px solid var(--linea)" }}
        >
          <span className="al-prog__testo-16">{r.l}</span>
          <b className="al-prog__testo-30">{r.v}</b>
          {r.s && <span className="al-prog__testo-7">{r.s}</span>}
        </div>
      ))}
      {qui !== null && (
        <div className="al-prog__colonna-18">
          <span className="al-prog__testo-16">
            {t(s.nights.length === 1 ? "projects.calendar.sub.one" : "projects.calendar.sub.many", {
              n: numero(s.nights.length),
              m:
                mesi.length === 1
                  ? t("projects.calendar.month.one")
                  : t("projects.calendar.month.many", { n: numero(mesi.length) }),
            })}
          </span>
          <CalendarioDelProgetto
            anno={Number(annoIso(qui))}
            mese={numeroDelMese(qui) - 1}
            giorni={delMese.map((n) => {
              const d = numeroDelGiorno(n.night_date)
              return {
                d,
                sel: d === giorno,
                on: () => setGiorno(d === giorno ? null : d),
                aria: t("projects.calendar.day", {
                  giorno: giornoEMese(n.night_date),
                  ore: oreOSenzaDurata(n.integration_s, n.untimed),
                }),
              }
            })}
            legenda={t("projects.calendar.legend")}
            onPrima={() => cambia(i - 1)}
            onDopo={() => cambia(i + 1)}
            primaNo={i <= 0}
            dopoNo={i >= mesi.length - 1}
            formato={formato}
          />
          {scelta && (
            <div className="al-prog__griglia-2">
              <b className="al-prog__testo-31">{giornoEMese(scelta.night_date)}</b>
              <span className="al-prog__testo-32">
                {oreOSenzaDurata(scelta.integration_s, scelta.untimed)}
              </span>
              {scelta.shooting && (
                <span className="al-prog__riga-24">
                  <span
                    className="al-prog__pillola-3"
                    aria-hidden="true"
                    style={CAMPIONE[scelta.shooting]}
                  />
                  {t(RIPRESA[scelta.shooting] as Chiave)}
                </span>
              )}
              <a
                className="al-prog__riga-25"
                href={`/notti?notte=${scelta.night_id}`}
                onClick={gesto(() => void vai(`/notti?notte=${scelta.night_id}`))}
                style={{ minHeight: tel ? "44px" : "34px" }}
              >
                {t("projects.openNight")}
              </a>
            </div>
          )}
        </div>
      )}
    </Carta>
  )
}
