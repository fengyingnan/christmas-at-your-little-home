import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { Suspense, use, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Box3, Color, DirectionalLight, HemisphereLight, InstancedMesh, Light, Mesh, Object3D, PerspectiveCamera, PointLight, Raycaster, Texture, Vector2, Vector3, type Group, type Intersection, type Material } from 'three'
import { daylightNow } from '../game/daylight.ts'
import { playGate } from '../game/gate.ts'
import { items } from '../game/content.ts'
import { unhungRewards, useGame, type BellKind } from '../game/store.ts'
import { HOOK_PREFIX, getHookCount, hookIndex, interactId, isCollider, loadRoomUrl, publicAsset, releaseRoomDownload, setHookCount } from '../game/world.ts'
import { pointerState, stickState, worldBridge } from '../game/worldBridge.ts'
import { MailEnvelope } from './MailEnvelope.tsx'

const EYE = 1.58
const WALK_SPEED = 2.1
const BODY_RADIUS = 0.32
const NEAR_DISTANCE = 2.35
const CLICK_DRAG_PX = 22

type HookPoint = { index: number; position: Vector3 }

type Anchor = { id: string; position: Vector3 }

type Rig = {
  ground: number
  minX: number
  maxX: number
  minZ: number
  maxZ: number
  floorMinX: number
  floorMaxX: number
  floorMinZ: number
  floorMaxZ: number
  snowMinX: number
  snowMaxX: number
  snowMinZ: number
  snowMaxZ: number
  spawn: Vector3
  yaw: number
  openingPos: Vector3
  openingLook: Vector3
  treeCam: Vector3
  treeLook: Vector3
  anchors: Anchor[]
  hooks: HookPoint[]
  colliders: Mesh[]
}

function solidHit(hits: Intersection[]) {
  return hits.find((hit) => {
    let object: Object3D | null = hit.object
    while (object) {
      if (isCollider(object.name)) return true
      object = object.parent
    }
    return false
  })
}

function buildRig(scene: Group): Rig {
  scene.updateWorldMatrix(true, true)
  const floor = scene.getObjectByName('SM_Floor')
  const floorBox = new Box3().setFromObject(floor ?? scene)
  const ground = floorBox.max.y

  const anchors: Anchor[] = []
  const hooks: HookPoint[] = []
  const colliders: Mesh[] = []
  scene.traverse((object) => {
    const id = interactId(object.name)
    if (id) anchors.push({ id, position: object.getWorldPosition(new Vector3()) })
    const index = hookIndex(object.name)
    if (index !== null) hooks.push({ index, position: object.getWorldPosition(new Vector3()) })
    if (object instanceof Mesh && isCollider(object.name)) {
      object.visible = false
      colliders.push(object)
    }
    if (object.name.startsWith(HOOK_PREFIX)) object.visible = false
  })
  hooks.sort((a, b) => a.index - b.index)
  setHookCount(hooks.length || getHookCount())

  const snowBox = new Box3()
  scene.traverse((object) => {
    if (object instanceof Mesh && object.name.startsWith('SM_Snow_')) snowBox.expandByObject(object)
  })
  if (snowBox.isEmpty()) snowBox.copy(floorBox)

  const spawnAnchor = scene.getObjectByName('SPAWN')
  const spawn = spawnAnchor ? spawnAnchor.getWorldPosition(new Vector3()) : snowBox.getCenter(new Vector3())
  spawn.y = ground + EYE

  const tree = anchors.find((anchor) => anchor.id === 'tree')?.position ?? floorBox.getCenter(new Vector3())
  // Face into the cabin from the open-yard snow.
  const toRoomX = tree.x - spawn.x
  const toRoomZ = tree.z - spawn.z
  const yaw = Math.atan2(-toRoomX, -toRoomZ)
  const intoRoom = new Vector3(toRoomX, 0, toRoomZ)
  if (intoRoom.lengthSq() < 1e-4) intoRoom.set(0, 0, -1)
  intoRoom.normalize()
  const back = intoRoom.clone().multiplyScalar(-1)

  const treeLook = tree.clone()
  treeLook.y = ground + 1.35
  const treeCam = tree.clone().addScaledVector(back, 2.2)
  treeCam.y = ground + 1.5

  // Opening wide shot: as far back on the snow as the yard allows, looking into the cabin.
  const openingLook = floorBox.getCenter(new Vector3())
  openingLook.y = ground + 1.2
  const openingPos = spawn.clone()
  for (let distance = 0.4; distance < 24; distance += 0.15) {
    const next = spawn.clone().addScaledVector(back, distance)
    const inside =
      next.x > snowBox.min.x + 0.65 &&
      next.x < snowBox.max.x - 0.65 &&
      next.z > snowBox.min.z + 0.65 &&
      next.z < snowBox.max.z - 0.65
    if (!inside) break
    openingPos.copy(next)
  }
  openingPos.y = ground + EYE

  const inset = 0.2
  const walkBox = snowBox.clone().union(floorBox)
  return {
    ground,
    minX: walkBox.min.x + inset,
    maxX: walkBox.max.x - inset,
    minZ: walkBox.min.z + inset,
    maxZ: walkBox.max.z - inset,
    floorMinX: floorBox.min.x,
    floorMaxX: floorBox.max.x,
    floorMinZ: floorBox.min.z,
    floorMaxZ: floorBox.max.z,
    snowMinX: snowBox.min.x,
    snowMaxX: snowBox.max.x,
    snowMinZ: snowBox.min.z,
    snowMaxZ: snowBox.max.z,
    spawn,
    yaw,
    openingPos,
    openingLook,
    treeCam,
    treeLook,
    anchors,
    hooks,
    colliders,
  }
}

