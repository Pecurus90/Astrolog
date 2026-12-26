import { useRef, useState } from "react"

import {
  type FileLetto,
  type Importato,
  useFileLetti,
  useImportaFile,
  useTogliFile,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Finestra } from "./componenti/Finestra"
import { gesto } from "./componenti/gesto"
import { giorno, numero, t } from "./i18n"
import { Sfoglia } from "./RicercaSfoglia"

/** The import window (board `Ricerca`, `I`): the files chosen, how each went, and those already in,
 *  each to be taken out. */
export function FinestraImporta({ onChiudi }: { onChiudi: () => void }) {
  const importa = useImportaFile()
  const file = useRef<HTMLInputElement>(null)
  return (
    <Finestra
      titolo={t("register.import.title")}
      sottotitolo={t("register.import.sub")}
      onChiudi={onChiudi}
    >
      <div className="al-ric__dettaglio">
        <input
          ref={file}
          type="file"
          multiple
          hidden
          aria-label={t("register.import.choose")}
          onChange={(e) => {
            const scelti = [...(e.target.files ?? [])]
            e.target.value = "" // the same file can be chosen again
            if (scelti.length > 0) importa.mutate(scelti)
          }}
        />
        <a
          href="#"
          role="button"
          aria-disabled={importa.isPending ? "true" : undefined}
          onClick={gesto(() => !importa.isPending && file.current?.click())}
          className="al-bottone al-bottone--contorno al-bottone--blocco"
        >
          {t(importa.isPending ? "register.import.reading" : "register.import.choose")}
        </a>
        <div aria-live="polite" className="al-colonna al-spazio-4">
          {importa.isError && <Avviso tipo="riga" titolo={t("register.import.failed")} />}
          {importa.data && <Esiti esiti={importa.data} />}
        </div>
        <dl className="al-ric__cit al-testo al-testo--testo">
          <dt>{t("register.import.moving")}</dt>
          <dd>{t("register.import.moving.what")}</dd>
          <dt>{t("register.import.stars")}</dt>
          <dd>{t("register.import.stars.what")}</dd>
        </dl>
        <span className="al-testo al-testo--nota al-testo--tenue">{t("register.import.once")}</span>
        <FileImportati />
      </div>
    </Finestra>
  )
}

// How each file went: the new, the known, the lines nobody could read with the first of them.
function Esiti({ esiti }: { esiti: readonly Importato[] }) {
  const righe = esiti.flatMap((e) => e.letto?.unread_lines ?? [])
  return (
    <div className="al-ric__blocco al-separato">
      <h3 className="al-testo al-testo--medio al-testo--forte">{t("register.import.done")}</h3>
      <table className="al-ric__tabella al-testo al-testo--piccolo">
        <tbody>
          {esiti.map((e, i) => (
            <tr key={i}>
              <td>{e.nome}</td>
              {e.letto === null ? (
                <td colSpan={3}>{t("register.import.refused")}</td>
              ) : (
                <>
                  <td>{t("register.import.new", { n: numero(e.letto.new) })}</td>
                  <td>
                    {e.letto.known > 0 && t("register.import.known", { n: numero(e.letto.known) })}
                  </td>
                  <td>
                    {e.letto.unread > 0 &&
                      t("register.import.unread", { n: numero(e.letto.unread) })}
                  </td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
      {righe.length > 0 && (
        <details className="al-testo al-testo--piccolo">
          <summary>{t("register.import.lines")}</summary>
          {righe.map((r, i) => (
            <code key={i} className="al-testo al-testo--nota al-esteso">
              {r}
            </code>
          ))}
        </details>
      )}
    </div>
  )
}

/** The files the register is made of; taking one out asks first. */
export function FileImportati() {
  const files = useFileLetti().data ?? []
  const togli = useTogliFile()
  const [scelto, setScelto] = useState<FileLetto | null>(null)
  if (files.length === 0) return null
  return (
    <div className="al-ric__blocco al-separato">
      <h3 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {t("register.files")}
      </h3>
      <Sfoglia righe={files}>
        {(visibili) => (
          <table className="al-ric__tabella al-testo al-testo--piccolo">
            <tbody>
              {visibili.map((f) => (
                <tr key={f.id}>
                  <td>{f.name}</td>
                  <td>{giorno(f.imported_at)}</td>
                  <td>{t("register.measures", { n: numero(f.measures) })}</td>
                  <td>
                    <a
                      href="#"
                      role="button"
                      aria-label={t("register.files.remove", { nome: f.name })}
                      onClick={gesto(() => setScelto(f))}
                    >
                      {t("action.remove")}
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Sfoglia>
      {scelto && (
        <div className="al-riga al-a-capo al-spazio-3" aria-live="polite">
          <span className="al-testo al-testo--piccolo al-flessibile">
            {t("register.files.sure", { nome: scelto.name })}
          </span>
          <a
            href="#"
            role="button"
            onClick={gesto(() => {
              togli.mutate(scelto.id)
              setScelto(null)
            })}
            className="al-bottone al-bottone--pericolo"
          >
            {t("action.remove")}
          </a>
          <a
            href="#"
            role="button"
            onClick={gesto(() => setScelto(null))}
            className="al-bottone al-bottone--testo"
          >
            {t("action.cancel")}
          </a>
        </div>
      )}
      {togli.isError && <Avviso tipo="riga" titolo={t("register.files.failed")} />}
    </div>
  )
}
