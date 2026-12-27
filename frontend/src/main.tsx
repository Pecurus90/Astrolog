import { QueryClientProvider } from "@tanstack/react-query"
import { StrictMode, Suspense } from "react"
import { createRoot } from "react-dom/client"

import { App } from "./App"
import { suTelefono } from "./chiaveDelTelefono"
import { nuoviDati } from "./dati"
import { pigra } from "./pigra"
// delivery's sheet, all in layers
import "./stili/consegna/astrolog.css"
import "./stili/consegna/caratteri.css"
// delivery's icons sprite (`<use href="#ico-...">`), mounted once in the body
import "./stili/consegna/icone.js"
// the phone until step 48: the v58 copy, unlayered and scoped to the phone's frame, and its rules
import "./stili/vecchio/consegna.css"
import "./stili/vecchio/telefono.css"

// only a paired phone opens it: out of every other download
const AppDelTelefono = pigra(() => import("./AppDelTelefono"), "AppDelTelefono")

// La casa dei dati che arrivano dall'API: una sola, e le pagine ci chiedono dentro. Senza,
// ogni schermo si porterebbe il suo stato di caricamento e le sue copie -- e due parti della
// stessa pagina potrebbero mostrare due versioni dello stesso numero.
const dati = nuoviDati()

// A page opened after an update asks for a file the new build renamed: the page reloads, as
// Vite advises (vite.dev/guide/build, "Load Error Handling"). Once a minute, or it would loop.
window.addEventListener("vite:preloadError", () => {
  const ultima = Number(sessionStorage.getItem("astrolog-ricarica") ?? 0)
  if (Date.now() - ultima < 60_000) return
  sessionStorage.setItem("astrolog-ricarica", String(Date.now()))
  window.location.reload()
})

// the page node the app mounts into
const radice = document.getElementById("root")
if (!radice) {
  // La pagina la serve il backend da `index.html`: se questo nodo manca, il file servito non e'
  // quello costruito. Meglio dirlo che disegnare nel vuoto.
  throw new Error("manca il nodo radice: la pagina servita non e' quella costruita")
}

createRoot(radice).render(
  <StrictMode>
    <QueryClientProvider client={dati}>
      {suTelefono() ? (
        <Suspense>
          <AppDelTelefono />
        </Suspense>
      ) : (
        <App />
      )}
    </QueryClientProvider>
  </StrictMode>,
)
