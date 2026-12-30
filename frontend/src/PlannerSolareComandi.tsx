import type { ReactNode } from "react"

import type { Corpo, DatiDelCorpo } from "./api/solare"
import { Icona } from "./componenti/Icona"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { alPiu, maiuscola, numero, t } from "./i18n"
import { RigaDellaRotazione } from "./PlannerInquadraComandi"
import { Riquadro } from "./PlannerInquadraSetup"
import {
  CORPI,
  LARGHI,
  SGUARDO,
  altezzaScritta,
  nomeDelCorpo,
  sottoDelCorpo,
  zoomEntro,
} from "./PlannerSolareDati"
import { type PianoSolare, SOVRAPPOSIZIONE, contoDeiPannelli } from "./PlannerSolareStato"

// how much a press on the zoom buttons counts
const ZOOM = 1.5

/** The choice open over the sky. */
export type Aperto = "corpo" | "setup" | "mosaico" | null

// the two commands that open a choice, each with its own width
const APRE = {
  corpo: "al-bottone al-bottone--tenue al-c-planner-solare__riga-39",
  setup: "al-bottone al-bottone--tenue al-c-planner-solare__riga-40",
} as const

/** A command that opens a choice under it. */
function Apre({
  posto,
  aperto,
  aria,
  acceso = false,
  onApri,
  children,
}: {
  posto: keyof typeof APRE
  aperto: boolean
  aria?: string
  acceso?: boolean
  onApri: () => void
  children: ReactNode
}) {
  return (
    <button
      type="button"
      className={`${APRE[posto]}`}
      onClick={onApri}
      aria-haspopup="dialog"
      aria-expanded={aperto}
      aria-label={aria}
      data-acceso={acceso}
    >
      {children}
      <span className="al-testo--tenue al-testo--nota" aria-hidden="true">
        {"\u25be"}
      </span>
    </button>
  )
}

/** Over the body: which body, which setup, the Sun's light, the zoom. */
export function ComandiSopra({
  corpo,
  dati,
  piano,
  aperto,
  onApri,
}: {
  corpo: Corpo
  dati: DatiDelCorpo | undefined
  piano: PianoSolare
  aperto: Aperto
  onApri: (a: Aperto) => void
}) {
  const { setup, sguardo, setSguardo } = piano
  const nome = nomeDelCorpo(corpo)
  return (
    <div className="al-c-planner-solare__strato-17 al-tinta--testo">
      <span className="al-c-planner-solare__riga-38">
        <Apre
          posto="corpo"
          aperto={aperto === "corpo"}
          aria={t("solar.body.change", { corpo: nome })}
          onApri={() => onApri("corpo")}
        >
          <b className="al-testo al-testo--forte al-testo--di-fila">{nome}</b>
          <span className="al-testo--tenue al-testo--una-riga">
            {dati?.face && sottoDelCorpo(corpo, dati.face)}
          </span>
          <span className="al-testo--di-fila">
            {dati?.here && altezzaScritta(dati.here.altitude_deg)}
          </span>
        </Apre>
        <Apre
          posto="setup"
          aperto={aperto === "setup"}
          acceso={setup.prova !== null}
          onApri={() => onApri("setup")}
        >
          <span className="al-testo--tenue">{t("ui.word.rig")}</span>
          <b className="al-testo al-testo--forte al-testo--una-riga">{setup.nome}</b>
        </Apre>
      </span>
      <span className="al-c-planner-solare__riga-41">
        {corpo === "sun" && (
          <div className="al-c-planner-solare__riga-42">
            <PillolaScelta
              ruolo="radio"
              etichetta={t("solar.sun.light")}
              opzioni={[
                {
                  l: t("solar.sun.white"),
                  sel: piano.luce === "white",
                  on: () => piano.setFiltro("none"),
                },
                {
                  l: t("solar.filter.ha"),
                  sel: piano.luce === "ha",
                  on: () => piano.setFiltro("ha"),
                },
              ]}
            />
          </div>
        )}
        <div className="al-c-planner-solare__riga-43">
          {([-1, 1] as const).map((v) => (
            <button
              key={v}
              type="button"
              className="al-bottone al-bottone--tenue al-bottone--icona"
              onClick={() =>
                setSguardo({ ...sguardo, zoom: zoomEntro(corpo, sguardo.zoom * ZOOM ** v) })
              }
              aria-label={t(v > 0 ? "solar.zoom.in" : "solar.zoom.out")}
            >
              <Icona nome={v > 0 ? "piu" : "meno"} />
            </button>
          ))}
        </div>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--in-riga"
          onClick={() => setSguardo(SGUARDO)}
          aria-label={t("solar.fit.aria")}
        >
          <Icona nome="schermo-intero" />
          {t("planner.frame.adapt")}
        </button>
      </span>
    </div>
  )
}

