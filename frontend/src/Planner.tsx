import { type CSSProperties, type ReactNode, useEffect, useRef, useState } from "react"

import { useListaPlanner, useOggettoPlanner } from "./api/planner"
import { useCornicePiena } from "./cornicePiena"
import { useProgetti } from "./api/progetti"
import type { Vista } from "./api/cupola"
import type { Corpo } from "./api/solare"
import { CieloCriteri, type DatiDeiCriteri } from "./CieloCriteri"
import {
  CieloLista,
  LISTE,
  type QualeLista,
  RIGHE_DELLA_LISTA,
  titoloDellaLista,
} from "./CieloLista"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Filtri } from "./componenti/Filtri"
import { usePaginaNellIndirizzo } from "./componenti/formato"
import { Icona } from "./componenti/Icona"
import { Pagina } from "./componenti/Pagina"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Tema } from "./componenti/Tema"
import { CupolaCielo } from "./CupolaCielo"
import { campoDelVolo, useCupola } from "./CupolaDati"
import type { Motore } from "./cupola/motore"
import { oreEMinuti, t, maiuscola } from "./i18n"
import { PlannerCerca } from "./PlannerCerca"
import { PlannerEventi } from "./PlannerEventi"
import { PlannerInquadra, type SetupInUso } from "./PlannerInquadra"
import type { Prova } from "./PlannerInquadraSetup"
import { PlannerInquadraTelefono } from "./PlannerInquadraTelefono"
import { CRITERI_DI_PARTENZA, type Criteri, domanda, riassunto } from "./PlannerDati"
import { PlannerScheda } from "./PlannerScheda"
import { PlannerSolare } from "./PlannerSolare"
import { chiaveDelCorpo, corpoDellaChiave } from "./PlannerSolareDati"
import { ErroreDeiProgetti } from "./ProgettiPezzi"
import { usePreferenze } from "./preferenze"
import { idDi } from "./scritto"
import { useStanotte } from "./Stanotte"

// [T] "Mostra tutti": the route has no ceiling, this one is above any catalogue's rows
const TUTTE = 1_000_000
// Planner mode switch: deep sky, solar system, events; the phone has only the first (step 48)
const MODI = [
  { k: "deep", l: "planner.mode.deep" },
  { k: "solar", l: "ui.word.solarSystem" },
  { k: "events", l: "planner.mode.events" },
] as const
// The sky's height: the night's bar stays on the screen (Marco 28/12). [T] Planner v139 898 `altD`
// for the Inquadratura; the phone keeps v84's
const ALTEZZA = {
  desktop: "clamp(var(--z-560), calc(100vh - var(--z-236)), var(--z-940))",
  telefono: "max(var(--z-470), calc(100svh - var(--z-236)))",
  inquadra: "max(var(--z-560), calc(var(--al-vh, 100vh) - var(--z-80)))",
}
// the phone's card, over its sky
const DESTRA_DELLA_SCHEDA = "var(--z-18)"

/** A setting's number: the user's, else the factory's, else 0 while settings load. */
function impostazione(
  p:
    | { values: Record<string, string | number | null>; factory: Record<string, string | number> }
    | undefined,
  k: string,
): number {
  const v = p?.values[k] ?? p?.factory[k]
  return typeof v === "number" ? v : 0
}

/** The mode the address asks: a body, an event, else the deep sky. */
function modoDellaPagina(corpo: Corpo | null, evento: string | null) {
  if (corpo) return "solar"
  return evento === null ? "deep" : "events"
}

/**
 * **Planner > Cielo profondo** (tavola v139 Planner 15-98), the Cielo mode: search, Criteri, the
 * three lists, the chosen object's card, its night and its year, over the dome (carta.md, "La
 * cupola"). The phone has no dome yet (step 44.3.2.11): its controls sit on the sky's ground.
 *
 * - **Nothing is counted here**: hours, windows, highest, months come from `/planner/*`.
 * - **The chosen object is in the address** (`?sel=`), as the tavola's `sel`.
 */
