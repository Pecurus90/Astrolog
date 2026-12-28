import type { CSSProperties } from "react"

import type { PlannerObject } from "./api/planner"
import type { TonightOut as Notte } from "./api/tipi"
import { Avviso } from "./componenti/Avviso"
import { Filtri } from "./componenti/Filtri"
import { Icona } from "./componenti/Icona"
import { Scheletro } from "./componenti/Scheletro"
import { gradi, maiuscola, t } from "./i18n"
import { campoScritto } from "./PlannerDati"
import {
  CieloFotografato,
  CreditoDelCielo,
  Dissolvenza,
  SceltaDellaMappa,
} from "./CieloFotografato"
import type { StatoDelCielo } from "./PlannerInquadraCielo"
import { CartaDeiMesi, CartaDelProgetto } from "./PlannerInquadraColonna"
import { CartaDellePose } from "./PlannerInquadraPose"
import { CartaDelSalva } from "./PlannerInquadraSalva"
import { type Centro, PlannerInquadraSchema, passoDellaGriglia } from "./PlannerInquadraSchema"
import { CartaDelloSchema, RigaDellaRotazione } from "./PlannerInquadraComandi"
import { CosaCeQui, filtriAccesi, LegendaDegliOggetti, OggettiSulCielo } from "./PlannerInquadraQui"
import {
  type Prova,
  SceltaDelMosaico,
  SceltaDelSetup,
  SetupVirtuale,
  notaDelSeeing,
} from "./PlannerInquadraSetup"
import { eStretto } from "./PlannerInquadraSegni"
import { type Inquadra, useInquadra } from "./PlannerInquadraStato"
import { SezioneStanotte } from "./PlannerInquadraStanotte"

/** The setup in use: a rig, or the trial one. */
export interface SetupInUso {
  rig: number | null
  prova: Prova | null
}

/** What the Inquadratura reads, on desktop and phone. */
export interface DaInquadrare {
  oggetto: PlannerObject
  /** The rig the entry asks (`?setup=`, Progetti, Archivio); null: the project's, the frames'. */
  setupIniziale: number | null
  /** The trial setup the object before was framed with; null: none. */
  provaIniziale?: Prova | null
  /** "Inquadra questo": another object, in the setup in use. */
  onInquadra?: (key: string, uso: SetupInUso) => void
  notte: Notte | undefined
  sito: string
  oreMese: number
  onTorna: () => void
}

/**
 * **Planner > Inquadratura** (tavola v84 143-249), desktop: the object in the field of a setup
 * over the photographed sky (carta.md), or the schema without it. State and names: `useInquadra`.
 */
