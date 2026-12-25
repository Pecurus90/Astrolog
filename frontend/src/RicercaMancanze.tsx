import {
  type ElencoIntero,
  type PianoRicerca,
  useScaricaElenco,
  useScaricaInMoto,
} from "./api/ricerca"
import { Avviso } from "./componenti/Avviso"
import { type Chiave, t } from "./i18n"
import { SCARICO_FALLITO, SCARICO_IN_MOTO_FALLITO } from "./RicercaDati"

/**
 * What one family of the Ricerca lacks tonight, and the way to it: a list to download, a filter, a
 * focal length. The other family keeps its plan (contract `ricerca.md`).
 */

// What each list says when it lacks.
const PAROLE: Record<ElencoIntero, Record<"manca" | "dove" | "filtro" | "quale", Chiave>> = {
  binaries: {
    manca: "research.list.missing",
    dove: "research.list.missing.why",
    filtro: "research.filterNeeded",
    quale: "research.filterNeeded.why",
  },
  exoplanets: {
    manca: "research.planets.missing",
    dove: "research.planets.missing.why",
    filtro: "research.planets.filterNeeded",
    quale: "research.planets.filterNeeded.why",
  },
  variables: {
    manca: "research.visit.missing",
    dove: "research.visit.missing.why",
    filtro: "research.filterNeeded",
    quale: "research.visit.filterNeeded.why",
  },
  campaigns: {
    manca: "research.campaign.missing",
    dove: "research.campaign.missing.why",
    filtro: "research.filterNeeded",
    quale: "research.campaign.filterNeeded.why",
  },
  supernovae: {
    manca: "research.supernova.missing",
    dove: "research.supernova.missing.why",
    filtro: "research.filterNeeded",
    quale: "research.supernova.filterNeeded.why",
  },
}
// How a download ends, in the service's own words.
type Fallito = keyof typeof SCARICO_FALLITO

/** A list of stars never downloaded, or no filter for them. */
export function MancaUnElenco({
  elenco,
  gap,
}: {
  elenco: ElencoIntero
  gap: NonNullable<PianoRicerca["campaign_gap"]>
}) {
  const scarica = useScaricaElenco(elenco)
  const p = PAROLE[elenco]
  if (gap === "no_key")
    return (
      <Avviso
        tipo="vuoto"
        titolo={t("research.campaign.key")}
        testo={t("research.campaign.key.why")}
        azione={t("research.campaign.key.where")}
        a="/impostazioni/servizi"
      />
    )
  if (gap === "no_list")
    return (
      <DaScaricare
        scarica={scarica}
        titolo={t(p.manca)}
        testo={t(p.dove)}
        azione={t(scarica.isPending ? "research.list.downloading" : "research.list.download")}
        falliti={SCARICO_FALLITO}
      />
    )
  return (
    <Avviso
      tipo="vuoto"
      titolo={t(p.filtro)}
      testo={t(gap === "waiting" ? "research.waiting.why" : p.quale)}
      azione={t("research.gear")}
      a="/attrezzatura"
    />
  )
}

/** The NEOs' and comets' half: never downloaded for this site, no filter, no focal length. */
export function MancanoInMoto({
  gap,
  sito,
}: {
  gap: NonNullable<PianoRicerca["moving_gap"]>
  sito: number
}) {
  const scarica = useScaricaInMoto(sito)
  if (gap === "no_list")
    return (
      <DaScaricare
        scarica={scarica}
        titolo={t("research.moving.missing")}
        testo={t("research.moving.missing.why")}
        azione={t(scarica.isPending ? "research.moving.downloading" : "research.moving.download")}
        falliti={SCARICO_IN_MOTO_FALLITO}
      />
    )
  return (
    <Avviso
      tipo="vuoto"
      titolo={t(gap === "no_field" ? "research.moving.noField" : "research.moving.noFilter")}
      azione={t("research.gear")}
      a="/attrezzatura"
    />
  )
}

// A list never downloaded: the button, what it is doing and how it went.
function DaScaricare({
  scarica,
  falliti,
  ...parole
}: {
  scarica: {
    isPending: boolean
    isError: boolean
    data?: { status: Fallito | "ok" | null } | undefined
    mutate: () => void
  }
  falliti: Record<Fallito, Chiave>
  titolo: string
  testo: string
  azione: string
}) {
  const esito = scarica.data?.status
  const fallito = scarica.isError ? "unreachable" : esito && esito !== "ok" ? esito : null
  return (
    <>
      <Avviso
        tipo="vuoto"
        {...parole}
        onAzione={() => {
          if (!scarica.isPending) scarica.mutate()
        }}
      />
      {fallito && !scarica.isPending && (
        <Avviso tipo="riga" segno="!" titolo={t(falliti[fallito])} />
      )}
    </>
  )
}
