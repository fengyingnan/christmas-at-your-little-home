import { useCallback, useEffect, useState } from 'react'
import { bootAudio } from './game/audio.ts'
import { useGame } from './game/store.ts'
import { EndingLetter } from './ui/EndingLetter.tsx'
import { MailboxLetter } from './ui/MailboxLetter.tsx'
import { GameCanvas } from './ui/GameCanvas.tsx'
import { QuestionCard } from './ui/QuestionCard.tsx'
import { RoomHud } from './ui/RoomHud.tsx'
import { TouchStick } from './ui/TouchStick.tsx'
import { TreeHud } from './ui/TreeHud.tsx'
import { ExploreMark } from './ui/ExploreMark.tsx'
import { IntroSequence } from './ui/IntroSequence.tsx'
import { LandscapeGate } from './ui/LandscapeGate.tsx'
import { SoundToggle } from './ui/SoundToggle.tsx'
import { disposeRoomScene } from './world/GameWorld.tsx'

export default function GameExperience({ onReady, onError, lowQuality }: { onReady: () => void; onError: (error: unknown) => void; lowQuality: boolean }) {
  const view = useGame((s) => s.view)
  const [ready, setReady] = useState(false)

  const sceneReady = useCallback(() => {
    setReady(true)
    onReady()
  }, [onReady])
  const sceneError = useCallback((error: unknown) => {
    disposeRoomScene()
    onError(error)
  }, [onError])

  useEffect(() => {
    if (ready) bootAudio()
  }, [ready])

  return (
    <div className="app">
      <GameCanvas onReady={sceneReady} onError={sceneError} lowQuality={lowQuality} />
      <div className="vignette" />
      {ready && <>
      {view === 'room' && <RoomHud />}
      {view === 'room' && <TouchStick />}
      {view === 'tree' && <TreeHud />}
      <QuestionCard />
      <EndingLetter />
      <MailboxLetter />
      <IntroSequence />
      <ExploreMark />
      <LandscapeGate />
      <SoundToggle />
      <GuestbookNotice />
      </>}
    </div>
  )
}

function GuestbookNotice() {
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    let timer = 0
    const show = () => {
      setVisible(true)
      window.clearTimeout(timer)
      timer = window.setTimeout(() => setVisible(false), 2600)
    }
    window.addEventListener('guestbook-failed', show)
    return () => {
      window.removeEventListener('guestbook-failed', show)
      window.clearTimeout(timer)
    }
  }, [])

  if (!visible) return null
  return <p className="guestbook-toast">这句话没送出去，信已经收好了。</p>
}
