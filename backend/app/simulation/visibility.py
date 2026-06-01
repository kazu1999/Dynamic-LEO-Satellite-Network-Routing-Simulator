"""
Visibility computation: elevation angles, line-of-sight checks.
"""
from __future__ import annotations

import math

import numpy as np

from app.simulation.models import Satellite, GroundStation, UserTerminal

EARTH_RADIUS_KM = 6371.0
MIN_ELEVATION_DEG = 25.0  # minimum elevation for satellite visibility


def latlon_to_ecef(lat_deg: float, lon_deg: float, alt_km: float = 0.0) -> np.ndarray:
    """Convert geodetic lat/lon/alt to ECEF coordinates in km."""
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    r = EARTH_RADIUS_KM + alt_km

    x = r * math.cos(lat) * math.cos(lon)
    y = r * math.cos(lat) * math.sin(lon)
    z = r * math.sin(lat)

    return np.array([x, y, z])


def elevation_angle_deg(
    observer_ecef: np.ndarray,
    target_ecef: np.ndarray,
) -> float:
    """
    Compute elevation angle (degrees) from observer to target.
    Positive = above horizon, negative = below horizon.
    """
    # Vector from observer to target
    diff = target_ecef - observer_ecef
    dist = np.linalg.norm(diff)

    if dist < 1e-6:
        return 90.0

    # Nadir direction (pointing down from observer)
    obs_norm = np.linalg.norm(observer_ecef)
    if obs_norm < 1e-6:
        return 0.0

    up = observer_ecef / obs_norm  # unit vector pointing "up" from surface

    # Dot product of (target direction) with (up vector) gives sin(elevation)
    cos_angle = np.dot(diff / dist, up)
    elevation_rad = math.asin(max(-1.0, min(1.0, cos_angle)))

    return math.degrees(elevation_rad)


def distance_km(a: np.ndarray, b: np.ndarray) -> float:
    """Euclidean distance in km."""
    return float(np.linalg.norm(a - b))


def is_visible(
    observer_ecef: np.ndarray,
    sat: Satellite,
    min_elevation_deg: float = MIN_ELEVATION_DEG,
) -> bool:
    """Check if satellite is visible from observer with minimum elevation."""
    if not sat.is_active:
        return False
    elev = elevation_angle_deg(observer_ecef, sat.position_ecef)
    return elev >= min_elevation_deg


def has_los(pos_a: np.ndarray, pos_b: np.ndarray) -> bool:
    """
    Check line-of-sight between two points (no Earth occlusion).
    Uses the geometric condition: minimum distance from chord to Earth center > R_earth.
    """
    d = pos_b - pos_a
    length = np.linalg.norm(d)

    if length < 1e-6:
        return True

    # t_min: closest approach parameter
    t = -np.dot(pos_a, d) / (length ** 2)
    t = max(0.0, min(1.0, t))

    closest = pos_a + t * d
    min_dist = np.linalg.norm(closest)

    return min_dist >= EARTH_RADIUS_KM


def get_visible_satellites(
    observer_ecef: np.ndarray,
    satellites: list[Satellite],
    min_elevation_deg: float = MIN_ELEVATION_DEG,
) -> list[tuple[Satellite, float]]:
    """
    Return list of (satellite, elevation_deg) for all visible satellites.
    Sorted by elevation descending.
    """
    results = []
    for sat in satellites:
        if not sat.is_active:
            continue
        elev = elevation_angle_deg(observer_ecef, sat.position_ecef)
        if elev >= min_elevation_deg:
            results.append((sat, elev))

    results.sort(key=lambda x: x[1], reverse=True)
    return results
