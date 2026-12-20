// @vitest-environment jsdom
/**
 * I gesti sui file della **Selezione** (tavola v82): Sposta e Riporta a lotti da 10, Elimina col
 * suo piano, e cosa dicono dopo (fatto, a meta' col perche' del primo, rete che non va); la carta
 * Da scartare e la barra dello spostamento.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { act, cleanup, fireEvent, render, renderHook, screen } from "@testing-library/react"
import type { ReactNode } from "react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { nuoviDati } from "../src/dati"
import { numero, oreEMinuti, peso, t } from "../src/i18n"
import { Barra, DaScartare } from "../src/SelezioneFile"
import type { Vista } from "../src/SelezioneDati"
import { type Voce, pulisci, rispondi, scritture } from "./banco"
import { MB, vista } from "./selezione-banco"

afterEach(pulisci)

const ESITO = {
  done: [] as number[],
  failed: [],
  size_bytes: 0,
  folders: 0,
  to_trash: 0,
  forever: 0,
}

/** The hook on the bench's routes: the client is imported after them, as the page's `disegna`. */
async function gesti(rotte: Record<string, Voce>) {
  rispondi(rotte)
  vi.resetModules()
  const { useGestiFile } = await import("../src/SelezioneFile")
  const dati = nuoviDati({ retry: false })
  const involucro = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={dati}>{children}</QueryClientProvider>
  )
  return renderHook(
    () =>
      useGestiFile(
        (id) => `D:/Astro/${id}`,
        (id) => `F${id}.fits`,
      ),
    { wrapper: involucro },
  )
}
const corpi = (pezzo: string) =>
  scritture()
    .filter((s) => s.url.includes(pezzo))
    .map((s) => s.corpo)

describe("Sposta e Riporta", () => {
  it("Sposta dice quanti, il peso e le cartelle, e offre di riportarli", async () => {
    const { result } = await gesti({
      "POST /api/v1/selection/frames/move": {
        stato: 200,
        corpo: { ...ESITO, done: [1, 2], size_bytes: MB },
      },
      "POST /api/v1/selection/frames/return": { stato: 200, corpo: { ...ESITO, done: [1, 2] } },
    })
    await act(() => result.current.sposta([1, 2], 1))
    expect(corpi("/frames/move")).toEqual([{ frame_ids: [1, 2] }])
    const m = result.current.messaggio
    expect(m?.segno).toBe("\u2713")
    expect(m?.titolo).toBe(
      t("selection.done.moved", {
        n: "2",
        peso: peso(MB),
        cartelle: t("unit.folders.one", { n: "1" }),
      }),
    )
    expect(m?.testo).toBe(t("selection.done.moved.text"))
    expect(m?.azione).toBe(t("selection.aside.return"))
    await act(async () => m?.onAzione?.())
    await vi.waitFor(() => expect(corpi("/frames/return")).toEqual([{ frame_ids: [1, 2] }]))
    await vi.waitFor(() =>
      expect(result.current.messaggio?.titolo).toBe(t("selection.done.returned", { n: "2" })),
    )
    expect(result.current.messaggio?.testo).toBe(t("selection.done.returned.text"))
    expect(result.current.messaggio?.azione).toBeUndefined()
  })

  it("piu' cartelle si dicono al plurale", async () => {
    const { result } = await gesti({
      "POST /api/v1/selection/frames/move": { stato: 200, corpo: { ...ESITO, done: [1] } },
    })
    await act(() => result.current.sposta([1], 3))
    expect(result.current.messaggio?.titolo).toContain(t("unit.folders", { n: "3" }))
  })

  it("a lotti da 10: 23 frame in tre richieste, coi pesi sommati", async () => {
    const { result } = await gesti({
      "POST /api/v1/selection/frames/move": {
        stato: 200,
        corpo: { ...ESITO, done: [0], size_bytes: MB },
      },
    })
    const ids = Array.from({ length: 23 }, (_, i) => i + 1)
    await act(() => result.current.sposta(ids, 1))
    expect(corpi("/frames/move")).toEqual([
      { frame_ids: ids.slice(0, 10) },
      { frame_ids: ids.slice(10, 20) },
      { frame_ids: ids.slice(20) },
    ])
    expect(result.current.messaggio?.titolo).toBe(
      t("selection.done.moved", {
        n: "3",
        peso: peso(3 * MB),
        cartelle: t("unit.folders.one", { n: "1" }),
      }),
    )
    expect(result.current.avanza).toBeNull()
  })

  it("lo spostamento lungo mostra quanti ne ha fatti; dieci in una volta no", async () => {
    let libera: (v: unknown) => void = () => undefined
    const attesa = new Promise((r) => {
      libera = r
    })
    const { result } = await gesti({
      "POST /api/v1/selection/frames/move": { stato: 200, corpo: { ...ESITO, done: [1] }, attesa },
    })
    let fatto: Promise<void> = Promise.resolve()
    act(() => {
      fatto = result.current.sposta(
        Array.from({ length: 11 }, (_, i) => i),
        1,
      )
    })
    await vi.waitFor(() => expect(result.current.avanza).toEqual({ fatti: 0, tot: 11 }))
    libera(null)
    await act(() => fatto)
    expect(result.current.avanza).toBeNull()
    cleanup()
    const dieci = await gesti({
      "POST /api/v1/selection/frames/move": { stato: 200, corpo: { ...ESITO, done: [1] } },
    })
    await act(() =>
      dieci.result.current.sposta(
        Array.from({ length: 10 }, (_, i) => i),
        1,
      ),
    )
    expect(dieci.result.current.avanza).toBeNull()
  })

  it("riportare non mostra la barra", async () => {
    let libera: (v: unknown) => void = () => undefined
    const attesa = new Promise((r) => {
      libera = r
    })
    const { result } = await gesti({
      "POST /api/v1/selection/frames/return": { stato: 200, corpo: { ...ESITO }, attesa },
    })
    let fatto: Promise<void> = Promise.resolve()
    act(() => {
      fatto = result.current.riporta(
        Array.from({ length: 11 }, (_, i) => i),
        1,
      )
    })
    await new Promise((r) => setTimeout(r, 20))
    expect(result.current.avanza).toBeNull()
    libera(null)
    await act(() => fatto)
  })

  it("una scansione in corso o una rete che non va lo dicono, e la barra sparisce", async () => {
    const { result } = await gesti({
      "POST /api/v1/selection/frames/move": {
        stato: 409,
        corpo: { detail: { code: "worker_busy" } },
      },
      "POST /api/v1/selection/frames/return": { stato: 500, corpo: { detail: "no" } },
    })
    await act(() => result.current.sposta([1], 1))
    expect(result.current.messaggio).toEqual({
      segno: "!",
      titolo: t("state.scanBusy"),
    })
    await act(() => result.current.riporta([1], 1))
    expect(result.current.messaggio).toEqual({ segno: "!", titolo: t("selection.why.generic") })
    expect(result.current.avanza).toBeNull()
  })
})

