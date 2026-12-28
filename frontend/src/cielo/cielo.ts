/** The frame's page (`cielo.html`): Aladin Lite with its controls off, driven by the Planner. */
import A from "aladin-lite"

import type { Domanda, Risposta } from "./messaggi"
import { visore } from "./visore"

// Its own controls, status line and grid: the Planner has them. `log`: no word to the CDS
const SPENTI = Object.fromEntries(
  [
    "log",
    "showReticle",
    "showLayersControl",
    "showFrame",
    "showFov",
    "showCooLocation",
    "showProjectionControl",
    "showZoomControl",
    "showFullscreenControl",
    "showStatusBar",
    "showCooGridControl",
  ].map((k) => [k, false]),
)

// an answer to the Planner, that shares this page's origin
const di = (r: Risposta) => window.parent.postMessage(r, window.location.origin)

// the browser's next frame
const quadro = () => new Promise(requestAnimationFrame)

// Aladin's logo stays visible, as its authors ask: on the left, away from the credit's lines
const logo = (px: number) => {
  const el = document.querySelector<HTMLElement>(".aladin-logo-container")
  if (el) Object.assign(el.style, { left: "18px", right: "auto", bottom: `${px}px` })
}

/** Fills the page with Aladin, listens to the Planner, says it is ready. */
async function apri() {
  const pieno = { width: "100%", height: "100%", margin: "0", overflow: "hidden" }
  const cielo = document.getElementById("cielo")
  for (const el of [document.documentElement, document.body, cielo])
    if (el) Object.assign(el.style, pieno)
  const rete = window.fetch.bind(window)
  await A.init
  const v = visore({
    aladin: A.aladin("#cielo", {
      ...SPENTI,
      // the backend's plane: `campoVisivo`
      projection: "STG",
      backgroundColor: "rgb(0,0,0)",
      survey: [],
      hipsList: [],
    }),
    mappa: ({ url, formato, aspetto }, caduta) =>
      A.HiPS(new URL(url, window.location.origin).href, {
        imgFormat: formato,
        ...(caduta && { errorCallback: caduta }),
        ...(aspetto && {
          minCut: aspetto.low,
          maxCut: aspetto.high,
          stretch: aspetto.stretch,
          colormap: "grayscale",
        }),
      }),
    fetch: rete,
    di,
    logo,
  })
  window.fetch = v.chiede
  window.addEventListener("message", (e: MessageEvent<Domanda>) => {
    if (e.origin === window.location.origin && e.source === window.parent) v.ricevi(e.data)
  })
  window.addEventListener("resize", () => requestAnimationFrame(v.misura))
  // Aladin measures its box a frame after it is born: before, its px and degrees are not true
  await quadro()
  await quadro()
  di({ tipo: "pronta" })
}

apri().catch(() => di({ tipo: "senza" }))
