import { useQuery } from "@tanstack/react-query"
import { type ReactNode, useEffect, useState } from "react"
import { useNavigate, useSearchParams } from "react-router"

import { Indice, type Scelta, esiste, primaScelta } from "./AttrezzaturaIndice"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { Pagina as Cornice } from "./componenti/Pagina"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { type Formato, Tema } from "./componenti/Tema"
import { DettaglioSetup } from "./DettaglioSetup"
import { AggiungiUnPezzo } from "./GestiDelPezzo"
import { GruppoDellAttrezzatura } from "./GruppoDellAttrezzatura"
import { Rielaborati } from "./ModuloDelGesto"
import { statoDi, useStato } from "./Scansiona"
import { api } from "./api/client"
import type { GearList as Pagina, InstrumentKind as Genere } from "./api/tipi"
import { numero, t } from "./i18n"

/** "Seleziona montatura": the rig to open, and the mount its part starts on. */
type Proposta = { setup: number; pezzo: number }

// [T] Attrezzatura.dc.html `SK` (412-413): the loading skeleton, and `L.cols` its grid
const SCHELETRO: Record<Formato, CartaScheletro[]> = {
  desktop: [
    { col: "1", h: "var(--z-420)", blocchi: [{ h: "var(--z-14)", w: "var(--z-80)" }, { h: "var(--z-56)" }, { h: "var(--z-56)" }, { h: "var(--z-56)" }, { flex: "1" }] },
    { col: "2", h: "var(--z-420)", blocchi: [{ riga: [{ h: "var(--z-30)", w: "var(--z-320)" }, t("state.loading")], tra: true }, { h: "var(--s-9)", w: "var(--z-200)" }, { riga: [{ h: "var(--z-36)", w: "var(--z-90)" }, { h: "var(--z-36)", w: "var(--z-90)" }, { h: "var(--z-36)", w: "var(--z-160)" }], gap: "var(--s-3)" }] },
    { col: "1", h: "var(--z-440)", blocchi: [{ h: "var(--z-14)", w: "var(--z-100)" }, { flex: "1" }] },
    { col: "2", h: "var(--z-440)", blocchi: [{ h: "var(--s-6)", w: "var(--z-120)" }, { h: "var(--z-52)" }, { h: "var(--z-52)" }, { h: "var(--z-52)" }, { h: "var(--z-52)" }] },
  ],
  telefono: [
    { h: "var(--z-360)", blocchi: [{ riga: [{ h: "var(--z-14)", w: "var(--z-80)" }, t("state.loading")], tra: true }, { h: "var(--s-9)" }, { h: "var(--s-9)" }, { h: "var(--s-9)" }, { flex: "1" }] },
    { h: "var(--z-420)", blocchi: [{ h: "var(--z-14)", w: "var(--z-100)" }, { flex: "1" }] },
  ],
}
// The skeleton grid per format: the index column beside the detail on the desktop.
const GRIGLIA: Record<Formato, string> = {
  desktop: "var(--z-320) minmax(0,1fr)",
  telefono: "minmax(0,1fr)",
}

// `?pezzo=strumento-12` / `?pezzo=filtro-3` (search): the group that holds it
function sceltaDa(pagina: Pagina, cercato: string | null): Scelta | null {
  const [chi, id] = cercato?.split("-") ?? []
  if (chi === "filtro" && pagina.filters.some((f) => String(f.id) === id)) return { gruppo: "filter" }
  const pezzo = chi === "strumento" ? pagina.instruments.find((p) => String(p.id) === id) : undefined
  return pezzo ? { gruppo: pezzo.kind } : null
}

/**
 * **Attrezzatura** (board v82): what you shot with, and how much. The index on top (*Setup* as
 * cards, *Componenti* as pills), the detail of what you choose below; on the phone the index is
 * the first screen and the detail opens full page, with the way back to it.
 *
 * - **No pagination**: anyone's gear fits in one screen.
 * - **"Aggiungi strumento" stays on top** even with nothing: empty-handed is when it serves most.
 * - **A piece opens from the address** (`?pezzo=`, used by search): its group, its row marked.
 */