/** The ruler and the mosaic's tile, under the body. */
export function ComandiSotto({
  corpo,
  piano,
  aperto,
  onApri,
}: {
  corpo: Corpo
  piano: PianoSolare
  aperto: Aperto
  onApri: (a: Aperto) => void
}) {
  const pannelli = piano.campo?.mosaic?.count
  const acceso = pannelli ? numero(pannelli) : t("ui.word.dash")
  const detto = piano.conMosaico ? acceso : t("solar.mosaic.off")
  return (
    <RigaDellaRotazione
      rot={piano.rot}
      onRuota={piano.gira}
      mosaico={LARGHI.has(corpo) ? detto : null}
      mosaicoAperto={aperto === "mosaico"}
      onMosaico={() => onApri("mosaico")}
    />
  )
}

/** The bodies, each with its altitude at the hour looked at. */
export function SceltaDelCorpo({
  corpo,
  dati,
  onCorpo,
  onChiudi,
}: {
  corpo: Corpo
  dati: DatiDelCorpo | undefined
  onCorpo: (c: Corpo) => void
  onChiudi: () => void
}) {
  return (
    <Riquadro posto="corpo" aria={t("solar.body")} onChiudi={onChiudi}>
      <PillolaScelta
        forma="risposta"
        ruolo="radio"
        fondo="vuoto"
        etichetta={t("solar.body")}
        opzioni={CORPI.map((c) => {
          const alto = dati?.bodies.find((b) => b.key === c)
          return {
            l: nomeDelCorpo(c),
            sub: alto ? altezzaScritta(alto.altitude_deg) : "",
            sel: c === corpo,
            on: () => onCorpo(c),
          }
        })}
      />
    </Riquadro>
  )
}

/** The rigs of Attrezzatura, each with its focal length. */
export function ElencoDeiRig({
  rigs,
  scelto,
  onRig,
}: {
  rigs: PianoSolare["setup"]["rigs"]
  scelto: number | null
  onRig: (id: number) => void
}) {
  return (
    <PillolaScelta
      forma="risposta"
      ruolo="radio"
      fondo="vuoto"
      etichetta={t("planner.setup.list")}
      opzioni={rigs.map((r) => ({
        l: r.title,
        sub: r.focal_mm === null ? "" : t("solar.setup.focal", { f: alPiu(r.focal_mm, 0) }),
        sel: r.id === scelto,
        on: () => onRig(r.id),
      }))}
    />
  )
}

