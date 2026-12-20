import { Fragment, useState } from "react"
import { Link } from "react-router"

import type { components } from "./api/schema"
import { giornoDetto, useStato } from "./Scansiona"
import { Icona } from "./componenti/Icona"
import { gesto } from "./componenti/gesto"
import { type Chiave, numero, orario, t } from "./i18n"

/**
 * La ricevuta dell'ultima scansione (tavola `Menu` v139, Issue #20): nel menu dell'ingranaggio a
 * scansione ferma, chiusa; si apre qui. I totali del gesto, poi le cartelle una per una, e la
 * cartella ritirata detta come tale. I conti arrivano fatti da `last_scan`: qui si scrivono.
 */

// The last closed scan gesture, summed and folder by folder (`GET /pipeline/status`).
type Ultima = components["schemas"]["LastScanOut"]
// One folder's line of the receipt.
type Cartella = components["schemas"]["ScanTallyOut"]

// [T] Menu.dc.html `tot`: the receipt's rows in order; the strong ones are the board's
const TOTALI: readonly [Chiave, keyof Ultima, boolean][] = [
  ["settings.folders.foundTitle", "found", false],
  ["frame.scan.receipt.new", "new", true],
  ["frame.scan.receipt.unchanged", "unchanged", false],
  ["frame.scan.receipt.duplicates", "duplicates", false],
  ["frame.scan.receipt.missing", "missing", false],
  ["frame.scan.receipt.skipped", "skipped", false],
  ["frame.scan.receipt.errors", "not_read", true],
]

// [T] Menu.dc.html `cart`: a folder's counts in the board's order, the zeros left out
const CONTI: readonly [Chiave, keyof Cartella][] = [
  ["frame.scan.folder.duplicates", "duplicates"],
  ["frame.scan.folder.errors", "not_read"],
  ["frame.scan.folder.skipped", "skipped"],
  ["frame.scan.folder.missing", "missing"],
]

/** Cio' che una cartella ha dato: i nuovi (o nessuno), poi solo i conti che non sono zero. */
function rigaDi(c: Cartella): string {
  if (c.retired) return t("frame.scan.folder.retired")
  const nuovi =
    c.new === 0 ? t("frame.scan.new.none") : t("frame.scan.folder.new", { n: numero(c.new) })
  const altri = CONTI.filter(([, k]) => (c[k] as number) > 0).map(([chiave, k]) =>
    t(chiave, { n: numero(c[k] as number) }),
  )
  return [nuovi, ...altri].join(" · ") // glifo-ok: separatore della tavola
}

/** La ricevuta, chiusa finche' non la si apre; niente prima della prima scansione finita. */
export function RicevutaDellaScansione() {
  const ultima = useStato().data?.last_scan ?? null
  const [aperta, setAperta] = useState(false)
  if (!ultima) return null
  const quando = t("settings.scans.when", {
    giorno: giornoDetto(ultima.ended_at, ultima.ended_day),
    ora: orario(ultima.ended_at),
  })
  return (
    <div
      className="al-tessera al-tessera--a-sinistra al-tessera--fissa"
      role="group"
      aria-label={t("frame.scan.receipt.group")}
    >
      <a
        className="al-bottone al-bottone--testo al-bottone--riga"
        href="#"
        role="menuitem"
        aria-expanded={aperta}
        onClick={gesto(() => setAperta(!aperta))}
      >
        <span className="al-flessibile al-riducibile al-testo--una-riga">
          {t("frame.scan.receipt")}
        </span>
        <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">{quando}</span>
        <Icona nome={aperta ? "su" : "giu"} />
      </a>
      {aperta && (
        <>
          <dl className="al-c-menu__griglia-1" role="none">
            {TOTALI.map(([chiave, k, forte]) => (
              <Fragment key={k}>
                <dt className="al-testo al-testo--nota al-testo--tenue">{t(chiave)}</dt>
                <dd
                  className={
                    forte
                      ? "al-testo al-testo--nota al-c-menu__testo-5 al-testo--forte"
                      : "al-testo al-testo--nota al-c-menu__testo-5"
                  }
                >
                  {numero(ultima[k] as number)}
                </dd>
              </Fragment>
            ))}
          </dl>
          {ultima.folders.map((c) => (
            <div key={c.path} className="al-separato al-colonna al-spazio-1">
              <b
                className="al-testo al-testo--nota al-testo--forte al-testo--una-riga"
                title={c.path}
              >
                {c.path}
              </b>
              <span
                className={
                  c.retired ? "al-testo al-testo--nota al-testo--tenue" : "al-testo al-testo--nota"
                }
              >
                {rigaDi(c)}
              </span>
            </div>
          ))}
          <Link
            className="al-bottone al-bottone--testo"
            to="/impostazioni/scansioni"
            role="menuitem"
          >
            {t("frame.scan.receipt.all")}
          </Link>
        </>
      )}
    </div>
  )
}
