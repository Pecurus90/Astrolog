// @vitest-environment jsdom
/**
 * Come la **Selezione dei frame** scrive misure, motivi, stati e linguette (tavola v82, `fmtS`,
 * `ST`, `SG`, `cfO`): ogni forma provata su un valore che la distingue dalle altre.
 */
import { describe, expect, it } from "vitest"

import { decimali, t } from "../src/i18n"
import {
  ALTRE_MISURE,
  CLASSE_STATO,
  CONFRONTI,
  type FrameG,
  type Gruppo,
  type Linguetta,
  MISURE,
  PILLOLA_GIUDIZIO,
  type Regola,
  SEGNO,
  SEGNO_STATO,
  cifre,
  confrontiDi,
  daScartare,
  giudizioDi,
  misuraDi,
  motiviCheScartano,
  motivo,
  nomeGruppo,
  nomeLinguetta,
  nomeMisura,
  sceltaDi,
  statoDi,
  unitaDi,
  valore,
} from "../src/SelezioneDati"

const SECONDI = "″"

function fr(campi: Partial<FrameG> = {}): FrameG {
  return {
    id: 1,
    name: "a.fits",
    night: "2025-04-28",
    start: "2025-04-28T23:00:00+02:00",
    state: "kept",
    in_scartate: false,
    verdicts: [],
    draft_state: null,
    draft_verdicts: [],
    values: { fwhm: 2.5 },
    group: "g",
    ...campi,
  } as FrameG
}

function riga(campi: Partial<Regola> = {}): Regola {
  return { measure: "fwhm", enabled: true, silent: null, ...campi } as Regola
}

describe("le misure", () => {
  it("le linguette sono quelle della tavola, nell'ordine, e le altre in tendina", () => {
    expect(MISURE.map((x) => x.k)).toEqual([
      "fwhm",
      "hfd",
      "eccentricity",
      "stars",
      "snr",
      "background",
      "gradient",
      "airmass",
      "sky_brightness",
      "altitude",
    ])
    expect(ALTRE_MISURE.map((x) => x.k)).toEqual([
      "signal_weight",
      "trails",
      "sky_rate",
      "moon_altitude",
      "moon_separation",
      "moon_illumination",
    ])
  })

  it("ogni misura ha il suo nome tradotto, una sconosciuta resta com'e'", () => {
    expect(nomeMisura("fwhm")).toBe(t("selection.m.fwhm"))
    expect(nomeMisura("stars")).toBe(t("selection.m.stars"))
    expect(misuraDi("stars").nome).toBe("selection.m.stars")
    expect(nomeMisura("xyz")).toBe("xyz")
    expect(misuraDi("xyz")).toEqual({ k: "xyz", nome: "selection.m.xyz", forma: "due", unita: "" })
  })

  it.each([
    ["stars", 1234.6, 0],
    ["altitude", 45.6, 0],
    ["moon_illumination", 65.4, 0],
    ["gradient", 1.26, 1],
    ["fwhm", 2.345, 2],
    ["airmass", 1.234, 2],
    ["sky_brightness", 19.624, 2],
    ["snr", 0.1234, 3],
    ["snr", 9.99, 3],
    ["snr", -9.99, 3],
    ["snr", 10, 1],
    ["snr", -10, 1],
    ["snr", 99.9, 1],
    ["snr", 100, 0],
    ["snr", -100, 0],
  ])("%s %d si scrive con %d decimali", (k, v, d) => {
    expect(cifre(k, v)).toBe(d)
  })

  it.each([
    ["stars", 780, false, `${decimali(780, 0)}`],
    ["background", 780, false, `${decimali(780, 0)} ADU`],
    ["trails", 2, false, decimali(2, 0)],
    ["altitude", 45, false, `${decimali(45, 0)}°`],
    ["moon_illumination", 65, false, `${decimali(65, 0)}%`],
    ["sky_brightness", 19.62, false, t("selection.u.sqm", { v: decimali(19.62, 2) })],
    ["fwhm", 4.29, true, `${decimali(4.29, 2)}${SECONDI}`],
    ["fwhm", 2.1, false, `${decimali(2.1, 2)} px`],
    ["hfd", 3.1, true, `${decimali(3.1, 2)}${SECONDI}`],
    ["gradient", 1.5, false, `${decimali(1.5, 1)} ${t("selection.u.noise")}`],
    ["sky_rate", 1.5, true, `${decimali(1.5, 2)} ADU/s`],
    ["eccentricity", 0.5, true, decimali(0.5, 2)],
  ])("%s %d (arcsec %s) si scrive %s", (k, v, arcsec, atteso) => {
    expect(valore(k, v, arcsec)).toBe(atteso)
  })

  it.each([
    ["fwhm", true, SECONDI],
    ["fwhm", false, "px"],
    ["altitude", true, "°"],
    ["moon_illumination", true, "%"],
    ["gradient", true, t("selection.u.noise")],
    ["background", true, "ADU"],
    ["stars", true, ""],
  ])("l'unita' accanto alla soglia di %s (arcsec %s) e' %s", (k, arcsec, atteso) => {
    expect(unitaDi(k, arcsec)).toBe(atteso)
  })
})

