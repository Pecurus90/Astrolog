import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import type { ContenutoAvviso } from "./componenti/Avviso"
import { api } from "./api/client"
import { codiceDi, motivo } from "./api/motivo"
import type { ProbeOut as Probe } from "./api/tipi"
import { type Chiave, numero, t } from "./i18n"

/** The NAS's folders under `dove` (the data root when `qui` is not given), one try: a failure is
 *  the page's to say, with its own words. */
export function useSfoglia(
  qui: string | undefined,
  dove: string,
  fallito: "settings.folders.lookFailed" | "wizard.folders.browseFailedTitle",
) {
  return useQuery({
    queryKey: ["browse", dove],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/folders/browse", {
        params: { query: qui === undefined ? {} : { path: qui } },
      })
      if (error) throw new Error(t(fallito))
      return data
    },
    retry: false,
  })
}

// text key for each reason the backend refuses a path written
const RIFIUTI_PERCORSO: Record<string, Chiave> = {
  path_not_absolute: "folders.path.notAbsolute",
  path_invalid: "folders.path.invalid",
  path_device: "folders.path.invalid",
  path_admin_share: "folders.path.adminShare",
  path_outside_data_root: "folders.path.outside",
  path_is_system: "folders.path.system",
}

// text key for each reason the backend refuses moving a registered folder
export const RIFIUTI_SPOSTA: Record<string, Chiave> = {
  not_the_same_folder: "folders.move.notSame",
  folder_exists: "folders.move.exists",
  root_unreachable: "folders.move.unreachable",
}

/** La cartella registrata `id` ora sta in `percorso`. Torna il perche' del rifiuto, o niente. */
export async function sposta(id: number, percorso: string): Promise<Chiave | undefined> {
  const { error } = await api.POST("/api/v1/folders/{folder_id}/move", {
    params: { path: { folder_id: id } },
    body: { root_path: percorso },
  })
  return error ? motivo(error, RIFIUTI_SPOSTA, "folders.move.failed") : undefined
}

/** The folder the probe looked at, as the backend will register it (`root_path`), same on both
 *  pages: never the path as typed. */
export const percorsoDellaSonda = (c: ReturnType<typeof useCartelle>): string =>
  c.vista?.root_path ?? ""

/** What stops a folder, same on both pages: listed already, a path refused with its reason, a
 *  registration that failed (`nonAggiunta`), a place that does not answer. */
export function esitoDelRifiuto(
  c: ReturnType<typeof useCartelle>,
  nonAggiunta: Chiave,
): ContenutoAvviso | null {
  if (c.rotto === "registrata")
    return {
      segno: "!",
      titolo: t("folders.move.foundTitle"),
      testo: t("settings.folders.already", { percorso: percorsoDellaSonda(c) }),
    }
  if (c.rotto) return { segno: "!", titolo: t((c.rotto === "guarda" && c.perche) || nonAggiunta) }
  if (!c.vista || c.vista.reachable) return null
  return {
    segno: "!",
    titolo: t("settings.folders.unreachableTitle"),
    testo: t("settings.folders.unreachableHelp"),
  }
}

/** The probe's move notices, same on both pages: a refused move says why; a registered folder's
 *  files found here offer to move it. `fatto` hears whether it moved. */
export function esitoDelloSpostamento(
  c: ReturnType<typeof useCartelle>,
  fatto: (spostata: boolean) => void,
): ContenutoAvviso | null {
  if (c.nonSpostata) return { segno: "!", titolo: t(c.nonSpostata) }
  const da = c.vista?.moved_from
  if (!da) return null
  return {
    segno: "!",
    titolo: t("folders.move.foundTitle"),
    testo: t("folders.move.found", { percorso: da.root_path }),
    azione: t("settings.solver.adopt"),
    onAzione: () => {
      if (!c.inCorso) void c.spostaQui(da.id).then(fatto)
    },
  }
}

/** The overlap as the first run draws it (tavola v139 `SOVRA`): a name, a sentence, the listed
 *  folders one per row, and Sostituisci when the new folder holds them. */
