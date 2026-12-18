type Lang = 'en' | 'hi'
type Pt = [number, number]

function seeded(seed: number) {
  let s = seed
  return () => (s = (s * 16807) % 2147483647) / 2147483647
}
const f = (n: number) => n.toFixed(1)

/** Ridge outline with lit and shaded snow faces under each peak. */
function range(pts: Pt[], snowDepth: number, jag: () => number) {
  const outline = `M0 720 L${pts.map(([x, y]) => `${f(x)} ${f(y)}`).join(' L')} L1600 720 Z`
  const lit: string[] = []
  const shade: string[] = []
  for (let i = 1; i < pts.length - 1; i++) {
    const [px, py] = pts[i]
    const [lx, ly] = pts[i - 1]
    const [rx, ry] = pts[i + 1]
    if (py >= ly || py >= ry) continue // only true summits hold snow
    const tL = Math.min(0.9, (snowDepth / (ly - py)))
    const tR = Math.min(0.9, (snowDepth / (ry - py)))
    const a: Pt = [px + (lx - px) * tL, py + (ly - py) * tL]
    const b: Pt = [px + (rx - px) * tR, py + (ry - py) * tR]
    const mid: Pt = [px + (b[0] - a[0]) * 0.08, Math.max(a[1], b[1]) + snowDepth * 0.15]
    const steps = 4
    const jagL: string[] = []
    for (let k = 1; k < steps; k++) {
      const t = k / steps
      jagL.push(`${f(a[0] + (mid[0] - a[0]) * t)} ${f(a[1] + (mid[1] - a[1]) * t + (jag() - 0.5) * snowDepth * 0.5)}`)
    }
    const jagR: string[] = []
    for (let k = 1; k < steps; k++) {
      const t = k / steps
      jagR.push(`${f(mid[0] + (b[0] - mid[0]) * t)} ${f(mid[1] + (b[1] - mid[1]) * t + (jag() - 0.5) * snowDepth * 0.5)}`)
    }
    lit.push(`M${f(px)} ${f(py)} L${f(a[0])} ${f(a[1])} L${jagL.join(' L')} L${f(mid[0])} ${f(mid[1])} Z`)
    shade.push(`M${f(px)} ${f(py)} L${f(mid[0])} ${f(mid[1])} L${jagR.join(' L')} L${f(b[0])} ${f(b[1])} Z`)
  }
  return { outline, lit: lit.join(' '), shade: shade.join(' ') }
}

const rand = seeded(91)

const far = range(
  [[0, 470], [80, 400], [150, 425], [240, 330], [300, 365], [380, 268], [435, 305], [520, 212], [592, 284], [662, 236], [736, 158], [812, 252], [866, 222], [944, 300], [1012, 236], [1096, 176], [1170, 258], [1236, 214], [1318, 300], [1388, 256], [1466, 336], [1540, 296], [1600, 344]],
  62, rand,
)
const mid = range(
  [[0, 520], [110, 452], [190, 486], [300, 418], [380, 470], [470, 400], [560, 462], [640, 420], [720, 488], [930, 482], [1010, 410], [1090, 456], [1180, 398], [1280, 470], [1370, 430], [1480, 492], [1600, 450]],
  26, rand,
)

function ridgeY(x: number, base: number, amp: number, phase: number) {
  return base + Math.sin(x / 210 + phase) * amp + Math.sin(x / 77 + phase * 2) * amp * 0.35
}
function ridge(base: number, amp: number, phase: number) {
  let d = `M0 720 L0 ${f(ridgeY(0, base, amp, phase))}`
  for (let x = 20; x <= 1600; x += 20) d += ` L${x} ${f(ridgeY(x, base, amp, phase))}`
  return d + ' L1600 720 Z'
}
function pines(base: number, amp: number, phase: number, hMin: number, hMax: number, step: number, skip?: [number, number]) {
  const bodies: string[] = []
  const snow: string[] = []
  for (let x = -10; x < 1620; x += step * (0.55 + rand() * 0.9)) {
    if (skip && x > skip[0] && x < skip[1]) continue
    const h = hMin + rand() * (hMax - hMin)
    const w = h * 0.44
    const b = ridgeY(x, base, amp, phase) + 6 + rand() * 10
    bodies.push(
      `M${f(x)} ${f(b - h)} L${f(x + w * 0.3)} ${f(b - h * 0.62)} L${f(x + w * 0.15)} ${f(b - h * 0.62)} L${f(x + w * 0.42)} ${f(b - h * 0.3)} L${f(x + w * 0.24)} ${f(b - h * 0.3)} L${f(x + w * 0.5)} ${f(b)} L${f(x - w * 0.5)} ${f(b)} L${f(x - w * 0.24)} ${f(b - h * 0.3)} L${f(x - w * 0.42)} ${f(b - h * 0.3)} L${f(x - w * 0.15)} ${f(b - h * 0.62)} L${f(x - w * 0.3)} ${f(b - h * 0.62)} Z`,
    )
    snow.push(`M${f(x - w * 0.4)} ${f(b - h * 0.31)} L${f(x - w * 0.06)} ${f(b - h * 0.4)} M${f(x - w * 0.28)} ${f(b - h * 0.63)} L${f(x - w * 0.02)} ${f(b - h * 0.72)}`)
  }
  return { bodies: bodies.join(' '), snow: snow.join(' ') }
}

