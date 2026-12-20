// @vitest-environment jsdom
/**
 * La **scelta a icone** (tavola v139: barre o linee, Scarta o Tieni): un radiogroup segmentato,
 * le parole a chi ascolta e nel suggerimento, una voce premuta.
 */
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react"
import { afterEach, expect, it, vi } from "vitest"

import { SceltaIcone } from "../src/componenti/SceltaIcone"

afterEach(cleanup)

it("ogni voce e' un radio con la sua icona, il suo nome e il suo suggerimento", () => {
  const scarta = vi.fn()
  const { container } = render(
    <SceltaIcone
      etichetta="Esito del frame"
      voci={[
        { l: "Scarta", icona: "croce", sel: true, on: scarta, titolo: "Scarta (S)" },
        { l: "Tieni", icona: "spunta", sel: false, on: () => undefined },
      ]}
    />,
  )
  const gruppo = screen.getByRole("radiogroup", { name: "Esito del frame" })
  expect(gruppo.className).toBe("al-scelta al-scelta--segmentato")
  const voci = within(gruppo).getAllByRole("radio")
  expect(voci.map((v) => [v.getAttribute("aria-label"), v.getAttribute("title")])).toEqual([
    ["Scarta", "Scarta (S)"],
    ["Tieni", "Tieni"],
  ])
  expect(voci.map((v) => v.getAttribute("aria-checked"))).toEqual(["true", "false"])
  expect(container.querySelectorAll("button.al-scelta__voce svg")).toHaveLength(2)
  fireEvent.click(voci[0] as HTMLElement)
  expect(scarta).toHaveBeenCalled()
})
