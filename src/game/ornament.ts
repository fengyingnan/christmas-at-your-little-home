import type { Item } from './content.ts'

/**
 * 界面上的挂饰小图（问题卡、托盘）。
 * 树上的实体以后用 Blender 里的挂饰网格，按挂钩摆放。
 */

function canvas(width: number, height: number) {
  const c = document.createElement('canvas')
  c.width = width
  c.height = height
  return { c, ctx: c.getContext('2d')! }
}

function shade(hex: string, amount: number): string {
  const n = parseInt(hex.slice(1), 16)
  const mix = (v: number) => Math.round(amount >= 0 ? v + (255 - v) * amount : v * (1 + amount))
  const r = mix((n >> 16) & 255)
  const g = mix((n >> 8) & 255)
  const b = mix(n & 255)
  return `rgb(${r},${g},${b})`
}

function drawOrnament(item: Pick<Item, 'emoji' | 'color'>): HTMLCanvasElement {
  const { c, ctx } = canvas(128, 168)
  const cx = 64
  const cy = 100
  const r = 54

  ctx.strokeStyle = '#d9b46a'
  ctx.lineWidth = 3
  ctx.beginPath()
  ctx.moveTo(cx, 2)
  ctx.lineTo(cx, 22)
  ctx.stroke()

  const ball = ctx.createRadialGradient(cx - 18, cy - 22, 4, cx, cy, r)
  ball.addColorStop(0, shade(item.color, 0.55))
  ball.addColorStop(0.55, item.color)
  ball.addColorStop(1, shade(item.color, -0.45))
  ctx.fillStyle = ball
  ctx.beginPath()
  ctx.arc(cx, cy, r, 0, Math.PI * 2)
  ctx.fill()

  ctx.strokeStyle = 'rgba(255,226,160,0.85)'
  ctx.lineWidth = 3
  ctx.stroke()

  ctx.font = '50px "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(item.emoji, cx, cy + 4)

  ctx.fillStyle = 'rgba(255,255,255,0.45)'
  ctx.beginPath()
  ctx.ellipse(cx - 22, cy - 26, 13, 7, -0.7, 0, Math.PI * 2)
  ctx.fill()

  const cap = ctx.createLinearGradient(cx - 13, 0, cx + 13, 0)
  cap.addColorStop(0, '#a37a33')
  cap.addColorStop(0.5, '#f3d58f')
  cap.addColorStop(1, '#a37a33')
  ctx.fillStyle = cap
  ctx.beginPath()
  ctx.roundRect(cx - 13, 20, 26, 18, 4)
  ctx.fill()

  return c
}

const ornamentUrls = new Map<string, string>()

export function ornamentUrl(item: Item): string {
  let url = ornamentUrls.get(item.id)
  if (!url) {
    url = drawOrnament(item).toDataURL()
    ornamentUrls.set(item.id, url)
  }
  return url
}
