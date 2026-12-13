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
  return `${import.meta.env.BASE_URL}${path.replace(/^\//, '')}`
}

/** Local dev serves the whole file. GitHub rejects one file over 100MB, so the site ships three pieces. */
export const ROOM_URL = publicAsset('models/room.glb')

export const ROOM_PART_URLS = [0, 1, 2].map((index) => publicAsset(`models/room.part${index}`))

let roomObjectUrl: Promise<string> | null = null

export function loadRoomUrl() {
  if (import.meta.env.DEV) return Promise.resolve(ROOM_URL)
  if (!roomObjectUrl) {
    roomObjectUrl = (async () => {
      const chunks: Blob[] = []
      for (const url of ROOM_PART_URLS) {
        const response = await fetch(url)
        if (!response.ok) throw new Error(`小屋模型没有加载出来 (${response.status})`)
        chunks.push(await response.blob())
      }
      const blob = new Blob(chunks, { type: 'model/gltf-binary' })
      chunks.length = 0
      return URL.createObjectURL(blob)
    })()
  }
  return roomObjectUrl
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
