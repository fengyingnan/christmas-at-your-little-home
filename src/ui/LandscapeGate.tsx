import { useEffect, useState } from 'react'

/** Phones often never update the orientation media query. The viewport size does. */
function portraitPhone() {
  if (!window.matchMedia('(pointer: coarse)').matches) return false
  const width = window.visualViewport?.width ?? window.innerWidth
  const height = window.visualViewport?.height ?? window.innerHeight
  return height > width + 40
}

export function LandscapeGate() {
  const [portrait, setPortrait] = useState(portraitPhone)

  useEffect(() => {
    const timers: number[] = []
    const update = () => setPortrait(portraitPhone())
    const later = () => {
      update()
      timers.splice(0).forEach((id) => window.clearTimeout(id))
      for (const ms of [60, 240, 600]) timers.push(window.setTimeout(update, ms))
    }
    update()
    window.addEventListener('resize', later)
    window.addEventListener('orientationchange', later)
    window.visualViewport?.addEventListener('resize', later)
    screen.orientation?.addEventListener('change', later)
    return () => {
      timers.forEach((id) => window.clearTimeout(id))
      window.removeEventListener('resize', later)
      window.removeEventListener('orientationchange', later)
      window.visualViewport?.removeEventListener('resize', later)
      screen.orientation?.removeEventListener('change', later)
    }
  }, [])

  if (!portrait) return null
  return (
    <div className="landscape-gate">
      <p>请把手机横过来</p>
    </div>
  )
}