describe("a meta'", () => {
  const meta = (az: "move" | "return", failed: { frame_id: number; reason: string }[]) =>
    gesti({
      [`POST /api/v1/selection/frames/${az}`]: {
        stato: 200,
        corpo: { ...ESITO, done: [1], failed },
      },
    })

  it.each([
    ["read_only", "selection.why.read_only"],
    ["detached", "selection.why.detached"],
    ["in_use", "selection.why.in_use"],
    ["other_disk", "selection.why.other_disk"],
    ["missing", "selection.why.missing"],
    ["failed", "selection.why.failed"],
    ["boh", "selection.why.generic"],
  ] as const)("%s dice %s con la cartella e il file del primo", async (reason, chiave) => {
    const { result } = await meta("move", [{ frame_id: 7, reason }])
    await act(() => result.current.sposta([1, 7], 1))
    const m = result.current.messaggio
    expect(m?.segno).toBe("!")
    expect(m?.titolo).toBe(t("selection.partial.title.moved", { fatti: "1", n: "2" }))
    expect(m?.testo).toBe(
      `${t("selection.partial.moved.one", { n: "1" })} ${t(chiave, { cartella: "D:/Astro/7", file: "F7.fits" })}`,
    )
    expect(m?.azione).toBe(t("selection.partial.retryOne", { n: "1" }))
  })

  it("un file che c'e' gia': a destinazione per Sposta, al ritorno per Riporta", async () => {
    let r = await meta("move", [{ frame_id: 7, reason: "exists" }])
    await act(() => r.result.current.sposta([7], 1))
    expect(r.result.current.messaggio?.testo).toContain(t("selection.why.exists"))
    cleanup()
    r = await meta("return", [{ frame_id: 7, reason: "exists" }])
    await act(() => r.result.current.riporta([7], 1))
    expect(r.result.current.messaggio?.titolo).toBe(
      t("selection.partial.title.returned", { fatti: "1", n: "1" }),
    )
    expect(r.result.current.messaggio?.testo).toContain(t("selection.why.exists.back"))
  })

  it("piu' d'uno: quanti, il perche' del primo, e Riprova solo quelli", async () => {
    const { result } = await meta("move", [
      { frame_id: 7, reason: "in_use" },
      { frame_id: 8, reason: "missing" },
    ])
    await act(() => result.current.sposta([1, 7, 8], 2))
    const m = result.current.messaggio
    expect(m?.testo).toBe(
      `${t("selection.partial.moved.many", { n: "2" })} ${t("selection.why.in_use", { cartella: "D:/Astro/7", file: "F7.fits" })}`,
    )
    expect(m?.azione).toBe(t("selection.partial.retryMany", { n: "2" }))
    await act(async () => m?.onAzione?.())
    await vi.waitFor(() => expect(corpi("/frames/move")).toHaveLength(2))
    expect(corpi("/frames/move")[1]).toEqual({ frame_ids: [7, 8] })
  })
})

