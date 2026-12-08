import { type CSSProperties, type ReactNode, useEffect, useState } from "react"
import { useNavigate, useSearchParams } from "react-router"

import { useListaPlanner, useOggettoPlanner } from "./api/planner"
import { useProgetti } from "./api/progetti"
import { CieloCriteri } from "./CieloCriteri"
import { CieloLista, type QualeLista, RIGHE_DELLA_LISTA } from "./CieloLista"
import { CieloNotte } from "./CieloNotte"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { Pagina } from "./componenti/Pagina"
import { type Chiave, oraDelSito, oreEMinuti, t } from "./i18n"
import { PlannerCerca } from "./PlannerCerca"
import { PlannerInquadra } from "./PlannerInquadra"
import { PlannerInquadraTelefono } from "./PlannerInquadraTelefono"
import { CRITERI_DI_PARTENZA, type Criteri, domanda, riassunto } from "./PlannerDati"
import { PlannerScheda } from "./PlannerScheda"
import { usePreferenze } from "./preferenze"
import { useStanotte } from "./Stanotte"

const LISTE: readonly QualeLista[] = ["best", "projects", "shots"]
// [T] "Mostra tutti": the route has no ceiling, this one is above any catalogue's rows
const TUTTE = 1_000_000
const MODI: readonly [Chiave, boolean][] = [
  ["planner.mode.deep", true],
  ["planner.mode.solar", false],
  ["planner.mode.events", false],
]
// [T] Planner v84 1079: the sky's height by format
const ALTEZZA = {
  desktop: "clamp(620px, calc(100vh - 150px), 940px)",
  telefono: "max(470px, calc(100svh - 236px))",
}
// [T] Planner v84 1079 `altD`: the Inquadratura on desktop, minus the frame the app keeps
// (padding 40+24 above and below, head and gap): the ruler stays above the fold
const ALTEZZA_INQUADRA = "max(560px, calc(100vh - 194px))"
const POPOVER: CSSProperties = {
  background: "var(--carta)",
  color: "var(--testo)",
  borderRadius: 22,
  overflow: "auto",
  boxShadow: "0 24px 60px rgba(0,0,0,.5)",
  animation: "alFadeUp .18s ease-out both",
}

/** A setting's number: the user's, else the factory's, else 0 while settings load. */
function impostazione(
  p:
    | { values: Record<string, string | number | null>; factory: Record<string, string | number> }
    | undefined,
  k: string,
): number {
  const v = p?.values[k] ?? p?.factory[k]
  return typeof v === "number" ? v : 0
}

/**
 * **Planner > Cielo profondo** (tavola v84), the Cielo mode: search, Criteri, the three lists, the
 * chosen object's card, its night and its year. The sky map is step 45: until then the controls
 * sit on the sky's ground without the drawing (planner.md, "La carta").
 *
 * - **Nothing is counted here**: hours, windows, highest, months come from `/planner/*`.
 * - **The chosen object is in the address** (`?sel=`), as the tavola's `sel`.
 */
