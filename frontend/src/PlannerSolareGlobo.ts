/**
 * The body as a globe (sistema-solare.md, "Le immagini"): its map wrapped on the ellipsoid, turned
 * to the axis and meridian of the instant, lit by the Sun where it is, Saturn with its rings. One
 * fragment shader on one canvas; without WebGL 2 the page keeps the plain disc under it.
 */

/** What a frame is drawn from: the disc's place in pixels and the body's face. */
export interface VistaDelGlobo {
  /** The disc's middle and radius, CSS pixels of the canvas. */
  cx: number
  cy: number
  r: number
  /** Position angle of the north pole, from North through East, degrees. */
  asse: number
  latitudine: number
  /** Longitude eastward of the map in the middle of the disc. */
  longitudine: number
  schiacciamento: number
  /** Lit part of the disc, 0-1, and the position angle of the bright limb. */
  luce: number
  lembo: number
  /** Without a map: the disc's colour, 0-1. */
  colore: readonly [number, number, number]
  /** A rocky ground ends its light sharply, a cloud fades toward the limb. */
  nubi: boolean
  /** Saturn's rings, from and to in equatorial radii. */
  anelli: readonly [number, number] | null
}

// One triangle over the whole canvas: the globe is all in the pixel shader.
const VERTICI = `#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }`

// x right and y up on the sky seen from Earth, z toward us; the body's axis lies in the y-z plane
const PIXEL = `#version 300 es
precision highp float;
uniform vec2 centro; uniform float r, asse, lat, lon, q, alto; uniform vec3 sole, colore;
uniform bool mappata, nubi, anellato; uniform vec2 anelli; uniform sampler2D mappa, striscia;
out vec4 esce;
const float PI = 3.141592653589793;

vec4 anello(vec2 v) {
  float sb = sin(lat);
  if (!anellato || abs(sb) < 1e-3) return vec4(0.0);
  float raggio = length(vec2(v.x, v.y / sb));
  float f = (raggio - anelli.x) / (anelli.y - anelli.x);
  if (f < 0.0 || f > 1.0) return vec4(0.0);
  return texture(striscia, vec2(f, 0.5));
}

void main() {
  vec2 s = (vec2(gl_FragCoord.x, gl_FragCoord.y) - vec2(centro.x, alto - centro.y)) / r;
  float c = cos(asse), n = sin(asse);
  vec2 v = vec2(s.x * c + s.y * n, -s.x * n + s.y * c);
  float cb = cos(lat), sb = sin(lat), q2 = q * q;
  float a = cb * cb + sb * sb / q2;
  float b = 2.0 * v.y * sb * cb * (1.0 / q2 - 1.0);
  float d = v.x * v.x + v.y * v.y * (sb * sb + cb * cb / q2) - 1.0;
  float delta = b * b - 4.0 * a * d;
  float bordo = clamp(delta / max(fwidth(delta), 1e-6) + 0.5, 0.0, 1.0);
  vec4 globo = vec4(0.0);
  float z = -1e9;
  if (bordo > 0.0) {
    z = (-b + sqrt(max(delta, 0.0))) / (2.0 * a);
    float lungo = v.y * cb + z * sb;
    vec3 k = vec3(v.x, lungo, -v.y * sb + z * cb);
    float la = asin(clamp(k.y / length(k), -1.0, 1.0)), lo = atan(k.x, k.z) + lon;
    vec2 uv = vec2(fract(lo / (2.0 * PI) + 0.5), 0.5 - la / PI);
    vec2 passo = vec2(1.0 / (r * 2.0 * PI), 1.0 / (r * PI));
    vec3 tinta = mappata
      ? textureGrad(mappa, uv, vec2(passo.x / max(cos(la), 0.05), 0.0), vec2(0.0, passo.y)).rgb
      : colore;
    vec3 normale = normalize(vec3(k.x, k.y / q2, k.z));
    vec3 luce = vec3(sole.x, sole.y * cb + sole.z * sb, -sole.y * sb + sole.z * cb);
    float incide = dot(normale, luce);
    float chiaro = nubi
      ? pow(clamp(incide, 0.0, 1.0), 0.6)
      : smoothstep(-0.01, 0.16, incide) * (0.62 + 0.38 * sqrt(clamp(incide, 0.0, 1.0)));
    globo = vec4(tinta * (0.035 + 0.965 * chiaro), 1.0) * bordo;
  }
  vec4 giro = anello(v);
  float zGiro = abs(sb) < 1e-3 ? 0.0 : -v.y * cb / sb;
  vec4 davanti = zGiro > z ? giro : globo, dietro = zGiro > z ? globo : giro;
  esce = davanti + dietro * (1.0 - davanti.a);
}`

