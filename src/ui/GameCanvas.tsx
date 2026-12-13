import { Component, type ReactNode } from 'react'
import { GameWorld } from '../world/GameWorld.tsx'

export function GameCanvas() {
  return (
    <div className="game-canvas">
      <ModelBoundary>
        <GameWorld />
      </ModelBoundary>
    </div>
  )
}

class ModelBoundary extends Component<{ children: ReactNode }, { message: string | null }> {
  state = { message: null as string | null }

  static getDerivedStateFromError(error: unknown) {
    return { message: error instanceof Error ? error.message : '小屋模型没有加载出来' }
  }

  render() {
    if (this.state.message) {
      return <p className="load-error">小屋模型没有加载出来。{this.state.message}</p>
    }
    return this.props.children
  }
}
