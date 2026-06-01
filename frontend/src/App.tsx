import { useState, useEffect, useCallback, useRef } from 'react'
import EarthScene from './components/EarthScene'
import RouteCard from './components/RouteCard'
import TimeControl from './components/TimeControl'
import FailureControl from './components/FailureControl'
import StatsCard from './components/StatsCard'
import ModeCard from './components/ModeCard'
import { fetchState } from './api'
import type { SimulationState, RouteData, ModeInfo } from './api'

const TICK_MS = 100  // UI update interval

export default function App() {
  const [state, setState] = useState<SimulationState | null>(null)
  const [loading, setLoading] = useState(true)
  const [elapsedS, setElapsedS] = useState(0)
  const [isPlaying, setIsPlaying] = useState(true)
  const [speed, setSpeed] = useState(5)
  const [selectedUser, setSelectedUser] = useState('user_tokyo')
  const [currentMode, setCurrentMode] = useState<'synthetic' | 'tle'>('synthetic')

  const elapsedRef = useRef(elapsedS)
  elapsedRef.current = elapsedS

  const isPlayingRef = useRef(isPlaying)
  isPlayingRef.current = isPlaying

  const speedRef = useRef(speed)
  speedRef.current = speed

  // Race condition guard: only apply the latest API response
  const latestFetchId = useRef(0)

  const refresh = useCallback(async (t?: number) => {
    const time = t ?? elapsedRef.current
    const myId = ++latestFetchId.current
    try {
      const data = await fetchState(time)
      if (myId !== latestFetchId.current) return  // stale response — discard
      setState(data)
      setLoading(false)
    } catch (e) {
      console.error('API error:', e)
    }
  }, [])

  // Initial load
  useEffect(() => {
    refresh(0)
  }, [refresh])

  // Simulation tick — advance time, then fetch
  useEffect(() => {
    const interval = setInterval(() => {
      if (!isPlayingRef.current) return
      const next = elapsedRef.current + speedRef.current * (TICK_MS / 1000)
      elapsedRef.current = next
      setElapsedS(next)
      refresh(next)
    }, TICK_MS)
    return () => clearInterval(interval)
  }, [refresh])

  const handleChangeElapsed = (s: number) => {
    setElapsedS(s)
    elapsedRef.current = s
    refresh(s)
  }

  const handleModeChange = (info: ModeInfo) => {
    setCurrentMode(info.mode)
    // Reset time and refresh after mode switch
    setElapsedS(0)
    elapsedRef.current = 0
    refresh(0)
  }

  const activeRoute: RouteData | null = state?.routes[selectedUser] ?? null
  const users = state?.users ?? []
  const graphStats = state?.graph_stats ?? null
  const failedCount = state?.satellites.filter(s => s.status === 'failed').length ?? 0

  return (
    <div className="app-layout">
      {/* ── Header ── */}
      <header className="header">
        <div className="header-brand">
          <div className="logo">🛰</div>
          <div>
            <h1>LEO Network Routing Simulator</h1>
            <div className="subtitle">Dynamic LEO Satellite Constellation — Inspired by Starlink</div>
          </div>
        </div>

        <div className="header-stats">
          <div className="stat-badge">
            <div className={`dot ${failedCount > 0 ? 'amber' : ''}`}></div>
            {graphStats?.active_satellites ?? '—'}/{graphStats?.total_satellites ?? '—'} satellites
          </div>
          <div className="stat-badge">
            <div className="dot"></div>
            {graphStats?.edge_count ?? '—'} links
          </div>
          <div className="stat-badge">
            <div className="dot"></div>
            {activeRoute ? `${activeRoute.latency_ms.toFixed(1)} ms` : 'No route'} via {selectedUser.replace('user_', '').toUpperCase()}
          </div>
        </div>

        <div className="header-controls">
          {/* Mode toggle */}
          <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
            <span style={{ fontSize: '11px', color: 'var(--text-dim)', marginRight: '2px' }}>Source:</span>
            <button
              className={`speed-btn ${currentMode === 'synthetic' ? 'active' : ''}`}
              onClick={async () => {
                if (currentMode === 'synthetic') return
                const { setMode } = await import('./api')
                const info = await setMode('synthetic')
                handleModeChange(info)
              }}
            >
              🔬 Synthetic
            </button>
            <button
              className={`speed-btn ${currentMode === 'tle' ? 'active' : ''}`}
              style={currentMode === 'tle' ? { borderColor: 'var(--green)', color: '#6ee7b7', background: 'rgba(16,185,129,0.2)' } : {}}
              onClick={async () => {
                if (currentMode === 'tle') return
                const { setMode } = await import('./api')
                const info = await setMode('tle', 200)
                handleModeChange(info)
              }}
            >
              🛰 Real TLE
            </button>
          </div>

          <button className="play-btn" onClick={() => setIsPlaying(p => !p)}>
            {isPlaying ? '⏸ Pause' : '▶ Play'}
          </button>
        </div>
      </header>

      {/* ── Canvas ── */}
      <main className="canvas-area">
        {loading && (
          <div className="loading-overlay">
            <div className="loading-spinner"></div>
            <div className="loading-text">Initializing constellation...</div>
          </div>
        )}

        <EarthScene
          state={state}
          activeRoute={activeRoute}
          selectedUser={selectedUser}
        />

        {/* Legend overlay */}
        <div className="canvas-overlay">
          <div className="canvas-badge">
            <div className="legend-dot active"></div> Active satellite
          </div>
          <div className="canvas-badge">
            <div className="legend-dot" style={{ background: '#fbbf24' }}></div> Route satellite
          </div>
          <div className="canvas-badge">
            <div className="legend-dot user"></div> User terminal
          </div>
          <div className="canvas-badge">
            <div className="legend-dot ground"></div> Ground station
          </div>
          {failedCount > 0 && (
            <div className="canvas-badge">
              <div className="legend-dot failed"></div> Failed ({failedCount})
            </div>
          )}
        </div>
      </main>

      {/* ── Sidebar ── */}
      <aside className="sidebar">
        <div className="sidebar-inner">
          <RouteCard
            selectedUser={selectedUser}
            onSelectUser={setSelectedUser}
            users={users}
            route={activeRoute}
          />

          <TimeControl
            elapsedS={elapsedS}
            onChangeElapsed={handleChangeElapsed}
            isPlaying={isPlaying}
            onTogglePlay={() => setIsPlaying(p => !p)}
            speed={speed}
            onSetSpeed={setSpeed}
          />

          <StatsCard stats={graphStats} elapsedS={elapsedS} />

          <FailureControl
            state={state}
            onAction={() => refresh()}
            activeRoutePath={activeRoute?.path ?? []}
          />
        </div>
      </aside>
    </div>
  )
}
