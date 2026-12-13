import { ending } from '../game/content.ts'
import { useGame } from '../game/store.ts'

export function EndingLetter() {
  const open = useGame((s) => s.endingOpen)
  const closeEnding = useGame((s) => s.closeEnding)
  if (!open) return null

  return (
    <div className="modal-backdrop modal-backdrop-soft">
      <div className="card letter">
        <h2>{ending.title}</h2>
        {ending.letter.map((line) => (
          <p key={line}>{line}</p>
        ))}
        <p className="letter-signature">{ending.signature}</p>
        <button className="btn btn-primary" onClick={closeEnding}>
          收下啦
        </button>
      </div>
    </div>
  )
}