function tuneImportedLights(scene: Group) {
  const light = daylightNow()
  scene.traverse((object) => {
    if (!(object instanceof Light)) return
    if (object instanceof DirectionalLight) {
      object.color.set(light.sun)
      object.intensity = light.sunIntensity
    } else if (object instanceof PointLight) object.intensity = Math.min(object.intensity, 28)
  })
}

function interactMeshId(object: Object3D): string | null {
  let current: Object3D | null = object
  while (current) {
    if (current.name.startsWith('SM_Interact_')) {
      const key = current.name.slice('SM_Interact_'.length).toLowerCase()
      if (items.some((item) => item.id === key)) return key
    }
    const id = interactId(current.name)
    if (id && id !== 'tree' && items.some((item) => item.id === id)) return id
    current = current.parent
  }
  return null
}

type EmissiveMat = Material & { emissive: Color; emissiveIntensity: number }

type HoverBackup = {
  root: Object3D
  scale: Vector3
  mats: { mat: EmissiveMat; emissive: Color; intensity: number }[]
}

function InteractHover({ scene }: { scene: Group }) {
  const { camera, gl } = useThree()
  const raycaster = useMemo(() => new Raycaster(), [])
  const ndc = useMemo(() => new Vector2(), [])
  const hoverId = useRef<string | null>(null)
  const backup = useRef<HoverBackup | null>(null)
  const roots = useMemo(() => {
    const found: Object3D[] = []
    scene.traverse((object) => {
      if (object.name.startsWith('SM_Interact_')) found.push(object)
    })
    return found
  }, [scene])

  const clearHover = () => {
    const prev = backup.current
    if (!prev) return
    prev.root.scale.copy(prev.scale)
    for (const entry of prev.mats) {
      entry.mat.emissive.copy(entry.emissive)
      entry.mat.emissiveIntensity = entry.intensity
    }
    backup.current = null
    hoverId.current = null
    if (pointerState.hoverId) pointerState.hoverId = null
  }

  const applyHover = (root: Object3D, id: string) => {
    if (hoverId.current === id) return
    clearHover()
    const mats: HoverBackup['mats'] = []
    root.traverse((child) => {
      if (!(child instanceof Mesh)) return
      const list = Array.isArray(child.material) ? child.material : [child.material]
      for (const mat of list) {
        if (!mat || !('emissive' in mat)) continue
        const emissiveMat = mat as EmissiveMat
        mats.push({
          mat: emissiveMat,
          emissive: emissiveMat.emissive.clone(),
          intensity: emissiveMat.emissiveIntensity ?? 1,
        })
        emissiveMat.emissive.setRGB(1, 1, 1)
        emissiveMat.emissiveIntensity = Math.max(emissiveMat.emissiveIntensity ?? 0, 0.55)
      }
    })
    backup.current = { root, scale: root.scale.clone(), mats }
    root.scale.multiplyScalar(1.06)
    hoverId.current = id
    pointerState.hoverId = id
  }

  useFrame(() => {
    const state = useGame.getState()
    if (state.view !== 'room' || state.questionId || state.endingOpen || pointerState.dragged) {
      clearHover()
      pointerState.hoverId = null
      return
    }
    const rect = gl.domElement.getBoundingClientRect()
    const mx = pointerState.x
    const my = pointerState.y
    if (mx < 0 || my < 0) {
      clearHover()
      return
    }
    ndc.set(((mx - rect.left) / rect.width) * 2 - 1, -((my - rect.top) / rect.height) * 2 + 1)
    raycaster.setFromCamera(ndc, camera)
    const hit = raycaster.intersectObjects(roots, true)[0]
    if (!hit) {
      clearHover()
      pointerState.hoverId = null
      return
    }
    const id = interactMeshId(hit.object)
    if (!id) {
      clearHover()
      pointerState.hoverId = null
      return
    }
    const root = roots.find((object) => object.name.toLowerCase() === `sm_interact_${id}`)
    if (root) applyHover(root, id)
    else {
      clearHover()
      pointerState.hoverId = null
    }
  })

  useEffect(() => () => clearHover(), [])
  return null
}

