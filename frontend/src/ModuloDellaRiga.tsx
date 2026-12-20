import { type ReactNode, useState } from "react"

import {
  BloccoDelModulo,
  BloccoSenzaTitolo,
  CampoDelModulo,
  Modulo,
  type RigaDelModulo,
  TendinaDelModulo,
  type TipoDelModulo,
  TestoDelModulo,
} from "./componenti/Modulo"
import type { TintaDelFiltro } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { EliminaDelModulo } from "./EliminaDelModulo"
import type { components } from "./api/schema"
import type { GearList as Pagina } from "./api/tipi"
import { numero, t } from "./i18n"

/** The "altra" value of the Marca drop-down: a maker not written yet. */
export const ALTRA = "__altra__"
const RIELABORA = "↻" // glifo-ok: board glyph

/** What the page gives the form of one of its rows (an instrument, a filter). */
export interface DaPagina {
  pagina: Pagina
  formato: Formato
  scansione: boolean
  onChiudi: () => void
}

/** "Unisci a" of a row's form: choosing or dropping the merge starts the draft over, since an edit
 *  hidden by the merge would be saved unseen. */
export function useUnione<B, U>(prima: B, setB: (b: B) => void, unibili: U[]) {
  const [unione, setUnione] = useState("")
  const campi = {
    unibili,
    etichettaUnione: t("gear.write.sameAs"),
    unione,
    onUnione: (v: string) => {
      setUnione(v)
      setB(prima)
    },
  }
  return { unione, campi }
}

/** A block's count, "{n} di {m} scritti". */
export interface Conto {
  scritti: number
  di: number
}

/**
 * Il **guscio del modulo di una riga** dell'Attrezzatura (tavola v82 `modulo`, k `mod`), comune a
 * uno strumento e a un filtro: nome e marca in testa a "nome e modello", i due blocchi (sul telefono
 * uno aperto alla volta, `passo`), "Unisci a" con le sue righe, i rifiuti prima di Salva, ed
 * Elimina in fondo. I campi propri del tipo li porta chi lo usa.
 */
export function ModuloDellaRiga({
  base,
  titolo,
  disco,
  formato,
  pagina,
  scansione,
  nome,
  onNome,
  marca,
  nuovaMarca,
  origineMarca,
  onMarca,
  onNuovaMarca,
  chi,
  tecnici,
  manca,
  tipo,
  unibili = [],
  etichettaUnione = "",
  unione = "",
  onUnione = () => {},
  frame = null,
  scrittura,
  rifiuto,
  elimina,
  onChiudi,
  campiChi,
  campiTecnici,
}: {
  base: string
  titolo: string
  disco?: TintaDelFiltro
  formato: Formato
  pagina: Pagina
  scansione: boolean
  nome: string
  onNome: (v: string) => void
  marca: string
  nuovaMarca: string
  origineMarca: string | undefined
  onMarca: (v: string) => void
  onNuovaMarca: (v: string) => void
  chi: Conto
  tecnici: Conto
  /** Why Salva waits besides the name ("serve almeno una banda"), empty for none. */
  manca: string
  /** A new piece: its kind with "Cambia"; it has nothing to merge or delete. */
  tipo?: TipoDelModulo & { onCambia: () => void }
  unibili?: { id: number; name: string }[]
  etichettaUnione?: string
  unione?: string
  /** Choosing or dropping the merge: the caller starts its draft over. */
  onUnione?: (v: string) => void
  /** Its frames, which a merge moves. */
  frame?: number | null
  scrittura: { onSalva: () => void; occupato: boolean }
  /** The write's refusal, in words. */
  rifiuto: string | null
  elimina?: {
    rifiuto: components["schemas"]["DeleteRefused"] | null
    inSetup: components["schemas"]["PieceInRig"][]
    manda: () => Promise<{ error?: unknown }>
  }
  onChiudi: () => void
  campiChi: ReactNode
  campiTecnici: ReactNode
}) {
  const [passo, setPasso] = useState<"chi" | "dati" | null>("chi")
  const [nonEliminato, setNonEliminato] = useState<string | null>(null)
  const verso = unibili.find((o) => String(o.id) === unione)
  const righe: RigaDelModulo[] = []
  if (verso && frame) {
    const testo = t("gear.merge.moves", { n: numero(frame), nome: verso.name })
    righe.push({ segno: RIELABORA, testo, avviso: false })
  }
  if (verso) righe.push({ segno: "!", testo: t("gear.merge.final"), avviso: true })
  const perche = scansione
    ? t("gear.write.scanning")
    : verso
      ? ""
      : !nome.trim()
        ? t("gear.write.needName")
        : manca
  const unisciId = unibili.length > 0 ? `${base}-unisci` : null
  const blocco = (quale: "chi" | "dati", conto: Conto) => ({
    riassunto: t("gear.form.written", { n: numero(conto.scritti), m: numero(conto.di) }),
    formato,
    aperto: passo === quale,
    onApri: (si: boolean) => setPasso(si ? quale : null),
  })
  return (
    <Modulo
      titolo={titolo}
      formato={formato}
      dentro={!tipo}
      blocchi
      {...(disco ? { disco } : {})}
      {...(tipo ? { tipo } : {})}
      righe={righe}
      errore={nonEliminato ?? rifiuto}
      salva={{ ...scrittura, spento: perche !== "" }}
      onAnnulla={onChiudi}
      perche={perche}
      elimina={
        elimina && (
          <EliminaDelModulo
            nome={titolo}
            pagina={pagina}
            rifiuto={elimina.rifiuto}
            inSetup={elimina.inSetup}
            scansione={scansione}
            salvando={scrittura.occupato}
            unisci={unisciId}
            elimina={elimina.manda}
            onFatto={onChiudi}
            onErrore={setNonEliminato}
          />
        )
      }
    >
      {!verso && (
        <BloccoDelModulo titolo={t("gear.form.who")} {...blocco("chi", chi)}>
          <CampoDelModulo id={`${base}-name`} etichetta={t("sites.new.name")} largo>
            <TestoDelModulo id={`${base}-name`} valore={nome} onValore={onNome} />
          </CampoDelModulo>
          <CampoDelModulo id={`${base}-brand`} etichetta={t("gear.f.brand")} origine={origineMarca}>
            <TendinaDelModulo
              id={`${base}-brand`}
              valore={marca}
              voci={[
                { valore: "", l: "--" },
                ...pagina.brands.map((m) => ({ valore: m, l: m })),
                { valore: ALTRA, l: t("gear.form.otherBrand") },
              ]}
              onValore={onMarca}
            />
          </CampoDelModulo>
          {marca === ALTRA && (
            <CampoDelModulo id={`${base}-newBrand`} etichetta={t("gear.f.newBrand")}>
              <TestoDelModulo id={`${base}-newBrand`} valore={nuovaMarca} onValore={onNuovaMarca} />
            </CampoDelModulo>
          )}
          {campiChi}
        </BloccoDelModulo>
      )}
      {!verso && (
        <BloccoDelModulo titolo={t("gear.form.tech")} {...blocco("dati", tecnici)}>
          {campiTecnici}
        </BloccoDelModulo>
      )}
      {unisciId && (
        <BloccoSenzaTitolo>
          <CampoDelModulo id={unisciId} etichetta={etichettaUnione}>
            <TendinaDelModulo
              id={unisciId}
              valore={unione}
              voci={[
                { valore: "", l: "--" },
                ...unibili.map((o) => ({ valore: String(o.id), l: o.name })),
              ]}
              onValore={onUnione}
            />
          </CampoDelModulo>
        </BloccoSenzaTitolo>
      )}
    </Modulo>
  )
}
