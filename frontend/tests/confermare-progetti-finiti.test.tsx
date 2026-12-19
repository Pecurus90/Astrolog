// @vitest-environment jsdom
/**
 * Da confermare › Progetti finiti (tavola v72, `fin`; planner.md, "Progetti dall'archivio"):
 * dopo la prima scansione si chiede una volta quali oggetti gia' ripresi sono progetti finiti.
 *
 * - **Una riga per oggetto e setup**, con le ore per filtro e l'ultima notte, Finito · In corso.
 * - **In corso diventa un progetto** con le ore fatte; la riga lo dice prima dell'Applica.
 * - **Tutti finiti** non tocca chi e' In corso, e allora si chiama *Gli altri finiti*.
 * - **Decido dopo** chiude la sezione e la toglie dal conto; *Riapri* la riporta.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { ProjectOffer as Offerta } from "../src/api/tipi"
import {
  SALUTE,
  STANOTTE,
  daConfermare,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  vai,
  vaiASezione,
} from "./banco"

afterEach(pulisci)

const SETUP = "Askar 103Apo|ASI2600MM|560.0"

const offerta = (nome: string, notte: string, ore: [string, number][]): Offerta => ({
  catalog_slug: nome.toLowerCase().replace(" ", "-"),
  rig_key: SETUP,
  object_name: nome,
  common_name: null,
  rig_title: "Notte in quota",
  done_s: ore.reduce((a, [, s]) => a + s, 0),
  frames: 10,
  last_night: notte,
  filters: ore.map(([f, s]) => ({
    filter_key: f.toLowerCase(),
    filter_name: f,
    passband: null,
    done_s: s,
    frames: 5,
    untimed: 0,
  })),
})

const NGC = offerta("NGC 7000", "2026-09-27", [
  ["Ha", 23280],
  ["OIII", 19020],
])
const M27 = offerta("M 27", "2026-08-14", [["L", 3600]])

function aperta(later = false) {
  rispondi({
    ...STANOTTE,
    "/api/v1/review/apply": { stato: 200, corpo: { changed: 2, requeued: 0, run_started: false } },
    "/api/v1/projects/offers/later": { stato: 200, corpo: { asked: 2, later: true } },
    "/api/v1/review": {
      stato: 200,
      corpo: daConfermare({
        to_confirm: later ? 0 : 2,
        projects: [M27, NGC],
        projects_later: later,
        sections: later ? [] : [{ key: "projects", count: 1 }],
      }),
    },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/health": { stato: 200, corpo: SALUTE },
  })
}

const righe = (sezione: HTMLElement) => [...sezione.querySelectorAll("li.al-conf__fin-riga")]

describe("Da confermare -- Progetti finiti", () => {
  it("una riga per oggetto e setup, l'ultima notte piu' recente in cima, le ore per filtro", async () => {
    aperta()
    const sezione = await vaiASezione(/progetti finiti/i)
    const [prima, seconda] = righe(sezione)
    expect(prima?.textContent).toContain("NGC 7000")
    expect(prima?.textContent).toContain("Notte in quota")
    expect(prima?.textContent).toContain("Ha 6 h 28 · OIII 5 h 17 · ultima notte 27 set 2026")
    expect(seconda?.textContent).toContain("M 27")
    expect(within(sezione).getByText("2 oggetti ripresi")).toBeTruthy()
    // [T] Da confermare.dc.html 317: una domanda sola su tante righe
    expect(within(sezione).getByText("1 domanda")).toBeTruthy()
  })

  it("In corso dice cosa diventa, Gli altri finiti lascia In corso, l'Applica manda le due", async () => {
    aperta()
    const sezione = await vaiASezione(/progetti finiti/i)
    const ngc = righe(sezione)[0] as HTMLElement
    fireEvent.click(within(ngc).getByRole("radio", { name: "In corso" }))
    expect(ngc.textContent).toContain(
      "Diventa un progetto in Progetti: 11 h 45 fatte, l'obiettivo lo scrivi tu.",
    )
    fireEvent.click(within(sezione).getByRole("button", { name: "Gli altri finiti" }))
    expect(within(sezione).getByText("2 oggetti ripresi · 1 in corso · 1 finito")).toBeTruthy()

    fireEvent.click(screen.getByRole("button", { name: /applica/i }))
    await waitFor(() => {
      const corpo = scritture().find((s) => s.url.includes("/review/apply"))?.corpo as {
        projects: unknown[]
      }
      expect(corpo.projects).toEqual([
        { catalog_slug: "ngc-7000", rig_key: SETUP, answer: "running" },
        { catalog_slug: "m-27", rig_key: SETUP, answer: "finished" },
      ])
    })
  })

  it("Decido dopo lo dice al backend", async () => {
    aperta()
    const sezione = await vaiASezione(/progetti finiti/i)
    fireEvent.click(within(sezione).getByRole("button", { name: "Decido dopo" }))
    await waitFor(() =>
      expect(scritture().find((s) => s.url.includes("/offers/later"))?.corpo).toEqual({
        later: true,
      }),
    )
  })

  it("dopo Decido dopo la sezione e' chiusa, e Riapri la riporta", async () => {
    aperta(true)
    await disegna()
    vai("/da-confermare")
    // as the board (v139, 270 and 288): the pill and the index say it is still unanswered
    const chiusa = await screen.findByRole("button", { name: "Riapri: Progetti finiti" })
    const pillola = chiusa.parentElement?.querySelector(".al-pillola")
    expect(pillola?.textContent).toContain("decidi dopo")
    expect(pillola?.textContent).toContain("\u25cb")
    expect(document.querySelector(".al-passi")?.textContent).toContain("decidi dopo")
    fireEvent.click(screen.getByRole("button", { name: "Riapri: Progetti finiti" }))
    const sezione = await screen.findByRole("region", { name: /progetti finiti/i })
    expect(righe(sezione)).toHaveLength(2)
    expect(
      within(sezione).getByText("Restano tutti in Archivio; la domanda resta qui."),
    ).toBeTruthy()
    // Riapri riporta la domanda anche sul backend: conto, ricarica e carte tornano
    await waitFor(() =>
      expect(scritture().find((s) => s.url.includes("/offers/later"))?.corpo).toEqual({
        later: false,
      }),
    )
  })
})