describe("Elimina", () => {
  const PIANO = {
    frames: [5, 6],
    size_bytes: MB,
    folders: [],
    trash: [{ root_id: 1, trash: true }],
    forever: 0,
  }

  it.each([
    [{ to_trash: 0, forever: 2 }, () => t("selection.done.deleted.forever")],
    [{ to_trash: 2, forever: 0 }, () => t("selection.done.deleted.trash")],
    [
      { to_trash: 1, forever: 1 },
      () => t("selection.done.deleted.mixed", { cestino: "1", sempre: "1" }),
    ],
  ])("%o lo dice, e somma gli eliminati della sessione", async (campi, testo) => {
    const { result } = await gesti({
      "POST /api/v1/selection/frames/delete": {
        stato: 200,
        corpo: { ...ESITO, done: [5, 6], size_bytes: MB, ...campi },
      },
    })
    let dopo: unknown = "x"
    await act(async () => {
      dopo = await result.current.elimina(PIANO as never)
    })
    expect(dopo).toBeNull()
    expect(corpi("/frames/delete")).toEqual([{ frame_ids: [5, 6], trash: PIANO.trash }])
    expect(result.current.messaggio?.titolo).toBe(
      t("selection.done.deleted", { n: "2", peso: peso(MB) }),
    )
    expect(result.current.messaggio?.testo).toBe(testo())
    await act(async () => {
      await result.current.elimina(PIANO as never)
    })
    expect(result.current.eliminati).toEqual({ n: 4, byte: 2 * MB })
  })

  it("a meta': quanti e perche', senza Riprova (si riprova dalla carta)", async () => {
    const { result } = await gesti({
      "POST /api/v1/selection/frames/delete": {
        stato: 200,
        corpo: { ...ESITO, done: [5], failed: [{ frame_id: 6, reason: "in_use" }] },
      },
    })
    await act(async () => {
      await result.current.elimina(PIANO as never)
    })
    const m = result.current.messaggio
    expect(m?.titolo).toBe(t("selection.partial.title.deleted", { fatti: "1", n: "2" }))
    expect(m?.testo).toContain(t("selection.partial.deleted.one", { n: "1" }))
    expect(m?.azione).toBeUndefined()
    expect(m?.onAzione).toBeUndefined()
  })

  it("un cestino cambiato torna col piano nuovo; un altro errore lo dice", async () => {
    const nuovo = { ...PIANO, forever: 2 }
    const { result } = await gesti({
      "POST /api/v1/selection/frames/delete": {
        stato: 409,
        corpo: { detail: { code: "trash_changed", plan: nuovo } },
      },
      "POST /api/v1/selection/frames/deletion-plan": { stato: 500, corpo: { detail: "no" } },
    })
    let dopo: unknown = null
    await act(async () => {
      dopo = await result.current.elimina(PIANO as never)
    })
    expect(dopo).toEqual(nuovo)
    expect(result.current.messaggio).toBeNull()
    let p: unknown = "x"
    await act(async () => {
      p = await result.current.piano([5])
    })
    expect(p).toBeNull()
    expect(corpi("/deletion-plan")).toEqual([{ frame_ids: [5] }])
    expect(result.current.messaggio).toEqual({ segno: "!", titolo: t("selection.why.generic") })
  })

  it("un errore della cancellazione senza codice lo dice", async () => {
    const { result } = await gesti({
      "POST /api/v1/selection/frames/delete": { stato: 500, corpo: { detail: { code: 3 } } },
    })
    let dopo: unknown = "x"
    await act(async () => {
      dopo = await result.current.elimina(PIANO as never)
    })
    expect(dopo).toBeNull()
    expect(result.current.messaggio).toEqual({ segno: "!", titolo: t("selection.why.generic") })
  })
})

