import type { CSSProperties } from "react"

import { type Anteprima, FotoParti, FotoTasti, colonneFoto } from "./ArchivioAnteprime"
import { PillolaFinito } from "./ArchivioProgetto"
import { Carta } from "./componenti/Carta"
import { BarraFiltri } from "./componenti/BarraFiltri"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { type Fuori, type Pezzi, type Riga, pezzi, pezziFuori } from "./ArchivioDati"
import { t } from "./i18n"
import { filtri } from "./NottiDati"

// One archive card or list row as drawn: its texts, filter bar, photo places, finished label.
interface Mostrata {
  chiave: string
  p: Pezzi
  /** La riga con un progetto finito (tavola v83); i frame senza oggetto non ne hanno. */
  fine?: Riga["finished"]
  barra: ReturnType<typeof filtri>
  /** I posti della foto dall'API: uno per produzione, uno per un mosaico; nessuno per i frame
   *  senza oggetto, che hanno il riquadro ma non una riga a cui legare la foto. */
  anteprime: Anteprima[]
  onApri?: () => void
}

// Archive cards to show: the frames without object first when any, then one per row.
function mostrate(righe: Riga[], fuori: Fuori | null, onApri: (k: string) => void): Mostrata[] {
  const prima: Mostrata[] = fuori
    ? [{ chiave: "__fuori__", p: pezziFuori(fuori), barra: filtri(fuori), anteprime: [] }]
    : []
  return prima.concat(
    righe.map((r) => ({
      chiave: r.key,
      p: pezzi(r),
      fine: r.finished,
      barra: filtri(r),
      anteprime: r.previews,
      onApri: () => onApri(r.key),
    })),
  )
}

/** The card's inside under its link: the 3:2 photo (or the name until a photo), its tag, then
 *  name, kind, hours, frames and filters (board v139, `carte`). */
function Dentro({ m, colonne }: { m: Mostrata; colonne: number }) {
  const senzaFoto = m.anteprime.every((a) => a.at === null)
  return (
    <>
      <span className="al-arch__riga-7">
        <span
          aria-hidden="true"
          className="al-arch__foto-griglia al-arch__blocco-1"
          style={{ "--arch-grid-template-columns": colonneFoto(colonne) } as CSSProperties}
        >
          {m.anteprime.length ? (
            <FotoParti anteprime={m.anteprime} />
          ) : (
            <span className="al-arch__foto-parte al-arch__blocco-2" />
          )}
        </span>
        {senzaFoto && (
          <span className="al-arch__blocco-7 al-testo al-testo--titolo al-testo--leggero al-testo--tenue">
            {m.p.nome}
          </span>
        )}
        {m.p.tag && <Pillola esito="neutra" classe="al-arch__strato-2" testo={m.p.tag} />}
      </span>
      <span className="al-colonna al-spazio-3 al-arch__carta-testo">
        <span className="al-comune__colonna-1">
          <b className="al-arch__blocco-8 al-testo al-testo--medio al-testo--forte">{m.p.nome}</b>
          <span className="al-comune__blocco-3 al-testo al-testo--nota al-testo--tenue">
            {m.p.sub || m.p.comune}
          </span>
        </span>
        <span className="al-riga al-riga--base al-a-capo al-spazio-3">
          <span className="al-testo al-testo--titolo al-testo--leggero al-testo--compatto">
            {m.p.ore}
          </span>
          <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
            {m.p.fr}
          </span>
        </span>
        <BarraFiltri filtri={m.barra} testo={m.p.filT} />
      </span>
    </>
  )
}

// what both archive views read: the rows, what is left out, the format, the way to open a row
interface VistaDellArchivio {
  righe: Riga[]
  fuori: Fuori | null
  formato: Formato
  onApri: (chiave: string) => void
}

/** La vista a carte (tavola v139): anteprima 3:2 col nome finche' non c'e' una foto, il segno
 *  delle produzioni o del mosaico, ore, frame e la barra dei filtri. */
