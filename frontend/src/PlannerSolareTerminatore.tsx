import { useEffect } from "react"

import { type RilievoLunare, useTerminatore } from "./api/solare"
import { Carta } from "./componenti/Carta"
import { RigaElenco } from "./componenti/RigaElenco"
import { alPiu, gradi, t, unisci } from "./i18n"
import { SGUARDO } from "./PlannerSolareDati"
import type { PianoSolare } from "./PlannerSolareStato"

/** What it is, how wide, how low the Sun is over it and whether it rises. */
function infoDelRilievo(r: RilievoLunare): string {
  return unisci([
    t(`solar.terminator.${r.kind}`),
    // the IAU gives some mountains no width
    r.diameter_km > 0 && t("events.km", { n: alPiu(r.diameter_km, 0) }),
    t(r.morning ? "solar.terminator.sunrise" : "solar.terminator.sunset", {
      alt: gradi(r.sun_deg),
    }),
  ])
}

/** At another hour the one under the sensor has moved on the disc: the sensor follows it; no longer
 *  in the list, the whole Moon is back. */
function useSegueIlScelto(piano: PianoSolare, rilievi: readonly RilievoLunare[] | undefined) {
  const { sguardo, setSguardo } = piano
  const { mira } = sguardo
  useEffect(() => {
    if (!mira || !rilievi) return
    const suo = rilievi.find((r) => r.name === mira.nome)
    if (!suo) setSguardo(SGUARDO)
    else if (suo.place[0] !== mira.x || suo.place[1] !== mira.y)
      setSguardo({ ...sguardo, mira: { nome: mira.nome, x: suo.place[0], y: suo.place[1] } })
  }, [mira, rilievi, sguardo, setSguardo])
}

/**
 * **Sul terminatore** (sistema-solare.md, "Il terminatore"): the craters and mountains with the Sun
 * low over them at the hour looked at; a click brings the one chosen under the sensor.
 */
export function CartaDelTerminatore({ piano }: { piano: PianoSolare }) {
  const { data: dati, isPlaceholderData: diPrima } = useTerminatore(piano.ora)
  useSegueIlScelto(piano, diPrima ? undefined : dati?.features)
  if (!dati) return null
  const { mira } = piano.sguardo
  return (
    <Carta etichetta={t("solar.terminator")} padding="s-5" gap="s-3">
      <div className="al-comune__colonna-21">
        <b className="al-testo al-testo--testo al-testo--forte">{t("solar.terminator")}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t(dati.features.length > 0 ? "solar.terminator.how" : "solar.terminator.none", {
            alt: gradi(dati.highest_sun_deg),
          })}
        </span>
      </div>
      <div className="al-colonna al-spazio-1">
        {dati.features.map((r) => (
          <RigaElenco
            key={r.name}
            titolo={r.name}
            info={infoDelRilievo(r)}
            attiva={mira?.nome === r.name}
            onScegli={(e) => {
              e.preventDefault()
              piano.inquadra(r)
            }}
          />
        ))}
      </div>
    </Carta>
  )
}
