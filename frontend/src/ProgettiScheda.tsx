import type { CSSProperties } from "react"
import { useNavigate } from "react-router"

import { type Anteprima, useFoto } from "./ArchivioAnteprime"
import { Avanzamento } from "./componenti/Avanzamento"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { ProgettiModifica } from "./ProgettiModifica"
import { ProgettiNotti } from "./ProgettiNotti"
import { useAzioniDellaScheda } from "./ProgettiAzioni"
import { BottoniSiNo } from "./ProgettiPezzi"
import {
  COLORE_ANELLO,
  type Riga,
  type Scheda,
  annunciateDi,
  colonneDelMosaico,
  inquadratura,
  nomeDi,
  nottiNonTrovate,
  pannelliDelMosaico,
  parte,
  sottoDelMosaico,
  misureDette,
  vociDelleMisure,
} from "./ProgettiDati"
import { numero, t, maiuscola } from "./i18n"

// [T] Progetti.dc.html `L` (302): the desktop card's padding
const PAD = "var(--s-6) var(--s-7)"

/**
 * The card of a project (`s`, 222-299): its group, the actions with the rest in the more menu, name and
 * rig, the ring and the bars per filter, then the mosaic, the nights and the medians below.
 */
export function ProgettiScheda({
  riga,
  tutti,
  onVia,
  senzaCasa,
}: {
  riga: Riga
  tutti: Riga[]
  onVia: () => void
  senzaCasa: boolean
}) {
  const vai = useNavigate()
  const {
    s,
    segna,
    elimina,
    menu,
    setMenu,
    conferma,
    setConferma,
    modifica,
    setModifica,
    gr,
    prima,
    proposta,
    anello,
    scrivi,
    tondi,
    vociDellaScheda,
  } = useAzioniDellaScheda(riga, onVia)
  const { provvisorie, nonTrovate } = annunciateDi(riga)
  return (
    <div className="al-prog__colonna-6 al-entra">
      <Carta formato="desktop" padding={PAD} gap="s-5" etichetta={nomeDi(riga)}>
        <div className="al-riga al-a-capo al-tra al-spazio-4">
          <Pillola esito={gr.esito} segno={gr.segno} testo={gr.testo} />
          <span className="al-riga al-riga--estesa al-a-capo al-spazio-3 al-prog__azioni">
            <a
              className="al-bottone al-bottone--pieno"
              href={scrivi ? "#" : prima.href}
              onClick={gesto(() => (scrivi ? setModifica(true) : void vai(prima.href)))}
            >
              {prima.l}
            </a>
            {tondi.map((tondo) => (
              <a
                key={tondo.href}
                className="al-bottone al-bottone--tenue al-bottone--icona"
                href={tondo.href}
                onClick={gesto(() => void vai(tondo.href))}
                aria-label={tondo.aria}
                title={tondo.tit}
              >
                {"↗" /* glifo-ok: segno della tavola */}
              </a>
            ))}
            <button
              type="button"
              className="al-bottone al-bottone--tenue al-bottone--icona al-testo al-testo--grande"
              onClick={() => setMenu(!menu)}
              aria-haspopup="menu"
              aria-expanded={menu ? "true" : "false"}
              aria-label={t("projects.action.more")}
              title={t("frame.more")}
            >
              {"⋯" /* glifo-ok: segno della tavola */}
            </button>
            {menu && (
              <div
                role="menu"
                aria-label={t("projects.action.more")}
                className="al-pannello al-pannello--sopra al-prog__menu"
                data-su="false"
              >
                {vociDellaScheda.map((v) => (
                  <a
                    key={v.l}
                    role="menuitem"
                    href="#"
                    onClick={gesto(() => {
                      setMenu(false)
                      v.on()
                    })}
                    className="al-bottone al-bottone--testo al-prog__menu-voce al-testo al-testo--forte"
                    data-elimina={v.rosso ? "true" : undefined}
                  >
                    {v.l}
                  </a>
                ))}
              </div>
            )}
          </span>
        </div>
        <div className="al-colonna al-spazio-2">
          <span className="al-riga al-riga--base al-a-capo al-spazio-4">
            <span className="al-testo al-testo--forte al-testo--compatto al-testo--numero">
              {nomeDi(riga)}
            </span>
            <span className="al-testo al-testo--testo al-testo--tenue">
              {riga.name ? riga.object_name : (riga.common_name ?? "")}
            </span>
          </span>
          <span className="al-testo al-testo--testo">{riga.rig_title ?? ""}</span>
        </div>
        {proposta && (
          <div
            className="al-tessera al-tessera--riga al-tessera--buona al-tessera--fissa al-prog__riga-11 al-entra"
            role="status"
          >
            <span className="al-prog__tondo-6 al-peso-700" aria-hidden="true">
              {"✓" /* glifo-ok: segno della tavola */}
            </span>
            <b className="al-prog__blocco-10 al-testo al-testo--forte">{t("projects.proposal")}</b>
            <a
              className="al-bottone al-bottone--pieno"
              href="#"
              onClick={gesto(() => segna.mutate({ finished: true }))}
            >
              {t("projects.action.finish")}
            </a>
          </div>
        )}
        {segna.isError && <Avviso tipo="riga" segno="!" titolo={t("state.notSaved")} />}
        {conferma && (
          <div
            className="al-prog__riga-13 al-entra al-interno"
            role="alertdialog"
            aria-label={t("projects.delete.aria")}
          >
            <span
              className="al-prog__tondo-6 al-peso-700 al-prog__tondo-6--elimina"
              aria-hidden="true"
            >
              {"✕" /* glifo-ok: segno della tavola */}
            </span>
            <b className="al-prog__blocco-10 al-testo al-testo--forte al-prog__blocco-10--elimina">
              {t("projects.delete.what")}
            </b>
            {elimina.isError && (
              <Avviso tipo="riga" segno="!" titolo={t("projects.delete.failed")} />
            )}
            <BottoniSiNo
              pericolo
              salvaL={elimina.isError ? t("action.retry") : t("action.delete")}
              spento={elimina.isPending}
              onSalva={() => elimina.mutate()}
              onAnnulla={() => setConferma(false)}
            />
          </div>
        )}
        {modifica && s && (
          <ProgettiModifica
            riga={riga}
            scheda={s}
            tutti={tutti}
            onChiudi={() => setModifica(false)}
          />
        )}
        <div className="al-colonna al-spazio-5">
          <div className="al-prog__centro-2 al-prog__blocco-1" data-vista="desktop">
            <Miniatura riga={riga} foto={s?.picture ?? null} />
            <Avanzamento
              percento={parte(riga.done_pct)}
              colore={COLORE_ANELLO[riga.group]}
              {...anello}
              intera
            />
            {provvisorie && (
              <p
                className="al-prog__provvisorie al-testo al-testo--piccolo al-testo--tenue al-prog__blocco-15"
                data-vista="desktop"
              >
                <span className="al-ore-provvisorie al-testo al-testo--nota al-testo--forte al-testo--tenue">
                  {provvisorie}
                </span>
              </p>
            )}
            {nonTrovate && s && (
              <div className="al-prog__blocco-15" data-vista="desktop">
                <Avviso
                  tipo="blocco"
                  segno="!"
                  titolo={nonTrovate}
                  testo={t("projects.notFound.why", { notti: nottiNonTrovate(s.not_found) })}
                  azione={t("projects.notFound.how")}
                  a="/notti"
                />
              </div>
            )}
          </div>
        </div>
      </Carta>
      {s && <Sotto s={s} senzaCasa={senzaCasa} />}
    </div>
  )
}

