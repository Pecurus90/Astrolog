// @vitest-environment jsdom
/**
 * Le parole della **Dashboard** (`src/DashboardDati.ts`): ogni ramo di cio' che `/tonight` e
 * `/weather` scrivono diventa la frase esatta della tavola v79. Le soglie dei 0,05 h sono della
 * tavola (`posaOre`): sotto non si scrive niente.
 */
import { describe, expect, it } from "vitest"

import {
  type Breve,
  type NotteMeteo,
  bandeDellaPosa,
  cieloDellaNotte,
  esitoDellaNotte,
  latiDellaRipresa,
  nomeDellaBanda,
  orePosa,
  oreDellaNotte,
  pillolaDellaNotte,
  ripresaDellaNotte,
  ripresaDiStanotte,
  sottoDellaNotte,
} from "../src/DashboardDati"
import type { TonightOut as Stanotte } from "../src/api/tipi"
import { STANOTTE_PIENA } from "./dashboard-banco"
import { misura } from "./meteo-banco"

const s = (campi: Record<string, unknown> = {}) =>
  ({ ...STANOTTE_PIENA, ...campi }) as unknown as Stanotte
const w = (campi: Record<string, unknown> = {}) =>
  ({ ...STANOTTE_PIENA.weather, ...campi }) as unknown as Breve
const n = (campi: Record<string, unknown> = {}) =>
  ({
    trend: false,
    dark_s: 32400,
    exposure_s: 14400,
    sky_word: "clear",
    cloud_total_pct: 12,
    cloud_shown_pct: 12,
    measures: [],
    usable_since: null,
    usable_until: null,
    ...campi,
  }) as unknown as NotteMeteo

describe("la testa della notte", () => {
  it("la pillola: segno e parola per ogni verdetto", () => {
    expect(pillolaDellaNotte("go")).toEqual({ esito: 0, testo: "✓ notte buona" })
    expect(pillolaDellaNotte("marginal")).toEqual({ esito: 1, testo: "! notte incerta" })
    expect(pillolaDellaNotte("nogo")).toEqual({ esito: 2, testo: "✕ notte non adatta" })
  })

  it("le ore di posa: sotto 0,05 nessuna", () => {
    expect(orePosa(179)).toBe("Nessuna ora")
    expect(orePosa(180)).toBe("< 6 min")
    expect(orePosa(16704)).toBe("4 h 38")
  })

  it("le bande: tutte e due, solo stretta, o niente", () => {
    const b = (
      exposure_s: number | null,
      broadband_exposure_s: number | null,
      narrowband_exposure_s: number | null,
    ) => bandeDellaPosa({ exposure_s, broadband_exposure_s, narrowband_exposure_s })
    expect(b(16560, 11160, 5400)).toBe("3 h 06 in banda larga, 1 h 30 consigliata banda stretta")
    expect(b(360, 180, 180)).toBe("< 6 min in banda larga, < 6 min consigliata banda stretta")
    expect(b(5400, 179, 5400)).toBe("consigliata banda stretta")
    expect(b(5400, null, 5400)).toBe("consigliata banda stretta")
    expect(b(179, 0, 180)).toBe("")
    expect(b(10800, 10800, 179)).toBe("")
    expect(b(null, null, null)).toBe("")
  })

  it("sotto il numero: bande, buio, trasparenza, aerosol, modelli e vento in quota", () => {
    expect(sottoDellaNotte(s(), w())).toBe(
      "3 h 06 in banda larga, 1 h 30 consigliata banda stretta · buio 20:48–05:48 · senza Luna 20:48–23:40 · trasparenza media 78/100 · 3 modelli d'accordo su 4 · vento a 700 hPa 15 km/h, meno vento in 2 notti su 10 dell'ultimo anno",
    )
    expect(
      sottoDellaNotte(
        s({ chart: null, moonless_dark: [] }),
        w({
          exposure_s: 0,
          broadband_exposure_s: 0,
          narrowband_exposure_s: 0,
          transparency: 77.5,
          without_aerosol: true,
          verdict: "marginal",
          wind_700hpa_tenths: null,
        }),
      ),
    ).toBe(
      "trasparenza media 78/100 · senza aerosol · 1 modello d'accordo su 4 · vento a 700 hPa 15 km/h",
    )
    expect(
      sottoDellaNotte(
        s({ chart: null, moonless_dark: [] }),
        w({
          exposure_s: 0,
          broadband_exposure_s: 0,
          narrowband_exposure_s: 0,
          transparency: null,
          verdict: null,
          wind_700hpa_kmh: null,
        }),
      ),
    ).toBe("")
  })

  it("a notte non adatta dice la prossima notte buona, con le ore se non e' tendenza", () => {
    const coperta = w({
      exposure_s: 0,
      broadband_exposure_s: 0,
      narrowband_exposure_s: 0,
      transparency: null,
      verdict: "nogo",
      wind_700hpa_kmh: null,
    })
    const vuota = { chart: null, moonless_dark: [] }
    const buona = { night: "2026-10-02", exposure_s: 30384 }
    expect(sottoDellaNotte(s({ ...vuota, next_good: buona }), coperta)).toBe(
      "la prossima notte buona è venerdì 2, con 8 h 26 di posa · 0 modelli d'accordo su 4",
    )
    expect(
      sottoDellaNotte(s({ ...vuota, next_good: { ...buona, exposure_s: null } }), coperta),
    ).toBe("la prossima notte buona è venerdì 2 · 0 modelli d'accordo su 4")
    expect(sottoDellaNotte(s({ ...vuota, next_good: null }), coperta)).toBe(
      "0 modelli d'accordo su 4",
    )
    // incerta: la tavola la dice solo a notte non adatta
    expect(
      sottoDellaNotte(s({ ...vuota, next_good: buona }), { ...coperta, verdict: "marginal" }),
    ).not.toContain("prossima")
  })
})