function WindowFill({ scene }: { scene: Group }) {
  const position = useMemo(() => {
    const glass = scene.getObjectByName('SM_Window_Glass')
    const point = new Vector3(0, 1.6, -1)
    if (!glass) return point
    glass.getWorldPosition(point)
    point.z += 0.45
    return point
  }, [scene])
  return <pointLight position={position} color="#fff1d6" intensity={18} distance={7} decay={2} />
}

let loadedRoom: { url: string; scene: Group } | null = null

export function disposeRoomScene() {
  if (!loadedRoom) return
  const geometries = new Set<unknown>()
  const materials = new Set<Material>()
  const textures = new Set<Texture>()
  loadedRoom.scene.traverse((object) => {
    if (!(object instanceof Mesh)) return
    if (!geometries.has(object.geometry)) { geometries.add(object.geometry); object.geometry.dispose() }
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) materials.add(material)
  })
  for (const material of materials) {
    for (const value of Object.values(material)) if (value instanceof Texture) textures.add(value)
    material.dispose()
  }
  for (const texture of textures) texture.dispose()
  useGLTF.clear(loadedRoom.url)
  loadedRoom = null
}

function Cottage({ onReady, lowQuality }: { onReady: () => void; lowQuality: boolean }) {
  const url = use(loadRoomUrl())
  const gltf = useGLTF(url)
  const [rig, setRig] = useState<Rig | null>(null)

  useLayoutEffect(() => {
    loadedRoom = { url, scene: gltf.scene }
    releaseRoomDownload()
    tuneImportedLights(gltf.scene)
    setRig(buildRig(gltf.scene))
  }, [gltf, url])

  useEffect(() => {
    if (!rig) return
    let second = 0
    const first = requestAnimationFrame(() => { second = requestAnimationFrame(onReady) })
    return () => { cancelAnimationFrame(first); cancelAnimationFrame(second) }
  }, [rig, onReady])

  return (
    <>
      <primitive object={gltf.scene} />
      <Suspense fallback={null}><MailEnvelope scene={gltf.scene} /></Suspense>
      <InteractHover scene={gltf.scene} />
      <WindowFill scene={gltf.scene} />
      {rig && <FallingSnow rig={rig} count={lowQuality ? 140 : FLAKES} />}
      {rig && <PlaySpace rig={rig} />}
    </>
  )
}

function PlaySpace({ rig }: { rig: Rig }) {
  return (
    <>
      <CameraRig rig={rig} />
      <Suspense fallback={null}><RewardBells rig={rig} /></Suspense>
      {rig.hooks.length > 0 && <Hooks rig={rig} />}
    </>
  )
}

