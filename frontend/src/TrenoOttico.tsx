import { type CSSProperties, useState } from "react"

import { useLarghezza } from "./colonna"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import type {
  GearList as Pagina,
  InstrumentOnPage as Strumento,
  RigOnPage as Setup,
} from "./api/tipi"
import {
  disegnoDelTreno,
  type Etichetta,
  type Pezzo,
  type Ruolo,
  type Treno,
} from "./disegnoDelTreno"
import { t } from "./i18n"

// SVG vector effect keeping strokes the same width at any drawing scale
const VE = "non-scaling-stroke"

/** Gli strumenti che i conti leggono (`pieces`), con le voci della scheda che il disegno usa.
 *  Senza ottica non c'e' treno (tavola `trenoDi`, 333). */
export function trenoDelSetup(pagina: Pagina, setup: Setup): Treno | null {
  const p = setup.pieces
  if (!p) return null
  const di = (id: number | null, ruolo?: Ruolo): Pezzo | undefined => {
    const s = pagina.instruments.find((x: Strumento) => x.id === id)
    if (!s) return undefined
    return {
      id: s.id,
      nome: s.name,
      ruolo: ruolo ?? (s.kind as Ruolo),
      schema: s.optical_design,
      apertura: s.aperture_mm,
      focale: s.focal_mm,
      spessore: s.thickness_mm,
      posizioni: s.slots,
      aColori: s.camera_type === "color",
    }
  }
  const ott = di(p.optics, "optics")
  if (!ott) return null
  const guida = di(p.guide)
  return {
    ott,
    foc: di(p.focuser, "focuser"),
    rid: di(p.reducer, "reducer"),
    oag: guida?.ruolo === "oag" ? guida : undefined,
    gs: guida?.ruolo === "guide_scope" ? guida : undefined,
    dist: p.spacers.map((id) => di(id, "spacer")).filter((x): x is Pezzo => x !== undefined),
    ruota: di(p.wheel, "filter_wheel"),
    cam: di(p.camera, "camera"),
    camG: di(p.guide_camera, "guide_camera"),
  }
}

/**
 * Il **treno ottico** del setup (tavola v139, 63-66 e `treno` 440): l'esploso a linee, le pillole
 * coi nomi sopra e sotto legate allo strumento da un filo; strumento e pillola si accendono insieme
 * e il tocco apre lo strumento fra i componenti. Sul telefono, o quando i nomi di una riga non
 * entrano, le pillole portano il numero e sotto c'e' la legenda.
 */
