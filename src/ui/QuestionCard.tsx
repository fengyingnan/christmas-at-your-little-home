import { useState } from 'react'
import { items } from '../game/content.ts'
import type { Item } from '../game/content.ts'
import { useGame } from '../game/store.ts'

export function QuestionCard() {
  const questionId = useGame((s) => s.questionId)
  const item = items.find((i) => i.id === questionId)
  if (!item) return null
  return <Card key={item.id} item={item} />
}

function Card({ item }: { item: Item }) {
  const answerQuestion = useGame((s) => s.answerQuestion)
  const closeQuestion = useGame((s) => s.closeQuestion)
  const reward = useGame((s) => s.rewards.find((bell) => bell.id === item.id))
  const [picked, setPicked] = useState<number | null>(null)

  const choose = (index: number) => {
    if (picked !== null) return
    setPicked(index)
    answerQuestion(item.id, index === item.answer)
  }

  const done = picked !== null
  const correct = done && picked === item.answer
  const line = done ? item.feedback[picked!] : ''

  return (
    <div className="modal-backdrop">
      <div className={`card ${done && !correct ? 'shake' : ''}`}>
        {correct ? (
          <div className="reward">
            <h2>得到了一枚{reward?.kind === 'gold' ? '金铃铛' : '红铃铛'}</h2>
            <p className="card-sub">{line}</p>
            <p className="card-sub">它飘在屋子里。走到圣诞树前，点一下想挂的位置。</p>
            <div className="card-actions">
              <button className="btn btn-primary" onClick={closeQuestion}>
                去挂到树上
              </button>
            </div>
          </div>
        ) : (
          <>
            {!done && (
              <button className="card-close" onClick={closeQuestion} aria-label="关闭">
                ×
              </button>
            )}
            <p className="card-eyebrow">
              {item.emoji} {item.name}
            </p>
            <h2>{item.question}</h2>
            <div className="options">
              {item.options.map((option, index) => {
                const selected = picked === index
                const wrongPick = done && selected && index !== item.answer
                return (
                  <button
                    key={option}
                    className={`option ${wrongPick ? 'option-wrong' : ''} ${selected && correct ? 'option-right' : ''}`}
                    disabled={done}
                    onClick={() => choose(index)}
                  >
                    {option}
                  </button>
                )
              })}
            </div>
            {done && (
              <>
                <p className="card-hint">{line}</p>
                <div className="card-actions">
                  <button className="btn btn-primary" onClick={closeQuestion}>
                    知道了
                  </button>
                </div>
              </>
            )}
          </>
        )}
      </div>
    </div>
  )
}
