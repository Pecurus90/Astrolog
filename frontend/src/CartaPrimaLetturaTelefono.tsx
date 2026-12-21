import { Link } from "react-router"

import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { SCELGO, useLetturaDeiFiniti } from "./CartaPrimaLettura"
import { t, maiuscola } from "./i18n"

// the board's "?" circle (`sSeg['?']`, 615)
const TONDO = {
  background: "var(--carta)",
  color: "var(--testo)",
  boxShadow: "inset 0 0 0 1.5px var(--linea)",
}

/**
 * The first reading's question on the phone (board v76, until step 48): atop the Dashboard as a
 * card, atop the project list as a region.
 */
export function CartaPrimaLetturaTelefono({
  dove,
  asked,
}: {
  dove: "dashboard" | "progetti"
  asked: number
}) {
  const d = useLetturaDeiFiniti(dove, asked)
  const piccolo = dove === "dashboard" ? "" : "al-bottone--piccolo"
  const bottoni = (stile?: { gridColumn: string }) => (
    <span style={{ display: "flex", gap: "8px", flexWrap: "wrap", ...stile }}>
      <a
        className={`al-bottone al-bottone--pieno ${piccolo}`}
        href="#"
        role="button"
        aria-disabled={d.ferma ? "true" : undefined}
        onClick={gesto(d.tutti)}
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
        aria-disabled={d.ferma ? "true" : undefined}
        onClick={gesto(d.rimanda)}
      >
        {t("action.decideLater")}
      </a>
    </span>
  )
  const sbaglio = d.errore && <span className="al-dash__testo-4">{d.errore}</span>
  if (dove === "progetti") {
    // [T] Progetti.dc.html 37 (v76): atop the list, the board's own styles
    return (
      <div
        role="region"
        aria-label={maiuscola(t("projects.offers.done"))}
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
        <span style={{ fontSize: "13px", lineHeight: 1.4, textWrap: "pretty" }}>{d.testo}</span>
        {bottoni()}
        {sbaglio}
      </div>
    )
  }
  const titolo = maiuscola(t("projects.offers.done"))
  return (
    <Carta formato="telefono" etichetta={titolo} ritardo={0} padding="20px" gap="10">
      <span className="al-dash__testo-29">{titolo}</span>
      <div className="al-dash__griglia-16">
        <span className="al-dash__tondo-1" aria-hidden="true" style={TONDO}>
          ?
        </span>
        <span className="al-dash__colonna-1">
          <b className="al-dash__testo-3">{t("projects.offers.question")}</b>
          <span className="al-dash__testo-4">{d.testo}</span>
          {sbaglio}
        </span>
        {bottoni({ gridColumn: "1 / -1" })}
      </div>
    </Carta>
  )
}
