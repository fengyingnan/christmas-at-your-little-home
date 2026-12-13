/**
 * 场景天光跟电脑时钟走，时区固定为上海（Asia/Shanghai）。
 * 不读定位。壁炉和飘雪不在这里改。
 */

export type Daylight = {
  sky: string
  sun: string
  ground: string
  /** 方向光，和原来把太阳压到 1.6 是同一套强度 */
  sunIntensity: number
  ambient: number
  /** 0–24，上海当地时刻 */
  hour: number
}

type Stop = Daylight

const STOPS: Stop[] = [
  { hour: 0, sky: '#070b16', sun: '#8aa4c8', ground: '#1a120e', sunIntensity: 0.05, ambient: 0.08 },
  { hour: 5, sky: '#0c1224', sun: '#9eb6d6', ground: '#1a120e', sunIntensity: 0.08, ambient: 0.1 },
  { hour: 6.5, sky: '#e7a07a', sun: '#ffb07a', ground: '#3a2418', sunIntensity: 0.45, ambient: 0.22 },
  { hour: 8.5, sky: '#c9dff5', sun: '#fff2d8', ground: '#6a4a38', sunIntensity: 1.15, ambient: 0.38 },
  { hour: 12, sky: '#b7d4f2', sun: '#fff6e4', ground: '#6a4a38', sunIntensity: 1.55, ambient: 0.48 },
  { hour: 16, sky: '#f0c9a0', sun: '#ffd2a8', ground: '#5a3a28', sunIntensity: 1.15, ambient: 0.4 },
  { hour: 18.2, sky: '#e07a4a', sun: '#ff8a4a', ground: '#3a2218', sunIntensity: 0.55, ambient: 0.22 },
  { hour: 20, sky: '#12182c', sun: '#8aa4c8', ground: '#1a120e', sunIntensity: 0.08, ambient: 0.1 },
  { hour: 24, sky: '#070b16', sun: '#8aa4c8', ground: '#1a120e', sunIntensity: 0.05, ambient: 0.08 },
]

export function shanghaiHour(now = new Date()): number {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Shanghai',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(now)
  const hour = Number(parts.find((part) => part.type === 'hour')?.value ?? 0)
  const minute = Number(parts.find((part) => part.type === 'minute')?.value ?? 0)
  return hour + minute / 60
}

function mixHex(a: string, b: string, t: number): string {
  const parse = (hex: string) => {
    const n = parseInt(hex.slice(1), 16)
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
  }
  const from = parse(a)
  const to = parse(b)
  const channel = (i: number) => Math.round(from[i] + (to[i] - from[i]) * t)
  return `#${channel(0).toString(16).padStart(2, '0')}${channel(1).toString(16).padStart(2, '0')}${channel(2).toString(16).padStart(2, '0')}`
}

export function daylightAt(hour: number): Daylight {
  const t = ((hour % 24) + 24) % 24
  let next = STOPS[STOPS.length - 1]
  let prev = STOPS[0]
  for (let i = 0; i < STOPS.length - 1; i++) {
    if (t >= STOPS[i].hour && t <= STOPS[i + 1].hour) {
      prev = STOPS[i]
      next = STOPS[i + 1]
      break
    }
  }
  const span = next.hour - prev.hour || 1
  const u = Math.min(1, Math.max(0, (t - prev.hour) / span))
  return {
    hour: t,
    sky: mixHex(prev.sky, next.sky, u),
    sun: mixHex(prev.sun, next.sun, u),
    ground: mixHex(prev.ground, next.ground, u),
    sunIntensity: prev.sunIntensity + (next.sunIntensity - prev.sunIntensity) * u,
    ambient: prev.ambient + (next.ambient - prev.ambient) * u,
  }
}

export function daylightNow(now = new Date()): Daylight {
  return daylightAt(shanghaiHour(now))
}
