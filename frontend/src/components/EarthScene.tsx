import { useRef, useMemo, Suspense, memo } from 'react'
import { Canvas, useLoader, useFrame } from '@react-three/fiber'
import { OrbitControls, Stars } from '@react-three/drei'
import * as THREE from 'three'
import type { SimulationState, RouteData } from '../api'

const EARTH_RADIUS = 1.0      // normalized
const SCALE = 1 / 6371        // km to normalized units

// Texture URLs — NASA Blue Marble via public CDN
const EARTH_DAY_MAP   = 'https://raw.githubusercontent.com/mrdoob/three.js/r165/examples/textures/planets/earth_atmos_2048.jpg'
const EARTH_BUMP_MAP  = 'https://raw.githubusercontent.com/mrdoob/three.js/r165/examples/textures/planets/earth_normal_2048.jpg'
const EARTH_SPEC_MAP  = 'https://raw.githubusercontent.com/mrdoob/three.js/r165/examples/textures/planets/earth_specular_2048.jpg'
const CLOUD_MAP       = 'https://raw.githubusercontent.com/mrdoob/three.js/r165/examples/textures/planets/earth_clouds_1024.png'

// ── Earth with textures ───────────────────────────────────
function EarthMesh() {
  const [dayMap, bumpMap, specMap, cloudMap] = useLoader(THREE.TextureLoader, [
    EARTH_DAY_MAP,
    EARTH_BUMP_MAP,
    EARTH_SPEC_MAP,
    CLOUD_MAP,
  ])

  return (
    <group>
      {/* Earth surface */}
      <mesh>
        <sphereGeometry args={[EARTH_RADIUS, 64, 64]} />
        <meshPhongMaterial
          map={dayMap}
          bumpMap={bumpMap}
          bumpScale={0.008}
          specularMap={specMap}
          specular={new THREE.Color(0x223344)}
          shininess={5}
        />
      </mesh>

      {/* Cloud layer */}
      <mesh>
        <sphereGeometry args={[EARTH_RADIUS * 1.005, 64, 64]} />
        <meshPhongMaterial
          map={cloudMap}
          transparent
          opacity={0.35}
          depthWrite={false}
        />
      </mesh>

      {/* Atmosphere glow (inner) */}
      <mesh>
        <sphereGeometry args={[EARTH_RADIUS * 1.02, 32, 32]} />
        <meshBasicMaterial
          color="#3b7bbf"
          transparent
          opacity={0.1}
          side={THREE.BackSide}
        />
      </mesh>

      {/* Atmosphere glow (outer halo) */}
      <mesh>
        <sphereGeometry args={[EARTH_RADIUS * 1.08, 32, 32]} />
        <meshBasicMaterial
          color="#1d4ed8"
          transparent
          opacity={0.04}
          side={THREE.BackSide}
        />
      </mesh>
    </group>
  )
}

// Fallback while textures are loading
function EarthFallback() {
  return (
    <mesh>
      <sphereGeometry args={[EARTH_RADIUS, 32, 32]} />
      <meshPhongMaterial color="#1a3a6e" emissive="#040e1a" shininess={10} />
    </mesh>
  )
}

function Earth() {
  return (
    <Suspense fallback={<EarthFallback />}>
      <EarthMesh />
    </Suspense>
  )
}

// ── Single satellite dot with lerp smoothing ───────────────
interface SatDotProps {
  target: THREE.Vector3   // target position (mutated in place by parent)
  failed: boolean
  onRoute: boolean
  visible: boolean
}

const SatDot = memo(function SatDot({ target, failed, onRoute, visible }: SatDotProps) {
  const meshRef = useRef<THREE.Mesh>(null)
  // current holds the smoothed position — initialized to target
  const curr = useRef(target.clone())

  useFrame(() => {
    if (!meshRef.current) return
    // lerp toward target: 0.12 ≈ smooth over ~8 frames
    curr.current.lerp(target, 0.12)
    meshRef.current.position.copy(curr.current)
  })

  const color   = failed ? '#ef4444' : onRoute ? '#fbbf24' : visible ? '#a78bfa' : '#3b82f6'
  const emissive= failed ? '#7f1d1d' : onRoute ? '#92400e' : visible ? '#4c1d95' : '#1e3a8a'
  const size    = onRoute ? 0.018 : visible ? 0.014 : 0.012

  return (
    <mesh ref={meshRef}>
      <sphereGeometry args={[size, 6, 6]} />
      <meshPhongMaterial
        color={color}
        emissive={emissive}
        emissiveIntensity={onRoute ? 1.2 : 0.6}
      />
    </mesh>
  )
})

