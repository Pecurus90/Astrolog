import { useQuery } from "@tanstack/react-query"
import { useEffect, useState } from "react"

import { Avviso, type ContenutoAvviso } from "./componenti/Avviso"
import { Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { CampoAvvio, Comando, Gruppo, Segno } from "./PrimoAvvioCornice"
import { api } from "./api/client"
import type { ProbeOut as Probe } from "./api/tipi"
import {
  esitoDelloSpostamento,
  percorsoDellaSonda,
  type Sovrapposizione,
  sovrapposizioneDi,
  useCartelle,
} from "./cartelle"
import { numero, t } from "./i18n"
import { usePienoDelPasso } from "./pienoDelPasso"
import { useRadiceDati } from "./radiceDati"

// The folder hook shared with Impostazioni, as the first run's folders step uses it.
type Cartelle = ReturnType<typeof useCartelle>

/** How many FITS the probe saw, or its floor when the count stopped at its time limit. */
function quanti(v: Probe): string {
  const n = numero(v.fits_count ?? 0)
  return v.complete === false
    ? t("wizard.folders.atLeast.short", { n })
    : t("unit.fitsFiles", { n })
}

/** The probe's outcome (tavola `EC`): found, partial count, unreachable, the files of a registered
 *  folder that moved here; a refused registration says why. An overlap is drawn apart (`SOVRA`).
 *  The command that registers sits in it. */
function esitoDellaSonda(
  c: Cartelle,
  onAggiunta: (v: Probe) => void,
  onSpostata: () => void,
): ContenutoAvviso | null {
  if (c.rotto === "registrata")
    return {
      segno: "!",
      titolo: t("folders.move.foundTitle"),
      testo: t("settings.folders.already", { percorso: percorsoDellaSonda(c) }),
    }
  if (c.rotto)
    return {
      segno: "!",
      titolo: t(c.rotto === "guarda" ? "settings.folders.lookFailed" : "wizard.folders.failed"),
    }
  const v = c.vista
  if (!v) return null
  if (!v.reachable)
    return {
      segno: "!",
      titolo: t("settings.folders.unreachableTitle"),
      testo: t("settings.folders.unreachableHelp"),
    }
  const spostamento = esitoDelloSpostamento(c, (ok) => ok && onSpostata())
  if (spostamento) return spostamento
  const parziale = v.complete === false
  return {
    segno: "\u2713",
    titolo: t(parziale ? "settings.folders.atLeastTitle" : "settings.folders.foundTitle"),
    testo: parziale
      ? t("settings.folders.atLeast", { n: numero(v.fits_count ?? 0) })
      : t("settings.folders.found.where", { file: quanti(v), percorso: percorsoDellaSonda(c) }),
    azione: t("action.addFolder"),
    // one registration: a second click would come back 409 on a write that went through
    onAzione: () => {
      if (!c.inCorso) void c.aggiungi().then((ok) => ok && onAggiunta(v))
    },
  }
}

/** The NAS's folders under the data root (tavola `V.nas`): where you are, Seleziona la cartella,
 *  up, back to the data root, the subfolders with Apri. Where you are is what was clicked, not
 *  the answer still on its way: falling back to it, Seleziona would register the folder before. */
function Sfoglia({
  radice,
  qui,
  setQui,
  pende,
  verifica,
  onSeleziona,
  onCaduto,
}: {
  radice: string
  /** Where you are; `undefined` is the data root. Held by the step: a list that fails below
   *  the root keeps the way back in its notice. */
  qui: string | undefined
  setQui: (dove: string | undefined) => void
  pende: boolean
  verifica: boolean
  onSeleziona: (dove: string) => void
  onCaduto: (caduto: boolean) => void
}) {
  const dove = qui ?? radice
  const sfoglia = useQuery({
    queryKey: ["browse", dove],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/folders/browse", {
        params: { query: qui === undefined ? {} : { path: qui } },
      })
      if (error) throw new Error(t("wizard.folders.browseFailedTitle"))
      return data
    },
    retry: false,
  })
  const caduto = sfoglia.isError
  useEffect(() => onCaduto(caduto), [caduto, onCaduto])
  if (caduto) return null
  const pronto = sfoglia.data?.path === dove
  const su = pronto ? sfoglia.data?.parent : null
  const sotto = pronto ? (sfoglia.data?.folders ?? []) : []
  return (
    <div className="al-avvio__colonna-18 al-interno">
      <span className="al-testo al-testo--medio al-testo--forte">{t("action.selectFolder")}</span>
      <div className="al-colonna al-spazio-1 al-riducibile">
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("settings.folders.nas.here")}
        </span>
        <span className="al-testo al-testo--testo">{dove}</span>
      </div>
      <div className="al-riga al-riga--estesa al-a-capo al-spazio-3">
        <Comando
          testo={t("action.selectFolder")}
          verso={pende ? "rovescio" : "pieno"}
          spento={!pronto}
          occupato={verifica ? t("state.checking") : undefined}
          onClick={() => onSeleziona(dove)}
        />
        <Comando
          testo={t("wizard.folders.up")}
          verso="rovescio"
          spento={!su}
          onClick={() => su && setQui(su)}
        />
        <Comando
          testo={t("wizard.folders.backToRoot")}
          verso="rovescio"
          spento={dove === radice}
          onClick={() => setQui(undefined)}
        />
      </div>
      <ul
        className="al-avvio__colonna-20 al-fondo--carta"
        aria-label={t("wizard.folders.subfolders")}
      >
        {sotto.map((d) => (
          <li key={d.path} className="al-avvio__riga-13">
            <span className="al-flessibile al-riducibile al-testo al-testo--testo">{d.name}</span>
            <Comando
              testo={t("wizard.folders.open")}
              verso="tenue"
              etichetta={t("wizard.folders.openOne", { nome: d.name })}
              onClick={() => setQui(d.path)}
            />
          </li>
        ))}
        {sfoglia.isSuccess && pronto && sotto.length === 0 && (
          <li className="al-avvio__blocco-8 al-testo al-testo--testo al-testo--tenue">
            {t("settings.folders.nas.none")}
          </li>
        )}
      </ul>
    </div>
  )
}