describe("la ripresa", () => {
  it("stanotte: il tipo scritto dal backend, quando la Luna e' nel buio", () => {
    const tipo = (shooting_kind: "broadband" | "narrowband" | "mixed" | null) =>
      ripresaDiStanotte(s({ shooting_kind }))?.tipo
    expect(tipo("broadband")).toBe("larga")
    expect(tipo("narrowband")).toBe("stretta")
    expect(tipo("mixed")).toBe("mista")
    expect(tipo(null)).toBeUndefined()
    expect(ripresaDiStanotte(s({ moon_in_dark: null }))).toBeNull()
    expect(ripresaDiStanotte(s())?.testo).toBe("dopo le 23:40 consigliata banda stretta")
  })

  it("il nome della banda", () => {
    expect(nomeDellaBanda("broadband")).toBe("banda larga")
    expect(nomeDellaBanda("narrowband")).toBe("consigliata banda stretta")
  })

  it("le due tessere: ore e tratti di ogni banda, o nessuna ora una volta sola", () => {
    expect(latiDellaRipresa(s())).toEqual([
      { tipo: "larga", nome: "banda larga", v: "2 h 52", sotto: "20:48–23:40" },
      { tipo: "stretta", nome: "consigliata banda stretta", v: "6 h 08", sotto: "23:40–05:48" },
    ])
    const due = s({
      shooting: [
        {
          band: "broadband",
          starts_at: "2026-09-30T20:48:00+02:00",
          ends_at: "2026-09-30T21:00:00+02:00",
          seconds: 720,
        },
        {
          band: "broadband",
          starts_at: "2026-10-01T04:00:00+02:00",
          ends_at: "2026-10-01T05:48:00+02:00",
          seconds: 6480,
        },
      ],
      broadband_dark_s: 7200,
      narrowband_dark_s: 0,
    })
    expect(latiDellaRipresa(due)).toEqual([
      { tipo: "larga", nome: "banda larga", v: "2 h", sotto: "20:48–21:00 · 04:00–05:48" },
      {
        tipo: "stretta",
        nome: "consigliata banda stretta",
        v: "nessuna ora",
        sotto: "",
      },
    ])
    expect(
      latiDellaRipresa(s({ shooting: null, broadband_dark_s: null, narrowband_dark_s: null }))[0],
    ).toMatchObject({ v: "nessuna ora", sotto: "" })
  })

  it("le prossime notti: il tipo scritto dal backend, accanto alle ore di posa", () => {
    type Tipo = "broadband" | "narrowband" | "mixed" | null
    const r = (shooting: Tipo, exposure_s: number | null, larga = 0, stretta = 0) =>
      ripresaDellaNotte(
        w({
          shooting,
          exposure_s,
          broadband_exposure_s: larga,
          narrowband_exposure_s: stretta,
        }),
      )
    expect(r("broadband", 30240)).toEqual({ tipo: "larga", testo: "banda larga tutta la notte" })
    expect(r("narrowband", 7200)).toEqual({ tipo: "stretta", testo: "consigliata banda stretta" })
    expect(r("mixed", 14400, 9000, 5400)).toEqual({
      tipo: "mista",
      testo: "2 h 30 in banda larga, 1 h 30 consigliata banda stretta",
    })
    expect(r("mixed", 179)).toBeNull()
    expect(r("broadband", null)).toBeNull()
    expect(r(null, 14400)).toBeNull()
  })
})