export function CarteArchivio({ righe, fuori, formato, onApri }: VistaDellArchivio) {
  return (
    <div className="al-arch__centro-1">
      {mostrate(righe, fuori, onApri).map((m, j) => {
        // fino a tre per riga, oltre su due righe (tavola, `pCols`)
        const parti = Math.max(1, m.anteprime.length)
        const colonne = parti <= 3 ? parti : Math.ceil(parti / 2)
        return (
          <Carta
            key={m.chiave}
            formato={formato}
            etichetta={m.p.nome}
            colonne="auto"
            ritardo={Math.min(8, j) * 60}
            padding={0}
            gap={0}
          >
            <div className="al-arch__carta-corpo">
              {m.onApri ? (
                <a
                  className="al-colonna al-riducibile"
                  href="#"
                  onClick={gesto(m.onApri)}
                  aria-haspopup="dialog"
                  aria-label={m.p.aria}
                >
                  <Dentro m={m} colonne={colonne} />
                </a>
              ) : (
                <div className="al-colonna al-riducibile" role="group" aria-label={m.p.aria}>
                  <Dentro m={m} colonne={colonne} />
                </div>
              )}
              {m.fine && <PillolaFinito fine={m.fine} nome={m.p.nome} formato={formato} />}
              {m.anteprime.length > 0 && (
                <FotoTasti
                  anteprime={m.anteprime}
                  nome={m.p.nome}
                  colonne={colonne}
                  formato={formato}
                />
              )}
            </div>
          </Carta>
        )
      })}
    </div>
  )
}

/** La vista a elenco (tavola v139): il nome apre la finestra e si stende su tutta la riga. */
export function ElencoArchivio({ righe, fuori, formato, onApri }: VistaDellArchivio) {
  const desk = formato !== "telefono"
  return (
    <Carta
      formato={formato}
      etichetta={t("archive.view.list")}
      colonne={12}
      ritardo={60}
      padding={desk ? "var(--s-5) var(--s-5) var(--s-3)" : "var(--s-3) var(--s-2)"}
      gap="var(--s-1)"
    >
      {desk && (
        <div
          className="al-arch__centro-2 al-testo al-testo--nota al-testo--tenue al-arch__elenco-righe"
          aria-hidden="true"
        >
          <span>{t("ui.word.object")}</span>
          <span>{t("archive.list.kind")}</span>
          <span>{t("ui.word.integration")}</span>
          <span>{t("ui.word.filters")}</span>
          <span>{t("ui.word.productions")}</span>
          <span />
        </div>
      )}
      {mostrate(righe, fuori, onApri).map((m) => (
        <div
          key={m.chiave}
          className="al-arch__centro-3 al-separato al-separato--riga al-arch__elenco-righe al-arch__riga"
        >
          <span className="al-comune__colonna-1">
            {m.onApri ? (
              <a
                className="al-esteso"
                href="#"
                onClick={gesto(m.onApri)}
                aria-haspopup="dialog"
                aria-label={m.p.aria}
              >
                <b className="al-testo al-testo--testo al-testo--forte al-testo--una-riga">
                  {m.p.nome}
                </b>
              </a>
            ) : (
              <b className="al-testo al-testo--testo al-testo--forte al-testo--una-riga">
                {m.p.nome}
              </b>
            )}
            <span className="al-comune__blocco-3 al-testo al-testo--nota al-testo--tenue">
              {m.p.comune}
            </span>
            {m.fine && <PillolaFinito fine={m.fine} nome={m.p.nome} formato={formato} elenco />}
          </span>
          <span className="al-arch__blocco-11 al-puntini al-testo al-testo--piccolo al-testo--tenue al-arch__solo-desk">
            {m.p.sub}
          </span>
          <span className="al-colonna al-arch__elenco-ore">
            <span className="al-testo al-testo--medio al-testo--di-fila">{m.p.ore}</span>
            <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
              {m.p.fr}
            </span>
          </span>
          <span className="al-arch__blocco-12 al-arch__solo-desk">
            <BarraFiltri filtri={m.barra} testo={m.p.filT} />
          </span>
          <span className="al-testo al-testo--piccolo al-testo--di-fila al-arch__solo-desk">
            {m.p.prod}
          </span>
          <span
            className="al-arch__blocco-13 al-testo al-testo--piccolo al-arch__solo-desk"
            aria-hidden="true"
          >
            {m.onApri ? String.fromCharCode(0x2197) : ""}
          </span>
        </div>
      ))}
    </Carta>
  )
}
