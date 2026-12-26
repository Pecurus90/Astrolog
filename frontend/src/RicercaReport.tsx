import { type CSSProperties, type ReactNode, useEffect, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { useSearchParams } from "react-router"

import { type Modello, type Report, useModello, usePeriodi, useReport } from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Finestra } from "./componenti/Finestra"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { scarica } from "./componenti/scarica"
import { notte, numero, t } from "./i18n"
import { Attesa } from "./RicercaMisure"
import {
  CARATTERI,
  daBase64,
  daSapere,
  frase,
  giornoDetto,
  inBase64,
  modelloLetto,
  nomeDellaStazione,
  righeDegliOggetti,
  righeDellaQualita,
  righeDelleStazioni,
  TESTE,
} from "./RicercaReportDati"
import { useModelloVivo } from "./RicercaReportModello"

// From a night to another.
interface Notti {
  dal: string
  al: string
}

/** The card **Report del periodo** (board `Ricerca`, `stat`): from a night to another, and its window.
 *  The dates of an open report live in the address (`?dal=`, `?al=`). */
export function IlReport({ stazione }: { stazione: string | null }) {
  const [indirizzo, cambia] = useSearchParams()
  const [dal, al] = [giornoDetto(indirizzo.get("dal")), giornoDetto(indirizzo.get("al"))]
  const vai = (date: Notti | null) =>
    cambia(
      (p) => {
        for (const k of ["dal", "al"] as const) {
          if (date) p.set(k, date[k])
          else p.delete(k)
        }
        return p
      },
      { replace: true },
    )
  return (
    <Carta colonne={12} gap="s-4" etichetta={t("research.report")}>
      <span className="al-colonna al-spazio-1">
        <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.report")}</h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("research.report.what")}
        </span>
      </span>
      <Periodo apri={vai} />
      {dal && al && (
        <FinestraReport stazione={stazione} dal={dal} al={al} onChiudi={() => vai(null)} />
      )}
    </Carta>
  )
}

// A period ready, or two dates: last month at first.
function Periodo({ apri }: { apri: (date: Notti) => void }) {
  const periodi = usePeriodi().data ?? []
  const [scritto, setScritto] = useState<Notti | null>(null)
  const scelto = scritto ?? { dal: periodi[0]?.first ?? "", al: periodi[0]?.last ?? "" }
  const buono = scelto.dal !== "" && scelto.dal <= scelto.al
  return (
    <div className="al-riga al-a-capo al-spazio-4 al-testo al-testo--testo">
      <PillolaScelta
        misura="piccola"
        fondo="carta2"
        etichetta={t("research.report.period")}
        opzioni={periodi.map((p) => ({
          l: t(`research.report.period.${p.name}`),
          sel: p.first === scelto.dal && p.last === scelto.al,
          on: () => setScritto({ dal: p.first, al: p.last }),
        }))}
      />
      {(["dal", "al"] as const).map((k) => (
        <label key={k} className="al-riga al-spazio-2">
          {t(`research.report.${k}`)}
          <input
            type="date"
            value={scelto[k]}
            onChange={(e) => setScritto({ ...scelto, [k]: e.target.value })}
            className="al-campo"
          />
        </label>
      ))}
      <button
        type="button"
        aria-haspopup="dialog"
        aria-disabled={buono ? undefined : "true"}
        onClick={() => buono && apri(scelto)}
        className="al-bottone al-bottone--pieno"
      >
        {t("research.report.open")}
      </button>
    </div>
  )
}

// The report with its look, as it will be printed.
function FinestraReport({
  stazione,
  dal,
  al,
  onChiudi,
}: {
  stazione: string | null
  dal: string
  al: string
  onChiudi: () => void
}) {
  const letto = useReport(stazione, dal, al)
  const salvato = useModello()
  return (
    <Finestra
      titolo={t("research.report.title")}
      sottotitolo={`${notte(dal)} \u2013 ${notte(al)}`}
      larghezza="larga"
      onChiudi={onChiudi}
    >
      {letto.data && salvato.data ? (
        <Aperto r={letto.data} salvato={salvato.data} />
      ) : (
        <Attesa
          fallita={letto.isError || salvato.isError}
          riprova={() => {
            void letto.refetch()
            void salvato.refetch()
          }}
        />
      )}
    </Finestra>
  )
}

