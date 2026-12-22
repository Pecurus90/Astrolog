import { type CSSProperties, useState } from "react"

import { anello } from "./anelloDeiFiltri"
import { api } from "./api/client"
import type { FilterOnPage as Filtro, GearList as Pagina, RigOnPage as Setup } from "./api/tipi"
import { gesto } from "./componenti/gesto"
import { CampoDelModulo, Modulo, TendinaDelModulo } from "./componenti/Modulo"
import { PallinoDelFiltro } from "./componenti/PallinoDelFiltro"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { maiuscola, numero, t } from "./i18n"
import { rifiutoDetto, useScrittura } from "./ModuloDelGesto"

// [T] Attrezzatura.dc.html `anello` (443): the paper thread between two slices, in percent
const FILO = 0.8
// the drop-down's value while a place's filter is still to choose: no filter has this id
const IGNOTO = "?"

// a place of the setup's wheel, as the API sends it
type Posto = Setup["places"][number]

/** A filter's colour dot and its name. */
function Nome({ nome, banda }: { nome: string; banda: string | null | undefined }) {
  return (
    <span className="al-riga al-spazio-3 al-testo al-testo--testo al-testo--forte">
      <PallinoDelFiltro passband={banda ?? undefined} />
      {nome}
    </span>
  )
}

/**
 * The filters of a setup (Marco 22/12): the wheel's places with their name in N.I.N.A. and their
 * filter, or only the filters without a wheel; under them the ring of the frames (board v139 `anello`).
 */
