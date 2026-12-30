import type { components } from "./api/schema"
import { giornoIso, giornoMeseAnno, oraDelSito, t } from "./i18n"

// The Sun's last picture as the API says it: when, how large the disc in it, who to thank.
type SoleDiOggi = components["schemas"]["SunToday"]

/** Today's picture of the Sun cut to its disc and turned as it is in the sky, around the origin. */
export function FotoDelSole({
  id,
  raggio,
  asse,
  sole,
  foto,
  oltreIlBordo = false,
}: {
  /** The clip's name, one per drawing in the page. */
  id: string
  raggio: number
  /** Where the solar north is, degrees from the sky's through east. */
  asse: number
  sole: Pick<SoleDiOggi, "disc_fraction">
  foto: string
  /** Cut where the picture ends, not at the limb: in H-alpha the prominences are there. */
  oltreIlBordo?: boolean
}) {
  const lato = (2 * raggio) / sole.disc_fraction
  return (
    // a round cut: the picture around the disc is black, what is under it is not
    <g transform={`rotate(${-asse})`}>
      <clipPath id={id}>
        <circle r={oltreIlBordo ? lato / 2 : raggio} />
      </clipPath>
      <image
        href={foto}
        x={-lato / 2}
        y={-lato / 2}
        width={lato}
        height={lato}
        clipPath={`url(#${id})`}
      />
    </g>
  )
}

/** Who took the Sun's picture, and when. */
export function creditoDelSole({ at, credit }: SoleDiOggi): string {
  return t("solar.credit.sun", {
    chi: credit,
    quando: `${giornoMeseAnno(giornoIso(at), true)}, ${oraDelSito(at)} UTC`,
  })
}