// The fields of the look, the report under them, and its copy for the paper.
function Aperto({ r, salvato }: { r: Report; salvato: Modello }) {
  const { m, mancato, cambia, salva } = useModelloVivo(salvato)
  const [illeggibile, setIlleggibile] = useState(false)
  const importa = async (file: File) => {
    const letto = modelloLetto(await file.text())
    setIlleggibile(letto === null)
    if (letto) cambia(letto, true)
  }
  const foglio = <Foglio r={r} m={m} />
  return (
    <div className="al-ric__dettaglio">
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <span className="al-riga al-a-capo al-spazio-4 al-testo al-testo--testo">
          <input
            value={m.title}
            maxLength={120}
            aria-label={t("research.report.owner")}
            placeholder={t("research.report.owner")}
            onChange={(e) => cambia({ title: e.target.value })}
            onBlur={salva}
            className="al-campo"
          />
          {(["heading", "accent"] as const).map((k) => (
            <label key={k} className="al-riga al-spazio-2">
              {t(`research.report.${k}`)}
              <input
                type="color"
                value={m[k]}
                onChange={(e) => cambia({ [k]: e.target.value })}
                onBlur={salva}
                className="al-campo al-campo--stretto"
              />
            </label>
          ))}
          <label className="al-riga al-spazio-2">
            {t("research.report.letters")}
            <select
              value={m.letters}
              onChange={(e) => cambia({ letters: e.target.value as Modello["letters"] }, true)}
              className="al-tendina"
            >
              {Object.entries(CARATTERI).map(([k, { l }]) => (
                <option key={k} value={k}>
                  {t(l)}
                </option>
              ))}
            </select>
          </label>
        </span>
        <span className="al-riga al-a-capo al-spazio-3">
          <Scegli
            l={t(m.logo ? "research.report.logo.change" : "research.report.logo")}
            tipi="image/png,image/jpeg"
            on={async (f) => cambia({ logo: await inBase64(f) }, true)}
          />
          {m.logo && (
            <Tasto l={t("research.report.logo.remove")} on={() => cambia({ logo: null }, true)} />
          )}
          <Scegli l={t("research.report.import")} tipi="application/json,.json" on={importa} />
          <Tasto
            l={t("research.report.save")}
            veste="contorno"
            on={() =>
              scarica(
                "astrolog-report.json",
                new Blob([JSON.stringify(m, null, 2)], { type: "application/json" }),
              )
            }
          />
          <Tasto
            l={t("research.report.print")}
            veste="pieno"
            on={() => stampa(`${t("research.report.title")} ${r.first} ${r.last}`)}
          />
        </span>
      </div>
      {illeggibile && <Avviso tipo="riga" titolo={t("research.report.import.failed")} />}
      {mancato && <Avviso tipo="riga" titolo={t(`research.report.${mancato}`)} />}
      {foglio}
      {createPortal(<div className="al-stampa">{foglio}</div>, document.body)}
    </div>
  )
}

// The browser's print window, which saves to PDF: the page's title names the file.
function stampa(nome: string): void {
  const prima = document.title
  if (prima !== nome) {
    document.title = nome
    window.addEventListener("afterprint", () => (document.title = prima), { once: true })
  }
  window.print()
}

// A button of the window.
function Tasto({
  l,
  on,
  veste = "testo",
}: {
  l: string
  on: () => void
  veste?: "testo" | "contorno" | "pieno"
}) {
  const vesti = {
    testo: "al-bottone al-bottone--testo",
    contorno: "al-bottone al-bottone--contorno",
    pieno: "al-bottone al-bottone--pieno",
  }
  return (
    <button type="button" onClick={on} className={vesti[veste]}>
      {l}
    </button>
  )
}

// A button that asks for a file.
function Scegli({ l, tipi, on }: { l: string; tipi: string; on: (f: File) => Promise<void> }) {
  const campo = useRef<HTMLInputElement>(null)
  return (
    <>
      <Tasto l={l} on={() => campo.current?.click()} />
      <input
        ref={campo}
        type="file"
        accept={tipi}
        aria-label={l}
        hidden
        className="al-solo-voce"
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) void on(file)
          e.target.value = ""
        }}
      />
    </>
  )
}