/** The card's picture (board 65): the Archive's photo of the object, the framing written on it. */
function Miniatura({ riga, foto }: { riga: Riga; foto: Anteprima | null }) {
  return (
    <div className="al-colonna al-spazio-2 al-riducibile al-prog__mini" data-vista="desktop">
      <div
        className="al-prog__riquadro-1 al-fondo--cielo"
        role="img"
        aria-label={t("projects.framing.aria", { nome: nomeDi(riga), cosa: inquadratura(riga) })}
      >
        {foto && <Foto foto={foto} />}
        <span className="al-prog__strato-2">{inquadratura(riga)}</span>
      </div>
    </div>
  )
}

/** The photo read as the Archive reads it: with the page's key, shown from memory. */
function Foto({ foto }: { foto: Anteprima }) {
  const src = useFoto(foto)
  return src ? <img src={src} alt="" draggable={false} className="al-prog__mini-foto" /> : null
}

/** Mosaic, nights and measures: the cards under the head (`mos`, 296-297). */
function Sotto({ s, senzaCasa }: { s: Scheda; senzaCasa: boolean }) {
  const f = s.framing
  return (
    <div className="al-prog__blocco-13 al-prog__blocco-18" data-carosello="false">
      {f && s.panels.length > 0 && (
        <div className="al-prog__blocco-14 al-prog__blocco-19" data-carosello="false">
          <Carta
            formato="desktop"
            ritardo={60}
            padding={PAD}
            gap="s-5"
            etichetta={maiuscola(t("ui.word.mosaic"))}
          >
            <div className="al-riga al-riga--base al-tra al-spazio-4">
              <span className="al-testo al-testo--grande al-testo--forte">
                {t("projects.mosaic.shape", { c: numero(f.cols), r: numero(f.rows) })}
              </span>
              <span className="al-testo al-testo--piccolo al-testo--tenue">
                {sottoDelMosaico(s)}
              </span>
            </div>
            <div
              className="al-prog__centro-5 al-prog__blocco-1"
              style={
                { "--prog-grid-template-columns": colonneDelMosaico(f.cols, 4) } as CSSProperties
              }
            >
              {pannelliDelMosaico(s).map((p) => (
                <div key={p.k} className="al-prog__colonna-16 al-interno">
                  <span className="al-riga al-riga--estesa al-tra al-spazio-3">
                    <b className="al-testo al-testo--forte">{p.l}</b>
                    {p.pct && (
                      <span className="al-testo al-testo--piccolo al-testo--tenue">{p.pct}</span>
                    )}
                  </span>
                  <span className="al-testo al-testo--grande al-testo--leggero">
                    {p.fatte}{" "}
                    {p.ob && (
                      <span className="al-testo al-testo--piccolo al-testo--tenue">{p.ob}</span>
                    )}
                  </span>
                  <span className="al-comune__riga-44 al-fondo--traccia">
                    <span
                      className="al-prog__pillola-2 al-fondo--accento al-prog__blocco-20"
                      style={{ "--prog-width": p.w } as CSSProperties}
                    />
                  </span>
                </div>
              ))}
            </div>
            {s.unplaced_frames > 0 && (
              <span className="al-riga al-spazio-3 al-testo al-testo--testo">
                <span className="al-segno al-segno--neutra" aria-hidden="true">
                  ?
                </span>
                {t("projects.mosaic.unplaced", { n: numero(s.unplaced_frames) })}
              </span>
            )}
          </Carta>
        </div>
      )}
      <div className="al-spazio-5 al-prog__blocco-21" data-carosello="false">
        <div className="al-prog__blocco-14 al-prog__blocco-19" data-carosello="false">
          <ProgettiNotti s={s} senzaCasa={senzaCasa} />
        </div>
        <div className="al-prog__blocco-14 al-prog__blocco-19" data-carosello="false">
          <Misure s={s} />
        </div>
      </div>
    </div>
  )
}

