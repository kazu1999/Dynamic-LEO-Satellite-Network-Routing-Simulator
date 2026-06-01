"""
Satellite dataclasses and type definitions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import numpy as np


class SatelliteStatus(str, Enum):
    ACTIVE = "active"
    FAILED = "failed"
    DEORBITING = "deorbiting"


class LinkType(str, Enum):
    USER_SAT = "user_sat"
    SAT_SAT = "sat_sat"
    SAT_GROUND = "sat_ground"


@dataclass
class Satellite:
    id: str
    orbit_plane: int
    sat_index: int  # index within orbit plane
    position_ecef: np.ndarray  # x, y, z in km (ECEF frame)
    velocity_ecef: np.ndarray  # km/s
    status: SatelliteStatus = SatelliteStatus.ACTIVE
    generation: str = "synthetic"

    @property
    def is_active(self) -> bool:
        return self.status == SatelliteStatus.ACTIVE

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "orbit_plane": self.orbit_plane,
            "sat_index": self.sat_index,
            "x_km": float(self.position_ecef[0]),
            "y_km": float(self.position_ecef[1]),
            "z_km": float(self.position_ecef[2]),
            "status": self.status.value,
            "generation": self.generation,
        }


@dataclass
class GroundStation:
    id: str
    name: str
    lat: float
    lon: float
    position_ecef: np.ndarray  # km

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "lat": self.lat,
            "lon": self.lon,
            "x_km": float(self.position_ecef[0]),
            "y_km": float(self.position_ecef[1]),
            "z_km": float(self.position_ecef[2]),
        }


@dataclass
class UserTerminal:
    id: str
    name: str
    lat: float
    lon: float
    position_ecef: np.ndarray  # km

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "lat": self.lat,
            "lon": self.lon,
            "x_km": float(self.position_ecef[0]),
            "y_km": float(self.position_ecef[1]),
            "z_km": float(self.position_ecef[2]),
        }


@dataclass
class Link:
    source: str
    target: str
    distance_km: float
    latency_ms: float
    link_type: LinkType

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "target": self.target,
            "distance_km": round(self.distance_km, 2),
            "latency_ms": round(self.latency_ms, 3),
            "link_type": self.link_type.value,
        }


@dataclass
class RouteResult:
    user_id: str
    target_id: str
    path: list[str]
    latency_ms: float
    hop_count: int
    visible_satellites: list[str]
    links: list[Link] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "target_id": self.target_id,
            "path": self.path,
            "latency_ms": round(self.latency_ms, 2),
            "hop_count": self.hop_count,
            "visible_satellites": self.visible_satellites,
            "links": [lk.to_dict() for lk in self.links],
        }
