import { useState } from 'react'
import { isAudible, isMuted, kickAudio, toggleMute } from '../game/audio.ts'

export function SoundToggle() {
  const [muted, setMuted] = useState(isMuted)

  return (
    <button
      type="button"
      className="sound-toggle"
      aria-label={muted ? '打开声音' : '静音'}
      onPointerDown={(event) => {
        event.stopPropagation()
        // A tap before anything is audible must start the music, not mute it.
        if (!isAudible()) {
          event.preventDefault()
          kickAudio(true)
          setMuted(false)
        }
      }}
      onClick={() => setMuted(toggleMute())}
    >
      {muted ? <SpeakerOff /> : <SpeakerOn />}
    </button>
  )
}

function SpeakerOn() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 9.5h3.2L11 6.2v11.6l-3.8-3.3H4z" />
      <path d="M15 9.2a3.6 3.6 0 0 1 0 5.6" />
      <path d="M17.2 7a6.2 6.2 0 0 1 0 10" />
    </svg>
  )
}

function SpeakerOff() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 9.5h3.2L11 6.2v11.6l-3.8-3.3H4z" />
      <path d="M16 9.5l5 5M21 9.5l-5 5" />
    </svg>
  )
}
