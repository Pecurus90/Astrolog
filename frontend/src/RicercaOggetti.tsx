import { useState } from "react"

import type { OggettoMisurato } from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { scarica } from "./componenti/scarica"
import { type Chiave, notte, numero, t } from "./i18n"
import {
  type Colonna,
  type Criteri,
  ESITO_DELLA_QUALITA,
  ESITO_DELLO_STATO,
  filtrati,
  inCsv,
  magnitudini,
  NESSUN_CRITERIO,
  type Ordine,
  ordinati,
  STATI,
  TIPI,
  secondi,
} from "./RicercaOggettiDati"
import { Registro } from "./RicercaRegistro"

// [T] rows shown at first, and at each "Mostra altri": two screens
export const RIGHE = 50

// The columns of the list, each a way to sort it.
const COLONNE: readonly { k: Colonna; l: Chiave }[] = [
  { k: "name", l: "register.col.name" },
  { k: "kind", l: "register.kind" },
  { k: "measures", l: "register.col.measures" },
  { k: "first", l: "register.col.first" },
  { k: "last", l: "register.col.last" },
  { k: "mag", l: "register.col.mag" },
  { k: "quality", l: "research.quality" },
  { k: "state", l: "register.state" },
]

/**
 * The tab **Oggetti** of Ricerca (board `Ricerca`, `ogg`): who was measured, how many times and
 * when, and what became of it. Station and open object live in the address (`?stazione=&oggetto=`).
 */
export function RicercaOggetti() {
  return (
    <Registro vuoto={{ titolo: t("register.none"), testo: t("register.none.why") }}>
      {({ oggetti, apri, importa }) => <Elenco oggetti={oggetti} apri={apri} importa={importa} />}
    </Registro>
  )
}

// The card of the list: how many, the search, the pills, the table and its export.
function Elenco({
  oggetti,
  apri,
  importa,
}: {
  oggetti: readonly OggettoMisurato[]
  apri: (id: number) => void
  importa: () => void
}) {
  const [criteri, setCriteri] = useState<Criteri>(NESSUN_CRITERIO)
  const [ordine, setOrdine] = useState<Ordine>({ colonna: "last", giu: true })
  const [righe, setRighe] = useState(RIGHE)
  const cerca = (c: Partial<Criteri>) => {
    setCriteri((prima) => ({ ...prima, ...c }))
    setRighe(RIGHE)
  }
  const visti = ordinati(filtrati(oggetti, criteri), ordine)
  const quanti = (c: Partial<Criteri>) =>
    numero(filtrati(oggetti, { ...NESSUN_CRITERIO, archiviati: criteri.archiviati, ...c }).length)
  return (
    <Carta padding="s-7" gap="s-5" etichetta={t("research.tab.objects")}>
      <div className="al-riga al-riga--in-basso al-a-capo al-tra al-spazio-5">
        <span className="al-riga al-riga--in-basso al-spazio-4" aria-live="polite">
          <span className="al-testo al-testo--numero-enorme">{numero(visti.length)}</span>
          <span className="al-testo al-testo--medio">
            {t(visti.length === 1 ? "register.count.one" : "register.count.many")}
          </span>
        </span>
        <span className="al-riga al-a-capo al-spazio-3">
          <input
            type="search"
            value={criteri.testo}
            onChange={(e) => cerca({ testo: e.target.value })}
            aria-label={t("archive.search")}
            placeholder={t("register.search.example")}
            className="al-campo al-campo--tondo al-arch__blocco-5"
          />
          <button type="button" onClick={importa} className="al-bottone al-bottone--pieno">
            {t("register.import")}
          </button>
        </span>
      </div>
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <PillolaScelta
          misura="piccola"
          fondo="carta2"
          etichetta={t("register.kind")}
          opzioni={[
            {
              l: t("register.kind.all"),
              c: quanti({}),
              sel: criteri.tipo === null,
              on: () => cerca({ tipo: null }),
            },
            ...TIPI.map((k) => ({
              l: t(`register.kind.${k}.many`),
              c: quanti({ tipo: k }),
              sel: criteri.tipo === k,
              on: () => cerca({ tipo: k }),
            })),
          ]}
        />
        <PillolaScelta
          misura="piccola"
          fondo="carta2"
          etichetta={t("register.state")}
          opzioni={[
            {
              l: t("register.state.all"),
              c: quanti({}),
              sel: criteri.stato === null,
              on: () => cerca({ stato: null }),
            },
            ...STATI.map((k) => ({
              l: t(`register.state.${k}.many`),
              c: quanti({ stato: k }),
              sel: criteri.stato === k,
              on: () => cerca({ stato: k }),
            })),
          ]}
        />
      </div>
      {oggetti.some((o) => o.marks.archived) && (
        <PillolaScelta
          forma="interruttore"
          etichetta={t("register.archived.show")}
          opzioni={[
            {
              l: t("register.archived.show"),
              titolo: t("register.archived.show"),
              sel: criteri.archiviati,
              on: () => cerca({ archiviati: !criteri.archiviati }),
            },
          ]}
        />
      )}
      {visti.length === 0 ? (
        <Avviso
          segno="?"
          titolo={t("archive.nothing")}
          azione={t("ui.filters.clear")}
          onAzione={() =>
            cerca({
              ...NESSUN_CRITERIO,
              archiviati: criteri.archiviati || oggetti.every((o) => o.marks.archived),
            })
          }
        />
      ) : (
        <>
          <Tabella oggetti={visti.slice(0, righe)} ordine={ordine} ordina={setOrdine} apri={apri} />
          <div className="al-riga al-a-capo al-spazio-3">
            {visti.length > righe && (
              <button
                type="button"
                onClick={() => setRighe(righe + RIGHE)}
                className="al-bottone al-bottone--contorno"
              >
                {t("archive.more", { n: numero(visti.slice(righe, righe + RIGHE).length) })}
              </button>
            )}
            <button
              type="button"
              onClick={() => scarica(t("register.csv.name"), inCsv(visti))}
              className="al-bottone al-bottone--contorno"
            >
              {t("register.csv")}
            </button>
          </div>
        </>
      )}
    </Carta>
  )
}