describe("i confronti", () => {
  it("quattro, con la parola della tavola e il segno a schermo", () => {
    expect(CONFRONTI).toEqual([
      [">", "selection.rules.cmp.over"],
      [">=", "selection.rules.cmp.from"],
      ["<", "selection.rules.cmp.under"],
      ["<=", "selection.rules.cmp.upTo"],
    ])
    expect(SEGNO).toEqual({ ">": ">", ">=": "≥", "<": "<", "<=": "≤" })
  })

  it("l'eccentricita' solo verso l'alto, una riga senza quantita' solo sotto", () => {
    const di = (m: string, a: number | null) => confrontiDi(m, a).map(([c]) => c)
    expect(di("eccentricity", 2)).toEqual([">", ">="])
    expect(di("eccentricity", null)).toEqual([">", ">="])
    expect(di("altitude", null)).toEqual(["<", "<="])
    expect(di("fwhm", 2.5)).toEqual([">", ">=", "<", "<="])
  })
})

describe("i motivi", () => {
  const v = { rule: "fwhm", comparison: ">", at_limit: false, value: 3.4, bound: 2.9 }

  it("misura, segno e soglia col suo valore", () => {
    expect(motivo(v as never, true)).toBe(`FWHM > ${decimali(2.9, 2)}${SECONDI}`)
    expect(motivo({ ...v, comparison: "<=" } as never, false)).toBe(`FWHM ≤ ${decimali(2.9, 2)} px`)
  })

  it("senza soglia solo misura e segno", () => {
    expect(motivo({ ...v, bound: null } as never, true)).toBe("FWHM >")
  })

  it("la formula si dice col suo nome", () => {
    expect(motivo({ ...v, rule: "formula" } as never, true)).toBe(t("selection.reason.formula"))
  })

  it("scartano solo i motivi non al limite", () => {
    const f = fr({
      verdicts: [
        { ...v, at_limit: true },
        { ...v, rule: "stars", comparison: "<", bound: 100 },
      ] as never,
    })
    expect(motiviCheScartano(f, true)).toEqual([`${t("selection.m.stars")} < ${decimali(100, 0)}`])
  })
})

describe("lo stato del frame", () => {
  it.each([
    ["kept", false, "kept", "✓", "al-segno al-sel__segno--tenuto", false, null],
    [
      "kept_by_hand",
      false,
      "keptByHand",
      "✓",
      "al-segno al-sel__segno--tenuto-mano",
      false,
      "keep",
    ],
    ["discard", false, "discard", "✕", "al-segno al-sel__segno--scartare", true, null],
    [
      "discard_by_hand",
      false,
      "discardByHand",
      "✕",
      "al-segno al-sel__segno--scartare",
      true,
      "discard",
    ],
    ["not_measured", false, "notMeasured", "?", "al-segno al-sel__segno--tenuto", false, null],
    ["discard", true, "aside", "→", "al-segno al-sel__segno--scartata", false, null],
    ["kept", true, "aside", "→", "al-segno al-sel__segno--scartata", false, null],
  ] as const)(
    "%s (in scartate %s) e' %s, segno %s, classe %s",
    (state, aside, stato, segno, classe, scartare, scelta) => {
      const f = fr({ state, in_scartate: aside })
      const s = statoDi(f)
      expect(s).toBe(stato)
      expect(SEGNO_STATO[s]).toBe(segno)
      expect(CLASSE_STATO[s]).toBe(classe)
      expect(daScartare(s)).toBe(scartare)
      expect(sceltaDi(f)).toBe(scelta)
    },
  )
})