export function Attrezzatura() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const vai = useNavigate()
  const [indirizzo, setIndirizzo] = useSearchParams()
  const cercato = indirizzo.get("pezzo")
  const elenco = useQuery({
    queryKey: ["gear"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/gear")
      if (error) throw new Error(t("gear.failed"))
      return data
    },
  })
  const pagina = elenco.data
  const [scelta, setScelta] = useState<Scelta | null>(null)
  // the add form, and the kind it opens on (null: the bar's button, from the first kind)
  const [aggiungo, setAggiungoDi] = useState<{ genere: Genere | null } | null>(null)
  const setAggiungo = (si: boolean, genere: Genere | null = null) => setAggiungoDi(si ? { genere } : null)
  const [dettaglio, setDettaglio] = useState(cercato !== null)
  const [rielab, setRielab] = useState<number | null>(null)

  const vuota =
    pagina !== undefined &&
    pagina.instruments.length === 0 &&
    pagina.rigs.length === 0 &&
    pagina.filters.length === 0
  // a choice gone from the page (merged, emptied) falls back to the first, as the board does
  const qui =
    pagina === undefined
      ? null
      : scelta !== null && esiste(pagina, scelta)
        ? scelta
        : (sceltaDa(pagina, cercato) ?? primaScelta(pagina))
  // a `?pezzo=` gone from the page (merged, removed) opens the index, not the first rig
  const trovato = scelta !== null || pagina === undefined || sceltaDa(pagina, cercato) !== null
  const aperto = tel ? (dettaglio && trovato) || aggiungo !== null : true
  const sopra = () => window.scrollTo?.({ top: 0, behavior: "smooth" })
  const [proposta, setProposta] = useState<Proposta | null>(null)
  const scegli = (s: Scelta) => {
    setScelta(s)
    setProposta(null)
    setAggiungo(false)
    setDettaglio(true)
    if (tel) sopra()
  }
  const montatura = (setup: number, pezzo: number) => {
    scegli({ setup })
    setProposta({ setup, pezzo })
    sopra()
  }
  // a piece named in a rig's detail opens among the components, its row marked (`vaiComp`)
  const vaiAlPezzo = (id: number) => {
    const p = pagina?.instruments.find((x) => x.id === id)
    if (!p) return
    scegli({ gruppo: p.kind })
    setIndirizzo({ pezzo: `strumento-${id}` }, { replace: true })
  }
  const aggiungiDi = (genere: Genere | null) => {
    setAggiungo(true, genere)
    sopra()
  }

  let corpo: ReactNode = null
  if (elenco.isPending) {
    corpo = <Scheletro formato={formato} carte={SCHELETRO[formato]} testo={t("state.loading")} griglia={GRIGLIA[formato]} />
  } else if (!pagina) {
    corpo = <NonDisponibile formato={formato} titolo={t("gear.failed")} riprova={() => void elenco.refetch()} />
  } else if (vuota && !aggiungo) {
    corpo = <Avviso tipo="pagina" formato={formato} segno="?" titolo={t("gear.empty")} testo={t("gear.empty.why")} azione={t("action.addFolder")} onAzione={() => void vai("/impostazioni/cartelle")} />
  }
  const pieno = pagina !== undefined && (corpo === null || aggiungo !== null)

  return (
    <Cornice formato={formato}>
      <Tema foglio="nuovo">
      <Rielaborati.Provider value={setRielab}>
        <div className="al-attr__colonna-1" data-formato={formato}>
          <div className="al-comune__riga-9 al-attr__barra">
            {tel && aperto && pieno && (
              <a href="#" role="button" onClick={gesto(() => { setDettaglio(false); setAggiungo(false) })} className="al-bottone al-bottone--testo al-bottone--a-filo">
                <span aria-hidden="true">←</span> {t("gear.title")}{/* glifo-ok: freccia della tavola */}
              </a>
            )}
            {/* the frame's h1 already names the page for who listens: this one is only seen */}
            {!tel && (
              <span className="al-titolo-pagina" aria-hidden="true">
                {t("gear.title")}
              </span>
            )}
            <span className="al-flessibile" />
            <a
              className="al-bottone al-bottone--contorno"
              href="#"
              role="button"
              aria-expanded={aggiungo ? "true" : "false"}
              data-pieno={aggiungo ? "true" : "false"}
              onClick={gesto(() => {
                setAggiungo(!aggiungo)
                if (!aggiungo) sopra()
              })}
            >
              <Icona nome="piu" />
              {t("gear.write.add")}
            </a>
          </div>

          {rielab !== null && (
            <div className="al-attr__riga-3 al-fondo--carta al-angolo-5" role="status">
              <span className="al-attr__tondo-1 al-tondo al-testo al-testo--testo al-testo--forte" aria-hidden="true">↻</span>{/* glifo-ok: segno della tavola */}
              <span className="al-attr__blocco-3 al-testo al-testo--testo al-testo--forte">{t("gear.rework", { n: numero(rielab) })}</span>
              <a href="#" role="button" onClick={gesto(() => setRielab(null))} className="al-bottone al-bottone--contorno">
                {t("action.close")}
              </a>
            </div>
          )}

          {corpo}

          {pieno && (
            <div className="al-attr__colonna-1">
              {aggiungo && (tel ? aperto : true) && (
                <AggiungiUnPezzo
                  key={aggiungo.genere ?? ""}
                  pagina={pagina}
                  formato={formato}
                  onChiudi={() => setAggiungo(false)}
                  {...(aggiungo.genere ? { primo: aggiungo.genere } : {})}
                />
              )}
              {!vuota && (!tel || !aperto) && <Indice pagina={pagina} scelta={aggiungo ? null : qui} telefono={tel} onScegli={scegli} />}
              {aperto && !aggiungo && qui !== null && (
                <div className="al-attr__colonna-1">
                  <Dettaglio pagina={pagina} scelta={qui} cercato={cercato} formato={formato} onVai={vaiAlPezzo} onAggiungi={aggiungiDi} onMontatura={montatura} proposta={proposta} />
                </div>
              )}
            </div>
          )}
        </div>
      </Rielaborati.Provider>
      </Tema>
    </Cornice>
  )
}

