"""
Synthetic LEO constellation generator.

Generates a Starlink-inspired constellation using circular Walker-Delta orbits.
- 6 orbital planes
- 20 satellites per plane
- Altitude: 550 km
- Inclination: 53 degrees (matches Starlink shell 1)
"""
from __future__ import annotations

import math
from typing import List

import numpy as np

from app.simulation.models import Satellite, SatelliteStatus

# Constants
EARTH_RADIUS_KM = 6371.0
ALTITUDE_KM = 550.0
ORBIT_RADIUS_KM = EARTH_RADIUS_KM + ALTITUDE_KM  # 6921 km
INCLINATION_DEG = 53.0
NUM_PLANES = 6
SATS_PER_PLANE = 20
TOTAL_SATS = NUM_PLANES * SATS_PER_PLANE

# Orbital mechanics
GM = 398600.4418  # km^3/s^2 (Earth's gravitational parameter)
ORBITAL_PERIOD_S = 2 * math.pi * math.sqrt(ORBIT_RADIUS_KM**3 / GM)
ANGULAR_VELOCITY_RAD_S = 2 * math.pi / ORBITAL_PERIOD_S  # rad/s

print_info = lambda msg: None  # suppress by default


def ecef_from_keplerian(
    r: float,
    inc_rad: float,
    raan_rad: float,
    theta_rad: float,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Convert orbital elements to ECEF position and velocity.

    Args:
        r: orbital radius in km
        inc_rad: inclination in radians
        raan_rad: right ascension of ascending node in radians
        theta_rad: true anomaly (current angle in orbit) in radians

    Returns:
        (position_km, velocity_km_s) as numpy arrays
    """
    # Position in orbital plane (perifocal frame)
    x_orb = r * math.cos(theta_rad)
    y_orb = r * math.sin(theta_rad)

    # Velocity in orbital plane (circular orbit)
    v = math.sqrt(GM / r)
    vx_orb = -v * math.sin(theta_rad)
    vy_orb = v * math.cos(theta_rad)

    # Rotation matrices: RAAN (z), inclination (x), argument of latitude (already in theta)
    cos_raan, sin_raan = math.cos(raan_rad), math.sin(raan_rad)
    cos_inc, sin_inc = math.cos(inc_rad), math.sin(inc_rad)

    # Rotation matrix from orbital to ECI (Earth-Centered Inertial)
    # R = Rz(-RAAN) * Rx(-inc)
    R = np.array([
        [cos_raan, -sin_raan * cos_inc,  sin_raan * sin_inc],
        [sin_raan,  cos_raan * cos_inc, -cos_raan * sin_inc],
        [0,         sin_inc,             cos_inc],
    ])

    pos_orb = np.array([x_orb, y_orb, 0.0])
    vel_orb = np.array([vx_orb, vy_orb, 0.0])

    position = R @ pos_orb
    velocity = R @ vel_orb

    return position, velocity


def propagate_satellite(
    sat: Satellite,
    initial_theta_rad: float,
    raan_rad: float,
    inc_rad: float,
    elapsed_s: float,
) -> None:
    """
    Update satellite position for a given elapsed time (circular orbit propagation).
    Modifies sat.position_ecef and sat.velocity_ecef in place.
    """
    # Earth rotation for ECEF (GAST approximation)
    EARTH_ROT_RATE = 7.2921150e-5  # rad/s

    theta = initial_theta_rad + ANGULAR_VELOCITY_RAD_S * elapsed_s
    earth_angle = EARTH_ROT_RATE * elapsed_s

    # ECI position
    pos_eci, vel_eci = ecef_from_keplerian(ORBIT_RADIUS_KM, inc_rad, raan_rad, theta)

    # Rotate ECI -> ECEF
    cos_e, sin_e = math.cos(earth_angle), math.sin(earth_angle)
    R_eci_ecef = np.array([
        [cos_e,  sin_e, 0],
        [-sin_e, cos_e, 0],
        [0,      0,     1],
    ])

    sat.position_ecef = R_eci_ecef @ pos_eci
    sat.velocity_ecef = R_eci_ecef @ vel_eci


class Constellation:
    """
    Manages a synthetic LEO satellite constellation.
    Uses Walker-Delta pattern (similar to Starlink Shell 1).
    """

    def __init__(
        self,
        num_planes: int = NUM_PLANES,
        sats_per_plane: int = SATS_PER_PLANE,
        altitude_km: float = ALTITUDE_KM,
        inclination_deg: float = INCLINATION_DEG,
    ):
        self.num_planes = num_planes
        self.sats_per_plane = sats_per_plane
        self.altitude_km = altitude_km
        self.inclination_deg = inclination_deg
        self.inclination_rad = math.radians(inclination_deg)
        self.orbit_radius_km = EARTH_RADIUS_KM + altitude_km

        # Initial orbital elements for each satellite
        self._initial_raan: list[float] = []
        self._initial_theta: list[float] = []
        self._plane_index: list[int] = []
        self._sat_index: list[int] = []

        self.satellites: list[Satellite] = []
        self._build()

    def _build(self) -> None:
        """Initialize the constellation at t=0."""
        sat_id = 0
        for plane in range(self.num_planes):
            raan = 2 * math.pi * plane / self.num_planes
            # Phasing offset between planes (Walker-Delta pattern)
            phasing_offset = 2 * math.pi * plane / (self.num_planes * self.sats_per_plane)

            for idx in range(self.sats_per_plane):
                theta_0 = 2 * math.pi * idx / self.sats_per_plane + phasing_offset

                pos, vel = ecef_from_keplerian(
                    self.orbit_radius_km, self.inclination_rad, raan, theta_0
                )

                sat = Satellite(
                    id=f"SAT-{sat_id:03d}",
                    orbit_plane=plane,
                    sat_index=idx,
                    position_ecef=pos,
                    velocity_ecef=vel,
                    status=SatelliteStatus.ACTIVE,
                )

                self._initial_raan.append(raan)
                self._initial_theta.append(theta_0)
                self._plane_index.append(plane)
                self._sat_index.append(idx)
                self.satellites.append(sat)
                sat_id += 1

    def propagate(self, elapsed_s: float) -> None:
        """Update all satellite positions for elapsed time since t=0."""
        for i, sat in enumerate(self.satellites):
            propagate_satellite(
                sat,
                self._initial_theta[i],
                self._initial_raan[i],
                self.inclination_rad,
                elapsed_s,
            )

    @property
    def active_satellites(self) -> list[Satellite]:
        return [s for s in self.satellites if s.is_active]

    def fail_satellite(self, sat_id: str) -> bool:
        for sat in self.satellites:
            if sat.id == sat_id:
                sat.status = SatelliteStatus.FAILED
                return True
        return False

    def recover_satellite(self, sat_id: str) -> bool:
        for sat in self.satellites:
            if sat.id == sat_id:
                sat.status = SatelliteStatus.ACTIVE
                return True
        return False