export function Planner() {
  const { formato, tel, vai, indirizzo, setIndirizzo } = usePaginaNellIndirizzo()
  const preferenze = usePreferenze().data
  const stanotte = useStanotte().data
  const [criteri, setCriteri] = useState<Criteri>(CRITERI_DI_PARTENZA)
  const [q, setQ] = useState("")
  const [cercaAperta, setCercaAperta] = useState(false)
  const [cercaTel, setCercaTel] = useState(false)
  const [critOn, setCritOn] = useState(false)
  // [T] v119: on the desktop the list is always in its column, until it is reduced
  const [listaChiusa, setListaChiusa] = useState(false)
  // the phone's list opens under the sky
  const [listaTel, setListaTel] = useState(false)
  const [quale, setQuale] = useState<QualeLista>("best")
  const [tutti, setTutti] = useState(false)
  // [T] v139: the dome from outside; my shots are on the whole sphere (Marco 28/12)
  const [vista, setVista] = useState<Vista>("dome")
  const motore = useRef<Motore | null>(null)
  const volo = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  useEffect(() => () => clearTimeout(volo.current), [])
  // another choice calls off the flight under way, and the sky goes back to where it was
  const annullaVolo = () => {
    if (volo.current === undefined) return
    clearTimeout(volo.current)
    volo.current = undefined
    motore.current?.annulla()
  }

  const scelto = indirizzo.get("sel")
  // the Solar system has its own address: the body is the mode
  const corpo = tel ? null : corpoDellaChiave(indirizzo.get("corpo"))
  // and so have the events: `evento`, empty for the next one
  const evento = tel || corpo ? null : indirizzo.get("evento")
  const modo = modoDellaPagina(corpo, evento)
  const piano = indirizzo.get("piano")
  // `setup`: the rig the plan opens on (Archivio, Progetti); `p`: a project, read once;
  // `progetto`: a saved body, as long as the page is its
  const setupIniziale = idDi(indirizzo.get("setup"))
  const progettoSolare = idDi(indirizzo.get("progetto"))
  const daProgetto = indirizzo.get("p")
  const progettiDaAprire = useProgetti(daProgetto !== null)
  const altezzaImp = impostazione(preferenze, "planner_alt_deg")
  const durataImp = impostazione(preferenze, "planner_min_min")
  const oreMese = impostazione(preferenze, "planner_month_min") / 60

  const migliori = useListaPlanner(
    domanda(criteri, "best", quale === "best" && tutti ? TUTTE : RIGHE_DELLA_LISTA),
  )
  const progetti = useListaPlanner(
    domanda(criteri, "projects", quale === "projects" && tutti ? TUTTE : RIGHE_DELLA_LISTA),
  )
  const riprese = useListaPlanner(
    domanda(criteri, "shots", quale === "shots" && tutti ? TUTTE : RIGHE_DELLA_LISTA),
  )
  const perLista = { best: migliori, projects: progetti, shots: riprese }
  const lista = perLista[quale]
  const oggetto = useOggettoPlanner(scelto, criteri.alt, criteri.luna)

  const inquadra = piano !== null && piano === scelto && oggetto.data !== undefined
  const qui = scelto !== null ? (oggetto.data ?? null) : null
  const cupola = useCupola({
    accesa: !tel && !inquadra && modo === "deep",
    stanotte,
    righe: lista.data?.rows,
    scelto: qui?.row ?? null,
    ore: quale === "shots",
    minima: criteri.alt ?? altezzaImp,
  })

  const sito = stanotte?.site?.name ?? ""
  const stato = migliori.data?.state
  const senzaSito = stato === "no_site"

  // the trial setup "Inquadra questo" carries to the next object: it has no address
  const [prova, setProva] = useState<Prova | null>(null)
  // Keep other params (formato=telefono); touch only sel, piano and setup, dropped unless said.
  const segna = (sel: string | null, piano: string | null, setup: number | null = null) => {
    annullaVolo()
    setProva(null)
    const dopo = new URLSearchParams(indirizzo)
    for (const [k, v] of [
      ["sel", sel],
      ["piano", piano],
      ["setup", setup === null ? null : String(setup)],
    ] as const) {
      if (v) dopo.set(k, v)
      else dopo.delete(k)
    }
    setIndirizzo(dopo, { replace: true })
  }
  // Progetti's Reinquadra (`?p=`): the plan of its object on its setup, as it was saved
  const progettoDaAprire = progettiDaAprire.data?.projects.find((x) => String(x.id) === daProgetto)
  const progettiLetti = progettiDaAprire.isSuccess || progettiDaAprire.isError
  useEffect(() => {
    if (daProgetto === null || !progettiLetti) return
    const dopo = new URLSearchParams(indirizzo)
    dopo.delete("p")
    if (progettoDaAprire) {
      dopo.set("sel", progettoDaAprire.catalog_slug)
      dopo.set("piano", progettoDaAprire.catalog_slug)
      if (progettoDaAprire.rig_id !== null) dopo.set("setup", String(progettoDaAprire.rig_id))
    }
    setIndirizzo(dopo, { replace: true })
  }, [daProgetto, progettiLetti, progettoDaAprire, indirizzo, setIndirizzo])

  // another mode: what the one before had chosen leaves the address
  const vaiAlModo = (k: "corpo" | "evento" | null, v = "") => {
    annullaVolo()
    const dopo = new URLSearchParams(indirizzo)
    for (const via of ["sel", "piano", "corpo", "progetto", "evento"]) dopo.delete(via)
    if (k) dopo.set(k, v)
    setIndirizzo(dopo, { replace: true })
  }
  const vaiAlCorpo = (c: Corpo) => vaiAlModo("corpo", chiaveDelCorpo(c))
  const vaiAlSito = () => void vai("/impostazioni/siti")
  const apriModo = {
    deep: () => vaiAlModo(null),
    solar: () => vaiAlCorpo(corpo ?? "moon"),
    events: () => vaiAlModo("evento"),
  }
  const scegli = (key: string) => {
    const c = corpoDellaChiave(key)
    if (c) vaiAlCorpo(c)
    else segna(key, null)
    setQ("")
    setCercaAperta(false)
    setCercaTel(false)
    setListaTel(false)
    setCritOn(false)
  }
  const chiudiScheda = () => segna(null, null)
  // the list colours the sky: my shots on the sphere, the others back over the site
  const cambiaLista = (k: QualeLista) => {
    setQuale(k)
    setTutti(false)
    if (k === "shots") setVista("sphere")
    else if (vista === "sphere" && quale === "shots") setVista("dome")
  }
  const cambiaVista = (v: Vista) => {
    annullaVolo()
    setVista(v)
  }
  // Pianifica: the flight in the dome, then the photo ([T] Planner v139 `pianifica`)
  const pianifica = () => {
    const r = qui?.row
    const ms = r ? (motore.current?.vola(r.ra_deg, r.dec_deg, campoDelVolo(r.size_arcmin)) ?? 0) : 0
    const apri = () => {
      // a last step of the flight, late, would leave the dome inside
      annullaVolo()
      segna(scelto, scelto)
      // coming back one is outside again, not at the end of the flight
      if (vista !== "inside") setVista(vista)
    }
    clearTimeout(volo.current)
    if (ms > 0) volo.current = setTimeout(apri, ms)
    else apri()
  }
  const apriLista = (k: QualeLista) => {
    cambiaLista(k)
    setCercaAperta(false)
    setCercaTel(false)
    setCritOn(false)
    setListaChiusa(false)
    setListaTel(true)
  }
  const cambiaCriteri = (c: Criteri) => {
    setCriteri(c)
    setTutti(false)
  }
  const cambiati = JSON.stringify(criteri) !== JSON.stringify(CRITERI_DI_PARTENZA)

  // phone: the list opens under a sky as tall as the screen (#138), so it comes into view
  const testaLista = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (tel && listaTel) testaLista.current?.scrollIntoView?.({ block: "start" })
  }, [tel, listaTel, quale, piano])

  // [T] Planner v139 698: under the list's title, the site's name (`lista.sub`)
  const sotto = sito

  const datiCriteri: DatiDeiCriteri = {
    criteri,
    cambia: cambiaCriteri,
    altezze: migliori.data?.altitudes ?? [],
    altezzaImp,
    durataImp,
    totale: migliori.data?.total ?? null,
    archivioVuoto: migliori.data?.archive_empty ?? false,
  }

  const laLista = (
    <CieloLista
      quale={quale}
      lista={lista.data}
      sotto={sotto}
      onQuale={cambiaLista}
      criteri={
        quale === "best"
          ? riassunto(
              criteri,
              criteri.alt ?? altezzaImp,
              oreEMinuti((criteri.dur ?? durataImp) * 60),
            )
          : null
      }
      critOn={critOn}
      onCriteri={() => {
        setCritOn(!critOn)
        setCercaAperta(false)
      }}
      critInline={
        tel && critOn && quale === "best" ? (
          <CieloCriteri dati={datiCriteri} formato={formato} />
        ) : null
      }
      tutti={tutti}
      onTutti={() => setTutti(!tutti)}
      onRiduci={tel ? undefined : () => setListaChiusa(true)}
      scelto={scelto}
      onScegli={scegli}
      formato={formato}
      errore={lista.isError && !lista.data}
      giudizio={cupola.ora ? (r) => cupola.adesso(r)?.giudizio : undefined}
    />
  )

  const scorciatoie = LISTE.map((k) => ({
    k,
    n: perLista[k].data?.total ?? null,
    sel: quale === k,
  }))
  const caricoIlCielo = migliori.isPending
  const errore = migliori.isError && !migliori.data
  const erroreScheda = scelto !== null && oggetto.isError ? oggetto.error.message : null

  const scheda =
    oggetto.data && scelto ? (
      <PlannerScheda
        oggetto={oggetto.data}
        notte={stanotte}
        onChiudi={chiudiScheda}
        onPianifica={pianifica}
        adesso={cupola.adesso(oggetto.data.row)}
        {...(tel && { destra: DESTRA_DELLA_SCHEDA })}
      />
    ) : null

  useCornicePiena(inquadra)
  const carica = caricoIlCielo && (
    <div className="al-plan__strato-2">
      <span className="al-testo al-testo--testo al-testo--su-cielo-tenue">
        {t("state.loading")}
      </span>
    </div>
  )

  let dentro: ReactNode
  // the Inquadratura's inputs, the same on desktop and phone
  const daInquadrare = inquadra &&
    oggetto.data && {
      oggetto: oggetto.data,
      setupIniziale,
      provaIniziale: prova,
      onInquadra: (key: string, uso: SetupInUso) => {
        segna(key, key, uso.rig)
        setProva(uso.prova)
      },
      notte: stanotte,
      sito,
      oreMese,
      onTorna: () => segna(scelto, null),
    }
  if (daInquadrare) {
    // a new object takes the place of the one before when its data is here
    dentro = <PlannerInquadra key={daInquadrare.oggetto.row.key} {...daInquadrare} />
  } else if (tel) {
    dentro = (
      <>
        {carica}
        {/* the open field takes the lens's place, its own lens in front */}
        {!cercaTel && (
          <div className="al-plan__strato-3">
            <button
              type="button"
              className="al-bottone al-bottone--cielo al-bottone--icona"
              onClick={() => setCercaTel(true)}
              aria-label={t("planner.search")}
            >
              <Icona nome="lente" />
            </button>
          </div>
        )}
        {cercaTel && (
          <div className="al-plan__strato-5">
            <PlannerCerca
              q={q}
              onQ={setQ}
              aperta
              onAperta={() => undefined}
              telefono
              liste={scorciatoie}
              onLista={apriLista}
              criteriOn={false}
              onScegli={scegli}
              onChiudi={() => {
                setCercaTel(false)
                setQ("")
              }}
            />
          </div>
        )}
        {scheda}
      </>
    )
  } else {
    const colonna = !critOn && !listaChiusa
    dentro = (
      <>
        {carica || (
          <CupolaCielo
            c={cupola}
            stanotte={stanotte}
            vista={vista}
            onVista={setVista}
            onComando={cambiaVista}
            oggetto={qui}
            lista={critOn || colonna || scheda !== null}
            motore={motore}
            onScelto={(key) => (key ? scegli(key) : scelto && chiudiScheda())}
          />
        )}
        <div className="al-plan__strato-5">
          <PlannerCerca
            q={q}
            onQ={setQ}
            aperta={cercaAperta}
            onAperta={setCercaAperta}
            telefono={false}
            liste={scorciatoie}
            onLista={apriLista}
            criteriOn={critOn}
            bottoneCriteri={
              <Filtri
                parte="bottone"
                attivi={cambiati ? 1 : 0}
                aperto={critOn}
                onApri={() => {
                  setCritOn(!critOn)
                  setCercaAperta(false)
                }}
              />
            }
            onScegli={scegli}
          />
          {critOn && (
            <div className="al-pannello al-pannello--sopra al-plan__blocco-5 al-entra">
              <CieloCriteri
                dati={datiCriteri}
                formato={formato}
                onChiudi={() => setCritOn(false)}
                onMostra={() => apriLista("best")}
              />
            </div>
          )}
          {!critOn && scheda}
          {!critOn && !scheda && listaChiusa && (
            <Filtri
              parte="bottone"
              etichetta={titoloDellaLista(quale)}
              attivi={lista.data?.total ?? 0}
              onApri={() => setListaChiusa(false)}
            />
          )}
          {colonna && !scheda && (
            <div className="al-pannello al-pannello--sopra al-plan__colonna-5">{laLista}</div>
          )}
        </div>
      </>
    )
  }

  const avvisi = [
    errore && (
      <ErroreDeiProgetti
        key="errore"
        tipo="blocco"
        formato={formato}
        onRiprova={() => void migliori.refetch()}
      />
    ),
    erroreScheda !== null && !errore && (
      <Avviso
        key="scheda"
        tipo="blocco"
        formato={formato}
        segno="!"
        titolo={erroreScheda}
        azione={t("planner.card.close")}
        onAzione={chiudiScheda}
      />
    ),
    senzaSito && (
      <Avviso
        key="sito"
        tipo="blocco"
        formato={formato}
        segno="?"
        titolo={maiuscola(t("state.noSite.word"))}
        testo={t("planner.noSite.why")}
        azione={t("action.addSite")}
        onAzione={vaiAlSito}
      />
    ),
    (stato === "pending" || stato === "stale") && (
      <Avviso
        key="stato"
        tipo="blocco"
        formato={formato}
        segno="?"
        titolo={t(stato === "pending" ? "planner.pending" : "planner.stale")}
      />
    ),
  ].filter(Boolean)

  if (daInquadrare && tel)
    // tavola v84 348: on the phone the Inquadratura takes the whole screen, still on v84
    return (
      <Pagina formato={formato}>
        <PlannerInquadraTelefono key={piano} {...daInquadrare} />
      </Pagina>
    )

  return (
    <Pagina formato={formato}>
      <Tema foglio="nuovo">
        <div data-pagina="planner" className="al-colonna al-spazio-5">
          {/* [T] v139 `M.sopra`: the modes above the sky, hidden by the Inquadratura */}
          {!inquadra && (
            <div className="al-riga al-a-capo al-spazio-5">
              <PillolaScelta
                forma="segmentato"
                ruolo="radio"
                classe="al-scelta--sottili"
                etichetta={t("planner.modes")}
                formato={formato}
                opzioni={MODI.map(({ k, l }) => ({
                  l: t(l),
                  sel: k === modo,
                  no: k !== "deep" && tel,
                  on: apriModo[k],
                }))}
              />
            </div>
          )}
          {corpo ? (
            <PlannerSolare
              corpo={corpo}
              setupIniziale={setupIniziale}
              progetto={progettoSolare}
              altezza={ALTEZZA.desktop}
              onCorpo={vaiAlCorpo}
              onSito={vaiAlSito}
            />
          ) : modo === "events" ? (
            <PlannerEventi
              chiesto={evento}
              setupIniziale={setupIniziale}
              altezza={ALTEZZA.desktop}
              onEvento={(id) => vaiAlModo("evento", id)}
              onSito={vaiAlSito}
            />
          ) : (
            <section
              aria-label={
                inquadra && oggetto.data
                  ? t("planner.plan.aria", { id: oggetto.data.row.name })
                  : sito
                    ? t("planner.sky", { sito })
                    : t("planner.sky.noSite")
              }
              className="al-plan__blocco-2 al-cielo al-tinta--cielo-testo al-carattere al-angolo-5 al-plan__blocco-7"
              style={
                { "--plan-height": inquadra ? ALTEZZA.inquadra : ALTEZZA[formato] } as CSSProperties
              }
              data-mostra="true"
            >
              {dentro}
            </section>
          )}
          {tel && listaTel && !inquadra && (
            <Carta formato="telefono">
              <div ref={testaLista} className="al-riga al-tra al-spazio-3">
                <span className="al-testo al-testo--nota al-testo--tenue">
                  {t("planner.list.onMap")}
                </span>
                <button
                  type="button"
                  className="al-bottone al-bottone--icona al-bottone--tenue"
                  onClick={() => setListaTel(false)}
                  aria-label={t("planner.list.close")}
                >
                  {"\u00d7"}
                </button>
              </div>
              {laLista}
            </Carta>
          )}
          {avvisi.length > 0 && modo === "deep" && !(tel && inquadra) && (
            <div className="al-comune__griglia-3">
              {avvisi.map((a, i) => (
                <div key={i} className="al-foglio__carta--larga">
                  {a}
                </div>
              ))}
            </div>
          )}
        </div>
      </Tema>
    </Pagina>
  )
}
