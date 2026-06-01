interface TimeControlProps {
  elapsedS: number
  onChangeElapsed: (s: number) => void
  isPlaying: boolean
  onTogglePlay: () => void
  speed: number
  onSetSpeed: (s: number) => void
}

function formatTime(s: number): string {
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = Math.floor(s % 60)
  return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`
}

const MAX_ELAPSED = 5400 // 90 minutes
const SPEEDS = [0.5, 1, 2, 5, 10, 30]

export default function TimeControl({
  elapsedS,
  onChangeElapsed,
  isPlaying,
  onTogglePlay,
  speed,
  onSetSpeed,
}: TimeControlProps) {
  const orbitalPct = ((elapsedS % 5640) / 5640 * 100).toFixed(0)

  return (
    <div className="card">
      <div className="card-title">
        <span>⏱</span> Simulation Time
      </div>

      <div className="time-display">
        <span className="time-value">T+ {formatTime(elapsedS)}</span>
        <span style={{ fontSize: '10px', color: 'var(--text-dim)' }}>
          ({(elapsedS / 60).toFixed(1)} min)
        </span>
      </div>

      <input
        type="range"
        className="time-slider"
        min={0}
        max={MAX_ELAPSED}
        step={10}
        value={Math.min(elapsedS, MAX_ELAPSED)}
        onChange={e => onChangeElapsed(Number(e.target.value))}
      />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <button className="play-btn" onClick={onTogglePlay}>
          {isPlaying ? '⏸ Pause' : '▶ Play'}
        </button>

        <div className="time-speed">
          {SPEEDS.map(s => (
            <button
              key={s}
              className={`speed-btn ${speed === s ? 'active' : ''}`}
              onClick={() => onSetSpeed(s)}
            >
              {s}×
            </button>
          ))}
        </div>
      </div>

      <div style={{
        marginTop: '8px',
        fontSize: '10px',
        color: 'var(--text-dim)',
        fontFamily: 'var(--font-mono)',
        display: 'flex',
        justifyContent: 'space-between'
      }}>
        <span>Orbital period: 94.5 min</span>
        <span>Orbit: {orbitalPct}%</span>
      </div>
    </div>
  )
}
