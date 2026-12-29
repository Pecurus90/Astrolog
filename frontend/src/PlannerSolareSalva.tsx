import { useState } from "react"
import { Link } from "react-router"

import {
  type ProgettoSolareAperto,
  type ProgettoSolareChiesto,
  useSalvaProgettoSolare,
} from "./api/progettiSolari"
import type { Corpo } from "./api/solare"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { type Chiave, t, unisci } from "./i18n"
import { IconaSalva } from "./PlannerInquadraSalva"
import { filtroDelCorpo, mosaicoDi, nomeDelCorpo } from "./PlannerSolareDati"
import type { Mosaico, PianoSolare } from "./PlannerSolareStato"

/** What Salva sends; null: there is no rig of Attrezzatura to save it on. */
function richiestaDi(corpo: Corpo, piano: PianoSolare): ProgettoSolareChiesto | null {
  const { setup, mosaico } = piano
  if (setup.prova || !setup.rig) return null
  return {
    body: corpo,
    rig_id: setup.rig.id,
    at: piano.ora,
    factor: piano.fattore,
    filter: piano.filtro,
    rotation_deg: piano.rot,
    mosaic: piano.conMosaico ? { zone: piano.zona, overlap_pct: mosaico.sovrapposizione } : null,
  }
}

/** What makes two saves the same: the hour looked at is not a choice, nor where a saved zone
 *  is at that hour. */
function firmaDi(
  r: Omit<ProgettoSolareChiesto, "rig_id" | "mosaic"> & { rig_id: number | null },
  ov: number | undefined,
  z: Mosaico["zona"],
): string {
  return JSON.stringify([
    r.body,
    r.rig_id,
    r.factor,
    r.filter,
    r.rotation_deg,
    ov,
    z && z !== "salvata" ? [z.x0, z.y0, z.x1, z.y1] : z,
  ])
}

/** A saved project as the save it was. */
const firmaDelProgetto = (p: ProgettoSolareAperto): string =>
  firmaDi(p, p.mosaic?.overlap_pct, p.zone && "salvata")

/** Why it cannot be saved, for who listens; null: it can. */
function ostacolo(piano: PianoSolare): Chiave | null {
  if (piano.setup.prova) return "planner.save.trial.aria"
  if (!piano.setup.rig) return "solar.setup.none.why"
  // the zone is asked for and not drawn yet
  if (piano.conMosaico && piano.mosaico.aZona && !piano.zona) return "solar.mosaic.draw"
  return null
}

/** What is about to be saved: the body, on the Sun with its light; setup, panels and filter. */
function paroleDi(corpo: Corpo, piano: PianoSolare): { nome: string; sotto: string } {
  const n = piano.campo?.mosaic?.count
  const pannelli = n ? mosaicoDi(n) : t("ui.word.mosaic")
  const filtro = filtroDelCorpo(corpo, piano.filtro)
  const sole = corpo === "sun"
  return {
    nome: unisci([nomeDelCorpo(corpo), sole && filtro]),
    sotto: unisci([piano.setup.nome, piano.conMosaico && pannelli, !sole && filtro]),
  }
}

/** The last save, or the project the page opened on: its id, what it holds, whether born here. */
interface Fatto {
  id: number
  firma: string
  nuovo: boolean
}

/** Salva's state: where the saved project opens while nothing changed, the gesture, its failure. */
function useSalvaDelCorpo(corpo: Corpo, piano: PianoSolare, progetto: ProgettoSolareAperto | null) {
  const salva = useSalvaProgettoSolare()
  const [fatto, setFatto] = useState<Fatto | null>(
    () => progetto && { id: progetto.id, firma: firmaDelProgetto(progetto), nuovo: false },
  )
  const no = ostacolo(piano)
  const richiesta = no ? null : richiestaDi(corpo, piano)
  // the zone as chosen, not as read at this hour
  const zona = richiesta?.mosaic?.zone ? piano.mosaico.zona : null
  const firmaCon = (z: typeof zona) =>
    richiesta && firmaDi(richiesta, richiesta.mosaic?.overlap_pct, z)
  const firma = firmaCon(zona)
  const attesa = salva.isPending || !piano.zonaLetta
  const fatta = (id: number, nuovo: boolean) => {
    // what was drawn is now the project's: from here on it follows its place
    const sua = zona && id === progetto?.id ? "salvata" : zona
    if (sua !== zona) piano.setMosaico((m) => (m.zona === zona ? { ...m, zona: sua } : m))
    setFatto({ id, firma: firmaCon(sua) ?? "", nuovo })
  }
  const suo = fatto?.firma === firma ? fatto : null
  return {
    no,
    fallita: salva.isError,
    attesa,
    apre: suo && `/progetti?s=${suo.id}${suo.nuovo ? "&nuovo=1" : ""}`,
    manda: () => {
      if (!richiesta || attesa) return
      salva.mutate(
        { id: progetto?.id ?? null, body: richiesta, stessaZona: zona === "salvata" },
        { onSuccess: ({ id, nuovo }) => fatta(id, nuovo) },
      )
    },
  }
}

/** The gesture: save, update, or why not. */
function Pulsante({
  nome,
  salva,
  prova,
}: {
  nome: string
  salva: ReturnType<typeof useSalvaDelCorpo>
  /** On a trial setup it says that it is not saved. */
  prova: boolean
}) {
  return (
    <button
      type="button"
      className="al-bottone al-bottone--pieno al-fisso"
      aria-disabled={salva.no !== null || salva.attesa || undefined}
      aria-label={salva.no ? t(salva.no) : nome}
      onClick={salva.manda}
    >
      <IconaSalva salvato={false} />
      {prova ? t("planner.save.cannot") : nome}
    </button>
  )
}

/**
 * **Salva come progetto** (tavola v139 PlannerSolare2 67): the body with what is chosen here goes
 * to Progetti, without hours, in a card always in sight. Saved, the button opens it there; opened from there and changed, it
 * updates that project.
 */
export function SalvaDelCorpo({
  corpo,
  piano,
  progetto,
}: {
  corpo: Corpo
  piano: PianoSolare
  /** The project the page opened on. */
  progetto: ProgettoSolareAperto | null
}) {
  const salva = useSalvaDelCorpo(corpo, piano, progetto)
  const { nome, sotto } = paroleDi(corpo, piano)
  return (
    <Carta etichetta={t("solar.save.new")} padding="s-5" gap="s-3">
      <span className="al-riga al-spazio-4">
        <span className="al-flessibile al-riducibile al-colonna al-spazio-1">
          <b className="al-testo al-testo--testo al-testo--forte">{nome}</b>
          <span className="al-testo al-testo--nota al-testo--tenue">{sotto}</span>
        </span>
        {salva.apre ? (
          <Link className="al-bottone al-bottone--pieno al-fisso" to={salva.apre}>
            {t("solar.save.open")}
          </Link>
        ) : (
          <Pulsante
            nome={t(progetto ? "planner.save.update" : "solar.save.new")}
            salva={salva}
            prova={piano.setup.prova !== null}
          />
        )}
      </span>
      {salva.fallita && <Avviso tipo="riga" segno="!" titolo={t("state.notSaved")} />}
    </Carta>
  )
}
