import { Icona } from "./Icona"

/** One choice drawn by its sprite icon alone: its words go to who listens and to the hint. */
export interface VoceIcona {
  l: string
  icona: string
  sel: boolean
  on: () => void
  /** The hint, when it says more than the words (a key). */
  titolo?: string
}

/**
 * A segmented choice of icons only (board v139: bars or lines, Scarta or Tieni): one pressed,
 * said as a radiogroup.
 */
export function SceltaIcone({ etichetta, voci }: { etichetta: string; voci: VoceIcona[] }) {
  return (
    <div role="radiogroup" aria-label={etichetta} className="al-scelta al-scelta--segmentato">
      {voci.map((v) => (
        <button
          key={v.icona}
          type="button"
          role="radio"
          aria-checked={v.sel ? "true" : "false"}
          aria-label={v.l}
          title={v.titolo ?? v.l}
          onClick={v.on}
          className="al-scelta__voce"
        >
          <Icona nome={v.icona} />
        </button>
      ))}
    </div>
  )
}