describe("le prossime notti in parole", () => {
  it("l'esito: la parola del verdetto, o senza meteo", () => {
    expect(esitoDellaNotte(w({ verdict: "go" }))).toEqual({ esito: 0, testo: "buona" })
    expect(esitoDellaNotte(w({ verdict: "marginal" }))).toEqual({ esito: 1, testo: "incerta" })
    expect(esitoDellaNotte(w({ verdict: "nogo" }))).toEqual({ esito: 2, testo: "non adatta" })
    expect(esitoDellaNotte(w({ verdict: null }))).toEqual({
      esito: "mancante",
      testo: "senza meteo",
    })
  })

  it("le ore: tendenza, nessuna, o le ore col tratto", () => {
    expect(oreDellaNotte(n({ trend: true, dark_s: 32400 }))).toBe("9 h di buio · tendenza")
    expect(oreDellaNotte(n({ exposure_s: 179 }))).toBe("nessuna ora di posa")
    expect(oreDellaNotte(n({ exposure_s: null }))).toBe("nessuna ora di posa")
    expect(oreDellaNotte(n({ exposure_s: 180 }))).toBe("< 6 min di posa")
    expect(
      oreDellaNotte(
        n({
          exposure_s: 30240,
          usable_since: "2026-10-02T21:00:00+02:00",
          usable_until: "2026-10-03T06:00:00+02:00",
        }),
      ),
    ).toBe("8 h 24 di posa · 21–06")
    expect(oreDellaNotte(n({ exposure_s: 30240, usable_since: "2026-10-02T21:00:00+02:00" }))).toBe(
      "8 h 24 di posa",
    )
  })

  it("il cielo: la parola, la copertura e la pioggia che arriva", () => {
    expect(cieloDellaNotte(n({ sky_word: null }))).toBe("Nuvole non disponibili")
    expect(cieloDellaNotte(n({ sky_word: "overcast", cloud_shown_pct: 96 }))).toBe("Coperto · 96%")
    expect(cieloDellaNotte(n({ cloud_shown_pct: null }))).toBe("Sereno")
    expect(
      cieloDellaNotte(
        n({
          sky_word: "overcast",
          cloud_shown_pct: 96,
          measures: [
            misura("rain", { level: "marginal", since: "2026-10-01T20:00:00+02:00" }),
            misura("rain", { level: "nogo", since: "2026-10-01T23:00:00+02:00" }),
          ],
        }),
      ),
    ).toBe("Coperto · 96%, pioggia dalle 23")
    expect(
      cieloDellaNotte(
        n({ measures: [misura("wind", { level: "nogo", since: "2026-10-01T23:00:00+02:00" })] }),
      ),
    ).toBe("Sereno · 12%")
  })
})