export function PlannerInquadra({
  oggetto,
  setupIniziale,
  provaIniziale = null,
  onInquadra,
  notte,
  sito,
  oreMese,
  onTorna,
}: DaInquadrare) {
  const q = useInquadra({ oggetto, setupIniziale, provaIniziale, sito, onTorna })
  const { r, s0, pop, setPop } = q

  return (
    <div className="al-plan__strato-18 al-carattere al-tinta--testo al-fondo--telaio">
      <div className="al-plan__fondo-inquadratura al-tinta--cielo-testo al-fondo--cielo al-angolo-5">
        <div
          ref={q.tela}
          role="application"
          tabIndex={0}
          onKeyDown={q.tasto}
          onWheel={q.rotella}
          {...q.cielo.gesti}
          aria-label={t("planner.frame.aria.keys", { id: r.name })}
          className="al-plan__strato-20"
        >
          <CieloFotografato q={q} />
          {/* tavola v84 1126: no centre pill while the Mosaico card is open */}
          <Disegno
            q={q}
            centro={pop === "mos" ? null : { l: q.centroL, copia: q.copiaL, ricentra: q.ricentra }}
          />
        </div>

        <div className="al-plan__strato-33">
          <div className="al-plan__colonna-14">
            <span className="al-riga al-spazio-3 al-testo--una-riga">
              <button
                type="button"
                onClick={onTorna}
                className="al-bottone al-bottone--tenue al-fisso"
                title={t("planner.frame.back.title")}
              >
                {t("planner.frame.back")}
              </button>
              <PillolaOggetto q={q} />
            </span>
            <span className="al-riga al-a-capo al-spazio-3">
              <BottoneSetup q={q} />
            </span>
            <PillolaDeiFrame q={q} />
          </div>
          <div className="al-colonna al-colonna--a-destra al-spazio-3 al-fisso al-a-destra">
            <div className="al-riga al-spazio-3 al-cliccabile">
              <BottoneOggetti q={q} />
              <SceltaDellaMappa cielo={q.cielo} />
              <BottoneAdatta q={q} />
            </div>
            <Dissolvenza cielo={q.cielo} />
          </div>
        </div>

        <RigaDellaRotazione
          rot={q.rot}
          onRuota={q.ruota}
          mosaico={q.mos(q.cols, q.rows)}
          mosaicoAperto={pop === "mos"}
          onMosaico={() => setPop(pop === "mos" ? null : "mos")}
        />
        <SopraLaFoto q={q} onInquadra={onInquadra} />
        {q.cielo.stato !== "arrivata" && (
          <CartaDelloSchema
            campo={s0}
            griglia={passoDellaGriglia(q.d)}
            stato={STATI[q.cielo.stato]}
            onRiprova={q.cielo.stato === "muta" ? q.cielo.riprova : null}
            oggetto={q.oggettoL}
            setup={q.campoL}
          />
        )}
        <Popover q={q} sito={sito} />
      </div>

      <aside aria-label={t("planner.plan.aria", { id: r.name })} className="al-plan__strato-46">
        <CartaDelProgetto nome={q.nomeScritto} onNome={q.setNome} due={q.due} />
        <SezioneStanotte
          oggetto={oggetto}
          notte={notte}
          adesso={q.adesso ? gradi(q.adesso.altitude_deg) : null}
        />
        <CartaPose q={q} sito={sito} />
        <CartaDeiMesi
          oggetto={oggetto}
          sito={sito}
          oreMese={oreMese}
          meseMigliore={q.crea.data?.best_month ?? null}
        />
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

// The photo's credit, the legend of its objects and what is under a tap.
function SopraLaFoto({
  q,
  onInquadra,
}: {
  q: Inquadra
  onInquadra: DaInquadrare["onInquadra"] | undefined
}) {
  const { oggetti } = q.cielo
  const stretto = eStretto(q.box)
  const massimo = q.s0 && q.campo.data?.mosaic_max
  return (
    <>
      <CreditoDelCielo cielo={q.cielo} stretto={stretto} />
      {q.pop === "oggetti" && <LegendaDegliOggetti o={oggetti} stretto={stretto} />}
      <CosaCeQui
        o={oggetti}
        setup={massimo ? { nome: q.nomeSetup, massimo } : null}
        inquadrato={q.r.key}
        stretto={stretto}
        onChiudi={q.chiudiQui}
        onInquadra={onInquadra && ((key) => onInquadra(key, q.setupInUso))}
      />
    </>
  )
}

// What the Schema card says while there is no image (tavola v139 Planner, `schL`).
const STATI: Record<Exclude<StatoDelCielo, "arrivata">, string> = {
  carico: t("planner.sky.loading"),
  muta: t("planner.sky.silent"),
  senza: t("planner.sky.noWebgl"),
}

/** The schema with its note, inside the gesture area; the same on the phone. */
export function Disegno({
  q,
  centro,
  telefono = null,
}: {
  q: Inquadra
  centro: Centro | null
  /** Phone: the label carries the angle (tavola v84 1116), handle and label withdrawn under
   *  the full sheet. */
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
          sotto={<OggettiSulCielo o={q.cielo.oggetti} />}
          segno={q.cielo.segno}
          conImmagine={q.cielo.stato === "arrivata"}
          ritirati={telefono?.ritirati ?? false}
        />
      )}
      {(nota || !s0) && (
        // the board's strato-21 is the box's centre, where the note sits
        <div
          className="al-plan__strato-21 al-plan__blocco-18"
          style={
            { "--plan-left": `${box.w / 2}px`, "--plan-top": `${box.h / 2}px` } as CSSProperties
          }
        >
          <div
            className="al-plan__strato-32 al-testo--testo al-tinta--cielo-testo al-testo--centro"
            role="status"
          >
            {nota ? (
              <>
                <span className="al-plan__testo-23 al-angolo-4">{nota.l}</span>
                {nota.riprova && (
                  <button
                    type="button"
                    onClick={nota.riprova}
                    className="al-bottone al-bottone--pieno al-bottone--cielo al-cliccabile"
                  >
                    {t("action.retry")}
                  </button>
                )}
              </>
            ) : (
              <span className="al-plan__testo-23 al-angolo-4">{t("planner.frame.loading")}</span>
            )}
          </div>
        </div>
      )}
    </>
  )
}

