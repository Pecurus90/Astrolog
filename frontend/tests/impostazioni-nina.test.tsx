// @vitest-environment jsdom
/**
 * Impostazioni, la sezione *N.I.N.A.* (tavola v93, `SezioneServizi` sezione `nina`): il
 * dithering ogni N frame, partenza 1 come N.I.N.A.; gain, offset e binning per camera, banda
 * larga e stretta, una riga sola per la camera a colori; caricamento ed errore.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  SPINA,
  STANOTTE,
  apriImpostazioni,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
} from "./banco"

afterEach(pulisci)

const vuota = { gain: null, offset: null, binning: null }
const CAMERE = {
  cameras: [
    { camera_id: 1, camera_name: "ASI2600MM", colour: false,
      broad: { gain: 100, offset: 50, binning: 1 }, narrow: vuota },
    { camera_id: 2, camera_name: "ASI294MC", colour: true, broad: vuota, narrow: vuota },
  ],
} // prettier-ignore

const NOTTE = {
  setups: [{ id: 1, name: "FRA400", sub_line: "mono · ruota 7 filtri" }],
  limits: {},
  auto: { start_event: "civil", end_event: "civil", sky_flat_sun_deg: -10 },
}

async function vaiANina(camere: { stato: number; corpo: unknown } = { stato: 200, corpo: CAMERE }) {
  rispondi({
    ...STANOTTE,
    // la rotta delle camere prima: il banco abbina la prima che la contiene
    "/api/v1/settings/nina/cameras": camere,
    // i computer col plugin, che qui non si provano (impostazioni-nina-computer.test.tsx)
    "/api/v1/settings/nina/computers": {
      stato: 200,
      corpo: { needs_key: true, addresses: [], computers: [] },
    },
    // la carta Piano della notte, che qui non si prova (impostazioni-nina-notte.test.tsx)
    "/api/v1/settings/setup/night": { stato: 200, corpo: NOTTE },
    "/api/v1/settings/setup/1/night": {
      stato: 200,
      corpo: { rig_id: 1, auto: {}, from_profile: {} },
    },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "PATCH /api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "PUT /api/v1/settings/nina/cameras": { stato: 200, corpo: CAMERE },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
  })
  await disegna()
  await apriImpostazioni()
  fireEvent.click(await screen.findByRole("tab", { name: "N.I.N.A." }))
}

describe("Impostazioni, N.I.N.A.", () => {
  it("il dithering si scrive lasciando il campo; fuori misura non parte", async () => {
    await vaiANina()
    const carta = await screen.findByRole("region", { name: "Conto dei blocchi" })
    const campo = within(carta).getByLabelText("Dithering ogni quanti frame") as HTMLInputElement
    expect(campo.value).toBe("1")
    fireEvent.change(campo, { target: { value: "3" } })
    fireEvent.blur(campo)
    const patch = () => scritture().filter((s) => s.metodo === "PATCH")
    await waitFor(() => expect(patch().at(-1)?.corpo).toEqual({ values: { nina_dither_every: 3 } }))
    const prima = patch().length
    fireEvent.change(campo, { target: { value: "0" } })
    fireEvent.blur(campo)
    expect(patch()).toHaveLength(prima)
    expect(carta.textContent).toContain("Un numero da 1 a 100.")
  })

  it("camere: due bande per la mono, una «a colori»; una modifica scrive la banda intera", async () => {
    await vaiANina()
    const carta = await screen.findByRole("region", { name: "Camere" })
    const tabella = await within(carta).findByRole("group", {
      name: "Gain, offset e binning per camera",
    })
    // [T] SezioneServizi v139 49: a row per camera, its bands one under the other
    expect(tabella.querySelectorAll(":scope > .al-imp-riga")).toHaveLength(2)
    expect(tabella.querySelectorAll(".al-imp-valore > .al-riga")).toHaveLength(3)
    expect(tabella.textContent).toContain("a colori")
    expect(within(carta).queryByLabelText("Gain, ASI294MC, banda stretta")).toBeNull()
    const gain = within(carta).getByLabelText("Gain, ASI2600MM, banda stretta")
    fireEvent.change(gain, { target: { value: "200" } })
    fireEvent.blur(gain)
    const put = () => scritture().filter((s) => s.metodo === "PUT")
    await waitFor(() =>
      expect(put().at(-1)?.corpo).toEqual({
        camera_id: 1,
        band: "narrow",
        gain: 200,
        offset: null,
        binning: null,
      }),
    )
    fireEvent.change(within(carta).getByLabelText("Binning, ASI2600MM, banda larga"), {
      target: { value: "2" },
    })
    await waitFor(() =>
      expect(put().at(-1)?.corpo).toEqual({
        camera_id: 1,
        band: "broad",
        gain: 100,
        offset: 50,
        binning: 2,
      }),
    )
  })

  it("la nota del dithering dice la partenza di N.I.N.A. (v93.2)", async () => {
    await vaiANina()
    const carta = await screen.findByRole("region", { name: "Conto dei blocchi" })
    expect(carta.textContent).toContain("Come \u{00ab}Dither after exposures\u{00bb} in N.I.N.A.")
  })

  it("se le camere non arrivano: l'avviso con Riprova, dentro la carta", async () => {
    await vaiANina({ stato: 500, corpo: {} })
    const carta = await screen.findByRole("region", { name: "Camere" })
    expect(await within(carta).findByText("Le camere non si caricano")).toBeDefined()
    expect(within(carta).getByRole("button", { name: "Riprova" })).toBeDefined()
  })

  it("nessuna camera in Attrezzatura: l'avviso che porta in Attrezzatura", async () => {
    await vaiANina({ stato: 200, corpo: { cameras: [] } })
    const carta = await screen.findByRole("region", { name: "Camere" })
    fireEvent.click(await within(carta).findByRole("button", { name: "Apri Attrezzatura" }))
    expect(within(carta).queryByRole("group")).toBeNull()
    await waitFor(() => expect(window.location.pathname).toBe("/attrezzatura"))
  })
})
