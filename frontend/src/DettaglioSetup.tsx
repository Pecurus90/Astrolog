import { useState } from "react"

import { CampoDelSetup } from "./CampoDelSetup"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { CampoDelModulo, Modulo, TestoDelModulo } from "./componenti/Modulo"
import type { Formato } from "./componenti/Tema"
import { EliminaDelModulo } from "./EliminaDelModulo"
import { FiltriDelSetup } from "./FiltriDelSetup"
import { MancaAlPiano } from "./MancaAlPiano"
import { PartiDelSetup, type Parte } from "./PartiDelSetup"
import { TrenoOttico, trenoDelSetup } from "./TrenoOttico"
import { api, datiOppureRifiuto } from "./api/client"
import type { GearList as Pagina, InstrumentKind as Genere, RigOnPage as Setup } from "./api/tipi"
import { alPiu, numero, oreEMinuti, t } from "./i18n"
import { SPRITE } from "./iconeDeiPezzi"
import { rifiutoDetto, useScrittura } from "./ModuloDelGesto"
import { coppiaDelSetup } from "./misureDelSetup"
import { inBreve } from "./vociDellaScheda"

/** What is open in the rig's detail: its name, its filters, or one of its parts. */
type Aperto = "nome" | "filtri" | Parte | null

/**
 * Il **dettaglio di un setup** (tavola v139, 51-100): a sinistra la carta col nome, le ore e i due
 * strumenti, poi il Treno ottico e le Parti; a destra il Campo col confronto, i Dati del setup e i
 * Filtri. Sul telefono una colonna sola. Un solo modulo aperto alla volta: il nome o una parte.
 */
export function DettaglioSetup({
  pagina,
  setup,
  formato,
  onVai,
  onAggiungi,
  proposta,
}: {
  pagina: Pagina
  setup: Setup
  formato: Formato
  /** Opens a piece among the components. */
  onVai: (pezzo: number) => void
  /** "aggiungine uno": the add form, of that kind when there is one. */
  onAggiungi: (genere: Genere | null) => void
  /** "Seleziona montatura" from the group: the part opens with that piece already chosen. */
  proposta?: { parte: Parte; pezzo: number }
}) {
  const [aperto, setAperto] = useState<Aperto>(proposta?.parte ?? null)
  // the proposal holds for its first opening only: closed, the part reads the rig again
  const [proposto, setProposto] = useState(proposta?.pezzo)
  const apri = (x: Aperto) => {
    setProposto(undefined)
    setAperto(x)
  }
  // from the missing data: the form opens further down the page, so it comes into view
  const porta = (x: Aperto, dove: string) => {
    apri(x)
    requestAnimationFrame(() =>
      document.querySelector(dove)?.scrollIntoView?.({ block: "center", behavior: "smooth" }),
    )
  }
  const treno = trenoDelSetup(pagina, setup)
  return (
    <div className="al-attr__centro-2">
      <div className="al-attr__colonna-1 al-attr__largo">
        <Carta
          pagina={pagina}
          setup={setup}
          formato={formato}
          aperto={aperto === "nome"}
          onApri={(si) => apri(si ? "nome" : null)}
        />
        <MancaAlPiano
          pagina={pagina}
          setup={setup}
          onVai={onVai}
          onParte={(p) => porta(p, `[data-parte="${p}"]`)}
          onFiltri={() => porta("filtri", "#dt-filtri")}
        />
        {treno && <TrenoOttico treno={treno} nome={setup.title} formato={formato} onVai={onVai} />}
        <PartiDelSetup
          pagina={pagina}
          setup={setup}
          formato={formato}
          aperto={aperto === "nome" || aperto === "filtri" ? null : aperto}
          onApri={apri}
          onVai={onVai}
          onAggiungi={onAggiungi}
          {...(proposto !== undefined && aperto === proposta?.parte ? { proposto } : {})}
        />
      </div>
      <div className="al-attr__colonna-1 al-attr__stretto">
        <CampoDelSetup pagina={pagina} setup={setup} />
        <FiltriDelSetup
          pagina={pagina}
          setup={setup}
          formato={formato}
          aperto={aperto === "filtri"}
          onApri={(si) => apri(si ? "filtri" : null)}
        />
      </div>
    </div>
  )
}