export function TrenoOttico({
  treno,
  nome,
  formato,
  onVai,
}: {
  treno: Treno
  nome: string
  formato: Formato
  onVai: (pezzo: number) => void
}) {
  const telefono = formato === "telefono"
  const [acceso, setAcceso] = useState<number | null>(null)
  // the labels are pushed apart in real pixels
  const [larga, misura] = useLarghezza(4)
  const d = disegnoDelTreno(treno, larga || undefined, telefono)
  const v = d.vista
  const tipo = (p: Pezzo) => t(`kind.${p.ruolo}`)
  const luce = (id: number) => ({
    onMouseEnter: () => setAcceso(id),
    onMouseLeave: () => setAcceso(null),
    onFocus: () => setAcceso(id),
    onBlur: () => setAcceso(null),
  })
  const spento = (id: number) => acceso !== null && acceso !== id
  const pillola = (l: Etichetta, su: boolean) => (
    <a
      key={`l${l.pezzo.id}`}
      href="#"
      onClick={gesto(() => onVai(l.pezzo.id))}
      {...luce(l.pezzo.id)}
      aria-label={t("gear.train.open", { tipo: tipo(l.pezzo), nome: l.pezzo.nome })}
      // [T] Attrezzatura.dc.html `treno` NOME (540): the name pill above or below the drawing
      className={
        su
          ? "al-treno__nome al-peso-600 al-angolo-pillola al-treno__nome--su"
          : "al-treno__nome al-peso-600 al-angolo-pillola al-treno__nome--giu"
      }
      data-acceso={String(acceso === l.pezzo.id)}
      data-numero={String(d.coiNumeri)}
      style={{ "--treno-x": `${((l.x - v.x) / v.w) * 100}%` } as CSSProperties}
    >
      {d.coiNumeri ? String(l.numero) : l.pezzo.nome}
    </a>
  )
  const riga = (arr: Etichetta[], su: boolean) => (
    <div className="al-treno__nomi">{arr.map((l) => pillola(l, su))}</div>
  )
  return (
    <section className="al-attr__colonna-10 al-fondo--carta al-angolo-5" aria-labelledby="dt-treno">
      <div className="al-comune__riga-61">
        <h3 className="al-testo al-testo--grande al-testo--forte" id="dt-treno">
          {t("gear.train")}
        </h3>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{t("gear.train.note")}</span>
      </div>
      <div className="al-riducibile al-interno al-attr__treno">
        <div
          ref={misura}
          className="al-treno__riquadro"
          style={{ "--treno-larghezza": `${d.larghezzaMassima}px` } as CSSProperties}
        >
          {riga(d.su, true)}
          <svg
            viewBox={`${v.x} ${v.y} ${v.w} ${v.h}`}
            width="100%"
            role="group"
            aria-label={t("gear.train.label", { nome })}
            className="al-treno__disegno"
          >
            <path
              d={d.asse}
              className="al-treno__asse al-riempi--nessuno al-tratto--tenue"
              strokeOpacity={0.6}
              strokeDasharray="10 4 2 4"
              vectorEffect={VE}
            />
            {[...d.su, ...d.giu].map((l) => {
              const on = acceso === l.pezzo.id
              return (
                <g
                  key={`f${l.pezzo.id}`}
                  className="al-treno__filo"
                  data-stato={on ? "acceso" : ""}
                  strokeOpacity={spento(l.pezzo.id) ? 0.3 : 0.8}
                >
                  <path d={l.filo} fill="none" vectorEffect={VE} strokeWidth={on ? 1.6 : 1} />
                  <path
                    d={`M${l.punto[0] - 3} ${l.punto[1]}a3 3 0 1 0 6 0a3 3 0 1 0 -6 0`}
                    fill="currentcolor"
                    stroke="none"
                  />
                </g>
              )
            })}
            {d.gruppi.map((g) => {
              const id = g.pezzo.id
              const on = acceso === id
              return (
                <g
                  key={`g${id}`}
                  role="button"
                  tabIndex={0}
                  aria-label={t("gear.train.piece", { tipo: tipo(g.pezzo), nome: g.pezzo.nome })}
                  onClick={() => onVai(id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault()
                      onVai(id)
                    }
                  }}
                  {...luce(id)}
                  className="al-treno__pezzo al-dissolvenza"
                  data-stato={on ? "acceso" : ""}
                  strokeWidth={on ? 2 : 1.1}
                  opacity={spento(id) ? 0.3 : 1}
                >
                  {g.tratti.map((x, k) => (
                    <path
                      key={k}
                      d={x.d}
                      strokeOpacity={x.opacita}
                      vectorEffect={VE}
                      strokeLinejoin="round"
                      strokeLinecap="round"
                      pathLength={1}
                      className="al-treno__tratto"
                      data-stato={x.pieno ? "pieno" : ""}
                    />
                  ))}
                </g>
              )
            })}
          </svg>
          {riga(d.giu, false)}
        </div>
        {d.coiNumeri && (
          <ul
            aria-label={t("gear.train.pieces")}
            className={telefono ? "al-treno__legenda al-treno__legenda--due" : "al-treno__legenda"}
          >
            {d.legenda.map((l) => (
              <li key={l.pezzo.id} className="al-treno__voce">
                <a
                  href="#"
                  onClick={gesto(() => onVai(l.pezzo.id))}
                  className="al-treno__voce-tasto al-angolo-4"
                  data-acceso={String(acceso === l.pezzo.id)}
                >
                  <span className="al-treno__numero al-peso-700 al-tondo">{String(l.numero)}</span>
                  <span className="al-testo--una-riga">{l.pezzo.nome}</span>
                </a>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