function CameraRig({ rig }: { rig: Rig }) {
  const { camera, gl, scene } = useThree()
  const yaw = useRef(rig.yaw)
  const pitch = useRef(-0.08)
  const pos = useRef(rig.openingPos.clone())
  const viewRef = useRef(useGame.getState().view)
  const raycaster = useMemo(() => new Raycaster(), [])
  const forward = useMemo(() => new Vector3(), [])
  const right = useMemo(() => new Vector3(), [])
  const move = useMemo(() => new Vector3(), [])
  const castFrom = useMemo(() => new Vector3(), [])
  const castDir = useMemo(() => new Vector3(), [])
  const keys = useRef({ f: 0, b: 0, l: 0, r: 0 })

  const tryHangAtPointer = (clientX: number, clientY: number) => {
    const state = useGame.getState()
    if (state.questionId || state.endingOpen) return false
    const waiting = unhungRewards(state)
    if (waiting.length === 0) return false
    const rect = gl.domElement.getBoundingClientRect()
    const ndc = new Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    )
    raycaster.setFromCamera(ndc, camera)
    // Walking reuses this raycaster and leaves far at about a body-width.
    // A click from across the room never reached the tree.
    raycaster.near = 0
    raycaster.far = Infinity
    camera.updateMatrixWorld()
    const hits = raycaster.intersectObjects(scene.children, true)
    for (const hit of hits) {
      const mesh = hit.object
      if (!(mesh instanceof Mesh) || !mesh.visible) continue
      if (mesh.userData.marker || mesh.userData.rewardBell || mesh.userData.snow) continue
      let skip = false
      let tree = false
      let current: Object3D | null = mesh
      while (current) {
        if (current.userData.rewardBell || isCollider(current.name)) {
          skip = true
          break
        }
        if (current.name.startsWith('SM_Tree_')) tree = true
        current = current.parent
      }
      if (skip) continue
      if (!tree) return false
      const normal = hit.face?.normal.clone() ?? new Vector3(0, 1, 0)
      normal.transformDirection(mesh.matrixWorld).normalize()
      const point = hit.point.clone().addScaledVector(normal, 0.12)
      state.hangReward(waiting[0].id, [point.x, point.y, point.z])
      return true
    }
    return false
  }

  const openById = (id: string | null) => {
    const state = useGame.getState()
    if (!id || state.view !== 'room' || state.questionId || state.endingOpen) return false
    if (id === 'tree') {
      state.setView('tree')
      return true
    }
    if (!items.some((item) => item.id === id)) return false
    if (!state.answered.includes(id)) {
      state.openQuestion(id)
      return true
    }
    return false
  }

  const tryLetterAtPointer = (clientX: number, clientY: number) => {
    const state = useGame.getState()
    if (state.view !== 'room' || state.questionId || state.endingOpen || state.letterPhase === 'open') return false
    const rect = gl.domElement.getBoundingClientRect()
    const ndc = new Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    )
    raycaster.setFromCamera(ndc, camera)
    raycaster.near = 0
    raycaster.far = Infinity
    const hits = raycaster.intersectObjects(scene.children, true)
    for (const hit of hits) {
      if (!hit.object.visible) continue
      let current: Object3D | null = hit.object
      let envelope = false
      while (current) {
        if (current.userData.kind === 'envelope') {
          envelope = true
          break
        }
        current = current.parent
      }
      if (!envelope) continue
      if (state.letterPhase === 'float') state.openLetter()
      else state.liftLetter()
      return true
    }
    return false
  }

  const tryOpenAtPointer = (clientX: number, clientY: number) => {
    const state = useGame.getState()
    if (state.view !== 'room' || state.questionId || state.endingOpen || state.letterPhase === 'open') return false
    if (tryLetterAtPointer(clientX, clientY)) return true
    if (tryHangAtPointer(clientX, clientY)) return true
    if (openById(pointerState.hoverId)) return true

    const rect = gl.domElement.getBoundingClientRect()
    const ndc = new Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    )
    raycaster.setFromCamera(ndc, camera)
    raycaster.near = 0
    raycaster.far = Infinity
    camera.updateMatrixWorld()
    const roots: Object3D[] = []
    scene.traverse((object) => {
      if (object.name.startsWith('SM_Interact_')) roots.push(object)
    })
    const hits = raycaster.intersectObjects(roots, true)
    for (const hit of hits) {
      if (openById(interactMeshId(hit.object))) return true
    }
    return openById(state.nearbyId)
  }

  useEffect(() => {
    const set = (code: string, value: number) => {
      if (code === 'KeyW' || code === 'ArrowUp') keys.current.f = value
      if (code === 'KeyS' || code === 'ArrowDown') keys.current.b = value
      if (code === 'KeyA' || code === 'ArrowLeft') keys.current.l = value
      if (code === 'KeyD' || code === 'ArrowRight') keys.current.r = value
    }
    const down = (event: KeyboardEvent) => {
      if (playGate.phase !== 'play') return
      if (event.code === 'KeyE') {
        if (!tryOpenAtPointer(pointerState.x, pointerState.y)) openById(useGame.getState().nearbyId)
      }
      set(event.code, 1)
      if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(event.code)) {
        event.preventDefault()
      }
    }
    const up = (event: KeyboardEvent) => set(event.code, 0)
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  }, [])

  useEffect(() => {
    const el = gl.domElement
    let drag: { startX: number; startY: number; lastX: number; lastY: number; moved: boolean } | null = null
    const onDown = (event: PointerEvent) => {
      if (event.button !== 0) return
      if (playGate.phase !== 'play') return
      const state = useGame.getState()
    if (state.questionId || state.endingOpen || state.letterPhase === 'open') return
    if (state.view === 'tree') {
        drag = {
          startX: event.clientX,
          startY: event.clientY,
          lastX: event.clientX,
          lastY: event.clientY,
          moved: false,
        }
        return
      }
      if (state.view !== 'room') return
      drag = {
        startX: event.clientX,
        startY: event.clientY,
        lastX: event.clientX,
        lastY: event.clientY,
        moved: false,
      }
      pointerState.dragged = false
      pointerState.x = event.clientX
      pointerState.y = event.clientY
    }
    const onMove = (event: PointerEvent) => {
      pointerState.x = event.clientX
      pointerState.y = event.clientY
      if (!drag) return
      if (playGate.phase !== 'play') {
        if (Math.hypot(event.clientX - drag.startX, event.clientY - drag.startY) >= CLICK_DRAG_PX) drag.moved = true
        return
      }
      const total = Math.hypot(event.clientX - drag.startX, event.clientY - drag.startY)
      const dx = event.clientX - drag.lastX
      const dy = event.clientY - drag.lastY
      drag.lastX = event.clientX
      drag.lastY = event.clientY
      if (!drag.moved && total < CLICK_DRAG_PX) return
      drag.moved = true
      pointerState.dragged = true
      yaw.current -= dx * 0.0045
      pitch.current = Math.max(-1.05, Math.min(1.05, pitch.current - dy * 0.0045))
    }
    const onUp = (event: PointerEvent) => {
      const started = drag
      drag = null
      pointerState.dragged = false
      if (playGate.phase !== 'play') return
      if (!started || started.moved) return
      const state = useGame.getState()
      if (state.view === 'tree') {
        tryHangAtPointer(event.clientX, event.clientY)
        return
      }
      if (state.letterPhase === 'float' && !state.questionId && !state.endingOpen) {
        state.openLetter()
        return
      }
      tryOpenAtPointer(event.clientX, event.clientY)
    }
    const onLeave = () => {
      // keep last xy for E-key; only clear when leaving the window entirely
    }
    el.addEventListener('pointerdown', onDown)
    window.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', onUp)
    el.addEventListener('pointerleave', onLeave)
    return () => {
      el.removeEventListener('pointerdown', onDown)
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('pointerup', onUp)
      el.removeEventListener('pointerleave', onLeave)
    }
  }, [gl, camera, scene])

  useFrame((_, delta) => {
    const state = useGame.getState()
    const dt = Math.min(delta, 0.05)
    const previous = viewRef.current
    viewRef.current = state.view

    if (state.view === 'tree') {
      camera.position.lerp(rig.treeCam, 1 - Math.pow(0.0008, dt))
      camera.lookAt(rig.treeLook)
      return
    }
    if (previous !== 'room' && state.view === 'room') {
      pos.current.copy(rig.spawn)
      yaw.current = rig.yaw
      pitch.current = -0.08
    }

    const walking = playGate.phase === 'play' && !state.questionId && !state.endingOpen && state.letterPhase !== 'open'
    if (walking) {
      const keyAhead = keys.current.f - keys.current.b
      const keySide = keys.current.r - keys.current.l
      const usingKeys = keyAhead !== 0 || keySide !== 0
      const ahead = usingKeys ? keyAhead : stickState.y
      const side = usingKeys ? keySide : stickState.x
      const stickMag = usingKeys ? 1 : Math.min(1, Math.hypot(ahead, side))
      if (ahead !== 0 || side !== 0) {
        forward.set(-Math.sin(yaw.current), 0, -Math.cos(yaw.current))
        right.set(-forward.z, 0, forward.x)
        move.copy(forward).multiplyScalar(ahead).addScaledVector(right, side)
        if (move.lengthSq() > 0) {
          move.normalize()
          const step = WALK_SPEED * stickMag * dt
          tryStep('x', step)
          tryStep('z', step)
        }
      }
    }

    pos.current.y = rig.ground + EYE
    pos.current.x = Math.min(rig.maxX, Math.max(rig.minX, pos.current.x))
    pos.current.z = Math.min(rig.maxZ, Math.max(rig.minZ, pos.current.z))
    const settleFov = (target: number) => {
      if (!(camera instanceof PerspectiveCamera)) return
      const next = camera.fov + (target - camera.fov) * (1 - Math.exp(-3.2 * dt))
      if (Math.abs(next - camera.fov) < 0.02) return
      camera.fov = Math.abs(target - next) < 0.05 ? target : next
      camera.updateProjectionMatrix()
    }
    if (playGate.phase === 'opening') {
      pos.current.copy(rig.openingPos)
      const dx = rig.openingLook.x - pos.current.x
      const dz = rig.openingLook.z - pos.current.z
      yaw.current = Math.atan2(-dx, -dz)
      const dist = Math.hypot(dx, dz)
      pitch.current = Math.atan2(rig.openingLook.y - pos.current.y, Math.max(dist, 0.001))
      settleFov(64)
    } else {
      settleFov(52)
    }
    camera.position.copy(pos.current)
    camera.rotation.order = 'YXZ'
    camera.rotation.set(pitch.current, yaw.current, 0)

    let nearest: string | null = null
    let nearestDist = NEAR_DISTANCE
    for (const anchor of rig.anchors) {
      const dist = Math.hypot(pos.current.x - anchor.position.x, pos.current.z - anchor.position.z)
      if (dist < nearestDist) {
        nearestDist = dist
        nearest = anchor.id
      }
    }
    if (state.nearbyId !== nearest) state.setNearby(nearest)

    function tryStep(axis: 'x' | 'z', step: number) {
      const deltaAxis = move[axis] * step
      if (deltaAxis === 0 || rig.colliders.length === 0) {
        pos.current[axis] += deltaAxis
        return
      }
      castFrom.copy(pos.current)
      castFrom.y = rig.ground + 0.9
      castDir.set(axis === 'x' ? Math.sign(deltaAxis) : 0, 0, axis === 'z' ? Math.sign(deltaAxis) : 0)
      raycaster.set(castFrom, castDir)
      raycaster.far = BODY_RADIUS + Math.abs(deltaAxis)
      if (!solidHit(raycaster.intersectObjects(rig.colliders, false))) pos.current[axis] += deltaAxis
    }
  })

  return null
}

