import { type CSSProperties, type ReactNode, useEffect, useRef, useState } from "react"

import type { PlannerObject } from "./api/planner"
import { trattieni, useApertura } from "./componenti/Finestra"
import type { components } from "./api/schema"
import { Pillola } from "./componenti/Pillola"
import { type Chiave, gradi, t } from "./i18n"
import {
  BottoneAdatta,
  BottoneSetup,
  CartaPose,
  Disegno,
  PillolaDeiFrame,
  PillolaOggetto,
  Popover,
} from "./PlannerInquadra"
import {
  CartaDeiMesi,
  CartaDelProgetto,
  pillolaDellaStagione,
  stagioneBreve,
} from "./PlannerInquadraColonna"
import { RigaDellaRotazione, RotazioneMini } from "./PlannerInquadraComandi"
import {
  AvvisoDelSalva,
  BarraInCorso,
  IconaSalva,
  type Salva,
  useSalva,
} from "./PlannerInquadraSalva"
import { passoDellaGriglia } from "./PlannerInquadraSchema"
import { AiutoDeiGesti, AltroSulCielo, PillolaDellePagine, useAiuto } from "./PlannerInquadraPagine"
import { PillolaDelCampo } from "./PlannerInquadraSetup"
import { type Inquadra, useInquadra } from "./PlannerInquadraStato"
import { SezioneStanotte, VETRO } from "./PlannerInquadraStanotte"

type Notte = components["schemas"]["TonightOut"]
type Altezza = "chiuso" | "meta" | "pieno"
type Sezione = "notte" | "stagione" | "frame"

// [T] Planner v84 563, 559: the ruler opens full, folds after 4,5 s; after a drag 3,5 s
const RIGHELLO_MS = 4500
const RIGHELLO_DOPO_MS = 3500
// [T] Planner v84 1147-1148: a tap on the handle (under 8 px) toggles; a pull of 10 px opens
// the sheet from the access bar, past 140 px all of it; the tap after a pull waits 400 ms
const TOCCO_PX = 8
const TIRA_PX = 10
const TIRA_TUTTO_PX = 140
const DOPO_TIRA_MS = 400
// [T] Planner v84 1150-1151: the spy reads 40 px under the top; a tab's scroll holds it 700 ms
const SPIA_PX = 40
const SPIA_FERMA_MS = 700

const NIENTE = () => {}
const SICURO_ALTO = "env(safe-area-inset-top, 0px)"
const SICURO_BASSO = "env(safe-area-inset-bottom, 0px)"
const LINGUETTE: readonly [Sezione, Chiave][] = [
  ["notte", "planner.frame.tonight.title"],
  ["stagione", "planner.season.title"],
  ["frame", "planner.crea.title"],
] as const

/**
 * **Planner > Inquadratura** on the phone (tavola v84 348-463): the schema over the whole screen,
 * the bars over it, the ruler, the access bar and the plan in a sheet at three heights. State and
 * names: `useInquadra`, as on the desktop.
 */
