import { Bounds, Center, useGLTF } from '@react-three/drei'
import { Canvas, useFrame } from '@react-three/fiber'
import { Suspense, useLayoutEffect, useMemo, useRef } from 'react'
import { Group, Mesh, MeshStandardMaterial } from 'three'
import { playBell } from '../game/audio.ts'
import { startPlaying, usePlayGate } from '../game/gate.ts'
import { publicAsset } from '../game/world.ts'
import { useExploreIn } from '../game/introCue.ts'

const EXPLORE_URL = publicAsset('models/SM_Explore_web.glb')

function SnowWord() {
  const { scene } = useGLTF(EXPLORE_URL)
  const model = useMemo(() => scene.clone(true), [scene])
  const spin = useRef<Group>(null)

  useLayoutEffect(() => {
    model.traverse((object) => {
      if (!(object instanceof Mesh)) return
      const materials = Array.isArray(object.material) ? object.material : [object.material]
      for (const material of materials) {
        if (!(material instanceof MeshStandardMaterial)) continue
        material.color.set('#f6f8fb')
        material.map = null
        material.roughness = 0.78
        material.metalness = 0
        material.emissive.set('#e7eef6')
        material.emissiveIntensity = 0.18
      }
    })
  }, [model])

  useFrame(({ clock }) => {
    const node = spin.current
    if (!node) return
    node.position.y = Math.sin(clock.elapsedTime * 1.4) * 0.04
    node.rotation.y = Math.sin(clock.elapsedTime * 0.7) * 0.18
  })

  return (
    <group ref={spin}>
      <Bounds fit clip margin={1.2}>
        <Center>
          <primitive object={model} />
        </Center>
      </Bounds>
    </group>
  )
}

export function ExploreMark() {
  const phase = usePlayGate()
  const exploreIn = useExploreIn()
  if (phase !== 'opening' || !exploreIn) return null

  return (
    <button
        type="button"
        className="explore-mark"
        aria-label="explore"
        onClick={() => {
          playBell()
          startPlaying()
        }}
      >
      <Canvas
        gl={{ alpha: true, antialias: true }}
        camera={{ position: [0, 0.05, 2.8], fov: 28 }}
        onCreated={({ gl }) => gl.setClearColor(0x000000, 0)}
      >
        <ambientLight intensity={0.9} />
        <directionalLight position={[1.6, 2.4, 2.2]} intensity={1.6} />
        <directionalLight position={[-1.8, 0.6, -0.8]} intensity={0.35} color="#e7f0ff" />
        <Suspense fallback={null}>
          <SnowWord />
        </Suspense>
      </Canvas>
    </button>
  )
}

useGLTF.preload(EXPLORE_URL)
