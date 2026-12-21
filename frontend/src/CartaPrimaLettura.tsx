import { Link } from "react-router"

import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { type Formato, Tema } from "./componenti/Tema"
import { useDomandaDeiFiniti } from "./api/progetti"
import { CartaPrimaLetturaTelefono } from "./CartaPrimaLetturaTelefono"
import { numero, t, maiuscola } from "./i18n"

// [T] Dashboard.dc.html 23, 173: "Scelgo io" apre Da confermare sulla sezione
export const SCELGO = "/da-confermare#finiti"

/** The question's words and gestures, one home for both sheets. */
export function useLetturaDeiFiniti(dove: "dashboard" | "progetti", asked: number) {
  const { tutti, rimanda } = useDomandaDeiFiniti()
  const uno = asked === 1
  let testo: string
  if (dove === "progetti")
    testo = uno ? t("projects.offers.text.one") : t("projects.offers.text", { n: numero(asked) })
  else testo = uno ? t("projects.offers.dash.one") : t("projects.offers.dash", { n: numero(asked) })
  return {
    testo,
    errore: tutti.error?.message ?? rimanda.error?.message,
    ferma: tutti.isPending || rimanda.isPending,
    tutti: () => tutti.mutate(),
    rimanda: () => rimanda.mutate(),
  }
}

/**
 * La domanda della prima scansione fuori da Da confermare (DECISIONI 130, 286; ADR 0052):
 * *Tutti finiti*, *Scelgo io* verso la sezione, *Decido dopo* toglie la carta. La mostra chi la chiama finche' `offers.asked > 0` e non c'e' *Decido dopo*.
 */
export function CartaPrimaLettura({
  dove,
  asked,
  totali,
  formato,
}: {
  dove: "dashboard" | "progetti"
  /** Coppie di oggetto e setup ancora senza risposta. */
  asked: number
  /** La Dashboard: i file della prima lettura e le notti dell'archivio, sotto il titolo. */
  totali?: { file: number; notti: number } | undefined
  formato: Formato
}) {
  const d = useLetturaDeiFiniti(dove, asked)
  if (formato === "telefono") return <CartaPrimaLetturaTelefono dove={dove} asked={asked} />
  const bottoni = (
    <span className="al-riga al-riga--estesa al-a-capo al-spazio-3">
      <a
        className="al-bottone al-bottone--pieno"
        href="#"
        role="button"
        aria-disabled={d.ferma ? "true" : undefined}
        onClick={gesto(d.tutti)}
      >
        {t("projects.offers.all")}
      </a>
      <Link className="al-bottone al-bottone--contorno" to={SCELGO}>
        {t("projects.offers.choose")}
      </Link>
      <a
        className="al-bottone al-bottone--contorno"
        href="#"
        role="button"
        aria-disabled={d.ferma ? "true" : undefined}
        onClick={gesto(d.rimanda)}
      >
        {t("action.decideLater")}
      </a>
    </span>
  )
  const sbaglio = d.errore && (
    <span className="al-testo al-testo--piccolo al-testo--tenue">{d.errore}</span>
  )
  if (dove === "progetti") {
    // [T] Progetti.dc.html 32: atop the list
    return (
      <Tema foglio="nuovo">
        <div
          role="region"
          aria-label={maiuscola(t("projects.offers.done"))}
          className="al-prog__fine al-interno"
        >
          <b className="al-testo al-testo--testo al-testo--forte">
            {`? ${t("projects.offers.question")}`}
          </b>
          <span className="al-testo al-testo--piccolo">{d.testo}</span>
          {bottoni}
          {sbaglio}
        </div>
      </Tema>
    )
  }
  const titolo = maiuscola(t("projects.offers.done"))
  // [T] Dashboard.dc.html 21-24, board v139
  return (
    <Tema foglio="nuovo">
      <Carta colonne={12} ritardo={0} padding="s-6" gap="s-4" etichetta={titolo}>
        <div className="al-riga al-riga--base al-a-capo al-tra al-spazio-4">
          <span className="al-testo al-testo--titolo al-testo--forte">{titolo}</span>
          {totali && (
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {t("projects.offers.dash.sub", {
                file: numero(totali.file),
                notti: numero(totali.notti),
              })}
            </span>
          )}
        </div>
        <div className="al-dash__griglia-2 al-interno">
          <Pillola forma="segno" esito="mancante" segno="?" />
          <span className="al-colonna al-spazio-1 al-riducibile">
            <b className="al-testo al-testo--testo al-testo--forte">
              {t("projects.offers.question")}
            </b>
            <span className="al-testo al-testo--piccolo al-testo--tenue">{d.testo}</span>
            {sbaglio}
          </span>
          {bottoni}
        </div>
      </Carta>
    </Tema>
  )
}
