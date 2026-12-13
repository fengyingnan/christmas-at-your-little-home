import { publicAsset } from './world.ts'

const FILES = {
  music: publicAsset('audio/music.wav'),
  snow: publicAsset('audio/snow.wav'),
  fire: publicAsset('audio/fire.wav'),
  bell: publicAsset('audio/bell.wav'),
  brush: publicAsset('audio/brush.wav'),
  transition: publicAsset('audio/transition.wav'),
} as const

const MUTE_KEY = 'christmas-little-home-muted'

let ctx: AudioContext | null = null
let master: GainNode | null = null
let muted = localStorage.getItem(MUTE_KEY) === '1'
let loading: Promise<void> | null = null
let buffers: Partial<Record<keyof typeof FILES, AudioBuffer>> = {}
let musicOn = false
let fireOn = false
let fireWanted = false
let brushWanted = false
let brushVideo: HTMLVideoElement | null = null
let brushNode: { source: AudioBufferSourceNode; gain: GainNode } | null = null
let pendingBell = false
let armed = false

let audible = false

function context(): AudioContext {
  if (ctx && master) return ctx
  const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
  ctx = new AudioCtx()
  master = ctx.createGain()
  master.gain.value = muted ? 0 : 1
  master.connect(ctx.destination)
  return ctx
}

async function loadBuffers() {
  if (!loading) {
    loading = (async () => {
      const audio = context()
      const entries = await Promise.all(
        (Object.keys(FILES) as (keyof typeof FILES)[]).map(async (name) => {
          const response = await fetch(FILES[name])
          if (!response.ok) throw new Error(name)
          const data = await response.arrayBuffer()
          const buffer = await audio.decodeAudioData(data.slice(0))
          return [name, buffer] as const
        }),
      )
      buffers = Object.fromEntries(entries)
    })().catch((error) => {
      loading = null
      throw error
    })
  }
  await loading
}

/** Resume inside the gesture, then start the music as soon as the buffers exist. */
export function kickAudio(fromGesture: boolean) {
  let audio: AudioContext
  try {
    audio = context()
  } catch {
    return
  }
  if (audio.state === 'suspended') void audio.resume()
  void (async () => {
    try {
      await loadBuffers()
      if (audio.state === 'suspended') await audio.resume()
      if (audio.state !== 'running') return
      startMusicAndSnow()
      startFire()
      syncBrush()
      if (pendingBell) {
        pendingBell = false
        playBuffer('bell', 0.4)
      }
    } catch {
      if (fromGesture) loading = null
    }
  })()
}

export function isAudible() {
  return audible
}

function startLoop(name: 'music' | 'snow' | 'fire', level: number) {
  const audio = ctx
  const buffer = buffers[name]
  if (!audio || !master || !buffer) return null
  const gain = audio.createGain()
  gain.gain.value = level
  gain.connect(master)
  const source = audio.createBufferSource()
  source.buffer = buffer
  source.loop = true
  source.connect(gain)
  source.start()
  return source
}

function startMusicAndSnow() {
  if (musicOn) return
  if (!buffers.music || !buffers.snow) return
  musicOn = true
  audible = true
  startLoop('music', 0.22)
  startLoop('snow', 0.1)
}

function startFire() {
  if (!fireWanted || fireOn || !buffers.fire) return
  fireOn = true
  startLoop('fire', 0.08)
}

function playBuffer(name: keyof typeof FILES, level: number) {
  const audio = ctx
  const buffer = buffers[name]
  if (!audio || !master || !buffer || audio.state !== 'running') return
  const gain = audio.createGain()
  gain.gain.value = level
  gain.connect(master)
  const source = audio.createBufferSource()
  source.buffer = buffer
  source.connect(gain)
  source.start()
}

function syncBrush() {
  const audio = ctx
  const buffer = buffers.brush
  if (!brushWanted || brushNode || !audio || !master || !buffer || audio.state !== 'running') return
  const at = brushVideo?.currentTime ?? 0
  if (brushVideo?.ended || at >= buffer.duration - 0.08) return
  const gain = audio.createGain()
  gain.gain.value = 0.2
  gain.connect(master)
  const source = audio.createBufferSource()
  source.buffer = buffer
  source.connect(gain)
  source.start(0, Math.max(0, at))
  brushNode = { source, gain }
  source.onended = () => {
    brushNode = null
  }
}

export function isMuted() {
  return muted
}

export function bootAudio() {
  kickAudio(false)
  if (armed) return
  armed = true
  const unlock = () => kickAudio(true)
  window.addEventListener('pointerdown', unlock, true)
  window.addEventListener('touchstart', unlock, true)
  window.addEventListener('keydown', unlock, true)
  document.addEventListener('WeixinJSBridgeReady', unlock, false)
}

export function toggleMute() {
  // Nothing is playing yet. This tap should start the sound, not silence it.
  if (!audible) {
    muted = false
    localStorage.setItem(MUTE_KEY, '0')
    try {
      context()
    } catch {
      return false
    }
    if (master && ctx) master.gain.setTargetAtTime(1, ctx.currentTime, 0.03)
    kickAudio(true)
    return false
  }
  muted = !muted
  localStorage.setItem(MUTE_KEY, muted ? '1' : '0')
  context()
  if (master && ctx) master.gain.setTargetAtTime(muted ? 0 : 1, ctx.currentTime, 0.03)
  if (!muted) kickAudio(true)
  return muted
}

export function beginBrush(video: HTMLVideoElement) {
  brushVideo = video
  brushWanted = true
  kickAudio(false)
}

export function endBrush(fadeMs: number) {
  brushWanted = false
  playBuffer('transition', 0.2)
  const audio = ctx
  if (!brushNode || !audio) return
  const gain = brushNode.gain.gain
  const now = audio.currentTime
  gain.cancelScheduledValues(now)
  gain.setValueAtTime(gain.value, now)
  gain.linearRampToValueAtTime(0, now + fadeMs / 1000)
  brushNode.source.stop(now + fadeMs / 1000 + 0.05)
  brushNode = null
}

export function startFireplace() {
  fireWanted = true
  startFire()
  kickAudio(false)
}

export function playBell() {
  try {
    context()
  } catch {
    return
  }
  if (ctx) void ctx.resume()
  if (ctx?.state === 'running' && buffers.bell) {
    pendingBell = false
    playBuffer('bell', 0.4)
    return
  }
  pendingBell = true
  kickAudio(true)
}
