import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { type ReactNode, useState } from "react"
import { useNavigate } from "react-router"

import { Avanzamento } from "./componenti/Avanzamento"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { ProgettiModifica } from "./ProgettiModifica"
import { ProgettiNotti } from "./ProgettiNotti"
import { type Riga, anelloDi, durataDi, nomeDi, riempimento, fatteDi } from "./ProgettiDati"
import type { ProjectDetail as Scheda } from "./api/tipi"
import { tintaDi } from "./MisureDati"
import { api } from "./api/client"
import {
  type Chiave,
  decimali,
  giornoMeseAnno,
  nomeDelMese,
  numero,
  oreEMinuti,
  oreOSenzaDurata,
  t,
  giornoIso,
} from "./i18n"

// [T] Progetti.dc.html `L` (302-303)
const MISURE: Record<Formato, { pad: string; h2: string; bh: string; mis: string; mos: number }> = {
  desktop: { pad: "24px 28px", h2: "40px", bh: "40px", mis: "repeat(3,minmax(0,1fr))", mos: 4 },
  telefono: { pad: "20px", h2: "30px", bh: "44px", mis: "repeat(3,minmax(0,1fr))", mos: 2 },
}

/** The group's pill: sign, words and ground (`GRd`, 230); never colour alone. */
function pillola(r: Riga): { segno: string; testo: string; fondo: string; colore: string } {
  switch (r.group) {
    case "running":
      return {
        segno: "●", // glifo-ok: segno della tavola
        testo: t(r.goal_s === null ? "projects.card.running.noGoal" : "projects.card.running"),
        fondo: "var(--buono-fondo)",
        colore: "var(--buono-testo)",
      }
    case "waiting":
      return {
        segno: "◷", // glifo-ok: segno della tavola
        testo:
          r.back_month === null
            ? t("projects.card.waiting.never")
            : t("projects.card.waiting", { mese: nomeDelMese(r.back_month) }),
        fondo: "var(--carta-2)",
        colore: "var(--testo)",
      }
    case "stalled":
      return {
        segno: "!",
        testo: t("projects.card.stalled", { durata: durataDi(r.stalled?.for_months ?? 0) }),
        fondo: "var(--incerto-fondo)",
        colore: "var(--incerto-testo)",
      }
    case "finished":
      return {
        segno: "✓", // glifo-ok: segno della tavola
        testo: t("projects.card.finished", { data: giornoMeseAnnoDi(r.finished_at) }),
        fondo: "var(--carta-2)",
        colore: "var(--testo)",
      }
  }
}

// day, month and year of an ISO date, or empty when there is none
const giornoMeseAnnoDi = (iso: string | null): string => (iso ? giornoMeseAnno(giornoIso(iso)) : "")

/**
 * The card of a project (`s`, 222-299): its group, the one full action, the menu, the ring and
 * the bars, the mosaic, the nights and the medians. Every number from the API.
 */
