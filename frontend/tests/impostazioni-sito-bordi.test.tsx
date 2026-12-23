// @vitest-environment jsdom
/**
 * Impostazioni › Siti, **la finestra del sito** (tavola v139, 51-66 e 87-103): la tabella dei punti
 * col bordo basso e il bordo alto accanto al `.hrz`, il margine, il disegno del cielo coperto
 * sopra, l'elenco dei punti con Togli e Annulla.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { SiteOut as Sito } from "../src/api/tipi"
import {
  SALUTE,
  SITO_DI_CASA,
  SPINA,
  STANOTTE,
  type Voce,
  adesso,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  vai,
} from "./banco"
import { PIANO } from "./piano-banco"

const LARGO = window.innerWidth
afterEach(() => {
  pulisci()
  window.innerWidth = LARGO
})

type Orizzonte = NonNullable<Sito["horizon"]>
const giro = (f: (az: number) => number | null) => Array.from({ length: 360 }, (_, az) => f(az))
const punto = (
  azimuth_deg: number,
  altitude_deg: number,
  edge: "low" | "high",
  removable = true,
) => ({
  azimuth_deg,
  altitude_deg,
  edge,
  removable,
})
// a parapet at 40 all round, a roof at 60 from 90 to 180, lower than the parapet's margin at 180
const FINESTRA: Orizzonte = {
  file: null,
  table: {
    name: "terrazzo.csv",
    points: [
      punto(0, 40, "low", false),
      punto(90, 60, "high"),
      punto(120, 60, "high"),
      punto(180, 41, "high"),
      punto(200, 40, "low", false),
    ],
    imported_at: "2026-12-20T20:00:00+00:00",
    imported_day: "today",
  },
  low_deg: giro(() => 40) as number[],
  from_deg: giro(() => 42) as number[],
  high_deg: giro((az) => (az === 180 ? 41 : az >= 90 && az < 180 ? 60 : null)),
  to_deg: giro((az) => (az === 180 ? 39 : az >= 90 && az < 180 ? 58 : null)),
}
const FILE = {
  name: "Casa.hrz",
  points: 5,
  imported_at: "2026-10-19T20:00:00+00:00",
  imported_day: null,
}
const con = (horizon: Orizzonte | null, margine = 2): Sito => ({
  ...SITO_DI_CASA,
  horizon,
  horizon_margin_deg: margine,
})

async function apri(sito: Sito, piu: Record<string, Voce> = {}) {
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
  await disegna()
  vai("/impostazioni/siti")
  return {
    riga: await screen.findByRole("region", { name: "Il sito" }),
    carta: await screen.findByRole("region", { name: "L'orizzonte a 360°" }),
  }
}
const gira = (svg: HTMLElement, gradi: number) => {
  for (let i = 0; i < Math.abs(gradi) / 15; i++)
    fireEvent.keyDown(svg, { key: gradi > 0 ? "ArrowRight" : "ArrowLeft", shiftKey: true })
}

describe("la riga Orizzonte: le due fonti", () => {
  it("senza niente: tutti e due i gesti pieni, e il formato di ognuna", async () => {
    const { riga } = await apri(con(null))
    expect(within(riga).getByText("Nessun orizzonte.")).toBeTruthy()
    for (const l of ["Importa il .hrz", "Importa i punti"])
      expect(within(riga).getByText(l).className).toBe("al-bottone al-bottone--pieno")
    expect(within(riga).getByText("azimut; altezza; basso|alto · una riga per punto")).toBeTruthy()
    expect(within(riga).queryByText(/uniti|niente bordo alto/)).toBeNull()
  })

  it("solo il .hrz: dice che il bordo alto non c'e', e Importa i punti e' di contorno", async () => {
    const { riga } = await apri(
      con({ ...FINESTRA, file: FILE, table: null, high_deg: null, to_deg: null }),
    )
    expect(within(riga).getByText("Solo .hrz: niente bordo alto.")).toBeTruthy()
    expect(within(riga).getByText("Importa i punti").className).toBe(
      "al-bottone al-bottone--contorno",
    )
  })

  it("la tabella: nome, quanti punti per bordo, e quando", async () => {
    const { riga } = await apri(con(FINESTRA))
    expect(within(riga).getByText("terrazzo.csv")).toBeTruthy()
    expect(
      within(riga).getByText("2 punti del bordo basso, 3 del bordo alto · importato oggi"),
    ).toBeTruthy()
    expect(
      within(riga).queryByText(".hrz e punti uniti: bordo basso il più alto dei due."),
    ).toBeNull()
  })

  it("tutti e due: dice come si uniscono", async () => {
    const { riga } = await apri(con({ ...FINESTRA, file: FILE }))
    expect(
      within(riga).getByText(".hrz e punti uniti: bordo basso il più alto dei due."),
    ).toBeTruthy()
    expect(within(riga).queryByText("Solo .hrz: niente bordo alto.")).toBeNull()
  })

  it("la tabella va alla sua rotta; se non si legge lo dice accanto a lei", async () => {
    const { riga } = await apri(con(null), {
      "PUT /api/v1/sites/1/horizon/points": {
        stato: 422,
        corpo: { detail: { code: "horizon_unreadable" } },
      },
    })
    fireEvent.change(screen.getByLabelText("Tabella dei punti dei bordi"), {
      target: { files: [new File(["x"], "punti.csv", { type: "text/csv" })] },
    })
    expect((await within(riga).findByRole("alert")).textContent).toBe(
      "!Tabella non leggibile: righe «azimut; altezza; basso|alto», almeno due per bordo.",
    )
    expect(scritture().map((s) => s.url.split("/api")[1])).toEqual([
      "/v1/sites/1/horizon/points?name=punti.csv",
    ])
  })

  it("Togli i punti toglie la tabella e non il file", async () => {
    const { riga } = await apri(con({ ...FINESTRA, file: FILE }), {
      "DELETE /api/v1/sites/1/horizon/points": { stato: 200, corpo: con(null) },
    })
    fireEvent.click(within(riga).getByText("Togli i punti"))
    await waitFor(() => expect(scritture()).toHaveLength(1))
    expect(scritture()[0]?.url.endsWith("/api/v1/sites/1/horizon/points")).toBe(true)
  })
})

describe("il margine dai bordi", () => {
  const campo = () => screen.getByLabelText("Margine dai bordi, in gradi") as HTMLInputElement
  const RISPOSTA = {
    "PUT /api/v1/sites/1/horizon/margin": { stato: 200, corpo: con(FINESTRA, 3.5) },
  }

  it("si scrive uscendo dal campo, con la virgola", async () => {
    await apri(con(FINESTRA), RISPOSTA)
    expect(campo().value).toBe("2")
    fireEvent.change(campo(), { target: { value: "3,5" } })
    expect(scritture()).toEqual([])
    fireEvent.blur(campo())
    await waitFor(() => expect(scritture()).toHaveLength(1))
    expect(scritture()[0]?.corpo).toEqual({ margin_deg: 3.5 })
  })

  it("scritto, il Piano della notte gia' aperto si rilegge", async () => {
    const PAGINA = "/api/v1/stanotte/piano/pagina"
    const aperture = () => scritture().filter((s) => s.url.includes(PAGINA)).length
    await apri(con(FINESTRA), { ...RISPOSTA, [`POST ${PAGINA}`]: { stato: 200, corpo: PIANO } })
    vai("/piano-della-notte")
    await screen.findByText("NGC 2244")
    expect(aperture()).toBe(1)
    vai("/impostazioni/siti")
    await screen.findByRole("region", { name: "Il sito" })
    fireEvent.change(campo(), { target: { value: "3,5" } })
    fireEvent.blur(campo())
    await waitFor(() => expect(scritture().some((s) => s.url.includes("/margin"))).toBe(true))
    await new Promise((r) => setTimeout(r, 50)) // the write's own readings land
    vai("/piano-della-notte")
    await screen.findByText("NGC 2244")
    await waitFor(() => expect(aperture()).toBe(2))
  })

  it("uguale, vuoto o fuori misura non si scrive; fuori misura lo dice", async () => {
    await apri(con(FINESTRA), RISPOSTA)
    fireEvent.blur(campo())
    fireEvent.change(campo(), { target: { value: "" } })
    fireEvent.blur(campo())
    fireEvent.change(campo(), { target: { value: "50" } })
    fireEvent.keyDown(campo(), { key: "Enter" })
    expect(campo().getAttribute("aria-invalid")).toBe("true")
    expect(screen.getByText(/✕ .*0.*45/)).toBeTruthy()
    fireEvent.change(campo(), { target: { value: "45" } })
    expect(campo().getAttribute("aria-invalid")).toBe("false")
    expect(scritture()).toEqual([])
  })
})

describe("la carta a 360 gradi", () => {
  it("la lettura dice i due bordi e il cielo utile, gia' col margine", async () => {
    const { carta } = await apri(con(FINESTRA))
    const svg = within(carta).getByRole("slider")
    expect(svg.getAttribute("aria-valuetext")).toBe(
      "Est 90°: bordo basso 40° · bordo alto 60°: il cielo utile va da 42° a 58°",
    )
    gira(svg, 90)
    expect(svg.getAttribute("aria-valuetext")).toBe(
      "Sud 180°: bordo basso 40° · bordo alto 41°: nessun cielo utile",
    )
    gira(svg, 90)
    expect(svg.getAttribute("aria-valuetext")).toBe(
      "Ovest 270°: bordo basso 40° · libero fino allo zenit",
    )
  })

  it("l'altezza minima entra senza margine: conta il piu' alto dei due", async () => {
    const basso = { low_deg: giro(() => 27) as number[], from_deg: giro(() => 29) as number[] }
    const { carta } = await apri(con({ ...FINESTRA, ...basso }))
    expect(within(carta).getByRole("slider").getAttribute("aria-valuetext")).toBe(
      "Est 90°: bordo basso 27° (conta l'altezza minima, 30°) · bordo alto 60°: il cielo utile va da 30° a 58°",
    )
    const spesso = [...carta.querySelectorAll("path")].find(
      (p) => p.getAttribute("stroke-width") === "3.5",
    )
    expect(spesso?.getAttribute("d")).toBe("")
  })

  it("dietro uno stipite a 90 gradi non c'e' cielo, e non dice libero", async () => {
    const muro = { low_deg: giro(() => 88) as number[], from_deg: giro(() => 90) as number[] }
    const { carta } = await apri(con({ ...FINESTRA, ...muro, high_deg: null, to_deg: null }))
    expect(within(carta).getByRole("slider").getAttribute("aria-valuetext")).toBe(
      "Est 90°: bordo basso 88° · nessun cielo utile",
    )
  })

  it("solo punti alti: nessun bordo basso, ne' tratto spesso", async () => {
    const { carta } = await apri(con({ ...FINESTRA, low_deg: null, from_deg: null }))
    expect(within(carta).getByRole("slider").getAttribute("aria-valuetext")).toBe(
      "Est 90°: nessun bordo basso · bordo alto 60°: il cielo utile va da 30° a 58°",
    )
    expect(carta.querySelectorAll(".al-imp__orizzonte-sagoma")).toHaveLength(1)
    expect(within(carta).queryByText(/tratto spesso/)).toBeNull()
  })

  it("il cielo coperto sopra il bordo alto e' uno spicchio dal centro", async () => {
    const { carta } = await apri(con(FINESTRA))
    const [, sopra] = [...carta.querySelectorAll(".al-imp__orizzonte-sagoma")]
    const d = sopra?.getAttribute("d") ?? ""
    expect(d.startsWith("M200 200 L256.7 200.0 L")).toBe(true)
    expect(d.endsWith("L200.0 292.6 Z ")).toBe(true)
    expect(d.match(/M/g)).toHaveLength(1)
    expect(d.match(/L/g)).toHaveLength(91)
    expect(
      within(carta).getByText("sotto il bordo basso e sopra il bordo alto: coperto"),
    ).toBeTruthy()
    expect(
      within(carta).getByText("punti segnati: pieno = bordo basso, vuoto = bordo alto"),
    ).toBeTruthy()
  })

  it("a cavallo del nord due spicchi, chiusi tutti e due", async () => {
    const { carta } = await apri(
      con({ ...FINESTRA, high_deg: giro((az) => (az >= 350 || az <= 10 ? 50 : null)) }),
    )
    const d = carta.querySelectorAll(".al-imp__orizzonte-sagoma")[1]?.getAttribute("d") ?? ""
    expect(d.match(/M200 200/g)).toHaveLength(2)
    expect(d.match(/Z/g)).toHaveLength(2)
  })

  it("i punti si scelgono dal disegno e dall'elenco, e la direzione li segue", async () => {
    const { carta } = await apri(con(FINESTRA))
    const svg = within(carta).getByRole("slider")
    const tondi = [...carta.querySelectorAll(".al-imp__orizzonte-punto")]
    expect(tondi.map((c) => c.getAttribute("fill"))).toEqual([
      "var(--testo)",
      "var(--carta-2)",
      "var(--carta-2)",
      "var(--carta-2)",
      "var(--testo)",
    ])
    fireEvent.click(tondi[2] as Element)
    expect(svg.getAttribute("aria-valuenow")).toBe("120")
    expect(carta.querySelectorAll(".al-imp__orizzonte-punto")[2]?.getAttribute("r")).toBe("7")
    const voci = () => within(carta).getAllByRole("listitem")
    expect(voci().map((v) => v.getAttribute("aria-current"))).toEqual([
      "false", "false", "true", "false", "false",
    ]) // prettier-ignore
    fireEvent.click(within(carta).getByRole("link", { name: "Sud 200° · bordo basso 40°" }))
    expect(svg.getAttribute("aria-valuenow")).toBe("200")
    fireEvent.click(within(carta).getByRole("link", { name: "Sud 200° · bordo basso 40°" }))
    expect(voci().every((v) => v.getAttribute("aria-current") === "false")).toBe(true)
  })

  it("Togli un punto manda bordo e azimut; Annulla lo rimette", async () => {
    const senza = {
      ...FINESTRA,
      table: {
        ...FINESTRA.table!,
        points: FINESTRA.table!.points.filter((p) => p.azimuth_deg !== 120),
      },
    }
    const lista = (s: Sito) => ({
      stato: 200,
      corpo: { items: [s], total: 1, limit: 100, offset: 0, margin_range: { min: 0, max: 45 } },
    })
    const { carta } = await apri(con(FINESTRA), {
      "DELETE /api/v1/sites/1/horizon/point": { stato: 200, corpo: con(senza) },
      "PUT /api/v1/sites/1/horizon/point": { stato: 200, corpo: con(FINESTRA) },
    })
    rispondi({
      ...STANOTTE,
      "DELETE /api/v1/sites/1/horizon/point": { stato: 200, corpo: con(senza) },
      "PUT /api/v1/sites/1/horizon/point": { stato: 200, corpo: con(FINESTRA) },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/sites": lista(con(senza)),
      ...SPINA,
    })
    fireEvent.click(within(carta).getByLabelText("Togli il punto 120°, bordo alto"))
    const detto = await within(carta).findByRole("status")
    expect(detto.textContent).toBe("Punto tolto. Annulla")
    const [tolto] = scritture()
    expect(tolto?.metodo).toBe("DELETE")
    expect(tolto?.url.split("?")[1]).toBe(
      "edge=high&azimuth_deg=120".split("&").reverse().join("&"),
    )
    fireEvent.click(within(detto).getByText("Annulla"))
    await waitFor(() => expect(scritture()).toHaveLength(2))
    expect(scritture()[1]?.corpo).toEqual({ azimuth_deg: 120, altitude_deg: 60, edge: "high" })
    await waitFor(() => expect(within(carta).queryByRole("status")).toBeNull())
  })

  it("sostituita la tabella, Annulla di un punto della vecchia sparisce", async () => {
    const tabella = FINESTRA.table!
    const senza = tabella.points.filter((p) => p.azimuth_deg !== 120)
    const dopo = (imported_at: string, points: typeof senza) => {
      const sito = con({ ...FINESTRA, table: { ...tabella, imported_at, points } })
      const ok = { stato: 200, corpo: sito }
      rispondi({
        ...adesso(),
        "DELETE /api/v1/sites/1/horizon/point": ok,
        "PUT /api/v1/sites/1/horizon/points": ok,
        "/api/v1/sites": { stato: 200, corpo: { items: [sito], total: 1, limit: 100, offset: 0 } },
      })
    }
    const { carta } = await apri(con(FINESTRA))
    dopo(tabella.imported_at, senza)
    fireEvent.click(within(carta).getByLabelText("Togli il punto 120°, bordo alto"))
    await within(carta).findByRole("status")
    dopo("2026-12-20T20:05:00+00:00", [punto(90, 10, "low", false), punto(180, 20, "low", false)])
    fireEvent.change(screen.getByLabelText("Tabella dei punti dei bordi"), {
      target: { files: [new File(["x"], "nuova.csv", { type: "text/csv" })] },
    })
    await waitFor(() => expect(within(carta).getAllByRole("listitem")).toHaveLength(2))
    expect(within(carta).queryByRole("status")).toBeNull()
  })

  it("gli ultimi due punti di un bordo non si tolgono, e dice perche'", async () => {
    const { carta } = await apri(con(FINESTRA))
    const togli = within(carta).getByLabelText("Togli il punto 0°, bordo basso")
    expect(togli.getAttribute("aria-disabled")).toBe("true")
    expect(togli.getAttribute("title")).toBe("A un bordo servono almeno due punti.")
    fireEvent.click(togli)
    await new Promise((r) => setTimeout(r, 20))
    expect(scritture()).toEqual([])
  })

  it("sul telefono la carta ha gli stessi punti", async () => {
    window.innerWidth = 500
    const { carta } = await apri(con(FINESTRA))
    expect(within(carta).getAllByRole("listitem")).toHaveLength(5)
  })
})