// The table: a click on a heading sorts by it, again the other way.
function Tabella({
  oggetti,
  ordine,
  ordina,
  apri,
}: {
  oggetti: readonly OggettoMisurato[]
  ordine: Ordine
  ordina: (o: Ordine) => void
  apri: (id: number) => void
}) {
  return (
    <table className="al-ric__tabella al-testo al-testo--piccolo">
      <thead>
        <tr>
          {COLONNE.map(({ k, l }) => {
            const suo = ordine.colonna === k
            return (
              <th
                key={k}
                scope="col"
                aria-sort={suo ? (ordine.giu ? "descending" : "ascending") : undefined}
              >
                <a href="#" onClick={gesto(() => ordina({ colonna: k, giu: suo && !ordine.giu }))}>
                  {t(l)}
                  {suo && <span aria-hidden="true">{ordine.giu ? " \u2193" : " \u2191"}</span>}
                </a>
              </th>
            )
          })}
        </tr>
      </thead>
      <tbody>
        {oggetti.map((o) => (
          <tr key={o.id}>
            <td>
              <a href="#" aria-haspopup="dialog" onClick={gesto(() => apri(o.id))}>
                <b>{o.name}</b>
              </a>
            </td>
            <td>{t(`register.kind.${o.kind}`)}</td>
            <td>{numero(o.measures)}</td>
            <td>{o.first_night && notte(o.first_night)}</td>
            <td>{o.last_night && notte(o.last_night)}</td>
            <td>{magnitudini(o)}</td>
            <td>
              {o.quality && (
                <Pillola
                  esito={ESITO_DELLA_QUALITA[o.quality.grade]}
                  testo={secondi(o.quality.rms)}
                  dimensione="piccola"
                />
              )}
            </td>
            <td>
              <Pillola
                esito={ESITO_DELLO_STATO[o.state]}
                testo={t(`register.state.${o.state}`)}
                dimensione="piccola"
              />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