export function FiltriDelSetup({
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
  // the files' filters not in a place: the archive says them, nobody wrote them
  const altri = r.parts.filter(
    (p) => p.kind === "filter" && !r.places.some((x) => x.filter_id === p.id),
  )
  const scrivibile = r.wheel_slots !== null || r.no_wheel
  if (!scrivibile && r.places.length + altri.length === 0) return null
  return (
    <section
      className="al-attr__colonna-15 al-fondo--carta al-angolo-5"
      aria-labelledby="dt-filtri"
    >
      <header className="al-riga al-tra al-spazio-4">
        <h3 className="al-testo al-testo--grande al-testo--forte" id="dt-filtri">
          {maiuscola(t("ui.word.filters"))}
        </h3>
        {scrivibile && (
          <a
            className="al-bottone al-bottone--contorno"
            href="#"
            role="button"
            aria-expanded={aperto ? "true" : "false"}
            aria-label={t("gear.places.edit", { nome: r.title })}
            onClick={gesto(() => onApri(!aperto))}
          >
            {t("action.edit")}
          </a>
        )}
      </header>
      {aperto && (
        <Scelta
          pagina={pagina}
          setup={r}
          formato={formato}
          altri={altri}
          onChiudi={() => onApri(false)}
        />
      )}
      {!aperto && <Elenco pagina={pagina} setup={r} altri={altri} />}
      <Anello setup={r} />
    </section>
  )
}

// the wheel's places under their head, then the filters only the files name; none, "vuoto"
function Elenco({
  pagina,
  setup: r,
  altri,
}: {
  pagina: Pagina
  setup: Setup
  altri: Setup["parts"]
}) {
  const ruota = r.wheel_slots !== null
  if (r.places.length + altri.length === 0)
    return (
      <span className="al-testo al-testo--testo al-testo--tenue">{t("gear.places.empty")}</span>
    )
  return (
    <ul className="al-attr__colonna-17" aria-labelledby="dt-filtri">
      {ruota && (
        <li className="al-attr__riga-26 al-testo al-testo--piccolo al-testo--tenue">
          <span>{t("gear.places.head")}</span>
          <span>{maiuscola(t("kind.filter"))}</span>
        </li>
      )}
      {r.places.map((p) => (
        <RigaDelPosto key={p.position} posto={p} filtri={pagina.filters} numeri={ruota} />
      ))}
      {altri.map((p) => (
        <li key={`f${p.id}`} className="al-attr__colonna-18 al-separato al-separato--riga">
          <Nome nome={p.name} banda={p.passband} />
        </li>
      ))}
    </ul>
  )
}

// a place: its number and its name in N.I.N.A., then its filter, or empty, or to confirm
function RigaDelPosto({
  posto: p,
  filtri,
  numeri,
}: {
  posto: Posto
  filtri: Filtro[]
  numeri: boolean
}) {
  const f = filtri.find((x) => x.id === p.filter_id)
  const filtro = f ? (
    <Nome nome={f.name} banda={f.passband} />
  ) : (
    p.confirmed && (
      <span className="al-testo al-testo--testo al-testo--tenue">{t("gear.places.empty")}</span>
    )
  )
  return (
    <li
      className="al-attr__colonna-18 al-separato al-separato--riga"
      data-posto={p.position}
      data-da-confermare={p.confirmed ? "false" : "true"}
    >
      <span className="al-attr__riga-26">
        {numeri && (
          <span className="al-riga al-spazio-3 al-testo al-testo--testo">
            <span className="al-testo--tenue">{numero(p.position)}</span>
            {p.nina_name}
            {p.nina_was !== null && (
              <span className="al-testo al-testo--piccolo al-testo--tenue">
                {t("gear.places.was", { nome: p.nina_was })}
              </span>
            )}
          </span>
        )}
        <span className="al-riga al-spazio-3">
          {filtro}
          {!p.confirmed && (
            <Pillola esito="mancante" dimensione="piccola" testo={t("gear.places.confirm")} />
          )}
        </span>
      </span>
    </li>
  )
}

// the form: a drop-down per place, or the filters to pick without a wheel; Salva confirms them all
function Scelta({
  pagina,
  setup: r,
  formato,
  altri,
  onChiudi,
}: {
  pagina: Pagina
  setup: Setup
  formato: Formato
  /** The filters only the files name: without a wheel the form opens with them picked. */
  altri: Setup["parts"]
  onChiudi: () => void
}) {
  const ruota = r.wheel_slots !== null
  // undefined: a name nobody knows, to choose before saving, or Salva would confirm it as empty
  const [scelti, setScelti] = useState<(number | null | undefined)[]>([
    ...r.places.map((p) => (p.filter_id === null && !p.confirmed ? undefined : p.filter_id)),
    ...(ruota ? [] : altri.map((p) => p.id)),
  ])
  const daScegliere = scelti.includes(undefined)
  const scrivi = useScrittura(async () => {
    const { data, error } = await api.PUT("/api/v1/gear/rigs/{rig_id}/filters", {
      params: { path: { rig_id: r.id } },
      body: { filter_ids: scelti.map((x) => x ?? null) },
    })
    if (error) throw error
    return data
  }, onChiudi)
  const voci = [
    { valore: "", l: t("gear.places.empty") },
    ...pagina.filters.map((f) => ({ valore: String(f.id), l: f.name })),
  ]
  const id = `posti-${r.id}`
  const etichetta = maiuscola(t("ui.word.filters"))
  return (
    <Modulo
      titolo={t("gear.part.title", { parte: etichetta, nome: r.title })}
      formato={formato}
      dentro
      errore={rifiutoDetto(scrivi.error)}
      salva={{ onSalva: () => scrivi.mutate(), occupato: scrivi.isPending, spento: daScegliere }}
      onAnnulla={onChiudi}
    >
      {ruota ? (
        r.places.map((p, i) => (
          <CampoDelModulo
            key={p.position}
            id={`${id}-${p.position}`}
            etichetta={[
              t("gear.places.n", { n: p.position }),
              p.nina_name,
              // a proposal: Salva confirms it, so it says so
              !p.confirmed && t("gear.places.confirm"),
            ]
              .filter(Boolean)
              .join(" · ")} // glifo-ok: board sep
          >
            <TendinaDelModulo
              id={`${id}-${p.position}`}
              valore={scelti[i] === undefined ? IGNOTO : String(scelti[i] ?? "")}
              voci={
                scelti[i] === undefined
                  ? [{ valore: IGNOTO, l: maiuscola(t("gear.places.confirm")) }, ...voci]
                  : voci
              }
              onValore={(v) =>
                setScelti(scelti.map((x, j) => (j === i ? (v ? Number(v) : null) : x)))
              }
            />
          </CampoDelModulo>
        ))
      ) : (
        <CampoDelModulo id={id} etichetta={etichetta} largo>
          <PillolaScelta
            forma="risposta"
            fondo="vuoto"
            multipla
            etichetta={etichetta}
            formato={formato}
            opzioni={pagina.filters.map((f) => ({
              l: f.name,
              sel: scelti.includes(f.id),
              on: () =>
                setScelti(
                  scelti.includes(f.id) ? scelti.filter((x) => x !== f.id) : [...scelti, f.id],
                ),
            }))}
          />
        </CampoDelModulo>
      )}
    </Modulo>
  )
}

// the ring of the filters' share of the frames; without frames, none
function Anello({ setup }: { setup: Setup }) {
  const fette = setup.parts.flatMap((p) =>
    p.kind === "filter" &&
    p.frames > 0 &&
    p.ring_from !== null &&
    p.ring_to !== null &&
    p.passband !== null
      ? [{ nome: p.name, ring_from: p.ring_from, ring_to: p.ring_to, passband: p.passband }]
      : [],
  )
  if (fette.length === 0) return null
  return (
    <div className="al-attr__griglia-2">
      <span className="al-testo al-testo--piccolo al-testo--tenue">{t("gear.ring")}</span>
      <div
        className="al-attr__tondo-11 al-tondo al-attr__blocco-14 al-sfondo"
        role="img"
        aria-label={t("gear.ring.label", { nomi: fette.map((f) => f.nome).join(", ") })}
        style={{ "--sfondo": anello(fette, FILO) } as CSSProperties}
      >
        <span className="al-attr__tondo-12 al-fondo--carta al-tondo">
          <span className="al-testo al-testo--numero">{numero(fette.length)}</span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t(fette.length === 1 ? "kind.filter" : "ui.word.filters")}
          </span>
        </span>
      </div>
    </div>
  )
}
