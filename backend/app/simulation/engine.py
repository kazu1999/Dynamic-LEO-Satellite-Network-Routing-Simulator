"""
SimulationEngine: orchestrates constellation propagation, graph building, and routing.
This is the main entry point for the simulation logic.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

import networkx as nx
import numpy as np

from app.simulation.constellation import Constellation
from app.simulation.graph_builder import build_graph
from app.simulation.models import (
    GroundStation,
    Link,
    RouteResult,
    Satellite,
    UserTerminal,
)
from app.simulation.routing import compute_all_routes, compute_route
from app.simulation.visibility import latlon_to_ecef

ConstellationMode = Literal["synthetic", "tle"]

# ── Default fixtures ──────────────────────────────────────────────────────────

DEFAULT_USERS = [
    {"id": "user_tokyo",    "name": "Tokyo",     "lat": 35.6762,  "lon": 139.6503},
    {"id": "user_newyork",  "name": "New York",  "lat": 40.7128,  "lon": -74.0060},
    {"id": "user_london",   "name": "London",    "lat": 51.5072,  "lon": -0.1276},
    {"id": "user_singapore","name": "Singapore", "lat": 1.3521,   "lon": 103.8198},
]

DEFAULT_GROUND_STATIONS = [
    {"id": "gs_tokyo",    "name": "Tokyo GS",    "lat": 35.6762,  "lon": 139.6503},
    {"id": "gs_seattle",  "name": "Seattle GS",  "lat": 47.6062,  "lon": -122.3321},
    {"id": "gs_frankfurt","name": "Frankfurt GS","lat": 50.1109,  "lon": 8.6821},
    {"id": "gs_sydney",   "name": "Sydney GS",   "lat": -33.8688, "lon": 151.2093},
]


def _make_user_terminals(specs: list[dict]) -> list[UserTerminal]:
    return [
        UserTerminal(
            id=s["id"],
            name=s["name"],
            lat=s["lat"],
            lon=s["lon"],
            position_ecef=latlon_to_ecef(s["lat"], s["lon"]),
        )
        for s in specs
    ]


def _make_ground_stations(specs: list[dict]) -> list[GroundStation]:
    return [
        GroundStation(
            id=s["id"],
            name=s["name"],
            lat=s["lat"],
            lon=s["lon"],
            position_ecef=latlon_to_ecef(s["lat"], s["lon"]),
        )
        for s in specs
    ]


@dataclass
class SimulationState:
    elapsed_s: float
    satellites: list[dict]
    users: list[dict]
    ground_stations: list[dict]
    links: list[dict]
    routes: dict[str, dict | None]
    graph_stats: dict

    def to_dict(self) -> dict:
        return {
            "elapsed_s": self.elapsed_s,
            "satellites": self.satellites,
            "users": self.users,
            "ground_stations": self.ground_stations,
            "links": self.links,
            "routes": self.routes,
            "graph_stats": self.graph_stats,
        }


class SimulationEngine:
    """
    Main simulation engine.

    Lifecycle:
        engine = SimulationEngine()
        engine.step(elapsed_s=300)  # advance 5 minutes
        state = engine.get_state()
    """

    def __init__(
        self,
        user_specs: list[dict] | None = None,
        ground_station_specs: list[dict] | None = None,
        mode: ConstellationMode = "synthetic",
    ):
        self._mode: ConstellationMode = "synthetic"
        self.constellation: Constellation = Constellation()  # always start with synthetic
        self.users = _make_user_terminals(user_specs or DEFAULT_USERS)
        self.ground_stations = _make_ground_stations(
            ground_station_specs or DEFAULT_GROUND_STATIONS
        )
        self._elapsed_s: float = 0.0
        self._graph: nx.Graph | None = None
        self._links: list[Link] = []
        self._routes: dict[str, RouteResult | None] = {}

        # Run initial step
        self._compute(0.0)

        # Switch to TLE mode if requested
        if mode == "tle":
            self.switch_mode("tle")

    def step(self, elapsed_s: float) -> None:
        """Advance simulation to the given elapsed seconds since epoch."""
        self._elapsed_s = elapsed_s
        self._compute(elapsed_s)

    def switch_mode(self, mode: ConstellationMode, max_sats: int = 200) -> dict:
        """
        Switch between synthetic and TLE (real Starlink) constellation.
        Returns info dict with mode and satellite count.
        """
        if mode == "tle":
            try:
                from app.simulation.tle_fetcher import fetch_starlink_tles
                from app.simulation.tle_constellation import TLEConstellation
                print("[Engine] Switching to TLE mode — fetching Starlink TLEs...")
                entries = fetch_starlink_tles(max_sats=max_sats)
                self.constellation = TLEConstellation(entries)  # type: ignore[assignment]
                self._mode = "tle"
                self._elapsed_s = 0.0  # reset time (TLE epoch is now)
                self._compute(0.0)
                return {
                    "mode": "tle",
                    "satellite_count": len(self.constellation.satellites),
                    "source": "CelesTrak / real Starlink TLE",
                }
            except Exception as e:
                print(f"[Engine] TLE mode failed: {e} — staying in synthetic mode")
                return {"mode": "synthetic", "error": str(e)}
        else:
            print("[Engine] Switching to synthetic mode")
            self.constellation = Constellation()
            self._mode = "synthetic"
            self._elapsed_s = 0.0
            self._compute(0.0)
            return {
                "mode": "synthetic",
                "satellite_count": len(self.constellation.satellites),
                "source": "Walker-Delta synthetic constellation",
            }

    @property
    def mode(self) -> ConstellationMode:
        return self._mode

    def _compute(self, elapsed_s: float) -> None:
        """Propagate positions and recompute graph + routes."""
        self.constellation.propagate(elapsed_s)
        active = self.constellation.active_satellites

        self._graph, self._links = build_graph(
            satellites=active,
            ground_stations=self.ground_stations,
            user_terminals=self.users,
        )

        gs_ids = [gs.id for gs in self.ground_stations]
        user_ids = [ut.id for ut in self.users]
        self._routes = compute_all_routes(self._graph, user_ids, gs_ids, self._links)

    def get_state(self) -> SimulationState:
        """Return the current simulation state as a serializable snapshot."""
        sats = [s.to_dict() for s in self.constellation.satellites]
        users = [u.to_dict() for u in self.users]
        gs = [g.to_dict() for g in self.ground_stations]
        links = [lk.to_dict() for lk in self._links]
        routes = {
            uid: (r.to_dict() if r else None)
            for uid, r in self._routes.items()
        }

        graph_stats = {
            "node_count": self._graph.number_of_nodes() if self._graph else 0,
            "edge_count": self._graph.number_of_edges() if self._graph else 0,
            "active_satellites": len(self.constellation.active_satellites),
            "total_satellites": len(self.constellation.satellites),
        }

        return SimulationState(
            elapsed_s=self._elapsed_s,
            satellites=sats,
            users=users,
            ground_stations=gs,
            links=links,
            routes=routes,
            graph_stats=graph_stats,
        )

    def get_route(self, user_id: str, target_id: str) -> RouteResult | None:
        """Compute route from specific user to specific target on demand."""
        if self._graph is None:
            return None
        return compute_route(self._graph, user_id, target_id, self._links)

    def fail_satellite(self, sat_id: str) -> bool:
        result = self.constellation.fail_satellite(sat_id)
        if result:
            self._compute(self._elapsed_s)
        return result

    def recover_satellite(self, sat_id: str) -> bool:
        result = self.constellation.recover_satellite(sat_id)
        if result:
            self._compute(self._elapsed_s)
        return result

    @property
    def elapsed_s(self) -> float:
        return self._elapsed_s
