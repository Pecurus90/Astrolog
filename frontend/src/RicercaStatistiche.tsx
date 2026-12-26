import { type CSSProperties, useState } from "react"
import { useSearchParams } from "react-router"

import { altezza } from "./AnnoTelefono"
import { type Dipendenza, type Statistiche, useStatistiche } from "./api/registro"
import { Carta } from "./componenti/Carta"
import { Mesi } from "./componenti/Mesi"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { decimali, mesiBrevi, mesiIniziali, notte, numero, t } from "./i18n"
import { Attesa } from "./RicercaMisure"
import { conSegno, secondi } from "./RicercaOggettiDati"
import { IlTuoPosto } from "./RicercaPosto"
import { IlReport } from "./RicercaReport"
import { Registro } from "./RicercaRegistro"

/** The tab **Statistiche** of Ricerca (board `Ricerca`, `stat`): the measures of a year by month and
 *  by kind, and what their residuals depend on. The year lives in the address (`?anno=`). */
export function RicercaStatistiche() {
  return (
    <Registro vuoto={{ titolo: t("research.stats.none"), testo: t("research.stats.none.why") }}>
      {({ stazione }) => <Contenuto stazione={stazione} />}
    </Registro>
  )
}

// The three cards, once read.
function Contenuto({ stazione }: { stazione: string | null }) {
  const [indirizzo, cambia] = useSearchParams()
  const letti = useStatistiche(stazione, Number(indirizzo.get("anno")) || null)
  if (!letti.data) return <Attesa fallita={letti.isError} riprova={() => void letti.refetch()} />
  const scegli = (anno: number) => () =>
    cambia(
      (p) => {
        p.set("anno", String(anno))
        return p
      },
      { replace: true },
    )
  return (
    <div className="al-stat__centro-1" data-formato="desktop">
      <PerMese s={letti.data} scegli={scegli} />
      <PerTipo s={letti.data} />
      <Qualita dipendenze={letti.data.quality} />
      {letti.data.year !== null && <IlTuoPosto stazione={stazione} anno={letti.data.year} />}
      <IlReport stazione={stazione} />
    </div>
  )
}

// How the chart calls where a month is from today.
const STATI_DEL_MESE = { past: "passato", current: "corrente", future: "futuro" } as const

// The measures of each month beside those of the year before.
function PerMese({ s, scegli }: { s: Statistiche; scegli: (anno: number) => () => void }) {
  const nomi = mesiBrevi()
  const iniziali = mesiIniziali()
  const anno = s.year
  return (
    <Carta colonne={8} gap="s-5" etichetta={t("research.stats.byMonth")}>
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.stats.byMonth")}</h2>
        <PillolaScelta
          forma="linguette"
          etichetta={t("research.measures.year")}
          opzioni={s.years.map((a) => ({ l: String(a), sel: a === s.year, on: scegli(a) }))}
        />
      </div>
      <Mesi
        aria={t("research.stats.byMonth.aria", { anno: anno ?? "", n: numero(s.measures) })}
        mesi={s.months.map((m, i) => ({
          l: nomi[i] ?? "",
          c: iniziali[i] ?? "",
          h: m.when === "future" ? "40%" : altezza(m.count, m.share),
          prima: s.measures_before > 0 ? altezza(m.before, m.share_before) : undefined,
          stato: STATI_DEL_MESE[m.when],
          tag: m.count > 0 && m.when === "current" ? numero(m.count) : undefined,
        }))}
        legenda={
          anno !== null && s.measures_before > 0
            ? {
                anno: String(anno),
                annoPrima: String(anno - 1),
                confronto: t("research.stats.against", {
                  n: numero(s.measures),
                  prima: numero(s.measures_same_period),
                  anno: String(anno - 1),
                }),
                diff: conSegno(s.change, numero),
              }
            : undefined
        }
      />
    </Carta>
  )
}

