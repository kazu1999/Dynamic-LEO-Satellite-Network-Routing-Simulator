# Dynamic LEO Satellite Network Routing Simulator

> A real-time simulation of a low Earth orbit satellite network inspired by Starlink.
> The project models moving satellites as a **dynamic weighted graph** and computes
> low-latency routes between user terminals and ground stations using inter-satellite links.

![Python](https://img.shields.io/badge/Python-3.11+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green) ![React](https://img.shields.io/badge/React-18-cyan) ![Three.js](https://img.shields.io/badge/Three.js-r165-orange) ![NetworkX](https://img.shields.io/badge/NetworkX-3.3-purple)

---

## Why this project

Unlike terrestrial networks, LEO satellite networks are **dynamic graphs where the routers themselves move at orbital velocity (~7.5 km/s)**. This creates a topology where routes, link visibility, and latency change continuously.

```
LEO Satellite Network = Time-varying weighted graph

  Satellite   = Node (moving at 7.5 km/s)
  User / GS   = Node (fixed)
  ISL / link  = Edge
  Latency      = Edge weight
  Routing      = Shortest path (Dijkstra)
  Handover     = Graph recomputation per timestep
```

This is the same class of problem as low-latency, high-reliability financial systems — the state of the graph (market / satellite positions) changes continuously, and optimal decisions must be recomputed in real time.

---

## Features

| Feature | Status |
|---|---|
| Synthetic LEO constellation (Walker-Delta) | ✅ |
| Orbital mechanics (ECI → ECEF propagation) | ✅ |
| Elevation angle & line-of-sight visibility | ✅ |
| Inter-satellite laser link (ISL) simulation | ✅ |
| Latency-aware Dijkstra routing | ✅ |
| Satellite & ground station failure injection | ✅ |
| Automatic rerouting on failure | ✅ |
| Real-time 3D visualization (Three.js) | ✅ |
| FastAPI REST backend | ✅ |
| TLE / Skyfield integration | 🔜 |
| AI anomaly detection | 🔜 |

---

## Architecture

```
Frontend (React + Three.js)
    ↑ REST / WebSocket
    ↓
Backend (FastAPI)
    ↓
Simulation Engine (Python / NumPy / NetworkX)
    ↓
Data (synthetic constellation / TLE configs)
```

### Simulation loop (per timestep)

```python
for each timestep:
    1. propagate satellite positions      # circular orbit, ECI → ECEF
    2. compute user-satellite visibility  # elevation angle > 25°
    3. compute satellite-ground visibility
    4. compute satellite-satellite links  # ISL, distance < 2,500 km + LOS
    5. build weighted graph               # NetworkX
    6. compute shortest path (Dijkstra)  # weight = latency_ms
    7. return route + latency
```

### Constellation parameters

| Parameter | Value |
|---|---|
| Altitude | 550 km |
| Inclination | 53° (Starlink Shell 1) |
| Orbital planes | 6 |
| Satellites per plane | 20 |
| Total satellites | 120 |
| ISL max range | 2,500 km |
| Min elevation | 25° |
| Orbital period | ~94.5 min |

---

## Tech Stack

- **Simulation**: Python, NumPy, NetworkX, SciPy
- **Backend API**: FastAPI, Uvicorn
- **Orbital mechanics**: Custom Walker-Delta implementation (Skyfield/SGP4 planned)
- **Frontend**: React 18, TypeScript, Vite
- **3D visualization**: Three.js, React Three Fiber, Drei
- **Containerization**: Docker (planned)

---

## Getting Started

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Run demo (CLI)
python demo.py

# Start API server
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

### API Endpoints

```
GET  /api/simulation/state?elapsed_s=300  # Simulation state at t=300s
GET  /api/route?user=user_tokyo&target=best  # Optimal route
POST /api/failure/satellite/{id}          # Inject failure
POST /api/recover/satellite/{id}          # Recover satellite
GET  /api/satellites                      # List all satellites
GET  /api/users                           # List user terminals
GET  /api/ground-stations                 # List ground stations
```

### Example API response

```json
{
  "user_id": "user_tokyo",
  "target_id": "gs_seattle",
  "path": ["user_tokyo", "SAT-012", "SAT-048", "SAT-051", "gs_seattle"],
  "latency_ms": 31.4,
  "hop_count": 4,
  "visible_satellites": ["SAT-012", "SAT-018", "SAT-044"]
}
```

---

## Project Structure

```
leo-network-simulator/
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI app
│   │   └── simulation/
│   │       ├── models.py             # Dataclasses
│   │       ├── constellation.py      # Walker-Delta orbit generator
│   │       ├── visibility.py         # Elevation angle, LOS checks
│   │       ├── graph_builder.py      # Dynamic NetworkX graph
│   │       ├── routing.py            # Dijkstra routing
│   │       └── engine.py             # Simulation orchestrator
│   ├── demo.py                       # CLI demonstration
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── App.tsx                   # Main app
│       ├── api.ts                    # API client
│       └── components/
│           ├── EarthScene.tsx        # 3D Earth + satellites (R3F)
│           ├── RouteCard.tsx         # Route display
│           ├── TimeControl.tsx       # Time slider
│           ├── FailureControl.tsx    # Failure injection
│           └── StatsCard.tsx         # Network stats
└── README.md
```

---

## Demo output (CLI)

```
🛰️  LEO Satellite Network Routing Simulator

INIT: Building constellation (t=0)
  Satellites : 120/120 active
  Graph nodes: 128
  Graph edges: 277
  Build time : 18.5 ms

ROUTING: t=0 (initial)
  user_tokyo:
    Path:     user_tokyo → SAT-007 → gs_tokyo
    Latency:  9.1 ms  |  Hops: 2  |  Visible: 2 satellites

  user_newyork:
    Path:     user_newyork → SAT-083 → SAT-065 → SAT-064 → SAT-046 → gs_seattle
    Latency:  24.1 ms  |  Hops: 5  |  Visible: 1 satellites

FAILURE INJECTION: SAT-007
  Tokyo path AFTER failure:
    Path:     user_tokyo → SAT-042 → gs_tokyo
    Latency:  11.2 ms  |  Latency delta: +2.1 ms (rerouted ✅)

RECOVERY: Restoring SAT-007
  Restored original route (9.1 ms)
```

---

## Roadmap

- [ ] TLE + Skyfield integration (real Starlink positions)
- [ ] Multi-user concurrent routing
- [ ] Bandwidth constraints & congestion model
- [ ] AI anomaly detection (Isolation Forest / z-score)
- [ ] Docker Compose deployment
- [ ] WebSocket real-time push (replace polling)
- [ ] CI/CD pipeline

---

*Built as a portfolio project demonstrating dynamic graph optimization, low-latency routing, and resilient distributed system design.*
