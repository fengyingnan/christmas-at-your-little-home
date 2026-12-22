import { useCallback, useEffect, useRef, useState, useSyncExternalStore, type ComponentType } from 'react'
import { loadRoomUrl, resetRoomLoad, roomProgress, subscribeRoomProgress } from './game/world.ts'

type ExperienceProps = { onReady: () => void; onError: (error: unknown) => void; lowQuality: boolean }
let experience: Promise<{ default: ComponentType<ExperienceProps> }> | null = null

function loadExperience() {
  if (!experience) {
    experience = import('./GameExperience.tsx').catch((error: unknown) => {
      experience = null
      throw error
    })
  }
  return experience
}

export default function App() {
  const [phase, setPhase] = useState<'welcome' | 'loading' | 'playing' | 'error'>('welcome')
  const [Experience, setExperience] = useState<ComponentType<ExperienceProps> | null>(null)
  const [slow, setSlow] = useState(false)
  const attempt = useRef(0)
  const [lowQuality, setLowQuality] = useState(() => window.matchMedia('(pointer: coarse)').matches && navigator.hardwareConcurrency <= 4)
  const progress = useSyncExternalStore(subscribeRoomProgress, roomProgress, roomProgress)

  useEffect(() => {
    // Let the welcome image and text paint before starting the optional background download.
    const connection = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection
    if (connection?.saveData || connection?.effectiveType === 'slow-2g' || connection?.effectiveType === '2g') return
    const prefetch = () => {
      void loadExperience().catch(() => {})
      void loadRoomUrl().catch(() => {})
    }
    const timer = window.setTimeout(prefetch, 1800)
    return () => window.clearTimeout(timer)
  }, [])

  useEffect(() => {
    if (phase !== 'loading') return
    const timer = window.setTimeout(() => setSlow(true), 15000)
    return () => window.clearTimeout(timer)
  }, [phase])

  const onError = useCallback(() => {
    setExperience(null)
    setPhase('error')
  }, [])
  const onReady = useCallback(() => setPhase('playing'), [])

  const start = async () => {
    const current = ++attempt.current
    setSlow(false)
    if (phase === 'error') resetRoomLoad()
    setPhase('loading')
    // The scene consumes the same promise, so the background download is reused.
    void loadRoomUrl().catch(() => { if (current === attempt.current) onError() })
    try {
      const module = await loadExperience()
      if (current === attempt.current) setExperience(() => module.default)
    } catch {
      if (current === attempt.current) onError()
    }
  }

  return (
    <div className="app">
      {Experience && <Experience onReady={onReady} onError={onError} lowQuality={lowQuality} />}
      {phase !== 'playing' && (
        <main className="welcome-screen" aria-label="圣诞小屋欢迎页面">
          <div className="welcome-art" />
          <div className="welcome-shade" />
          <section className="welcome-content">
            <p className="welcome-eyebrow">CHRISTMAS AT YOUR LITTLE HOME</p>
            <h1>欢迎回到圣诞小屋</h1>
            <p className="welcome-copy">壁炉已经点亮。来寻找藏在小屋里的回忆，亲手装点圣诞树。</p>
            {phase === 'loading' ? (
              <div className="welcome-status" role="status" aria-live="polite">
                <p>{progress.percent !== null ? `正在搬来圣诞小屋 · ${progress.percent}%` : '正在点亮小屋里的灯…'}</p>
                <div className="welcome-progress" aria-hidden="true"><span style={{ width: `${progress.percent ?? 0}%` }} /></div>
                {slow && <p className="welcome-note">网络有些慢，加载仍在继续。你也可以重试。</p>}
                {slow && <button className="welcome-link" onClick={() => { resetRoomLoad(); setExperience(null); void start() }}>重新加载</button>}
              </div>
            ) : (
              <>
                {phase === 'error' && <p className="welcome-note" role="alert">小屋暂时没能打开。请检查网络，或尝试使用支持 WebGL 的浏览器。</p>}
                <button className="welcome-button" onClick={() => void start()}>{phase === 'error' ? '重试进入' : '进入小屋'}</button>
                <label className="welcome-quality"><input type="checkbox" checked={lowQuality} onChange={(event) => setLowQuality(event.target.checked)} /> 流畅模式（低画质，建议多次加载出现问题再选择）</label>
              </>
            )}
          </section>
        </main>
      )}
    </div>
  )
}
