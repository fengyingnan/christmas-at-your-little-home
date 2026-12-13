import { useEffect, useState } from 'react'
import { usePlayGate } from '../game/gate.ts'

const CLEAR_MS = 5500

export function OpeningFog() {
  const phase = usePlayGate()
  const [settled, setSettled] = useState(false)

  useEffect(() => {
    const hide = window.setTimeout(() => setSettled(true), CLEAR_MS)
    return () => window.clearTimeout(hide)
  }, [])

  if (phase === 'play' || settled) return null
  return <div className="opening-fog" />
}
