/* The pixel robots and scenes from the project page (site/index.html), as React components. Every sprite is a static
   string of <rect>s built from the grids below, with no user data in it, so it is set as inner HTML. */

const C: Record<string, string> = {
  k: 'var(--k)', g: '#d3d6dc', G: '#9aa0ab', w: '#ffffff', e: '#38d0ff', a: '#ff4b2b', m: '#b9bfca', M: '#7d8592',
  r: '#e8402a', b: '#2f6bff', y: '#ffc21a', p: '#ff4fa0', t: '#16c6b2', v: '#7a4bd6', n: '#6b4a2b', h: '#2d3350',
}
const BOT = ['....a.......', '....k.......', '..kkkkkkk...', '..kwggggk...', '..kgggeek...', '..kggggGk...', '..kkkkkkk...', '...kkkkk....', '...kggGkkkkk', '...kgwgk....', '...kggGk....', '...kkkkk....']
const LA = ['....k.k.....', '....k.k.....', '...kk.kk....']
const LB = ['...k...k....', '...k...k....', '..kk...kk...']
const CART = ['....yy.......', '..bbyy.pp....', '..bbrr.pp....', 'kkkkkkkkkkkkk', '.kmmmmmmmmmk.', '.kmMmMmMmMmk.', '..kmmmmmmmk..', '...kkkkkkk...', '...k.....k...', '..kkk...kkk..']
type Rows = [number, number, string[]][]
const HATS: Record<string, Rows> = {
  shades: [[3, 4, ['kkkkkk']], [3, 5, ['kk.kk']], [4, 4, ['w']], [7, 4, ['w']]],
  eighties: [[3, 3, ['pppppp']], [1, 3, ['pp']], [1, 4, ['.p']], [2, 4, ['n']], [2, 5, ['n']], [4, 8, ['tp']], [4, 9, ['pv']], [4, 10, ['vt']]],
  party: [[4, -2, ['.y.']], [3, -1, ['.pyp.']], [2, 0, ['pypyp']], [2, 1, ['ypypy']]],
  tophat: [[3, -3, ['hhhhh']], [3, -2, ['hhhhh']], [3, -1, ['hhhhh']], [3, 0, ['rrrrr']], [1, 1, ['hhhhhhhhh']], [6, 3, ['yyy']], [6, 4, ['y.y']], [6, 5, ['yyy']], [7, 6, ['y']], [7, 7, ['y']]],
  plain: [],
  rider: [],
}

export type BotKind = 'shades' | 'eighties' | 'party' | 'tophat' | 'plain' | 'rider'

const g = (rows: string[], ox: number, oy: number) =>
  rows
    .map((r, y) =>
      [...r].map((c, x) => (c === '.' ? '' : `<rect x="${ox + x}" y="${oy + y}" width="1.02" height="1.02" fill="${C[c]}"/>`)).join(''),
    )
    .join('')
const RIDER = g(['..kkk..', '..kek..', '.kkkkk.'], 15, 3) + g(['a'], 17, 1) + g(['k'], 17, 2)

function bot(kind: BotKind, legs = true) {
  let s = `<g class="up">${g(BOT, 0, 0)}`
  for (const [x, y, rows] of HATS[kind]) s += g(rows, x, y)
  s += '</g>'
  s += legs ? `<g class="la">${g(LA, 0, 12)}</g><g class="lb">${g(LB, 0, 12)}</g>` : g(LA, 0, 12)
  return s + (kind === 'rider' ? RIDER : '') + g(CART, 11, 5)
}
const walker = (kind: BotKind, x: number, y: number, d: number, dl: number, W: number) =>
  `<g transform="translate(${x} ${y})"><g class="walker" style="--x:${x}px;--w:${W}px;--d:${d}s;--dl:${dl}s">${bot(kind)}</g></g>`
const svg = (w: number, h: number, body: string, label: string) =>
  `<svg viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMax slice" role="img" aria-label="${label}">${body}</svg>`

function sky(w: number, h: number, cell: number) {
  const cols = ['#ffd800', '#ffbf00', '#ffa200', '#ff8205', '#fa500f', '#e10500']
  let s = ''
  const nr = Math.ceil(h / cell)
  const nc = Math.ceil(w / cell)
  for (let r = 0; r < nr; r++)
    for (let c = 0; c < nc; c++) {
      if (c < Math.floor((nr - r) * 0.9) - 1) continue
      s += `<rect x="${c * cell}" y="${r * cell}" width="${cell + 0.05}" height="${cell + 0.05}" fill="${cols[Math.min(cols.length - 1, Math.floor((r * cols.length) / nr))]}"/>`
    }
  return s
}

