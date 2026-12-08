import { type CSSProperties, useState } from "react"

import type { PlannerObject } from "./api/planner"
import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { Scheletro } from "./componenti/Scheletro"
import { gradi, t } from "./i18n"
import { campoScritto } from "./PlannerDati"
import { CartaDeiMesi, CartaDelProgetto } from "./PlannerInquadraColonna"
import { CartaDellePose } from "./PlannerInquadraPose"
import { CartaDelSalva } from "./PlannerInquadraSalva"
import { PlannerInquadraSchema, passoDellaGriglia } from "./PlannerInquadraSchema"
import { CartaDelloSchema, RigaDellaRotazione } from "./PlannerInquadraComandi"
import {
  SceltaDelMosaico,
  SceltaDelSetup,
  SetupVirtuale,
  notaDelSeeing,
} from "./PlannerInquadraSetup"
import { type Inquadra, type Pop, useInquadra } from "./PlannerInquadraStato"
import { PlannerInquadraStanotte, VETRO } from "./PlannerInquadraStanotte"

type Notte = components["schemas"]["TonightOut"]

/**
 * **Planner > Inquadratura** (tavola v84 143-249), desktop: the object in the field of a setup
 * without the sky map (planner.md, "Schema senza carta"). State and names: `useInquadra`.
 */
export function PlannerInquadra({
  oggetto,
  setupIniziale,
  notte,
  sito,
  oreMese,
  onTorna,
}: {
  oggetto: PlannerObject
  /** The rig the entry asks (`?setup=`, Progetti, Archivio); null: the project's, the frames'. */
  setupIniziale: number | null
  notte: Notte | undefined
  sito: string
  oreMese: number
  onTorna: () => void
}) {
  const q = useInquadra({ oggetto, setupIniziale, sito, onTorna })
  const [snAperto, setSnAperto] = useState(false)
  const { r, s0, pop, setPop } = q

  const fondoCielo: CSSProperties = {
    position: "absolute",
    left: 0,
    top: 0,
    bottom: 0,
    right: 436,
    borderRadius: "var(--raggio-carta)",
    overflow: "hidden",
    background: "var(--cielo)",
    color: "var(--cielo-testo)",
    isolation: "isolate",
    userSelect: "none",
  }

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        zIndex: 3,
        background: "var(--telaio)",
        color: "var(--testo)",
        fontFamily: "var(--carattere)",
      }}
    >
      <div style={fondoCielo}>
        <div
          ref={q.tela}
          role="application"
          tabIndex={0}
          onKeyDown={q.tasto}
          aria-label={t("planner.frame.aria", { id: r.name })}
          style={{ position: "absolute", inset: 0, outlineOffset: -4 }}
        >
          {/* tavola v84 1126: no centre pill while the Mosaico card is open */}
          <Disegno q={q} centro={pop === "mos" ? null : { l: q.centroL, copia: q.copiaL }} />
        </div>

        <div
          style={{
            position: "absolute",
            top: 16,
            left: 16,
            right: 16,
            display: "flex",
            alignItems: "flex-start",
            justifyContent: "space-between",
            gap: 8,
            flexWrap: "wrap",
            zIndex: 5,
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "flex-start",
              gap: 8,
              flex: "1 1 220px",
              minWidth: 0,
              pointerEvents: "auto",
            }}
          >
            <span style={{ display: "flex", gap: 8, alignItems: "center", maxWidth: "100%" }}>
              <button
                type="button"
                onClick={onTorna}
                className="al-bottone al-bottone--vetro al-bottone--piccolo"
                style={{ flex: "none" }}
                title={t("planner.frame.back.title")}
              >
                {t("planner.frame.back")}
              </button>
              <PillolaOggetto q={q} altezza={40} />
            </span>
            <span style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              <BottoneSetup q={q} />
              {!snAperto && (
                <button
                  type="button"
                  onClick={() => setSnAperto(true)}
                  aria-expanded="false"
                  aria-label={t("planner.frame.tonight.open.aria")}
                  className="al-bottone al-bottone--vetro al-bottone--piccolo"
                  style={{ flex: "none" }}
                >
                  {t("planner.frame.tonight.open")}
                </button>
              )}
            </span>
            <PillolaDeiFrame q={q} />
          </div>
          <div
            style={{
              display: "flex",
              gap: 8,
              flex: "none",
              marginLeft: "auto",
              pointerEvents: "auto",
            }}
          >
            <BottoneAdatta q={q} />
          </div>
        </div>

        {snAperto && (
          <PlannerInquadraStanotte
            oggetto={oggetto}
            notte={notte}
            adesso={q.adesso ? gradi(q.adesso.altitude_deg) : null}
            onChiudi={() => setSnAperto(false)}
          />
        )}

        <RigaDellaRotazione
          rot={q.rot}
          onRuota={q.ruota}
          mosaico={q.mos(q.cols, q.rows)}
          mosaicoAperto={pop === "mos"}
          onMosaico={() => setPop(pop === "mos" ? null : "mos")}
        />
        <CartaDelloSchema
          campo={s0}
          griglia={passoDellaGriglia(q.d)}
          oggetto={q.oggettoL}
          setup={q.campoL}
        />
        <Popover q={q} sito={sito} />
      </div>

      <aside
        aria-label={t("planner.plan.aria", { id: r.name })}
        style={{
          position: "absolute",
          top: 0,
          right: 0,
          bottom: 0,
          width: 424,
          display: "flex",
          flexDirection: "column",
          gap: 10,
          overflow: "auto",
        }}
      >
        <CartaDelProgetto nome={q.nomeScritto} onNome={q.setNome} due={q.due} />
        <CartaDeiMesi
          oggetto={oggetto}
          sito={sito}
          oreMese={oreMese}
          meseMigliore={q.crea.data?.best_month ?? null}
        />
        <CartaPose q={q} sito={sito} />
        <CartaDelSalva
          proposta={q.pc}
          avviso={q.avvisoSalva}
          inCorso={q.inCorso}
          riassunto={q.riassunto}
          stagione={q.stagione}
          mese={q.meseDiRitorno}
          salvataggio={q.salvataggio}
          cambi={q.cambiSalva}
        />
      </aside>
    </div>
  )
}