export function Planner() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const vai = useNavigate()
  const [indirizzo, setIndirizzo] = useSearchParams()
  const preferenze = usePreferenze().data
  const stanotte = useStanotte().data
  const [criteri, setCriteri] = useState<Criteri>(CRITERI_DI_PARTENZA)
  const [q, setQ] = useState("")
  const [cercaAperta, setCercaAperta] = useState(false)
  const [cercaTel, setCercaTel] = useState(false)
  const [critOn, setCritOn] = useState(false)
  const [listaOn, setListaOn] = useState(false)
  const [quale, setQuale] = useState<QualeLista>("best")
  const [tutti, setTutti] = useState(false)
  const [altriOn, setAltriOn] = useState(false)

  const scelto = indirizzo.get("sel")
  const piano = indirizzo.get("piano")
  // `setup`: the rig the plan opens on (Archivio, Progetti); `p`: a project, read once
  const setupScritto = Number(indirizzo.get("setup"))
  const setupIniziale = Number.isInteger(setupScritto) && setupScritto > 0 ? setupScritto : null
  const daProgetto = indirizzo.get("p")
  const progettiDaAprire = useProgetti(daProgetto !== null)
  const altezzaImp = impostazione(preferenze, "planner_alt_deg")
  const durataImp = impostazione(preferenze, "planner_min_min")
  const oreMese = impostazione(preferenze, "planner_month_min") / 60
  const pctStagione = impostazione(preferenze, "planner_season_pct")

  const migliori = useListaPlanner(
    domanda(criteri, "best", quale === "best" && tutti ? TUTTE : RIGHE_DELLA_LISTA),
  )
  const progetti = useListaPlanner(
    domanda(criteri, "projects", quale === "projects" && tutti ? TUTTE : RIGHE_DELLA_LISTA),
  )
  const riprese = useListaPlanner(
    domanda(criteri, "shots", quale === "shots" && tutti ? TUTTE : RIGHE_DELLA_LISTA),
  )
  const perLista = { best: migliori, projects: progetti, shots: riprese }
  const lista = perLista[quale]
  const oggetto = useOggettoPlanner(scelto, criteri.alt, criteri.luna)

  const sito = stanotte?.site?.name ?? ""
  const buio = stanotte?.chart
  const stato = migliori.data?.state
  const senzaSito = stato === "no_site"

  // Keep other params (formato=telefono); touch only sel and piano, and drop the entry's setup.
  const segna = (sel: string | null, piano: string | null) => {
    const dopo = new URLSearchParams(indirizzo)
    for (const [k, v] of [
      ["sel", sel],
      ["piano", piano],
      ["setup", null],
    ] as const) {
      if (v) dopo.set(k, v)
      else dopo.delete(k)
    }
    setIndirizzo(dopo, { replace: true })
  }
  // Progetti's Reinquadra (`?p=`): the plan of its object on its setup, as it was saved
  const progettoDaAprire = progettiDaAprire.data?.projects.find((x) => String(x.id) === daProgetto)
  const progettiLetti = progettiDaAprire.isSuccess || progettiDaAprire.isError
  useEffect(() => {
    if (daProgetto === null || !progettiLetti) return
    const dopo = new URLSearchParams(indirizzo)
    dopo.delete("p")
    if (progettoDaAprire) {
      dopo.set("sel", progettoDaAprire.catalog_slug)
      dopo.set("piano", progettoDaAprire.catalog_slug)
      if (progettoDaAprire.rig_id !== null) dopo.set("setup", String(progettoDaAprire.rig_id))
    }
    setIndirizzo(dopo, { replace: true })
  }, [daProgetto, progettiLetti, progettoDaAprire, indirizzo, setIndirizzo])

  const scegli = (key: string) => {
    segna(key, null)
    setQ("")
    setCercaAperta(false)
    setCercaTel(false)
    setListaOn(false)
    setCritOn(false)
  }
  const chiudiScheda = () => segna(null, null)
  const apriLista = (k: QualeLista) => {
    setQuale(k)
    setTutti(false)
    setCercaAperta(false)
    setCercaTel(false)
    setCritOn(false)
    setListaOn(true)
  }
  const cambiaCriteri = (c: Criteri) => {
    setCriteri(c)
    setTutti(false)
  }
  const cambiati = JSON.stringify(criteri) !== JSON.stringify(CRITERI_DI_PARTENZA)

  const sotto =
    quale === "best"
      ? buio?.dark_from && buio.dark_until
        ? t("planner.list.sub.best", {
            sito,
            da: oraDelSito(buio.dark_from),
            a: oraDelSito(buio.dark_until),
          })
        : t("planner.list.sub.best.noDark", { sito })
      : t(quale === "projects" ? "planner.list.sub.projects" : "planner.list.sub.shots")

  const pannelloCriteri = (chiudi?: () => void, mostra?: () => void) => (
    <CieloCriteri
      criteri={criteri}
      cambia={cambiaCriteri}
      altezze={migliori.data?.altitudes ?? []}
      altezzaImp={altezzaImp}
      durataImp={durataImp}
      totale={migliori.data?.total ?? null}
      archivioVuoto={migliori.data?.archive_empty ?? false}
      altriAperti={altriOn}
      onAltri={() => setAltriOn(!altriOn)}
      formato={formato}
      onChiudi={chiudi}
      onMostra={mostra}
    />
  )

  const rigaCriteri =
    quale === "best" ? (
      <button
        type="button"
        onClick={() => setCritOn(!critOn)}
        aria-expanded={critOn}
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          width: "100%",
          minHeight: 44,
          padding: "8px 14px",
          border: 0,
          borderRadius: 14,
          background: "var(--carta-2)",
          color: "inherit",
          textAlign: "left",
          cursor: "pointer",
          fontSize: 13,
        }}
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          aria-hidden="true"
          style={{ flex: "none" }}
        >
          <path d="M4 7h10M18 7h2M4 17h4M12 17h8" />
          <circle cx="16" cy="7" r="2" />
          <circle cx="10" cy="17" r="2" />
        </svg>
        <span style={{ flex: 1, minWidth: 0, textWrap: "pretty" }}>
          {riassunto(
            criteri,
            criteri.alt ?? altezzaImp,
            oreEMinuti((criteri.dur ?? durataImp) * 60),
          )}
        </span>
        <span style={{ flex: "none", fontWeight: 600 }}>
          {t(tel && critOn ? "planner.list.closeCriteria" : "planner.list.change")}
        </span>
      </button>
    ) : null

  const laLista = (
    <CieloLista
      quale={quale}
      lista={lista.data}
      sotto={sotto}
      criteri={
        <>
          {rigaCriteri}
          {tel && critOn && quale === "best" && (
            <div
              style={{
                padding: "14px 16px",
                borderRadius: 18,
                boxShadow: "inset 0 0 0 1.5px var(--linea)",
              }}
            >
              {pannelloCriteri()}
            </div>
          )}
        </>
      }
      tutti={tutti}
      onTutti={() => setTutti(!tutti)}
      scelto={scelto}
      onScegli={scegli}
    />
  )

  const scorciatoie = LISTE.map((k) => ({
    k,
    n: perLista[k].data?.total ?? null,
    sel: quale === k,
  }))
  const caricoIlCielo = migliori.isPending
  const errore = migliori.isError && !migliori.data
  const erroreScheda = scelto !== null && oggetto.isError ? oggetto.error.message : null

  const scheda =
    oggetto.data && scelto ? (
      <PlannerScheda
        oggetto={oggetto.data}
        notte={stanotte}
        telefono={tel}
        onChiudi={chiudiScheda}
        onPianifica={() => segna(scelto, scelto)}
      />
    ) : null

  const modi = (
    <div
      role="radiogroup"
      aria-label={t("planner.modes")}
      className={
        tel ? "al-scelta al-scelta--sottili" : "al-scelta al-scelta--segmentato al-scelta--sottili"
      }
    >
      {MODI.map(([k, attivo]) => (
        <button
          key={k}
          type="button"
          className="al-scelta__voce"
          role="radio"
          aria-checked={attivo}
          disabled={!attivo}
        >
          {t(k)}
        </button>
      ))}
    </div>
  )

  const inquadra = piano !== null && piano === scelto && oggetto.data !== undefined
  const cielo: CSSProperties = {
    position: "relative",
    height: inquadra ? ALTEZZA_INQUADRA : ALTEZZA[formato],
    borderRadius: tel ? "var(--raggio-carta-tel)" : "var(--raggio-carta)",
    overflow: "hidden",
    background: `radial-gradient(120% 90% at 50% ${tel ? 52 : 58}%, var(--cielo-fondo) 0%, var(--cielo) 64%)`,
    color: "var(--cielo-testo)",
    fontFamily: "var(--carattere)",
    isolation: "isolate",
  }

  let sezione: ReactNode
  if (inquadra && oggetto.data && tel) {
    // tavola v84 348: on the phone the Inquadratura takes the whole screen
    sezione = (
      <PlannerInquadraTelefono
        key={piano}
        oggetto={oggetto.data}
        setupIniziale={setupIniziale}
        notte={stanotte}
        sito={sito}
        oreMese={oreMese}
        onTorna={() => segna(scelto, null)}
      />
    )
  } else if (inquadra && oggetto.data) {
    sezione = (
      <section aria-label={t("planner.plan.aria", { id: oggetto.data.row.name })} style={cielo}>
        <PlannerInquadra
          key={piano}
          oggetto={oggetto.data}
          setupIniziale={setupIniziale}
          notte={stanotte}
          sito={sito}
          oreMese={oreMese}
          onTorna={() => segna(scelto, null)}
        />
      </section>
    )
  } else if (tel) {
    sezione = (
      <section
        aria-label={sito ? t("planner.sky", { sito }) : t("planner.sky.noSite")}
        style={cielo}
      >
        {caricoIlCielo && <AlCentro>{t("planner.loading")}</AlCentro>}
        <div style={{ position: "absolute", top: 10, right: 10, zIndex: 4 }}>
          <button
            type="button"
            className="al-bottone al-bottone--cielo al-bottone--icona"
            onClick={() => setCercaTel(true)}
            aria-label={t("planner.search")}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="7" />
              <path d="M20 20l-3.5-3.5" />
            </svg>
          </button>
        </div>
        {cercaTel && (
          <div
            style={{
              position: "absolute",
              top: 10,
              left: 10,
              right: 10,
              zIndex: 8,
              display: "flex",
              flexDirection: "column",
              gap: 8,
              animation: "alFadeUp .18s ease-out both",
            }}
          >
            <PlannerCerca
              q={q}
              onQ={setQ}
              aperta
              onAperta={() => undefined}
              telefono
              liste={scorciatoie}
              onLista={apriLista}
              criteriOn={false}
              criteriCambiati={cambiati}
              onScegli={scegli}
              onChiudi={() => {
                setCercaTel(false)
                setQ("")
              }}
            />
          </div>
        )}
        {scheda && (
          <div
            style={{
              position: "absolute",
              left: 8,
              right: 8,
              bottom: 8,
              maxHeight: "74%",
              zIndex: 7,
              display: "flex",
              flexDirection: "column",
            }}
          >
            {scheda}
          </div>
        )}
      </section>
    )
  } else {
    sezione = (
      <section
        aria-label={sito ? t("planner.sky", { sito }) : t("planner.sky.noSite")}
        style={cielo}
      >
        {caricoIlCielo && <AlCentro>{t("planner.loading")}</AlCentro>}
        <div
          style={{
            position: "absolute",
            top: 18,
            right: 18,
            width: `min(${listaOn && !critOn ? 440 : 360}px, calc(100% - 36px))`,
            zIndex: 6,
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <PlannerCerca
            q={q}
            onQ={setQ}
            aperta={cercaAperta}
            onAperta={setCercaAperta}
            telefono={false}
            liste={scorciatoie}
            onLista={apriLista}
            criteriOn={critOn}
            criteriCambiati={cambiati}
            onCriteri={() => {
              setCritOn(!critOn)
              setCercaAperta(false)
            }}
            onScegli={scegli}
          />
          {critOn && (
            <div
              style={{
                ...POPOVER,
                padding: "16px 18px",
                maxHeight: "max(400px, min(600px, calc(100vh - 360px)))",
              }}
            >
              {pannelloCriteri(
                () => setCritOn(false),
                () => apriLista("best"),
              )}
            </div>
          )}
          {listaOn && !critOn && (
            <div
              style={{
                ...POPOVER,
                padding: "12px 18px 16px",
                maxHeight: "max(420px, min(640px, calc(100vh - 340px)))",
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 10,
                }}
              >
                <span style={{ fontSize: 12, color: "var(--tenue)" }}>
                  {t("planner.list.onMap")}
                </span>
                <button
                  type="button"
                  className="al-bottone al-bottone--icona al-bottone--tenue"
                  onClick={() => setListaOn(false)}
                  aria-label={t("planner.list.close")}
                >
                  {"\u00d7"}
                </button>
              </div>
              {laLista}
            </div>
          )}
        </div>
        {scheda && !listaOn && !critOn && (
          <div
            style={{
              position: "absolute",
              top: 76,
              right: 18,
              width: 344,
              maxHeight: "calc(100% - 94px)",
              zIndex: 5,
              display: "flex",
              flexDirection: "column",
            }}
          >
            {scheda}
          </div>
        )}
      </section>
    )
  }

  const conAvviso =
    errore || erroreScheda !== null || senzaSito || stato === "pending" || stato === "stale"
  const avvisi = conAvviso && (
    <div
      style={{ gridColumn: "1 / -1", display: "flex", flexDirection: "column", gap: tel ? 12 : 16 }}
    >
      {errore && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="!"
          titolo={t("planner.failed")}
          testo={t("planner.failed.why")}
          azione={t("action.retry")}
          onAzione={() => void migliori.refetch()}
        />
      )}
      {erroreScheda !== null && !errore && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="!"
          titolo={erroreScheda}
          azione={t("planner.card.close")}
          onAzione={chiudiScheda}
        />
      )}
      {senzaSito && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="?"
          titolo={t("planner.noSite")}
          testo={t("planner.noSite.why")}
          azione={t("planner.noSite.how")}
          onAzione={() => void vai("/impostazioni/siti")}
        />
      )}
      {(stato === "pending" || stato === "stale") && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="?"
          titolo={t(stato === "pending" ? "planner.pending" : "planner.stale")}
        />
      )}
    </div>
  )

  const sottoIlCielo = (
    <>
      {avvisi}
      {oggetto.data && scelto && (
        <CieloNotte
          oggetto={oggetto.data}
          notte={stanotte}
          sito={sito}
          oreMese={oreMese}
          pctStagione={pctStagione}
          formato={formato}
          intero={inquadra}
        />
      )}
    </>
  )

  return (
    <Pagina formato={formato}>
      <div
        data-pagina="planner"
        style={{ display: "flex", flexDirection: "column", gap: tel ? 12 : 16 }}
      >
        {/* [T] v84 `M.sopra && !qOn`: the Inquadratura hides the modes */}
        {!inquadra && modi}
        {sezione}
        {tel && listaOn && !inquadra && (
          <Carta formato="telefono" colonne={12} padding="14px 18px 18px" gap={8}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 10,
              }}
            >
              <span style={{ fontSize: 12, color: "var(--tenue)" }}>{t("planner.list.onMap")}</span>
              <button
                type="button"
                className="al-bottone al-bottone--icona al-bottone--tenue"
                onClick={() => setListaOn(false)}
                aria-label={t("planner.list.close")}
              >
                {"\u00d7"}
              </button>
            </div>
            {laLista}
          </Carta>
        )}
        {/* [T] v84 `M.sotto = M.cielo && !qOn`: under the phone's Inquadratura nothing */}
        {tel ? (
          !inquadra && sottoIlCielo
        ) : (
          <div
            style={{ display: "grid", gridTemplateColumns: "repeat(12,minmax(0,1fr))", gap: 16 }}
          >
            {sottoIlCielo}
          </div>
        )}
      </div>
    </Pagina>
  )
}

function AlCentro({ children }: { children: ReactNode }) {
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        display: "grid",
        placeItems: "center",
        zIndex: 1,
        pointerEvents: "none",
        padding: 24,
        textAlign: "center",
      }}
    >
      <span style={{ fontSize: 14, color: "var(--cielo-tenue)" }}>{children}</span>
    </div>
  )
}
