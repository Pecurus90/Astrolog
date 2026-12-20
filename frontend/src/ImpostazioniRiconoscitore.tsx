import { useMutation } from "@tanstack/react-query"
import type { ReactNode } from "react"

import { Avviso, NonDisponibile, type SegnoAvviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { Scheletro } from "./componenti/Scheletro"
import { Tema, type Formato } from "./componenti/Tema"
import { api } from "./api/client"
import type { components } from "./api/schema"
import { type Chiave, t } from "./i18n"
import { DOVE_SI_SCARICA, useDoveStaASTAP, useSolver } from "./riconoscitore"

// Where the app takes ASTAP from and how it knows: path, source, the path the user declared.
type Solver = components["schemas"]["SolverOut"]

// What each star catalogue is for (tavola `CD`, ADR 0036); a code without a line shows none.
const CATALOGHI: Record<string, Chiave> = {
  d05: "settings.solver.cat.d05",
  d50: "settings.solver.cat.d50",
  d80: "settings.solver.cat.d80",
}

/**
 * **ASTAP** (tavola Impostazioni v82, 140-149 and 343-358): where it comes from, the path with
 * Verifica percorso and Cercalo tu, the catalogues found by file name.
 *
 * - **Verifica percorso writes it**: the backend tells whether the program is there only of the
 *   path it has; a wrong path stays declared and the outcome says so.
 * - **Cercalo tu proposes, it does not write**: Usa questo percorso is a gesture of its own.
 */
export function Riconoscitore() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const solver = useSolver()
  let corpo
  if (solver.isPending) {
    corpo = (
      <div className="al-imp__tutta">
        <Scheletro
          formato={formato}
          testo={t("state.loading")}
          griglia={tel ? "minmax(0,1fr)" : "repeat(12,minmax(0,1fr))"}
          carte={[{ h: "420px", blocchi: [{ h: "24px", w: "200px" }, { flex: "1" }] }]}
          gap={tel ? "12px" : "16px"}
        />
      </div>
    )
  } else if (solver.isError) {
    corpo = (
      <NonDisponibile
        formato={formato}
        titolo={t("settings.solver.failed")}
        riprova={() => void solver.refetch()}
      />
    )
  } else {
    // mounted once the declared path is here: the field reads it once, at birth
    corpo = <CartaASTAP formato={formato} solver={solver.data} />
  }
  return (
    <Tema>
      <div className={tel ? "al-colonna al-spazio-4" : "al-imp__griglia-2"}>{corpo}</div>
    </Tema>
  )
}

