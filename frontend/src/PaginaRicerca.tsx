import { type ReactNode, useEffect } from "react"
import { useSearchParams } from "react-router"

import { codiceDelRifiuto, notteSuperata } from "./api/pianoDellaNotte"
import { type PianoRicerca, type QualeRicerca, useAzioneRicerca, useRicerca } from "./api/ricerca"
import { useSiti } from "./api/siti"
import { ComingSoon } from "./ComingSoon"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { Pagina as Cornice } from "./componenti/Pagina"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { type Chiave, t } from "./i18n"
import {
  AltroPiano,
  PianoNonLetto,
  SCHELETRO_DEL_PIANO,
  SitoDellaNotte,
  StrisciaDelleNotti,
} from "./PianoDellaNotteTesta"
import { type Famiglia, famiglieDette, TUTTE } from "./RicercaDati"
import { MancanoInMoto, MancaUnElenco } from "./RicercaMancanze"
import { RicercaInvii } from "./RicercaInvii"
import { RicercaMisure } from "./RicercaMisure"
import { RicercaNotte, RicercaPerNina } from "./RicercaNotte"
import { RicercaOggetti } from "./RicercaOggetti"
import { RicercaPanoramica } from "./RicercaPanoramica"
import { useVaiAllaScheda } from "./RicercaRegistro"
import { RicercaStatistiche } from "./RicercaStatistiche"
import { RicercaProposte } from "./RicercaProposte"

/**
 * The **Ricerca** section (board `Ricerca` of 24/12, contract `ricerca.md`), a tab per fact:
 * Panoramica (`?scheda=panoramica`), Oggetti (`?scheda=oggetti`), Misure (`?scheda=misure`), Invii (`?scheda=invii`), and Stanotte, a setup's night of eclipsing binaries, exoplanets, pulsating variables, AAVSO campaigns, supernovae, NEOs and
 * comets, and its plan.
 *
 * - **Station, setup, night and kinds live in the address** (`?sito=&setup=&notte=&tipi=`): the
 *   section's one filter, that the other tabs will keep.
 * - **Out until their step**: the phone (48).
 */
export function PaginaRicerca() {
  return useFormato() === "telefono" ? <ComingSoon pagina="nav.research" /> : <RicercaDesktop />
}

// The page's desktop frame.
function RicercaDesktop() {
  return (
    <Cornice formato="desktop">
      <Tema foglio="nuovo">
        <div className="al-colonna al-spazio-5">
          <Schede />
        </div>
      </Tema>
    </Cornice>
  )
}

// The tabs of the register, by their name in the address; without one it is Stanotte.
const DEL_REGISTRO: Record<string, { l: Chiave; contenuto: ReactNode }> = {
  panoramica: { l: "research.tab.overview", contenuto: <RicercaPanoramica /> },
  oggetti: { l: "research.tab.objects", contenuto: <RicercaOggetti /> },
  misure: { l: "research.tab.measures", contenuto: <RicercaMisure /> },
  invii: { l: "research.tab.sent", contenuto: <RicercaInvii /> },
  statistiche: { l: "research.tab.stats", contenuto: <RicercaStatistiche /> },
}

// The tabs of the section, the open one in the address; the section's filters go along.
function Schede() {
  const [indirizzo] = useSearchParams()
  const scheda = indirizzo.get("scheda") ?? ""
  const vai = useVaiAllaScheda()
  const aperta = DEL_REGISTRO[scheda]
  const voci = Object.entries(DEL_REGISTRO).map(([k, { l }]) => ({
    l: t(l),
    sel: k === scheda,
    on: vai(k),
  }))
  return (
    <>
      <PillolaScelta
        forma="linguette"
        classe="al-plan--inizio"
        etichetta={t("nav.research")}
        opzioni={[
          ...voci.slice(0, 1),
          { l: t("research.tab.tonight"), sel: !aperta, on: vai(null) },
          ...voci.slice(1),
        ]}
      />
      {aperta ? aperta.contenuto : <Stanotte />}
    </>
  )
}

// The night of the address: station, setup and night, null where the address says nothing; a
// null change takes that part out of it.
function useFiltro(): [QualeRicerca, (cambio: Record<string, string | null>) => void, Famiglia[]] {
  const [indirizzo, cambia] = useSearchParams()
  const q = {
    setup_id: Number(indirizzo.get("setup")) || null,
    site_id: Number(indirizzo.get("sito")) || null,
    night_id: indirizzo.get("notte"),
  }
  const scegli = (cambio: Record<string, string | null>) =>
    cambia(
      (p) => {
        for (const [k, v] of Object.entries(cambio)) {
          if (v === null) p.delete(k)
          else p.set(k, v)
        }
        return p
      },
      { replace: true },
    )
  return [q, scegli, famiglieDette(indirizzo.get("tipi"))]
}

// The part of the address that no longer holds: a night gone by, a site deleted; null: none.
function parteSuperata(codice: string | null): "notte" | "sito" | null {
  if (notteSuperata(codice)) return "notte"
  return codice === "site_not_found" ? "sito" : null
}