/** The three medians (`mis`, 252-255): numbers and the sampling, no verdict (v77 n.11). */
function Misure({ s }: { s: Scheda }) {
  const vai = useNavigate()
  const x = s.measures
  const { sotto, archivio, vuoto } = misureDette(s)
  return (
    <Carta
      formato="desktop"
      ritardo={180}
      padding={PAD}
      gap="s-4"
      etichetta={t("ui.word.theMeasures")}
    >
      <span className="al-riga al-riga--base al-a-capo al-tra al-spazio-3">
        <span className="al-testo al-testo--grande al-testo--forte">
          {t("ui.word.theMeasures")}
        </span>
        {sotto && <span className="al-testo al-testo--nota al-testo--tenue">{sotto}</span>}
      </span>
      {x ? (
        <>
          <div className="al-comune__centro-3 al-prog__blocco-1" data-vista="desktop">
            {vociDelleMisure(x).map((q) => (
              <div key={q.l} className="al-prog__colonna-19 al-interno">
                <span className="al-testo al-testo--nota al-testo--tenue">{q.l}</span>
                <b className="al-testo al-testo--medio al-testo--forte al-testo--una-riga">{q.v}</b>
                {q.s && <span className="al-testo al-testo--nota al-testo--tenue">{q.s}</span>}
              </div>
            ))}
          </div>
          <a
            className="al-prog__riga-27 al-testo al-testo--piccolo al-testo--forte al-prog__blocco-6"
            href={archivio}
            onClick={gesto(() => void vai(archivio))}
          >
            {t("projects.measures.archive")}
          </a>
        </>
      ) : (
        <span className="al-testo al-testo--testo al-testo--tenue">{vuoto}</span>
      )}
    </Carta>
  )
}
