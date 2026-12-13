import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { items } from './content.ts'

export type View = 'room' | 'tree'

export type BellKind = 'gold' | 'red'

export type RewardBell = {
  /** 答对的那道题 */
  id: string
  kind: BellKind
}

export type HungBell = {
  id: string
  kind: BellKind
  position: [number, number, number]
}

type GameState = {
  view: View
  /** 已经答过的题目（对错都算，每题只能答一次） */
  answered: string[]
  /** 答对的题目。进度「已答」数的就是这个 */
  collected: string[]
  /** 答对后随机得到的金/红铃铛。黑板上的展示铃铛不在这里 */
  rewards: RewardBell[]
  /** 已经点在树上的奖励铃铛 */
  hungBells: HungBell[]
  /** 挂钩下标 → 挂在上面的物件 */
  hung: Record<number, string>
  /** 正在回答的问题 */
  questionId: string | null
  /** 正在从托盘里拖出来的挂饰 */
  draggingId: string | null
  endingOpen: boolean
  finished: boolean
  /** 信已经收好。之后不再提示、不再出现信封 */
  letterKept: boolean
  /** 信箱里的信：插在口上、拿起来悬空、打开。不写入存档 */
  letterPhase: 'slot' | 'float' | 'open'
  /** 玩家正站在哪个锚点旁边，不写入存档 */
  nearbyId: string | null

  setView: (view: View) => void
  setNearby: (id: string | null) => void
  openQuestion: (id: string) => void
  closeQuestion: () => void
  answerQuestion: (id: string, correct: boolean) => void
  hangReward: (id: string, position: [number, number, number]) => void
  setDragging: (id: string | null) => void
  hang: (slot: number, id: string) => void
  unhang: (slot: number) => void
  finish: () => void
  closeEnding: () => void
  liftLetter: () => void
  openLetter: () => void
  closeLetter: () => void
  reset: () => void
}

export const SAVE_KEY = 'christmas-little-home'

const initialProgress = {
  answered: [] as string[],
  collected: [] as string[],
  rewards: [] as RewardBell[],
  hungBells: [] as HungBell[],
  hung: {} as Record<number, string>,
  finished: false,
  letterKept: false,
}

function randomKind(): BellKind {
  return Math.random() < 0.5 ? 'gold' : 'red'
}

export const useGame = create<GameState>()(
  persist(
    (set) => ({
      view: 'room',
      ...initialProgress,
      questionId: null,
      draggingId: null,
      endingOpen: false,
      letterPhase: 'slot',
      nearbyId: null,

      setView: (view) => set({ view, questionId: null, draggingId: null, nearbyId: null }),
      setNearby: (nearbyId) => set({ nearbyId }),
      openQuestion: (id) => set({ questionId: id }),
      closeQuestion: () => set({ questionId: null }),
      answerQuestion: (id, correct) =>
        set((s) => {
          if (s.answered.includes(id)) return s
          const collected = correct && !s.collected.includes(id) ? [...s.collected, id] : s.collected
          const rewards =
            correct && !s.rewards.some((bell) => bell.id === id)
              ? [...s.rewards, { id, kind: randomKind() }]
              : s.rewards
          return { answered: [...s.answered, id], collected, rewards }
        }),
      hangReward: (id, position) =>
        set((s) => {
          const bell = s.rewards.find((entry) => entry.id === id)
          if (!bell || s.hungBells.some((entry) => entry.id === id)) return s
          return { hungBells: [...s.hungBells, { id, kind: bell.kind, position }] }
        }),
      setDragging: (id) => set({ draggingId: id }),
      hang: (slot, id) =>
        set((s) => {
          const hung = Object.fromEntries(Object.entries(s.hung).filter(([, itemId]) => itemId !== id))
          return { hung: { ...hung, [slot]: id } }
        }),
      unhang: (slot) =>
        set((s) => {
          const hung = { ...s.hung }
          delete hung[slot]
          return { hung }
        }),
      finish: () => set({ finished: true, endingOpen: true }),
      closeEnding: () => set({ endingOpen: false }),
      liftLetter: () => set({ letterPhase: 'float' }),
      openLetter: () => set({ letterPhase: 'open' }),
      closeLetter: () => set({ letterPhase: 'slot', letterKept: true }),
      reset: () => {
        set({
          ...initialProgress,
          view: 'room',
          questionId: null,
          draggingId: null,
          endingOpen: false,
          letterPhase: 'slot',
          nearbyId: null,
        })
        // Persist writes this empty snapshot synchronously. Remove the key
        // afterwards so a reload cannot rebuild bells from an older copy.
        queueMicrotask(() => {
          useGame.persist.clearStorage()
        })
      },
    }),
    {
      name: SAVE_KEY,
      partialize: (s) => ({
        answered: s.answered,
        collected: s.collected,
        rewards: s.rewards,
        hungBells: s.hungBells,
        hung: s.hung,
        finished: s.finished,
        letterKept: s.letterKept,
      }),
      merge: (persisted, current) => {
        if (persisted == null) return { ...current, view: 'room' }
        const saved = persisted as Partial<GameState>
        // Only old saves that never stored rewards should grow bells from
        // collected. An explicit empty list means the player restarted.
        const rewards =
          saved.rewards === undefined
            ? (saved.collected ?? []).map((id) => {
                let n = 0
                for (const ch of id) n += ch.charCodeAt(0)
                return { id, kind: (n % 2 === 0 ? 'gold' : 'red') as BellKind }
              })
            : saved.rewards
        return {
          ...current,
          ...saved,
          rewards,
          hungBells: saved.hungBells ?? [],
          letterKept: saved.letterKept === true,
          view: 'room',
        }
      },
    },
  ),
)

export const isTreeComplete = (s: Pick<GameState, 'hung'>) =>
  items.every((item) => Object.values(s.hung).includes(item.id))

export const unhungItems = (s: Pick<GameState, 'collected' | 'hung'>) =>
  s.collected.filter((id) => !Object.values(s.hung).includes(id))

export const unhungRewards = (s: Pick<GameState, 'rewards' | 'hungBells'>) =>
  s.rewards.filter((bell) => !s.hungBells.some((hung) => hung.id === bell.id))

export const allQuestionsAnswered = (s: Pick<GameState, 'answered'>) =>
  items.length > 0 && items.every((item) => s.answered.includes(item.id))