/** A folder over listed ones (tavola v139 `al-avvio__sovra`): the listed folders one per row,
 *  Sostituisci and Annulla when it holds them; none when it sits inside one. */
function Sovrapposta({ sovra, onAnnulla }: { sovra: Sovrapposizione; onAnnulla: () => void }) {
  return (
    <div role="status" aria-label={sovra.titolo} className="al-avvio__sovra al-tinta--testo al-interno">
      <span className="al-riga al-riga--in-alto al-spazio-3">
        <Pillola forma="segno" esito="avviso" segno="!" fondo="carta" />
        <span className="al-colonna al-spazio-1 al-riducibile">
          <b className="al-testo al-testo--testo al-testo--forte">{sovra.titolo}</b>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{sovra.testo}</span>
        </span>
      </span>
      <ul className="al-avvio__sovra-lista">
        {sovra.righe.map((r) => (
          <li key={r.percorso} className="al-avvio__sovra-riga al-testo al-testo--piccolo">
            <span className="al-riducibile al-testo al-testo--forte">{r.percorso}</span>
            {r.frame && <span className="al-tinta--tenue">{r.frame}</span>}
          </li>
        ))}
      </ul>
      {sovra.sostituisci && (
        <span className="al-avvio__sovra-azioni">
          <Comando testo={t("action.replace")} verso="pieno" onClick={sovra.sostituisci} />
          <Comando testo={t("action.cancel")} verso="testo" onClick={onAnnulla} />
        </span>
      )}
    </div>
  )
}

/**
 * The folders step (tavola v82 `Primo avvio`, `V.pc`, `V.nas`, `C`). **As many folders as you
 * want**: adding one does not close the first run, Fine does. Where the app has a data root (the
 * NAS in Docker) folders are chosen, since the path inside the container cannot be guessed; on
 * the computer the path is written. Looked at before registering: the probe counts without writing.
 */