// ── Satellites ─────────────────────────────────────────────
interface SatelliteMeshProps {
  state: SimulationState
  activeRoute: RouteData | null
  selectedUser: string
}

function SatelliteMeshes({ state, activeRoute, selectedUser }: SatelliteMeshProps) {
  const routeSet   = useMemo(() => new Set(activeRoute?.path ?? []), [activeRoute])
  const visibleSet = useMemo(() => new Set(activeRoute?.visible_satellites ?? []), [activeRoute])

  // Shared target positions — mutated in place, NOT new objects each render
  // This lets SatDot's lerp ref always point to the right Vector3
  const targets = useRef<Map<string, THREE.Vector3>>(new Map())

  for (const sat of state.satellites) {
    let v = targets.current.get(sat.id)
    if (!v) {
      v = new THREE.Vector3(sat.x_km * SCALE, sat.z_km * SCALE, sat.y_km * SCALE)
      targets.current.set(sat.id, v)
    } else {
      // Mutate in place so SatDot's ref to this vector stays valid
      v.set(sat.x_km * SCALE, sat.z_km * SCALE, sat.y_km * SCALE)
    }
  }

  return (
    <>
      {state.satellites.map((sat) => {
        const target = targets.current.get(sat.id)
        if (!target) return null
        return (
          <SatDot
            key={sat.id}
            target={target}
            failed={sat.status === 'failed'}
            onRoute={routeSet.has(sat.id)}
            visible={visibleSet.has(sat.id)}
          />
        )
      })}
    </>
  )
}


// ── ISL Links ──────────────────────────────────────────────
function ISLLines({ state, activeRoute }: { state: SimulationState; activeRoute: RouteData | null }) {
  const routeSet = useMemo(() => {
    const pairs = new Set<string>()
    if (activeRoute) {
      for (let i = 0; i < activeRoute.path.length - 1; i++) {
        pairs.add(`${activeRoute.path[i]}-${activeRoute.path[i + 1]}`)
        pairs.add(`${activeRoute.path[i + 1]}-${activeRoute.path[i]}`)
      }
    }
    return pairs
  }, [activeRoute])

  // Build satellite position map
  const satMap = useMemo(() => {
    const m = new Map<string, THREE.Vector3>()
    for (const sat of state.satellites) {
      m.set(sat.id, new THREE.Vector3(sat.x_km * SCALE, sat.z_km * SCALE, sat.y_km * SCALE))
    }
    return m
  }, [state.satellites])

  // Separate ISL links from route links
  const islLinks = state.links.filter(lk => lk.link_type === 'sat_sat')

  const geometry = useMemo(() => {
    const points: THREE.Vector3[] = []
    for (const lk of islLinks) {
      const a = satMap.get(lk.source)
      const b = satMap.get(lk.target)
      if (a && b) {
        points.push(a.clone(), b.clone())
      }
    }
    const geo = new THREE.BufferGeometry()
    if (points.length > 0) {
      geo.setFromPoints(points)
    }
    return geo
  }, [islLinks, satMap])

  const routeGeometry = useMemo(() => {
    if (!activeRoute) return null
    const points: THREE.Vector3[] = []
    const posMap = new Map<string, THREE.Vector3>([...satMap])
    // Add user and ground station positions
    for (const u of state.users) {
      posMap.set(u.id, new THREE.Vector3(u.x_km * SCALE, u.z_km * SCALE, u.y_km * SCALE))
    }
    for (const g of state.ground_stations) {
      posMap.set(g.id, new THREE.Vector3(g.x_km * SCALE, g.z_km * SCALE, g.y_km * SCALE))
    }

    for (let i = 0; i < activeRoute.path.length - 1; i++) {
      const a = posMap.get(activeRoute.path[i])
      const b = posMap.get(activeRoute.path[i + 1])
      if (a && b) {
        points.push(a.clone(), b.clone())
      }
    }
    const geo = new THREE.BufferGeometry()
    if (points.length > 0) geo.setFromPoints(points)
    return geo
  }, [activeRoute, satMap, state.users, state.ground_stations])

  return (
    <>
      {/* Background ISL mesh */}
      <lineSegments geometry={geometry}>
        <lineBasicMaterial color="#1e40af" transparent opacity={0.15} />
      </lineSegments>

      {/* Active route */}
      {routeGeometry && (
        <lineSegments geometry={routeGeometry}>
          <lineBasicMaterial color="#fbbf24" transparent opacity={0.9} linewidth={2} />
        </lineSegments>
      )}
    </>
  )
}

