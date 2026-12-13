/**
 * 挂饰托盘用屏幕坐标松手。树的视角在运行时填上 dropAt，离开装饰视角时清空。
 */
export const worldBridge: {
  hoverAt: ((clientX: number, clientY: number) => void) | null
  dropAt: ((clientX: number, clientY: number, itemId: string) => boolean) | null
} = {
  hoverAt: null,
  dropAt: null,
}

/** 环顾 / 悬停状态；hoverId 供松手时直接开题，避免再射线失败 */
export const pointerState = {
  dragged: false,
  x: -1,
  y: -1,
  hoverId: null as string | null,
}

/** 触屏摇杆。x 向右，y 向前，范围大约 -1 到 1。键盘走路时不用它。 */
export const stickState = { x: 0, y: 0 }
