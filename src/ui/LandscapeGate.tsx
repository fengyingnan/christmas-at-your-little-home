import { useEffect, useState } from 'react'

/**
 * iPhone Safari often keeps innerWidth in portrait and screen.orientation.angle at 0.
 * Any one live signal is enough. A stale portrait reading must not veto the others.
 */
function isLandscape() {
  if (window.innerWidth > window.innerHeight) return true
  const view = window.visualViewport
  if (view && view.width > view.height) return true
  const turned = Number(window.orientation)
  if (turned === 90 || turned === -90) return true
  const type = screen.orientation?.type ?? ''
  if (type.startsWith('landscape')) return true
  return window.matchMedia('(orientation: landscape)').matches
}

function showGate() {
  const coarse = window.matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window
  return coarse && !isLandscape()
}

export function LandscapeGate() {
  const [visible, setVisible] = useState(showGate)

  useEffect(() => {
    let frame = 0
    const apply = () => {
      const landscape = isLandscape()
      document.documentElement.classList.toggle('force-landscape', landscape)
      setVisible(showGate())
      if (!landscape) return
      document.querySelectorAll<HTMLElement>('.landscape-gate').forEach((node) => {
        node.style.setProperty('display', 'none', 'important')
        node.hidden = true
      })
    }
    const onChange = () => {
      apply()
      requestAnimationFrame(apply)
    }
    const loop = () => {
      apply()
      frame = requestAnimationFrame(loop)
    }
    const landscapeQuery = window.matchMedia('(orientation: landscape)')
    apply()
    window.addEventListener('resize', onChange)
    window.addEventListener('orientationchange', onChange)
    window.visualViewport?.addEventListener('resize', onChange)
    landscapeQuery.addEventListener('change', onChange)
    screen.orientation?.addEventListener('change', onChange)
    frame = requestAnimationFrame(loop)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('resize', onChange)
      window.removeEventListener('orientationchange', onChange)
      window.visualViewport?.removeEventListener('resize', onChange)
      landscapeQuery.removeEventListener('change', onChange)
      screen.orientation?.removeEventListener('change', onChange)
      document.documentElement.classList.remove('force-landscape')
    }
  }, [])

  if (!visible) return null
  return (
    <div className="landscape-gate">
      <p>请把手机横过来</p>
    </div>
  )
}
