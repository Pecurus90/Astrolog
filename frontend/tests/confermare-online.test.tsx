// @vitest-environment jsdom
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  STANOTTE,
  daConfermare,
  impostazioni,
  pulisci,
  riga,
  rispondi,
  scelta,
  schedaOggetto,
  scritture,
  vaiASezione,
  voci,
} from "./banco"

afterEach(pulisci)

/**
 * **Cerca online** nella scheda di un nome che il catalogo dell'app non ha (passo 41.5): il nome
 * esce solo al clic, la risposta di Sesame (CDS) si legge con le parole della tavola del Planner.
 */

const LIBERO = schedaOggetto({
  key: "object:ugc 12158",
  name: "UGC 12158",
  method: "exact_name",
  confidence: "low",
  frames: 12,
  integration_s: 3600,
  online: { can_ask: true, answer: null },
})

const TROVATO = {
  found: true,
  name: "Z 452-45",
  ra_deg: 340.54386908,
  dec_deg: 19.99691312,
  type_code: "GALAXY",
  source: "simbad" as const,
}

const NIENTE = {
  found: false,
  name: null,
  ra_deg: null,
  dec_deg: null,
  type_code: null,
  source: null,
}

function aperta(scheda = LIBERO, online: unknown = { status: "found", answer: TROVATO }) {
  rispondi({
    ...STANOTTE,
    "/api/v1/review/objects/online": { stato: 200, corpo: online },
    "/api/v1/review/apply": { stato: 200, corpo: { changed: 1, requeued: 12, run_started: true } },
    "/api/v1/review": { stato: 200, corpo: daConfermare({ to_confirm: 1, objects: [scheda] }) },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/health": { stato: 200, corpo: SALUTE },
  })
}

const scheda = async () => riga(await vaiASezione(/^oggetti$/i), "UGC 12158")

describe("Da confermare -- cerca online", () => {
  it("un nome fuori catalogo offre la ricerca, e dice cosa esce", async () => {
    aperta()
    const s = await scheda()
    expect(within(s).getByRole("button", { name: "Cerca online" })).toBeTruthy()
    expect(s.textContent).toContain("Manda solo il nome al CDS di Strasburgo.")
  })

  it("una scheda che non e' un nome libero non la offre", async () => {
    aperta({ ...LIBERO, online: { can_ask: false, answer: null } })
    const s = await scheda()
    expect(within(s).queryByRole("button", { name: "Cerca online" })).toBeNull()
  })

  it("il clic manda la chiave della scheda", async () => {
    aperta()
    fireEvent.click(within(await scheda()).getByRole("button", { name: "Cerca online" }))
    await waitFor(() =>
      expect(scritture().find((x) => x.url.includes("/review/objects/online"))?.corpo).toEqual({
        key: "object:ugc 12158",
      }),
    )
  })

  it("trovato: le parole della tavola, e le coordinate si usano come risposta", async () => {
    aperta({ ...LIBERO, online: { can_ask: true, answer: TROVATO } })
    const s = await scheda()
    expect(s.textContent).toContain("Non è nel catalogo dell'app. Trovato online:")
    expect(s.textContent).toContain("UGC 12158 · Z 452-45")
    expect(s.textContent).toContain("galassia · RA 22h 42m · Dec +20° 00′")
    expect(s.textContent).toContain("Sesame · SIMBAD (CDS)")
    expect(voci(s)).toContain("Usa queste coordinate")
    fireEvent.click(scelta(s, "Usa queste coordinate"))
    fireEvent.click(screen.getByRole("button", { name: /applica/i }))
    await waitFor(() =>
      expect(
        (scritture().find((x) => x.url.includes("/review/apply"))?.corpo as { objects: unknown })
          ?.objects,
      ).toEqual([{ key: "object:ugc 12158", online: true, not_an_object: false }]),
    )
  })

  it("una voce del catalogo trovata online si sceglie come le altre, e dice da dove viene", async () => {
    const voce = {
      slug: "m-31",
      name: "M 31",
      common_name: "Andromeda Galaxy",
      in_frame: null,
      type_code: null,
      source: "online" as const,
    }
    aperta({
      ...LIBERO,
      candidates: [voce],
      online: { can_ask: true, answer: { ...TROVATO, name: "M 31" } },
    })
    const s = await scheda()
    expect(voci(s)[0]).toBe("M 31 · Andromeda Galaxy / trovato online come UGC 12158 (Sesame, CDS)")
    expect(s.textContent).not.toContain("Usa queste coordinate")
  })

  it("non trovato: la frase della tavola", async () => {
    aperta({ ...LIBERO, online: { can_ask: true, answer: NIENTE } })
    expect((await scheda()).textContent).toContain(
      "Nessun oggetto con questo nome, né nel catalogo dell'app né online (Sesame, CDS). Prova con la sigla: M 31, NGC 7000, Sh2-155.",
    )
  })

  it("senza rete lo dice, e si riprova", async () => {
    aperta(LIBERO, { status: "offline", answer: null })
    const s = await scheda()
    fireEvent.click(within(s).getByRole("button", { name: "Cerca online" }))
    await waitFor(() => expect(s.textContent).toContain("Senza rete: riprova più tardi."))
    expect(within(s).getByRole("button", { name: "Cerca online" })).toBeTruthy()
  })
})
