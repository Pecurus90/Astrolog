import { type CSSProperties, type PointerEvent, useMemo, useRef } from "react"

import type { TonightOut as Stanotte } from "./api/tipi"
import type { Fascia } from "./CieloFasce"
import type { Ora } from "./CupolaOra"
import { fra, misto, type Notte } from "./cupola/conti"
import { type Chiave, giornoEMese, numero, oraNelFuso, t } from "./i18n"
import { trattiDelBuio } from "./Stanotte"

// [T] Planner v139 `VOLTA`: the Sun's altitude each tone `--volta-1..8` stands for
const VOLTA = [8, 2, -1, -4, -8, -12, -15.5, -18.5]
// a tone every ten minutes: twilight without steps
const TONI_MS = 10 * 60_000
// [T] Planner v139 `stelle`: seventy dots, the same at every opening
const STELLE = 70
// a star fainter than this on the bar is not drawn
const INVISIBILE = 1 / 20

// The word of the sky at an instant.
const FASI: Record<Fascia["kind"], Chiave> = {
  day: "ui.word.day",
  civil: "dashboard.band.civil",
  nautical: "planner.time.nautical",
  astronomical: "planner.time.astronomical",
  dark: "planner.time.dark",
}

/** What the sky is at `istante`: day, a twilight, the dark. Empty outside the bands known. */
export function faseDelCielo(fasce: readonly Fascia[], istante: number): string {
  const f = fasce.find((b) => istante < Date.parse(b.ends_at)) ?? fasce[fasce.length - 1]
  return f ? t(FASI[f.kind]) : ""
}

/** The sky's colour with the Sun at `alt` degrees. */
export function tonoDelCielo(alt: number): string {
  const i = VOLTA.findIndex((v) => alt >= v)
  if (i === 0) return "var(--volta-1)"
  if (i < 0) return "var(--volta-8)"
  const [su, giu] = [VOLTA[i - 1] ?? alt, VOLTA[i] ?? alt]
  const quota = ((alt - giu) / (su - giu)) * 100
  return `color-mix(in srgb, var(--volta-${i}) ${quota.toFixed(1)}%, var(--volta-${i + 1}))`
}

/** What the bar draws once a night: colours, stars, the Moon up, the hours. */
function disegnoDellaBarra(notte: Notte, { da, a }: Pick<Ora, "da" | "a">, zona: string) {
  const parte = (x: number) => ((x - da) / (a - da)) * 100
  const pc = (x: number) => `${parte(x).toFixed(2)}%`
  const altezza = (corpo: string, x: number) => {
    const p = notte.corpo(corpo, x)
    return p ? notte.altAz(p.ra, p.dec, x).alt : -90
  }
  const istanti = Array.from(
    { length: Math.floor((a - da) / TONI_MS) + 1 },
    (_, i) => da + i * TONI_MS,
  )
  const toni = istanti.map((x) => `${tonoDelCielo(altezza("sun", x))} ${pc(x)}`)

  // [T] Planner v139 `rnd`: always the same sky
  let seme = 7
  const caso = () => (seme = (seme * 16807) % 2147483647) / 2147483647
  const stelle = Array.from({ length: STELLE }, () => {
    const [x, y, quanto, grande] = [caso(), caso(), caso(), caso()]
    const buio = fra((-altezza("sun", misto(da, a, x)) - 11) / 6, 0, 1)
    return {
      x: `${(x * 100).toFixed(2)}%`,
      y: `${(8 + y * 64).toFixed(1)}%`,
      lato: grande > 0.85 ? "var(--s-1)" : "var(--z-1-5)",
      opacita: Number((buio * (0.35 + quanto * 0.65)).toFixed(2)),
    }
  }).filter((s) => s.opacita > INVISIBILE)

  const luna: { da: number; a: number }[] = []
  let sopra = false
  for (const x of istanti) {
    const su = altezza("moon", x) > 0
    const ultima = luna[luna.length - 1]
    if (su && sopra && ultima) ultima.a = x
    else if (su) luna.push({ da: x, a: x })
    sopra = su
  }

  const ORA = 3_600_000
  const ore = []
  // zones off by half an hour have their own whole hours
  for (let x = Math.ceil(da / (ORA / 4)) * (ORA / 4); x <= a; x += ORA / 4) {
    const scritta = oraNelFuso(x, zona)
    if (scritta.endsWith(":00")) ore.push({ x: pc(x), l: scritta.slice(0, 2) })
  }
  return {
    pc,
    sfondo: `linear-gradient(90deg,${toni.join(",")})`,
    stelle,
    luna: luna.map((l) => ({ x: pc(l.da), largo: `${(parte(l.a) - parte(l.da)).toFixed(2)}%` })),
    ore,
  }
}

/** The night under the sky (tavola v139 Planner, `barra`): the hour shown, the twilights, the Moon
 *  up, and the hand that moves the sky. */