function Hooks({ rig }: { rig: Rig }) {
  const view = useGame((s) => s.view)
  const dragging = useGame((s) => s.draggingId)
  const { camera, gl } = useThree()
  const markers = useRef<(Mesh | null)[]>([])

  useEffect(() => {
    const raycaster = new Raycaster()
    const ndc = new Vector2()
    const pick = (clientX: number, clientY: number) => {
      const rect = gl.domElement.getBoundingClientRect()
      ndc.set(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1)
      raycaster.setFromCamera(ndc, camera)
      const objects = markers.current.filter((mesh): mesh is Mesh => mesh !== null)
      const hit = raycaster.intersectObjects(objects, false)[0]
      return hit ? (hit.object.userData.hook as number) : undefined
    }
    worldBridge.hoverAt = () => {}
    worldBridge.dropAt = (x, y, id) => {
      const slot = pick(x, y)
      if (slot === undefined) return false
      useGame.getState().hang(slot, id)
      return true
    }
    return () => {
      worldBridge.hoverAt = null
      worldBridge.dropAt = null
    }
  }, [camera, gl])

  return (
    <group>
      {rig.hooks.map((hook) => {
        const showMarker = view === 'tree' && dragging !== null
        return (
          <group key={hook.index} position={hook.position}>
            <mesh
              ref={(node) => {
                markers.current[hook.index] = node
              }}
              userData={{ hook: hook.index, marker: true }}
              visible={showMarker}
            >
              <sphereGeometry args={[0.09, 16, 12]} />
              <meshBasicMaterial color="#e8c578" transparent opacity={showMarker ? 0.55 : 0} depthWrite={false} />
            </mesh>
          </group>
        )
      })}
    </group>
  )
}

