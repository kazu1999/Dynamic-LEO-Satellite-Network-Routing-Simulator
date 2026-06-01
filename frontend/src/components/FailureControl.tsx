import { useState } from 'react'
import { failSatellite, recoverSatellite } from '../api'
import type { SimulationState } from '../api'

interface FailureControlProps {
  state: SimulationState | null
  onAction: () => void
  activeRoutePath: string[]
}

interface LogEntry {
  time: string
  msg: string
  type: 'fail' | 'recover'
}

export default function FailureControl({ state, onAction, activeRoutePath }: FailureControlProps) {
  const [log, setLog] = useState<LogEntry[]>([])

  const addLog = (msg: string, type: 'fail' | 'recover') => {
    const now = new Date()
    const time = `${now.getHours().toString().padStart(2,'0')}:${now.getMinutes().toString().padStart(2,'0')}:${now.getSeconds().toString().padStart(2,'0')}`
    setLog(prev => [{ time, msg, type }, ...prev].slice(0, 8))
  }

  const handleFailRandom = async () => {
    if (!state) return
    const active = state.satellites.filter(s => s.status === 'active')
    if (active.length === 0) return
    const sat = active[Math.floor(Math.random() * active.length)]
    await failSatellite(sat.id)
    addLog(`💥 Failed ${sat.id}`, 'fail')
    onAction()
  }

  const handleFailRouteNode = async () => {
    if (!state || activeRoutePath.length < 2) return
    // Fail the first satellite in the active route
    const sat = activeRoutePath.find(n => n.startsWith('SAT-'))
    if (!sat) return
    await failSatellite(sat)
    addLog(`💥 Failed route node: ${sat}`, 'fail')
    onAction()
  }

  const handleRecoverAll = async () => {
    if (!state) return
    const failed = state.satellites.filter(s => s.status === 'failed')
    for (const sat of failed) {
      await recoverSatellite(sat.id)
    }
    addLog(`✅ Recovered ${failed.length} satellites`, 'recover')
    onAction()
  }

  const failedCount = state?.satellites.filter(s => s.status === 'failed').length ?? 0

  return (
    <div className="card">
      <div className="card-title">
        <span>⚡</span> Failure Injection
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <button className="failure-btn" onClick={handleFailRandom}>
          💥 Fail Random Satellite
        </button>
        <button className="failure-btn" onClick={handleFailRouteNode} disabled={activeRoutePath.length < 2}>
          🎯 Fail Active Route Node
        </button>
        {failedCount > 0 && (
          <button className="failure-btn recover-btn" onClick={handleRecoverAll}>
            ✅ Recover All ({failedCount} failed)
          </button>
        )}
      </div>

      {log.length > 0 && (
        <div className="failure-log">
          {log.map((entry, i) => (
            <div key={i} className={`failure-log-item ${entry.type === 'recover' ? 'recovered' : ''}`}>
              <span style={{ color: 'var(--text-dim)', marginRight: '6px' }}>{entry.time}</span>
              {entry.msg}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
