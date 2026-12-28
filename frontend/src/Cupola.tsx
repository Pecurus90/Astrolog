import {
  type CSSProperties,
  memo,
  type ReactNode,
  type RefObject,
  useEffect,
  useRef,
  useState,
} from "react"

import type { CartaDelCielo, Vista } from "./api/cupola"
import { Luna } from "./componenti/Luna"
import { costellazione } from "./costellazioni"
import { caloreCss } from "./cupola/calore"
import { creaMotore, type Motore, type Stato } from "./cupola/motore"
import type { Segno, TrattoDelPercorso } from "./cupola/segni"
import type { Inquadrato } from "./cupola/vista"
import { type Chiave, numero, oreOSenzaDurata, t } from "./i18n"

/** The Moon's phase tonight, as the backend says it. */
export type FaseLunare = { pct: number; lato: "destra" | "sinistra" } | null

// [T] cupola.js: the planets' colours in the sheet, by the backend's key
const TINTE: Record<string, string> = {
  mercury: "mercurio",
  venus: "venere",
  mars: "marte",
  jupiter: "giove",
  saturn: "saturno",
  uranus: "urano",
  neptune: "nettuno",
}

// a colour of the sheet, by its token
const tinta = (token: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(token).trim() || "#ffffff"

/**
 * **The dome** (carta.md, "La cupola"): the canvas three.js draws on and the names over it. What it
 * shows is the page's; where one looks from is its own, until the page asks a view or a flight.
 */
export function Cupola({
  carta,
  viaLattea,
  stato,
  vista,
  sposta,
  sito,
  luna,
  motore,
  onVista,
  onCielo,
  onScelto,
}: {
  carta: CartaDelCielo
  /** The Milky Way's picture; null: not here yet. */
  viaLattea: string | null
  stato: Stato
  vista: Vista
  /** px the drawing leaves to the list, half on each side. */
  sposta: number
  /** The home site's name, under the eye. */
  sito: string
  luna: FaseLunare
  /** Where the page finds the engine, to fly and to zoom. */
  motore: RefObject<Motore | null>
  onVista: (v: Vista) => void
  onCielo: (c: Inquadrato) => void
  onScelto: (key: string | null) => void
}) {
  const tela = useRef<HTMLCanvasElement>(null)
  const [segni, setSegni] = useState<readonly Segno[]>([])
  const [spento, setSpento] = useState(false)
  const scelto = stato.scelto
  // the engine is made once: it asks the page through these, always the last ones
  const pagina = useRef({ onVista, onCielo, onScelto })
  pagina.current = { onVista, onCielo, onScelto }

  useEffect(() => {
    const qui = tela.current
    if (!qui) return undefined
    let m: Motore
    try {
      m = creaMotore({
        tela: qui,
        carta,
        vista,
        tinta,
        onSegni: setSegni,
        onVista: (v) => pagina.current.onVista(v),
        onCielo: (c) => pagina.current.onCielo(c),
        onScelto: (k) => pagina.current.onScelto(k),
      })
    } catch {
      setSpento(true)
      return undefined
    }
    motore.current = m
    return () => {
      motore.current = null
      m.distruggi()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- one engine per sky: the view walks
  }, [carta])

  useEffect(() => {
    const dove = tela.current?.parentElement
    if (!dove) return undefined
    const misura = () => {
      const { clientWidth: largo, clientHeight: alto } = dove
      if (largo > 0 && alto > 0) motore.current?.misura({ largo, alto, sposta })
    }
    const o = new ResizeObserver(misura)
    o.observe(dove)
    misura()
    return () => o.disconnect()
  }, [motore, sposta, carta])

  useEffect(() => motore.current?.dai(stato), [motore, stato, carta])
  useEffect(() => motore.current?.vista(vista), [motore, vista])
  useEffect(() => {
    if (viaLattea) motore.current?.viaLattea(viaLattea)
  }, [motore, viaLattea, carta])
  useEffect(() => {
    if (scelto) motore.current?.volta(scelto.ra, scelto.dec)
    // eslint-disable-next-line react-hooks/exhaustive-deps -- another object, not another instant
  }, [motore, scelto?.key, carta])

  if (spento)
    return (
      <div className="al-plan__strato-2">
        <span role="status" className="al-testo al-testo--testo al-testo--su-cielo-tenue">
          {t("planner.dome.noWebgl")}
        </span>
      </div>
    )
  return (
    <div className="al-plan__strato-1 al-cupola">
      <canvas ref={tela} className="al-cupola__tela" data-presa="libera" />
      <div className="al-cupola__etichette">
        {segni.map((s) => (
          <Etichetta key={s.chiave} s={s} sito={sito} luna={luna} onScelto={onScelto} />
        ))}
      </div>
    </div>
  )
}

// One mark at its place; the ones that choose an object are for the mouse, the list for the keys.
function Etichetta({
  s,
  sito,
  luna,
  onScelto,
}: {
  s: Segno
  /** The home site's name, under the eye. */
  sito: string
  luna: FaseLunare
  onScelto: (key: string) => void
}) {
  const { scegli } = s
  return (
    <div
      className="al-cupola__etichetta"
      data-clic={scegli ? "si" : "no"}
      data-tipo={s.tipo}
      style={
        {
          "--etichetta-x": `${s.x}px`,
          "--etichetta-y": `${s.y}px`,
          "--etichetta-opacita": s.opacita,
          "--etichetta-z": SOPRA[s.tipo] ?? 1,
        } as CSSProperties
      }
      onClick={scegli ? () => onScelto(scegli) : undefined}
    >
      {(DISEGNI[s.tipo] as (s: Segno, a: Attorno) => ReactNode)(s, { sito, luna })}
    </div>
  )
}

// [T] cupola.js `eti`: which mark stays over which
const SOPRA: Partial<Record<Segno["tipo"], number>> = {
  percorso: 0,
  cardinale: 2,
  puntino: 3,
  corpo: 3,
  numero: 4,
  anello: 4,
  ore: 4,
  scelto: 5,
}

// each name's look
const NOMI = {
  oggetto: "al-cupola__oggetto",
  stella: "al-cupola__stella",
  ora: "al-cupola__ora",
  minima: "al-cupola__minima",
} as const

/** What stands around a mark: the site's name, the Moon's phase. */
type Attorno = { sito: string; luna: FaseLunare }
// one way to draw for each kind of mark
type Disegni = {
  [K in Segno["tipo"]]: (s: Extract<Segno, { tipo: K }>, a: Attorno) => ReactNode
}

/** How each kind of mark is drawn, or said. */
const DISEGNI: Disegni = {
  scelto: (s) => (
    <div className="al-cupola__mirino" style={{ "--mirino-r": `${s.raggio}px` } as CSSProperties}>
      {["su", "giu", "sinistra", "destra"].map((lato) => (
        <i key={lato} className="al-cupola__tacca" data-lato={lato} />
      ))}
    </div>
  ),
  percorso: (s) => <Percorso s={s} />,
  numero: (s) => (
    <span className="al-cupola__segno" data-segno="numero">
      <b className="al-cupola__numero">{numero(s.numero)}</b>
      {s.sigla && <span className="al-cupola__sigla">{s.sigla}</span>}
    </span>
  ),
  puntino: () => <i className="al-cupola__puntino" />,
  anello: (s) => (
    <span
      className="al-cupola__anello"
      style={
        {
          "--anello-d": `${s.misura}px`,
          "--anello-colore": tintaDelleOre(s.quota),
        } as CSSProperties
      }
    />
  ),
  ore: (s) => (
    <span className="al-cupola__ore" style={{ "--anello-d": `${s.misura}px` } as CSSProperties}>
      {`${s.riga.label} `}
      <span
        className="al-cupola__ore-valore"
        style={{ "--anello-colore": tintaDelleOre(s.quota) } as CSSProperties}
      >
        {oreOSenzaDurata(s.riga.integration_s, s.riga.untimed)}
      </span>
    </span>
  ),
  corpo: (s, { luna }) => <Corpo corpo={s.corpo} luna={luna} />,
  cardinale: (s) => (
    <span className="al-cupola__cardinale" data-grande={s.grande ? "si" : "no"}>
      {t(`unit.dir.${s.verso}`)}
    </span>
  ),
  qui: (_, { sito }) => (
    <span className="al-cupola__tu">
      <i className="al-cupola__tu-punto" />
      <span className="al-cupola__tu-nome">{sito.toUpperCase()}</span>
    </span>
  ),
  costellazione: (s) => <span className="al-cupola__costellazione">{costellazione(s.sigla)}</span>,
  eclittica: () => (
    <span className="al-cupola__eclittica">{t("planner.dome.show.ecliptic").toUpperCase()}</span>
  ),
  nome: (s) => <span className={`${NOMI[s.di]}`}>{s.testo}</span>,
}

// [T] cupola.js: a ring never as dark as the bottom of the scale
const tintaDelleOre = (quota: number) => caloreCss(0.35 + 0.65 * quota)

// the Moon with its phase, the Sun, a planet with its colour
function Corpo({ corpo, luna }: { corpo: string; luna: FaseLunare }) {
  if (corpo === "moon")
    return (
      <span className="al-cupola__segno" data-segno="luna">
        {luna && <Luna percento={luna.pct} lato={luna.lato} misura={22} />}
        <span className="al-cupola__corpo-nome">
          {luna ? t("planner.dome.lit", { pct: numero(luna.pct) }) : t("ui.word.moon")}
        </span>
      </span>
    )
  if (corpo === "sun")
    return (
      <span className="al-cupola__segno" data-segno="sole">
        <i className="al-cupola__sole" />
        <span className="al-cupola__corpo-nome">{t("ui.word.sun")}</span>
      </span>
    )
  return (
    <span className="al-cupola__segno" data-segno="pianeta">
      <i
        className="al-cupola__pianeta"
        style={{ "--pianeta-colore": `var(--corpo-${TINTE[corpo] ?? corpo})` } as CSSProperties}
      />
      <span className="al-cupola__pianeta-nome">{t(`research.planet.${corpo}` as Chiave)}</span>
    </span>
  )
}

// the free stretch is drawn last, over the others
const TRATTI: readonly TrattoDelPercorso[] = ["davanti", "coperto", "libero"]

/** The night's path of the object chosen: whole in free sky, dashed behind the site's edges. */
const Percorso = memo(function Percorso({ s }: { s: Extract<Segno, { tipo: "percorso" }> }) {
  return (
    <svg width={s.largo} height={s.alto} className="al-cupola__disegno" aria-hidden="true">
      {TRATTI.map((q) => (
        <path key={q} d={s.tratti[q]} className="al-cupola__percorso" data-tratto={q} />
      ))}
      {s.ore.map((o) => (
        <circle key={`${o.x} ${o.y}`} cx={o.x} cy={o.y} r={3} className="al-cupola__tacca-ora" />
      ))}
    </svg>
  )
})
