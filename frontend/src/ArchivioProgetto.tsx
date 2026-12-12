import type { CSSProperties } from "react"
import { Link } from "react-router"
import type { components } from "./api/schema"
import type { Formato } from "./componenti/Tema"
import { giornoMeseAnno, meseEAnno, numero, t, meseIso } from "./i18n"

// A finished project: closed with Segna come finito, or a Finito of the first reading.
type Fine = components["schemas"]["ArchiveFinished"]
// A row's finished label: the latest finished production and how many are finished.
type FineDellaRiga = components["schemas"]["ArchiveRowFinished"]
// A setup of the object's row, with whether its project is finished; ProgettoDelSetup's input.
type SetupDellOggetto = components["schemas"]["ObjectRig"]

const SPUNTA = "✓" // glifo-ok: segno della tavola
const FRECCIA = "↗" // glifo-ok: segno della tavola

/** Quando: il giorno del gesto, o il mese della prima scansione (tavola v83). */
const quando = (f: Fine, breve: boolean): string =>
  f.month_only ? meseEAnno(meseIso(f.on)) : giornoMeseAnno(f.on, breve)

// Address of the finished project in Projects, or null when it has none.
const progetto = (f: Fine): string | null =>
  f.project_id === null ? null : `/progetti?p=${f.project_id}`

// Archivio.dc.html 60 e 68, misure 113-114: desktop 30 e 28 px, telefono 44.
const PILLOLA: CSSProperties = {
  position: "relative",
  zIndex: 3,
  display: "flex",
  alignItems: "center",
  gap: 6,
  boxSizing: "border-box",
  padding: "4px 12px",
  borderRadius: 999,
  background: "var(--carta-2)",
  color: "var(--testo)",
  fontSize: 12,
  fontWeight: 600,
  alignSelf: "flex-start",
  whiteSpace: "nowrap",
  overflow: "hidden",
  textOverflow: "ellipsis",
  textDecoration: "none",
}
// Text that does not fit is cut with an ellipsis.
const TAGLIO: CSSProperties = { overflow: "hidden", textOverflow: "ellipsis" }

/** "Progetto finito 12 feb 2026" sulla carta (sotto i filtri) e nell'elenco (sotto il nome
 *  comune): un link suo a Progetti; il Finito della prima scansione non ha dove portare. */
export function PillolaFinito({
  fine,
  nome,
  formato,
  elenco = false,
}: {
  fine: FineDellaRiga
  nome: string
  formato: Formato
  elenco?: boolean
}) {
  const tel = formato === "telefono"
  const stile: CSSProperties = {
    ...PILLOLA,
    minHeight: tel ? 44 : elenco ? 28 : 30,
    margin: elenco ? "2px 0 0" : tel ? "-4px 12px 14px" : "-6px 16px 16px",
    maxWidth: elenco ? "100%" : "calc(100% - 24px)",
  }
  const dopo =
    fine.productions > 1
      ? t("archive.finished.of", { k: numero(fine.finished), n: numero(fine.productions) })
      : quando(fine, true)
  const dentro = (
    <>
      <span aria-hidden="true">{SPUNTA}</span>
      <span style={TAGLIO}>{t("archive.finished")}</span>
      <span style={{ ...TAGLIO, fontWeight: 500, color: "var(--tenue)" }}>{dopo}</span>
    </>
  )
  const via = progetto(fine)
  if (via === null) {
    return <span style={stile}>{dentro}</span>
  }
  return (
    <Link to={via} aria-label={t("archive.finished.aria", { nome })} style={stile}>
      {dentro}
      <span aria-hidden="true" style={{ color: "var(--tenue)" }}>
        {FRECCIA}
      </span>
    </Link>
  )
}

// Riepilogo.dc.html 41-42: una riga in fondo al setup, col filetto sopra.
const FONDO: CSSProperties = {
  display: "flex",
  gap: "8px 12px",
  marginTop: 10,
  paddingTop: 12,
  boxShadow: "inset 0 1px 0 var(--linea)",
}

/** In fondo a un setup della finestra: finito (con "Apri in Progetti") o il gesto "E un progetto
 *  in corso", che apre il Planner su oggetto e setup (passo 44.3). */
export function ProgettoDelSetup({
  setup,
  nome,
  nomeSetup,
  slug,
  pianificabile,
}: {
  setup: SetupDellOggetto
  nome: string
  nomeSetup: string
  slug: string | null
  pianificabile: boolean
}) {
  const fine = setup.finished
  if (fine) {
    const via = progetto(fine)
    const testo = fine.month_only
      ? t("object.project.firstScan", { mese: quando(fine, false) })
      : t("object.project.finished", { data: quando(fine, false) })
    return (
      <div style={{ ...FONDO, flexWrap: "wrap", alignItems: "center" }}>
        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            fontSize: 13,
            fontWeight: 600,
          }}
        >
          <span aria-hidden="true">{SPUNTA}</span>
          {testo}
        </span>
        {via && (
          <Link
            className="al-bottone al-bottone--tenue al-bottone--piccolo"
            to={via}
            aria-label={t("object.project.open.aria", { nome })}
            style={{ minHeight: 44, marginLeft: "auto" }}
          >
            {t("object.project.open")} <span aria-hidden="true">{FRECCIA}</span>
          </Link>
        )}
      </div>
    )
  }
  if (!pianificabile || slug === null) return null
  const q = encodeURIComponent(slug)
  return (
    <div style={{ ...FONDO, flexDirection: "column", alignItems: "flex-start", gap: 6 }}>
      <Link
        className="al-bottone al-bottone--tenue al-bottone--piccolo"
        to={`/planner?sel=${q}&piano=${q}&setup=${setup.id}`}
        aria-label={t("object.project.running.aria", { nome, setup: nomeSetup })}
        style={{ minHeight: 44 }}
      >
        {t("object.project.running")} <span aria-hidden="true">{FRECCIA}</span>
      </Link>
      <span style={{ fontSize: 12, lineHeight: 1.45, color: "var(--tenue)", textWrap: "pretty" }}>
        {t("object.project.running.why")}
      </span>
    </div>
  )
}
