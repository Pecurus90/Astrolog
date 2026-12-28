/**
 * What three.js draws of the dome (tavola v139 `cupola.js`): stars, objects, Milky Way, my hours,
 * lines, the ground with the site's edges. It only draws: places and moves come from `vista`.
 */
import {
  AdditiveBlending,
  BackSide,
  BufferGeometry,
  CircleGeometry,
  Color,
  DataTexture,
  DoubleSide,
  Float32BufferAttribute,
  Group,
  type IUniform,
  LinearFilter,
  LineSegments,
  type Material,
  Mesh,
  MeshBasicMaterial,
  type Object3D,
  PerspectiveCamera,
  Points,
  Quaternion,
  Scene,
  ShaderMaterial,
  SphereGeometry,
  type Texture,
  Vector3,
} from "three"

import type { OggettoSulCielo } from "../api/cielo"
import type { CartaDelCielo } from "../api/cupola"
import { type Bordo, bordoA, daAltAz, direzione, fra, misto, RAD, type V3 } from "./conti"
import type { Mostra } from "./segni"
import type { Sguardo } from "./vista"

/** Reads a colour of the sheet by its token. */
export type Tinta = (token: string) => string

// Shared by every shader: under the horizon nothing (dome), and the half toward the eye open.
const TAGLIO = `uniform vec3 uSu; uniform float uTaglio; uniform vec3 uDavanti; uniform float uAperta;
float resta(vec3 p){ vec3 q = normalize(p); return mix(1.0, smoothstep(-0.003, 0.012, dot(q, uSu)), uTaglio)
  * (1.0 - uAperta*smoothstep(0.02, 0.16, dot(q, uDavanti))); }`
// a vertex's place in the world
const POSTO = `vec4 wp = modelMatrix*vec4(position,1.0);`
// and on the screen
const SULLO_SCHERMO = `gl_Position = projectionMatrix*viewMatrix*wp;`

// what a shader reads, by name
type Valori = Record<string, IUniform>

// Light added to the sky, see-through: what every luminous thing of the dome is.
const luce = (uniforms: Valori, vertexShader: string, fragmentShader: string) =>
  new ShaderMaterial({
    uniforms,
    vertexShader: `${TAGLIO} ${vertexShader}`,
    fragmentShader,
    transparent: true,
    depthWrite: false,
    blending: AdditiveBlending,
    side: DoubleSide,
  })

// a shape from its points, three numbers each
const geometria = (posizioni: readonly number[]) =>
  new BufferGeometry().setAttribute("position", new Float32BufferAttribute(posizioni, 3))

// Drawn in this order, never dropped for being out of view: the camera sits among them.
function metti<T extends Object3D>(dove: Object3D, cosa: T, ordine: number): T {
  cosa.renderOrder = ordine
  cosa.frustumCulled = false
  dove.add(cosa)
  return cosa
}

/** A star's colour from its B-V ([T] cupola.js `bvCol`): blue, white, orange. */
export function coloreDellaStella(bv: number | null): V3 {
  // not measured: a white star
  const t = (fra(bv ?? 0.3, -0.4, 2) + 0.4) / 2.4
  if (t < 0.3) return [misto(0.66, 0.92, t / 0.3), misto(0.76, 0.95, t / 0.3), 1]
  const k = t < 0.55 ? (t - 0.3) / 0.25 : (t - 0.55) / 0.45
  return t < 0.55
    ? [misto(0.92, 1, k), misto(0.95, 0.96, k), misto(1, 0.86, k)]
    : [1, misto(0.96, 0.72, k), misto(0.86, 0.5, k)]
}