export function WizardFolders({
  formato,
  onOffre,
}: {
  formato: Formato
  /** The step's own command is the full one (tavola `cmd`): Avanti steps down. */
  onOffre: (offre: boolean) => void
}) {
  const [path, setPath] = useState("")
  const [verifica, setVerifica] = useState(false)
  const [nasCaduto, setNasCaduto] = useState(false)
  const [qui, setQui] = useState<string | undefined>(undefined)
  // what the probe counted, per registered path: the database counts frames only after the scan
  const [contati, setContati] = useState<Record<string, string>>({})
  const cartelle = useCartelle("wizard.folders.failed")
  const radice = useRadiceDati()
  const nas = radice !== null
  const conPercorso = !nas || nasCaduto

  const guarda = async (quale: string) => {
    if (!quale.trim() || verifica) return
    setVerifica(true)
    await cartelle.guarda(quale.trim()).catch(() => undefined)
    setVerifica(false)
  }
  const aggiunta = (v: Probe) => {
    setPath("")
    setContati((c) => ({ ...c, [v.root_path]: quanti(v) }))
  }
  const vista = cartelle.vista
  const sovra = sovrapposizioneDi(cartelle, (ok) => ok && vista && aggiunta(vista))
  const esito = sovra ? null : esitoDellaSonda(cartelle, aggiunta, () => setPath(""))
  const pende = esito?.azione !== undefined || sovra?.sostituisci !== undefined
  const aggiunte = cartelle.elenco.data?.items ?? []
  // tavola `cmd`: Avanti is full only with folders added and nothing waiting to be added
  const fermo = aggiunte.length > 0 && !pende && (!conPercorso || !path.trim())
  usePienoDelPasso(onOffre, !fermo)

  return (
    <>
      {nas && nasCaduto && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="?"
          titolo={t("wizard.folders.browseFailedTitle")}
          testo={t("wizard.folders.browseFailed")}
          {...(qui === undefined
            ? {}
            : { azione: t("wizard.folders.backToRoot"), onAzione: () => setQui(undefined) })}
        />
      )}
      {conPercorso && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            void guarda(path)
          }}
        >
          <CampoAvvio
            id="pa-perc"
            etichetta={t("settings.folders.label")}
            valore={path}
            onScrivi={setPath}
            aiuto={nas ? t("wizard.folders.pathHelp") : ""}
            dopo={
              <Comando
                testo={t("action.check")}
                verso={pende ? "tenue" : "pieno"}
                spento={!path.trim()}
                occupato={verifica ? t("state.checking") : undefined}
                onClick={() => void guarda(path)}
              />
            }
          />
        </form>
      )}
      {nas && radice !== null && (
        <Sfoglia
          radice={radice}
          qui={qui}
          setQui={setQui}
          pende={pende}
          verifica={verifica}
          onSeleziona={(d) => void guarda(d)}
          onCaduto={setNasCaduto}
        />
      )}
      {sovra && (
        <Sovrapposta
          sovra={sovra}
          onAnnulla={() => {
            // the board empties the field too: Annulla starts the step over
            cartelle.dimentica()
            setPath("")
          }}
        />
      )}
      {esito && <Avviso tipo="blocco" formato={formato} {...esito} />}
      {aggiunte.length > 0 && (
        <Gruppo nome={t("wizard.folders.added")} separato>
          <ul className="al-comune__colonna-6">
            {aggiunte.map((c) => {
              const n =
                contati[c.root_path] ??
                (c.frames > 0 ? t("unit.fitsFiles", { n: numero(c.frames) }) : "")
              return (
                <li key={c.id} className="al-avvio__riga-14 al-interno">
                  <Segno tappa="fatto" />
                  <span className="al-colonna al-spazio-1 al-riducibile">
                    <span className="al-testo al-testo--testo al-imp-percorso">{c.root_path}</span>
                    {n && <span className="al-testo al-testo--piccolo al-testo--tenue">{n}</span>}
                  </span>
                </li>
              )
            })}
          </ul>
        </Gruppo>
      )}
    </>
  )
}
