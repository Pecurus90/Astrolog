import { useState } from "react"

import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { api } from "./api/client"
import { useScriviSito, useSitoScelto } from "./ImpostazioniSiti"
import type { SiteOut as Sito } from "./api/tipi"
import { RigaOrizzonte } from "./ImpostazioniSitiBordi"
import { RigaCodice } from "./ImpostazioniSitiCodice"
import { coordinate, dueCifre, numero, t, maiuscola } from "./i18n"

/** "UTC+1", "UTC+5:30", "UTC-3": the offset the API gives, as the tavola writes it. */
function scarto(minuti: number): string {
  const segno = minuti < 0 ? "−" : "+" // glifo-ok: il meno vero
  const a = Math.abs(minuti)
  const ore = Math.floor(a / 60)
  const resto = a % 60
  return `UTC${segno}${ore}${resto ? `:${dueCifre(resto)}` : ""}`
}

/** The zone row, shared with Nuovo sito's preview. */
export function fuso(timezone: string | null, minuti: number | null): string {
  if (!timezone) return t("sites.zone.none")
  return minuti === null
    ? timezone
    : t("sites.zone.value", { fuso: timezone, scarto: scarto(minuti) })
}

// Line of a site card: label, value in bold, where it comes from underneath.
export function Riga({
  etichetta,
  valore,
  sotto,
}: {
  etichetta: string
  valore: string
  sotto?: string
}) {
  return (
    <div className="al-imp__griglia-3 al-separato al-separato--riga">
      <span className="al-testo al-testo--testo al-testo--tenue">{etichetta}</span>
      <span className="al-colonna al-spazio-1">
        <b className="al-testo--forte">{valore}</b>
        {sotto ? <span className="al-testo al-testo--nota al-testo--tenue">{sotto}</span> : null}
      </span>
    </div>
  )
}

// Lines of the site card: coordinates, elevation, time zone, nights, each with its source.
function righe(sito: Sito) {
  const altitudine =
    sito.elevation_m === null
      ? { valore: t("state.unavailable.word"), sotto: t("sites.elevation.none.why") }
      : {
          valore: t("sites.elevation.m", { n: numero(Math.round(sito.elevation_m)) }),
          sotto: t(
            sito.elevation_source === "service"
              ? "sites.elevation.service"
              : "sites.elevation.declared",
          ),
        }
  const notti =
    sito.nights === 0
      ? t("ui.word.noneF")
      : sito.nights === 1
        ? t("unit.nights.one")
        : t("unit.nights", { n: numero(sito.nights) })
  return [
    {
      etichetta: t("site.coords"),
      valore: coordinate(sito.latitude, sito.longitude),
      sotto: t(sito.coords_source === "place" ? "sites.coords.place" : "sites.coords.declared"),
    },
    { etichetta: t("sites.elevation"), ...altitudine },
    {
      etichetta: t("sites.zone"),
      valore: fuso(sito.timezone, sito.utc_offset_minutes),
      sotto: sito.timezone ? t("sites.zone.from") : "",
    },
    {
      etichetta: t("nav.nights"),
      valore: notti,
      sotto: sito.nights ? t("sites.nights.sub") : "",
    },
  ]
}

/** **Il sito** (tavola 45-64): the name with Rinomina, where each number comes from, the default,
 *  and Elimina, spent while the site holds nights or is the default. */
