import { type CSSProperties, useState } from "react"

/** What a field holds: empty is null, "as N.I.N.A.'s profile" for gain, offset and binning. */
export const intero = (s: string): number | null => (s === "" ? null : Number(s))
/** A number not written. */
export const NIENTE = "\u{2014}"
// [T] as the schema's guard (`settings_nina.Start.binning`, `FilterRowIn.binning`)
const BINNING = [1, 2, 3, 4] as const
// A binning as "N x N" (times sign), or a dash when not written.
export const binningDi = (b: number | null) => (b === null ? NIENTE : `${b} \u{00d7} ${b}`)

/**
 * A whole number written freely, digits only, sent on leaving the field or on Enter when it
 * changed; empty sends null (gain, offset: "as N.I.N.A.'s profile").
 */
export function CampoIntero({
  valore,
  aria,
  onNumero,
  classe,
}: {
  valore: number | null
  aria: string
  onNumero: (n: number | null) => void
  /** The sheet's class that sizes the field, after `al-campo`. */
  classe: string
}) {
  const [scritto, setScritto] = useState<string | null>(null)
  const manda = () => {
    if (scritto !== null && intero(scritto) !== valore) onNumero(intero(scritto))
    setScritto(null)
  }
  return (
    <input
      className={`al-campo ${classe}`}
      inputMode="numeric"
      aria-label={aria}
      value={scritto ?? (valore === null ? "" : String(valore))}
      onChange={(e) => setScritto(e.target.value.replace(/[^0-9]/g, "").slice(0, 6))}
      onBlur={manda}
      onKeyDown={(e) => {
        if (e.key === "Enter") manda()
      }}
    />
  )
}

/** Binning 1 x 1 to 4 x 4, or the dash: as N.I.N.A.'s profile, always there to go back to. */
export function SceltaBinning({
  valore,
  aria,
  onBinning,
  stile,
}: {
  valore: number | null
  aria: string
  onBinning: (b: number | null) => void
  stile?: CSSProperties
}) {
  return (
    <select
      className="al-tendina al-tendina--freccia"
      aria-label={aria}
      value={valore ?? ""}
      onChange={(e) => onBinning(intero(e.target.value))}
      style={stile}
    >
      <option value="">{NIENTE}</option>
      {BINNING.map((b) => (
        <option key={b} value={b}>
          {binningDi(b)}
        </option>
      ))}
    </select>
  )
}
