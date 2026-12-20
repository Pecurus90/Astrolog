import { Pillola } from "./Pillola"
import type { BarraMeteo, PillolaMeteo } from "./CardMeteo"

/**
 * The weather card on the phone (board v76) until step 48 redraws it: the plain card and the
 * compact tile that opens its detail below. The desktop is `CardMeteo`, on board v139.
 */
export function CardMeteoTelefono({
  compatta,
  nome,
  valore,
  unita,
  barre,
  pillola,
  manca,
  bordo,
  aperto,
  onClick,
}: {
  compatta: boolean
  nome: string
  valore: string
  unita: string
  barre: BarraMeteo[]
  pillola: PillolaMeteo
  /** The measure is not there: a question mark instead of the number. */
  manca: boolean
  bordo: { boxShadow?: string }
  aperto: boolean
  onClick?: (() => void) | undefined
}) {
  const av = manca
  if (compatta) {
    return (
      <a
        className="al-c-card-meteo__colonna-7"
        href="#"
        role="button"
        aria-expanded={aperto}
        onClick={(e) => {
          e.preventDefault()
          onClick?.()
        }}
        style={bordo}
      >
        <span className="al-c-card-meteo__riga-8">
          <span>{nome}</span>
          <span aria-hidden="true">{aperto ? "\u25b4" : "\u25be"}</span>
        </span>
        <span className="al-c-card-meteo__riga-9">
          <span className="al-c-card-meteo__testo-9">{av ? "?" : valore}</span>
          {!av && <span className="al-c-card-meteo__testo-10">{unita}</span>}
        </span>
        <span className="al-c-card-meteo__riga-10" aria-hidden="true">
          {barre.map((b) => (
            <span
              key={b.key}
              className="al-c-card-meteo__pillola-3"
              style={{ height: b.height, background: b.background, opacity: b.op }}
            />
          ))}
        </span>
        <Pillola
          esito={pillola.esito}
          testo={pillola.testo}
          fondo="carta"
          dimensione="micro"
          allinea="flex-start"
        />
      </a>
    )
  }
  return (
    <div className="al-c-card-meteo__colonna-6">
      <span className="al-c-card-meteo__testo-6">{nome}</span>
      <span className="al-c-card-meteo__riga-2">
        <span className="al-c-card-meteo__testo-7">{av ? "?" : valore}</span>
        {!av && <span className="al-c-card-meteo__testo-8">{unita}</span>}
      </span>
      <div className="al-c-card-meteo__riga-7" aria-hidden="true">
        {barre.map((b) => (
          <span
            key={b.key}
            className="al-c-card-meteo__pillola-3"
            style={{ height: b.height, background: b.background }}
          />
        ))}
      </div>
      <Pillola
        esito={pillola.esito}
        testo={pillola.testo}
        fondo="carta"
        dimensione="minima"
        allinea="flex-start"
      />
    </div>
  )
}
