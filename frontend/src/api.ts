// API types matching backend schemas

export interface SatelliteData {
  id: string
  orbit_plane: number
  sat_index: number
  x_km: number
  y_km: number
  z_km: number
  status: 'active' | 'failed' | 'deorbiting'
  generation: string
}

export interface GroundStationData {
  id: string
  name: string
  lat: number
  lon: number
  x_km: number
  y_km: number
  z_km: number
}

export interface UserTerminalData {
  id: string
  name: string
  lat: number
  lon: number
  x_km: number
  y_km: number
  z_km: number
}

export interface LinkData {
  source: string
  target: string
  distance_km: number
  latency_ms: number
  link_type: 'user_sat' | 'sat_sat' | 'sat_ground'
}

export interface RouteData {
  user_id: string
  target_id: string
  path: string[]
  latency_ms: number
  hop_count: number
  visible_satellites: string[]
  links: LinkData[]
}

export interface GraphStats {
  node_count: number
  edge_count: number
  active_satellites: number
  total_satellites: number
}

export interface SimulationState {
  elapsed_s: number
  satellites: SatelliteData[]
  users: UserTerminalData[]
  ground_stations: GroundStationData[]
  links: LinkData[]
  routes: Record<string, RouteData | null>
  graph_stats: GraphStats
}

// API functions
const BASE = '/api'

export async function fetchState(elapsed_s: number): Promise<SimulationState> {
  const res = await fetch(`${BASE}/simulation/state?elapsed_s=${elapsed_s}`)
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export async function failSatellite(satId: string): Promise<void> {
  await fetch(`${BASE}/failure/satellite/${satId}`, { method: 'POST' })
}

export async function recoverSatellite(satId: string): Promise<void> {
  await fetch(`${BASE}/recover/satellite/${satId}`, { method: 'POST' })
}

export interface ModeInfo {
  mode: 'synthetic' | 'tle'
  satellite_count: number
  description?: string
  error?: string
}

export async function getMode(): Promise<ModeInfo> {
  const res = await fetch(`${BASE}/mode`)
  return res.json()
}

export async function setMode(mode: 'synthetic' | 'tle', max_sats = 200): Promise<ModeInfo> {
  const res = await fetch(`${BASE}/mode`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode, max_sats }),
  })
  return res.json()
}
