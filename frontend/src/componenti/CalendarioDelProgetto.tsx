import {
  GiornoCliccabile,
  giorniNelMese,
  MeseDelCalendario,
  type NavigaMese,
  SegniDelGiorno,
  titoloDelMese,
  vuotiPrima,
} from "./CalendarioNotti"

/** A shot night of the project, as the page writes it. */
export interface GiornoRipreso {
  d: number
  sel: boolean
  on: () => void
  aria: string
}

// [T] CalendarioNotti.dc.html, tipo="luna" with `buone`: a shot night's sign
const SEGNO = "✓" // glifo-ok: segno della tavola

/**
 * A project's nights in a month (board v139 `CalendarioNotti`, `tipo="luna"` with `buone`): the
 * days a night was shot are lit and can be chosen, the chosen one marked; one legend line.
 */
export function CalendarioDelProgetto({
  anno,
  mese,
  giorni,
  legenda,
  ...nav
}: {
  anno: number
  /** Month, 0-11. */
  mese: number
  giorni: GiornoRipreso[]
  legenda: string
} & NavigaMese) {
  const accesi = new Map(giorni.map((g) => [g.d, g]))
  const giorno = (d: number, g: GiornoRipreso | undefined) =>
    g ? (
      <GiornoCliccabile
        key={d}

        tinta={g.sel ? "scelto-luna" : "su"}
        giorno={g}
      >
        <span>{d}</span>
        <SegniDelGiorno>{SEGNO}</SegniDelGiorno>
      </GiornoCliccabile>
    ) : (
      <span key={d} className="al-calendario__giorno">
        <span>{d}</span>
        <span className="al-calendario__segni" />
      </span>
    )
  const celle = [
    ...vuotiPrima(anno, mese),
    ...Array.from({ length: giorniNelMese(anno, mese) }, (_, i) =>
      giorno(i + 1, accesi.get(i + 1)),
    ),
  ]
  return (
    <MeseDelCalendario
      titolo={titoloDelMese(anno, mese)}
      celle={celle}
      legenda={[{ k: "su", segno: SEGNO, tinta: "su", l: legenda }]}
      {...nav}
    />
  )
}
