// @vitest-environment jsdom
/**
 * «Vai al contenuto» (WCAG 2.2, 2.4.1): il primo tasto del desktop porta al corpo della pagina,
 * nascosto finche' non ha il fuoco e visibile quando ce l'ha (2.4.7).
 */
import { fireEvent, screen } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { SALUTE, STANOTTE, disegna, impostazioni, pulisci, rispondi } from "./banco"

afterEach(pulisci)

describe("Vai al contenuto", () => {
  it("e' il primo link del desktop, porta al main e si vede col fuoco", async () => {
    rispondi({
      ...STANOTTE,
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/health": { stato: 200, corpo: SALUTE },
    })
    const pagina = await disegna()
    const salta = await screen.findByRole("link", { name: "Vai al contenuto" })
    expect(pagina.container.querySelector("a")).toBe(salta)
    expect(salta.getAttribute("href")).toBe("#contenuto")
    const main = pagina.container.querySelector("main")!
    expect(main.id).toBe("contenuto")
    expect(main.tabIndex).toBe(-1)

    expect(salta.className).toBe("al-solo-voce")
    fireEvent.focus(salta)
    expect(salta.className).toContain("al-bottone")
    fireEvent.blur(salta)
    expect(salta.className).toBe("al-solo-voce")
  })
})
