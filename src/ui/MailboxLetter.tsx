import { useEffect, useRef, useState } from 'react'
import { mailboxLetter } from '../game/content.ts'
import { sendGuestbook } from '../game/messages.ts'
import { useGame } from '../game/store.ts'

export function MailboxLetter() {
  const phase = useGame((s) => s.letterPhase)
  const closeLetter = useGame((s) => s.closeLetter)
  const text = mailboxLetter.text
  const [count, setCount] = useState(0)
  const [name, setName] = useState('')
  const [message, setMessage] = useState('')
  const screen = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (phase !== 'open') {
      setCount(0)
      setName('')
      setMessage('')
      return
    }
    if (count >= text.length) return
    const timer = window.setTimeout(() => setCount((value) => value + 1), 78)
    return () => window.clearTimeout(timer)
  }, [phase, count, text.length])

  useEffect(() => {
    const node = screen.current
    if (!node || phase !== 'open') return
    const unread = node.scrollHeight - node.scrollTop - node.clientHeight
    if (unread < 96) node.scrollTop = node.scrollHeight
  }, [count, phase])

  if (phase !== 'open') return null
  const done = count >= text.length

  return (
    <div className="letter-screen" role="dialog" aria-label="给你的信">
      <div className="letter-scroll" ref={screen}>
        <div className="letter-sheet">
          <p className="letter-hand">
            {text.slice(0, count)}
            {!done && <span className="letter-caret" />}
          </p>
        </div>
      </div>
      <div className="letter-footer">
        {done && (
          <div className="letter-note">
            <span>想留个名字，或写一句想说的话</span>
            <input
              className="letter-note-input"
              maxLength={40}
              value={name}
              placeholder="署名，可不写"
              onChange={(event) => setName(event.target.value)}
            />
            <textarea
              className="letter-note-input"
              rows={2}
              maxLength={80}
              value={message}
              placeholder="想说的话，可不写"
              onChange={(event) => setMessage(event.target.value)}
            />
          </div>
        )}
        <button
          type="button"
          className="btn letter-close"
          onClick={() => {
            const keptName = name
            const keptMessage = message
            closeLetter()
            sendGuestbook(keptName, keptMessage)
          }}
        >
          收好
        </button>
      </div>
    </div>
  )
}