describe("la carta Da scartare", () => {
  function carta(v: Vista, campi: Partial<Parameters<typeof DaScartare>[0]> = {}) {
    const p = {
      vista: v,
      tel: false,
      annulla: null,
      avanza: null,
      sposta: vi.fn(),
      formato: "desktop" as const,
      ...campi,
    }
    render(<DaScartare {...p} />)
    return p
  }
  const testo = (cls: string) => document.querySelector(`.${cls}`)?.textContent
  const dettaglio = () =>
    document.querySelector(".al-sel__riga-5 .al-comune__testo-30")?.textContent
  const resta = () => document.querySelector(".al-testo--grande")?.textContent

  it("quanti, il tempo, il peso, per filtro e a mano; cosa resta", () => {
    const v = vista({
      discard: {
        ...vista().discard,
        frames: 3,
        seconds: 540,
        by_hand: 1,
        by_filter: [
          { filter_name: "L", frames: 2 },
          { filter_name: null, frames: 1 },
        ],
      },
    }) as Vista
    carta(v)
    expect(testo("al-testo--numero-enorme")).toBe("3")
    expect(dettaglio()).toBe(
      [
        oreEMinuti(540),
        peso(MB),
        "L 2",
        `${t("filters.none")} 1`,
        t("selection.discard.byHand", { n: "1" }),
      ].join(" \u00b7 "),
    )
    expect(resta()).toBe(
      t("selection.remain.value", { n: "3", ore: oreEMinuti(540), tot: oreEMinuti(900) }),
    )
  })

  it("niente da scartare: nessuno, e Sposta non fa niente", () => {
    const v = vista({ discard: { ...vista().discard, frames: 0 } }) as Vista
    const p = carta(v)
    expect(dettaglio()).toBe(t("selection.discard.none"))
    const b = screen.getByRole("button", { name: t("selection.move", { n: "0" }) })
    expect(b.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(b)
    expect(p.sposta).not.toHaveBeenCalled()
  })

  it("i frame da misurare si contano in cosa resta", () => {
    const v = vista({ remain: { ...vista().remain, not_measured: 2 } }) as Vista
    carta(v)
    expect(resta()).toBe(
      [
        t("selection.remain.value", { n: "3", ore: oreEMinuti(540), tot: oreEMinuti(900) }),
        t("selection.remain.unmeasured", { n: "2" }),
      ].join(" \u00b7 "),
    )
  })

  it("Sposta e Annulla; durante lo spostamento Sposta tace e Annulla sparisce", () => {
    const annulla = vi.fn()
    const p = carta(vista() as Vista, { annulla })
    const sposta = screen.getByRole("button", { name: t("selection.move", { n: "1" }) })
    expect(sposta.getAttribute("aria-disabled")).toBe("false")
    fireEvent.click(sposta)
    expect(p.sposta).toHaveBeenCalledTimes(1)
    fireEvent.click(screen.getByRole("button", { name: t("selection.undo") }))
    expect(annulla).toHaveBeenCalled()
    cleanup()
    const q = carta(vista() as Vista, { annulla, avanza: { fatti: 10, tot: 30 } })
    const b = screen.getByRole("button", { name: t("selection.moving") })
    expect(b.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(b)
    expect(q.sposta).not.toHaveBeenCalled()
    expect(screen.queryByRole("button", { name: t("selection.undo") })).toBeNull()
  })

  it("sul telefono niente bottoni", () => {
    carta(vista() as Vista, { tel: true, annulla: vi.fn() })
    expect(screen.queryAllByRole("button")).toEqual([])
  })
})

describe("la barra dello spostamento", () => {
  it("quanti in tutto, quanti fatti, e la barra piena in proporzione", () => {
    render(<Barra avanza={{ fatti: 10, tot: 30 }} />)
    expect(screen.getByText(t("selection.progress", { n: numero(30) }))).toBeTruthy()
    expect(
      screen.getByText(t("selection.progress.count", { fatti: numero(10), n: numero(30) })),
    ).toBeTruthy()
    const b = screen.getByRole("progressbar", { name: t("selection.progress.aria") })
    expect([
      b.getAttribute("aria-valuemin"),
      b.getAttribute("aria-valuemax"),
      b.getAttribute("aria-valuenow"),
    ]).toEqual(["0", "30", "10"])
    expect((b.firstElementChild as HTMLElement).style.getPropertyValue("--sel-width")).toBe("33.3%")
    expect(screen.getByText(t("selection.progress.note"))).toBeTruthy()
  })
})