// the stars: larger the brighter, fainter near the limit of the zoom
function stelle(carta: CartaDelCielo, comuni: Valori) {
  const { ra_deg, dec_deg, magnitude, color_bv } = carta.stars
  const g = geometria(ra_deg.flatMap((ra, i) => direzione(ra, dec_deg[i] ?? 0)))
  g.setAttribute("aMag", new Float32BufferAttribute(magnitude, 1))
  g.setAttribute("aCol", new Float32BufferAttribute(color_bv.flatMap(coloreDellaStella), 3))
  const m = luce(
    { ...comuni, uFino: { value: 5.6 }, uGrande: { value: 1 } },
    `attribute float aMag; attribute vec3 aCol; uniform float uFino, uGrande, uPx; varying vec3 vCol; varying float vA;
     void main(){ ${POSTO} vA = resta(wp.xyz)*smoothstep(uFino+0.35, uFino-0.6, aMag)*clamp(0.5+0.18*(uFino-aMag), 0.0, 1.0);
       gl_PointSize = clamp(1.5*pow(10.0, 0.13*(uFino-aMag))*uGrande, 1.3, 12.0)*uPx; vCol = aCol; ${SULLO_SCHERMO} }`,
    `varying vec3 vCol; varying float vA; void main(){ float r = length(gl_PointCoord-0.5)*2.0; if(r>1.0) discard;
       float k = exp(-r*r*6.5); gl_FragColor = vec4(mix(vCol, vec3(1.0), k*0.45), k*vA); }`,
  )
  return new Points(g, m)
}

// The catalogue's objects: a dot, and a ring as large as the object once it is wide enough.
function oggetti(comuni: Valori) {
  const m = luce(
    { ...comuni, uRad: { value: 800 }, uSpenti: { value: 0 } },
    `attribute float aLato; attribute vec3 aCol; uniform float uRad, uPx, uSpenti; varying vec3 vCol; varying float vA, vAnello, vFilo;
     void main(){ ${POSTO} vec4 mv = viewMatrix*wp; float px = aLato/60.0*0.0174533*uRad/max(0.05, length(mv.xyz));
       vA = resta(wp.xyz)*mix(1.0, 0.22, uSpenti); vAnello = smoothstep(7.0, 22.0, px);
       float lato = clamp(px*1.15, 5.0, 480.0); vFilo = 3.0/lato; gl_PointSize = lato*uPx; vCol = mix(aCol, vec3(0.85,0.86,0.92), uSpenti); gl_Position = projectionMatrix*mv; }`,
    `varying vec3 vCol; varying float vA, vAnello, vFilo; void main(){ float r = length(gl_PointCoord-0.5)*2.0; if(r>1.0) discard;
       float punto = exp(-r*r*5.0); float anello = smoothstep(1.0-2.0*vFilo, 1.0-vFilo, r)*smoothstep(1.0, 1.0-0.5*vFilo, r);
       gl_FragColor = vec4(vCol, mix(punto, anello*0.85+(1.0-r)*0.1, vAnello)*vA*0.95); }`,
  )
  return new Points(new BufferGeometry(), m)
}

/** A sphere whose picture runs with right ascension, 0 to 360, and declination from the south. */
export function sferaDelCielo(raggio: number, nx = 144, ny = 72): BufferGeometry {
  const posizioni: number[] = []
  const uv: number[] = []
  const facce: number[] = []
  for (let j = 0; j <= ny; j++)
    for (let i = 0; i <= nx; i++) {
      posizioni.push(...direzione((i / nx) * 360, (j / ny) * 180 - 90).map((x) => x * raggio))
      uv.push(i / nx, j / ny)
      const a = j * (nx + 1) + i
      if (i < nx && j < ny) facce.push(a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1)
    }
  const g = geometria(posizioni)
  g.setAttribute("uv", new Float32BufferAttribute(uv, 2))
  g.setIndex(facce)
  return g
}

// A picture laid over the whole sky.
const DIPINTA = `varying vec2 vUv; varying float vA; void main(){ ${POSTO} vA = resta(wp.xyz); vUv = uv; ${SULLO_SCHERMO} }`

