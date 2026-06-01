"""
Dijkstra-based latency-aware routing over the dynamic LEO graph.
"""
from __future__ import annotations

import networkx as nx

from app.simulation.models import RouteResult, Link, LinkType
from app.simulation.visibility import get_visible_satellites


def compute_route(
    graph: nx.Graph,
    user_id: str,
    target_id: str,
    all_links: list[Link],
) -> RouteResult | None:
    """
    Compute the minimum-latency path from user_id to target_id using Dijkstra.

    Returns RouteResult or None if no path exists.
    """
    if user_id not in graph or target_id not in graph:
        return None

    try:
        path = nx.shortest_path(
            graph,
            source=user_id,
            target=target_id,
            weight="latency_ms",
        )
        total_latency = nx.shortest_path_length(
            graph,
            source=user_id,
            target=target_id,
            weight="latency_ms",
        )
    except nx.NetworkXNoPath:
        return None
    except nx.NodeNotFound:
        return None

    # Collect links on the actual path
    path_links: list[Link] = []
    for i in range(len(path) - 1):
        src, dst = path[i], path[i + 1]
        edge_data = graph.get_edge_data(src, dst)
        if edge_data:
            ltype = LinkType(edge_data.get("link_type", "sat_sat"))
            path_links.append(
                Link(
                    source=src,
                    target=dst,
                    distance_km=edge_data.get("distance_km", 0.0),
                    latency_ms=edge_data.get("latency_ms", 0.0),
                    link_type=ltype,
                )
            )

    # Visible satellites from this user
    visible_sats = [
        lk.target
        for lk in all_links
        if lk.source == user_id and lk.link_type == LinkType.USER_SAT
    ]

    return RouteResult(
        user_id=user_id,
        target_id=target_id,
        path=path,
        latency_ms=total_latency,
        hop_count=len(path) - 1,
        visible_satellites=visible_sats,
        links=path_links,
    )


def compute_all_routes(
    graph: nx.Graph,
    user_ids: list[str],
    ground_station_ids: list[str],
    all_links: list[Link],
) -> dict[str, RouteResult | None]:
    """
    Compute best route for each user to their nearest ground station.
    """
    results = {}
    for uid in user_ids:
        best: RouteResult | None = None
        for gid in ground_station_ids:
            route = compute_route(graph, uid, gid, all_links)
            if route is None:
                continue
            if best is None or route.latency_ms < best.latency_ms:
                best = route
        results[uid] = best
    return results
