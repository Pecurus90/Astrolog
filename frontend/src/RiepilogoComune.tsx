/**
 * I pezzi comuni al **Riepilogo** di una notte e di un oggetto (tavola v139,
 * `componenti/FinestraRiepilogo.dc.html` e `componenti/Riepilogo.dc.html`): la finestra sopra la
 * pagina, lo scheletro, la riga di testa, la carta dei setup, i numeri. Formattano e basta.
 */
import { type ComponentProps, type MouseEvent, type ReactNode, useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { Link } from "react-router"

import { MENTRE_LEGGE_MS } from "./api/rilettura"

import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { trattieni, useApertura } from "./componenti/Finestra"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { PallinoDelFiltro } from "./componenti/PallinoDelFiltro"
import { Pillola } from "./componenti/Pillola"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { type Formato, Tema, useTema } from "./componenti/Tema"
import { type Chiave, decimali, numero, oreOSenzaDurata, t, maiuscola } from "./i18n"
import type { ICONE } from "./iconeDeiPezzi"
import { type Mediana, type Misure, medianeInTesta } from "./MisureDati"

// A setup that took the night or the object, named as Gear names it, with its frames and parts.
type Setup = components["schemas"]["NightRig"]

// [T] Riepilogo.dc.html:84 the Scheletro gap per format, steps of the sheet
const MISURE = {
  desktop: { gap: "var(--s-5)" },
  telefono: { gap: "var(--s-4)" },
}

// [T] Riepilogo.dc.html:83 loading skeleton of a summary window, the sizes of the real cards
const SCHELETRO: CartaScheletro[] = [
  {
    h: "var(--z-220)",
    pad: "var(--s-6)",
    gap: "var(--s-4)",
    blocchi: [t("state.loading"), { h: "var(--s-8)", w: "60%" }, { flex: "1" }],
  },
  { h: "var(--z-520)", pad: "var(--s-6)", blocchi: [{ h: "100%" }] },
]

/** Where a summary's data stands: still coming, gone, failed, or here. */
export type Stato = "attesa" | "assente" | "errore" | "pronto"

/** Larga sul desktop, pagina intera sul telefono; si chiude con x, Esc o fuori. Senza dati:
 *  scheletro, "non trovato" o errore con Riprova, sotto la x (tavola v139, `stati`). */
export function FinestraRiepilogo({
  aria,
  formato,
  stato,
  assente,
  onRiprova,
  onChiudi,
  children,
}: {
  aria: string
  formato: Formato
  stato: Stato
  assente: { titolo: string; testo: string }
  onRiprova: () => void
  onChiudi: () => void
  children: () => ReactNode
}) {
  const { modo, accento } = useTema()
  const pannello = useApertura(onChiudi)
  const fuori = (e: MouseEvent) => {
    if (e.target === e.currentTarget) onChiudi()
  }
  const corpo =
    stato === "pronto" ? (
      <div className="al-c-riepilogo__centro-1">{children()}</div>
    ) : (
      <>
        <div className="al-c-riepilogo__testa-stato">
          <Croce onChiudi={onChiudi} />
        </div>
        {stato === "attesa" ? (
          <Scheletro
            formato={formato}
            carte={SCHELETRO}
            griglia="minmax(0,1fr)"
            gap={MISURE[formato].gap}
          />
        ) : stato === "assente" ? (
          <Avviso tipo="pagina" formato={formato} segno="?" {...assente} />
        ) : (
          <Avviso
            tipo="pagina"
            formato={formato}
            segno="!"
            titolo={t("state.unreachable")}
            testo={t("window.failed.text")}
            azione={t("action.retry")}
            onAzione={onRiprova}
          />
        )}
      </>
    )
  return (
    <Tema foglio="nuovo">
      <div data-modo={modo} data-accento={accento} data-formato={formato}>
        <div
          className="al-finestra al-finestra--larga al-testo al-testo--testo al-testo--pieno"
          data-an="velo"
          role="dialog"
          aria-modal="true"
          aria-label={aria}
          onClick={fuori}
        >
          <div
            ref={pannello}
            tabIndex={-1}
            onKeyDown={trattieni}
            className="al-pannello al-pannello--sopra al-finestra__pannello al-finestra__pannello--larga"
            data-an="pannello"
          >
            {/* the summary root: the sheet's phone rules hang on its data-formato */}
            <div className="al-c-riepilogo__blocco-1" data-formato={formato}>
              {corpo}
            </div>
          </div>
        </div>
      </div>
    </Tema>
  )
}

/** Le misure dei frame di una notte o di un oggetto, rilette finche' se ne misurano. */
export function useMisure<M extends { pending: number }>(
  chiave: readonly unknown[],
  leggi: () => Promise<M>,
  attiva = true,
) {
  return useQuery({
    queryKey: chiave,
    queryFn: leggi,
    enabled: attiva,
    // re-read while the frames are still being measured
    refetchInterval: (q) => ((q.state.data?.pending ?? 0) > 0 ? MENTRE_LEGGE_MS : false),
  })
}

/** Le misure dei frame nel riepilogo; un errore dice di riprovare. */
export function MisureNelRiepilogo<M>({
  formato,
  misure,
  children,
}: {
  formato: Formato
  misure: { data: M | undefined; isError: boolean; refetch: () => unknown }
  children: (m: M) => ReactNode
}) {
  const m = misure.data
  return (
    <div className="al-c-riepilogo__blocco-4">
      {m !== undefined
        ? children(m)
        : misure.isError && (
            <Avviso
              formato={formato}
              segno="!"
              titolo={t("state.unreachable")}
              azione={t("action.retry")}
              onAzione={() => void misure.refetch()}
            />
          )}
    </div>
  )
}

// round previous/next arrow button of a summary window, disabled without a handler
function Freccia({
  etichetta,
  icona,
  on,
}: {
  etichetta: string
  icona: "sinistra" | "destra"
  on: (() => void) | undefined
}) {
  return (
    <a
      className="al-bottone al-bottone--tenue al-bottone--icona"
      href="#"
      onClick={gesto(on)}
      aria-label={etichetta}
      aria-disabled={on ? undefined : "true"}
    >
      <Icona nome={icona} />
    </a>
  )
}

/** Prima, dopo e chiudi di una finestra di riepilogo; senza prima o dopo la freccia e' spenta. */
export interface Gesti {
  onChiudi: () => void
  onPrima?: (() => void) | undefined
  onDopo?: (() => void) | undefined
}

/** La carta di testa: frecce, siti e x; sopra, titolo e periodo; le schede se ci sono; i numeri. */
export function TestaDelRiepilogo({
  formato,
  gesti,
  siti,
  frecce: [prima, dopo],
  titolo,
  schede,
  numeri,
  misure,
}: {
  formato: Formato
  gesti: Gesti
  siti: string[]
  frecce: [Chiave, Chiave]
  titolo: ComponentProps<typeof TitoloDelRiepilogo>
  schede?: ReactNode
  numeri: Omit<ComponentProps<typeof NumeriInTesta>, "formato" | "kpi">
  misure: Misure | undefined
}) {
  return (
    <Carta
      formato={formato}
      etichetta={t("window.summary")}
      colonne={7}
      ritardo={0}
      gap="var(--s-5)"
    >
      <div className="al-c-riepilogo__riga-1">
        <span className="al-c-riepilogo__riga-3">
          <Freccia etichetta={t(prima)} icona="sinistra" on={gesti.onPrima} />
          <Freccia etichetta={t(dopo)} icona="destra" on={gesti.onDopo} />
        </span>
        <span className="al-c-riepilogo__testa-destra">
          {siti.map((s) => (
            <Pillola key={s} esito="neutra" classe="al-testo--una-riga" titolo={s} testo={s} />
          ))}
          <Croce onChiudi={gesti.onChiudi} />
        </span>
      </div>
      <TitoloDelRiepilogo {...titolo} />
      {schede}
      <NumeriInTesta formato={formato} kpi={medianeInTesta(misure)} {...numeri} />
    </Carta>
  )
}

// close button of a summary window
function Croce({ onChiudi }: { onChiudi: () => void }) {
  return (
    <a
      className="al-bottone al-bottone--tenue al-bottone--icona al-fisso"
      href="#"
      onClick={gesto(onChiudi)}
      aria-label={t("action.close")}
    >
      <Icona nome="croce" />
    </a>
  )
}

// over the title, the big title with its name beside, the period: site cut, time whole (v79)
function TitoloDelRiepilogo({
  sopra,
  titolo,
  nome,
  periodo,
}: {
  sopra: string
  titolo: string
  nome: string
  periodo: string | { sito: string; quando: string }
}) {
  return (
    <div className="al-colonna al-spazio-2">
      <span className="al-testo al-testo--testo al-testo--tenue">{sopra}</span>
      <span className="al-riga al-riga--base al-a-capo al-spazio-4">
        <b className="al-testo al-testo--numero-enorme al-testo--forte">{titolo}</b>
        {nome && <span className="al-testo al-testo--grande al-testo--tenue">{nome}</span>}
      </span>
      {typeof periodo === "string" ? (
        periodo && <span className="al-testo al-testo--testo">{periodo}</span>
      ) : (
        <span
          className="al-testo al-testo--testo al-c-riepilogo__periodo"
          title={`${periodo.sito}${periodo.quando}`}
        >
          <span className="al-c-riepilogo__periodo-s al-puntini">{periodo.sito}</span>
          <span className="al-fisso">{periodo.quando}</span>
        </span>
      )}
    </div>
  )
}

// The kind of a setup's extra piece: reducer, wheel, spacer, mount, focuser, guide, software.
type Parte = Setup["parts"][number]["kind"]
// L'ordine e l'icona degli strumenti come la tavola (`dati.js`, la lista dei setup); i filtri stanno nella testa.
const PEZZI: { kind: Parte; nome: Chiave; icona: keyof typeof ICONE }[] = [
  { kind: "reducer", nome: "kind.reducer", icona: "riduttore" },
  { kind: "filter_wheel", nome: "kind.filter_wheel", icona: "ruota" },
  { kind: "spacer", nome: "kind.spacer", icona: "campo" },
  { kind: "mount", nome: "kind.mount", icona: "montatura" },
  { kind: "focuser", nome: "kind.focuser", icona: "focheggiatore" },
  { kind: "guide_scope", nome: "kind.guide_scope", icona: "guida" },
  { kind: "guide_camera", nome: "kind.guide_camera", icona: "guida" },
  { kind: "oag", nome: "kind.oag", icona: "guida" },
  { kind: "software", nome: "gear.slot.software", icona: "programma" },
]
// Chiusa, la carta mostra solo questi (tavola v56.5, `CORTE`).
const CORTE = new Set<string>(["ottica", "camera", "mount", "campo"])

// One row of the setup card: key for the folded view, label, value, piece icon.
interface RigaSetup {
  k: string
  l: string
  v: string
  icona: keyof typeof ICONE
}

// a setup's rows in train order: optics, parts, camera, then field of view and scale
function righe(s: Setup): RigaSetup[] {
  const r: RigaSetup[] = []
  if (s.optics)
    r.push({
      k: "ottica",
      l: t("kind.optics"),
      v: s.focal_mm
        ? t("window.rig.optics.focal", { ottica: s.optics, mm: numero(s.focal_mm) })
        : s.optics,
      icona: "ottica",
    })
  // the key is the kind, not the icon: a spacer borrows the field's icon, not its place
  for (const p of PEZZI.slice(0, 3))
    for (const x of s.parts.filter((q) => q.kind === p.kind))
      r.push({ k: p.kind, l: t(p.nome), v: x.name, icona: p.icona })
  if (s.camera) r.push({ k: "camera", l: t("kind.camera"), v: s.camera, icona: "camera" })
  for (const p of PEZZI.slice(3))
    for (const x of s.parts.filter((q) => q.kind === p.kind))
      r.push({ k: p.kind, l: t(p.nome), v: x.name, icona: p.icona })
  if (s.width_deg != null && s.height_deg != null && s.scale_arcsec_px != null) {
    r.push({
      k: "campo",
      l: t("gear.field.word"),
      v: t("window.rig.field.value", {
        w: decimali(s.width_deg, 1),
        h: decimali(s.height_deg, 1),
        s: decimali(s.scale_arcsec_px, 2),
      }),
      icona: "campo",
    })
  }
  return r
}

// Spelled out up to nine, like the board's "Due setup".
const SETUP_IN_LETTERE: Chiave[] = [
  "ui.word.rig",
  "window.rigs.two",
  "window.rigs.three",
  "window.rigs.four",
  "window.rigs.five",
  "window.rigs.six",
  "window.rigs.seven",
  "window.rigs.eight",
  "window.rigs.nine",
]

/** `piede`: una riga in fondo a ogni setup, solo dove la finestra la vuole (l'oggetto aperto
 *  dall'Archivio, v83). */
export function Setups<S extends Setup>({
  setups,
  formato,
  piede,
}: {
  setups: S[]
  formato: Formato
  piede?: ((s: S) => ReactNode) | undefined
}) {
  const [aperti, setAperti] = useState<Record<number, boolean>>({})
  // none known: the card stays and says so (tavola v139 always has it)
  const lettere = setups.length ? SETUP_IN_LETTERE[setups.length - 1] : "window.rig.unknown"
  const titolo = lettere ? t(lettere) : t("window.rigs", { n: setups.length })
  return (
    <Carta formato={formato} etichetta={t("ui.word.rig")} colonne={5} ritardo={30} gap="var(--s-4)">
      <span className="al-riga al-riga--base al-tra al-spazio-4">
        <span className="al-testo al-testo--titolo al-testo--forte">{titolo}</span>
        <Link
          className="al-bottone al-bottone--tenue al-bottone--icona al-a-destra"
          to="/attrezzatura"
          aria-label={t("window.rig.gear")}
          title={t("nav.gear")}
        >
          {"↗" /* glifo-ok: freccia della tavola */}
        </Link>
      </span>
      {setups.map((s) => (
        <UnSetup
          key={s.id}
          setup={s}
          aperto={!!aperti[s.id]}
          onApri={() => setAperti({ ...aperti, [s.id]: !aperti[s.id] })}
          piede={piede?.(s)}
        />
      ))}
    </Carta>
  )
}

// one setup's tile: name and use, its pieces (four while folded), the toggle, the foot
function UnSetup({
  setup,
  aperto,
  onApri,
  piede,
}: {
  setup: Setup
  aperto: boolean
  onApri: () => void
  piede: ReactNode
}) {
  const tutte = righe(setup)
  const viste = aperto ? tutte : tutte.filter((x) => CORTE.has(x.k))
  const ore = oreOSenzaDurata(setup.integration_s, setup.untimed)
  return (
    <div className="al-tessera al-tessera--fissa">
      <span className="al-comune__colonna-15">
        <b className="al-testo al-testo--medio al-testo--forte">{setup.title}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("unit.timed", { frame: t("unit.frames", { n: numero(setup.frames) }), ore })}
        </span>
      </span>
      {viste.map((x) => (
        <span key={`${x.k}:${x.v}`} className="al-riga al-riga--in-alto al-spazio-3 al-riducibile">
          <span aria-hidden="true" className="al-segno al-segno--neutra">
            <Icona nome={x.icona} />
          </span>
          <span className="al-c-riepilogo__strum-testo">
            <span className="al-testo al-testo--tenue">{x.l}</span>
            <span>{x.v}</span>
          </span>
        </span>
      ))}
      {tutte.length > viste.length || aperto ? (
        <a
          className="al-bottone al-bottone--testo al-bottone--a-filo al-c-riepilogo__strumenti"
          href="#"
          onClick={gesto(onApri)}
          aria-expanded={aperto ? "true" : "false"}
        >
          {t(aperto ? "window.rig.fewer" : "window.rig.all")}{" "}
          <span aria-hidden="true">{aperto ? "▴" : "▾" /* glifo-ok: frecce della tavola */}</span>
        </a>
      ) : null}
      {piede}
    </div>
  )
}

