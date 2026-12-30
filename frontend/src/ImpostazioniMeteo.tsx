import { Link, useLocation } from "react-router"

import { useRileggi } from "./api/previsione"
import { CartaImpostazioni } from "./ImpostazioniComune"
import { useScriviImpostazioni } from "./ImpostazioniGenerale"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Tema } from "./componenti/Tema"
import { t } from "./i18n"
import { usePreferenze } from "./preferenze"

/** What Meteo opens on, as the setting writes it, with its word. */
const VISTE = [
  { v: "deep_sky", l: "ui.word.deepSky" },
  { v: "sun", l: "ui.word.sun" },
] as const

/**
 * **Meteo** (tavola Impostazioni v82, 131-138 and 332-341): where Meteo opens, deep sky or the
 * Sun, saved at the touch; and the sources. The Meteoblue key lives in Servizi only.
 */
export function Meteo() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const search = useLocation().search
  const apre = usePreferenze().data?.values.weather_opens
  const rileggi = useRileggi()
  const scrivi = useScriviImpostazioni(() => void rileggi())
  const scelte = (
    <span
      role="radiogroup"
      aria-label={t("settings.weather.opens")}
      className="al-scelta al-scelta--linguette al-scelta--sottili"
    >
      {VISTE.map(({ v, l }) => (
        <a
          key={v}
          href="#"
          role="radio"
          aria-checked={apre === v}
          onClick={gesto(() => {
            if (apre !== v) scrivi.mutate({ weather_opens: v })
          })}
          className="al-scelta__voce"
        >
          {t(l)}
        </a>
      ))}
    </span>
  )
  const servizi = (
    <Link
      to={{ pathname: "/impostazioni/servizi", search }}
      className={
        tel
          ? "al-bottone al-bottone--contorno al-bottone--blocco"
          : "al-bottone al-bottone--contorno"
      }
    >
      {t("action.openServices")}
    </Link>
  )
  return (
    <Tema>
      <div className={tel ? "al-colonna al-spazio-4" : "al-imp__griglia-2"}>
        <CartaImpostazioni formato={formato} colonne={6} etichetta={t("settings.weather.card")}>
          <span className="al-testo al-testo--titolo al-testo--forte">
            {t("settings.weather.card")}
          </span>
          {tel ? (
            <>
              <span className="al-testo al-testo--piccolo al-testo--tenue">
                {t("settings.weather.opens")}
              </span>
              {scelte}
              <span className="al-testo al-testo--nota al-testo--tenue">
                {t("settings.weather.sources.phone")}
              </span>
              {servizi}
            </>
          ) : (
            <>
              <span className="al-colonna al-spazio-3">
                <span className="al-testo al-testo--testo al-testo--tenue">
                  {t("settings.weather.opens")}
                </span>
                {scelte}
              </span>
              <span className="al-testo al-testo--piccolo al-testo--tenue">
                {t("settings.weather.sources")}
              </span>
              <span className="al-riga al-riga--estesa al-a-capo al-spazio-3 al-imp__allinea al-separato">
                {servizi}
              </span>
            </>
          )}
        </CartaImpostazioni>
      </div>
    </Tema>
  )
}
