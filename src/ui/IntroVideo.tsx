import { useEffect, useRef, useState } from 'react'
import { beginBrush, endBrush } from '../game/audio.ts'
import { publicAsset } from '../game/world.ts'

/** Crossfade longer than 500ms so the last frames overlap the scene. */
const CROSSFADE_MS = 800

type IntroVideoProps = {
  onRevealed: () => void
}

/** Plays the intro. Near the end it dims and crossfades into the scene underneath. */
export function IntroVideo({ onRevealed }: IntroVideoProps) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const started = useRef(false)
  const [fading, setFading] = useState(false)
  const [gone, setGone] = useState(false)

  useEffect(() => {
    const video = videoRef.current
    if (!video) return
    beginBrush(video)
    const play = video.play()
    if (play) play.catch(() => beginFade())
    const timeout = window.setTimeout(() => {
      if (video.readyState < 2) beginFade()
    }, 12000)
    return () => window.clearTimeout(timeout)
    // The reveal is only scheduled once for this video instance.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const beginFade = () => {
    if (started.current) return
    started.current = true
    endBrush(CROSSFADE_MS)
    setFading(true)
    window.setTimeout(() => {
      setGone(true)
      onRevealed()
    }, CROSSFADE_MS)
  }

  if (gone) return null

  return (
    <div className={fading ? 'intro-stack is-fading' : 'intro-stack'}>
      <video
        ref={videoRef}
        className="intro-video"
        src={publicAsset('intro.mp4')}
        autoPlay
        muted
        playsInline
        preload="auto"
        onTimeUpdate={(event) => {
          const video = event.currentTarget
          if (!Number.isFinite(video.duration) || video.duration <= 0) return
          if (video.duration - video.currentTime <= CROSSFADE_MS / 1000) beginFade()
        }}
        onEnded={beginFade}
        onError={beginFade}
      />
      <div className="intro-dim" />
    </div>
  )
}
