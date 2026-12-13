import { useEffect, useRef, useState } from 'react'
import { usePlayGate } from '../game/gate.ts'
import { stickState } from '../game/worldBridge.ts'
import { useGame } from '../game/store.ts'

const DEAD = 0.18

function useCoarsePointer() {
  const [coarse, setCoarse] = useState(() => window.matchMedia('(pointer: coarse)').matches)

  useEffect(() => {
    const query = window.matchMedia('(pointer: coarse)')
    const update = () => setCoarse(query.matches)
    update()
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])

  return coarse
}

export function TouchStick() {
  const coarse = useCoarsePointer()
  const phase = usePlayGate()
  const blocked = useGame((s) => s.questionId != null || s.endingOpen || s.letterPhase === 'open')
  const base = useRef<HTMLDivElement>(null)
  const knob = useRef<HTMLDivElement>(null)
  const pointerId = useRef<number | null>(null)

  useEffect(() => {
    return () => {
      stickState.x = 0
      stickState.y = 0
    }
  }, [])

  if (phase !== 'play' || !coarse || blocked) return null

  const place = (clientX: number, clientY: number) => {
    const node = base.current
    const cap = knob.current
    if (!node || !cap) return
    const rect = node.getBoundingClientRect()
    const max = rect.width * 0.34
    let dx = clientX - (rect.left + rect.width / 2)
    let dy = clientY - (rect.top + rect.height / 2)
    const dist = Math.hypot(dx, dy)
    if (dist > max && dist > 0) {
      dx = (dx / dist) * max
      dy = (dy / dist) * max
    }
    cap.style.transform = `translate(${dx}px, ${dy}px)`
    const nx = max > 0 ? dx / max : 0
    const ny = max > 0 ? -dy / max : 0
    const mag = Math.hypot(nx, ny)
    if (mag < DEAD) {
      stickState.x = 0
      stickState.y = 0
      return
    }
    const scaled = (mag - DEAD) / (1 - DEAD)
    stickState.x = (nx / mag) * scaled
    stickState.y = (ny / mag) * scaled
  }

  const release = () => {
    stickState.x = 0
    stickState.y = 0
    if (knob.current) knob.current.style.transform = 'translate(0px, 0px)'
  }

  return (
    <div
      className="touch-stick"
      ref={base}
      onPointerDown={(event) => {
        if (event.button !== 0 || pointerId.current != null) return
        event.stopPropagation()
        pointerId.current = event.pointerId
        event.currentTarget.setPointerCapture(event.pointerId)
        place(event.clientX, event.clientY)
      }}
      onPointerMove={(event) => {
        if (event.pointerId !== pointerId.current) return
        event.stopPropagation()
        place(event.clientX, event.clientY)
      }}
      onPointerUp={(event) => {
        if (event.pointerId !== pointerId.current) return
        if (event.currentTarget.hasPointerCapture(event.pointerId)) {
          event.currentTarget.releasePointerCapture(event.pointerId)
        }
        pointerId.current = null
        event.stopPropagation()
        release()
      }}
      onPointerCancel={release}
    >
      <div className="touch-stick-knob" ref={knob} />
    </div>
  )
}
