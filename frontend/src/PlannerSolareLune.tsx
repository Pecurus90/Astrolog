import type { DatiDelCorpo, LunaDiGiove, PassaggioDiLuna } from "./api/solare"
import { Carta } from "./componenti/Carta"
import { RigaElenco } from "./componenti/RigaElenco"
import { gradi, oraDelSito, t, unisci } from "./i18n"
import { Etichetta } from "./PlannerEtichetta"
import { nomeDellaLuna } from "./PlannerEventiDati"
import { raggioVisibile } from "./PlannerEventiPosti"
import type { Punto } from "./PlannerSolareDati"
import type { PianoSolare } from "./PlannerSolareStato"

// px of the smallest shadow one can still see
const OMBRA_MINIMA = 1.5
// How a moon is drawn, in the sunlight and in Jupiter's shadow, and the smallest one can see, px.
const ASPETTO = {
  chiara: { minimo: 1.8, fill: "var(--cielo-stella)", stroke: "var(--nero)", strokeWidth: 0.5 },
  buia: { minimo: 4, fill: "none", stroke: "var(--cielo-stella)", strokeWidth: 1 },
}
// px of Jupiter's radius under which the names would fall one on the other
const NOMI_DA = 5
// px a name keeps from the middle of North and East, half its own length included
const ATTORNO_ALLA_ROSA = { x: 72, y: 38 }

/** Whether a word there would fall on North and East, whose corner is at `rosa`. */
const sullaRosa = (rosa: Punto, x: number, y: number): boolean =>
  Math.abs(x - rosa.x + 20) < ATTORNO_ALLA_ROSA.x && Math.abs(y - rosa.y + 18) < ATTORNO_ALLA_ROSA.y

/** A moon beside Jupiter, or over it with a dark edge; in its shadow only its outline. */
function Luna({
  l,
  k,
  nome,
  rosa,
}: {
  l: LunaDiGiove
  k: number
  nome: "sopra" | "sotto" | null
  rosa: Punto
}) {
  const [x, y] = [l.place[0] * k, l.place[1] * k]
  const alBuio = l.doing === "eclipsed"
  const { minimo, ...tratto } = ASPETTO[alBuio ? "buia" : "chiara"]
  const r = raggioVisibile(l.diameter_arcsec, k, minimo)
  const yNome = nome === "sopra" ? y - r - 8 : y + r + 18
  return (
    <g data-luna={l.moon} data-dove={l.doing ?? "accanto"}>
      <circle cx={x} cy={y} r={r} {...tratto} />
      {nome && !sullaRosa(rosa, x, yNome) && (
        <Etichetta x={x} y={yNome}>
          {alBuio ? unisci([nomeDellaLuna(l.moon), t("solar.moons.dark")]) : nomeDellaLuna(l.moon)}
        </Etichetta>
      )}
    </g>
  )
}

/** The four moons, from East to West, and their shadows, px from Jupiter's middle. Names go over
 *  and under in turn, or two near ones would cover each other; none over North and East. */
export function LuneDiGiove({
  lune,
  k,
  r,
  rosa,
}: {
  lune: readonly LunaDiGiove[]
  k: number
  /** Jupiter's radius, px. */
  r: number
  /** The corner of North and East, px from Jupiter's middle. */
  rosa: Punto
}) {
  return (
    <>
      {lune.map(
        (l) =>
          l.shadow && (
            <circle
              key={l.moon}
              data-ombra={l.moon}
              cx={l.shadow[0] * k}
              cy={l.shadow[1] * k}
              r={raggioVisibile(l.diameter_arcsec, k, OMBRA_MINIMA)}
              fill="var(--nero)"
            />
          ),
      )}
      {lune.map(
        (l, i) =>
          l.doing !== "behind" && (
            <Luna
              key={l.moon}
              l={l}
              k={k}
              rosa={rosa}
              nome={r < NOMI_DA ? null : i % 2 === 0 ? "sopra" : "sotto"}
            />
          ),
      )}
    </>
  )
}

/** Whether it is going on at the hour looked at. */
const inCorso = (p: PassaggioDiLuna, ora: string | null): boolean =>
  ora !== null &&
  Date.parse(p.starts_at) <= Date.parse(ora) &&
  Date.parse(ora) <= Date.parse(p.ends_at)

/**
 * **Lune di Giove** (sistema-solare.md, "Le lune di Giove"): what the four do in the night while
 * Jupiter can be shot; a click takes the hour there, and the picture shows it.
 */
export function CartaDelleLune({ dati, piano }: { dati: DatiDelCorpo; piano: PianoSolare }) {
  const passaggi = dati.here?.moons ?? []
  return (
    <Carta etichetta={t("solar.moons")} padding="s-5" gap="s-3">
      <div className="al-comune__colonna-21">
        <b className="al-testo al-testo--testo al-testo--forte">{t("solar.moons")}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t(passaggi.length > 0 ? "solar.moons.how" : "solar.moons.none", {
            alt: gradi(dati.min_altitude_deg),
          })}
        </span>
      </div>
      <div className="al-colonna al-spazio-1">
        {passaggi.map((p) => (
          <RigaElenco
            key={`${p.moon} ${p.kind} ${p.starts_at}`}
            titolo={nomeDellaLuna(p.moon)}
            info={unisci([
              t(`solar.moons.${p.kind}`),
              t("unit.span", { da: oraDelSito(p.starts_at), a: oraDelSito(p.ends_at) }),
            ])}
            attiva={inCorso(p, piano.ora)}
            onScegli={(e) => {
              e.preventDefault()
              piano.setAt(p.go_at)
            }}
          />
        ))}
      </div>
    </Carta>
  )
}
