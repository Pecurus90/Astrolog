// @vitest-environment jsdom
/**
 * La colonna destra del **dettaglio di un setup** (`src/CampoDelSetup.tsx`, tavola v139): il Campo
 * col confronto e la Luna, i Dati del setup con le pillole, l'anello dei Filtri. Riquadri, Luna e
 * fette arrivano dall'API: qui si prova che si disegnano dove e come la tavola li mette.
 */
import { screen, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { anello, tinte } from "../src/anelloDeiFiltri"
import { SETUP, NUMERI, apriAttrezzatura, attrezzatura, campo } from "./attrezzatura-banco"
import { pulisci } from "./banco"

afterEach(pulisci)

const ALTRO = { ...SETUP, id: 11, name: null, title: "RedCat · ASI2600MM" }
const riquadri = (img: HTMLElement) => [...img.querySelectorAll<HTMLElement>(".al-attr__strato-1")]

describe("il campo del setup", () => {
  it("solo sulla cornice: il confronto e' con la Luna sola", async () => {
    attrezzatura({ fields: [{ rig_id: 10, width_pct: 87, height_pct: 58 }], moon_width_pct: 13.6 })
    await apriAttrezzatura()

    const img = within(await campo()).getByRole("img", {
      name: "Il campo di Il grande a confronto con la Luna piena",
    })
    expect(
      riquadri(img).map((r) => [
        r.style.getPropertyValue("--attr-width"),
        r.style.getPropertyValue("--attr-height"),
      ]),
    ).toEqual([["87%", "58%"]])
  })

  it("il riquadro del setup aperto e' segnato, gli altri no, e le etichette si alternano", async () => {
    attrezzatura({
      rigs: [SETUP, ALTRO],
      fields: [
        { rig_id: 11, width_pct: 87, height_pct: 87.3 },
        { rig_id: 10, width_pct: 38.8, height_pct: 38.8 },
      ],
      moon_width_pct: 13.6,
    })
    await apriAttrezzatura()

    const tutti = riquadri(within(await campo()).getByRole("img"))
    expect(tutti).toHaveLength(2)
    const [altro, mio] = tutti as [HTMLElement, HTMLElement]
    // the sheet draws the open one (`.al-attr__blocco-12[data-on=true]`)
    expect([mio.dataset.on, altro.dataset.on]).toEqual(["true", "false"])
    const nome = (r: HTMLElement) => r.querySelector<HTMLElement>(".al-attr__strato-2")
    const posto = (r: HTMLElement) =>
      ["--attr-top", "--attr-bottom"].map((x) => nome(r)?.style.getPropertyValue(x))
    expect(posto(altro)).toEqual(["var(--s-2)", "auto"])
    expect(posto(mio)).toEqual(["auto", "var(--s-2)"])
  })

  it("i nomi che entrano stanno nei riquadri, senza legenda", async () => {
    attrezzatura({
      rigs: [SETUP, ALTRO],
      fields: [
        { rig_id: 11, width_pct: 87, height_pct: 87.3 },
        { rig_id: 10, width_pct: 38.8, height_pct: 38.8 },
      ],
      moon_width_pct: 13.6,
    })
    await apriAttrezzatura()
    const sezione = await campo()
    const nomi = riquadri(within(sezione).getByRole("img")).map((r) => r.textContent)
    expect(nomi).toEqual(["RedCat · ASI2600MM", "Il grande"])
    expect(within(sezione).queryByRole("list", { name: "Setup a confronto" })).toBeNull()
  })

  it("se un nome non entra nel suo riquadro, tutti hanno il numero e i nomi vanno in legenda", async () => {
    attrezzatura({
      rigs: [SETUP, { ...ALTRO, width_deg: 0.3, height_deg: 0.2 }],
      fields: [
        { rig_id: 10, width_pct: 87, height_pct: 58 },
        { rig_id: 11, width_pct: 17.4, height_pct: 11.6 },
      ],
      moon_width_pct: 13.6,
    })
    await apriAttrezzatura()
    const sezione = await campo()
    const nomi = riquadri(within(sezione).getByRole("img")).map((r) => r.textContent)
    expect(nomi).toEqual(["1", "2"])
    const legenda = within(sezione).getByRole("list", { name: "Setup a confronto" })
    const righe = within(legenda).getAllByRole("listitem")
    expect(righe.map((r) => [r.textContent, r.dataset.on])).toEqual([
      ["1Il grande1,50° × 1,00°", "true"],
      ["2RedCat · ASI2600MM0,30° × 0,20°", "false"],
    ])
  })

  it("due nomi che cadrebbero uno sull'altro passano ai numeri, e la Luna sta su una riga", async () => {
    // the board alternates top and bottom: 1 and 3 are both on top, boxes of nearly the same size
    const TERZO = { ...SETUP, id: 12, name: null, title: "Terzo" }
    attrezzatura({
      rigs: [SETUP, ALTRO, TERZO],
      fields: [
        { rig_id: 10, width_pct: 87, height_pct: 58 },
        { rig_id: 11, width_pct: 60, height_pct: 40 },
        { rig_id: 12, width_pct: 84, height_pct: 56 },
      ],
      moon_width_pct: 13.6,
    })
    await apriAttrezzatura()
    const sezione = await campo()
    const img = within(sezione).getByRole("img")
    expect(riquadri(img).map((r) => r.textContent)).toEqual(["1", "2", "3"])
    expect(within(sezione).getByRole("list", { name: "Setup a confronto" })).toBeDefined()
    expect(within(img).getByText("Luna piena, per misura").classList).toContain("al-testo--di-fila")
  })

  it("un setup fuori dalla cornice, o senza Luna, non disegna il confronto", async () => {
    attrezzatura({ fields: [{ rig_id: 11, width_pct: 87, height_pct: 58 }], moon_width_pct: 13.6 })
    await apriAttrezzatura()
    expect(within(await campo()).queryByRole("img")).toBeNull()
    pulisci()

    attrezzatura({ fields: [{ rig_id: 10, width_pct: 87, height_pct: 58 }], moon_width_pct: null })
    await apriAttrezzatura()
    expect(within(await campo()).queryByRole("img")).toBeNull()
  })

  it("con la scala ma senza i lati, scrive la scala e non i gradi", async () => {
    attrezzatura({ rigs: [{ ...SETUP, width_deg: null }] })
    await apriAttrezzatura()
    const testo = (await campo()).textContent ?? ""
    expect(testo).toContain("0,85 arcosecondi per pixel")
    expect(testo).not.toContain("°")
    pulisci()

    attrezzatura({ rigs: [{ ...SETUP, height_deg: null }] })
    await apriAttrezzatura()
    expect((await campo()).textContent).not.toContain("°")
  })

  it("una scala di un arcosecondo si dice al singolare", async () => {
    attrezzatura({ rigs: [{ ...SETUP, scale_arcsec_px: 1 }] })
    await apriAttrezzatura()
    expect((await campo()).textContent).toContain("1,00 arcosecondo per pixel")
  })
})

describe("i dati del setup", () => {
  it("valore, pillola e riga sotto solo se ci sono; cio' che manca col punto di domanda", async () => {
    const conti = {
      ...NUMERI,
      coverage: { diagonal_mm: 28.3, circle_mm: 44, covers: false, missing: null },
    }
    attrezzatura({ rigs: [{ ...SETUP, numbers: conti }] })
    await apriAttrezzatura()

    const dati = await screen.findByRole("region", { name: /^dati del setup$/i })
    const riga = (k: string) => dati.querySelector<HTMLElement>(`[data-conto="${k}"]`)
    const copertura = riga("coverage")
    const valore = (r: HTMLElement | null) =>
      r?.querySelector(".al-attr__riga-26 > .al-testo--grande")
    const sotto = (r: HTMLElement | null) => r?.querySelector(":scope > .al-testo--nota")
    const domanda = (r: HTMLElement | null) => r?.querySelector(":scope > .al-riga--in-alto")
    expect(valore(copertura)?.textContent).toBe("28,3 mm")
    expect(copertura?.textContent).toContain("non copre il sensore")
    expect(sotto(copertura)?.textContent).toBe("diagonale del sensore · cerchio d'immagine 44 mm")
    expect(domanda(copertura)).toBeNull()
    const manca = riga("load")
    expect(valore(manca)).toBeNull()
    expect(sotto(manca)).toBeNull()
    expect(domanda(manca)?.textContent).toBe("?manca la montatura")
    // il rapporto focale non ha pillola: solo valore e riga sotto
    expect(riga("focal_ratio")?.children).toHaveLength(2)
  })

  it("un setup senza conti non ha la sezione", async () => {
    attrezzatura()
    await apriAttrezzatura()
    await campo()
    expect(screen.queryByRole("region", { name: /^dati del setup$/i })).toBeNull()
  })
})

const parte = (kind: string, name: string, passband: string | null, da: number | null, a: number | null) => ({
  kind, id: 3, name, frames: 1, chosen: false, passband, ring_from: da, ring_to: a,
}) // prettier-ignore

describe("l'anello dei filtri", () => {
  it("solo i filtri con fetta e banda; un filtro solo al singolare", async () => {
    attrezzatura({
      rigs: [
        {
          ...SETUP,
          parts: [
            parte("filter", "Ha", "HA", 0, 100),
            parte("filter", "Senza banda", null, 0, 100),
            parte("filter", "Senza inizio", "OIII", null, 100),
            parte("filter", "Senza fine", "OIII", 0, null),
            parte("reducer", "Riduttore", "HA", 0, 100),
          ],
        },
      ],
    })
    await apriAttrezzatura()

    const sezione = await screen.findByRole("region", { name: /^filtri$/i })
    expect(sezione.textContent).toContain("in proporzione ai frame")
    // the list says every filter of the setup, the ring only those with a slice and a band
    const nomi = [...sezione.querySelectorAll("li")].map((li) => li.textContent)
    expect(nomi).toEqual(["Ha", "Senza banda", "Senza inizio", "Senza fine"])
    const img = within(sezione).getByRole("img", { name: "Filtri, in proporzione ai frame: Ha" })
    expect(img.textContent).toBe("1filtro")
  })

  it("un filtro senza frame non ha fetta: il nome si', l'anello no", async () => {
    const senza = { ...parte("filter", "Ha", "HA", 0, 100), frames: 0 }
    attrezzatura({ rigs: [{ ...SETUP, parts: [senza] }] })
    await apriAttrezzatura()
    const sezione = await screen.findByRole("region", { name: /^filtri$/i })
    expect(sezione.textContent).toContain("Ha")
    expect(within(sezione).queryByRole("img")).toBeNull()
  })

  it("senza filtri e senza sapere della ruota non c'e' la sezione", async () => {
    attrezzatura()
    await apriAttrezzatura()
    await campo()
    expect(screen.queryByRole("region", { name: /^filtri$/i })).toBeNull()
  })

  it("ogni fetta col suo colore e il filo di carta prima della successiva", () => {
    const [ha] = tinte("HA")
    const [oiii] = tinte("OIII")
    expect(
      anello(
        [
          { ring_from: 0, ring_to: 75, passband: "HA" },
          { ring_from: 75, ring_to: 100, passband: "OIII" },
        ],
        0.8,
      ),
    ).toBe(
      `conic-gradient(${ha} 0% 74.2%, var(--carta) 74.2% 75%, ${oiii} 75% 99.2%, var(--carta) 99.2% 100%)`,
    )
  })

  it("il filtro a colori in tre strisce, e una fetta piu' stretta del filo non va all'indietro", () => {
    expect(tinte("OSC")).toEqual(["var(--filtro-5)", "var(--filtro-6)", "var(--filtro-4)"])
    expect(anello([{ ring_from: 0, ring_to: 30.8, passband: "OSC" }], 0.8)).toBe(
      "conic-gradient(var(--filtro-5) 0% 10%, var(--filtro-6) 10% 20%, var(--filtro-4) 20% 30%," +
        " var(--carta) 30% 30.8%)",
    )
    const [ha] = tinte("HA")
    expect(anello([{ ring_from: 50, ring_to: 50.5, passband: "HA" }], 0.8)).toBe(
      `conic-gradient(${ha} 50% 50%, var(--carta) 50% 50.5%)`,
    )
  })
})
