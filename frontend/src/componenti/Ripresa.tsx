import { t } from "../i18n"
import { Tema } from "./Tema"

/** What the night allows with the Moon: broadband, only narrowband, or broadband then narrowband. */
export type TipoRipresa = "larga" | "stretta" | "mista"

/** The kind the backend writes (`vocab.filters.shooting`) as the sign's type. */
export const TIPO_RIPRESA: Record<"broadband" | "narrowband" | "mixed", TipoRipresa> = {
  broadband: "larga",
  narrowband: "stretta",
  mixed: "mista",
}

/** The broadband pill, full, or the narrowband one, outlined with its middle (board `Ripresa`). */
function Tratto({ banda }: { banda: "larga" | "stretta" }) {
  if (banda === "larga")
    return <rect className="al-ripresa__pieno" x="1" y="1" width="18" height="8" rx="4" />
  return (
    <>
      <rect className="al-ripresa__contorno" x="1.6" y="1.6" width="16.8" height="6.8" rx="3.4" />
      <rect className="al-ripresa__pieno" x="7.5" y="1" width="5" height="8" rx="2.5" />
    </>
  )
}

/** The sign's two drawings, as the board's `Ripresa.dc.html` draws them. */
function Segni({ tipo, w, h }: { tipo: TipoRipresa; w: number; h: number }) {
  const misura = { width: w, height: h }
  return (
    <>
      {tipo !== "stretta" && (
        <svg className="al-ripresa" viewBox="0 0 20 10" {...misura}>
          <Tratto banda="larga" />
        </svg>
      )}
      {tipo !== "larga" && (
        <svg className="al-ripresa" viewBox="0 0 20 10" {...misura}>
          <Tratto banda="stretta" />
        </svg>
      )}
    </>
  )
}

/**
 * The night's shooting with the Moon (board v139 `Ripresa`): sign and words. `segno` is the small
 * form beside a pill; `riga` the line under a big number; `in-riga` the sign alone inside a line (the Moon calendar).
 * Sign and words take the colour of their place: shape and word say the kind.
 */
export function Ripresa({
  tipo = "mista",
  testo,
  forma = "segno",
}: {
  tipo?: TipoRipresa
  /** The words, written by the app (hours of broadband, then narrowband). */
  testo: string
  forma?: "segno" | "riga" | "in-riga"
}) {
  if (forma === "in-riga")
    return (
      <Tema foglio="nuovo">
        <svg className="al-ripresa al-ripresa--in-riga" viewBox="0 0 20 10" aria-hidden="true">
          {tipo !== "stretta" && <Tratto banda="larga" />}
          {tipo !== "larga" && <Tratto banda="stretta" />}
        </svg>
      </Tema>
    )
  const riga = forma === "riga"
  return (
    <Tema foglio="nuovo">
      <span
        className="al-riga al-spazio-3 al-riducibile"
        role="img"
        aria-label={t("ui.shooting.label", { testo })}
      >
        <span className="al-riga al-riga--estesa al-spazio-2 al-fisso" aria-hidden="true">
          <Segni tipo={tipo} w={riga ? 20 : 16} h={riga ? 10 : 8} />
        </span>
        <span
          className={`${riga ? "al-testo al-testo--testo al-testo--forte" : "al-testo al-testo--nota al-testo--tenue"} al-c-ripresa__blocco-1`}
        >
          {testo}
        </span>
      </span>
    </Tema>
  )
}