export function ProgettiScheda({
  riga,
  tutti,
  formato,
  onIndietro,
  onVia,
  senzaCasa,
}: {
  riga: Riga
  tutti: Riga[]
  formato: Formato
  onIndietro: () => void
  onVia: () => void
  /** No home site: no next night to say. */
  senzaCasa: boolean
}) {
  const tel = formato === "telefono"
  const m = MISURE[formato]
  const vai = useNavigate()
  const cache = useQueryClient()
  const id = riga.id
  const dettaglio = useQuery({
    queryKey: ["projects", id],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/projects/{project_id}", {
        params: { path: { project_id: id } },
      })
      if (error) throw new Error(t("projects.failed"))
      return data
    },
  })
  const s = dettaglio.data
  const [menu, setMenu] = useState(false)
  const [conferma, setConferma] = useState(false)
  const [modifica, setModifica] = useState(false)
  const aggiorna = () => cache.invalidateQueries({ queryKey: ["projects"] })
  const segna = useMutation({
    mutationFn: async (g: { finished: boolean }) => {
      const { error } = await api.PATCH("/api/v1/projects/{project_id}", {
        params: { path: { project_id: id } },
        body: { ...g, confirm: false },
      })
      if (error) throw new Error(t("projects.gesture.failed"))
    },
    onSuccess: aggiorna,
  })
  const elimina = useMutation({
    mutationFn: async () => {
      const { error } = await api.DELETE("/api/v1/projects/{project_id}", {
        params: { path: { project_id: id } },
      })
      if (error) throw new Error(t("projects.delete.failed"))
    },
    onSuccess: async () => {
      await aggiorna()
      onVia()
    },
  })

  const gr = pillola(riga)
  const reinquadra = `/planner?p=${id}`
  // both open the Planner, the one place that writes a goal (44.1, Marco 6/12)
  const prima: { l: string; href: string; on?: () => void } = {
    l: t(riga.goal_s === null ? "projects.action.writeGoal" : "projects.action.reframe"),
    href: reinquadra,
    on: () => void vai(reinquadra),
  }
  const voci: { l: string; on: () => void; rosso?: boolean }[] = [
    { l: t("projects.action.edit"), on: () => setModifica(true) },
    riga.group === "finished"
      ? { l: t("projects.action.reopen"), on: () => segna.mutate({ finished: false }) }
      : { l: t("projects.action.finish"), on: () => segna.mutate({ finished: true }) },
    { l: t("projects.action.delete"), on: () => setConferma(true), rosso: true },
  ]
  const azioni = (
    // [T] Progetti.dc.html:52 and :75: the desktop row in the head, the phone's at the card's foot
    <span
      className={tel ? "al-prog__riga-18" : "al-prog__riga-8"}
      style={{
        position: "relative",
        display: "flex",
        gap: "8px",
        alignItems: "center",
        flexWrap: tel ? undefined : "wrap",
      }}
    >
      <a
        className={tel ? "al-prog__riga-19" : "al-prog__riga-9"}
        href={prima.href}
        onClick={gesto(prima.on)}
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
            top: tel ? "auto" : "calc(100% + 6px)",
            bottom: tel ? "calc(100% + 6px)" : "auto",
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

  const proposta = riga.group === "running" && riga.goal_reached && !conferma && !modifica
  return (
    <div className="al-prog__colonna-6">
      {tel && (
        <a className="al-prog__riga-5" href="#" onClick={gesto(onIndietro)}>
          {`← ${t("projects.back")}` /* glifo-ok: freccia della tavola */}
        </a>
      )}
      <Carta formato={formato} padding={m.pad} gap={16} etichetta={nomeDi(riga)}>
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
          {!tel && azioni}
        </div>
        <div className="al-prog__colonna-3">
          <span className="al-prog__riga-10">
            <span className="al-prog__testo-12" style={{ fontSize: m.h2 }}>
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
              style={{ minHeight: m.bh }}
            >
              {t("projects.action.finish")}
            </a>
          </div>
        )}
        {segna.isError && (
          <Avviso tipo="riga" formato={formato} titolo={t("projects.gesture.failed")} />
        )}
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
              <Avviso tipo="riga" formato={formato} titolo={t("projects.delete.failed")} />
            )}
            <span className="al-prog__riga-14">
              <a
                className="al-prog__riga-15"
                href="#"
                onClick={gesto(() => elimina.mutate())}
                style={{ minHeight: m.bh }}
              >
                {elimina.isError ? t("projects.retry") : t("projects.action.delete")}
              </a>
              <a
                href="#"
                onClick={gesto(() => setConferma(false))}
                className="al-bottone al-bottone--contorno al-bottone--blocco al-bottone--a-sinistra"
              >
                {t("projects.cancel")}
              </a>
            </span>
          </div>
        )}
        {modifica && s && (
          <ProgettiModifica
            riga={riga}
            scheda={s}
            tutti={tutti}
            formato={formato}
            onChiudi={() => setModifica(false)}
          />
        )}
        <AvanzamentoDi riga={riga} formato={formato} />
        {tel && azioni}
      </Carta>
      {s && <Sotto s={s} formato={formato} senzaCasa={senzaCasa} />}
    </div>
  )
}

