"""
TLE-based constellation using SGP4 propagation.

Converts TLE orbital elements → real satellite positions via sgp4.
Output is ECEF (Earth-Centered Earth-Fixed) in km, same format as
the synthetic Constellation class so they're interchangeable.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone, timedelta

import numpy as np
from sgp4.api import Satrec, jday

from app.simulation.models import Satellite, SatelliteStatus
from app.simulation.tle_fetcher import TLEEntry


# Reference epoch: we treat "elapsed_s" as seconds since this moment.
# Using the time of startup keeps TLE propagation physically meaningful.
def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _datetime_to_jd(dt: datetime) -> tuple[float, float]:
    """Convert datetime to Julian date (jd, fraction) for sgp4."""
    return jday(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second + dt.microsecond / 1e6)


def _gst_rad(jd: float, fr: float) -> float:
    """
    Approximate Greenwich Sidereal Time in radians.
    Accurate enough for visualization (error < 0.1°).
    """
    jd_ut1 = jd + fr
    theta_deg = 280.46061837 + 360.98564736629 * (jd_ut1 - 2451545.0)
    return math.radians(theta_deg % 360.0)


def _teme_to_ecef(pos_teme_km: np.ndarray, gst: float) -> np.ndarray:
    """
    Rotate TEME (True Equator Mean Equinox) position to ECEF.
    Simple z-axis rotation by Greenwich Sidereal Time.
    """
    cos_g = math.cos(gst)
    sin_g = math.sin(gst)
    R = np.array([
        [ cos_g, sin_g, 0],
        [-sin_g, cos_g, 0],
        [0,      0,     1],
    ])
    return R @ pos_teme_km


class TLEConstellation:
    """
    Real Starlink constellation driven by TLE data + SGP4 propagation.
    Drop-in replacement for the synthetic Constellation class.
    """

    def __init__(self, tle_entries: list[TLEEntry], epoch: datetime | None = None):
        self._epoch = epoch or _utcnow()
        self._satrecs: list[Satrec] = []
        self._names: list[str] = []
        self.satellites: list[Satellite] = []

        self._init_satellites(tle_entries)
        self.propagate(0.0)  # initialize positions

    def _init_satellites(self, entries: list[TLEEntry]) -> None:
        sat_id = 0
        for entry in entries:
            try:
                satrec = Satrec.twoline2rv(entry.line1, entry.line2)
                # Quick sanity check: propagate at epoch (should not error)
                jd0, fr0 = _datetime_to_jd(self._epoch)
                e, pos, vel = satrec.sgp4(jd0, fr0)
                if e != 0 or pos is None or any(math.isnan(v) for v in pos):
                    continue  # skip bad TLEs

                sat = Satellite(
                    id=f"SAT-{sat_id:03d}",
                    orbit_plane=sat_id // 20,
                    sat_index=sat_id % 20,
                    position_ecef=np.array(pos, dtype=float),
                    velocity_ecef=np.array(vel, dtype=float),
                    status=SatelliteStatus.ACTIVE,
                    generation="starlink-tle",
                )
                sat._tle_name = entry.name  # type: ignore[attr-defined]

                self._satrecs.append(satrec)
                self._names.append(entry.name)
                self.satellites.append(sat)
                sat_id += 1

            except Exception:
                continue  # skip malformed TLEs

        print(f"[TLEConstellation] Loaded {len(self.satellites)} satellites")

    def propagate(self, elapsed_s: float) -> None:
        """Update all satellite positions for elapsed_s since epoch."""
        dt = self._epoch + timedelta(seconds=elapsed_s)
        jd, fr = _datetime_to_jd(dt)
        gst = _gst_rad(jd, fr)

        for i, (sat, satrec) in enumerate(zip(self.satellites, self._satrecs)):
            if sat.status == SatelliteStatus.FAILED:
                continue
            try:
                e, pos_teme, vel_teme = satrec.sgp4(jd, fr)
                if e != 0 or pos_teme is None:
                    continue
                pos_arr = np.array(pos_teme, dtype=float)
                vel_arr = np.array(vel_teme, dtype=float)
                if any(math.isnan(v) for v in pos_arr):
                    continue
                sat.position_ecef = _teme_to_ecef(pos_arr, gst)
                sat.velocity_ecef = _teme_to_ecef(vel_arr, gst)
            except Exception:
                continue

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