// ── Ground stations ────────────────────────────────────────
function GroundStations({ state }: { state: SimulationState }) {
  return (
    <>
      {state.ground_stations.map(gs => (
        <mesh
          key={gs.id}
          position={[gs.x_km * SCALE, gs.z_km * SCALE, gs.y_km * SCALE]}
        >
          <coneGeometry args={[0.018, 0.04, 6]} />
          <meshPhongMaterial color="#10b981" emissive="#064e3b" emissiveIntensity={0.8} />
        </mesh>
      ))}
    </>
  )
}

// ── User terminals ─────────────────────────────────────────
function UserTerminals({ state, selectedUser }: { state: SimulationState; selectedUser: string }) {
  return (
    <>
      {state.users.map(u => {
        const isSelected = u.id === selectedUser
        return (
          <mesh
            key={u.id}
            position={[u.x_km * SCALE, u.z_km * SCALE, u.y_km * SCALE]}
          >
            <sphereGeometry args={[isSelected ? 0.022 : 0.016, 8, 8]} />
            <meshPhongMaterial
              color={isSelected ? '#c084fc' : '#8b5cf6'}
              emissive={isSelected ? '#581c87' : '#2e1065'}
              emissiveIntensity={isSelected ? 1.2 : 0.5}
            />
          </mesh>
        )
      })}
    </>
  )
}

// ── Scene ──────────────────────────────────────────────────
interface SceneProps {
  state: SimulationState
  activeRoute: RouteData | null
  selectedUser: string
}

function Scene({ state, activeRoute, selectedUser }: SceneProps) {
  return (
    <>
      {/* Lighting — bright even illumination */}
      <ambientLight intensity={1.2} />
      {/* Main sun light */}
      <directionalLight position={[8, 4, 4]} intensity={2.5} color="#fff8f0" />
      {/* Fill light from opposite side so dark face isn't pitch black */}
      <directionalLight position={[-6, -2, -4]} intensity={1.0} color="#c7d9ff" />
      {/* Top fill */}
      <directionalLight position={[0, 8, 0]} intensity={0.6} color="#ffffff" />

      {/* Stars background */}
      <Stars radius={100} depth={50} count={4000} factor={4} saturation={0} fade speed={0.3} />

      <Earth />
      <ISLLines state={state} activeRoute={activeRoute} />
      <SatelliteMeshes state={state} activeRoute={activeRoute} selectedUser={selectedUser} />
      <GroundStations state={state} />
      <UserTerminals state={state} selectedUser={selectedUser} />

      <OrbitControls
        enablePan={false}
        minDistance={1.8}
        maxDistance={5}
        rotateSpeed={0.4}
        zoomSpeed={0.6}
        enableDamping
        dampingFactor={0.08}
      />
    </>
  )
}

// ── Main export ────────────────────────────────────────────
interface EarthSceneProps {
  state: SimulationState | null
  activeRoute: RouteData | null
  selectedUser: string
}

export default function EarthScene({ state, activeRoute, selectedUser }: EarthSceneProps) {
  return (
    <Canvas
      camera={{ position: [0, 0, 3.5], fov: 45 }}
      gl={{ antialias: true, alpha: false }}
      dpr={[1, 2]}
    >
      {state && (
        <Scene state={state} activeRoute={activeRoute} selectedUser={selectedUser} />
      )}
    </Canvas>
  )
}