export function CupolaBarra({
  ora,
  notte,
  stanotte,
  zona,
}: {
  ora: Ora
  notte: Notte
  stanotte: Stanotte
  /** The site's zone. */
  zona: string
}) {
  const presa = useRef(false)
  const { t: adesso, da, a } = ora
  const b = useMemo(() => disegnoDellaBarra(notte, { da, a }, zona), [notte, da, a, zona])
  const hh = oraNelFuso(adesso, zona)
  const fase = faseDelCielo(stanotte.sky_bands, adesso)
  const luna = notte.corpo("moon", adesso)
  const lunaSu = luna !== null && notte.altAz(luna.ra, luna.dec, adesso).alt > 0
  const buio = trattiDelBuio(stanotte)
  const sotto = [
    stanotte.night && giornoEMese(stanotte.night),
    buio && t("frame.tonight.dark", { tratti: buio }),
    lunaSu &&
      stanotte.moon &&
      t("planner.time.moonUp", { pct: numero(stanotte.moon.illumination_pct) }),
  ].filter(Boolean)
  const confini = stanotte.sky_bands
    .map((f) => Date.parse(f.starts_at))
    .filter((x) => x > da && x < a)

  const punta = (e: PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    ora.metti(misto(da, a, fra((e.clientX - r.left) / r.width, 0, 1)))
  }
  const minuti = (x: number) => Math.round((x - da) / 60_000)

  return (
    <div className="al-plan__strato-13 al-fondo--carta al-tinta--testo al-angolo-5">
      <div className="al-colonna al-spazio-1 al-riducibile">
        <span className="al-riga al-riga--base al-spazio-3">
          <b className="al-testo al-testo--titolo-grande">{hh}</b>
          <span className="al-testo al-testo--piccolo">{fase}</span>
        </span>
        <span className="al-testo al-testo--nota al-testo--tenue">{sotto.join(" \u00b7 ")}</span>
      </div>
      <div className="al-colonna al-spazio-2 al-riducibile">
        <div
          role="slider"
          tabIndex={0}
          aria-label={t("planner.time")}
          aria-valuemin={0}
          aria-valuemax={minuti(a)}
          aria-valuenow={minuti(adesso)}
          aria-valuetext={t("planner.time.said", { ora: hh, fase })}
          className="al-plan__blocco-9 al-contorno-fuori al-angolo-3 al-sfondo"
          style={{ "--sfondo": b.sfondo } as CSSProperties}
          onPointerDown={(e) => {
            e.currentTarget.setPointerCapture?.(e.pointerId)
            presa.current = true
            punta(e)
          }}
          onPointerMove={(e) => presa.current && punta(e)}
          onPointerUp={() => (presa.current = false)}
          onPointerCancel={() => (presa.current = false)}
          onKeyDown={(e) => ora.tasto(e.key) && e.preventDefault()}
        >
          {b.stelle.map((s) => (
            <i
              key={s.x}
              aria-hidden="true"
              className="al-plan__tondo-8 al-fondo--bianco al-tondo al-plan__blocco-16 al-opacita"
              style={
                {
                  "--plan-left": s.x,
                  "--plan-top": s.y,
                  "--plan-width": s.lato,
                  "--plan-height": s.lato,
                  "--opacita": s.opacita,
                } as CSSProperties
              }
            />
          ))}
          {b.luna.map((l) => (
            <span
              key={l.x}
              aria-hidden="true"
              data-luna="su"
              className="al-plan__strato-14 al-angolo-1 al-plan__blocco-17"
              style={{ "--plan-left": l.x, "--plan-width": l.largo } as CSSProperties}
            />
          ))}
          {confini.map((x) => (
            <span
              key={x}
              aria-hidden="true"
              className="al-plan__strato-15 al-plan__blocco-6"
              style={{ "--plan-left": b.pc(x) } as CSSProperties}
            />
          ))}
          <span
            aria-hidden="true"
            className="al-plan__strato-16 al-alone-scuro al-fondo--cielo-accento al-angolo-1 al-plan__blocco-6"
            style={{ "--plan-left": b.pc(adesso) } as CSSProperties}
          />
        </div>
        <div className="al-plan__blocco-10 al-legenda--piccola al-testo--tenue" aria-hidden="true">
          {b.ore.map((h) => (
            <span
              key={h.x}
              className="al-plan__strato-17 al-plan__blocco-6"
              style={{ "--plan-left": h.x } as CSSProperties}
            >
              {h.l}
            </span>
          ))}
        </div>
      </div>
      <Comandi ora={ora} />
    </div>
  )
}

// An hour back, the running night, an hour on, now.
function Comandi({ ora }: { ora: Ora }) {
  const ORA = 3_600_000
  return (
    <div className="al-riga al-spazio-2">
      <button
        type="button"
        className="al-bottone al-bottone--tenue al-bottone--icona"
        onClick={() => ora.metti(ora.t - ORA)}
        aria-label={t("planner.time.before")}
      >
        {"\u22121 h"}
      </button>
      <button
        type="button"
        className="al-bottone al-bottone--tenue al-bottone--icona"
        onClick={ora.scorri}
        aria-label={t(ora.gira ? "planner.time.stop" : "planner.time.play")}
        aria-pressed={ora.gira}
      >
        <span aria-hidden="true">{ora.gira ? "\u275a\u275a" : "\u25b6"}</span>
      </button>
      <button
        type="button"
        className="al-bottone al-bottone--tenue al-bottone--icona"
        onClick={() => ora.metti(ora.t + ORA)}
        aria-label={t("planner.time.after")}
      >
        {"+1 h"}
      </button>
      <button
        type="button"
        className="al-bottone al-bottone--pieno al-bottone--cielo"
        onClick={ora.adesso ?? undefined}
        aria-disabled={ora.adesso ? undefined : "true"}
        title={ora.adesso ? undefined : t("planner.time.now.day")}
      >
        {t("planner.time.now")}
      </button>
    </div>
  )
}