// the Milky Way's light, blue where faint and warm where bright
function viaLattea(comuni: Valori) {
  const m = luce(
    { ...comuni, uTex: { value: null }, uOp: { value: 0 } },
    DIPINTA,
    `uniform sampler2D uTex; uniform float uOp; varying vec2 vUv; varying float vA; void main(){ float m = pow(texture2D(uTex, vUv).r, 1.05);
       vec3 c = mix(vec3(0.5,0.58,0.86), vec3(0.98,0.88,0.74), smoothstep(0.3, 0.95, m)); gl_FragColor = vec4(c, m*uOp*vA); }`,
  )
  return new Mesh(sferaDelCielo(1), m)
}

// my hours painted on the sky, just under the stars
function calore(comuni: Valori) {
  const m = new ShaderMaterial({
    uniforms: { ...comuni, uTex: { value: null }, uOp: { value: 0 } },
    vertexShader: `${TAGLIO} ${DIPINTA}`,
    fragmentShader: `uniform sampler2D uTex; uniform float uOp; varying vec2 vUv; varying float vA; void main(){ vec4 t = texture2D(uTex, vUv); gl_FragColor = vec4(t.rgb, t.a*uOp*vA); }`,
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
  })
  return new Mesh(sferaDelCielo(0.996), m)
}

/** How a line is drawn: its colour, dashes per unit (0: whole), and what of the cut it follows. */
interface Tratto {
  colore: string
  trattini?: number
  comuni: Valori
}

// lines through points; each knows how far along it is, for its dashes
function linea(spezzate: readonly (readonly V3[])[], { colore, trattini = 0, comuni }: Tratto) {
  const posizioni: number[] = []
  const lungo: number[] = []
  for (const punti of spezzate) {
    let fin = 0
    punti.slice(1).forEach((b, i) => {
      const a = punti[i] ?? b
      const passo = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2])
      posizioni.push(...a, ...b)
      lungo.push(fin, (fin += passo))
    })
  }
  const g = geometria(posizioni)
  g.setAttribute("aLungo", new Float32BufferAttribute(lungo, 1))
  const m = new ShaderMaterial({
    uniforms: {
      ...comuni,
      uCol: { value: new Color(colore) },
      uOp: { value: 0 },
      uTrattini: { value: trattini },
    },
    vertexShader: `${TAGLIO} attribute float aLungo; varying float vA, vL; void main(){ ${POSTO} vA = resta(wp.xyz); vL = aLungo; ${SULLO_SCHERMO} }`,
    fragmentShader: `uniform vec3 uCol; uniform float uOp, uTrattini; varying float vA, vL; void main(){ if(uTrattini > 0.0 && fract(vL*uTrattini) > 0.55) discard; gl_FragColor = vec4(uCol, uOp*vA); }`,
    transparent: true,
    depthWrite: false,
  })
  return new LineSegments(g, m)
}

// Along the sphere between two stars, not through it.
function arco(a: V3, b: V3): V3[] {
  return Array.from({ length: 7 }, (_, i) => {
    const v = [0, 1, 2].map((j) => misto(a[j] ?? 0, b[j] ?? 0, i / 6))
    const l = Math.hypot(...v)
    return v.map((x) => x / l) as unknown as V3
  })
}

/** Right ascension and declination, or azimuth and altitude, every so many degrees. */
function griglia(
  cerchi: readonly number[],
  [da, fino]: readonly [number, number],
  punto: (giro: number, su: number) => V3,
) {
  const giri = (passo: number) => Array.from({ length: 360 / passo + 1 }, (_, i) => i * passo)
  const salita = Array.from({ length: (fino - da) / 4 + 1 }, (_, i) => da + i * 4)
  return [
    ...cerchi.map((su) => giri(3).map((g) => punto(g, su))),
    ...giri(30)
      .slice(1)
      .map((g) => salita.map((su) => punto(g, su))),
  ]
}

// the azimuths of the horizon, a degree and a half apart
const GRADI = Array.from({ length: 241 }, (_, i) => i * 1.5)

