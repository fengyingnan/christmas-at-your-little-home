import { useEffect, useState } from 'react'

export type GatePhase = 'opening' | 'play'

/** Wide shot with the clearing fog, until EXPLORE is clicked. */
export const playGate: { phase: GatePhase } = { phase: 'opening' }

function publish(phase: GatePhase) {
  playGate.phase = phase
  window.dispatchEvent(new Event('play-gate'))
}

export function startPlaying() {
  if (playGate.phase === 'play') return
  publish('play')
}

export function usePlayGate() {
  const [phase, setPhase] = useState(playGate.phase)
  useEffect(() => {
    const sync = () => setPhase(playGate.phase)
    window.addEventListener('play-gate', sync)
    return () => window.removeEventListener('play-gate', sync)
  }, [])
  return phase
}