describe("i nomi", () => {
  const l = {
    filter_name: "Ha",
    exposure_s: 300,
    gain: 100,
    offset: 50,
    binning: 2,
    shows_exposure: true,
    shows_gain: true,
    shows_offset: true,
    shows_binning: true,
  } as Linguetta

  it("la linguetta dice solo cio' che la distingue", () => {
    const parti = [
      "Ha",
      t("selection.combo.exposure", { s: "300" }),
      t("selection.combo.gain", { g: "100" }),
      t("selection.combo.offset", { o: "50" }),
      t("selection.combo.binning", { b: "2" }),
    ]
    expect(nomeLinguetta(l)).toBe(parti.join(" · "))
    expect(
      nomeLinguetta({
        ...l,
        shows_exposure: false,
        shows_gain: false,
        shows_offset: false,
        shows_binning: false,
      }),
    ).toBe("Ha")
    expect(nomeLinguetta({ ...l, exposure_s: null, gain: null, offset: null, binning: null })).toBe(
      "Ha",
    )
    expect(
      nomeLinguetta({
        ...l,
        filter_name: null,
        shows_exposure: false,
        shows_gain: false,
        shows_offset: false,
        shows_binning: false,
      }),
    ).toBe(t("filters.none"))
  })

  it("il gruppo per esteso, senza le parti che mancano", () => {
    const g = {
      object_name: "M 31",
      setup_name: "Askar",
      filter_name: "L",
      exposure_s: 300,
      gain: 100,
    } as Gruppo
    expect(nomeGruppo(g)).toBe(
      [
        "M 31",
        "Askar",
        "L",
        t("selection.combo.exposure", { s: "300" }),
        t("selection.combo.gain", { g: "100" }),
      ].join(" · "),
    )
    expect(
      nomeGruppo({ ...g, setup_name: null, filter_name: null, exposure_s: null, gain: null }),
    ).toBe(["M 31", t("filters.none")].join(" · "))
  })
})

describe("il giudizio di una riga", () => {
  it("spenta, fuori, al limite, dentro, e null quando la riga non lo dice", () => {
    const fuori = { rule: "fwhm", comparison: ">", at_limit: false, value: 3, bound: 2 }
    expect(giudizioDi(fr({ verdicts: [fuori] as never }), riga({ enabled: false }))).toBe("spenta")
    expect(giudizioDi(fr({ verdicts: [fuori] as never }), riga())).toBe("fuori")
    expect(giudizioDi(fr({ verdicts: [{ ...fuori, at_limit: true }] as never }), riga())).toBe(
      "limite",
    )
    expect(giudizioDi(fr({ verdicts: [{ ...fuori, rule: "snr" }] as never }), riga())).toBe(
      "dentro",
    )
    expect(giudizioDi(fr(), riga())).toBe("dentro")
    expect(giudizioDi(fr({ state: "not_measured" }), riga())).toBeNull()
    expect(giudizioDi(fr({ values: {} }), riga())).toBeNull()
    expect(giudizioDi(fr(), riga({ silent: "few" } as never))).toBeNull()
  })

  it("ogni giudizio ha la sua pillola", () => {
    expect(PILLOLA_GIUDIZIO).toEqual({
      dentro: { es: "buona", s: "✓", t: "selection.verdict.in" },
      limite: { es: "avviso", s: "!", t: "selection.verdict.limit" },
      fuori: { es: "no", s: "✕", t: "selection.verdict.out" },
      spenta: { es: "spenta", s: "", t: "selection.verdict.off" },
    })
  })
})
