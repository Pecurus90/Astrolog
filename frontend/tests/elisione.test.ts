/**
 * L'articolo davanti a una percentuale si elide dove il numero si legge con vocale: otto, undici,
 * ottanta (glossario, `illumination_pct`).
 */
import { describe, expect, it } from "vitest"

import { t } from "../src/i18n"

describe("l'articolo davanti a una percentuale", () => {
  it.each([
    [8, "illuminata all'8%"],
    [11, "illuminata all'11%"],
    [83, "illuminata all'83%"],
    [50, "illuminata al 50%"],
    [100, "illuminata al 100%"],
  ])("con %i si scrive come si legge", (pct, atteso) => {
    expect(t("tonight.illuminated", { pct })).toBe(atteso)
  })

  it("vale per ogni articolo, anche nel mezzo della frase", () => {
    expect(t("dashboard.moon.detail.legend", { buona: 8, limite: 85 })).toContain(
      "Luna fino all'8%, al limite fino all'85%",
    )
    expect(t("ui.moonCalendar.good", { pct: 11 })).toBe("banda larga buona, Luna fino all'11%")
  })

  it("110 si legge centodieci, e l'articolo resta intero", () => {
    expect(t("tonight.illuminated", { pct: 110 })).toBe("illuminata al 110%")
  })
})

describe("la a davanti a un mese con vocale prende la d (#137)", () => {
  it.each([
    ["agosto", "La Dashboard te lo ricorda ad agosto"],
    ["aprile", "La Dashboard te lo ricorda ad aprile"],
    ["ottobre", "La Dashboard te lo ricorda ad ottobre"],
    ["marzo", "La Dashboard te lo ricorda a marzo"],
  ])("con %s", (mese, atteso) => {
    expect(t("planner.season.note.waiting", { mese })).toBe(atteso)
  })

  it("anche in testa alla frase; da e di restano come sono", () => {
    expect(t("planner.year.one", { mese: "agosto" })).toBe("Ad agosto")
    expect(t("planner.season.waiting", { mese: "agosto" })).toBe("in attesa · da agosto")
    expect(t("planner.season.night", { mese: "aprile" })).toBe("Una notte di aprile")
  })
})

describe("l'articolo davanti a una data", () => {
  it.each([
    ["8 dicembre 2026", "Progetto finito l'8 dicembre 2026"],
    ["11 marzo 2026", "Progetto finito l'11 marzo 2026"],
    ["1 giugno 2025", "Progetto finito l'1 giugno 2025"],
    ["12 febbraio 2026", "Progetto finito il 12 febbraio 2026"],
    ["18 aprile 2026", "Progetto finito il 18 aprile 2026"],
  ])("con %s si scrive come si legge", (data, atteso) => {
    expect(t("object.project.finished", { data })).toBe(atteso)
  })

  it("vale per ogni articolo: dal, al, del", () => {
    expect(t("object.period", { da: "8 marzo", a: "11 aprile 2026", n: 3 })).toBe(
      "dall'8 marzo all'11 aprile 2026 · 3 notti",
    )
    expect(t("selection.summary.night", { data: "1 ottobre" })).toBe("Notte dell'1 ottobre")
  })
})
