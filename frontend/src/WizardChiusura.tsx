import { Avviso } from "./componenti/Avviso"
import { useFormato } from "./componenti/formato"
import { NOMI_ACCENTO, NOMI_MODO } from "./componenti/SceltaTema"
import type { Scelta } from "./componenti/Tema"
import { Comando, CorniceAvvio, type Passo, Segno } from "./PrimoAvvioCornice"
import { numero, t, maiuscola } from "./i18n"

/** What the closing tells, read from the database once the stamp is written. */
export interface Chiuso {
  nome: string | null
  scelta: Scelta
  chiave: boolean
  /** `null`: no site; `undefined`: the read failed, and the row stays silent. */
  sito: { nome: string; bortle: number | null } | null | undefined
  /** `null`: how many is unknown, and the row stays silent. */
  cartelle: number | null
  letta: boolean
}

const PUNTO = " · " // glifo-ok: punto della tavola

// A row of the first-run summary: step, what was given, whether given, needs attention.
interface Riga {
  voce: string
  valore: string
  dato: boolean
  attenzione?: boolean
}

/** "Primo avvio completato" (tavola v139 `chiusura`): only what is true, given or not given. */
export function ChiusuraAvvio({
  chiuso,
  passi,
  onApri,
}: {
  chiuso: Chiuso
  passi: readonly Passo[]
  onApri: () => void
}) {
  const formato = useFormato()
  const { sito, cartelle } = chiuso
  const righe: Riga[] = [
    {
      voce: t("settings.general.name"),
      valore: chiuso.nome || t("wizard.closed.nameNone"),
      dato: Boolean(chiuso.nome),
    },
    ...(sito === undefined
      ? []
      : [
          {
            voce: t("wizard.step.site"),
            valore: sito
              ? [sito.nome, sito.bortle && t("site.bortle", { n: sito.bortle })]
                  .filter(Boolean)
                  .join(PUNTO)
              : maiuscola(t("state.noSite.word")),
            dato: Boolean(sito),
          },
        ]),
    {
      voce: t("theme.label"),
      valore: `${t(NOMI_MODO[chiuso.scelta.modo])}${PUNTO}${t(NOMI_ACCENTO[chiuso.scelta.accento])}`,
      dato: true,
    },
    ...(cartelle === null
      ? []
      : [
          {
            voce: maiuscola(t("ui.word.folders")),
            valore: !cartelle
              ? maiuscola(t("ui.word.noneF"))
              : [numero(cartelle), chiuso.letta && t("wizard.closed.scanStarted")]
                  .filter(Boolean)
                  .join(PUNTO),
            dato: cartelle > 0,
            attenzione: cartelle > 0 && !chiuso.letta,
          },
        ]),
    {
      voce: maiuscola(t("ui.word.seeing")),
      valore: t(chiuso.chiave ? "wizard.closed.key" : "wizard.closed.noKey"),
      dato: chiuso.chiave,
    },
  ]
  const nonPartita = cartelle !== null && cartelle > 0 && !chiuso.letta
  return (
    <CorniceAvvio
      passi={passi}
      titolo={t("wizard.closed.title")}
      perche={t("wizard.closed.why")}
      gesti={
        <>
          <span className="al-flessibile" />
          <Comando testo={t("wizard.closed.open")} verso="pieno" onClick={onApri} />
        </>
      }
    >
      <div className="al-colonna al-spazio-5 al-riducibile">
        <ul className="al-avvio__colonna-23">
          {righe.map((r) => (
            <li key={r.voce} className="al-avvio__centro-7 al-separato al-separato--riga">
              <Segno tappa={r.attenzione ? "avviso" : r.dato ? "fatto" : "saltato"} />
              <span className="al-testo al-testo--testo al-testo--tenue">{r.voce}</span>
              <span
                className="al-avvio__testo-22 al-testo al-testo--medio al-testo--forte"
                data-vuoto={String(!r.dato)}
              >
                {r.valore}
              </span>
            </li>
          ))}
        </ul>
        {nonPartita && (
          <Avviso tipo="riga" formato={formato} segno="!" titolo={t("wizard.closed.notStarted")} />
        )}
      </div>
    </CorniceAvvio>
  )
}
