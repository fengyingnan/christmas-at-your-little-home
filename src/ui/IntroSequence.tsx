import { useState } from 'react'
import { playBell, startFireplace } from '../game/audio.ts'
import { cueExplore } from '../game/introCue.ts'
import { IntroVideo } from './IntroVideo.tsx'

/** Video crossfades into the scene, then EXPLORE is allowed to float in. */
export function IntroSequence() {
  const [revealed, setRevealed] = useState(false)

  if (revealed) return null

  return (
    <IntroVideo
      onRevealed={() => {
        setRevealed(true)
        cueExplore()
        startFireplace()
        playBell()
      }}
    />
  )
}
