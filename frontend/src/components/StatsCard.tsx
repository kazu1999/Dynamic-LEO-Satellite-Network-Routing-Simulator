import type { GraphStats } from '../api'

interface StatsCardProps {
  stats: GraphStats | null
  elapsedS: number
}

export default function StatsCard({ stats, elapsedS }: StatsCardProps) {
  const failedCount = stats ? stats.total_satellites - stats.active_satellites : 0

  return (
    <div className="card">
      <div className="card-title">
        <span>📊</span> Network Stats
      </div>

      <div className="stat-grid">
        <div className="stat-item">
          <div className="stat-item-value">{stats?.active_satellites ?? '—'}</div>
          <div className="stat-item-label">Active sats</div>
        </div>
        <div className="stat-item">
          <div className="stat-item-value" style={{ color: failedCount > 0 ? 'var(--red)' : 'var(--green)' }}>
            {failedCount}
          </div>
          <div className="stat-item-label">Failed sats</div>
        </div>
        <div className="stat-item">
          <div className="stat-item-value" style={{ color: 'var(--accent-glow)' }}>
            {stats?.edge_count ?? '—'}
          </div>
          <div className="stat-item-label">Active links</div>
        </div>
        <div className="stat-item">
          <div className="stat-item-value" style={{ color: 'var(--amber)' }}>
            {stats?.node_count ?? '—'}
          </div>
          <div className="stat-item-label">Graph nodes</div>
        </div>
      </div>

      <div style={{
        marginTop: '8px',
        padding: '6px 8px',
        background: 'var(--bg-deep)',
        borderRadius: 'var(--radius-sm)',
        fontSize: '10px',
        fontFamily: 'var(--font-mono)',
        color: 'var(--text-dim)',
        lineHeight: '1.6'
      }}>
        <div>Altitude: 550 km</div>
        <div>Inclination: 53°</div>
        <div>Planes: 6 × 20 sats</div>
        <div>ISL range: 2,500 km</div>
        <div>Min elevation: 25°</div>
      </div>
    </div>
  )
}
