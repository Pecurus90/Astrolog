import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import { Nota } from "./Domanda"
import { tipoDi } from "./RigaDellArchivio"
import { api } from "./api/client"
import type { components } from "./api/schema"
import type { ObjectCard as Scheda } from "./api/tipi"
import { gesto } from "./componenti/gesto"
import { cieloOre, t } from "./i18n"

// What Sesame of the CDS answered for an object card's name: name, list, coordinates, as clicked.
type Trovato = components["schemas"]["OnlineFound"]

// Come il CDS chiama le sue liste: nomi propri, non si traducono.
const FONTI: Record<NonNullable<Trovato["source"]>, string> = {
  simbad: "SIMBAD",
  ned: "NED",
  vizier: "VizieR",
}

/** Il nome della scheda e quello di Sesame, se e' un altro (`UGC 12158`, poi `Z 452-45`). */
export function nomeTrovato(scheda: Scheda, trovato: Trovato): string {
  const suo = trovato.name ?? ""
  const stesso =
    suo.replace(/\s+/g, "").toLowerCase() === (scheda.name ?? "").replace(/\s+/g, "").toLowerCase()
  return stesso || !suo ? (scheda.name ?? suo) : `${scheda.name} \u00b7 ${suo}`
}

/** Le coordinate si propongono come risposta solo se Sesame le ha e nessuna voce del catalogo
 *  le copre: allora la proposta e' la voce, fra le altre. */
export function proponeCoordinate(scheda: Scheda): Trovato | null {
  const trovato = scheda.online.answer
  if (!trovato?.found || scheda.candidates.some((c) => c.source === "online")) return null
  return trovato
}

/**
 * **Cerca online** (passo 41.5; parole della tavola del Planner, 727-729): sulla scheda di un nome
 * che il catalogo dell'app non ha. Il nome esce solo al clic, e ogni clic chiede di nuovo; senza
 * rete la scheda tiene la risposta di prima.
 */
export function OggettoOnline({ scheda }: { scheda: Scheda }) {
  const cache = useQueryClient()
  const [senzaRete, setSenzaRete] = useState(false)
  const cerca = useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/review/objects/online", {
        body: { key: scheda.key },
      })
      if (error) throw new Error(t("review.objects.online.offline"))
      return data
    },
    onSuccess: (data) => {
      setSenzaRete(data.status === "offline")
      void cache.invalidateQueries({ queryKey: ["review"] })
    },
    onError: () => setSenzaRete(true),
  })
  const trovato = proponeCoordinate(scheda)
  const nessuno = scheda.online.answer && !scheda.online.answer.found
  return (
    <div className="al-colonna al-spazio-3">
      {trovato && (
        <>
          <span className="al-testo al-testo--testo al-testo--forte">
            {t("planner.search.online")}
          </span>
          <Nota>{nomeTrovato(scheda, trovato)}</Nota>
          <Nota>{dettagli(trovato)}</Nota>
          {trovato.source && (
            <Nota>{t("planner.search.online.source", { fonte: FONTI[trovato.source] })}</Nota>
          )}
        </>
      )}
      {nessuno && <Nota>{t("planner.search.online.none")}</Nota>}
      {senzaRete && <Nota>{t("review.objects.online.offline")}</Nota>}
      <a
        href="#"
        role="button"
        onClick={gesto(() => cerca.isPending || cerca.mutate())}
        aria-disabled={cerca.isPending ? "true" : "false"}
        className="al-bottone al-bottone--testo al-bottone--a-filo al-bottone--a-sinistra"
      >
        {t("review.objects.online.ask")}
      </a>
      <Nota>{t("review.objects.online.note")}</Nota>
    </div>
  )
}

// an online-found object's type and sky position, joined by a dot
function dettagli(trovato: Trovato): string {
  const tipo = tipoDi(trovato)
  const dove =
    trovato.ra_deg !== null && trovato.dec_deg !== null
      ? cieloOre(trovato.ra_deg, trovato.dec_deg)
      : null
  return [tipo && t(tipo), dove].filter(Boolean).join(" \u00b7 ")
}
