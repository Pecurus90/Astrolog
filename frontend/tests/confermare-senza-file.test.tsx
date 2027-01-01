// @vitest-environment jsdom
/**
 * La sezione **Frame senza file** di Da confermare: i file non ci sono piu' in nessuna cartella, e
 * l'app chiede se togliere anche le ore (Marco, 1/1/2027).
 *
 * - **Una domanda per oggetto**, con quanti frame e quante ore.
 * - **La risposta resta e si cambia**; ridare quella salvata non manda niente.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  STANOTTE,
  daConfermare,
  frameSenzaFile,
  impostazioni,
  prove,
  pulisci,
  riga,
  rispondi,
  scelta,
  scelto,
  scritture,
  vaiASezione,
  voci,
} from "./banco"

afterEach(pulisci)

const M31 = frameSenzaFile({
  key: "open:m-31",
  object: "M 31",
  frames: 12,
  integration_s: 3600,
  nights: ["2026-11-20"],
})

function aperta(...gone: (typeof M31)[]) {
  rispondi({
    ...STANOTTE,
    "/api/v1/review/apply": { stato: 200, corpo: { changed: 1, requeued: 0, run_started: false } },
    "/api/v1/review": { stato: 200, corpo: daConfermare({ to_confirm: 1, gone }) },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/health": { stato: 200, corpo: SALUTE },
  })
  return vaiASezione(/frame senza file/i)
}

async function mandate() {
  fireEvent.click(screen.getByRole("button", { name: /applica/i }))
  let corpo: { gone: unknown[] } | undefined
  await waitFor(() => {
    corpo = scritture().find((s) => s.url.includes("/api/v1/review/apply"))?.corpo as typeof corpo
    expect(corpo).toBeDefined()
  })
  return corpo?.gone
}

const spento = () =>
  screen.getByRole("button", { name: /applica/i }).getAttribute("aria-disabled") === "true"

describe("Da confermare -- frame senza file", () => {
  it("chiede una volta per oggetto, con le notti, e niente e' scelto prima", async () => {
    const m31 = riga(await aperta(M31), "M 31")
    expect(
      within(m31).getByRole("radiogroup", {
        name: "12 frame di M 31 non ci sono più. Tolgo anche le loro ore?",
      }),
    ).toBeDefined()
    expect(prove(m31)).toEqual(["Notte=20 nov 2026"])
    expect(voci(m31)).toEqual([
      "Sì / se un file torna, tornano anche le sue ore",
      "No / le ore restano nei conti",
    ])
    expect(within(m31).getAllByRole("radio").some(scelto)).toBe(false)
  })

  it("il si' manda la chiave del gruppo, e il no anche", async () => {
    const m31 = riga(await aperta(M31), "M 31")
    fireEvent.click(scelta(m31, /^no/i))
    fireEvent.click(scelta(m31, /^sì/i))
    expect(await mandate()).toEqual([{ key: "open:m-31", answer: "drop" }])
  })

  it("una risposta salvata si cambia, e ridarla non manda niente", async () => {
    const sezione = await aperta(M31, { ...M31, key: "keep:m-42", object: "M 42", answer: "keep" })
    fireEvent.click(within(sezione).getByRole("button", { name: /cambia.*M 42|M 42.*cambia/i }))
    const m42 = riga(sezione, "M 42")
    fireEvent.click(scelta(m42, /^sì/i))
    expect(spento()).toBe(false)
    fireEvent.click(scelta(m42, /^no/i))
    expect(spento()).toBe(true)
  })

  it("un frame solo ha il singolare, e senza oggetto si chiama senza nome", async () => {
    const sezione = await aperta(frameSenzaFile({ key: "open:", frames: 1, integration_s: 300 }))
    expect(
      within(riga(sezione, "Frame senza nome")).getByRole("radiogroup", {
        name: "1 frame senza nome non c'è più. Tolgo anche le sue ore?",
      }),
    ).toBeDefined()
  })
})