export function PlannerInquadraTelefono({
  oggetto,
  setupIniziale,
  notte,
  sito,
  oreMese,
  onTorna,
}: {
  oggetto: PlannerObject
  setupIniziale: number | null
  notte: Notte | undefined
  sito: string
  oreMese: number
  onTorna: () => void
}) {
  const [altezza, setAltezza] = useState<Altezza>("chiuso")
  const [pagine, setPagine] = useState(false)
  const [altro, setAltro] = useState(false)
  const aiuto = useAiuto()
  // focus in on opening, back on leaving; Esc is the sky's own chain (useInquadra)
  const dentro = useApertura(NIENTE)
  // tavola v84 601 `_esc`: Esc closes the open sheet before leaving
  const esc = altro
    ? () => setAltro(false)
    : altezza === "chiuso"
      ? onTorna
      : () => setAltezza("chiuso")
  const q = useInquadra({ oggetto, setupIniziale, sito, onTorna: esc, foglio: altezza })
  const { r, pop, setPop } = q
  // tavola v84 1083: Mosaico open keeps the sheet down
  const fg: Altezza = pop === "mos" ? "chiuso" : altezza
  const chiuso = fg === "chiuso"
  // tavola v84 1134-1135: Setup and Mosaico fold the pages back into the bubble
  useEffect(() => {
    if (pop) setPagine(false)
  }, [pop])
  const pagineAperte = pagine && chiuso
  const salva = useSalva({
    proposta: q.pc,
    stagione: q.stagione,
    mese: q.meseDiRitorno,
    salvataggio: q.salvataggio,
    cambi: q.cambiSalva,
  })
  const righello = useRighello(pop === "mos")

  const apri = (a: Altezza) => {
    setAltezza(a)
    if (a !== "chiuso") {
      setPop(null)
      setPagine(false)
      setAltro(false)
    }
  }
  const visibileAlto: CSSProperties = {
    opacity: fg === "pieno" ? 0 : 1,
    transition: "opacity .3s",
  }

  return (
    // covers the frame's head and bubble: modal like a window, Tab stays over the sky (#131)
    <div
      data-formato="telefono"
      ref={dentro}
      tabIndex={-1}
      role="dialog"
      aria-modal="true"
      aria-label={t("planner.frame.aria", { id: r.name })}
      onKeyDown={trattieni}
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 25,
        overflow: "hidden",
        background: "var(--cielo)",
        color: "var(--cielo-testo)",
        fontFamily: "var(--carattere)",
        userSelect: "none",
        WebkitUserSelect: "none",
        isolation: "isolate",
      }}
    >
      <div
        ref={q.tela}
        role="application"
        tabIndex={0}
        onKeyDown={q.tasto}
        // tavola v84 1104: a tap on the sky closes the popover, else the sheet
        onClick={(e) => {
          if (e.target !== e.currentTarget) return
          if (pop) setPop(null)
          else if (!chiuso) setAltezza("chiuso")
        }}
        aria-label={t("planner.frame.aria", { id: r.name })}
        style={{ position: "absolute", inset: 0, outlineOffset: -4 }}
      >
        <Disegno q={q} centro={null} telefono={{ ritirati: fg === "pieno" }} />
      </div>

      <div
        style={{
          position: "absolute",
          top: `calc(12px + ${SICURO_ALTO})`,
          left: 12,
          right: 12,
          display: "flex",
          gap: 8,
          alignItems: "center",
          pointerEvents: fg === "pieno" ? "none" : "auto",
          ...visibileAlto,
        }}
      >
        <button
          type="button"
          className="al-bottone al-bottone--vetro al-bottone--icona"
          onClick={onTorna}
          aria-label={t("planner.frame.back.aria")}
          style={{ flex: "none", display: "grid", placeItems: "center" }}
        >
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M15 5l-7 7 7 7" />
          </svg>
        </button>
        <PillolaOggetto q={q} altezza={44} riempie />
      </div>
      <div
        style={{
          position: "absolute",
          top: `calc(64px + ${SICURO_ALTO})`,
          left: 12,
          right: 12,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: 8,
          pointerEvents: fg === "pieno" ? "none" : "auto",
          ...visibileAlto,
        }}
      >
        <BottoneSetup q={q} telefono />
        <BottoneAdatta q={q} telefono />
      </div>
      <div
        style={{
          position: "absolute",
          top: `calc(116px + ${SICURO_ALTO})`,
          left: 12,
          right: 12,
          display: "flex",
          flexDirection: "column",
          alignItems: "stretch",
          gap: 6,
          pointerEvents: fg === "pieno" ? "none" : "auto",
          ...visibileAlto,
        }}
      >
        <PillolaDeiFrame q={q} />
        <NotaDelloSchema q={q} />
      </div>

      {righello.pieno ? (
        <RigaDellaRotazione
          rot={q.rot}
          onRuota={q.ruota}
          mosaico={q.mos(q.cols, q.rows)}
          mosaicoAperto={pop === "mos"}
          onMosaico={() => {
            if (pop !== "mos") righello.tieni()
            setPop(pop === "mos" ? null : "mos")
          }}
          telefono={{ visibile: chiuso, onFine: righello.piega }}
        />
      ) : (
        <RotazioneMini
          rot={q.rot}
          mosaico={q.mos(q.cols, q.rows)}
          visibile={chiuso}
          onApri={righello.apri}
          onMosaico={() => {
            righello.tieni()
            setPop("mos")
          }}
        />
      )}

      <BarraDiAccesso
        q={q}
        salva={salva}
        sito={sito}
        oggetto={oggetto}
        visibile={chiuso && !pagineAperte}
        spostata={pagineAperte}
        onApri={apri}
      />
      <PillolaDellePagine
        aperta={pagineAperte}
        visibile={chiuso}
        altro={altro}
        onAperta={(a) => {
          setPagine(a)
          setPop(null)
        }}
        onAltro={() => setAltro(true)}
      />
      <Foglio
        q={q}
        salva={salva}
        oggetto={oggetto}
        notte={notte}
        sito={sito}
        oreMese={oreMese}
        altezza={fg}
        onAltezza={apri}
      />

      <Popover q={q} sito={sito} telefono />
      {altro && <AltroSulCielo onChiudi={() => setAltro(false)} />}
      {aiuto.dovuto && chiuso && !pop && !altro && <AiutoDeiGesti onVia={aiuto.via} />}
      <AvvisoDelSalva
        s={salva}
        stile={{
          position: "absolute",
          left: 12,
          right: 12,
          bottom: chiuso ? `calc(176px + ${SICURO_BASSO})` : 24,
          zIndex: 30,
          minHeight: 52,
          borderRadius: 18,
          background: "var(--carta)",
          boxShadow: "0 16px 40px rgba(0,0,0,.5)",
        }}
      />
      {salva.finestra}
    </div>
  )
}

