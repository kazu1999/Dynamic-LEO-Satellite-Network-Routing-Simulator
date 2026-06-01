"""
FastAPI application — LEO Network Routing Simulator API
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.simulation.engine import SimulationEngine

app = FastAPI(
    title="LEO Network Routing Simulator",
    description="Dynamic LEO satellite network routing API inspired by Starlink",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Singleton simulation engine (shared state)
_engine = SimulationEngine()


# ── Schemas ───────────────────────────────────────────────────────────────────

class StepRequest(BaseModel):
    elapsed_s: float


class FailureRequest(BaseModel):
    satellite_id: str


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "version": "0.1.0"}


@app.get("/api/simulation/state")
def get_state(elapsed_s: float = Query(default=0.0, ge=0.0)):
    """
    Get simulation state at elapsed_s seconds since epoch.
    Automatically propagates to the requested time.
    """
    _engine.step(elapsed_s)
    state = _engine.get_state()
    return state.to_dict()


@app.post("/api/simulation/step")
def step(req: StepRequest):
    """Advance simulation to elapsed_s."""
    _engine.step(req.elapsed_s)
    state = _engine.get_state()
    return state.to_dict()


@app.get("/api/route")
def get_route(
    user: str = Query(..., description="User terminal ID"),
    target: str = Query(..., description="Ground station ID or 'best'"),
):
    """
    Get optimal route from user terminal to ground station.
    Use target='best' to find the best available ground station.
    """
    state = _engine.get_state()

    if target == "best":
        route = state.routes.get(user)
        if route is None:
            raise HTTPException(status_code=404, detail=f"No route available for user '{user}'")
        return route
    else:
        result = _engine.get_route(user, target)
        if result is None:
            raise HTTPException(
                status_code=404,
                detail=f"No route from '{user}' to '{target}'",
            )
        return result.to_dict()


@app.post("/api/failure/satellite/{satellite_id}")
def fail_satellite(satellite_id: str):
    """Inject a satellite failure."""
    success = _engine.fail_satellite(satellite_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Satellite '{satellite_id}' not found")
    return {"satellite_id": satellite_id, "status": "failed"}


@app.post("/api/recover/satellite/{satellite_id}")
def recover_satellite(satellite_id: str):
    """Recover a failed satellite."""
    success = _engine.recover_satellite(satellite_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Satellite '{satellite_id}' not found")
    return {"satellite_id": satellite_id, "status": "active"}


@app.get("/api/satellites")
def list_satellites():
    """List all satellites with current status."""
    return {
        "satellites": [s.to_dict() for s in _engine.constellation.satellites],
        "count": len(_engine.constellation.satellites),
        "mode": _engine.mode,
    }


@app.get("/api/users")
def list_users():
    """List all user terminals."""
    return {"users": [u.to_dict() for u in _engine.users]}


@app.get("/api/ground-stations")
def list_ground_stations():
    """List all ground stations."""
    return {"ground_stations": [g.to_dict() for g in _engine.ground_stations]}


# ── Constellation mode ────────────────────────────────────────────────────────

class ModeRequest(BaseModel):
    mode: str           # "synthetic" or "tle"
    max_sats: int = 200


@app.get("/api/mode")
def get_mode():
    """Get current constellation mode."""
    return {
        "mode": _engine.mode,
        "satellite_count": len(_engine.constellation.satellites),
        "description": (
            "Real Starlink TLE data from CelesTrak"
            if _engine.mode == "tle"
            else "Synthetic Walker-Delta constellation"
        ),
    }


@app.post("/api/mode")
def set_mode(req: ModeRequest):
    """
    Switch constellation mode.

    - mode="synthetic" : 120 synthetic satellites (fast, always works)
    - mode="tle"       : Real Starlink data from CelesTrak (downloads TLE, ~2-3 sec)
    """
    if req.mode not in ("synthetic", "tle"):
        raise HTTPException(status_code=400, detail="mode must be 'synthetic' or 'tle'")

    result = _engine.switch_mode(req.mode, max_sats=req.max_sats)  # type: ignore[arg-type]
    return result


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "version": "0.1.0",
        "mode": _engine.mode,
        "satellites": len(_engine.constellation.satellites),
    }