/** The schema with its note or skeleton, inside the gesture area; the same on the phone. */
export function Disegno({
  q,
  centro,
  telefono = null,
}: {
  q: Inquadra
  centro: { l: string; copia: string } | null
  /** Phone: the label carries the angle (tavola v84 1116), handle and label withdrawn under
   *  the full sheet, a narrower note. */
  telefono?: { ritirati: boolean } | null
}) {
  const { s0, box, nota } = q
  return (
    <>
      {s0 && box.w > 0 && (
        <PlannerInquadraSchema
          contorno={q.campo.data?.outline ?? []}
          campo={s0}
          confronto={q.s2}
          d={q.d}
          larghezza={box.w}
          altezza={box.h}
          rotazione={q.rot}
          onRotazione={q.ruota}
          etichetta={t("planner.frame.label", {
            setup: q.nomeSetup,
            campo: telefono ? gradi(q.rot) : campoScritto(s0.width_deg, s0.height_deg),
          })}
          centro={centro}
          ritirati={telefono?.ritirati ?? false}
        />
      )}
      {(nota || !s0) && (
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "45%",
            transform: "translate(-50%,-50%)",
            width: telefono ? 280 : 360,
          }}
        >
          {nota ? (
            <Avviso
              segno={nota.segno}
              titolo={nota.l}
              {...(nota.riprova && { azione: t("action.retry"), onAzione: nota.riprova })}
            />
          ) : (
            <Scheletro
              testo={t("planner.frame.loading")}
              griglia="minmax(0,1fr)"
              carte={[{ h: "120px", blocchi: [{ h: "16px", w: "60%" }, { flex: "1" }] }]}
            />
          )}
        </div>
      )}
    </>
  )
}

