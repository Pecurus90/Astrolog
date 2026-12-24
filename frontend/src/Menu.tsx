import { useLocation } from "react-router"

import { useScriviModo } from "./ImpostazioniGenerale"
import { RicevutaDellaScansione } from "./RicevutaScansione"
import { RiquadroDellaScansione, VoceScansiona, statoDi, useStato } from "./Scansiona"
import { usePreferenze } from "./preferenze"
import { RigaElenco } from "./componenti/RigaElenco"
import { t } from "./i18n"
import { PAGINE, paginaDi } from "./pagine"

/**
 * I menu del telaio sul desktop (tavola `Menu`, 24/12): *Pianifica* e *Altro* (le loro pagine, coi
 * sottotitoli) e l'ingranaggio (la scansione e la sua ricevuta, *Modo automatico* e *Tutte le impostazioni*). Quello del telefono sta
 * in `TelaioComune`, col foglio vecchio, finche' il telefono non si rifa'.
 *
 * Il fuoco, le frecce, Esc e il clic fuori li tiene il telaio: qui solo cio' che si vede.
 */

/** I menu del desktop (`tipo` della tavola). */
export type TipoMenu = "altro" | "pianifica" | "impostazioni"

// [T] Menu.dc.html `IC`: each page's sprite icon, by address
const ICONE: Record<string, string> = {
  "/archivio": "griglia",
  "/statistiche": "statistiche",
  "/piano-della-notte": "piano",
  "/planner": "oggetto",
  "/selezione-dei-frame": "selezione",
  "/attrezzatura": "attrezzatura",
}

/**
 * *Modo automatico* (tavola `Menu` 53): salva il modo che segue tramonto e alba del sito
 * predefinito. Senza sito e' spenta e dice perche', come in `SceltaTema` (DECISIONI v82).
 */
function VoceModoAutomatico() {
  const senzaSito = usePreferenze().data?.theme_site == null
  const modo = useScriviModo()
  const info = senzaSito
    ? "theme.auto.noSite"
    : modo.fallito
      ? "state.notSaved"
      : "frame.mode.auto.sub"
  return (
    <RigaElenco
      ruolo="menuitem"
      icona="tema"
      titolo={t("frame.mode.auto")}
      info={t(info)}
      spenta={senzaSito}
      occupata={modo.occupato}
      onScegli={() => modo.salva("automatico")}
    />
  )
}

/** Un menu del telaio, col suo posto e le sue voci. */
export function Menu({ tipo }: { tipo: TipoMenu }) {
  const ferma = statoDi(useStato().data) === "ferma"
  const qui = paginaDi(useLocation().pathname)?.a
  const impostazioni = tipo === "impostazioni"
  return (
    <div
      className="al-pannello al-c-menu__colonna-1"
      data-menu="1"
      role="menu"
      aria-label={t(impostazioni ? "nav.settings" : "frame.more.menu")}
      data-posto={impostazioni ? tipo : "altro"}
    >
      {impostazioni ? (
        <>
          <RiquadroDellaScansione />
          {ferma && <RicevutaDellaScansione />}
          {ferma && <VoceScansiona />}
          <VoceModoAutomatico />
          <RigaElenco
            a="/impostazioni"
            ruolo="menuitem"
            icona="impostazioni"
            titolo={t("frame.settings.all")}
            info={t("frame.settings.all.sub")}
          />
        </>
      ) : (
        PAGINE.filter((p) => p.posto === tipo).map((p) => (
          <RigaElenco
            key={p.a}
            a={p.a}
            ruolo="menuitem"
            attiva={p.a === qui}
            icona={ICONE[p.a]}
            titolo={t(p.chiave)}
            info={p.sotto && t(p.sotto)}
          />
        ))
      )}
    </div>
  )
}
