import type { RouteData } from '../api'

interface RouteCardProps {
  selectedUser: string
  onSelectUser: (id: string) => void
  users: Array<{ id: string; name: string }>
  route: RouteData | null
}

function getNodeKind(nodeId: string): 'user' | 'sat' | 'ground' {
  if (nodeId.startsWith('user_')) return 'user'
  if (nodeId.startsWith('SAT-')) return 'sat'
  return 'ground'
}

function nodeLabel(nodeId: string): string {
  if (nodeId.startsWith('user_')) return nodeId.replace('user_', '').toUpperCase()
  if (nodeId.startsWith('gs_')) return nodeId.replace('gs_', '').toUpperCase() + ' GS'
  return nodeId
}

function latencyColor(ms: number): string {
  if (ms < 20) return 'good'
  if (ms < 50) return 'medium'
  return 'poor'
}

export default function RouteCard({ selectedUser, onSelectUser, users, route }: RouteCardProps) {
  return (
    <div className="card route-card">
      <div className="card-title">
        <span>🛰</span> Active Route
      </div>

      {/* User selector */}
      <div className="route-user-select">
        {users.map(u => (
          <button
            key={u.id}
            className={`user-btn ${selectedUser === u.id ? 'active' : ''}`}
            onClick={() => onSelectUser(u.id)}
          >
            {u.name}
          </button>
        ))}
      </div>

      {route ? (
        <>
          {/* Path visualization */}
          <div className="route-path">
            {route.path.map((node, i) => {
              const kind = getNodeKind(node)
              const link = route.links[i]
              return (
                <div key={node} className="route-hop">
                  <span className={`hop-node ${kind}`}>{nodeLabel(node)}</span>
                  {link && (
                    <>
                      <span className="arrow">→</span>
                      <span className="hop-latency">+{link.latency_ms.toFixed(1)}ms</span>
                    </>
                  )}
                </div>
              )
            })}
          </div>

          {/* Metrics */}
          <div className="route-metrics">
            <div className="metric-item">
              <div className={`metric-value ${latencyColor(route.latency_ms)}`}>
                {route.latency_ms.toFixed(1)}
              </div>
              <div className="metric-label">ms latency</div>
            </div>
            <div className="metric-item">
              <div className="metric-value">{route.hop_count}</div>
              <div className="metric-label">hops</div>
            </div>
            <div className="metric-item">
              <div className="metric-value" style={{ color: 'var(--purple)' }}>
                {route.visible_satellites.length}
              </div>
              <div className="metric-label">visible sats</div>
            </div>
            <div className="metric-item">
              <div className="metric-value" style={{ color: 'var(--green)', fontSize: '12px' }}>
                {route.target_id.replace('gs_', '').toUpperCase()}
              </div>
              <div className="metric-label">gateway</div>
            </div>
          </div>
        </>
      ) : (
        <div className="no-route">
          <div className="no-route-icon">📡</div>
          <div>No route available</div>
          <div style={{ fontSize: '10px', marginTop: '4px', color: 'var(--text-dim)' }}>
            No visible satellites for this user
          </div>
        </div>
      )}
    </div>
  )
}
