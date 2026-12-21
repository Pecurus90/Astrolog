import { type Chiave, t } from "../i18n"
import { gesto } from "./gesto"
import { Pillola } from "./Pillola"
import { ACCENTI, type Accento, type Formato, type ModoScelto, Tema, useTema } from "./Tema"

// Text key of each theme mode: light, dark, automatic.
export const NOMI_MODO: Record<ModoScelto, Chiave> = {
  chiaro: "theme.mode.light",
  scuro: "theme.mode.dark",
  automatico: "ui.word.automatic",
}

// Text key of each accent colour of the theme.
export const NOMI_ACCENTO: Record<Accento, Chiave> = {
  originale: "theme.accent.original",
  ambra: "theme.accent.amber",
  turchese: "theme.accent.teal",
  corallo: "theme.accent.coral",
  ghiaccio: "theme.accent.ice",
}

/**
 * **SceltaTema** (v139 component): the mode and the five accents, each accent with its swatch in
 * the mode worn now (`useTema`). The swatch wears the sheet's tokens under its own `data-accento`.
 *
 * - **Automatico** follows the home site's sunset and sunrise: without a site (`sito` null) it is
 *   off and the note says why; chosen, the note names the site.
 */
export function SceltaTema({
  modo,
  accento,
  sito,
  formato,
  onModo,
  onAccento,
}: {
  modo: ModoScelto
  accento: Accento
  sito: string | null
  formato: Formato
  onModo: (m: ModoScelto) => void
  onAccento: (a: Accento) => void
}) {
  const visto = useTema().modo
  const nota =
    sito === null
      ? t("theme.auto.noSite")
      : modo === "automatico"
        ? t("theme.auto.site", { sito })
        : null
  const voceModo = (k: ModoScelto) => {
    const sel = k === modo
    // [T] v82: a chosen Automatico stays reachable even if the site went
    const no = k === "automatico" && sito === null && !sel
    return (
      <a
        key={k}
        className="al-scelta__voce"
        href="#"
        role="radio"
        aria-checked={sel ? "true" : "false"}
        aria-disabled={no ? "true" : undefined}
        onClick={gesto(() => {
          if (!no) onModo(k)
        })}
      >
        {t(NOMI_MODO[k])}
      </a>
    )
  }
  return (
    // the delivery's sheet even inside a page not yet moved (piano 44.3.2.5)
    <Tema foglio="nuovo">
      <div
        className="al-c-scelta-tema__colonna-1 al-carattere al-tinta--testo"
        role="group"
        aria-label={t("theme.label")}
      >
        <div className="al-comune__colonna-10">
          <span className="al-testo al-testo--testo al-testo--forte" id="st-modo">
            {t("theme.mode")}
          </span>
          <span
            className="al-scelta al-scelta--segmentato al-scelta--sottili al-c-scelta-tema__modi"
            role="radiogroup"
            aria-labelledby="st-modo"
          >
            {voceModo("chiaro")}
            {voceModo("scuro")}
            {voceModo("automatico")}
          </span>
          {nota && <span className="al-testo al-testo--piccolo al-testo--tenue">{nota}</span>}
        </div>
        <div className="al-comune__colonna-10">
          <span className="al-testo al-testo--testo al-testo--forte" id="st-acc">
            {t("theme.accent")}
          </span>
          <span
            className="al-comune__centro-2 al-c-scelta-tema__blocco-1"
            role="radiogroup"
            aria-labelledby="st-acc"
            data-formato={formato}
          >
            {ACCENTI.map((k) => {
              const sel = k === accento
              return (
                <a
                  key={k}
                  className={
                    sel
                      ? "al-tessera al-tessera--piccola al-tessera--scelta al-c-scelta-tema__voce"
                      : "al-tessera al-tessera--piccola al-c-scelta-tema__voce"
                  }
                  href="#"
                  role="radio"
                  aria-checked={sel ? "true" : "false"}
                  onClick={gesto(() => onAccento(k))}
                >
                  {/* the swatch wears the accent's own tokens, in the mode in use */}
                  <Tema modo={visto} accento={k}>
                    <span
                      className="al-c-scelta-tema__riga-4 al-filo al-fondo--telaio"
                      aria-hidden="true"
                      data-modo={visto}
                      data-accento={k}
                    >
                      <span className="al-c-scelta-tema__riga-5 al-fondo--carta">
                        <span className="al-comune__tondo-7 al-c-scelta-tema__blocco-3" />
                        <Pillola esito="scelta" dimensione="piccola" testo={t("action.next")} />
                      </span>
                    </span>
                  </Tema>
                  <span className="al-riga al-spazio-3 al-riducibile">
                    <span
                      className="al-c-scelta-tema__tondo-2 al-bordo--tenue al-testo al-testo--nota al-testo--forte"
                      aria-hidden="true"
                    >
                      {sel ? "✓" /* glifo-ok: segno della tavola */ : ""}
                    </span>
                    <span className="al-riducibile al-testo al-testo--piccolo">
                      {t(NOMI_ACCENTO[k])}
                    </span>
                  </span>
                </a>
              )
            })}
          </span>
        </div>
      </div>
    </Tema>
  )
}