const HERO = (() => {
  const W = 96
  let b = `<rect width="${W}" height="68" fill="#141210"/>` + sky(W, 58, 6)
  b += `<rect x="0" y="58" width="${W}" height="10" fill="#17130e"/>`
  for (let x = 0; x < W; x += 6) b += `<rect x="${x}" y="58" width="3" height="1" fill="#ffd800"/>`
  b += walker('shades', 4, 43, 12, -1, W) + walker('eighties', 36, 43, 12, -5, W) + walker('party', 68, 43, 12, -9, W)
  return svg(W, 68, b, 'Pixel robots in sunglasses, 80s neon and a party hat push shopping carts across an orange sunset.')
})()

const CITY = (() => {
  const W = 240
  const G = 44
  let seed = 11
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  let b = ''
  for (const [x, y, w] of [[196, 6, 6], [194, 8, 10], [193, 10, 12], [193, 12, 12], [194, 14, 10], [196, 16, 6]])
    b += `<rect x="${x}" y="${y}" width="${w}" height="2" fill="#ffd8a8"/>`
  const layer = (fill: string, minH: number, maxH: number, minW: number, maxW: number, win: boolean) => {
    for (let x = -4; x < W; ) {
      const w = minW + Math.floor(rnd() * (maxW - minW))
      const h = minH + Math.floor(rnd() * (maxH - minH))
      b += `<rect x="${x}" y="${G - h}" width="${w}" height="${h}" fill="${fill}"/>`
      if (h > maxH - 6) b += `<rect x="${x + Math.floor(w / 2)}" y="${G - h - 3}" width="1" height="3" fill="${fill}"/>`
      if (win)
        for (let wy = G - h + 2; wy < G - 3; wy += 3)
          for (let wx = x + 2; wx < x + w - 1; wx += 3) {
            const r = rnd()
            b += `<rect x="${wx}" y="${wy}" width="1" height="1" fill="${r < 0.1 ? '#ff7000' : r < 0.3 ? '#ffc21a' : '#f4f1ec'}"/>`
          }
      x += w + (rnd() < 0.3 ? 1 : 0)
    }
  }
  layer('#f1eee8', 18, 38, 8, 16, false)
  layer('#ddd7cc', 8, 26, 9, 18, true)
  b += `<rect x="0" y="${G}" width="${W}" height="2" fill="#141210"/>`
  for (let x = 0; x < W; x += 6) b += `<rect x="${x}" y="${G}" width="3" height="1" fill="#ffd800"/>`
  b += walker('rider', 20, G - 15, 22, -4, W) + walker('shades', 140, G - 15, 22, -15, W) + walker('eighties', 200, G - 15, 26, -9, W)
  return svg(W, 46, b, 'Pixel robots push shopping carts past a pixel city skyline.')
})()

const GATE = (() => {
  const W = 96
  let b = `<rect x="0" y="27" width="${W}" height="1" fill="#141210" opacity=".25"/>`
  b += `<g transform="translate(36 10)"><g class="stuck">${bot('tophat', false)}</g></g>`
  b += g(Array(17).fill('kk'), 62, 10)
  let bar = ''
  for (let i = 0; i < 24; i++) bar += Math.floor(i / 3) % 2 ? 'y' : 'r'
  b += g([bar, bar], 62, 14)
  b += `<rect x="64" y="2" width="30" height="9" fill="#e10500"/><text x="79" y="8.6" text-anchor="middle" font-family="Silkscreen,monospace" font-size="5.2" fill="#fff">BLOCKED</text>`
  return svg(W, 30, b, 'A pixel robot in a top hat is stopped with its cart at a barrier marked BLOCKED.')
})()

export function HeroScene({ className = '' }: { className?: string }) {
  return <div className={`pixel ${className}`} dangerouslySetInnerHTML={{ __html: HERO }} />
}

export function CityScene({ className = '' }: { className?: string }) {
  return <div className={`pixel ${className}`} dangerouslySetInnerHTML={{ __html: CITY }} />
}

export function GateScene({ className = '' }: { className?: string }) {
  return <div className={`pixel ${className}`} dangerouslySetInnerHTML={{ __html: GATE }} />
}

/** One robot with its cart. `walking` shuffles it on the spot (for "working on it" states). */
export function Bot({ kind = 'plain', walking = false, size = 40, label }: { kind?: BotKind; walking?: boolean; size?: number; label?: string }) {
  const body = `<svg viewBox="0 -3 24 18" width="${size}" height="${(size * 18) / 24}" xmlns="http://www.w3.org/2000/svg"${
    label ? ` role="img" aria-label="${label}"` : ' aria-hidden="true"'
  }><g class="${walking ? 'bot-walk' : 'bot-idle'}">${bot(kind)}</g></svg>`
  return <span className="pixel inline-block align-middle" dangerouslySetInnerHTML={{ __html: body }} />
}
