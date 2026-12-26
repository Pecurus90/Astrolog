// @vitest-environment jsdom
/**
 * Una lista della Ricerca a pagine: cosa succede quando si accorcia, si allunga, o cambia scelta.
 */
import { cleanup, fireEvent, render, screen } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { Sfoglia } from "../src/RicercaSfoglia"

afterEach(cleanup)

const lista = (n: number, scelta = "") => (
  <Sfoglia righe={Array.from({ length: n }, (_, i) => i + 1)} scelta={scelta}>
    {(viste) => <p data-testid="viste">{viste.join(" ")}</p>}
  </Sfoglia>
)
const prima = () => screen.getByTestId("viste").textContent?.split(" ")[0]
const avanti = () => fireEvent.click(screen.getByRole("button", { name: "Avanti ›" }))

describe("le pagine di una lista", () => {
  it("se la pagina sparisce resta l'ultima che c'e', e ricrescendo non salta", () => {
    const { rerender } = render(lista(41))
    avanti()
    avanti()
    expect(prima()).toBe("41")
    rerender(lista(40))
    expect(prima()).toBe("21")
    rerender(lista(42))
    expect(prima()).toBe("21")
    rerender(lista(7))
    expect(prima()).toBe("1")
    rerender(lista(45))
    avanti()
    rerender(lista(0))
    rerender(lista(45))
    expect(prima()).toBe("1")
  })

  it("un'altra scelta torna alla prima, la stessa resta dov'e'", () => {
    const { rerender } = render(lista(60, "a"))
    avanti()
    rerender(lista(60, "a"))
    expect(prima()).toBe("21")
    rerender(lista(60, "b"))
    expect(prima()).toBe("1")
    rerender(lista(60, "a"))
    expect(prima()).toBe("1")
  })

  it("venti righe giuste non hanno pagine", () => {
    render(lista(20))
    expect(screen.queryByRole("button")).toBeNull()
  })
})