/** The ruler full or folded: full at the start and while Mosaico is open, folded later. */
function useRighello(mosaico: boolean) {
  const [aperto, setAperto] = useState(true)
  const tempo = useRef<number | undefined>(undefined)
  const piega = (ms = RIGHELLO_DOPO_MS) => {
    window.clearTimeout(tempo.current)
    tempo.current = window.setTimeout(() => setAperto(false), ms)
  }
  useEffect(() => {
    tempo.current = window.setTimeout(() => setAperto(false), RIGHELLO_MS)
    return () => window.clearTimeout(tempo.current)
  }, [])
  // tavola v84 1136: closing Mosaico folds the ruler again after its pause
  const prima = useRef(mosaico)
  useEffect(() => {
    if (prima.current && !mosaico) {
      window.clearTimeout(tempo.current)
      tempo.current = window.setTimeout(() => setAperto(false), RIGHELLO_DOPO_MS)
    }
    prima.current = mosaico
  }, [mosaico])
  return {
    pieno: aperto || mosaico,
    apri: () => {
      setAperto(true)
      piega()
    },
    piega: () => piega(),
    // tavola v84 1129 `mos()`: opening Mosaico unfolds the ruler and stops its timer
    tieni: () => {
      window.clearTimeout(tempo.current)
      setAperto(true)
    },
  }
}

/** "Schema" over the sky (tavola v84 367): the grid, the compass, the fit, why there is no image. */
function NotaDelloSchema({ q }: { q: Inquadra }) {
  const s0 = q.s0
  if (!s0) return null
  return (
    <div
      role="note"
      aria-label={t("planner.frame.schema")}
      style={{
        ...VETRO,
        alignSelf: "flex-start",
        display: "flex",
        alignItems: "center",
        gap: "6px 10px",
        flexWrap: "wrap",
        maxWidth: "100%",
        padding: "8px 12px",
        boxSizing: "border-box",
        borderRadius: 18,
        color: "var(--bianco)",
        fontSize: 12,
      }}
    >
      <b style={{ fontWeight: 600 }}>{t("planner.frame.schema")}</b>
      <span style={{ color: "var(--cielo-testo-2)" }}>
        {t("planner.frame.schema.compass", { griglia: passoDellaGriglia(q.d) })}
      </span>
      <PillolaDelCampo fit={s0.fit} breve />
      <span style={{ flexBasis: "100%", color: "var(--cielo-testo-2)", textWrap: "pretty" }}>
        {q.oggettoL}
        {" \u{00b7} "}
        {t("planner.frame.schema.state")}
      </span>
    </div>
  )
}

