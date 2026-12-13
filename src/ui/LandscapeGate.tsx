import { useEffect, useState } from 'react'

/** Layout viewport only. visualViewport and orientation.angle stay stale on iPhone. */
function isLandscape() {
  return window.innerWidth > window.innerHeight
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
    apply()
    window.addEventListener('resize', onChange)
    window.addEventListener('orientationchange', onChange)
    frame = requestAnimationFrame(loop)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('resize', onChange)
      window.removeEventListener('orientationchange', onChange)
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
