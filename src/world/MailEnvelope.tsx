import { useGLTF } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { useLayoutEffect, useMemo, useRef } from 'react'
import { Box3, Matrix4, Quaternion, Vector3, type Group } from 'three'
import { allQuestionsAnswered, unhungRewards, useGame } from '../game/store.ts'

import { publicAsset } from '../game/world.ts'

export const ENVELOPE_URL = publicAsset('models/SM_Decor_Envelope_web.glb')

/**
 * The model is a tall card: thin on local X (the seal), long on local Z.
 * Roll it so the seal faces up and the long side slides through the slot.
 */
const SEAL_ROLL = Math.PI / 2
const UP = new Vector3(0, 1, 0)
const toPlayer = new Vector3()
const sealAxis = new Vector3()
const longAxis = new Vector3()
const rightAxis = new Vector3()
const faceBasis = new Matrix4()
const faceQuat = new Quaternion()

function slotFromMailbox(scene: Group) {
  const mail = scene.getObjectByName('SM_Decor_Mailbox')
  if (!mail) return null
  mail.updateWorldMatrix(true, true)
  const box = new Box3().setFromObject(mail)
  const center = new Vector3()
  box.getCenter(center)
  const height = box.max.y - box.min.y
  const depth = box.max.z - box.min.z
  // The slot is the recessed band under the roof, not the roof's front edge.
  const y = box.min.y + height * 0.79
  const mouth = box.min.z + depth * 0.78
  return {
    point: new Vector3(center.x, y, mouth),
    float: new Vector3(center.x, y + 0.38, mouth + 0.55),
  }
}

export function MailEnvelope({ scene }: { scene: Group }) {
  const ready = useGame((s) => allQuestionsAnswered(s) && unhungRewards(s).length === 0 && !s.letterKept)
  return ready ? <LoadedEnvelope scene={scene} /> : null
}

function LoadedEnvelope({ scene }: { scene: Group }) {
  const gltf = useGLTF(ENVELOPE_URL)
  const camera = useThree((s) => s.camera)
  const group = useRef<Group>(null)
  const ready = useGame((s) => allQuestionsAnswered(s) && unhungRewards(s).length === 0 && !s.letterKept)
  const phase = useGame((s) => s.letterPhase)
  const slot = useMemo(() => slotFromMailbox(scene), [scene])
  const model = useMemo(() => {
    const clone = gltf.scene.clone(true)
    clone.userData.kind = 'envelope'
    clone.traverse((child) => {
      child.userData.kind = 'envelope'
    })
    const measured = new Box3().setFromObject(clone)
    const size = new Vector3()
    measured.getSize(size)
    const longest = Math.max(size.x, size.y, size.z, 0.001)
    clone.scale.setScalar(0.22 / longest)
    clone.rotation.z = SEAL_ROLL
    clone.updateMatrixWorld(true)
    const fitted = new Box3().setFromObject(clone)
    const center = new Vector3()
    fitted.getCenter(center)
    clone.position.sub(center)
    return clone
  }, [gltf])

  useLayoutEffect(() => {
    if (!group.current || !slot) return
    group.current.position.copy(slot.point)
  }, [slot])

  useFrame((_, delta) => {
    const node = group.current
    if (!node || !slot || phase === 'open') return
    const target = phase === 'float' ? slot.float : slot.point
    const bob = phase === 'float' ? Math.sin(performance.now() / 480) * 0.04 : 0
    const k = 1 - Math.pow(0.0015, delta)
    const next = node.position.clone().lerp(target, k)
    next.y += bob
    node.position.copy(next)
    if (phase !== 'float') return
    // Child +X is the cherry seal. After the slot roll that axis is the group's +Y,
    // so turning the group's +Y toward the camera shows the stamp to the player.
    toPlayer.copy(camera.position).sub(node.position)
    if (toPlayer.lengthSq() < 1e-6) return
    sealAxis.copy(toPlayer).normalize()
    longAxis.crossVectors(UP, sealAxis)
    if (longAxis.lengthSq() < 1e-4) longAxis.set(1, 0, 0)
    else longAxis.normalize()
    rightAxis.crossVectors(sealAxis, longAxis).normalize()
    faceBasis.makeBasis(rightAxis, sealAxis, longAxis)
    faceQuat.setFromRotationMatrix(faceBasis)
    node.quaternion.slerp(faceQuat, k)
  })

  if (!ready || !slot || phase === 'open') return null
  return (
    <group ref={group}>
      <primitive object={model} />
    </group>
  )
}
