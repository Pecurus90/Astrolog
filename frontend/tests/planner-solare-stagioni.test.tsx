// @vitest-environment jsdom
/**
 * **Le prossime opposizioni** (`sistema-solare.md`, passo 46.6): una sotto l'altra, col diametro e
 * l'altezza al meridiano dal sito; un clic porta la data li'.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Corpo, StagioneDelPianeta } from "../src/api/solare"
import { type Voce, chiamate, pulisci } from "./banco"
import { apriPlanner } from "./planner-pagina-banco"

afterEach(pulisci)

const ORA = "2027-01-02T22:00+01:00"
const dati = (body: Corpo) => ({
  state: "ready",
  body,
  at: ORA,
  site: "Casa",
  timezone: "Europe/Rome",
  min_altitude_deg: 30,
  tonight: { night: "2026-12-29", ends_at: "2026-12-30T06:50:00+00:00" },
  bodies: [{ key: body, altitude_deg: 50, usable: true }],
  face: null,
  here: {
    altitude_deg: 50,
    azimuth_deg: 180,
    corrector: false,
    daylight: false,
    best: null,
    highest: null,
    seeing_state: "not_visible",
    days: [],
    curve: [{ at: ORA, altitude_deg: 50, floor_deg: 30, usable: true, seeing_arcsec: null }],
    bands: [],
    red_spot: [],
    moons: [],
  },
})
const opposizione = (altro: Partial<StagioneDelPianeta>): StagioneDelPianeta => ({
  kind: "opposition",
  at: "2035-09-15T21:38+02:00",
  elongation_deg: 175,
  diameter_arcsec: 24.53,
  lit_pct: 100,
  top_at: "2035-09-16T01:19+02:00",
  top_altitude_deg: 36.9,
  usable: true,
  ...altro,
})
const si = (corpo: unknown): Voce => ({ stato: 200, corpo })
const apri = (corpo: Corpo, seasons: StagioneDelPianeta[]) =>
  apriPlanner(`/planner?formato=desktop&corpo=body:${corpo}`, {
    [`/planner/bodies/${corpo}/seasons`]: si({ min_altitude_deg: 30, seasons }),
    [`/planner/bodies/${corpo}`]: si(dati(corpo)),
    "/planner/moon/terminator": si({ features: [], highest_sun_deg: 10 }),
    "/planner/globes": si({ maps: [], rings_from: 1, rings_to: 2 }),
    "/api/v1/gear": si({ rigs: [] }),
  })
const carta = (name: string) => screen.findByRole("region", { name })

describe("le stagioni di un pianeta in fila", () => {
  it("giorno, diametro e altezza; bassa sotto la soglia, e chi non sorge", async () => {
    await apri("mars", [
      opposizione({
        at: "2033-06-28T03:29+02:00",
        diameter_arcsec: 21.92,
        top_altitude_deg: 17.2,
        usable: false,
      }),
      opposizione({}),
      opposizione({ at: "2050-08-14T09:50+02:00", top_altitude_deg: -0.4, usable: false }),
    ])
    const righe = within(await carta("Le prossime opposizioni")).getAllByRole("link")
    expect(righe.map((r) => r.textContent)).toEqual([
      "28 giugno 203321,9\u2033basso, a 17\u00b0",
      "15 settembre 203524,5\u2033a 37\u00b0",
      "14 agosto 205024,5\u2033non sorge",
    ])
  })

  it("Mercurio e Venere: da che parte del Sole e quanto illuminati", async () => {
    await apri("venus", [
      opposizione({ kind: "elongation", elongation_deg: -47, lit_pct: 50.4 }),
      opposizione({ kind: "elongation", at: ORA, elongation_deg: 46.1, lit_pct: 49.6 }),
    ])
    const c = within(await carta("Le prossime massime elongazioni"))
    c.getByText("di mattina, 47\u00b0 dal Sole \u00b7 50% illuminato")
    c.getByText("di sera, 46\u00b0 dal Sole \u00b7 50% illuminato")
  })

  it("un clic porta la data a quando e' piu' alto, e la riga resta accesa", async () => {
    await apri("mars", [opposizione({})])
    const riga = within(await carta("Le prossime opposizioni")).getByRole("link")
    expect(riga.getAttribute("aria-current")).toBeNull()
    fireEvent.click(riga)
    await waitFor(() =>
      expect(
        chiamate().some((u) => u.includes(`at=${encodeURIComponent("2035-09-16T01:19+02:00")}`)),
      ).toBe(true),
    )
    await waitFor(() =>
      expect(screen.getByRole("link", { current: true }).textContent).toContain("2035"),
    )
  })

  it("la Luna non ne ha, e non si chiedono", async () => {
    await apri("moon", [])
    await carta("Quando")
    expect(chiamate().some((u) => u.includes("/seasons"))).toBe(false)
  })
})