// a project's framing in words: mosaic panels or single frame, with rotation; or none
function inquadratura(r: Riga): string {
  const f = r.framing
  if (!f) return t("projects.framing.none")
  const rot = numero(Math.round(f.rotation_deg))
  return f.cols * f.rows > 1
    ? t("projects.framing", { c: numero(f.cols), r: numero(f.rows), rot })
    : t("projects.framing.single", { rot })
}

/** The ring and the bars (`Avanzamento`), the same as the Dashboard's. */
function AvanzamentoDi({ riga, formato }: { riga: Riga; formato: Formato }) {
  const tel = formato === "telefono"
  const fatte = oreOSenzaDurata(riga.done_s, riga.untimed)
  const ob = riga.goal_s
  const aria =
    ob === null
      ? t("projects.ring.aria.noGoal", { fatte })
      : riga.over_s > 0
        ? t("projects.ring.aria.over", {
            fatte,
            ob: oreEMinuti(ob),
            pct: numero(riga.done_pct ?? 0),
            oltre: oreEMinuti(riga.over_s),
          })
        : t("projects.ring.aria", { fatte, ob: oreEMinuti(ob), pct: numero(riga.done_pct ?? 0) })
  const obiettivo =
    ob === null
      ? "—" // glifo-ok: segno della tavola
      : riga.over_s > 0
        ? t("projects.ring.overGoal", { ob: oreEMinuti(ob), oltre: oreEMinuti(riga.over_s) })
        : oreEMinuti(ob)
  const mosaico = (riga.framing?.cols ?? 1) * (riga.framing?.rows ?? 1) > 1
  return (
    <div
      className="al-prog__centro-2"
      style={{ gridTemplateColumns: tel ? "104px minmax(0,1fr)" : "200px minmax(0,1fr)" }}
    >
      <Avanzamento
        anello={riempimento(riga)}
        testo={anelloDi(riga)}
        sotto={t("projects.ring.of")}
        fatte={fatte}
        obiettivo={`${t("projects.row.of", { ore: obiettivo })}`}
        aria={aria}
        titolo={t(mosaico ? "projects.perFilter.mosaic" : "projects.perFilter")}
        filtri={riga.bar.map((b) => ({
          l: b.filter_name ?? t("projects.noFilter"),
          c: tintaDi(b.passband ?? undefined).fondo,
          w: `${Math.min(100, b.done_pct ?? 0)}%`,
          fatte: fatteDi(b.done_s, b.untimed),
          ob: b.goal_s ? ` ${t("projects.row.of", { ore: oreEMinuti(b.goal_s) })}` : "",
        }))}
        colonna="auto"
        piccola={tel}
        formato={formato}
      />
    </div>
  )
}

