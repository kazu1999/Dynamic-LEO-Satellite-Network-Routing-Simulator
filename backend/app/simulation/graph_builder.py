"""
Dynamic graph builder for the LEO network.
Constructs a weighted NetworkX graph at each simulation timestep.
"""
from __future__ import annotations

import networkx as nx
import numpy as np

from app.simulation.models import (
    Satellite,
    GroundStation,
    UserTerminal,
    Link,
    LinkType,
)
from app.simulation.visibility import (
    elevation_angle_deg,
    distance_km,
    is_visible,
    has_los,
    MIN_ELEVATION_DEG,
)

# Physics constants
PROPAGATION_SPEED_KM_S = 299_792.0  # speed of light in vacuum
PROCESSING_DELAY_MS = 2.0           # per-hop processing delay
MAX_ISL_DISTANCE_KM = 2_500.0       # max inter-satellite link distance


def propagation_latency_ms(dist_km: float) -> float:
    """Convert distance to one-way propagation latency in milliseconds."""
    return dist_km / PROPAGATION_SPEED_KM_S * 1000.0


def link_latency_ms(dist_km: float, link_type: LinkType) -> float:
    """
    Total link latency including propagation + processing.
    ISL uses near-vacuum light speed.
    User/ground links include processing overhead.
    """
    prop = propagation_latency_ms(dist_km)
    if link_type == LinkType.SAT_SAT:
        return prop  # laser ISL: minimal processing
    return prop + PROCESSING_DELAY_MS


def build_graph(
    satellites: list[Satellite],
    ground_stations: list[GroundStation],
    user_terminals: list[UserTerminal],
    max_isl_km: float = MAX_ISL_DISTANCE_KM,
    min_elevation_deg: float = MIN_ELEVATION_DEG,
) -> tuple[nx.Graph, list[Link]]:
    """
    Build weighted graph for one simulation timestep.

    Nodes: all user terminals, satellites, ground stations
    Edges:
      - user_terminal <-> visible satellite  (user_sat link)
      - satellite <-> satellite              (sat_sat ISL, if within range + LOS)
      - satellite <-> ground_station         (sat_ground, if visible)

    Edge weight = latency_ms

    Returns (graph, list_of_links)
    """
    G = nx.Graph()
    links: list[Link] = []

    # Add all nodes
    for ut in user_terminals:
        G.add_node(ut.id, kind="user", obj=ut)

    for sat in satellites:
        G.add_node(sat.id, kind="satellite", obj=sat)

    for gs in ground_stations:
        G.add_node(gs.id, kind="ground", obj=gs)

    # ── User Terminal → Satellite edges ──────────────────────────────────────
    for ut in user_terminals:
        for sat in satellites:
            if not sat.is_active:
                continue
            elev = elevation_angle_deg(ut.position_ecef, sat.position_ecef)
            if elev >= min_elevation_deg:
                dist = distance_km(ut.position_ecef, sat.position_ecef)
                lat = link_latency_ms(dist, LinkType.USER_SAT)
                G.add_edge(
                    ut.id,
                    sat.id,
                    latency_ms=lat,
                    distance_km=dist,
                    link_type=LinkType.USER_SAT.value,
                    elevation_deg=round(elev, 2),
                )
                links.append(Link(ut.id, sat.id, dist, lat, LinkType.USER_SAT))

    # ── Satellite → Satellite ISL edges ──────────────────────────────────────
    active_sats = [s for s in satellites if s.is_active]
    n = len(active_sats)
    for i in range(n):
        for j in range(i + 1, n):
            a = active_sats[i]
            b = active_sats[j]
            dist = distance_km(a.position_ecef, b.position_ecef)
            if dist <= max_isl_km and has_los(a.position_ecef, b.position_ecef):
                lat = link_latency_ms(dist, LinkType.SAT_SAT)
                G.add_edge(
                    a.id,
                    b.id,
                    latency_ms=lat,
                    distance_km=dist,
                    link_type=LinkType.SAT_SAT.value,
                )
                links.append(Link(a.id, b.id, dist, lat, LinkType.SAT_SAT))

    # ── Satellite → Ground Station edges ─────────────────────────────────────
    for gs in ground_stations:
        for sat in active_sats:
            elev = elevation_angle_deg(gs.position_ecef, sat.position_ecef)
            if elev >= min_elevation_deg:
                dist = distance_km(gs.position_ecef, sat.position_ecef)
                lat = link_latency_ms(dist, LinkType.SAT_GROUND)
                G.add_edge(
                    sat.id,
                    gs.id,
                    latency_ms=lat,
                    distance_km=dist,
                    link_type=LinkType.SAT_GROUND.value,
                    elevation_deg=round(elev, 2),
                )
                links.append(Link(sat.id, gs.id, dist, lat, LinkType.SAT_GROUND))

    return G, links
