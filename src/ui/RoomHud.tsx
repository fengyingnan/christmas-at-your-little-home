import { useEffect, useState } from 'react'
import { items, mailboxLetter } from '../game/content.ts'
import { usePlayGate } from '../game/gate.ts'
import { allQuestionsAnswered, unhungRewards, useGame } from '../game/store.ts'

function useCoarsePointer() {
  const [coarse, setCoarse] = useState(() => window.matchMedia('(pointer: coarse)').matches)

  useEffect(() => {
    const query = window.matchMedia('(pointer: coarse)')
    const update = () => setCoarse(query.matches)
    update()
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])

  return coarse
}

export function ReplayButton() {
  const reset = useGame((s) => s.reset)
  const [open, setOpen] = useState(false)

  return (
    <div className="replay">
      <button type="button" className="pill pill-icon" aria-label="重新开始" onClick={() => setOpen((value) => !value)}>
        ↺
      </button>
      {open && (
        <div className="replay-confirm" role="dialog" aria-label="确认重新开始">
          <p>清空这一局？已答的题、手上的铃铛和树上的铃铛都会去掉。</p>
          <div className="replay-actions">
            <button
              type="button"
              className="is-danger"
              onClick={() => {
                reset()
                setOpen(false)
              }}
            >
              确定
            </button>
            <button type="button" onClick={() => setOpen(false)}>
              取消
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export function RoomHud() {
  const collected = useGame((s) => s.collected)
  const answered = useGame((s) => s.answered)
  const waiting = useGame((s) => unhungRewards(s).length)
  const nearbyId = useGame((s) => s.nearbyId)
  const setView = useGame((s) => s.setView)
  const nearby = items.find((item) => item.id === nearbyId)
  const quizDone = useGame((s) => allQuestionsAnswered(s))
  const letterPhase = useGame((s) => s.letterPhase)
  const letterKept = useGame((s) => s.letterKept)
  const letterReady = quizDone && waiting === 0 && !letterKept && letterPhase !== 'open'
  const touchMove = useCoarsePointer()
  const phase = usePlayGate()

  if (phase !== 'play') return null

  return (
    <div className="hud">
      <div className="hud-top">
        <div className="hud-progress">
          <div className="pill">
            已答 {answered.length} / {items.length} 题
          </div>
          <ReplayButton />
        </div>
        {collected.length > 0 && (
          <button className="pill pill-button" onClick={() => setView('tree')}>
            {waiting > 0 ? `还有 ${waiting} 个铃铛没挂` : '看看圣诞树'}
          </button>
        )}
      </div>
      {letterReady ? (
        <p className="hud-hint">
          {letterPhase === 'float' ? '点一下画面，把信打开' : mailboxLetter.hint}
        </p>
      ) : (
        <>
          {nearbyId === 'tree' && waiting > 0 && (
            <p className="hud-hint">点一下树枝，铃铛会挂在你点的地方</p>
          )}
          {nearbyId === 'tree' && waiting === 0 && (
            <p className="hud-hint">答对题目才会得到金铃铛或红铃铛</p>
          )}
          {nearby && !answered.includes(nearby.id) && <p className="hud-hint">{nearby.name} · 点击或按 E 提问</p>}
          {nearby && answered.includes(nearby.id) && collected.includes(nearby.id) && (
            <p className="hud-hint">已经拿到「{nearby.name}」的铃铛了</p>
          )}
          {nearby && answered.includes(nearby.id) && !collected.includes(nearby.id) && (
            <p className="hud-hint">这道题已经答过了</p>
          )}
          {quizDone && waiting > 0 && !nearby && nearbyId !== 'tree' && (
            <p className="hud-hint">九道题都答完了。走到圣诞树前，点你想挂铃铛的位置</p>
          )}
          {answered.length === 0 && !nearbyId && (
            <p className="hud-hint">
              {touchMove
                ? '拖动画面转头，左下角摇杆走动。点一下物件即可提问'
                : 'WASD 走动，拖动鼠标环顾。对准发光物件点一下即可互动'}
            </p>
          )}
        </>
      )}
    </div>
  )
}
