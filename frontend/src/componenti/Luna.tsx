import { tracciatoDellaLuna } from "../disegnoDellaLuna"
import { numero, t } from "../i18n"
import { Tema } from "./Tema"

/**
 * The Moon (v139 `Luna`): phase disc, and beside it title and line when given. The lit side comes
 * from the app (`lit_side`), so the southern hemisphere draws right too.
 */
export function Luna({
  percento,
  lato,
  misura = 30,
  piena = false,
  titolo,
  testo,
}: {
  /** Illuminated fraction, 0-100. */
  percento: number
  /** The lit limb, as the app sends it. */
  lato: "destra" | "sinistra"
  /** Side of the disc in px (20, 22, 30, 34, 60, 76 in the delivery), or `riga`: the sign inside
   *  a line, sized by the sheet. */
  misura?: number | "riga"
  /** The disc fills its box (Dashboard). */
  piena?: boolean
  titolo?: string
  testo?: string
}) {
  if (misura === "riga") return <LunaInRiga percento={percento} lato={lato} />
  const m = piena ? 10.2 : 12
  const illuminata = tracciatoDellaLuna(percento, lato === "destra")
  const detto = t("ui.moon.lit", { pct: numero(percento) })
  const disco = (
    <svg
      className="al-luna"
      width={misura}
      height={misura}
      viewBox={`${-m} ${-m} ${2 * m} ${2 * m}`}
      role="img"
      aria-label={titolo ? `${titolo}, ${detto}` : detto}
    >
      <circle className="al-luna__disco" r="10" />
      {illuminata && <path className="al-luna__luce" d={illuminata} />}
    </svg>
  )
  return (
    // the delivery's sheet even inside a page not yet moved (piano 44.3.2.5)
    <Tema foglio="nuovo">
      {titolo || testo ? (
        <span className="al-riga al-spazio-3 al-riducibile">
          {disco}
          <span className="al-colonna al-riducibile">
            <b className="al-testo al-testo--testo al-testo--forte">{titolo}</b>
            <span className="al-testo al-testo--nota al-testo--tenue">{testo}</span>
          </span>
        </span>
      ) : (
        disco
      )}
    </Tema>
  )
}

/** The phase as a sign inside a line (board `FASE`), sized by the sheet, silent: the line says it. */
function LunaInRiga({ percento, lato }: { percento: number; lato: "destra" | "sinistra" }) {
  const illuminata = tracciatoDellaLuna(percento, lato === "destra")
  return (
    <Tema foglio="nuovo">
      <svg className="al-luna al-luna--in-riga" viewBox="-11 -11 22 22" aria-hidden="true">
        <circle className="al-luna__disco" r="10" />
        {illuminata && <path className="al-luna__luce" d={illuminata} />}
      </svg>
    </Tema>
  )
}