// the unit of each texture
const MAPPA = 0
// The texture unit of the rings.
const STRISCIA = 1

/** A globe on a canvas; null where there is no WebGL 2. */
export function creaGlobo(tela: HTMLCanvasElement) {
  const gl = tela.getContext("webgl2", { premultipliedAlpha: true, preserveDrawingBuffer: true })
  if (!gl) return null
  const programma = gl.createProgram()
  for (const [tipo, testo] of [
    [gl.VERTEX_SHADER, VERTICI],
    [gl.FRAGMENT_SHADER, PIXEL],
  ] as const) {
    const pezzo = gl.createShader(tipo)
    if (!pezzo) return null
    gl.shaderSource(pezzo, testo)
    gl.compileShader(pezzo)
    gl.attachShader(programma, pezzo)
  }
  gl.linkProgram(programma)
  if (!gl.getProgramParameter(programma, gl.LINK_STATUS)) return null
  gl.useProgram(programma)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
  // one triangle larger than the canvas
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
  gl.enableVertexAttribArray(0)
  gl.vertexAttribPointer(gl.getAttribLocation(programma, "p"), 2, gl.FLOAT, false, 0, 0)
  const u = (nome: string) => gl.getUniformLocation(programma, nome)
  gl.uniform1i(u("mappa"), MAPPA)
  gl.uniform1i(u("striscia"), STRISCIA)
  const dentro = { [MAPPA]: false, [STRISCIA]: false }

  /** A picture on a unit: the map goes around, the rings' strip does not. */
  const veste = (unita: 0 | 1, immagine: TexImageSource | null) => {
    dentro[unita] = immagine !== null
    if (!immagine) return
    gl.activeTexture(gl.TEXTURE0 + unita)
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture())
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, immagine)
    gl.generateMipmap(gl.TEXTURE_2D)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
    const bordo = unita === MAPPA ? gl.REPEAT : gl.CLAMP_TO_EDGE
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, bordo)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
  }

  return {
    mappa: (i: TexImageSource | null) => veste(MAPPA, i),
    anelli: (i: TexImageSource | null) => veste(STRISCIA, i),
    disegna: (v: VistaDelGlobo, largo: number, alto: number, fitto: number) => {
      tela.width = Math.round(largo * fitto)
      tela.height = Math.round(alto * fitto)
      gl.viewport(0, 0, tela.width, tela.height)
      const rad = (g: number) => (g * Math.PI) / 180
      gl.uniform2f(u("centro"), v.cx * fitto, v.cy * fitto)
      gl.uniform1f(u("r"), v.r * fitto)
      gl.uniform1f(u("alto"), tela.height)
      gl.uniform1f(u("asse"), rad(v.asse))
      gl.uniform1f(u("lat"), rad(v.latitudine))
      gl.uniform1f(u("lon"), rad(v.longitudine))
      gl.uniform1f(u("q"), 1 - v.schiacciamento)
      gl.uniform3f(u("sole"), ...versoIlSole(v))
      gl.uniform3f(u("colore"), ...v.colore)
      gl.uniform1i(u("mappata"), dentro[MAPPA] ? 1 : 0)
      gl.uniform1i(u("nubi"), v.nubi ? 1 : 0)
      gl.uniform1i(u("anellato"), v.anelli && dentro[STRISCIA] ? 1 : 0)
      gl.uniform2f(u("anelli"), ...(v.anelli ?? [1, 2]))
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    },
    libera: () => gl.getExtension("WEBGL_lose_context")?.loseContext(),
  }
}

/** The Sun's direction in the disc's frame, the body's north up: right, up, toward us. */
function versoIlSole(v: Pick<VistaDelGlobo, "luce" | "lembo" | "asse">): [number, number, number] {
  const verso = 2 * v.luce - 1
  const fianco = Math.sqrt(Math.max(0, 1 - verso * verso))
  // from the pole through East, that is on the left
  const giro = ((v.lembo - v.asse) * Math.PI) / 180
  return [-fianco * Math.sin(giro), fianco * Math.cos(giro), verso]
}