const ridgeA = { d: ridge(512, 22, 0.6), p: pines(512, 22, 0.6, 26, 44, 15) }
const ridgeB = { p: pines(566, 26, 2.1, 40, 70, 22, [690, 1010]) }

const flakes = Array.from({ length: 46 }, () => ({ x: rand() * 1600, y: rand() * 640, r: 1.2 + rand() * 2.6, d: 7 + rand() * 9, delay: -rand() * 12 }))

const text = {
  en: { hub: 'Relief hub', closed: 'Zojila road closed', risk: 'Avalanche risk', title: 'Illustration of Sonamarg valley in snow: mountains, pine forest, the river, the relief hub and the closed road to Zojila.' },
  hi: { hub: 'राहत केंद्र', closed: 'ज़ोजिला सड़क बंद', risk: 'हिमस्खलन का ख़तरा', title: 'बर्फ़ में सोनमर्ग घाटी का चित्र: पहाड़, देवदार के जंगल, नदी, राहत केंद्र और ज़ोजिला की बंद सड़क।' },
}

export default function Panorama({ lang }: { lang: Lang }) {
  const t = text[lang]
  return (
    <svg className="rh-pano" viewBox="0 0 1600 720" preserveAspectRatio="xMidYMax slice" role="img" aria-labelledby="rh-pano-title">
      <title id="rh-pano-title">{t.title}</title>
      <defs>
        <linearGradient id="rh-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F4F8F7" stopOpacity="0" />
          <stop offset="0.55" stopColor="#DCE8E6" />
          <stop offset="1" stopColor="#CFE0DD" />
        </linearGradient>
        <radialGradient id="rh-dawn" cx="0.69" cy="0.3" r="0.42">
          <stop offset="0" stopColor="#F2B84B" stopOpacity="0.38" />
          <stop offset="1" stopColor="#F2B84B" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="rh-haze" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F4F8F7" stopOpacity="0" />
          <stop offset="1" stopColor="#F4F8F7" stopOpacity="0.75" />
        </linearGradient>
        <linearGradient id="rh-field" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#E4EEEC" />
          <stop offset="1" stopColor="#F4F8F7" />
        </linearGradient>
      </defs>

      <rect width="1600" height="720" fill="url(#rh-sky)" />
      <rect width="1600" height="720" fill="url(#rh-dawn)" />

      {/* glacier range */}
      <path d={far.outline} fill="#B3C8C4" />
      <path d={far.shade} fill="#CADBD8" />
      <path d={far.lit} fill="#FFFFFF" />
      <path d="M736 158 L760 230 M1096 176 L1080 246 M520 212 L540 268" stroke="#9DB5B0" strokeWidth="2" fill="none" opacity="0.6" />
      <rect y="300" width="1600" height="220" fill="url(#rh-haze)" />

      {/* middle range */}
      <path d={mid.outline} fill="#7D9A94" />
      <path d={mid.shade} fill="#C4D6D2" />
      <path d={mid.lit} fill="#EEF4F3" />

      {/* avalanche slope marker */}
      <g transform="translate(640 432)">
        <path d="M-60 -6 L40 40" stroke="#9F3026" strokeWidth="2.5" strokeDasharray="6 7" fill="none" />
        <circle r="11" fill="#9F3026" />
        <path d="M0 -6 V2 M0 5.5 V6" stroke="#F4F8F7" strokeWidth="3" strokeLinecap="round" />
        <text className="rh-pano-label" x="-18" y="-20" textAnchor="end">{t.risk}</text>
      </g>

      {/* far forest */}
      <path d={ridgeA.d} fill="#3A5A54" />
      <path d={ridgeA.p.bodies} fill="#3A5A54" />
      <path d={ridgeA.p.snow} stroke="#E8F0EE" strokeWidth="2" strokeLinecap="round" opacity="0.8" />

      {/* valley floor, river and road */}
      <path d="M0 720 L0 600 C220 572 420 590 620 584 C820 578 1020 560 1240 574 C1400 584 1520 578 1600 570 L1600 720 Z" fill="url(#rh-field)" />
      <path d="M-20 700 C200 664 380 690 560 660 C720 634 860 652 1000 628 C1140 604 1300 618 1620 596" stroke="#8DB0AF" strokeWidth="9" fill="none" strokeLinecap="round" />
      <path d="M-20 700 C200 664 380 690 560 660 C720 634 860 652 1000 628 C1140 604 1300 618 1620 596" stroke="#C9DEDD" strokeWidth="2" fill="none" strokeDasharray="22 30" />
      <path d="M560 720 C620 676 700 640 800 622 C900 604 980 600 1060 588 C1140 576 1240 566 1400 560" stroke="#47635E" strokeWidth="7" fill="none" strokeLinecap="round" />
      <path d="M560 720 C620 676 700 640 800 622 C900 604 980 600 1060 588 C1140 576 1240 566 1400 560" stroke="#F4F8F7" strokeWidth="1.5" fill="none" strokeDasharray="10 12" />

      {/* road closure barrier toward Zojila */}
      <g transform="translate(1000 596)">
        <rect x="-26" y="-18" width="52" height="10" fill="#F4F8F7" stroke="#9F3026" strokeWidth="2" />
        <path d="M-20 -18 L-14 -8 M-6 -18 L0 -8 M8 -18 L14 -8" stroke="#9F3026" strokeWidth="4" />
        <path d="M-22 -8 V4 M22 -8 V4" stroke="#122E2B" strokeWidth="3" />
        <path d="M0 -24 V-60" stroke="#122E2B" strokeWidth="1.5" />
        <text className="rh-pano-label" x="0" y="-68" textAnchor="middle">{t.closed}</text>
      </g>

      {/* relief hub */}
      <g transform="translate(808 616)">
        <path d="M-78 0 V-30 L-56 -48 L-34 -30 V0 Z" fill="#47635E" />
        <path d="M-82 -28 L-56 -52 L-30 -28" stroke="#FFFFFF" strokeWidth="5" fill="none" strokeLinejoin="round" />
        <rect x="-62" y="-22" width="10" height="10" fill="#F2B84B" />
        <path d="M-30 2 V-38 L4 -66 L38 -38 V2 Z" fill="#122E2B" />
        <path d="M-36 -36 L4 -72 L44 -36" stroke="#FFFFFF" strokeWidth="6" fill="none" strokeLinejoin="round" />
        <rect x="-18" y="-28" width="12" height="13" fill="#F2B84B" />
        <rect x="14" y="-28" width="12" height="13" fill="#F2B84B" />
        <rect x="-3" y="-12" width="14" height="14" fill="#2F4F4A" />
        <path d="M40 0 V-24 L58 -38 L76 -24 V0 Z" fill="#47635E" />
        <path d="M36 -22 L58 -42 L80 -22" stroke="#FFFFFF" strokeWidth="5" fill="none" strokeLinejoin="round" />
        <path d="M22 -58 V-96" stroke="#122E2B" strokeWidth="1.5" />
        <path d="M22 -96 L46 -90 L22 -84 Z" fill="#F2B84B" />
        <ellipse cx="0" cy="6" rx="110" ry="8" fill="#DCE8E6" />
        <text className="rh-pano-label" x="22" y="-106" textAnchor="middle">{t.hub}</text>
      </g>

      {/* near forest, left and right of the valley */}
      <path d={ridgeB.p.bodies} fill="#1B3A36" />
      <path d={ridgeB.p.snow} stroke="#F4F8F7" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M0 720 L0 640 C60 628 140 650 220 662 C300 676 360 700 420 720 Z M1600 720 L1600 630 C1520 626 1440 646 1360 664 C1290 680 1240 700 1200 720 Z" fill="#F4F8F7" />

      <g className="rh-snow" fill="#FFFFFF">
        {flakes.map((s, i) => (
          <circle key={i} cx={f(s.x)} cy={f(s.y)} r={f(s.r)} style={{ animationDuration: `${f(s.d)}s`, animationDelay: `${f(s.delay)}s` }} />
        ))}
      </g>
    </svg>
  )
}
