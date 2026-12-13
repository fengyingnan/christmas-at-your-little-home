import { useEffect, useState } from 'react'

function liveSize() {
  const view = window.visualViewport
  return {
    width: view?.width ?? window.innerWidth,
    height: view?.height ?? window.innerHeight,
  }
}

/** True once the phone is sideways. iPhone often skips the resize event, so size is read live. */
function isLandscape() {
  const { width, height } = liveSize()
  if (width > height) return true
  const angle = screen.orientation?.angle ?? Number(window.orientation ?? 0)
  return Math.abs(angle) === 90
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
    window.visualViewport?.addEventListener('resize', onChange)
    frame = requestAnimationFrame(loop)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('resize', onChange)
      window.removeEventListener('orientationchange', onChange)
      window.visualViewport?.removeEventListener('resize', onChange)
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
