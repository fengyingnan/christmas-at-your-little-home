import roomAssetUrl from '../assets/room-web.glb?url'
import { ROOM_BYTES } from '../assets/room-meta.ts'

/**
 * Blender 和游戏之间只认这些名字。
 * 场景是 public/models/room.glb，1 个单位 = 1 米，glTF 的 Y 轴朝上。
 *
 * SPAWN                         出生点，放在地板上
 * INT_<content.ts 的 id>        走近后可以互动。树的 id 是 tree
 * 室内摆件和圣诞树是 Tripo 的 glb：先导入 blender/room.blend，挂到对应的 INT_ 空物体上，再随房间一起导出
 * INT_tree 和可提问摆件（SM_Interact_*）一直显示。答对后随机得到金铃铛或红铃铛，点在树表面上挂上
 * 沙发、茶几这类家具一直显示，并另加 COL_ 碰撞
 * HOOK_Tree_01 起               树上的挂钩，01 是第 0 个槽
 * 名字以 COL_ 开头的网格          碰撞，不显示
 *
 * 整间房导出后控制在 8 万三角面以内，贴图边长不超过 1024。
 * 点光可以导出。窗上的面光导不出来，游戏会在窗户内侧补一盏暖光。
 */

export function publicAsset(path: string) {
  const clean = path.replace(/^\//, '')
  return `${import.meta.env.BASE_URL}${__PUBLIC_ASSET_PATHS__[clean] ?? clean}`
}

export const ROOM_URL = roomAssetUrl

type Progress = { percent: number | null }
let progress: Progress = { percent: null }
const listeners = new Set<() => void>()
let roomPromise: Promise<string> | null = null
let objectUrl: string | null = null
let controller: AbortController | null = null
let generation = 0

function publish(percent: number | null) {
  if (progress.percent === percent) return
  progress = { percent }
  listeners.forEach((listener) => listener())
}

export const roomProgress = () => progress
export function subscribeRoomProgress(listener: () => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}

export function resetRoomLoad() {
  generation += 1
  controller?.abort()
  controller = null
  roomPromise = null
  if (objectUrl) URL.revokeObjectURL(objectUrl)
  objectUrl = null
  publish(null)
}

/** The parsed scene is cached by the 3D loader, so the download URL can be released. */
export function releaseRoomDownload() {
  if (objectUrl) URL.revokeObjectURL(objectUrl)
  objectUrl = null
}

/** Share one download between background prefetch and the scene. */
export function loadRoomUrl(): Promise<string> {
  if (roomPromise) return roomPromise
  const current = ++generation
  const abort = new AbortController()
  controller = abort
  const timeout = window.setTimeout(() => abort.abort(), 180000)
  roomPromise = (async () => {
    const response = await fetch(ROOM_URL, { signal: abort.signal })
    if (!response.ok) throw new Error(`小屋模型加载失败 (${response.status})`)
    const reader = response.body?.getReader()
    const chunks: ArrayBuffer[] = []
    let received = 0
    if (reader) {
      while (true) {
        const part = await reader.read()
        if (part.done) break
        const copy = new Uint8Array(part.value.byteLength)
        copy.set(part.value)
        chunks.push(copy.buffer)
        received += copy.byteLength
        publish(Math.min(99, Math.floor(received / ROOM_BYTES * 100)))
      }
    } else {
      chunks.push(await response.arrayBuffer())
    }
    const blob = new Blob(chunks, { type: 'model/gltf-binary' })
    if (blob.size !== ROOM_BYTES) throw new Error('小屋模型文件不完整')
    const magic = await blob.slice(0, 4).text()
    if (magic !== 'glTF') throw new Error('小屋模型文件不完整')
    if (current !== generation) throw new Error('加载已取消')
    objectUrl = URL.createObjectURL(blob)
    publish(null) // Parsing and GPU upload have no reliable percentage.
    return objectUrl
  })().catch((error: unknown) => {
    if (current === generation) { roomPromise = null; publish(null) }
    throw error
  }).finally(() => {
    window.clearTimeout(timeout)
    if (current === generation) controller = null
  })
  return roomPromise
}

export const HOOK_PREFIX = 'HOOK_Tree_'

let hookCount = 0

export function setHookCount(count: number) {
  hookCount = count
}

export function getHookCount() {
  return hookCount
}

export function hookIndex(name: string): number | null {
  if (!name.startsWith(HOOK_PREFIX)) return null
  const n = Number(name.slice(HOOK_PREFIX.length))
  if (!Number.isInteger(n) || n < 1) return null
  return n - 1
}

export function interactId(name: string): string | null {
  if (!name.startsWith('INT_')) return null
  const id = name.slice(4)
  return id || null
}

export function isCollider(name: string) {
  return name.startsWith('COL_')
}