/** The object's pill: id, common name, altitude now (tavola v84 152, phone 360). */
export function PillolaOggetto({
  q,
  altezza,
  riempie = false,
}: {
  q: Inquadra
  altezza: number
  /** Phone: the pill takes the row, the altitude at its end (tavola v84 360). */
  riempie?: boolean
}) {
  const { r } = q
  return (
    <span
      style={{
        ...VETRO,
        display: "flex",
        alignItems: "center",
        gap: 10,
        height: altezza,
        minWidth: 0,
        ...(riempie && { flex: 1 }),
        overflow: "hidden",
        padding: "0 16px",
        boxSizing: "border-box",
        borderRadius: 999,
        color: "var(--bianco)",
        fontSize: 14,
      }}
    >
      <b style={{ fontWeight: 600, whiteSpace: "nowrap", flex: "none" }}>{r.name}</b>
      {r.common_name && (
        <span
          style={{
            minWidth: 0,
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
            color: "var(--cielo-testo-2)",
          }}
        >
          {r.common_name}
        </span>
      )}
      <span
        style={{
          whiteSpace: "nowrap",
          fontVariantNumeric: "tabular-nums",
          ...(riempie && { marginLeft: "auto" }),
        }}
      >
        {q.oraL}
      </span>
    </span>
  )
}

/** "Setup {nome} {campo}" with its caret, the Setup popover's opener. */
export function BottoneSetup({ q, telefono = false }: { q: Inquadra; telefono?: boolean }) {
  const { s0, pop, setPop } = q
  return (
    <button
      type="button"
      className="al-bottone al-bottone--vetro"
      onClick={() => setPop(pop === "setup" ? null : "setup")}
      aria-haspopup="listbox"
      aria-expanded={pop === "setup"}
      style={{
        display: "flex",
        alignItems: "center",
        gap: 8,
        minWidth: 0,
        ...(telefono && { height: 44 }),
        boxShadow: q.prova
          ? "inset 0 0 0 1.5px var(--cielo-accento)"
          : "inset 0 0 0 1px rgba(255,255,255,.14)",
      }}
    >
      <span style={{ color: "var(--cielo-testo-2)" }}>{t("planner.frame.setup")}</span>
      <b
        style={{
          fontWeight: 600,
          whiteSpace: "nowrap",
          overflow: "hidden",
          textOverflow: "ellipsis",
          minWidth: 0,
        }}
      >
        {q.nomeSetup}
      </b>
      {s0 && !telefono && (
        <span style={{ color: "var(--cielo-testo-2)", fontVariantNumeric: "tabular-nums" }}>
          {campoScritto(s0.width_deg, s0.height_deg)}
        </span>
      )}
      <span aria-hidden="true" style={{ fontSize: 9, color: "var(--cielo-testo-2)" }}>
        {"\u{25be}"}
      </span>
    </button>
  )
}

/** "Adatta": the whole field back in the middle. */
export function BottoneAdatta({ q, telefono = false }: { q: Inquadra; telefono?: boolean }) {
  return (
    <button
      type="button"
      className="al-bottone al-bottone--vetro"
      onClick={q.adatta}
      aria-label={t("planner.frame.adapt.aria")}
      style={{
        display: "flex",
        alignItems: "center",
        gap: 6,
        flex: "none",
        ...(telefono && { height: 44 }),
      }}
    >
      <svg
        width="15"
        height="15"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        aria-hidden="true"
      >
        <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
      </svg>
      {t("planner.frame.adapt")}
    </button>
  )
}

/** "Inquadratura dai tuoi frame", confirmed or moved (44.3 c). */
export function PillolaDeiFrame({ q }: { q: Inquadra }) {
  const { inq } = q
  if (!inq) return null
  return (
    <span
      role="note"
      style={{
        ...VETRO,
        display: "flex",
        alignItems: "center",
        gap: 10,
        maxWidth: 480,
        minHeight: 44,
        padding: "4px 4px 4px 14px",
        boxSizing: "border-box",
        borderRadius: 22,
        color: "var(--bianco)",
        fontSize: 13,
      }}
    >
      <span
        aria-hidden="true"
        style={{ flex: "none", fontWeight: 700, color: "var(--cielo-accento)" }}
      >
        {inq.segno}
      </span>
      <span
        style={{
          display: "flex",
          flexDirection: "column",
          minWidth: 0,
          flex: 1,
          lineHeight: 1.3,
          padding: "4px 0",
        }}
      >
        <b style={{ fontWeight: 600 }}>{inq.l}</b>
        <span style={{ fontSize: 12, color: "var(--cielo-testo-2)", textWrap: "pretty" }}>
          {inq.sub}
        </span>
      </span>
      {inq.az && (
        <button
          type="button"
          onClick={inq.on}
          className="al-bottone al-bottone--piccolo"
          style={
            inq.segno === "!"
              ? { flex: "none", background: "rgba(255,255,255,.16)", color: "var(--bianco)" }
              : {
                  flex: "none",
                  background: "var(--cielo-accento)",
                  color: "var(--cielo-accento-testo)",
                }
          }
        >
          {inq.az}
        </button>
      )}
    </span>
  )
}