// why a head median is missing, under its name
function PercheManca({ perche }: { perche: string | undefined }) {
  return perche ? <span className="al-testo al-testo--nota al-testo--tenue">{perche}</span> : null
}

// head numbers: hours or frames, medians, the night sky if any, filters; grid on the phone
function NumeriInTesta({
  formato,
  grande,
  sotto,
  conOre,
  kpi,
  esito,
  filtri,
}: {
  formato: Formato
  grande: string
  sotto: string
  conOre: boolean
  kpi: Mediana[]
  esito?: ReactNode
  filtri: ReactNode
}) {
  if (formato === "telefono")
    return (
      <div className="al-colonna al-spazio-4">
        <div className="al-c-riepilogo__griglia-1">
          <span className="al-colonna al-spazio-1 al-riducibile">
            <span className="al-testo al-testo--titolo-grande al-testo--di-fila">{grande}</span>
            <span className="al-comune__blocco-3 al-testo al-testo--nota al-testo--tenue">
              {sotto}
            </span>
          </span>
          {kpi.map((k) => (
            <span key={k.l} className="al-c-riepilogo__colonna-5">
              <span className="al-testo al-testo--titolo-grande al-testo--di-fila">{k.v}</span>
              <span className="al-comune__blocco-3 al-testo al-testo--nota al-testo--tenue">
                {k.l}
              </span>
              <PercheManca perche={k.perche} />
            </span>
          ))}
        </div>
        <div className="al-riga al-a-capo al-spazio-2">
          {esito && (
            <span className="al-testo al-testo--nota al-testo--tenue">{t("ui.word.sky")}</span>
          )}
          {esito}
          {filtri}
        </div>
      </div>
    )
  return (
    <div className="al-riga al-riga--in-basso al-a-capo al-spazio-5">
      <span className="al-testo al-testo--numero-enorme">{grande}</span>
      <span className="al-comune__colonna-15">
        <span className="al-testo al-testo--medio">
          {conOre ? maiuscola(t("ui.word.integration")) : ""}
        </span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{sotto}</span>
      </span>
      {kpi.map((k) => (
        <span key={k.l} className="al-colonna al-spazio-1">
          <span className="al-testo al-testo--titolo al-testo--leggero al-testo--compatto al-testo--di-fila">
            {k.v}
          </span>
          <span className="al-testo al-testo--nota al-testo--tenue">{k.l}</span>
          <PercheManca perche={k.perche} />
        </span>
      ))}
      {esito && (
        <span className="al-c-riepilogo__colonna-8">
          {esito}
          <span className="al-testo al-testo--nota al-testo--tenue">{t("window.sky")}</span>
        </span>
      )}
      <span className="al-c-riepilogo__riga-9">{filtri}</span>
    </div>
  )
}

/** What the catalog says of an object: the night's or its own window's, as the API sends them. */
export type Fatti =
  components["schemas"]["NightObjectFacts"] | components["schemas"]["ObjectWindowFacts"]

/** Il catalogo sa dire qualcosa dell'oggetto: per la notte e per l'oggetto, una regola. */
export function inCatalogo(f: Fatti): boolean {
  return f.type_code !== null || f.constellation !== null || f.distance !== null
}

/** I filtri della testa, una pillola ciascuno: pallino del colore, nome, frame. */
export function FiltriInTesta({ filtri }: { filtri: components["schemas"]["FilterUsed"][] }) {
  return filtri.map((f) => {
    return (
      <Pillola key={f.name} esito="neutra">
        <span className="al-legenda__voce al-testo--piccolo">
          <PallinoDelFiltro passband={f.passband} />
          <b className="al-testo--forte">{f.name}</b>
          <span className="al-testo--tenue">{numero(f.frames)}</span>
        </span>
      </Pillola>
    )
  })
}
