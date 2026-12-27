import { QueryClientProvider } from "@tanstack/react-query"
import { StrictMode, Suspense } from "react"
import { createRoot } from "react-dom/client"

import { App } from "./App"
import { suTelefono } from "./abbinamento"
import { nuoviDati } from "./dati"
import { pigra } from "./pigra"
import { porta, ricarica } from "./porta"
// delivery's sheet, all in layers
import "./stili/consegna/astrolog.css"
import "./stili/consegna/caratteri.css"
// delivery's icons sprite (`<use href="#ico-...">`), mounted once in the body
import "./stili/consegna/icone.js"
// the phone until step 48: the v58 copy, unlayered and scoped to the phone's frame, and its rules
import "./stili/vecchio/consegna.css"
import "./stili/vecchio/telefono.css"

// only another device opens it, before it is in
const Ingresso = pigra(() => import("./Ingresso"), "Ingresso")
// only a paired phone opens it: out of every other download
const AppAbbinata = pigra(() => import("./AppAbbinata"), "AppAbbinata")

// La casa dei dati che arrivano dall'API: una sola, e le pagine ci chiedono dentro. Senza,
// ogni schermo si porterebbe il suo stato di caricamento e le sue copie -- e due parti della
// stessa pagina potrebbero mostrare due versioni dello stesso numero.
const dati = nuoviDati()

// A page opened after an update asks for a file the new build renamed: the page reloads, as
// Vite advises (vite.dev/guide/build, "Load Error Handling"). Once a minute, or it would loop.
window.addEventListener("vite:preloadError", ricarica)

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
      {porta() ? (
        <Suspense>
          <Ingresso />
        </Suspense>
      ) : suTelefono() ? (
        <Suspense>
          <AppAbbinata />
        </Suspense>
      ) : (
        <App />
      )}
    </QueryClientProvider>
  </StrictMode>,
)
