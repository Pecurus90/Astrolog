/**
 * Il banco del **Meteo**: le notti di prova e i gesti con cui si arriva alla pagina.
 *
 * Sta qui perche' lo usano la pagina larga (`meteo.test.tsx`) e quella del telefono
 * (`meteo-telefono.test.tsx`): due copie di un banco un giorno raccontano due previsioni.
 */
import { fireEvent, screen } from "@testing-library/react"

import { SALUTE, SPINA, STANOTTE, type Voce, disegna, impostazioni, rispondi } from "./banco"

const MODELLI = ["best_match", "ecmwf_ifs025", "icon_seamless", "gfs_seamless"]

export const GIUDIZI = {
  cloud: "go", cloud_low: "go", rain: "go", gust: "go", wind: "go", condensation: "go",
  jet: "go", seeing: null, aerosol: null, moon: null, visibility: "go",
}

export function ora(at: string, sky: string, campi: Record<string, unknown> = {}) {
  return {
    at,
    sky,
    cloud_total_pct: 0,
    cloud_low_pct: 0,
    cloud_mid_pct: 0,
    cloud_high_pct: 0,
    temperature_c: 12,
    humidity_pct: 60,
    dew_point_c: 4,
    wind_kmh: 5,
    wind_gust_kmh: 10,
    precip_mm: 0,
    visibility_km: 12,
    wind_700hpa_kmh: 30,
    wind_250hpa_kmh: 120,
    seeing_arcsec: null,
    aerosol_optical_depth: 0.12,
    dust_ugm3: null,
    moon_illumination_pct: null,
    dew_spread_c: 8,
    levels: GIUDIZI,
    shown: true,
    judged: sky === "dark",
    ...campi,
  }
}

export function misura(code: string, campi: Record<string, unknown> = {}) {
  return {
    code, level: null, weighs: false, value: null, peak: null, peak_at: null, peak_until: null,
    spans: [], axis_min: 0, axis_max: 100, axis_curve: "linear", since: null, until: null, hours: 0, known_hours: 3,
    known_since: null, known_until: null, known_from_start: false, known_to_end: false, estimated_from: null,
    ...campi,
  }
}

// judged: inside the window the backend judged; the dark one by default, as NOTTE's window
export function banda(kind: string, starts_at: string, ends_at: string, judged = kind === "dark") {
  return { kind, starts_at, ends_at, judged }
}

// the bands cover shown_from..shown_until, as the backend writes them
const FASCE = [
  banda("day", "2026-09-26T19:00:00+02:00", "2026-09-26T19:20:00+02:00"),
  banda("civil", "2026-09-26T19:20:00+02:00", "2026-09-26T19:50:00+02:00"),
  banda("nautical", "2026-09-26T19:50:00+02:00", "2026-09-26T20:25:00+02:00"),
  banda("astronomical", "2026-09-26T20:25:00+02:00", "2026-09-26T21:00:00+02:00"),
  banda("dark", "2026-09-26T21:00:00+02:00", "2026-09-26T23:00:00+02:00"),
]

export const NOTTE = {
  night: "2026-09-26",
  trend: false,
  agreement: { go: 1, marginal: 3, nogo: 0, unknown: 0, total: 4 },
  wind_700hpa_kmh: 42,
  wind_700hpa_tenths: 8,
  verdict: "marginal",
  cloud_total_pct: 40,
  cloud_shown_pct: 40,
  usable_hours: 3,
  usable_since: "2026-09-26T23:00:00+02:00",
  usable_until: "2026-09-27T02:00:00+02:00",
  window: "dark",
  window_hours: 8,
  dark_s: 28800,
  exposure_s: 10800,
  broadband_exposure_s: 10800,
  narrowband_exposure_s: 0,
  transparency: 64,
  without_aerosol: false,
  shown_from: "2026-09-26T19:00:00+02:00",
  shown_until: "2026-09-26T23:00:00+02:00",
  sky_bands: FASCE,
  events: [] as unknown[],
  setups: [] as unknown[],
  measures: [
    misura("cloud", { level: "marginal", value: 40, peak: 80, peak_at: "2026-09-26T22:00:00+02:00", peak_until: "2026-09-26T23:00:00+02:00" }),
    misura("cloud_low", { level: "go", value: 5 }),
    misura("wind", {
      level: "nogo",
      weighs: true,
      value: 20,
      axis_max: 45,
      spans: [
        { level: "marginal", since: "2026-09-26T20:00:00+02:00", until: "2026-09-26T21:00:00+02:00", hours: 1 },
        { level: "nogo", since: "2026-09-26T21:00:00+02:00", until: "2026-09-26T23:00:00+02:00", hours: 2 },
      ],
      since: "2026-09-26T21:00:00+02:00",
      until: "2026-09-26T23:00:00+02:00",
      hours: 2,
    }),
    misura("gust", { level: "go", peak: 35, peak_at: "2026-09-26T22:00:00+02:00", peak_until: "2026-09-26T23:00:00+02:00" }),
    misura("rain", { level: "go", value: 0, peak: 0, axis_max: 1.5 }),
    misura("seeing", { known_hours: 0 }),
    misura("aerosol", { level: "go", value: 0.05, axis_max: 0.2 }),
    misura("temperature", { value: 5, axis_min: 4, axis_max: 12 }),
    misura("dew_point", { value: 4 }),
    misura("visibility", { level: "go", value: 12, peak: 12, axis_max: 12 }),
    misura("dust", { value: 2, axis_max: 4 }),
    misura("wind_700", { value: 42 }),
  ],
  hours: [
    ora("2026-09-26T12:00:00+02:00", "day", { shown: false }),
    ora("2026-09-26T19:00:00+02:00", "civil"),
    // un'ora senza vento non ha nemmeno il suo giudizio
    ora("2026-09-26T22:00:00+02:00", "dark", { wind_kmh: null, wind_gust_kmh: 35, levels: { ...GIUDIZI, wind: null } }),
    ora("2026-09-26T23:00:00+02:00", "dark"),
  ],
}