// ASTAP plate solver card in Settings: where it is found, its path field, search and adopt.
function CartaASTAP({ formato, solver }: { formato: Formato; solver: Solver }) {
  const tel = formato === "telefono"
  // the field starts from what the user declared, not from what the app found
  const dove = useDoveStaASTAP(solver.declared ?? "")
  const cerca = useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/solver/search", {})
      if (error) throw new Error(t("state.searchFailed"))
      return data
    },
  })
  const proposto = cerca.data
  const trovato =
    proposto?.path != null ? (
      <Avviso
        tipo="blocco"
        formato={formato}
        segno="?"
        titolo={t("settings.solver.searchedFound", { percorso: proposto.path })}
        testo={t("settings.solver.searchedKeeps")}
        azione={t("settings.solver.adopt")}
        onAzione={() => {
          dove.adotta(proposto.path as string)
          cerca.reset()
        }}
      />
    ) : proposto ? (
      <Avviso
        tipo="blocco"
        formato={formato}
        segno="!"
        titolo={t("settings.solver.searchedNothing")}
      />
    ) : cerca.error ? (
      <Avviso tipo="blocco" formato={formato} segno="!" titolo={cerca.error.message} />
    ) : null
  const esito = esitoDelPercorso(dove, solver)
  const riga = esito && <Avviso tipo="blocco" formato={formato} {...esito} />
  const campo = (
    <input
      value={dove.path}
      onChange={(e) => {
        dove.setPath(e.target.value)
        dove.dimentica()
        cerca.reset()
      }}
      onBlur={dove.manda}
      aria-label={t("solver.label")}
      placeholder={t("solver.placeholder")}
      spellCheck={false}
      className={tel ? "al-campo" : "al-campo al-imp__blocco-13"}
    />
  )
  const verifica = (
    <a
      href="#"
      role="button"
      onClick={gesto(dove.manda)}
      aria-disabled={dove.path && !dove.salva.isPending ? "false" : "true"}
      className={
        tel
          ? "al-bottone al-bottone--contorno al-bottone--blocco"
          : "al-bottone al-bottone--contorno al-bottone--blocco al-bottone--a-sinistra"
      }
    >
      {t(dove.salva.isPending ? "state.checking" : "solver.use")}
    </a>
  )
  const cercalo = (
    <a
      href="#"
      role="button"
      onClick={gesto(() => !cerca.isPending && cerca.mutate())}
      className={
        tel ? "al-bottone al-bottone--testo al-bottone--blocco" : "al-bottone al-bottone--testo"
      }
    >
      {t(cerca.isPending ? "state.searching" : "settings.solver.search")}
    </a>
  )
  // on a NAS only ASTROLOG_ASTAP picks it (#95): the path is read, not written
  const admin = solver.set_by_admin
  const sola = admin && solver.path !== null && (
    <span className="al-testo--forte">{solver.path}</span>
  )
  const canale = t(admin ? "settings.solver.channel.admin" : "settings.solver.channel")
  const canaleSotto = t(admin ? "settings.solver.channel.admin.sub" : "settings.solver.channel.sub")
  const cataloghi = solver.path !== null && <Cataloghi formato={formato} quali={solver.databases} />
  return (
    <Carta
      formato={formato}
      colonne={12}
      ritardo={0}
      padding={tel ? "20px" : "24px 28px"}
      gap={tel ? 12 : 14}
      etichetta={t("settings.solver")}
    >
      {tel ? (
        <>
          <span className="al-testo al-testo--titolo al-testo--forte">{t("settings.solver")}</span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("settings.solver.what")}
          </span>
          <span className="al-colonna al-spazio-1">
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {t("settings.solver.from")}
            </span>
            <b className="al-testo--forte">{canale}</b>
            <span className="al-testo al-testo--nota al-testo--tenue">{canaleSotto}</span>
          </span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("settings.solver.path")}
          </span>
          {admin ? (
            sola
          ) : (
            <>
              {campo}
              {verifica}
              {cercalo}
            </>
          )}
          {trovato}
          {riga}
          {cataloghi}
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t("settings.solver.advice")}
          </span>
          <a
            className="al-imp__blocco-14 al-testo al-testo--testo al-testo--forte"
            href={DOVE_SI_SCARICA}
            target="_blank"
            rel="noopener"
          >
            {t("settings.solver.site")}
          </a>
        </>
      ) : (
        <>
          <span className="al-riga al-riga--base al-a-capo al-tra al-spazio-4">
            <span className="al-testo al-testo--titolo al-testo--forte">
              {t("settings.solver")}
            </span>
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {t("settings.solver.sub.card")}
            </span>
          </span>
          <Voce etichetta={t("settings.solver.from")}>
            <span className="al-colonna al-spazio-1">
              <b className="al-testo--forte">{canale}</b>
              {admin && (
                <span className="al-testo al-testo--nota al-testo--tenue">{canaleSotto}</span>
              )}
            </span>
          </Voce>
          <Voce etichetta={t("settings.solver.path")}>
            <span className="al-colonna al-spazio-3 al-riducibile">
              {admin ? (
                sola
              ) : (
                <>
                  <span className="al-riga al-a-capo al-spazio-3">
                    {campo}
                    {verifica}
                    {cercalo}
                  </span>
                  <span className="al-testo al-testo--nota al-testo--tenue">
                    {t("settings.solver.pathHelp")}
                  </span>
                </>
              )}
              {trovato}
              {riga}
            </span>
          </Voce>
          {cataloghi}
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("settings.solver.advice")}
          </span>
          <a
            className="al-imp__blocco-14 al-testo al-testo--testo al-testo--forte"
            href={DOVE_SI_SCARICA}
            target="_blank"
            rel="noopener"
          >
            {t("settings.solver.site")}
          </a>
        </>
      )}
    </Carta>
  )
}

