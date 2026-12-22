import { Component, Suspense, type ReactNode, type ErrorInfo } from 'react'
import { GameWorld } from '../world/GameWorld.tsx'

export function GameCanvas({ onReady, onError, lowQuality }: { onReady: () => void; onError: (error: unknown) => void; lowQuality: boolean }) {
  return (
    <div className="game-canvas">
      <ModelBoundary onError={onError}>
        <Suspense fallback={null}>
          <GameWorld onReady={onReady} onError={onError} lowQuality={lowQuality} />
        </Suspense>
      </ModelBoundary>
    </div>
  )
}

class ModelBoundary extends Component<{ children: ReactNode; onError: (error: unknown) => void }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error: Error, _info: ErrorInfo) {
    this.props.onError(error)
  }

  render() {
    return this.state.failed ? null : this.props.children
  }
}