// The page: who it is of, what was measured, the tables, what is worth knowing. Always light.
function Foglio({ r, m }: { r: Report; m: Modello }) {
  const logo = useLogo(m.logo)
  const note = daSapere(r)
  return (
    <div
      className="al-carattere"
      data-modo="chiaro"
      style={{ "--carattere": CARATTERI[m.letters].famiglia } as CSSProperties}
    >
      <Carta etichetta={t("research.report.preview")} padding="s-7" gap="s-5">
        <div className="al-riga al-tra al-spazio-4">
          <span className="al-colonna al-spazio-1">
            <b
              className="al-testo al-testo--titolo-grande al-testo--forte al-colore"
              style={{ "--colore": m.heading } as CSSProperties}
            >
              {m.title || t("research.report.title")}
            </b>
            <span className="al-testo al-testo--testo">
              {[
                `${notte(r.first)} \u2013 ${notte(r.last)}`,
                ...r.stations.map(nomeDellaStazione),
              ].join(" \u00b7 ")}
            </span>
          </span>
          {logo && <img src={logo} alt="" className="al-ric__logo" />}
        </div>
        <span
          className="al-barra al-sfondo"
          aria-hidden="true"
          style={{ "--sfondo": m.accent } as CSSProperties}
        />
        <span className="al-testo al-testo--medio">{frase(r.total)}</span>
        <Parte t={t("research.report.stations")} colore={m.heading}>
          <Tabella teste={TESTE.stazioni} righe={righeDelleStazioni(r)} />
        </Parte>
        <Parte t={t("research.report.quality")} colore={m.heading}>
          <Tabella teste={TESTE.qualita} righe={righeDellaQualita(r)} />
        </Parte>
        <Parte t={t("research.report.objects")} colore={m.heading}>
          <Tabella teste={TESTE.oggetti} righe={righeDegliOggetti(r)} />
        </Parte>
        {note.length > 0 && (
          <Parte t={t("research.report.notes")} colore={m.heading}>
            {note.map((n) => (
              <span key={n} className="al-testo al-testo--testo">
                {n}
              </span>
            ))}
          </Parte>
        )}
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("research.report.sources")}
        </span>
      </Carta>
    </div>
  )
}

// The address of a logo kept as text: the page shows no picture written inside itself.
function useLogo(testo: string | null | undefined): string | null {
  const [indirizzo, setIndirizzo] = useState<string | null>(null)
  useEffect(() => {
    if (!testo) return
    const figura = daBase64(testo)
    if (!figura) return
    const nuovo = URL.createObjectURL(figura)
    setIndirizzo(nuovo)
    return () => {
      URL.revokeObjectURL(nuovo)
      setIndirizzo(null)
    }
  }, [testo])
  return indirizzo
}

// A part of the page with its title; none when there is nothing under it.
function Parte({
  t: titolo,
  colore,
  children,
}: {
  t: string
  colore: string
  children: ReactNode
}) {
  return (
    <div className="al-colonna al-spazio-3">
      <h3
        className="al-testo al-testo--grande al-testo--forte al-colore"
        style={{ "--colore": colore } as CSSProperties}
      >
        {titolo}
      </h3>
      {children}
    </div>
  )
}

// A table of the page.
function Tabella({
  teste,
  righe,
}: {
  teste: readonly Parameters<typeof t>[0][]
  righe: readonly (string | number)[][]
}) {
  if (righe.length === 0)
    return (
      <span className="al-testo al-testo--testo al-testo--tenue">{t("research.report.none")}</span>
    )
  return (
    <table className="al-ric__tabella al-testo al-testo--piccolo">
      <thead>
        <tr>
          {teste.map((h) => (
            <th key={h} scope="col">
              {t(h)}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {righe.map((celle, i) => (
          <tr key={i}>
            {celle.map((c, k) => (
              <td key={k}>{typeof c === "number" ? numero(c) : c}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
