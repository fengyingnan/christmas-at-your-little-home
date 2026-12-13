import { items } from '../game/content.ts'
import { unhungRewards, useGame } from '../game/store.ts'
import { ReplayButton } from './RoomHud.tsx'

export function TreeHud() {
  const setView = useGame((s) => s.setView)
  const answeredCount = useGame((s) => s.answered.length)
  const correct = useGame((s) => s.collected.length)
  const waiting = useGame((s) => unhungRewards(s).length)

  return (
    <div className="hud">
      <div className="hud-top">
        <button className="pill pill-button" onClick={() => setView('room')}>
          ← 回到小屋
        </button>
        <div className="hud-progress">
          <div className="pill">
            已答 {answeredCount} / {items.length} 题
          </div>
          <ReplayButton />
        </div>
      </div>
      <div className="tray">
        <p className="tray-hint">
          {waiting > 0
            ? '点圣诞树上你想挂的位置，铃铛会挂在那里'
            : correct < items.length
              ? '回小屋里找找闪光的东西，答对问题才能拿到铃铛'
              : '铃铛都挂上了'}
        </p>
      </div>
    </div>
  )
}
