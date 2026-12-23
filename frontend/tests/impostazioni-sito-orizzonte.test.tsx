// @vitest-environment jsdom
/**
 * Impostazioni › Siti, l'orizzonte (tavola v82, 51-58 e 79-90): la riga di *Il sito* coi suoi
 * tre stati e la carta *L'orizzonte a 360°*. Si prova cio' che la lettura del codice non prende:
 * che il file va al server col suo nome, che un file illeggibile lo dice e lascia l'azione, e che
 * la lettura di una direzione segue le frecce e l'altezza minima del Planner.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { SiteOut as Sito } from "../src/api/tipi"
import {
  SALUTE,
  SITO_DI_CASA,
  SPINA,
  STANOTTE,
  chiamate,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  vai,
} from "./banco"

afterEach(pulisci)

// Un muro a 45 gradi a est, 10 altrove: profilo a ogni grado come lo scrive il server
const PROFILO = Array.from({ length: 360 }, (_, az) => (az >= 60 && az <= 120 ? 45 : 10))
const CON: Sito = {
  ...SITO_DI_CASA,
  horizon: {
    file: {
      name: "Cima Ekar.hrz",
      points: 7,
      imported_at: "2026-10-19T20:00:00+00:00",
      imported_day: null,
    },
    table: null,
    low_deg: PROFILO,
    from_deg: PROFILO,
    high_deg: null,
    to_deg: null,
  },
}

function app(sito: Sito, piu: Record<string, { stato: number; corpo: unknown }> = {}) {
  rispondi({
    ...STANOTTE,
    ...piu,
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    "/api/v1/sites": {
      stato: 200,
      corpo: {
        items: [sito],
        total: 1,
        limit: 100,
        offset: 0,
        sqm_range: { min: 7, max: 23 },
        margin_range: { min: 0, max: 45 },
      },
    },
    ...SPINA,
  })
}

async function apri(sito: Sito, piu = {}) {
  app(sito, piu)
  await disegna()
  vai("/impostazioni/siti")
  return screen.findByRole("region", { name: "Il sito" })
}

const file = (nome: string) => new File(["0 10\n90 45\n"], nome, { type: "text/plain" })

describe("Impostazioni / Siti / Orizzonte", () => {
  it("senza orizzonte: lo dice, e c'e' solo Importa file", async () => {
    const carta = await apri(SITO_DI_CASA)
    expect(within(carta).getByText("Nessun orizzonte.")).toBeTruthy()
    expect(within(carta).getByText("Importa il .hrz")).toBeTruthy()
    expect(within(carta).queryByText("Togli il .hrz")).toBeNull()
    expect(within(carta).getByText(".hrz di N.I.N.A. · bordo basso")).toBeTruthy()
  })

  it("importato: il file, i punti e il giorno; Sostituisci e Togli", async () => {
    const carta = await apri(CON)
    expect(within(carta).getByText("Cima Ekar.hrz")).toBeTruthy()
    expect(within(carta).getByText(/^7 righe · importato il 19 ott/)).toBeTruthy()
    expect(within(carta).getByText("Sostituisci il .hrz")).toBeTruthy()
    expect(within(carta).getByText("Togli il .hrz")).toBeTruthy()
  })

  it("importato oggi si dice oggi", async () => {
    const carta = await apri({
      ...CON,
      horizon: { ...CON.horizon!, file: { ...CON.horizon!.file!, imported_day: "today" } },
    })
    expect(within(carta).getByText("7 righe · importato oggi")).toBeTruthy()
  })

  it("il file scelto va al server col suo nome", async () => {
    await apri(SITO_DI_CASA, { "PUT /api/v1/sites/1/horizon": { stato: 200, corpo: CON } })
    fireEvent.change(screen.getByLabelText("File .hrz dell'orizzonte del sito"), {
      target: { files: [file("Casa.hrz")] },
    })
    await waitFor(() =>
      expect(
        scritture().some(
          (s) => s.metodo === "PUT" && s.url.includes("/api/v1/sites/1/horizon?name=Casa.hrz"),
        ),
      ).toBe(true),
    )
  })

  it("un file che non si legge lo dice, e lascia Importa file", async () => {
    const carta = await apri(SITO_DI_CASA, {
      "PUT /api/v1/sites/1/horizon": {
        stato: 422,
        corpo: { detail: { code: "horizon_unreadable" } },
      },
    })
    fireEvent.change(screen.getByLabelText("File .hrz dell'orizzonte del sito"), {
      target: { files: [file("Rotto.txt")] },
    })
    expect(
      await within(carta).findByText("File non leggibile: servono righe «azimut altezza»."),
    ).toBeTruthy()
    expect(within(carta).getByText("Importa il .hrz")).toBeTruthy()
  })

  it("se AstroLog non risponde la colpa non e' del file", async () => {
    const carta = await apri(SITO_DI_CASA, {
      "PUT /api/v1/sites/1/horizon": { stato: 500, corpo: {} },
    })
    fireEvent.change(screen.getByLabelText("File .hrz dell'orizzonte del sito"), {
      target: { files: [file("Casa.hrz")] },
    })
    expect(
      await screen.findByText("Impostazione non salvata: AstroLog non risponde, riprova."),
    ).toBeTruthy()
    expect(
      within(carta).queryByText("File non leggibile: servono righe «azimut altezza»."),
    ).toBeNull()
  })

  it("un file che non si legge al posto di uno importato: l'avviso accanto al file che resta", async () => {
    const carta = await apri(CON, {
      "PUT /api/v1/sites/1/horizon": {
        stato: 422,
        corpo: { detail: { code: "horizon_unreadable" } },
      },
    })
    fireEvent.change(screen.getByLabelText("File .hrz dell'orizzonte del sito"), {
      target: { files: [file("Rotto.txt")] },
    })
    expect(
      await within(carta).findByText("File non leggibile: servono righe «azimut altezza»."),
    ).toBeTruthy()
    expect(within(carta).getByText("Cima Ekar.hrz")).toBeTruthy()
    expect(within(carta).getByText("Sostituisci il .hrz")).toBeTruthy()
  })

  it("Togli chiede al server di togliere l'orizzonte", async () => {
    await apri(CON, { "DELETE /api/v1/sites/1/horizon": { stato: 200, corpo: SITO_DI_CASA } })
    fireEvent.click(await screen.findByText("Togli il .hrz"))
    await waitFor(() =>
      expect(
        scritture().some((s) => s.metodo === "DELETE" && s.url.endsWith("/api/v1/sites/1/horizon")),
      ).toBe(true),
    )
  })

  it("la carta a 360 gradi legge la direzione: a est il muro, piu' in la' l'altezza minima", async () => {
    await apri(CON)
    const disegno = await screen.findByRole("slider", {
      name: "Orizzonte del sito a 360°. Frecce: un grado. Maiusc e frecce: 15°.",
    })
    expect(disegno.getAttribute("aria-valuetext")).toBe(
      "Est 90°: bordo basso 45° · libero fino allo zenit",
    )
    fireEvent.keyDown(disegno, { key: "ArrowRight", shiftKey: true })
    fireEvent.keyDown(disegno, { key: "ArrowRight", shiftKey: true })
    expect(disegno.getAttribute("aria-valuetext")).toBe(
      "Sud-est 120°: bordo basso 45° · libero fino allo zenit",
    )
    fireEvent.keyDown(disegno, { key: "ArrowRight" })
    expect(disegno.getAttribute("aria-valuetext")).toBe(
      "Sud-est 121°: bordo basso 10° (conta l'altezza minima, 30°) · libero fino allo zenit",
    )
    expect(screen.getByText("altezza minima, deep sky: 30° · dal Planner")).toBeTruthy()
    expect(
      screen.getByText("tratto spesso = la sagoma supera la linea: conta la sagoma"),
    ).toBeTruthy()
  })

  it("senza orizzonte la carta lo dice e resta l'altezza minima", async () => {
    await apri(SITO_DI_CASA)
    const disegno = await screen.findByRole("slider")
    expect(disegno.getAttribute("aria-valuetext")).toBe("Nessun orizzonte.")
    expect(screen.queryByText("sagoma degli ostacoli")).toBeNull()
    expect(chiamate().some((u) => u.includes("/api/v1/settings"))).toBe(true)
  })
})