const GOLD_BELL_URL = publicAsset('models/SM_Decor_Bell_web.glb')
const RED_BELL_URL = publicAsset('models/SM_Decor_RedBell_web.glb')

function BellModel({
  kind,
  position,
  hang,
  phase,
  yaw = 0,
}: {
  kind: BellKind
  position: [number, number, number]
  hang: boolean
  phase: number
  /** Radians around Y. Floating bells use this so the cherry side faces into the room. */
  yaw?: number
}) {
  const gltf = useGLTF(kind === 'gold' ? GOLD_BELL_URL : RED_BELL_URL)
  const group = useRef<Group>(null)
  const obj = useMemo(() => {
    const clone = gltf.scene.clone(true)
    clone.userData.rewardBell = true
    clone.traverse((child) => {
      child.userData.rewardBell = true
      if (!(child instanceof Mesh)) return
      const mats = Array.isArray(child.material) ? child.material : [child.material]
      for (const mat of mats) {
        if (!mat || !('metalness' in mat)) continue
        const shaded = mat as Material & { metalness: number; roughness: number; envMapIntensity?: number }
        shaded.metalness = Math.min(shaded.metalness, 0.45)
        shaded.roughness = Math.max(shaded.roughness, 0.28)
        shaded.envMapIntensity = 0.35
      }
    })
    return clone
  }, [gltf.scene])

  useLayoutEffect(() => {
    obj.scale.set(1, 1, 1)
    obj.position.set(0, 0, 0)
    const box = new Box3().setFromObject(obj)
    const height = Math.max(box.max.y - box.min.y, 0.001)
    obj.scale.setScalar(0.28 / height)
    obj.updateMatrixWorld(true)
    const fitted = new Box3().setFromObject(obj)
    obj.position.y = hang ? -(fitted.max.y - fitted.min.y) : 0
  }, [obj, hang])

  useFrame(({ clock }) => {
    const node = group.current
    if (!node || hang) return
    node.position.y = position[1] + Math.sin(clock.elapsedTime * 1.4 + phase) * 0.06
  })

  return (
    <group ref={group} position={position} rotation={[0, yaw, 0]}>
      <primitive object={obj} />
    </group>
  )
}

