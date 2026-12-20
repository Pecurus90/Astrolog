import type { ReactNode } from "react"
import { useNavigate } from "react-router"

import { AvanzamentoTelefono } from "./componenti/AvanzamentoTelefono"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { ProgettiModificaTelefono } from "./ProgettiModificaTelefono"
import { ProgettiNottiTelefono } from "./ProgettiNottiTelefono"
import { useAzioniDellaScheda } from "./ProgettiAzioni"
import {
  type Riga,
  type Scheda,
  colonneDelMosaico,
  inquadratura,
  nomeDi,
  pannelliDelMosaico,
  riempimento,
  sottoDelMosaico,
  vociDelleMisure,
} from "./ProgettiDati"
import { numero, t } from "./i18n"

// [T] Progetti.dc.html `L` (302): the phone's measures
const PAD = "20px"
// Phone button height (v76)
const BH = "44px"

/**
 * The card of a project on the phone (`s`, 222-299, board v82 until step 48): the arrow back,
 * its group, the ring and the bars, the actions at the foot, the mosaic, the nights, the medians.
 */
export function ProgettiSchedaTelefono({
  riga,
  tutti,
  onIndietro,
  senzaCasa,
}: {
  riga: Riga
  tutti: Riga[]
  onIndietro: () => void
  senzaCasa: boolean
}) {
  const vai = useNavigate()
  const a = useAzioniDellaScheda(riga, onIndietro)
  const { s, segna, elimina, menu, setMenu, conferma, setConferma, modifica, setModifica } = a
  const { gr, prima, voci, proposta, anello } = a
  const azioni = (
    // [T] Progetti.dc.html:75: the phone's row at the card's foot
    <span
      className="al-prog__riga-18"
      style={{ position: "relative", display: "flex", gap: "8px", alignItems: "center" }}
    >
      <a
        className="al-prog__riga-19"
        href={prima.href}
        onClick={gesto(() => void vai(prima.href))}
        style={{ fontWeight: 600, background: "var(--scelta)", color: "var(--scelta-testo)" }}
      >
        {prima.l}
      </a>
      <button
        type="button"
        className="al-bottone al-bottone--tenue al-bottone--icona"
        onClick={() => setMenu(!menu)}
        aria-haspopup="menu"
        aria-expanded={menu ? "true" : "false"}
        aria-label={t("projects.action.more")}
        title={t("projects.action.more.title")}
        style={{ borderRadius: "50%", width: "44px", fontSize: "18px" }}
      >
        {"⋯" /* glifo-ok: segno della tavola */}
      </button>
      {menu && (
        <div
          role="menu"
          aria-label={t("projects.action.more")}
          style={{
            position: "absolute",
            right: 0,
            top: "auto",
            bottom: "calc(100% + 6px)",
            zIndex: 6,
            minWidth: "220px",
            display: "flex",
            flexDirection: "column",
            padding: "6px",
            borderRadius: "20px",
            background: "var(--carta)",
            boxShadow: "0 12px 32px rgba(0,0,0,.28), inset 0 0 0 1px var(--linea)",
          }}
        >
          {voci.map((v) => (
            <a
              key={v.l}
              role="menuitem"
              href="#"
              onClick={gesto(() => {
                setMenu(false)
                v.on()
              })}
              style={{
                minHeight: "44px",
                display: "flex",
                alignItems: "center",
                padding: "0 14px",
                borderRadius: "14px",
                fontSize: "14px",
                fontWeight: 500,
                color: v.rosso ? "var(--male)" : "var(--testo)",
                borderTop: v.rosso ? "1px solid var(--linea)" : "0",
              }}
            >
              {v.l}
            </a>
          ))}
        </div>
      )}
    </span>
  )

  return (
    <div className="al-prog__colonna-6">
      <a className="al-prog__riga-5" href="#" onClick={gesto(onIndietro)}>
        {`← ${t("projects.back")}` /* glifo-ok: freccia della tavola */}
      </a>
      <Carta formato="telefono" padding={PAD} gap={16} etichetta={nomeDi(riga)}>
        <div className="al-prog__riga-6">
          <span className="al-prog__riga-7" style={{ background: gr.fondo, color: gr.colore }}>
            <span
              className="al-prog__tondo-5"
              aria-hidden="true"
              style={{ background: gr.colore, color: gr.fondo }}
            >
              {gr.segno}
            </span>
            {gr.testo}
          </span>
        </div>
        <div className="al-prog__colonna-3">
          <span className="al-prog__riga-10">
            <span className="al-prog__testo-12" style={{ fontSize: "30px" }}>
              {nomeDi(riga)}
            </span>
            <span className="al-prog__testo-13">
              {riga.name ? riga.object_name : (riga.common_name ?? "")}
            </span>
          </span>
          <span className="al-prog__testo-14">{riga.rig_title ?? ""}</span>
          <span className="al-prog__testo-7">{inquadratura(riga)}</span>
        </div>
        {proposta && (
          <div className="al-prog__riga-11" aria-live="polite">
            <span className="al-prog__tondo-6" aria-hidden="true">
              {"✓" /* glifo-ok: segno della tavola */}
            </span>
            <b className="al-prog__blocco-10">{t("projects.proposal")}</b>
            <a
              className="al-prog__riga-12"
              href="#"
              onClick={gesto(() => segna.mutate({ finished: true }))}
              style={{ minHeight: BH }}
            >
              {t("projects.action.finish")}
            </a>
          </div>
        )}
        {segna.isError && <Avviso tipo="riga" formato="telefono" titolo={t("state.notSaved")} />}
        {conferma && (
          <div
            className="al-prog__riga-13"
            role="alertdialog"
            aria-label={t("projects.delete.aria")}
          >
            <span className="al-prog__tondo-7" aria-hidden="true">
              {"✕" /* glifo-ok: segno della tavola */}
            </span>
            <b className="al-prog__blocco-11">{t("projects.delete.what")}</b>
            {elimina.isError && (
              <Avviso tipo="riga" formato="telefono" titolo={t("projects.delete.failed")} />
            )}
            <span className="al-prog__riga-14">
              <a
                className="al-prog__riga-15"
                href="#"
                onClick={gesto(() => elimina.mutate())}
                style={{ minHeight: BH }}
              >
                {elimina.isError ? t("action.retry") : t("action.delete")}
              </a>
              <a
                href="#"
                onClick={gesto(() => setConferma(false))}
                className="al-bottone al-bottone--contorno al-bottone--blocco al-bottone--a-sinistra"
              >
                {t("action.cancel")}
              </a>
            </span>
          </div>
        )}
        {modifica && s && (
          <ProgettiModificaTelefono
            riga={riga}
            scheda={s}
            tutti={tutti}
            onChiudi={() => setModifica(false)}
          />
        )}
        <div className="al-prog__centro-2" style={{ gridTemplateColumns: "104px minmax(0,1fr)" }}>
          <AvanzamentoTelefono
            {...anello}
            anello={riempimento(riga)}
            colonna="auto"
            piccola
            formato="telefono"
          />
        </div>
        {azioni}
      </Carta>
      {s && <Sotto s={s} senzaCasa={senzaCasa} />}
    </div>
  )
}

