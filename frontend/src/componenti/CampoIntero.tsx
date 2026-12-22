/** What a field holds: empty is null, "as N.I.N.A.'s profile" for the binning. */
export const intero = (s: string): number | null => (s === "" ? null : Number(s))
/** A number not written. */
export const NIENTE = "\u{2014}"
// [T] as the schema's guard (`settings_nina.Start.binning`, `FilterRowIn.binning`)
const BINNING = [1, 2, 3, 4] as const
// A binning as "N x N" (times sign), or a dash when not written.
export const binningDi = (b: number | null) => (b === null ? NIENTE : `${b} \u{00d7} ${b}`)

/** Binning 1 x 1 to 4 x 4, or the dash: as N.I.N.A.'s profile, always there to go back to. */
export function SceltaBinning({
  valore,
  aria,
  onBinning,
}: {
  valore: number | null
  aria: string
  onBinning: (b: number | null) => void
}) {
  return (
    <select
      className="al-tendina al-tendina--freccia"
      aria-label={aria}
      value={valore ?? ""}
      onChange={(e) => onBinning(intero(e.target.value))}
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
