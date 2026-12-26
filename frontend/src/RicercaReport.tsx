import {
  type CSSProperties,
  type Dispatch,
  type ReactNode,
  type SetStateAction,
  useEffect,
  useRef,
  useState,
} from "react"
import { createPortal } from "react-dom"
import { useSearchParams } from "react-router"

import {
  type Modello,
  type Numero,
  type Report,
  useMesiMisurati,
  useModello,
  useNumero,
  usePeriodi,
  useReport,
  useScriviNumero,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Finestra } from "./componenti/Finestra"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { scarica } from "./componenti/scarica"
import { meseEAnno, notte, numero, t } from "./i18n"
import { Attesa } from "./RicercaMisure"
import {
  CARATTERI,
  daBase64,
  daSapere,
  giornoDetto,
  inBase64,
  modelloLetto,
  nomeDellaStazione,
  PARTI,
  righeDegliOggetti,
  righeDelleStazioni,
  TESTE,
} from "./RicercaReportDati"
import { useModelloVivo } from "./RicercaReportModello"
import { Lavoro, Numeri, Posto, Primo, QuantoPrecisi } from "./RicercaReportPagine"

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
      <Periodo stazione={stazione} apri={vai} />
      {dal && al && (
        <FinestraReport stazione={stazione} dal={dal} al={al} onChiudi={() => vai(null)} />
      )}
    </Carta>
  )
}

