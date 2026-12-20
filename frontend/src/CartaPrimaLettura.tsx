import { Link } from "react-router"

import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { type Formato, Tema } from "./componenti/Tema"
import { useDomandaDeiFiniti } from "./api/progetti"
import { numero, t } from "./i18n"

// [T] Dashboard.dc.html 23, 173: "Scelgo io" apre Da confermare sulla sezione
const SCELGO = "/da-confermare#finiti"
// the board's "?" circle (`sSeg['?']`, 615)
const TONDO = {
  background: "var(--carta)",
  color: "var(--testo)",
  boxShadow: "inset 0 0 0 1.5px var(--linea)",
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
  const tel = formato === "telefono"
  const { tutti, rimanda } = useDomandaDeiFiniti()
  const errore = tutti.error?.message ?? rimanda.error?.message
  const ferma = tutti.isPending || rimanda.isPending
  const piccolo = tel && dove === "dashboard" ? "" : "al-bottone--piccolo"
  const bottoni = (stile?: { gridColumn: string }) => (
    <span style={{ display: "flex", gap: "8px", flexWrap: "wrap", ...stile }}>
      <a
        className={`al-bottone al-bottone--pieno ${piccolo}`}
        href="#"
        role="button"
        aria-disabled={ferma ? "true" : undefined}
        onClick={gesto(() => tutti.mutate())}
      >
        {t("projects.offers.all")}
      </a>
      <Link className={`al-bottone al-bottone--contorno ${piccolo}`} to={SCELGO}>
        {t("projects.offers.choose")}
      </Link>
      <a
        className={`al-bottone al-bottone--contorno ${piccolo}`}
        href="#"
        role="button"
        aria-disabled={ferma ? "true" : undefined}
        onClick={gesto(() => rimanda.mutate())}
      >
        {t("action.decideLater")}
      </a>
    </span>
  )
  const testo =
    dove === "progetti"
      ? asked === 1
        ? t("projects.offers.text.one")
        : t("projects.offers.text", { n: numero(asked) })
      : asked === 1
        ? t("projects.offers.dash.one")
        : t("projects.offers.dash", { n: numero(asked) })
  const sbaglio = errore && <span className="al-dash__testo-4">{errore}</span>

  if (dove === "progetti") {
    // [T] Progetti.dc.html 37: in cima all'elenco, stili della tavola
    return (
      <div
        role="region"
        aria-label={t("projects.offers.title")}
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "10px",
          padding: "14px 16px",
          borderRadius: "20px",
          background: "var(--carta-2)",
        }}
      >
        <span style={{ display: "flex", gap: "10px", alignItems: "baseline", flexWrap: "wrap" }}>
          <b style={{ fontSize: "15px", fontWeight: 600 }}>
            {`? ${t("projects.offers.question")}`}
          </b>
          <span style={{ fontSize: "12px", color: "var(--tenue)" }}>
            {t("projects.offers.done")}
          </span>
        </span>
        <span style={{ fontSize: "13px", lineHeight: 1.4, textWrap: "pretty" }}>{testo}</span>
        {bottoni()}
        {sbaglio}
      </div>
    )
  }
  const titolo = t("projects.offers.title")
  const domanda = (
    <>
      <span className="al-dash__tondo-1" aria-hidden="true" style={TONDO}>
        ?
      </span>
      <span className="al-dash__colonna-1">
        <b className="al-dash__testo-3">{t("projects.offers.question")}</b>
        <span className="al-dash__testo-4">{testo}</span>
        {sbaglio}
      </span>
    </>
  )
  if (tel) {
    return (
      <Carta formato="telefono" etichetta={titolo} ritardo={0} padding="20px" gap="10">
        <span className="al-dash__testo-29">{titolo}</span>
        <div className="al-dash__griglia-16">
          {domanda}
          {bottoni({ gridColumn: "1 / -1" })}
        </div>
      </Carta>
    )
  }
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
            <span className="al-testo al-testo--piccolo al-testo--tenue">{testo}</span>
            {errore && <span className="al-testo al-testo--piccolo al-testo--tenue">{errore}</span>}
          </span>
          <span className="al-riga al-riga--estesa al-a-capo al-spazio-3">
            <a
              className="al-bottone al-bottone--pieno"
              href="#"
              role="button"
              aria-disabled={ferma ? "true" : undefined}
              onClick={gesto(() => tutti.mutate())}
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
              aria-disabled={ferma ? "true" : undefined}
              onClick={gesto(() => rimanda.mutate())}
            >
              {t("action.decideLater")}
            </a>
          </span>
        </div>
      </Carta>
    </Tema>
  )
}