/** Words of the access bar (tavola v84 1066 `accT`): the season in short and where it stands. */
function accessoDi(oggetto: PlannerObject, stagione: Inquadra["stagione"], sito: string): string {
  if (stagione === "noSite") return t("planner.sheet.access.noSite")
  if (stagione === "never") return t("planner.sheet.access.never", { sito })
  return t(stagione === "good" ? "planner.sheet.access.good" : "planner.sheet.access.waiting", {
    mesi: stagioneBreve(oggetto),
  })
}

/** The access bar (tavola v84 381-384): open the plan by a tap or a pull, and the round Salva. */
function BarraDiAccesso({
  q,
  salva,
  sito,
  oggetto,
  visibile,
  spostata,
  onApri,
}: {
  q: Inquadra
  salva: Salva
  sito: string
  oggetto: PlannerObject
  visibile: boolean
  /** The pages are open over it: it steps aside (tavola v84 1142 `accX`). */
  spostata: boolean
  onApri: (a: Altezza) => void
}) {
  const presa = useRef<number | null>(null)
  const tirato = useRef(0)
  const b = salva.bottone
  const spento = b.no || salva.attesa
  return (
    <div
      onPointerDown={(e) => (presa.current = e.clientY)}
      onPointerCancel={() => (presa.current = null)}
      onPointerUp={(e) => {
        const dy = presa.current === null ? 0 : e.clientY - presa.current
        presa.current = null
        if (dy < -TIRA_PX) {
          tirato.current = Date.now()
          onApri(dy < -TIRA_TUTTO_PX ? "pieno" : "meta")
        }
      }}
      inert={!visibile}
      style={{
        touchAction: "none",
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 0,
        height: `calc(96px + ${SICURO_BASSO})`,
        boxSizing: "border-box",
        // [T] tavola v84 381: 88 px on the left, room for the pages' bubble
        padding: `18px 12px ${SICURO_BASSO} 88px`,
        borderRadius: "28px 28px 0 0",
        display: "flex",
        alignItems: "center",
        gap: 8,
        background: "var(--carta)",
        color: "var(--testo)",
        boxShadow: "var(--ombra-bordo)",
        zIndex: 5,
        opacity: visibile ? 1 : 0,
        pointerEvents: visibile ? "auto" : "none",
        transform: `translateX(${spostata ? 30 : 0}px)`,
        transition: "opacity .3s, transform .45s var(--curva-entrata)",
      }}
    >
      <span
        aria-hidden="true"
        style={{
          position: "absolute",
          left: "50%",
          top: 8,
          width: 40,
          height: 5,
          marginLeft: -20,
          borderRadius: 3,
          background: "var(--linea)",
          pointerEvents: "none",
        }}
      />
      <button
        type="button"
        className="al-tocco"
        onClick={() => {
          if (Date.now() - tirato.current >= DOPO_TIRA_MS) onApri("meta")
        }}
        aria-label={t("planner.sheet.open.aria")}
        style={{
          flex: 1,
          minWidth: 0,
          height: 56,
          borderRadius: 28,
          paddingLeft: 14,
          color: "inherit",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "flex-start",
          textAlign: "left",
        }}
      >
        <b style={{ ...UNA_RIGA, fontSize: 17, fontWeight: 500, lineHeight: 1.1 }}>
          {accessoDi(oggetto, q.stagione, sito)}
        </b>
        <span style={{ ...UNA_RIGA, fontSize: 11, color: "var(--tenue)" }}>{q.riassuntoBreve}</span>
      </button>
      <button
        type="button"
        className="al-bottone al-bottone--icona"
        onClick={salva.clic}
        aria-label={b.aria}
        aria-disabled={spento || undefined}
        style={{
          flex: "none",
          width: 56,
          height: 56,
          borderRadius: "50%",
          display: "grid",
          placeItems: "center",
          // [T] tavola v84 979: off in carta-2 on the sheet's edge, else the sky's accent
          background: spento ? "var(--carta-2)" : "var(--cielo-accento)",
          color: spento ? "var(--tenue)" : "var(--cielo-accento-testo)",
          transition: "background .3s",
        }}
      >
        <IconaSalva salvato={salva.salvato} lato={20} />
      </button>
    </div>
  )
}