/** A wall along the horizon between two edges, open where one of them is not there. */
export function muro(sotto: (az: number) => number | null, sopra: (az: number) => number | null) {
  const posizioni: number[] = []
  const facce: number[] = []
  let prima = false
  for (const az of GRADI) {
    const [giu, su] = [sotto(az), sopra(az)]
    const qui = giu !== null && su !== null
    if (qui) {
      posizioni.push(...daAltAz({ alt: giu, az }, 0.994), ...daAltAz({ alt: su, az }, 0.994))
      const n = posizioni.length / 3
      if (prima) facce.push(n - 4, n - 3, n - 1, n - 4, n - 1, n - 2)
    }
    prima = qui
  }
  const g = geometria(posizioni)
  g.setIndex(facce)
  return g
}

/** The edge's own line, broken where the sky is free. */
export function filoDelBordo(alto: (az: number) => number | null): V3[][] {
  const fili: V3[][] = [[]]
  for (const az of GRADI) {
    const alt = alto(az)
    if (alt === null) fili.push([])
    else fili[fili.length - 1]?.push(daAltAz({ alt, az }, 0.993))
  }
  return fili.filter((f) => f.length > 1)
}

/** The scene: what is set once, and what each moment changes. */
export function creaScena(carta: CartaDelCielo, tinta: Tinta, px: number) {
  const scena = new Scene()
  const camera = new PerspectiveCamera(40, 1, 0.002, 60)
  const cielo = metti(scena, new Group(), 0)
  const terra = metti(scena, new Group(), 0)
  const su = { value: new Vector3(0, 1, 0) }
  const davanti = { value: new Vector3(0, 0, 1) }
  const taglio = { value: 1 }
  const aperta = { value: 1 }
  const comuni: Valori = {
    uSu: su,
    uTaglio: taglio,
    uDavanti: davanti,
    uAperta: aperta,
    uPx: { value: px },
  }
  // the horizon and its grid go all the way round
  const interi: Valori = { ...comuni, uTaglio: { value: 0 }, uAperta: { value: 0 } }
  const aperti: Valori = { ...comuni, uTaglio: { value: 0 } }

  const via = metti(cielo, viaLattea(comuni), 1)
  const caldo = metti(cielo, calore(comuni), 2)
  const filo = (dove: Group, s: readonly (readonly V3[])[], t: Tratto, ordine = 3) =>
    metti(dove, linea(s, t), ordine)
  const figure = filo(
    cielo,
    carta.constellations.flatMap((f) =>
      f.lines.map((l) =>
        l.slice(1).flatMap((b, i) => {
          const a = l[i] ?? b
          return arco(direzione(...a), direzione(...b))
        }),
      ),
    ),
    { colore: tinta("--cielo-costellazioni"), comuni },
  )
  const eclittica = filo(cielo, [carta.ecliptic.map((p) => direzione(...p))], {
    colore: tinta("--cielo-eclittica"),
    trattini: 22,
    comuni,
  })
  const equatoriale = filo(cielo, griglia([-60, -30, 0, 30, 60], [-88, 88], direzione), {
    colore: tinta("--cielo-equatore"),
    comuni,
  })
  const altazimutale = filo(
    terra,
    griglia([30, 60], [0, 84], (az, alt) => daAltAz({ alt, az })),
    {
      colore: tinta("--cielo-azimut"),
      comuni: aperti,
    },
  )
  const cerchio = (alt: number, r = 1) => [GRADI.map((az) => daAltAz({ alt, az }, r))]
  const orizzonte = filo(
    terra,
    cerchio(0),
    { colore: tinta("--cielo-orizzonte-linea"), comuni: interi },
    4,
  )
  const minima = filo(terra, [], { colore: tinta("--cielo-orizzonte-linea"), comuni: aperti }, 4)
  const oggettiSu = metti(cielo, oggetti(comuni), 5)
  const stelleSu = metti(cielo, stelle(carta, comuni), 6)

  // the ground: a disc from outside, a bowl under the eye from inside
  const scuro = new Color(tinta("--cielo-orizzonte"))
  const suolo = metti(
    terra,
    new Mesh(
      new CircleGeometry(1, 160).rotateX(-Math.PI / 2),
      new MeshBasicMaterial({ color: scuro, transparent: true, side: DoubleSide }),
    ),
    0,
  )
  const conca = metti(
    terra,
    new Mesh(
      new SphereGeometry(0.992, 96, 24, 0, Math.PI * 2, Math.PI / 2 + 0.002, Math.PI / 2),
      new MeshBasicMaterial({ color: scuro, transparent: true, side: BackSide }),
    ),
    0,
  )
  const pareti = metti(
    terra,
    new Mesh(
      new BufferGeometry(),
      new MeshBasicMaterial({ color: scuro, transparent: true, side: DoubleSide }),
    ),
    8,
  )
  const tetto = metti(terra, new Mesh(new BufferGeometry(), pareti.material), 8)
  const bordi = filo(terra, [], { colore: tinta("--cielo-tenue"), comuni: aperti }, 9)
  const guscio = metti(
    scena,
    new Mesh(
      new SphereGeometry(1.004, 96, 48),
      luce(
        { ...comuni, uOp: { value: 0 }, uCol: { value: new Color(tinta("--cielo-guscio")) } },
        `varying vec3 vN, vV; varying float vA; void main(){ ${POSTO} vN = normalize(mat3(modelMatrix)*normal); vV = normalize(cameraPosition-wp.xyz); vA = resta(wp.xyz); ${SULLO_SCHERMO} }`,
        `uniform float uOp; uniform vec3 uCol; varying vec3 vN, vV; varying float vA; void main(){ float f = pow(1.0-abs(dot(normalize(vN), normalize(vV))), 3.0); gl_FragColor = vec4(uCol, f*uOp*vA); }`,
      ),
    ),
    7,
  )

  // a new shape in the place of the one before
  const nuova = (m: Mesh | LineSegments | Points, g: BufferGeometry) => {
    m.geometry.dispose()
    m.geometry = g
  }
  const immagine = (m: { material: ShaderMaterial }, t: Texture) => {
    ;(m.material.uniforms["uTex"]?.value as Texture | null)?.dispose()
    posa(m, "uTex", t)
  }

  return {
    scena,
    camera,
    /** The Milky Way's picture, once it is here. */
    conViaLattea: (t: Texture) => immagine(via, t),
    /** My hours painted over the sky: RGBA, `largo` by `alto`. */
    conCalore: (
      dati: Uint8Array<ArrayBuffer>,
      { largo, alto }: { largo: number; alto: number },
    ) => {
      const t = new DataTexture(dati, largo, alto)
      t.minFilter = t.magFilter = LinearFilter
      t.needsUpdate = true
      immagine(caldo, t)
    },
    /** The catalogue's objects of the view. */
    conOggetti: (lista: readonly OggettoSulCielo[]) => {
      const g = geometria(lista.flatMap((o) => direzione(o.ra_deg, o.dec_deg)))
      g.setAttribute(
        "aLato",
        new Float32BufferAttribute(
          lista.map((o) => o.size_major_arcmin ?? 0),
          1,
        ),
      )
      const colori = new Map<string, V3>()
      const di = (gruppo: string): V3 => {
        const gia = colori.get(gruppo)
        if (gia) return gia
        // as the sheet writes it: the legend's dot and this one are the same colour
        const { r, g: v, b } = new Color(tinta(`--oggetti-${gruppo}`)).convertLinearToSRGB()
        colori.set(gruppo, [r, v, b])
        return [r, v, b]
      }
      g.setAttribute(
        "aCol",
        new Float32BufferAttribute(
          lista.flatMap((o) => di(o.group)),
          3,
        ),
      )
      nuova(oggettiSu, g)
    },
    /** The site's two edges, margin included, and the Criteri's minimum altitude. */
    conBordi: (basso: Bordo, alto: Bordo, altezza: number) => {
      const giu = (az: number) => Math.max(0, bordoA(basso, az) ?? 0)
      const sopra = (az: number) => bordoA(alto, az)
      nuova(
        pareti,
        muro(() => -0.3, giu),
      )
      nuova(
        tetto,
        muro(sopra, () => 89.9),
      )
      const linee = [...filoDelBordo(giu), ...filoDelBordo(sopra)]
      nuova(bordi, linea(linee, { colore: "#000", comuni }).geometry)
      nuova(minima, linea(cerchio(altezza, 0.998), { colore: "#000", comuni }).geometry)
    },
    /** Everything a moment changes, then it is ready to draw. */
    aggiorna: (
      { camera: c, giri, occhio: o, quadro: q }: Sguardo,
      mostra: Mostra,
      ore: boolean,
    ) => {
      cielo.quaternion.set(...giri.cielo)
      terra.quaternion.set(...giri.terra)
      su.value.set(0, 1, 0).applyQuaternion(new Quaternion(...giri.terra))
      davanti.value.set(...o.davanti)
      taglio.value = 1 - c.sfera
      aperta.value = o.aperta

      camera.position.set(...o.posto)
      camera.lookAt(...o.guarda)
      camera.fov = o.campo
      camera.aspect = q.largo / q.alto
      camera.setViewOffset(q.largo, q.alto, q.sposta, 0, q.largo, q.alto)
      camera.updateProjectionMatrix()

      // [T] cupola.js `uniformi`: closer, fainter stars and larger ones
      const zoom = Math.log2(90 / o.campo)
      const { dentro } = c
      const suTerra = 1 - c.sfera
      posa(stelleSu, "uFino", misto(5.5, fra(5.7 + 0.75 * zoom, 5.7, 7), dentro))
      posa(stelleSu, "uGrande", misto(1, fra(1 + 0.18 * zoom, 1, 1.7), dentro))
      posa(oggettiSu, "uRad", q.alto / 2 / Math.tan((o.campo / 2) * RAD))
      posa(oggettiSu, "uSpenti", ore ? 1 : 0)
      const op = (m: { material: ShaderMaterial }, acceso: boolean, quanto: number) =>
        posa(m, "uOp", acceso ? quanto : 0)
      op(via, mostra.milkyWay && pronta(via), ore ? 0.26 : 0.52)
      op(caldo, ore && pronta(caldo), 0.82)
      op(figure, mostra.constellations, ore ? 0.24 : 0.42)
      op(eclittica, mostra.ecliptic, 0.6)
      op(altazimutale, mostra.grid, 0.22 * suTerra)
      op(equatoriale, mostra.grid, 0.2 * c.sfera)
      op(orizzonte, true, misto(0.6, 0.75, c.sfera))
      op(minima, mostra.minimum, 0.55 * suTerra)
      op(bordi, true, 0.5 * suTerra)
      op(guscio, true, 0.55 * (1 - dentro))
      opaca(suolo, misto(0.62, 0.94, dentro) * suTerra)
      opaca(conca, dentro * suTerra)
      opaca(pareti, 0.96 * dentro * suTerra)
      tetto.visible = pareti.visible
    },
    /** Gives the card back what the scene took. */
    libera: () =>
      scena.traverse((x) => {
        if (!(x instanceof Mesh || x instanceof LineSegments || x instanceof Points)) return
        x.geometry.dispose()
        const m = x.material as Material
        if (m instanceof ShaderMaterial) (m.uniforms["uTex"]?.value as Texture | null)?.dispose()
        m.dispose()
      }),
  }
}

// sets a shader's value, if it has it
function posa(m: { material: ShaderMaterial }, nome: string, valore: unknown) {
  const u = m.material.uniforms[nome]
  if (u) u.value = valore
}

// its picture is here
const pronta = (m: { material: ShaderMaterial }) => m.material.uniforms["uTex"]?.value !== null

// how solid a part of the ground is; nearly nothing: not drawn
function opaca(m: Mesh<BufferGeometry, MeshBasicMaterial>, quanto: number) {
  m.material.opacity = quanto
  m.visible = quanto > 0.02
}
