import { type PianoRicerca, useScaricaElenco, useScaricaInMoto } from "./api/ricerca"
import { Avviso } from "./componenti/Avviso"
import { type Chiave, t } from "./i18n"
import { SCARICO_FALLITO, SCARICO_IN_MOTO_FALLITO } from "./RicercaDati"

/**
 * What one family of the Ricerca lacks tonight, and the way to it: a list to download, a filter, a
 * focal length. The other family keeps its plan (contract `ricerca.md`).
 */

// How a download ends, in the service's own words.
type Fallito = keyof typeof SCARICO_FALLITO

/** The binaries' half: no list, or no filter for photometry. */
export function MancanoLeBinarie({ gap }: { gap: NonNullable<PianoRicerca["gap"]> }) {
  const scarica = useScaricaElenco()
  if (gap === "no_list")
    return (
      <DaScaricare
        scarica={scarica}
        titolo={t("research.list.missing")}
        testo={t("research.list.missing.why")}
        azione={t(scarica.isPending ? "research.list.downloading" : "research.list.download")}
        falliti={SCARICO_FALLITO}
      />
    )
  return (
    <Avviso
      tipo="vuoto"
      titolo={t("research.filterNeeded")}
      testo={t(gap === "waiting" ? "research.waiting.why" : "research.filterNeeded.why")}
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