/** The object's pill: id, common name, altitude now (tavola v139 Planner 141). */
export function PillolaOggetto({ q }: { q: Inquadra }) {
  const { r } = q
  return (
    <span className="al-plan__riga-26 al-filo al-fondo--carta al-angolo-pillola al-testo al-testo--testo al-testo--pieno">
      <b className="al-testo--di-fila al-fisso al-testo al-testo--forte">{r.name}</b>
      {r.common_name && (
        <span className="al-testo--su-cielo al-testo--una-riga al-riducibile">{r.common_name}</span>
      )}
      <span className="al-testo al-testo--di-fila">{q.oraL}</span>
    </span>
  )
}

/** "Setup {nome}" with its caret, the Setup popover's opener; lit by a trial setup. */
export function BottoneSetup({ q }: { q: Inquadra }) {
  const { pop, setPop } = q
  return (
    <button
      type="button"
      className="al-bottone al-bottone--tenue al-riga al-spazio-3 al-riducibile"
      onClick={() => setPop(pop === "setup" ? null : "setup")}
      aria-haspopup="listbox"
      aria-expanded={pop === "setup"}
      data-acceso={q.prova}
    >
      <span className="al-testo--su-cielo">{t("ui.word.rig")}</span>
      {/* the name gives way, not "Adatta" beside it (phone, 390 px) */}
      <b className="al-testo al-testo--forte al-testo--una-riga al-riducibile">{q.nomeSetup}</b>
      <span aria-hidden="true" className="al-testo al-testo--nota al-testo--su-cielo">
        {"\u{25be}"}
      </span>
    </button>
  )
}

/** "Oggetti": the legend of what is on the sky, and its filters; only over the photo. */
function BottoneOggetti({ q }: { q: Inquadra }) {
  const { pop, setPop } = q
  const o = q.cielo.oggetti
  if (!o.attivo) return null
  return (
    <Filtri
      parte="bottone"
      etichetta={maiuscola(t("ui.word.objects"))}
      attivi={filtriAccesi(o.scelte)}
      aperto={pop === "oggetti"}
      onApri={() => setPop(pop === "oggetti" ? null : "oggetti")}
    />
  )
}

/** "Adatta": the whole field back in the middle. */
export function BottoneAdatta({ q }: { q: Inquadra }) {
  return (
    <button
      type="button"
      className="al-bottone al-bottone--tenue al-riga al-spazio-2"
      onClick={q.adatta}
      aria-label={t("planner.frame.adapt.aria")}
    >
      <Icona nome="schermo-intero" />
      {t("planner.frame.adapt")}
    </button>
  )
}

/** "Inquadratura dai tuoi frame", confirmed or moved (44.3 c), as the board's row notice. */
export function PillolaDeiFrame({ q }: { q: Inquadra }) {
  const { inq } = q
  if (!inq) return null
  return (
    <div className="al-plan__riga-28 al-filo al-fondo--carta al-angolo-5 al-testo al-testo--piccolo al-testo--pieno">
      <Avviso
        tipo="riga"
        segno={inq.segno}
        titolo={inq.l}
        testo={inq.sub}
        {...(inq.az && { azione: inq.az, onAzione: inq.on })}
      />
    </div>
  )
}

/** Setup, Setup virtuale and Mosaico, whichever is open. */
export function Popover({ q, sito }: { q: Inquadra; sito: string }) {
  const { pop, setPop } = q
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
      />
    )
  if (pop === "mos")
    return (
      <SceltaDelMosaico
        cols={q.cols}
        rows={q.rows}
        sovrapposizione={q.ov}
        campo={q.s0}
        massimo={q.campo.data?.mosaic_max ?? null}
        onMosaico={q.cambiaMosaico}
        onChiudi={() => setPop(null)}
      />
    )
  return null
}

/** The `Pose` card, its skeleton or its error. */
export function CartaPose({ q, sito }: { q: Inquadra; sito: string }) {
  if (q.pc)
    return (
      <CartaDellePose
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
        titolo={t("state.unreachable")}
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