export function IlSito({ formato, sito }: { formato: Formato; sito: Sito }) {
  const tel = formato === "telefono"
  const scrivi = useScriviSito(true)
  const { scegli } = useSitoScelto()
  const [elimina, setElimina] = useState(false)
  const [chiede, setChiede] = useState(false)
  const usaPredefinito = gesto(() => {
    void scrivi(() =>
      api.POST("/api/v1/sites/{site_id}/default", { params: { path: { site_id: sito.id } } }),
    )
  })
  const bloccato = sito.nights > 0 || sito.is_default
  const perche =
    sito.nights > 1
      ? t("sites.delete.hasNights", { n: numero(sito.nights) })
      : sito.nights === 1
        ? t("sites.delete.hasNights.one")
        : sito.is_default
          ? t("sites.delete.isDefault")
          : t("sites.delete.free")
  const eliminaDavvero = gesto(async () => {
    const fatto = await scrivi(() =>
      api.DELETE("/api/v1/sites/{site_id}", { params: { path: { site_id: sito.id } } }),
    )
    if (fatto.data) scegli(null)
  })
  return (
    <Carta
      formato={formato}
      {...(tel ? {} : { colonne: 5 })}
      ritardo={0}
      padding={tel ? "20px" : "24px 28px"}
      gap={0}
      etichetta={t("sites.card")}
    >
      <Nome sito={sito} />
      {righe(sito).map((r) => (
        <Riga key={r.etichetta} {...r} />
      ))}
      <div className="al-imp__griglia-3 al-separato al-separato--riga">
        <span className="al-testo al-testo--testo al-testo--tenue">
          {maiuscola(t("ui.word.default"))}
        </span>
        <span className="al-colonna al-colonna--a-sinistra al-spazio-3">
          <b className="al-testo--forte">{t(sito.is_default ? "state.yes" : "state.no")}</b>
          {!sito.is_default && !chiede && (
            <a
              href="#"
              onClick={gesto(() => setChiede(true))}
              className="al-bottone al-bottone--contorno"
            >
              {t("sites.default.use")}
            </a>
          )}
          {!sito.is_default && chiede && (
            <div
              className="al-imp__pannello"
              role="alertdialog"
              aria-label={t("sites.default.ask", { nome: sito.name })}
            >
              <span>{t("sites.default.ask", { nome: sito.name })}</span>
              <span className="al-riga al-a-capo al-spazio-3">
                <a href="#" onClick={usaPredefinito} className="al-bottone al-bottone--contorno">
                  {t("sites.default.use")}
                </a>
                <a
                  href="#"
                  onClick={gesto(() => setChiede(false))}
                  className="al-bottone al-bottone--testo"
                >
                  {t("action.cancel")}
                </a>
              </span>
            </div>
          )}
          <span className="al-testo al-testo--nota al-testo--tenue">{t("sites.default.what")}</span>
        </span>
      </div>
      <RigaOrizzonte sito={sito} />
      <RigaCodice key={sito.id} sito={sito} />
      <div className="al-imp__sito-fondo al-separato">
        {elimina ? (
          <div
            className="al-imp__pannello"
            role="alertdialog"
            aria-label={t("sites.delete.ask", { nome: sito.name })}
          >
            <span>{t("sites.delete.ask", { nome: sito.name })}</span>
            <span className="al-riga al-a-capo al-spazio-3">
              <a href="#" onClick={eliminaDavvero} className="al-bottone al-bottone--pericolo">
                {t("action.delete")}
              </a>
              <a
                href="#"
                onClick={gesto(() => setElimina(false))}
                className="al-bottone al-bottone--testo"
              >
                {t("action.cancel")}
              </a>
            </span>
          </div>
        ) : (
          <>
            <a
              href="#"
              onClick={gesto(() => !bloccato && setElimina(true))}
              aria-disabled={bloccato ? "true" : "false"}
              className="al-bottone al-bottone--pericolo"
            >
              {t("sites.delete")}
            </a>
            <span className="al-testo al-testo--nota al-testo--tenue">{perche}</span>
          </>
        )}
      </div>
    </Carta>
  )
}

/** The name, and Rinomina in place: the taken name is the API's 409, said under the field. */
function Nome({ sito }: { sito: Sito }) {
  const scrivi = useScriviSito(sito.is_default)
  const { elenco } = useSitoScelto()
  const [scritto, setScritto] = useState<string | null>(null)
  const [preso, setPreso] = useState(false)
  if (scritto === null) {
    return (
      <div className="al-imp__sito-testa">
        <span className="al-testo al-testo--titolo al-testo--forte">{sito.name}</span>
        <a
          href="#"
          onClick={gesto(() => setScritto(sito.name))}
          className="al-bottone al-bottone--contorno"
        >
          {t("action.rename")}
        </a>
      </div>
    )
  }
  const nome = scritto.trim()
  const doppio = preso || elenco.some((s) => s.id !== sito.id && s.name === nome)
  const errore = !nome ? t("sites.name.empty") : doppio ? t("sites.name.taken") : ""
  const salva = gesto(async () => {
    if (errore) return
    if (nome === sito.name) return setScritto(null)
    const fatto = await scrivi(
      () =>
        api.PATCH("/api/v1/sites/{site_id}", {
          params: { path: { site_id: sito.id } },
          body: { name: nome },
        }),
      [409],
    )
    if (fatto.status === 409) setPreso(true)
    else if (fatto.data) setScritto(null)
  })
  return (
    <div className="al-imp__sito-rin">
      <span className="al-riga al-a-capo al-spazio-3">
        <input
          value={scritto}
          onChange={(e) => {
            setScritto(e.target.value)
            setPreso(false)
          }}
          aria-label={t("site.name")}
          aria-invalid={errore ? "true" : "false"}
          className="al-campo al-imp__blocco-4"
        />
        <a
          href="#"
          onClick={salva}
          aria-disabled={errore ? "true" : "false"}
          className="al-bottone al-bottone--pieno"
        >
          {t("action.save")}
        </a>
        <a
          href="#"
          onClick={gesto(() => setScritto(null))}
          className="al-bottone al-bottone--testo"
        >
          {t("action.cancel")}
        </a>
      </span>
      {errore && (
        <span className="al-imp__testo-20 al-tinta--male al-peso-600" aria-live="polite">
          {`✕ ${errore}` /* glifo-ok: segno della tavola */}
        </span>
      )}
    </div>
  )
}