/** A bar with its name and its number. */
export function Barra({ nome, valore, parte }: { nome: string; valore: string; parte: number }) {
  return (
    <div className="al-colonna al-spazio-2">
      <span className="al-riga al-riga--estesa al-tra al-testo al-testo--piccolo">
        <span>{nome}</span>
        <b className="al-testo al-testo--forte">{valore}</b>
      </span>
      <span className="al-barra" aria-hidden="true">
        <i
          className="al-barra__pieno"
          style={{ "--barra-parte": `${parte * 100}%` } as CSSProperties}
        />
      </span>
    </div>
  )
}

/** The measures by kind, a bar each with how many objects they are of. */
export function BarrePerTipo({ tipi }: { tipi: Statistiche["kinds"] }) {
  return (
    <>
      {tipi.map((k) => (
        <Barra
          key={k.kind}
          nome={`${t(`register.kind.${k.kind}.many`)} \u00b7 ${t("research.stats.objects", { n: numero(k.objects) })}`}
          valore={numero(k.measures)}
          parte={k.share}
        />
      ))}
    </>
  )
}

// The measures of the year by kind, with their title.
function PerTipo({ s }: { s: Statistiche }) {
  return (
    <Carta colonne={4} gap="s-4" etichetta={t("research.stats.byKind")}>
      <span className="al-colonna al-spazio-1">
        <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.stats.byKind")}</h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("research.stats.byKind.what", { n: numero(s.measures) })}
        </span>
      </span>
      <BarrePerTipo tipi={s.kinds} />
    </Carta>
  )
}

/** A band's name: a night, or from what to what in the factor's own unit. */
export function nomeDellaFascia(d: Dipendenza, b: Dipendenza["bands"][number]): string {
  if (b.night !== null) return notte(b.night)
  const scrivi = (v: number | null) => decimali(v ?? 0, d.factor === "altitude" ? 0 : 1)
  const [da, a] = [scrivi(b.low), scrivi(b.high)]
  return t(`research.stats.unit.${d.factor === "night" ? "magnitude" : d.factor}`, {
    fascia: da === a ? da : `${da}\u2013${a}`,
  })
}

/** What a comparison tells, or that it tells nothing yet. */
export function cosaDice(d: Dipendenza): string {
  const [meglio, peggio] = [d.bands[d.best ?? -1], d.bands[d.worst ?? -1]]
  if (!meglio || !peggio) return t("research.stats.noDifference")
  return t("research.stats.difference", {
    meglio: nomeDellaFascia(d, meglio),
    scarto: secondi(meglio.rms),
    peggio: nomeDellaFascia(d, peggio),
    altro: secondi(peggio.rms),
  })
}

// What the residuals depend on, a factor at a time.
function Qualita({ dipendenze }: { dipendenze: readonly Dipendenza[] }) {
  const [scelto, setScelto] = useState<Dipendenza["factor"]>("magnitude")
  const aperta = dipendenze.find((d) => d.factor === scelto) ?? dipendenze[0]
  return (
    <Carta colonne={12} gap="s-4" etichetta={t("research.stats.quality")}>
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <span className="al-colonna al-spazio-1">
          <h2 className="al-testo al-testo--grande al-testo--forte">
            {t("research.stats.quality")}
          </h2>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("research.stats.quality.what")}
          </span>
        </span>
        {aperta && (
          <PillolaScelta
            forma="segmentato"
            etichetta={t("research.stats.quality")}
            opzioni={dipendenze.map((d) => ({
              l: t(`research.stats.factor.${d.factor}`),
              sel: d === aperta,
              on: () => setScelto(d.factor),
            }))}
          />
        )}
      </div>
      {aperta ? (
        <>
          {aperta.bands.map((b) => (
            <Barra
              key={`${b.night}.${b.low}`}
              nome={`${nomeDellaFascia(aperta, b)} \u00b7 ${t("register.measures", { n: numero(b.count) })}`}
              valore={secondi(b.rms)}
              parte={b.share}
            />
          ))}
          <span className="al-testo al-testo--testo">{cosaDice(aperta)}</span>
        </>
      ) : (
        <span className="al-testo al-testo--testo al-testo--tenue">
          {t("research.stats.tooFew")}
        </span>
      )}
    </Carta>
  )
}