/** Mosaic, nights and measures: the cards under the head. */
function Sotto({ s, senzaCasa }: { s: Scheda; senzaCasa: boolean }) {
  const f = s.framing
  let mosaico: ReactNode = null
  if (f && s.panels.length > 0) {
    mosaico = (
      <Carta formato="telefono" padding={PAD} gap={14} etichetta={t("projects.mosaic")}>
        <div className="al-prog__riga-20">
          <span className="al-prog__testo-26">
            {t("projects.mosaic.shape", { c: numero(f.cols), r: numero(f.rows) })}
          </span>
          <span className="al-prog__testo-16">{sottoDelMosaico(s)}</span>
        </div>
        <div
          className="al-prog__centro-5"
          style={{ gridTemplateColumns: colonneDelMosaico(f.cols, 2) }}
        >
          {pannelliDelMosaico(s).map((p) => (
            <div key={p.k} className="al-prog__colonna-16">
              <span className="al-prog__riga-21">
                <b className="al-prog__testo-27">{p.l}</b>
                {p.pct && <span className="al-prog__testo-16">{p.pct}</span>}
              </span>
              <span className="al-prog__testo-28">
                {p.fatte} {p.ob && <span className="al-prog__testo-16">{p.ob}</span>}
              </span>
              <span className="al-prog__riga-22">
                <span className="al-prog__pillola-2" style={{ width: p.w }} />
              </span>
            </div>
          ))}
        </div>
        {s.unplaced_frames > 0 && (
          <span className="al-prog__riga-23">
            <span className="al-prog__tondo-12" aria-hidden="true">
              ?
            </span>
            {t("projects.mosaic.unplaced", { n: numero(s.unplaced_frames) })}
          </span>
        )}
      </Carta>
    )
  }
  return (
    <div className="al-prog__blocco-13" style={{ display: "contents" }}>
      {mosaico}
      <div
        className="al-prog__blocco-15"
        style={{ display: "grid", gridTemplateColumns: "minmax(0,1fr)" }}
      >
        <ProgettiNottiTelefono s={s} senzaCasa={senzaCasa} />
        <Misure s={s} />
      </div>
    </div>
  )
}

/** The three medians on the phone (`mis`, 252-255). */
function Misure({ s }: { s: Scheda }) {
  const vai = useNavigate()
  const x = s.measures
  const archivio = `/archivio?q=${encodeURIComponent(s.object_name)}`
  return (
    <Carta formato="telefono" padding={PAD} gap={12} etichetta={t("projects.measures")}>
      <span className="al-prog__riga-16">
        <span className="al-prog__testo-26">{t("projects.measures")}</span>
        {x && (
          <span className="al-prog__testo-7">
            {t("projects.measures.sub", { n: numero(x.frames) })}
          </span>
        )}
      </span>
      {x ? (
        <>
          <div
            className="al-prog__centro-6"
            style={{ gridTemplateColumns: "repeat(3,minmax(0,1fr))" }}
          >
            {vociDelleMisure(x).map((q) => (
              <div key={q.l} className="al-prog__colonna-19">
                <span className="al-prog__testo-7">{q.l}</span>
                <b className="al-prog__blocco-17">{q.v}</b>
                {q.s && <span className="al-prog__testo-33">{q.s}</span>}
              </div>
            ))}
          </div>
          <a
            className="al-prog__riga-27"
            href={archivio}
            onClick={gesto(() => void vai(archivio))}
            style={{ minHeight: "44px" }}
          >
            {t("projects.measures.archive")}
          </a>
        </>
      ) : (
        <span className="al-prog__testo-2">
          {t(s.done_s > 0 ? "projects.measures.notYet" : "projects.measures.none")}
        </span>
      )}
    </Carta>
  )
}