function RewardBells({ rig }: { rig: Rig }) {
  const rewards = useGame((s) => s.rewards)
  const hungBells = useGame((s) => s.hungBells)
  const floating = rewards.filter((bell) => !hungBells.some((hung) => hung.id === bell.id))
  const tree = rig.anchors.find((anchor) => anchor.id === 'tree')?.position
  const towardDoor = rig.spawn.clone()
  if (tree) towardDoor.sub(tree)
  towardDoor.y = 0
  if (towardDoor.lengthSq() < 1e-4) towardDoor.set(0, 0, 1)
  towardDoor.normalize()
  const floatAt = (tree ?? rig.spawn).clone().addScaledVector(towardDoor, 1.15)
  floatAt.y = rig.ground + 1.35
  const side = new Vector3(-towardDoor.z, 0, towardDoor.x)
  // Cherries sit on the model's local +X. Turn that face toward the doorway.
  const faceYaw = Math.atan2(-towardDoor.z, towardDoor.x)
  return (
    <group>
      {floating.map((bell, index) => {
        const offset = (index - (floating.length - 1) / 2) * 0.32
        return (
          <BellModel
            key={bell.id}
            kind={bell.kind}
            hang={false}
            phase={index}
            yaw={faceYaw}
            position={[floatAt.x + side.x * offset, floatAt.y, floatAt.z + side.z * offset]}
          />
        )
      })}
      {hungBells.map((bell) => (
        <BellModel key={bell.id} kind={bell.kind} hang phase={0} yaw={faceYaw} position={bell.position} />
      ))}
    </group>
  )
}

