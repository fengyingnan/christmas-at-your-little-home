import { useEffect, useState } from 'react'

export function LandscapeGate() {
  const [portrait, setPortrait] = useState(false)

  useEffect(() => {
    const coarse = window.matchMedia('(pointer: coarse)')
    const portraitQuery = window.matchMedia('(orientation: portrait)')
    const update = () => {
      const coarseNow = window.matchMedia('(pointer: coarse)').matches
      const portraitNow = window.matchMedia('(orientation: portrait)').matches
      setPortrait(coarseNow && portraitNow)
    }
    update()
    coarse.addEventListener('change', update)
    portraitQuery.addEventListener('change', update)
    window.addEventListener('resize', update)
    window.addEventListener('orientationchange', update)
    const lock = () => {
      if (!coarse.matches || !screen.orientation?.lock) return
      void screen.orientation.lock('landscape').catch(() => {})
    }
    lock()
    window.addEventListener('pointerdown', lock)
    return () => {
      coarse.removeEventListener('change', update)
      portraitQuery.removeEventListener('change', update)
      window.removeEventListener('resize', update)
      window.removeEventListener('orientationchange', update)
      window.removeEventListener('pointerdown', lock)
    }
  }, [])

  if (!portrait) return null
  return (
    <div className="landscape-gate">
      <p>请把手机横过来</p>
    </div>
  )
}