/** The detail of what is chosen: a rig, or a group with its rows and the one form open. */
function Dettaglio({
  pagina,
  scelta,
  cercato,
  formato,
  onVai,
  onAggiungi,
  onMontatura,
  proposta,
}: {
  pagina: Pagina
  scelta: Scelta
  cercato: string | null
  formato: Formato
  onVai: (pezzo: number) => void
  onAggiungi: (genere: Genere | null) => void
  onMontatura: (setup: number, montatura: number) => void
  proposta: Proposta | null
}) {
  // the open row belongs to its group: another group opens closed
  const [riga, setRiga] = useState<{ gruppo: string; chiave: string | null }>({ gruppo: "", chiave: null })
  const scansione = statoDi(useStato().data) === "in corso"
  // the searched row comes into view once, when the page is there
  useEffect(() => {
    if (cercato) document.getElementById(`pezzo-${cercato}`)?.scrollIntoView?.({ block: "center" })
  }, [cercato])
  if ("setup" in scelta) {
    const r = pagina.rigs.find((x) => x.id === scelta.setup)
    const qui = proposta?.setup === r?.id ? proposta : null
    return r ? (
      <DettaglioSetup
        key={`${r.id}-${qui?.pezzo ?? ""}`}
        pagina={pagina}
        setup={r}
        formato={formato}
        onVai={onVai}
        onAggiungi={onAggiungi}
        {...(qui ? { proposta: { parte: "mount" as const, pezzo: qui.pezzo } } : {})}
      />
    ) : null
  }
  return (
    <GruppoDellAttrezzatura
      key={scelta.gruppo}
      pagina={pagina}
      gruppo={scelta.gruppo}
      formato={formato}
      cercato={cercato}
      aperto={riga.gruppo === scelta.gruppo ? riga.chiave : null}
      scansione={scansione}
      onApri={(chiave) => setRiga({ gruppo: scelta.gruppo, chiave })}
      onMontatura={onMontatura}
    />
  )
}