// A period ready, a month, or two dates: last month at first.
function Periodo({ stazione, apri }: { stazione: string | null; apri: (date: Notti) => void }) {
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
      <Mese stazione={stazione} scelto={scelto} scegli={setScritto} />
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

// One of the months measured in; nothing while there is none.
function Mese({
  stazione,
  scelto,
  scegli,
}: {
  stazione: string | null
  scelto: Notti
  scegli: (date: Notti) => void
}) {
  const mesi = useMesiMisurati(stazione).data ?? []
  if (mesi.length === 0) return null
  return (
    <select
      value={mesi.find((m) => m.first === scelto.dal && m.last === scelto.al)?.month ?? ""}
      onChange={(e) => {
        const mese = mesi.find((m) => m.month === e.target.value)
        if (mese) scegli({ dal: mese.first, al: mese.last })
      }}
      aria-label={t("research.report.month")}
      className="al-tendina"
    >
      <option value="">{t("research.report.month")}</option>
      {mesi.map((m) => (
        <option key={m.month} value={m.month}>
          {`${meseEAnno(m.month)} \u00b7 ${t("register.measures", { n: numero(m.measures) })}`}
        </option>
      ))}
    </select>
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
  const numero = useNumero(stazione, dal, al)
  const letto = useReport(stazione, dal, al, numero.data?.stars)
  const salvato = useModello()
  return (
    <Finestra
      titolo={t("research.report.title")}
      sottotitolo={`${notte(dal)} \u2013 ${notte(al)}`}
      larghezza="larga"
      onChiudi={onChiudi}
    >
      {letto.data && salvato.data && numero.data ? (
        <Aperto
          key={`${stazione}.${dal}.${al}`}
          r={letto.data}
          salvato={salvato.data}
          n={numero.data}
          stazione={stazione}
        />
      ) : (
        <Attesa
          fallita={letto.isError || salvato.isError || numero.isError}
          riprova={() => {
            void letto.refetch()
            void numero.refetch()
            void salvato.refetch()
          }}
        />
      )}
    </Finestra>
  )
}

// The fields of the look, the report under them, and its copy for the paper.
function Aperto({
  r,
  salvato,
  n,
  stazione,
}: {
  r: Report
  salvato: Modello
  n: Numero
  stazione: string | null
}) {
  const [scritte, setScritte] = useState<string | null>(null)
  const parole = scritte ?? n.words
  const { m, mancato, cambia, salva } = useModelloVivo(salvato)
  const [illeggibile, setIlleggibile] = useState(false)
  const importa = async (file: File) => {
    const letto = modelloLetto(await file.text())
    setIlleggibile(letto === null)
    if (letto) cambia(letto, true)
  }
  const foglio = <Foglio r={r} m={m} parole={parole} />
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
      <Contenuto
        r={r}
        n={n}
        stazione={stazione}
        tolte={m.hidden}
        togli={(hidden) => cambia({ hidden }, true)}
        scritte={scritte}
        scriviParole={setScritte}
      />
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
  nome,
  on,
  veste = "testo",
}: {
  l: string
  /** What it does, when its word does not say. */
  nome?: string
  on: () => void
  veste?: "testo" | "contorno" | "pieno"
}) {
  return (
    <button
      type="button"
      aria-label={nome}
      onClick={on}
      className={`al-bottone ${veste === "pieno" ? "al-bottone--pieno" : veste === "contorno" ? "al-bottone--contorno" : "al-bottone--testo"}`}
    >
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

// What goes in this report: its parts, the objects with a page, the words to who reads it.
function Contenuto({
  r,
  n,
  stazione,
  tolte,
  togli,
  scritte,
  scriviParole,
}: {
  r: Report
  n: Numero
  stazione: string | null
  tolte: Modello["hidden"]
  togli: (parti: Modello["hidden"]) => void
  /** What the user is writing; null: nothing not saved yet. */
  scritte: string | null
  scriviParole: Dispatch<SetStateAction<string | null>>
}) {
  const scrivi = useScriviNumero(stazione, r.first, r.last)
  // the choice just made, before its report comes; else those proposed
  const scelti = n.stars.filter((x) => r.objects.some((o) => o.name === x))
  const primi = scelti.length > 0 ? scelti : r.pages.stars.map((s) => s.name)
  const ultime = useRef(() => {})
  const parole = scritte ?? n.words
  // written: what is read again, from a backup or another device, shows
  const manda = (nuovo: Numero) =>
    scrivi.mutate(nuovo, {
      onSuccess: () => scriviParole((ora) => (ora === nuovo.words ? null : ora)),
    })
  const salva = () => {
    if (parole !== n.words) manda({ ...n, words: parole })
  }
  useEffect(() => {
    ultime.current = salva
  })
  // Esc takes the window away without a blur
  useEffect(() => () => ultime.current(), [])
  const metti = (nome: string) => {
    const stars = primi.includes(nome) ? primi.filter((x) => x !== nome) : [...primi, nome]
    manda({ words: parole, stars })
  }
  const altri = r.objects.map((o) => o.name).filter((x) => !primi.includes(x))
  return (
    <>
      <textarea
        rows={2}
        value={parole}
        maxLength={2000}
        onChange={(e) => scriviParole(e.target.value)}
        onBlur={salva}
        aria-label={t("research.report.words")}
        placeholder={t("research.report.words")}
        className="al-campo al-campo--piena"
      />
      <PillolaScelta
        misura="piccola"
        multipla
        etichetta={t("research.report.parts")}
        opzioni={PARTI.map((k) => ({
          l: t(`research.report.part.${k}`),
          sel: !tolte.includes(k),
          on: () => togli(tolte.includes(k) ? tolte.filter((x) => x !== k) : [...tolte, k]),
        }))}
      />
      {!tolte.includes("stars") && r.objects.length > 0 && (
        <div className="al-riga al-a-capo al-spazio-3 al-testo al-testo--testo">
          {t("research.report.part.stars")}
          {primi.map((nome) => (
            <Tasto
              key={nome}
              l={`${nome} \u00d7`}
              nome={t("research.report.star.remove", { nome })}
              on={() => primi.length > 1 && metti(nome)}
            />
          ))}
          {primi.length < 6 && altri.length > 0 && (
            <select
              value=""
              onChange={(e) => metti(e.target.value)}
              aria-label={t("research.report.star.add")}
              className="al-tendina"
            >
              <option value="">{t("research.report.star.add")}</option>
              {altri.map((x) => (
                <option key={x} value={x}>
                  {x}
                </option>
              ))}
            </select>
          )}
        </div>
      )}
      {scrivi.isError && <Avviso tipo="riga" titolo={t("research.report.fermo")} />}
    </>
  )
}

// The page: the cover, the parts asked for, where it all comes from. Always light, and drawn in the
// colours the user picked.
function Foglio({ r, m, parole }: { r: Report; m: Modello; parole: string }) {
  const parti: Record<(typeof PARTI)[number], ReactNode> = {
    activity: <Lavoro a={r.pages.activity} />,
    stars: r.pages.stars.map((p) => <Primo key={p.id} p={p} colore={m.heading} />),
    precision: r.pages.precision.dots.length > 0 && <QuantoPrecisi p={r.pages.precision} />,
    standing: r.pages.standing.world.length > 0 && <Posto p={r.pages.standing} />,
    stations: <Tabella teste={TESTE.stazioni} righe={righeDelleStazioni(r)} />,
    objects: <Tabella teste={TESTE.oggetti} righe={righeDegliOggetti(r)} />,
    notes: daSapere(r).map((n) => (
      <span key={n} className="al-testo al-testo--testo">
        {n}
      </span>
    )),
  }
  const vuota = r.total.measures === 0
  return (
    <div
      className="al-carattere"
      data-modo="chiaro"
      style={
        {
          "--carattere": CARATTERI[m.letters].famiglia,
          "--accento": m.heading,
          "--colore": m.heading,
        } as CSSProperties
      }
    >
      <Carta etichetta={t("research.report.preview")} padding="s-7" gap="s-6">
        <Copertina r={r} m={m} parole={parole} />
        {vuota ? (
          <span className="al-testo al-testo--testo al-testo--tenue">
            {t("research.report.none")}
          </span>
        ) : (
          PARTI.filter((k) => !m.hidden.includes(k) && piena(parti[k])).map((k) => (
            <Parte key={k} t={t(`research.report.part.${k}`)} colore={m.heading}>
              {parti[k]}
            </Parte>
          ))
        )}
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("research.report.sources")}
        </span>
      </Carta>
    </div>
  )
}

// Whether a part has something to show: an empty one has no title either.
const piena = (x: ReactNode) => x !== false && !(Array.isArray(x) && x.length === 0)

// Who it is of and when, the four numbers, the words to who reads it.
function Copertina({ r, m, parole }: { r: Report; m: Modello; parole: string }) {
  const logo = useLogo(m.logo)
  return (
    <>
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
      <Numeri r={r} />
      {parole.trim() && <p className="al-testo al-testo--medio al-ric__parole">{parole}</p>}
    </>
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
