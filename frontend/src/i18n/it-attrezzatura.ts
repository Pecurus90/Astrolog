/**
 * I testi della pagina **Attrezzatura**: i pezzi che possiedi, e quanto ti sono serviti.
 *
 * File suo per la stessa ragione delle altre pagine: `it.ts` e' al tetto di righe, e si spezza
 * per area.
 */
export const itAttrezzatura = {
  "gear.failed": "Attrezzatura non disponibile",
  // Il guscio della tavola v82: indice a carte, poi il dettaglio di cio' che scegli.
  "gear.index": "Indice dell'attrezzatura",
  "gear.components": "Strumenti",
  // Cosa manca ai piani di N.I.N.A. e i filtri posto per posto (Marco 22/12: testi brevi).
  "gear.plan.missing": "Mancano {n} dati al piano",
  "gear.plan.missing.one": "Manca {n} dato al piano",
  "gear.plan.piece": "Al piano manca: {elenco}",
  "gear.places.head": "Posto · N.I.N.A.", // glifo-ok: board separator
  "gear.places.n": "Posto {n}",
  "gear.places.edit": "Modifica i filtri di {nome}",
  "gear.places.empty": "vuoto",
  "gear.places.confirm": "da confermare",
  "gear.places.tooMany": "Un filtro sta oltre i posti della ruota.",
  "gear.places.was": "prima «{nome}»", // glifo-ok: quotes on screen
  "gear.noWheel": "Senza ruota",
  "plan.need.cameraType": "mono o a colori",
  "plan.need.cooled": "raffreddata o no",
  "plan.need.pixel": "pixel",
  "plan.need.resolution": "risoluzione",
  "plan.need.place": "conferma il posto {n}",
  "gear.rework": "{n} frame da rielaborare",
  // I generi, come si chiamano a schermo. Sono quelli che lo schema conosce: un genere nuovo
  // nasce li' e passa di qui, o resterebbe senza nome.
  "gear.kind.optics": "Telescopi e obiettivi",
  "gear.kind.mount": "Montature",
  "gear.kind.reducer": "Riduttori e spianatori",
  "gear.kind.filter_wheel": "Ruote portafiltri",
  "gear.kind.guide_scope": "Guide",
  "gear.kind.guide_camera": "Camere di guida",
  "gear.kind.focuser": "Focheggiatori",
  "gear.kind.oag": "Guide fuori asse",
  "gear.rigs": "Setup",
  // La riga di un pezzo: quanto e' servito, e cosa ci hai ripreso.
  // Dove le ore non esistono. Non e' uno zero: e' un legame che i file non portano, e finche'
  // non sei tu a dirlo l'app non lo sa.
  "gear.noHours": "non indicato nei file",
  "gear.counting": "conteggio in corso",
  // Il setup: com'e' fatto e quanto cielo inquadra davvero.
  "gear.rig.noOptics": "ottica non disponibile",
  "gear.rig.noCamera": "camera non disponibile",
  "gear.rig.mount": "su {nome}",
  "gear.focal": "{mm} mm",
  "gear.noScale": "campo non ancora disponibile",
  // La scheda: solo le righe che hanno un valore. Un campo vuoto non si scrive.
  "gear.aperture": "apertura {mm} mm",
  "gear.focalNative": "focale {mm} mm",
  "gear.pixel": "pixel {um} \u00b5m",
  "gear.pixelFromSky": "pixel {um} \u00b5m (calcolato)",
  "gear.camera.mono": "monocromatica",
  "gear.payload": "carico {kg} kg",
  "gear.weight": "peso {kg} kg",
  "gear.slots": "{n} posizioni",
  "gear.slots.one": "1 posizione",
  "gear.reducerFactor": "riduzione {fattore}\u00d7",
  "gear.backfocus": "backfocus {mm} mm",
  "gear.band": "{banda} {nm} nm",
  "gear.band.noWidth": "{banda}",
  "gear.declared": "inserito manualmente",
  // Lo stato vuoto: non e' un guasto, e' chi ha appena installato l'app.
  "gear.empty": "Nessuna attrezzatura",
  "gear.empty.why": "Arriva dai file dopo la scansione.",
  // I gesti: scrivere un pezzo che i file non nominano, e correggere la scheda di uno che c'e'.
  "gear.write.add": "Aggiungi strumento",
  "gear.write.add.title": "Nuovo strumento",
  "gear.write.edit.title": "{nome}",
  // la focale che dicono i file: col riduttore e' quella col riduttore
  "gear.write.focal": "Focale effettiva (mm)",
  "gear.write.sameAs": "Unisci a",
  "gear.write.rig.title": "Nome di {nome}",
  "gear.write.rigExists": "Setup gi\u00e0 presente (stessa ottica, stessa camera, focale entro il 5%).",
  "gear.write.spellingTaken": "Nome gi\u00e0 usato da un altro filtro.",
  "gear.write.wrongKind": "Ottica e camera vanno selezionate fra gli strumenti del tipo corrispondente.",
  // Il rifiuto dice cosa fare, non cosa e' andato storto: possiedi gia' quel nome, quindi il
  // pezzo che cerchi e' nell'elenco -- non ne serve un secondo.
  "gear.write.nameTaken":
    "Nome gi\u00e0 usato da uno strumento dello stesso tipo.",
  "gear.write.needName": "Per salvare serve il nome.",
  "gear.write.needRig": "Per salvare servono ottica, camera e focale effettiva.",
  "gear.write.rig.label": "Rinomina {nome}",
  // Il dettaglio di un setup (tavola v82, la vista del setup e `conti`).
  "gear.rig.ratio": "f/{n}",
  "gear.rig.computed": "(calcolato)",
  "gear.parts": "Parti",
  "gear.part.toSay": "da indicare",
  "gear.part.onlyFiles": "non scritto nei file: lo dicono solo i file",
  "gear.part.byHand": "(scelta a mano)",
  "gear.part.select.label": "Seleziona {parte}",
  "gear.part.open": "Apri {nome} fra gli strumenti",
  "gear.part.title": "{parte} di {nome}",
  "gear.part.field.files": "{parte} (vuoto: dai file)",
  "gear.part.addOne": "aggiungine uno",
  // Il treno ottico (tavola v82, 63-66 e `treno` 447).
  "gear.train": "Treno ottico",
  "gear.train.pieces": "Pezzi del treno",
  "gear.train.note": "non in scala",
  "gear.train.label": "Treno ottico di {nome}, schema non in scala",
  "gear.train.piece": "{tipo}: {nome}",
  "gear.train.open": "{tipo}: {nome}, apri",
  "gear.slot.spacer": "distanziali",
  "gear.slot.guide": "guida",
  "gear.slot.software": "programma di ripresa",
  "gear.field.word": "campo",
  "gear.field.sides": "{larghezza}° × {altezza}°", // glifo-ok: board glyph
  "gear.field.scaleFromSky": "arcosecondi per pixel · ricavati dal cielo", // glifo-ok: board glyph
  "gear.field.scaleFromSky.one": "arcosecondo per pixel · ricavati dal cielo", // glifo-ok: board glyph
  "gear.field.moon": "Luna piena, per misura",
  "gear.field.compare": "Il campo di {nome} a confronto con gli altri setup e la Luna piena",
  "gear.field.compare.alone": "Il campo di {nome} a confronto con la Luna piena",
  "gear.field.legend": "Setup a confronto",
  "gear.numbers": "Dati del setup",
  "gear.n.focal_ratio": "Rapporto focale",
  "gear.n.focal_ratio.sub": "focale effettiva {mm} mm",
  "gear.n.arcsecPx": "{n}″/px", // glifo-ok: board glyph
  "gear.n.onSky": "sul cielo {n}″/px", // glifo-ok: board glyph
  "gear.n.onSky.none": "sul cielo: non ancora misurato",
  "gear.n.seeing": "{cielo} · ottimo con seeing fra {da} e {a}″; il giudizio della notte sta in Meteo", // glifo-ok: board glyph
  "gear.n.field": "Campo previsto",
  "gear.n.field.sky": "sul cielo {larghezza}° × {altezza}°", // glifo-ok: board glyph
  "gear.n.sensor_size": "Dimensione del sensore",
  "gear.n.sensor.value": "{larghezza} × {altezza} mm", // glifo-ok: board glyph
  "gear.n.sensor.sub": "dalla risoluzione e dal pixel della camera",
  "gear.n.coverage": "Copertura",
  "gear.n.mm": "{n} mm",
  "gear.n.coverage.sub": "diagonale del sensore · cerchio d'immagine {mm} mm", // glifo-ok: board glyph
  "gear.n.coverage.yes": "copre il sensore",
  "gear.n.coverage.no": "non copre il sensore",
  "gear.n.guide_scale": "Scala di guida",
  "gear.n.guide.oag": "fuori asse, con la focale del setup",
  "gear.n.guide.sub": "{come} · consigliata fra {da} e {a}″/px", // glifo-ok: board glyph
  "gear.n.guide.in": "nell'intervallo",
  "gear.n.guide.out": "fuori intervallo",
  "gear.n.guide_ratio": "Rapporto guida/ripresa",
  "gear.n.guide_ratio.value": "{n}×", // glifo-ok: board glyph
  "gear.n.guide_ratio.sub": "scala di guida su campionamento",
  "gear.n.backfocus": "Backfocus del treno",
  "gear.n.backfocus.reducer": "richiesto {mm} mm dal riduttore",
  "gear.n.backfocus.optics": "richiesto {mm} mm dall'ottica",
  "gear.n.backfocus.tol": "{richiesto} · tolleranza ±{mm} mm", // glifo-ok: board glyph
  "gear.n.backfocus.noTol": "{richiesto} · {scarto} · tolleranza non disponibile", // glifo-ok: board glyph
  "gear.n.backfocus.exact": "esatto",
  "gear.n.backfocus.in": "{scarto}, in tolleranza",
  "gear.n.backfocus.short": "corto di {mm} mm",
  "gear.n.backfocus.long": "lungo di {mm} mm",
  "gear.n.load": "Carico",
  "gear.n.load.sub": "del carico della montatura · {kg} kg su {max}", // glifo-ok: board glyph
  "gear.n.load.in": "entro il carico",
  "gear.n.load.out": "oltre il carico",
  // Cio' che manca a un conto: il campo, poi di chi. "manca il pixel della camera".
  "gear.missing": "manca {campo} {di}",
  "gear.missing.piece": "manca {pezzo}",
  "gear.missing.f.pixel_size_um": "il pixel",
  "gear.missing.f.width_px": "la risoluzione",
  "gear.missing.f.aperture_mm": "l'apertura",
  "gear.missing.f.focal_mm": "la focale",
  "gear.missing.f.image_circle_mm": "il cerchio d'immagine",
  "gear.missing.f.required_backfocus_mm": "il backfocus richiesto",
  "gear.missing.f.thickness_mm": "lo spessore",
  "gear.missing.f.weight_kg": "il peso",
  "gear.missing.f.payload_kg": "il carico",
  "gear.missing.f.other": "un dato",
  "gear.missing.of.optics": "dell'ottica",
  "gear.missing.of.camera": "della camera",
  "gear.missing.of.mount": "della montatura",
  "gear.missing.of.reducer": "del riduttore",
  "gear.missing.of.filter_wheel": "della ruota portafiltri",
  "gear.missing.of.guide_scope": "dell'ottica di guida",
  "gear.missing.of.guide_camera": "della camera di guida",
  "gear.missing.of.focuser": "del focheggiatore",
  "gear.missing.of.oag": "della guida fuori asse",
  "gear.missing.of.spacer": "del distanziale",
  "gear.missing.of.rig": "del setup",
  "gear.missing.of.guide": "della guida",
  "gear.missing.p.optics": "l'ottica",
  "gear.missing.p.camera": "la camera",
  "gear.missing.p.mount": "la montatura",
  "gear.missing.p.reducer": "il riduttore",
  "gear.missing.p.filter_wheel": "la ruota portafiltri",
  "gear.missing.p.guide_scope": "l'ottica di guida",
  "gear.missing.p.guide_camera": "la camera di guida",
  "gear.missing.p.focuser": "il focheggiatore",
  "gear.missing.p.oag": "la guida fuori asse",
  "gear.missing.p.spacer": "il distanziale",
  "gear.missing.p.rig": "il setup",
  "gear.missing.p.guide": "la guida",
  "gear.ring": "in proporzione ai frame",
  "gear.ring.label": "Filtri, in proporzione ai frame: {nomi}",
  // La scheda di un pezzo in una riga: le voci con un valore (tavola `specs`).
  "gear.spec.sensor": "sensore {nome}",
  "gear.spec.resolving": "potere risolutore {n}″", // glifo-ok: board glyph
  "gear.spec.circle": "cerchio d'immagine {mm} mm",
  "gear.spec.backfocusTol": "backfocus {mm} mm ± {tol}", // glifo-ok: board glyph
  "gear.spec.pixels": "{larghezza} × {altezza} px", // glifo-ok: board glyph
  "gear.spec.adc": "{n} bit",
  "gear.spec.obstruction": "ostruzione {n}%",
  "gear.spec.qe": "efficienza {n}%",
  "gear.spec.electrons": "{n} elettroni per ADU",
  "gear.spec.fullWell": "pozzo pieno {n} elettroni",
  "gear.spec.cooled": "raffreddata",
  "gear.spec.cooledBy": "raffreddata, {c} °C sotto l'ambiente", // glifo-ok: board glyph
  "gear.spec.payloadCw": "carico {kg} kg con contrappeso",
  "gear.spec.payloadNoCw": "{kg} kg senza",
  "gear.spec.wheelSize": "filtri da {misura}",
  "gear.spec.barlow": "barlow {fattore}×", // glifo-ok: board glyph
  "gear.spec.step": "passo {um} µm", // glifo-ok: board glyph
  "gear.spec.steps": "{n} passi",
  "gear.spec.thickness": "spessore {mm} mm",
  "gear.spec.prism": "prisma {mm} mm",
  "gear.design.refractor": "rifrattore",
  "gear.design.newtonian": "Newton",
  "gear.design.sct": "Schmidt-Cassegrain",
  "gear.design.rc": "Ritchey-Chrétien", // glifo-ok: board glyph
  "gear.design.maksutov": "Maksutov",
  "gear.design.camera_lens": "obiettivo fotografico",
  "gear.size.1.25in": "1,25″", // glifo-ok: board glyph
  "gear.size.31mm": "31 mm",
  "gear.size.36mm": "36 mm",
  "gear.size.2in": "2″", // glifo-ok: board glyph
  "gear.size.50mm_square": "50 mm quadrato",
  // Il gruppo di un tipo e il modulo di un pezzo (tavola v82 `grp`, `modulo`, `FLD`).
  "gear.edit.label": "Modifica {nome}",
  "gear.spec.mounted": "montato",
  "gear.spec.unmounted": "non montato",
  "gear.spec.fast": "per ottiche veloci",
  "gear.spec.bias": "bias {n} ADU",
  "gear.spec.biasAt": "bias {n} ADU, offset {o}",
  "gear.mount.select": "Seleziona montatura",
  "gear.form.who": "nome e modello",
  "gear.form.tech": "dati tecnici",
  "gear.form.written": "{n} di {m} scritti",
  "gear.form.fromFiles": "dai file",
  "gear.form.declared": "inserito",
  "gear.form.computed": "calcolato",
  "gear.form.range": "{campo}: un numero da {min} a {max}.",
  "gear.form.rangeWhole": "{campo}: un numero intero da {min} a {max}.",
  "gear.form.notNumber": "{campo}: serve un numero.",
  "gear.form.needSides": "{campo}: due numeri, come 6248 \u{00d7} 4176.",
  "gear.form.otherBrand": "altra…", // glifo-ok: board ellipsis
  "gear.f.brand": "Marca",
  "gear.f.newBrand": "Nuova marca",
  "gear.f.notes": "Note",
  "gear.f.optical_design": "Schema ottico",
  "gear.f.aperture_mm": "Apertura (mm)",
  "gear.f.focal_mm": "Focale nativa (mm)",
  "gear.f.image_circle_mm": "Cerchio d'immagine (mm)",
  "gear.f.required_backfocus_mm": "Backfocus richiesto (mm)",
  "gear.f.backfocus_tolerance_mm": "Tolleranza del backfocus (mm)",
  "gear.f.reducer_factor": "Fattore",
  "gear.f.resolution": "Risoluzione (px), larghezza × altezza", // glifo-ok: board text
  "gear.f.camera_type": "Tipo di sensore",
  "gear.f.pixel_size_um": "Pixel (µm)", // glifo-ok: board text
  "gear.f.adc_bits": "Bit del convertitore",
  "gear.f.obstruction_pct": "Ostruzione (% del diametro)",
  "gear.f.qe_pct": "Efficienza di picco (%)",
  "gear.f.e_per_adu": "Elettroni per ADU, al guadagno che usi",
  "gear.f.full_well_e": "Pozzo pieno (elettroni)",
  "gear.f.bias": "Bias (ADU)",
  "gear.f.biasAt": "Bias (ADU), offset {n}",
  "gear.f.biasNoOffset": "Bias (ADU), senza offset",
  "gear.f.cooling_c": "Raffreddamento (°C sotto l'ambiente)", // glifo-ok: board text
  "gear.f.thickness_mm": "Spessore (mm)",
  "gear.f.thickness_mm.camera": "Spessore fino al sensore (mm)",
  "gear.f.prism_mm": "Prisma (mm)",
  "gear.f.payload_kg": "Carico con contrappeso (kg)",
  "gear.f.payload_no_cw_kg": "Carico senza contrappeso (kg)",
  "gear.f.slots": "Numero di posizioni",
  "gear.f.filter_size": "Misura",
  "gear.f.filter_size.wheel": "Misura dei filtri",
  "gear.f.step_um": "Passo (µm)", // glifo-ok: board text
  "gear.f.total_steps": "Passi totali",
  "gear.f.weight_kg": "Peso (kg)",
  "gear.f.bands": "Quante bande",
  "gear.f.band": "Banda",
  "gear.f.bandN": "Banda {n}",
  "gear.f.width_nm": "Larghezza (nm)",
  "gear.calc.resolving": "Potere risolutore",
  "gear.calc.sensor": "Dimensione del sensore (mm)",
  "gear.calc.arcsec": "{n}″", // glifo-ok: board text
  "gear.calc.needRatio": "servono apertura e focale",
  "gear.calc.needAperture": "serve l'apertura",
  "gear.calc.needSensor": "servono risoluzione e pixel",
  "gear.write.needBand": "Per salvare serve almeno una banda.",
  "gear.write.scanning": "Scansione in corso: si salva al termine.",
  "gear.merge.final": "L'unione non è reversibile.", // glifo-ok: board text
  "gear.merge.moves": "{n} frame da rielaborare: passano a {nome}",
  "gear.delete.busy": "Eliminazione…", // glifo-ok: board ellipsis
  "gear.delete.ask": "Eliminare {nome}? Non tiene frame.",
  "gear.delete.leaves": "Esce anche da {setup}.",
  "gear.delete.inUse": "Lo usano {n} frame di {setup}: nessuna ora si perde.",
  "gear.delete.inUse.noRig": "Lo usano {n} frame: nessuna ora si perde.",
  "gear.delete.inRig": "Fa parte di {setup}: un setup è fatto della sua ottica e della sua camera.", // glifo-ok: board text
  "gear.delete.scanning": "Scansione in corso: si elimina al termine.",
  "gear.delete.inProject": "Un progetto usa questo setup: prima si elimina il progetto, o gli si cambia setup.",
}