// The night opened, with its states: no site, no setup, no list, no filter.
function Stanotte() {
  const [q, scegli, famiglie] = useFiltro()
  const ricerca = useRicerca(q)
  const azione = useAzioneRicerca(q)
  const codice = codiceDelRifiuto(ricerca.error)
  const superato = parteSuperata(codice)
  useEffect(() => {
    if (superato) scegli({ [superato]: null })
  }, [superato, scegli])
  if (ricerca.isPending || superato)
    return <Scheletro carte={SCHELETRO_DEL_PIANO} testo={t("plan.loading")} />
  if (!ricerca.data || codice === "no_active_site")
    return <PianoNonLetto codice={codice} riprova={() => void ricerca.refetch()} />
  const p = ricerca.data
  const setup = p.setups.find((s) => s.setup_id === p.setup_id)?.name ?? ""
  const cambia = (cambio: Record<string, string>) => {
    azione.reset()
    scegli(cambio)
  }
  return (
    <>
      <Filtro piano={p} scegli={cambia} />
      <Carta formato="desktop" padding="s-6 s-7" gap="s-4" etichetta={t("plan.night.label")}>
        <StrisciaDelleNotti piano={p} scegli={(notte) => cambia({ notte })} />
        <div className="al-riga al-a-capo al-tra al-spazio-4">
          <b className="al-testo al-testo--medio al-testo--forte">{setup}</b>
          <SitoDellaNotte piano={p} />
        </div>
        <AltroPiano piano={p} verso="deepsky" />
        <DaConfermareNellaRuota piano={p} />
      </Carta>
      {cosaManca(p) ?? (
        <div className="al-piano__griglia-2">
          <RicercaProposte
            key={`${p.setup_id}.${p.site_id}.${p.night}`}
            piano={p}
            q={q}
            fai={(d) => azione.mutate(d)}
            famiglie={famiglie}
            scegli={(f) =>
              scegli({ tipi: f.length === TUTTE.length ? null : f.join(",") || "nessuno" })
            }
          />
          <div className="al-colonna al-spazio-5 al-riducibile">
            <RicercaNotte
              piano={p}
              fai={(d) => azione.mutate(d)}
              occupato={azione.isPending}
              setup={setup}
              famiglie={famiglie}
              rifiuto={codiceDelRifiuto(azione.error)}
            />
            <RicercaPerNina piano={p} />
          </div>
        </div>
      )}
    </>
  )
}

// What stops the night before any star is looked at, in place of the plan; null: nothing.
function cosaManca(p: PianoRicerca) {
  if (p.setup_id === null)
    return (
      <Vuoto
        titolo={t("settings.night.empty")}
        testo={t("settings.night.empty.why")}
        azione={t("research.gear")}
        a="/attrezzatura"
      />
    )
  // one family short leaves the other its plan, and says so among the proposals
  const { gap, transit_gap, visit_gap, campaign_gap, supernova_gap, moving_gap } = p
  if (!gap || !transit_gap || !visit_gap || !campaign_gap || !supernova_gap || !moving_gap)
    return null
  return (
    <>
      <Carta formato="desktop" etichetta={t("research.kind.binaries")}>
        <MancaUnElenco elenco="binaries" gap={gap} />
      </Carta>
      <Carta formato="desktop" etichetta={t("research.kind.planets")}>
        <MancaUnElenco elenco="exoplanets" gap={transit_gap} />
      </Carta>
      <Carta formato="desktop" etichetta={t("research.kind.variables")}>
        <MancaUnElenco elenco="variables" gap={visit_gap} />
      </Carta>
      <Carta formato="desktop" etichetta={t("research.kind.campaigns")}>
        <MancaUnElenco elenco="campaigns" gap={campaign_gap} />
      </Carta>
      <Carta formato="desktop" etichetta={t("research.kind.supernovae")}>
        <MancaUnElenco elenco="supernovae" gap={supernova_gap} />
      </Carta>
      <Carta formato="desktop" etichetta={t("research.kind.moving")}>
        <MancanoInMoto gap={moving_gap} sito={p.site_id} />
      </Carta>
    </>
  )
}

// A card with what is missing and the way to it.
function Vuoto(props: { titolo: string; testo: string; azione: string; a: string }) {
  return (
    <Carta formato="desktop" etichetta={props.titolo}>
      <Avviso tipo="vuoto" {...props} />
    </Carta>
  )
}

// The section's filter: station and setup, each a dropdown (board `filtro`).
function Filtro({
  piano,
  scegli,
}: {
  piano: PianoRicerca
  scegli: (cambio: Record<string, string>) => void
}) {
  const siti = useSiti().data?.items ?? []
  const tendine = [
    {
      k: "sito",
      l: t("research.site"),
      v: piano.site_id,
      voci: siti.map((s) => ({ v: s.id, l: s.name })),
    },
    {
      k: "setup",
      l: t("ui.word.rig"),
      v: piano.setup_id,
      voci: piano.setups.map((s) => ({ v: s.setup_id, l: s.name })),
    },
  ].filter((x) => x.voci.length > 0)
  return (
    <div className="al-riga al-a-capo al-spazio-3" role="group" aria-label={t("research.filter")}>
      {tendine.map((x) => (
        <select
          key={x.k}
          value={x.v ?? undefined}
          onChange={(e) => scegli({ [x.k]: e.target.value })}
          aria-label={x.l}
          className="al-tendina al-tendina--tondo"
        >
          {x.voci.map((o) => (
            <option key={o.v} value={o.v}>
              {o.l}
            </option>
          ))}
        </select>
      ))}
    </div>
  )
}

// "Da confermare nella ruota: posto 3 (V).": a filter still asked may be the one for photometry.
function DaConfermareNellaRuota({ piano }: { piano: PianoRicerca }) {
  if (piano.to_confirm.length === 0) return null
  const posti = piano.to_confirm
    .map((x) => t("research.waiting.place", { n: String(x.position), nome: x.name }))
    .join(", ")
  return (
    <Avviso
      tipo="riga"
      segno="?"
      titolo={t("research.waiting", { posti })}
      azione={t("research.gear")}
      a="/attrezzatura"
    />
  )
}