export const TENDENZA = {
  ...NOTTE,
  night: "2026-09-29",
  trend: true,
  usable_hours: null,
  usable_since: null,
  usable_until: null,
  verdict: "go",
  agreement: { go: 2, marginal: 1, nogo: 1, unknown: 0, total: 4 },
  sky_word: "scattered",
  shown_from: "2026-09-29T19:00:00+02:00",
  shown_until: "2026-09-30T07:00:00+02:00",
  sky_bands: [
    banda("day", "2026-09-29T19:00:00+02:00", "2026-09-29T19:20:00+02:00"),
    banda("dark", "2026-09-29T19:20:00+02:00", "2026-09-30T06:40:00+02:00"),
    banda("day", "2026-09-30T06:40:00+02:00", "2026-09-30T07:00:00+02:00"),
  ],
  measures: [],
  hours: [],
}

const H = (ora: string) => `2026-09-26T${ora}:00+02:00`

/** Un giorno per il Sole: mattina limpida, nuvole dalle 10, il seeing migliore alle 09. */
export const GIORNO = {
  day: "2026-09-26",
  relative: "today",
  trend: false,
  verdict: "go",
  transparency: 48,
  cloud_total_pct: 45,
  sky_word: "scattered",
  cloud_shown_pct: 45,
  window_hours: 4,
  good_hours: 2,
  good_spans: [{ level: "go", since: H("08:00"), until: H("10:00"), hours: 2 }],
  seeing_best: { since: H("09:00"), until: H("10:00"), arcsec: 1.4 },
  without_aerosol: false,
  shown_from: H("07:00"),
  shown_until: H("12:00"),
  sunrise: H("07:05"),
  sunset: H("19:03"),
  sun_up_s: 43080,
  sky_bands: [
    banda("civil", H("07:00"), H("07:05"), false),
    banda("day", H("07:05"), H("12:00"), true),
  ],
  sun_track: [
    { at: H("07:00"), altitude_deg: -1.8 },
    { at: H("08:00"), altitude_deg: 9.4 },
    { at: H("12:00"), altitude_deg: 41.6 },
  ],
  agreement: { go: 3, marginal: 1, nogo: 0, unknown: 0, total: 4 },
  measures: [
    misura("cloud", { level: "marginal", value: 45 }),
    misura("cloud_low", { level: "go", value: 5, all_night: true, since: H("08:00"), until: H("12:00"), hours: 4 }),
    misura("wind", {
      level: "marginal", value: 14, axis_max: 45, hours: 1, since: H("10:00"), until: H("11:00"),
      spans: [{ level: "marginal", since: H("10:00"), until: H("11:00"), hours: 1 }],
    }),
    misura("rain", { level: "go", value: 0, peak: 0 }),
    misura("seeing", { known_hours: 0 }),
    misura("temperature", { value: 21, peak: 21, peak_at: H("11:00"), peak_until: H("12:00") }),
    misura("wind_700", { value: 42 }),
  ],
  hours: [
    ora(H("07:00"), "civil", { transparency: 90, verdict: "go", exposure_s: null }),
    ora(H("08:00"), "day", { judged: true, transparency: 90, verdict: "go", exposure_s: null }),
    ora(H("10:00"), "day", { judged: true, transparency: 41, verdict: "marginal", exposure_s: null, cloud_total_pct: 50 }),
    ora(H("12:00"), "day", { judged: true, transparency: null, verdict: null, exposure_s: null }),
  ],
}

