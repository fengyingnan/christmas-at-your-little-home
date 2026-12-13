import { useEffect, useState } from 'react'

let exploreIn = false

export function cueExplore() {
  if (exploreIn) return
  exploreIn = true
  window.dispatchEvent(new Event('explore-in'))
}

export function useExploreIn() {
  const [on, setOn] = useState(exploreIn)
  useEffect(() => {
    const sync = () => setOn(true)
    window.addEventListener('explore-in', sync)
    return () => window.removeEventListener('explore-in', sync)
  }, [])
  return on
}
