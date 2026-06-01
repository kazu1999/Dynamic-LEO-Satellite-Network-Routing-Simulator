import { useState } from 'react'
import { setMode } from '../api'
import type { ModeInfo } from '../api'

interface ModeCardProps {
  currentMode: 'synthetic' | 'tle'
  onModeChange: (info: ModeInfo) => void
}

export default function ModeCard({ currentMode, onModeChange }: ModeCardProps) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [maxSats, setMaxSats] = useState(200)

  const handleSwitch = async (mode: 'synthetic' | 'tle') => {
    if (mode === currentMode) return
    setLoading(true)
    setError(null)
    try {
      const info = await setMode(mode, maxSats)
      if (info.error) setError(info.error)
      else onModeChange(info)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <div className="card-title">
        <span>🌐</span> Constellation Source
      </div>

      <div style={{ display: 'flex', gap: '6px', marginBottom: '10px' }}>
        <button
          className={`user-btn ${currentMode === 'synthetic' ? 'active' : ''}`}
          style={{ flex: 1, textAlign: 'center' }}
          onClick={() => handleSwitch('synthetic')}
          disabled={loading}
        >
          🔬 Synthetic
        </button>
        <button
          className={`user-btn ${currentMode === 'tle' ? 'active' : ''}`}
          style={{ flex: 1, textAlign: 'center' }}
          onClick={() => handleSwitch('tle')}
          disabled={loading}
        >
          🛰 Real TLE
        </button>
      </div>

      {/* TLE options */}
      {currentMode !== 'tle' && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
          <span style={{ fontSize: '10px', color: 'var(--text-dim)', whiteSpace: 'nowrap' }}>Max sats:</span>
          <input
            type="range"
            className="time-slider"
            min={50}
            max={500}
            step={50}
            value={maxSats}
            onChange={e => setMaxSats(Number(e.target.value))}
            style={{ flex: 1 }}
          />
          <span style={{ fontSize: '11px', fontFamily: 'var(--font-mono)', color: 'var(--cyan)', minWidth: '30px' }}>
            {maxSats}
          </span>
        </div>
      )}

      {/* Status */}
      {loading && (
        <div style={{
          fontSize: '11px',
          color: 'var(--amber)',
          fontFamily: 'var(--font-mono)',
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
        }}>
          <span style={{ animation: 'spin 0.8s linear infinite', display: 'inline-block' }}>⟳</span>
          Downloading TLE from CelesTrak...
        </div>
      )}

      {error && (
        <div style={{
          fontSize: '10px',
          color: 'var(--red)',
          padding: '4px 8px',
          background: 'rgba(239,68,68,0.08)',
          borderRadius: '4px',
          borderLeft: '2px solid rgba(239,68,68,0.5)',
        }}>
          {error}
        </div>
      )}

      {/* Info */}
      <div style={{
        marginTop: '6px',
        fontSize: '10px',
        color: 'var(--text-dim)',
        fontFamily: 'var(--font-mono)',
        lineHeight: '1.5',
      }}>
        {currentMode === 'tle' ? (
          <>
            <div style={{ color: 'var(--green)' }}>✓ Real Starlink data</div>
            <div>Source: CelesTrak.org</div>
            <div>Cache: 1 hour TTL</div>
          </>
        ) : (
          <>
            <div>Walker-Delta pattern</div>
            <div>6 planes × 20 sats</div>
            <div>Alt: 550km, Inc: 53°</div>
          </>
        )}
      </div>
    </div>
  )
}