// [T] Planner v84 433, 438, 449: the phone's popovers, under the top bars or above the ruler
const SOTTO_BARRE = "calc(116px + env(safe-area-inset-top, 0px))"
const POSTO_TEL: Record<Exclude<Pop, null>, CSSProperties> = {
  setup: { top: SOTTO_BARRE, left: 12, width: "min(340px, calc(100% - 24px))" },
  trial: { top: SOTTO_BARRE, left: 12, right: 12, width: "auto" },
  mos: {
    left: 12,
    right: 12,
    bottom: "calc(198px + env(safe-area-inset-bottom, 0px))",
    transform: "none",
    width: "auto",
    maxWidth: "none",
  },
}

/** Setup, Setup virtuale and Mosaico, whichever is open. */
export function Popover({
  q,
  sito,
  telefono = false,
}: {
  q: Inquadra
  sito: string
  telefono?: boolean
}) {
  const { pop, setPop } = q
  const posto = telefono ? POSTO_TEL[pop ?? "setup"] : {}
  if (pop === "setup")
    return (
      <SceltaDelSetup
        righe={q.righe}
        carico={q.campi.some((c) => c.isPending)}
        seeing={notaDelSeeing(q.campo.data, sito)}
        confronto={q.confronti}
        onSetup={q.vaiSetup}
        prova={q.prova}
        onProva={q.apriProva}
        onChiudi={() => setPop(null)}
        posto={posto}
      />
    )
  if (pop === "trial")
    return (
      <SetupVirtuale
        prova={{ ...q.dati, sensore: q.idSensore }}
        onProva={q.cambiaProva}
        gruppi={q.gruppi}
        sensoriCarico={q.sensori.isPending}
        campo={q.anteprima.data?.setups[0] ?? null}
        onUsa={q.usaProva}
        tornaA={q.tornaA}
        onTorna={q.lasciaProva}
        onChiudi={() => setPop(null)}
        posto={posto}
      />
    )
  if (pop === "mos")
    return (
      <SceltaDelMosaico
        cols={q.cols}
        rows={q.rows}
        sovrapposizione={q.ov}
        campo={q.s0}
        onMosaico={q.cambiaMosaico}
        onChiudi={() => setPop(null)}
        posto={posto}
      />
    )
  return null
}

/** The `Pose` card, its skeleton or its error. */
export function CartaPose({
  q,
  sito,
  foglio = false,
}: {
  q: Inquadra
  sito: string
  foglio?: boolean
}) {
  if (q.pc)
    return (
      <CartaDellePose
        foglio={foglio}
        proposta={q.pc}
        prova={q.prova}
        sito={sito}
        setup={q.nomeSetup}
        priorita={q.prio}
        onSchema={q.cambiaSchema}
        onRighe={q.setRigheCrea}
        onPriorita={q.setPriorita}
        onStelle={q.cambiaStelle}
      />
    )
  if (q.crea.isError)
    return (
      <Avviso
        segno="!"
        titolo={t("planner.failed")}
        azione={t("action.retry")}
        onAzione={() => void q.crea.refetch()}
      />
    )
  return (
    <Scheletro
      testo={t("planner.crea.loading")}
      griglia="minmax(0,1fr)"
      carte={[{ h: "240px", blocchi: [{ h: "16px", w: "40%" }, { flex: "1" }] }]}
    />
  )
}
