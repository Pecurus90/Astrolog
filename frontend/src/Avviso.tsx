import type { ReactNode } from "react"

/**
 * Un avviso: com'e' andata, e cosa puoi farci.
 *
 * - **Il segno viene prima della parola, e non e' un colore.** WCAG 2.2, 1.4.1: chi non distingue
 *   verde e rosso deve capire lo stesso. Lo separa la forma del tondo che il foglio disegna per
 *   tono, e la parola del titolo; un carattere solo per l'allarme e il buono (Design, 14/10). Il
 *   segno e' `aria-hidden`: chi ascolta sente gia' l'urgenza dal ruolo.
 * - **Il ruolo dice l'urgenza, e di solito lo decide il tono**: solo l'allarme interrompe chi sta
 *   leggendo (`alert`), gli altri aspettano una pausa (`status`). Un esito che non e' un guasto
 *   non ha diritto di tagliare la parola a nessuno. Chi chiama puo' **scavalcarlo**, e serve: la
 *   cartella che non si raggiunge e' un allarme, ma compare dopo un gesto di chi sta guardando
 *   quel punto -- interromperlo per dirgli cio' che sta gia' leggendo e' rumore.
 * - **Cio' che si puo' fare sta DENTRO l'avviso che lo motiva.** Un *Riprova* staccato costringe
 *   chi legge "la ricerca non ha risposto" a cercare altrove il rimedio, e il legame fra il
 *   guasto e cosa farci si perde per strada.
 * - **Il titolo e le azioni sono facoltativi, e senza non lasciano un posto vuoto**: un avviso di
 *   una riga resta di una riga.
 * - I segni sono scritti col loro codice e non incollati: il repo e' ASCII, e un glifo incollato
 *   in un file sorgente si rompe in silenzio su un terminale che non lo conosce.
 */
// Come le tavole (DECISIONI di Design, 14/10): "!" e non il segnale di pericolo, che molti sistemi
// rendono come emoji a colori fuori dal tondo. Gli altri toni hanno solo la forma del tondo.
// "ora" e "dopo" sono i passi in fila (primo avvio della Dashboard): il segno e' il loro numero.
const SEGNI = { neutro: "", attesa: "", buono: "\u2713", allarme: "!", lavoro: "", ignoto: "", ora: "", dopo: "" }

// Solo il **modificatore**: il blocco si scrive dove la classe si monta, o la guardia del
// cancello non saprebbe leggere cio' che esce da qui e lo direbbe -- giustamente, perche' una
// classe che nessuno sa leggere e' una classe che nessuno controlla.
const TONI: Record<keyof typeof SEGNI, string> = {
  neutro: "",
  attesa: "as-avviso--attesa",
  buono: "as-avviso--buono",
  allarme: "as-avviso--allarme",
  lavoro: "as-avviso--lavoro",
  // cio' che non c'e' o non si sa, senza allarme: il foglio gli disegna il tondo punteggiato
  ignoto: "as-avviso--ignoto",
  // il passo da fare adesso, e quello che viene dopo e resta spento
  ora: "as-avviso--ora",
  dopo: "as-avviso--dopo",
}

/** La pista di un lavoro che avanza, sotto la frase di un avviso: la larghezza e' un dato, l'unico
 *  `style` che il foglio ammette. Col nome e' una barra di avanzamento per chi ascolta. */
export function Avanza({ pct, nome }: { pct: number; nome?: string }) {
  const barra = nome ? { role: "progressbar", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": pct, "aria-label": nome } : {}
  return (
    <div className="as-avanza" {...barra}>
      <div className="as-avanza__pista">
        <div className="as-avanza__riempi" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

// Notice box: outcome sign, title, text with role by tone, optional progress and actions inside.
export function Avviso({
  esito,
  titolo,
  azioni,
  ruolo,
  pagina,
  sotto,
  segno,
  children,
}: {
  esito: keyof typeof SEGNI
  /** Il segno al posto di quello del tono: il numero di un passo. */
  segno?: string
  /** Cosa e' successo, in poche parole. Il testo sotto dice il resto. */
  titolo?: ReactNode
  /** Cosa si puo' fare adesso: bottoni piccoli, dentro l'avviso. */
  azioni?: ReactNode
  /** L'urgenza, quando non e' quella del tono. */
  ruolo?: "alert" | "status"
  /** In testa alla parte che manca, su carta: la riga di stato di pagina del foglio (v21). */
  pagina?: boolean
  /** Sotto la frase, nel corpo: la pista di un lavoro che avanza. */
  sotto?: ReactNode
  /** Senza: il solo titolo, senza ruolo ne' urgenza (carte statiche del Meteo, tavola meteo-stati). */
  children?: ReactNode
}) {
  return (
    <div className={["as-avviso", TONI[esito], pagina ? "as-avviso--pagina" : ""].filter(Boolean).join(" ")}>
      <span className="as-avviso__segno" aria-hidden="true">
        {segno ?? SEGNI[esito]}
      </span>
      <div className="as-avviso__corpo">
        {titolo && <p className="as-avviso__titolo">{titolo}</p>}
        {children !== undefined && (
          // a div: the text may carry its own paragraphs, and a p inside a p is split by the browser
          <div className="as-avviso__testo" role={ruolo ?? (esito === "allarme" ? "alert" : "status")}>
            {children}
          </div>
        )}
        {sotto}
      </div>
      {azioni && <div className="as-avviso__azioni">{azioni}</div>}
    </div>
  )
}