/** Un giorno di tendenza: ne' ore ne' misure. */
export const GIORNO_DI_TENDENZA = {
  ...GIORNO,
  day: "2026-09-29",
  relative: null,
  trend: true,
  good_hours: null,
  good_spans: [],
  seeing_best: null,
  measures: [],
  hours: [],
}

/** La previsione del banco; `altre` aggiunge rotte o sostituisce quelle di qui. */
export function meteo(corpo: Record<string, unknown>, altre: Record<string, Voce> = {}) {
  rispondi({
    ...STANOTTE,
    "/api/v1/weather": {
      stato: 200,
      corpo: {
        site: "Casa",
        missing: null,
        model: "best_match",
        models: MODELLI,
        fetched_at: null,
        last_request: null,
        full_nights: 3,
        retry_s: 900,
        seeing: { key: false, source: null, meteoblue: null },
        sources: [{ source: "cams", fetched_at: "2026-09-25T15:00:00.000Z" }],
        scales: [
          { code: "wind", steps: [{ level: "nogo", bound: 29, strict: false }, { level: "marginal", bound: 20, strict: false }], lower_is_worse: false },
          { code: "condensation", steps: [{ level: "marginal", bound: 3, strict: true }], lower_is_worse: true },
        ],
        nights: [],
        days: [],
        opens: "deep_sky",
        ...corpo,
      },
    },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
    ...altre,
  })
}

/** Dalla barra, come l'utente: prova anche che la voce sia accesa. */
export async function apriMeteo() {
  const reso = await disegna()
  fireEvent.click(await screen.findByRole("link", { name: /meteo/i }))
  await screen.findByRole("heading", { level: 1, name: /meteo/i })
  return reso
}

/** Il telefono si chiede dall'indirizzo, come la consegna (`?formato=telefono`). */
export async function apriMeteoTelefono() {
  window.history.pushState({}, "", "/meteo?formato=telefono")
  const reso = await disegna()
  await screen.findByRole("heading", { level: 1, name: /meteo/i })
  return reso
}

export const conNotti = (...notti: unknown[]) => meteo({ fetched_at: "2026-09-25T15:00:00.000Z", nights: notti })

/** La carta "La notte": il numero grande, il grafico e la scala "Sul grafico". */
export const scheda = () => screen.findByRole("region", { name: "La notte" })
/** La carta "Come va": gli altri fattori e i fatti della notte. */
export const comeVa = () => screen.getByRole("region", { name: "Come va" })
/** La carta "Le misure", e quella "Altre misure". */
export const misure = () => screen.getByRole("region", { name: "Le misure" })
export const altreMisure = () => screen.getByRole("region", { name: "Altre misure" })

/** Le carte delle misure della pagina larga, per nome. */
export const carte = () => [...misure().querySelectorAll<HTMLElement>(".al-c-card-meteo")]
export const nomeDi = (c: HTMLElement) => c.querySelector(".al-tessera__nome > .al-flessibile")?.textContent ?? ""

export function carta(nome: RegExp) {
  return carte().find((c) => nome.test(nomeDi(c))) as HTMLElement
}

// [T] CardMeteo v139: the parts of a desktop card, read back from the sheet's classes
/** Il numero e l'unita' della carta, separati. */
export const valoreDi = (c: HTMLElement) => (c.querySelector(".al-tessera__valore")?.textContent ?? "").split(" ")
/** Le barrette delle ore. */
export const barreDi = (c: HTMLElement) => [...c.querySelectorAll<HTMLElement>(".al-c-card-meteo__ora > span")]
const TINTA_DELL_ORA: Record<string, string> = {
  "al-barrette__ora al-barrette__ora--buona": "var(--buono-testo)",
  "al-barrette__ora al-barrette__ora--incerta": "var(--incerto-testo)",
  "al-barrette__ora al-barrette__ora--non-adatta": "var(--non-adatto-testo)",
  "al-barrette__ora al-barrette__ora--mancante": "mancante",
  "al-barrette__ora": "var(--barretta-spenta)",
}
/** L'inchiostro di una barretta, dalla sua classe. */
export const tintaDi = (b: HTMLElement) => TINTA_DELL_ORA[b.className] ?? b.className
/** L'altezza di una barretta, in % dell'altezza della carta. */
export const altezzaDi = (b: HTMLElement) => parseFloat(b.style.getPropertyValue("--ora-altezza"))
/** Il titolo e il perche' dell'avviso dentro una carta senza misura. */
const rigaDellAvviso = (c: HTMLElement) => c.querySelector('[role="status"] .al-riga .al-testo--testo')
export const titoloDi = (c: HTMLElement) => rigaDellAvviso(c)?.firstChild?.textContent
export const sottoDi = (c: HTMLElement) => rigaDellAvviso(c)?.querySelector(".al-testo--tenue")?.textContent ?? null