function Daylight() {
  const scene = useThree((state) => state.scene)
  const sky = useMemo(() => new Color('#070b16'), [])
  const sunColor = useMemo(() => new Color('#8aa4c8'), [])
  const ground = useMemo(() => new Color('#1a120e'), [])
  const hemi = useRef<HemisphereLight>(null)
  const sun = useRef<DirectionalLight | null>(null)

  useFrame(() => {
    const light = daylightNow()
    sky.set(light.sky)
    sunColor.set(light.sun)
    ground.set(light.ground)
    scene.background = sky
    if (hemi.current) {
      hemi.current.color.copy(sunColor)
      hemi.current.groundColor.copy(ground)
      hemi.current.intensity = light.ambient
    }
    if (!sun.current) {
      scene.traverse((object) => {
        if (!sun.current && object instanceof DirectionalLight) sun.current = object
      })
    }
    if (sun.current) {
      sun.current.color.copy(sunColor)
      sun.current.intensity = light.sunIntensity
    }
  })

  return <hemisphereLight ref={hemi} args={['#8aa4c8', '#1a120e', 0.1]} />
}

const FLAKES = window.matchMedia('(pointer: coarse)').matches ? 360 : 1100
const FALL_TOP = 3.1
const FALL_BOTTOM = 0.08
const FALL_SPAN = FALL_TOP - FALL_BOTTOM

/** Snow over the clearing around the house, 1 m/s. Flakes skip the closed floor so they stay outside. */
function FallingSnow({ rig, count }: { rig: Rig; count: number }) {
  const ref = useRef<InstancedMesh>(null)
  const dummy = useMemo(() => new Object3D(), [])
  const layout = useMemo(() => {
    const data = new Float32Array(count * 5)
    const spanX = rig.snowMaxX - rig.snowMinX
    const spanZ = rig.snowMaxZ - rig.snowMinZ
    for (let i = 0; i < count; i++) {
      let x = rig.snowMinX + Math.random() * spanX
      let z = rig.snowMinZ + Math.random() * spanZ
      const overFloor =
        x > rig.floorMinX && x < rig.floorMaxX && z > rig.floorMinZ && z < rig.floorMaxZ
      if (overFloor) z = rig.floorMaxZ + Math.random() * 2.4
      const offset = i * 5
      data[offset] = x
      data[offset + 1] = z
      data[offset + 2] = Math.random()
      data[offset + 3] = Math.random() * Math.PI * 2
      data[offset + 4] = 0.01 + Math.random() * 0.01
    }
    return data
  }, [rig, count])

  useFrame(({ clock }) => {
    const mesh = ref.current
    if (!mesh) return
    const time = clock.elapsedTime
    for (let i = 0; i < count; i++) {
      const offset = i * 5
      const y = FALL_TOP - ((time + layout[offset + 2] * FALL_SPAN) % FALL_SPAN)
      dummy.position.set(
        layout[offset] + Math.sin(time * 0.7 + layout[offset + 3]) * 0.25,
        y,
        layout[offset + 1] + Math.cos(time * 0.5 + layout[offset + 3]) * 0.15,
      )
      dummy.scale.setScalar(layout[offset + 4] / 0.012)
      dummy.updateMatrix()
      mesh.setMatrixAt(i, dummy.matrix)
    }
    mesh.instanceMatrix.needsUpdate = true
  })

  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]} frustumCulled={false} userData={{ snow: true }}>
      <sphereGeometry args={[0.012, 6, 4]} />
      <meshStandardMaterial color="#f7f3ee" roughness={0.45} />
    </instancedMesh>
  )
}

const mobileGpu = window.matchMedia('(pointer: coarse)').matches

export function GameWorld({ onReady, onError, lowQuality }: { onReady: () => void; onError: (error: unknown) => void; lowQuality: boolean }) {
  return (
    <Canvas
      dpr={lowQuality ? 0.8 : mobileGpu ? 1 : [1, 1.5]}
      shadows={false}
      camera={{ fov: 52, near: 0.08, far: 40, position: [0, 1.7, 3] }}
      gl={{
        antialias: !mobileGpu && !lowQuality,
        powerPreference: mobileGpu ? 'default' : 'high-performance',
        failIfMajorPerformanceCaveat: false,
      }}
      onCreated={({ gl }) => {
        gl.toneMappingExposure = 1.05
        gl.domElement.addEventListener('webglcontextlost', (event) => {
          event.preventDefault()
          onError(new Error('WebGL 已中断'))
        })
      }}
    >
      <Daylight />
      <Cottage onReady={onReady} lowQuality={lowQuality} />
    </Canvas>
  )
}