// Labelled line of the ASTAP card: the label on the left, its content beside it.
function Voce({ etichetta, children }: { etichetta: string; children: ReactNode }) {
  return (
    <div className="al-imp__griglia-6 al-separato">
      <span className="al-imp__blocco-12">{etichetta}</span>
      {children}
    </div>
  )
}

// The notice under the ASTAP path field: its sign, title and optional explanation.
type Esito = { segno: SegnoAvviso; titolo: string; testo?: string }

/** The outcome under the path: of the write just made, else of where the app takes ASTAP now. */
function esitoDelPercorso(dove: ReturnType<typeof useDoveStaASTAP>, solver: Solver): Esito | null {
  if (dove.salva.error) return { segno: "!", titolo: dove.salva.error.message }
  if (dove.esito === "notThere") {
    return {
      segno: "!",
      titolo: t("settings.solver.notThere"),
      testo: t("settings.solver.notThere.why"),
    }
  }
  if (dove.esito) {
    return {
      segno: "\u2713",
      titolo: t("solver.foundTitle"),
      testo: t(dove.esito === "found" ? "solver.found" : "solver.foundNoDatabase"),
    }
  }
  if (dove.path !== (solver.declared ?? "")) return null
  if (solver.path === null && solver.wrong_env != null) {
    return {
      segno: "!",
      titolo: t("settings.solver.wrongEnv", { percorso: solver.wrong_env }),
      // on a NAS there is no Cercalo tu nor a path to choose: the variable is the admin's
      testo: solver.set_by_admin
        ? t("settings.solver.channel.admin.sub")
        : t("settings.solver.wrongEnv.why"),
    }
  }
  if (solver.path === null) {
    return solver.declared !== null
      ? {
          segno: "!",
          titolo: t("settings.solver.notThere"),
          testo: t("settings.solver.notThere.why"),
        }
      : { segno: "!", titolo: t("settings.solver.none"), testo: t("solver.without") }
  }
  return {
    segno: "\u2713",
    titolo: t("solver.foundTitle"),
    testo: t("settings.solver.foundAt", {
      percorso: solver.path,
      come: solver.source ? t(`settings.solver.from.${solver.source}`) : "",
    }),
  }
}

/** The catalogues found next to ASTAP, one a row; none is a row of its own. */
function Cataloghi({ formato, quali }: { formato: Formato; quali: readonly string[] }) {
  const tel = formato === "telefono"
  const righe = quali.length
    ? quali.map((q) => ({
        k: q,
        l: t("settings.solver.cat", { nome: q.toUpperCase() }),
        ok: true,
        d: CATALOGHI[q] ? t(CATALOGHI[q]) : "",
      }))
    : [{ k: "", l: t("settings.solver.cats"), ok: false, d: t("settings.solver.cats.none.why") }]
  return righe.map((r) => {
    // [T] board 159 and 410: found check buona, none ? mancante, small
    const pillola = (
      <Pillola
        esito={r.ok ? "buona" : "mancante"}
        segno={r.ok ? "\u2713" : "?"}
        testo={t(r.ok ? "settings.solver.cat.found" : "settings.solver.cats.none")}
        dimensione="piccola"
      />
    )
    return tel ? (
      <div key={r.k} className="al-colonna al-spazio-2 al-separato">
        <span className="al-riga al-tra al-spazio-3">
          <span className="al-testo al-testo--testo">{r.l}</span>
          {pillola}
        </span>
        {r.d && <span className="al-testo al-testo--nota al-testo--tenue">{r.d}</span>}
      </div>
    ) : (
      <div key={r.k} className="al-imp__griglia-7 al-separato">
        <span className="al-testo al-testo--testo al-testo--tenue">{r.l}</span>
        <span className="al-riga al-spazio-3">{pillola}</span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{r.d}</span>
      </div>
    )
  })
}