// Head card of a setup's detail: name, rename, integration, focal length, ratio, mount, its pieces.
function Carta({
  pagina,
  setup: r,
  formato,
  aperto,
  onApri,
}: {
  pagina: Pagina
  setup: Setup
  formato: Formato
  aperto: boolean
  onApri: (si: boolean) => void
}) {
  const nome = r.title
  const contato = r.counted && r.integration_s !== null
  const rapporto = r.numbers?.focal_ratio.value ?? null
  // the mount you chose, else the one the files name most (board `mont`, 310)
  const montatura =
    r.parts.find((p) => p.kind === "mount" && p.chosen) ?? r.parts.find((p) => p.kind === "mount")
  const misure = [
    r.focal_mm !== null && { v: t("gear.focal", { mm: numero(r.focal_mm) }), calc: false },
    rapporto !== null && { v: t("gear.rig.ratio", { n: alPiu(rapporto, 1) }), calc: true },
    montatura && { v: t("gear.rig.mount", { nome: montatura.name }), calc: false },
  ].filter((x) => x !== false && x !== undefined)
  const pezzo = (id: number | null) => pagina.instruments.find((p) => p.id === id)
  const chi = [
    {
      tipo: t("kind.optics"),
      n: r.optics ?? t("gear.rig.noOptics"),
      icona: SPRITE.ottica,
      p: pezzo(r.optics_id),
    },
    {
      tipo: t("kind.camera"),
      n: r.camera ?? t("gear.rig.noCamera"),
      icona: SPRITE.camera,
      p: pezzo(r.camera_id),
    },
  ]
  return (
    <section className="al-attr__colonna-6 al-fondo--carta al-tinta--testo" aria-label={nome}>
      <div className="al-attr__riga-14">
        <div className="al-attr__colonna-7">
          <h2
            className={
              formato === "telefono"
                ? "al-testo al-testo--forte al-testo--compatto al-testo--titolo"
                : "al-testo al-testo--forte al-testo--compatto al-testo--titolo-grande"
            }
          >
            {nome}
          </h2>
          {r.name && (
            <span className="al-testo al-testo--testo al-testo--tenue">{coppiaDelSetup(r)}</span>
          )}
        </div>
        <a
          className="al-bottone al-bottone--contorno"
          href="#"
          role="button"
          aria-expanded={aperto ? "true" : "false"}
          aria-label={t("gear.write.rig.label", { nome })}
          onClick={gesto(() => onApri(!aperto))}
        >
          {t("action.rename")}
        </a>
      </div>
      <div className="al-attr__centro-3">
        <div className="al-attr__colonna-6 al-fondo--carta al-tinta--testo">
          {contato ? (
            <span
              className="al-testo al-testo--leggero al-testo--compatto al-testo--numero-enorme"
              data-an="big"
            >
              {oreEMinuti(r.integration_s ?? 0)}
            </span>
          ) : (
            <span className="al-riga al-spazio-3 al-testo al-testo--grande al-testo--tenue al-attr__accanto">
              <span className="al-in-corso--punto" aria-hidden="true" />
              {t("gear.counting")}
            </span>
          )}
          <div className="al-riga al-riga--estesa al-a-capo al-spazio-3">
            {misure.map((x) => (
              <span
                key={x.v}
                className="al-attr__riga-18 al-fondo--carta-2 al-angolo-pillola al-testo al-testo--testo al-testo--forte"
              >
                {x.v}
                {x.calc && (
                  <span className="al-testo al-testo--piccolo al-testo--tenue">
                    {t("gear.rig.computed")}
                  </span>
                )}
              </span>
            ))}
          </div>
        </div>
        <ul className="al-attr__colonna-8">
          {chi.map((c) => (
            <li key={c.tipo} className="al-attr__griglia-1 al-tinta--testo al-interno">
              <span className="al-attr__tondo-5 al-fondo--carta al-tondo" aria-hidden="true">
                <Icona nome={c.icona} classe="al-icona--grande" />
              </span>
              <span className="al-colonna al-spazio-1 al-riducibile">
                <span className="al-testo al-testo--piccolo al-testo--tenue">{c.tipo}</span>
                <span className="al-testo al-testo--grande al-testo--forte">{c.n}</span>
                {c.p && inBreve(c.p) && (
                  <span className="al-testo al-testo--piccolo al-testo--tenue">{inBreve(c.p)}</span>
                )}
              </span>
            </li>
          ))}
        </ul>
      </div>
      {aperto && (
        <Rinomina
          pagina={pagina}
          setup={r}
          nome={nome}
          formato={formato}
          onChiudi={() => onApri(false)}
        />
      )}
    </section>
  )
}

// Form that renames a setup, or deletes one without frames; an empty name is refused.
function Rinomina({
  pagina,
  setup,
  nome,
  formato,
  onChiudi,
}: {
  pagina: Pagina
  setup: Setup
  nome: string
  formato: Formato
  onChiudi: () => void
}) {
  const [scritto, setScritto] = useState(setup.name ?? "")
  const pulito = scritto.trim()
  const [nonEliminato, setNonEliminato] = useState<string | null>(null)
  // frames keep a rig: only one without them, written by hand, can go
  const senzaFrame = setup.counted && !setup.integration_s && !setup.untimed
  const scrivi = useScrittura(
    () =>
      datiOppureRifiuto(
        api.PATCH("/api/v1/gear/rigs/{rig_id}", {
          params: { path: { rig_id: setup.id } },
          body: { name: pulito },
        }),
      ),
    onChiudi,
  )
  const id = `setup-${setup.id}-nome`
  return (
    <Modulo
      titolo={t("gear.write.rig.title", { nome })}
      formato={formato}
      dentro
      errore={nonEliminato ?? rifiutoDetto(scrivi.error)}
      salva={{ onSalva: () => scrivi.mutate(), occupato: scrivi.isPending, spento: pulito === "" }}
      onAnnulla={onChiudi}
      {...(pulito === "" ? { perche: t("gear.write.needName") } : {})}
      elimina={
        senzaFrame && (
          <EliminaDelModulo
            nome={nome}
            pagina={pagina}
            rifiuto={null}
            inSetup={[]}
            scansione={false}
            salvando={scrivi.isPending}
            unisci={null}
            elimina={() =>
              api.DELETE("/api/v1/gear/rigs/{rig_id}", { params: { path: { rig_id: setup.id } } })
            }
            onFatto={onChiudi}
            onErrore={setNonEliminato}
          />
        )
      }
    >
      <CampoDelModulo id={id} etichetta={t("ui.word.name")} largo>
        <TestoDelModulo id={id} valore={scritto} onValore={setScritto} />
      </CampoDelModulo>
    </Modulo>
  )
}