export interface Sovrapposizione {
  titolo: string
  testo: string
  righe: { percorso: string; frame: string }[]
  /** Missing when the folder sits inside a listed one: nothing to replace. */
  sostituisci?: () => void
}

/** The overlap decision, one home for both pages: inside a listed folder (nothing to replace),
 *  or holding listed folders that one gesture replaces; `fatto` hears whether it was added. */
function sovrapposta(c: ReturnType<typeof useCartelle>, fatto: (aggiunta: boolean) => void) {
  const v = c.vista
  if (!v) return null
  // 0 is not "none": the database counts frames only after the scan
  const riga = (h: { root_path: string; frames: number }) => ({
    percorso: h.root_path,
    frame: h.frames > 0 ? numero(h.frames) : undefined,
  })
  if (v.inside) return { percorso: v.root_path, dentro: riga(v.inside), tenute: [] }
  const tenute = v.holds.map(riga)
  if (tenute.length === 0) return null
  const sostituisci = () => {
    if (!c.inCorso) void c.aggiungi(v.holds.map((h) => h.id)).then(fatto)
  }
  return { percorso: v.root_path, dentro: undefined, tenute, sostituisci }
}

/** One row of the overlap box: the folder and its frames, blank when not counted yet. */
const rigaDelRiquadro = (h: { percorso: string; frame: string | undefined }) => ({
  percorso: h.percorso,
  frame: h.frame ? t("unit.frames", { n: h.frame }) : "",
})

/** The probe's overlap for the first run, or nothing; `fatto` hears whether it was added. */
export function sovrapposizioneDi(
  c: ReturnType<typeof useCartelle>,
  fatto: (aggiunta: boolean) => void,
): Sovrapposizione | null {
  const s = c.rotto || !c.vista?.reachable ? null : sovrapposta(c, fatto)
  if (!s) return null
  if (s.dentro !== undefined)
    return {
      titolo: t("folders.inside.title"),
      testo: t("wizard.folders.inside", { percorso: s.percorso }),
      righe: [rigaDelRiquadro(s.dentro)],
    }
  const una = s.tenute.length === 1
  return {
    titolo: t(una ? "folders.holds.titleOne" : "folders.holds.title"),
    testo: t(una ? "wizard.folders.holds.one" : "wizard.folders.holds.many", {
      percorso: s.percorso,
    }),
    righe: s.tenute.map(rigaDelRiquadro),
    sostituisci: s.sostituisci,
  }
}

/** The probe's overlap notices, same on both pages: a folder inside a listed one is refused with
 *  it; one holding listed folders offers to replace them all. `fatto` hears whether it was added. */
export function esitoDellaSovrapposizione(
  c: ReturnType<typeof useCartelle>,
  fatto: (aggiunta: boolean) => void,
): ContenutoAvviso | null {
  const s = sovrapposta(c, fatto)
  if (!s) return null
  if (s.dentro !== undefined)
    return {
      segno: "!",
      titolo: t("folders.inside.title"),
      testo: t("folders.inside", { percorso: s.percorso, dentro: s.dentro.percorso }),
    }
  const una = s.tenute.length === 1
  const cartelle = s.tenute
    .map((h) =>
      h.frame ? t("folders.holds.item", { percorso: h.percorso, n: h.frame }) : h.percorso,
    )
    .join(", ")
  return {
    segno: "!",
    titolo: t(una ? "folders.holds.titleOne" : "folders.holds.title"),
    testo: t(una ? "folders.holds.one" : "folders.holds.many", { percorso: s.percorso, cartelle }),
    azione: t("action.replace"),
    onAzione: s.sostituisci,
  }
}