/** The rigs of Attrezzatura and the trial setup. */
export function SceltaDelSetup({
  setup,
  onChiudi,
}: {
  setup: PianoSolare["setup"]
  onChiudi: () => void
}) {
  const inProva = setup.prova !== null
  const e = (fai: () => void) => () => {
    fai()
    onChiudi()
  }
  return (
    <Riquadro posto="setupSolare" aria={t("planner.setup.list")} onChiudi={onChiudi}>
      <ElencoDeiRig
        rigs={setup.rigs}
        scelto={inProva ? null : (setup.rig?.id ?? null)}
        onRig={(id) => e(() => setup.usa(id))()}
      />
      <span className="al-divisore" aria-hidden="true" />
      <button
        type="button"
        className="al-bottone al-bottone--riga al-c-planner-solare__colonna-20"
        data-acceso={inProva}
        onClick={e(setup.comincia)}
      >
        <b className="al-testo al-testo--testo al-testo--forte">{t("planner.setup.trial")}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("planner.setup.trial.sub")}
        </span>
      </button>
    </Riquadro>
  )
}

/** What to know before shooting the panels. */
function notaDelMosaico(corpo: Corpo, { mosaico, zona }: PianoSolare): string {
  if (mosaico.aZona) return t(zona ? "solar.mosaic.rotation" : "solar.mosaic.draw")
  return t(corpo === "moon" ? "solar.mosaic.terminator" : "solar.mosaic.rotation")
}

/** **Mosaico** (tavola v139 PlannerSolare2 34-38): on or off, the whole body or a zone drawn on
 *  it, the overlap, how many panels. */
export function SceltaDelMosaico({
  corpo,
  piano,
  onChiudi,
}: {
  corpo: Corpo
  piano: PianoSolare
  onChiudi: () => void
}) {
  const { mosaico: m, setMosaico } = piano
  const ov = m.sovrapposizione
  const di = (passo: number) => () => setMosaico({ ...m, sovrapposizione: ov + passo })
  return (
    <Riquadro posto="mosaicoSolare" aria={maiuscola(t("ui.word.mosaic"))} onChiudi={onChiudi}>
      <span className="al-riga al-tra al-spazio-3">
        <b className="al-testo al-testo--medio al-testo--forte">{maiuscola(t("ui.word.mosaic"))}</b>
        <button
          type="button"
          className="al-interruttore"
          role="switch"
          aria-checked={m.acceso}
          onClick={() => setMosaico({ ...m, acceso: !m.acceso })}
        >
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t(m.acceso ? "solar.mosaic.on" : "solar.mosaic.off")}
          </span>
          <span className="al-interruttore__binario">
            <span className="al-interruttore__pomello" />
          </span>
        </button>
      </span>
      {m.acceso && (
        <>
          <PillolaScelta
            forma="segmentato"
            ruolo="radio"
            classe="al-scelta--sottili"
            etichetta={t("solar.mosaic.what")}
            opzioni={[
              {
                l: t(corpo === "moon" ? "solar.mosaic.moon" : "solar.mosaic.sun"),
                sel: !m.aZona,
                on: () => setMosaico({ ...m, aZona: false }),
              },
              {
                l: t("solar.mosaic.zone"),
                sel: m.aZona,
                on: () => setMosaico({ ...m, aZona: true }),
              },
            ]}
          />
          <span className="al-riga al-tra al-spazio-3">
            <span className="al-testo al-testo--testo">{t("planner.frame.mosaic.overlap")}</span>
            <PillolaScelta
              forma="contatore"
              etichetta={t("planner.frame.mosaic.overlap")}
              opzioni={[
                {
                  l: `${numero(ov)}%`,
                  meno: ov > 0 ? di(-SOVRAPPOSIZIONE.passo) : undefined,
                  piu: ov < SOVRAPPOSIZIONE.massima ? di(SOVRAPPOSIZIONE.passo) : undefined,
                  menoL: t("solar.mosaic.less"),
                  piuL: t("solar.mosaic.more"),
                },
              ]}
            />
          </span>
          <span className="al-c-planner-solare__colonna-21 al-separato">
            <b className="al-testo al-testo--grande">{contoDeiPannelli(piano.campo)}</b>
            <span className="al-testo al-testo--nota al-testo--tenue">
              {notaDelMosaico(corpo, piano)}
            </span>
          </span>
        </>
      )}
    </Riquadro>
  )
}