const UNA_RIGA: CSSProperties = {
  maxWidth: "100%",
  whiteSpace: "nowrap",
  overflow: "hidden",
  textOverflow: "ellipsis",
}

/** The sheet (tavola v84 388-431): handle, head with Salva, tabs that follow the scroll. */
function Foglio({
  q,
  salva,
  oggetto,
  notte,
  sito,
  oreMese,
  altezza,
  onAltezza,
}: {
  q: Inquadra
  salva: Salva
  oggetto: PlannerObject
  notte: Notte | undefined
  sito: string
  oreMese: number
  altezza: Altezza
  onAltezza: (a: Altezza) => void
}) {
  const chiuso = altezza === "chiuso"
  const pieno = altezza === "pieno"
  const presa = useRef<number | null>(null)
  const scorre = useRef<HTMLDivElement>(null)
  const sezioni = useRef<Record<Sezione, HTMLDivElement | null>>({
    notte: null,
    stagione: null,
    frame: null,
  })
  const ferma = useRef(0)
  const [sez, setSez] = useState<Sezione>("notte")
  const b = salva.bottone
  const pillola = pillolaDellaStagione(oggetto)

  const vai = (k: Sezione) => {
    const el = sezioni.current[k]
    ferma.current = Date.now()
    scorre.current?.scrollTo({ top: (el?.offsetTop ?? 0) - 2, behavior: "smooth" })
    setSez(k)
  }
  const spia = (el: HTMLDivElement) => {
    if (Date.now() - ferma.current < SPIA_FERMA_MS) return
    const y = el.scrollTop + SPIA_PX
    let qui: Sezione = "notte"
    for (const [k] of LINGUETTE) {
      const s = sezioni.current[k]
      if (s && s.offsetTop <= y) qui = k
    }
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 2) qui = "frame"
    if (qui !== sez) setSez(qui)
  }
  const sezione = (k: Sezione, figlio: ReactNode) => (
    <div
      ref={(el) => {
        sezioni.current[k] = el
      }}
    >
      {figlio}
    </div>
  )

  return (
    <div
      aria-label={t("planner.plan.aria", { id: q.r.name })}
      inert={chiuso}
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 0,
        zIndex: 10,
        // [T] Planner v84 1144: 58% half, 91% full
        height: pieno ? "91%" : "58%",
        transform: `translateY(${chiuso ? "100%" : "0%"})`,
        transition: "height .42s var(--curva-entrata), transform .42s var(--curva-entrata)",
        background: "var(--carta)",
        color: "var(--testo)",
        borderRadius: "28px 28px 0 0",
        boxShadow: "var(--ombra-foglio)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        userSelect: "text",
        WebkitUserSelect: "text",
      }}
    >
      <button
        type="button"
        className="al-tocco"
        onPointerDown={(e) => {
          presa.current = e.clientY
          // drag ends here even off the 44 px handle
          e.currentTarget.setPointerCapture?.(e.pointerId)
        }}
        onPointerCancel={() => (presa.current = null)}
        onPointerUp={(e) => {
          // [T] Planner v84 1147: d read on release, 8 px is a tap
          const d = presa.current === null ? 0 : e.clientY - presa.current
          presa.current = null
          if (Math.abs(d) < TOCCO_PX) onAltezza(pieno ? "meta" : "pieno")
          else if (d < 0) onAltezza("pieno")
          else onAltezza(pieno ? "meta" : "chiuso")
        }}
        onClick={(e) => {
          // keyboard click only (detail 0); pointer handled on release
          if (e.detail === 0) onAltezza(pieno ? "meta" : "pieno")
        }}
        aria-label={t(pieno ? "planner.sheet.lower" : "planner.sheet.raise")}
        style={{
          flex: "none",
          height: 44,
          marginBottom: -8,
          display: "grid",
          placeItems: "center",
          touchAction: "none",
        }}
      >
        <span
          aria-hidden="true"
          style={{ width: 40, height: 5, borderRadius: 3, background: "var(--linea)" }}
        />
      </button>
      <div
        style={{
          flex: "none",
          display: "flex",
          alignItems: "center",
          gap: 12,
          padding: "0 16px 10px",
        }}
      >
        <span style={{ display: "flex", flexDirection: "column", flex: 1, minWidth: 0 }}>
          <span style={{ display: "flex", alignItems: "baseline", gap: 8, flexWrap: "wrap" }}>
            <b style={{ fontSize: 26, fontWeight: 300, lineHeight: 1 }}>{stagioneBreve(oggetto)}</b>
            <Pillola esito={pillola.esito} testo={pillola.testo} dimensione="piccola" />
          </span>
          <span style={{ ...UNA_RIGA, fontSize: 12, color: "var(--tenue)" }}>
            {q.r.name}
            {" \u{00b7} "}
            {q.riassuntoBreve}
          </span>
        </span>
        <button
          type="button"
          onClick={salva.clic}
          aria-disabled={b.no || salva.attesa || undefined}
          aria-label={b.aria}
          className="al-bottone al-bottone--pieno"
          style={{ flex: "none", gap: 8, padding: "0 16px" }}
        >
          <IconaSalva salvato={salva.salvato} />
          {b.breve}
        </button>
      </div>
      {q.avvisoSalva && (
        <span
          role="note"
          style={{
            flex: "none",
            margin: "0 16px 8px",
            fontSize: 13,
            lineHeight: 1.4,
            textWrap: "pretty",
          }}
        >
          {q.avvisoSalva}
        </span>
      )}
      {q.inCorso && (
        <BarraInCorso
          inCorso={q.inCorso}
          stile={{ flex: "none", margin: "-6px 16px 4px", minHeight: 44 }}
        />
      )}
      <div
        role="tablist"
        aria-label={t("planner.sheet.tabs")}
        style={{
          flex: "none",
          display: "flex",
          gap: 18,
          padding: "0 16px",
          borderBottom: "1px solid var(--linea)",
          overflowX: "auto",
          scrollbarWidth: "none",
        }}
      >
        {LINGUETTE.map(([k, l]) => {
          const on = sez === k
          return (
            <button
              key={k}
              type="button"
              className="al-tocco"
              role="tab"
              aria-selected={on}
              onClick={() => vai(k)}
              style={{
                flex: "none",
                minHeight: 44,
                minWidth: 44,
                borderBottom: `2px solid ${on ? "var(--accento)" : "transparent"}`,
                marginBottom: -1,
                color: on ? "var(--testo)" : "var(--tenue)",
                fontSize: 14,
                fontWeight: on ? 600 : 500,
              }}
            >
              {t(l)}
            </button>
          )
        })}
      </div>
      <div
        ref={scorre}
        onScroll={(e) => spia(e.currentTarget)}
        style={{
          position: "relative",
          flex: 1,
          minHeight: 0,
          overflowY: "auto",
          padding: `0 16px calc(28px + ${SICURO_BASSO})`,
          scrollbarWidth: "none",
        }}
      >
        <CartaDelProgetto nome={q.nomeScritto} onNome={q.setNome} due={q.due} foglio />
        {sezione(
          "notte",
          <SezioneStanotte
            oggetto={oggetto}
            notte={notte}
            adesso={q.adesso ? gradi(q.adesso.altitude_deg) : null}
          />,
        )}
        {sezione(
          "stagione",
          <CartaDeiMesi
            oggetto={oggetto}
            sito={sito}
            oreMese={oreMese}
            meseMigliore={q.crea.data?.best_month ?? null}
            foglio
          />,
        )}
        {sezione("frame", <CartaPose q={q} sito={sito} foglio />)}
      </div>
    </div>
  )
}