/** Mosaic, nights and measures: the cards under the head. */
function Sotto({ s, formato, senzaCasa }: { s: Scheda; formato: Formato; senzaCasa: boolean }) {
  const m = MISURE[formato]
  const f = s.framing
  let mosaico: ReactNode = null
  // the even share the API wrote on every panel (no panel goals of its own): the board's "a pannello"
  const prima = s.panels[0]?.goal_s ?? null
  const quota = s.panels.every((p) => p.goal_s === prima) ? prima : null
  if (f && s.panels.length > 0) {
    mosaico = (
      <Carta formato={formato} padding={m.pad} gap={14} etichetta={t("projects.mosaic")}>
        <div className="al-prog__riga-20">
          <span className="al-prog__testo-26">
            {t("projects.mosaic.shape", { c: numero(f.cols), r: numero(f.rows) })}
          </span>
          <span className="al-prog__testo-16">
            {quota === null
              ? t("projects.mosaic.sub", { ov: numero(f.overlap_pct) })
              : t("projects.mosaic.sub.share", {
                  ov: numero(f.overlap_pct),
                  ore: oreEMinuti(quota),
                })}
          </span>
        </div>
        <div
          className="al-prog__centro-5"
          style={{ gridTemplateColumns: `repeat(${Math.min(f.cols, m.mos)},minmax(0,1fr))` }}
        >
          {s.panels.map((p) => {
            const pct = Math.min(100, p.done_pct ?? 0)
            return (
              <div key={p.panel} className="al-prog__colonna-16">
                <span className="al-prog__riga-21">
                  <b className="al-prog__testo-27">
                    {t("projects.mosaic.panel", { i: numero(p.panel) })}
                  </b>
                  {p.done_pct !== null && (
                    <span className="al-prog__testo-16">{`${numero(p.done_pct)}%`}</span>
                  )}
                </span>
                <span className="al-prog__testo-28">
                  {oreOSenzaDurata(p.done_s, p.untimed)}{" "}
                  {p.goal_s !== null && (
                    <span className="al-prog__testo-16">
                      {t("projects.row.of", { ore: oreEMinuti(p.goal_s) })}
                    </span>
                  )}
                </span>
                <span className="al-prog__riga-22">
                  <span className="al-prog__pillola-2" style={{ width: `${pct}%` }} />
                </span>
              </div>
            )
          })}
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
        <ProgettiNotti s={s} formato={formato} senzaCasa={senzaCasa} />
        <Misure s={s} formato={formato} />
      </div>
    </div>
  )
}

// word for each sampling verdict: under, ideal, over
const CAMPIONAMENTO: Record<string, Chiave> = {
  under: "measures.sampling.under",
  ideal: "measures.sampling.ideal",
  over: "measures.sampling.over",
}

/** The three medians (`mis`, 252-255): numbers, the sampling in words; no verdict (v77 n.11). */
function Misure({ s, formato }: { s: Scheda; formato: Formato }) {
  const m = MISURE[formato]
  const vai = useNavigate()
  const x = s.measures
  const voci = x
    ? [
        {
          l: t("projects.measures.fwhm"),
          v:
            [
              x.fwhm_arcsec === null ? null : `${decimali(x.fwhm_arcsec, 1)}″`, // glifo-ok: secondi d arco
              x.fwhm_px === null ? null : `${decimali(x.fwhm_px, 1)} px`,
            ]
              .filter(Boolean)
              .join(" · ") || "—", // glifo-ok: segni della tavola
          s: x.sampling ? t(CAMPIONAMENTO[x.sampling] as Chiave) : "",
        },
        {
          l: t("projects.measures.eccentricity"),
          v: x.eccentricity === null ? "—" : decimali(x.eccentricity, 2), // glifo-ok: segno della tavola
          s: "",
        },
        {
          l: t("projects.measures.sky"),
          v: x.sqm === null ? "—" : t("projects.measures.sqm", { v: decimali(x.sqm, 1) }), // glifo-ok: segno della tavola
          s: "",
        },
      ]
    : []
  return (
    <Carta formato={formato} padding={m.pad} gap={12} etichetta={t("projects.measures")}>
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
          <div className="al-prog__centro-6" style={{ gridTemplateColumns: m.mis }}>
            {voci.map((q) => (
              <div key={q.l} className="al-prog__colonna-19">
                <span className="al-prog__testo-7">{q.l}</span>
                <b className="al-prog__blocco-17">{q.v}</b>
                {q.s && <span className="al-prog__testo-33">{q.s}</span>}
              </div>
            ))}
          </div>
          <a
            className="al-prog__riga-27"
            href={`/archivio?q=${encodeURIComponent(s.object_name)}`}
            onClick={gesto(() => void vai(`/archivio?q=${encodeURIComponent(s.object_name)}`))}
            style={{ minHeight: formato === "telefono" ? "44px" : "34px" }}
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