/**
 * Le cartelle che l'app legge: chiederle, guardarci dentro, registrarle.
 *
 * Sta in un modulo suo perche' lo fanno in due -- il primo avvio e la sezione Cartelle delle
 * Impostazioni -- e la sostanza e' la stessa. Scritta due volte, i **perche'** qui sotto
 * sarebbero rimasti in una casa sola, e chi tocca l'altra non li vedrebbe.
 *
 * - **Si guarda prima di registrare.** La sonda dice quanti FITS ci sono senza scrivere niente:
 *   e' cosi' che si capisce di aver puntato la cartella giusta, invece di scoprirlo a scansione
 *   finita. E una cartella che non si raggiunge **non si puo' nemmeno aggiungere**: offrire il
 *   tasto sarebbe un invito a sbagliare.
 * - **Si registra il percorso su cui si e' guardato**, non quello che torna dalla sonda: in DB
 *   finirebbe la stessa stringa -- `POST /folders` canonicalizza da se' -- ma cosi' la scrittura
 *   non dipende da un campo della risposta, che domani potrebbe sparire in silenzio.
 * - **Durante la registrazione il tasto e' bloccato**: un doppio clic manderebbe due richieste, e
 *   la seconda tornerebbe 409 -- cioe' un avviso di fallimento su una scrittura riuscita.
 * - **L'elenco arriva dall'API**, non da una lista tenuta qui: due verita' sulle stesse cartelle
 *   divergerebbero al primo errore di rete.
 * - **Una cartella spostata non si registra di nuovo**: se la sonda la riconosce, il tasto la
 *   sposta, e le risposte date sulle sue cartelle la seguono. Registrata di nuovo, ogni frame
 *   avrebbe due posti e le risposte resterebbero sul percorso vecchio.
 */
export function useCartelle(chiaveErrore: "wizard.folders.failed" | "settings.folders.failed") {
  const [vista, setVista] = useState<Probe>()
  const [scelto, setScelto] = useState("")
  const [rotto, setRotto] = useState<"guarda" | "aggiungi" | "registrata">()
  // why the path was refused, when the backend says it
  const [perche, setPerche] = useState<Chiave>()
  const [inCorso, setInCorso] = useState(false)
  const [nonSpostata, setNonSpostata] = useState<Chiave>()
  const cache = useQueryClient()

  const elenco = useQuery({
    queryKey: ["folders"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/folders")
      if (error) throw new Error(t(chiaveErrore))
      return data
    },
  })

  // the folders decide Da confermare's empty page (no folders, never read): its count goes too
  const rileggi = () => {
    void elenco.refetch()
    void cache.invalidateQueries({ queryKey: ["review"] })
  }

  const guarda = async (quale: string) => {
    const { data, error } = await api.POST("/api/v1/folders/probe", {
      body: { root_path: quale },
    })
    setRotto(error ? "guarda" : data.listed ? "registrata" : undefined)
    setPerche(error ? motivo(error, RIFIUTI_PERCORSO, "settings.folders.lookFailed") : undefined)
    setNonSpostata(undefined)
    setScelto(quale)
    setVista(data)
  }

  return {
    elenco,
    rileggi,
    vista,
    rotto,
    perche,
    inCorso,
    nonSpostata,
    guarda,
    /** Annulla: the probe's outcome goes, nothing is written. */
    dimentica: () => {
      setVista(undefined)
      setRotto(undefined)
      setNonSpostata(undefined)
    },
    /** True when registered. `sostituite`: the listed folders it holds, as the probe named them. */
    aggiungi: async (sostituite?: number[]): Promise<boolean> => {
      setInCorso(true)
      const { error } = await api.POST("/api/v1/folders", {
        body: sostituite ? { root_path: scelto, replaces: sostituite } : { root_path: scelto },
      })
      setInCorso(false)
      // 409 folder_exists: the path is already in the list, not a failure
      const codice = codiceDi(error)
      // 409 folder_contains: the folders inside changed since the probe; ask again with the new list
      if (codice === "folder_contains") {
        await guarda(scelto)
        return false
      }
      setRotto(!error ? undefined : codice === "folder_exists" ? "registrata" : "aggiungi")
      if (error) return false
      setVista(undefined)
      rileggi()
      return true
    },
    /** True when moved. */
    spostaQui: async (id: number): Promise<boolean> => {
      setInCorso(true)
      const perche = await sposta(id, scelto)
      setInCorso(false)
      setNonSpostata(perche)
      if (perche) return false
      setVista(undefined)
      rileggi()
      return true
    },
  }
}
