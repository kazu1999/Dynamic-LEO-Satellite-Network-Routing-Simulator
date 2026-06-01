"""
CLI demonstration script — runs the simulation and prints routing results.
Shows: satellite positions, routing, failure injection, re-routing.
"""
from __future__ import annotations

import sys
import time

from app.simulation.engine import SimulationEngine


def separator(title: str) -> None:
    print(f"\n{'='*60}")
    print(f"  {title}")
    print("="*60)


def print_route(user_id: str, route_dict: dict | None) -> None:
    if route_dict is None:
        print(f"  {user_id}: ❌ No route available")
        return

    path = " → ".join(route_dict["path"])
    print(f"  {user_id}:")
    print(f"    Path:     {path}")
    print(f"    Latency:  {route_dict['latency_ms']:.1f} ms")
    print(f"    Hops:     {route_dict['hop_count']}")
    print(f"    Visible:  {len(route_dict['visible_satellites'])} satellites")


def main():
    print("\n🛰️  LEO Satellite Network Routing Simulator")
    print("   Inspired by Starlink — Dynamic LEO constellation\n")

    # ── Initialize ────────────────────────────────────────────────────────────
    separator("INIT: Building constellation (t=0)")
    t0 = time.time()
    engine = SimulationEngine()
    state = engine.get_state()
    elapsed = time.time() - t0

    stats = state.graph_stats
    print(f"  Satellites : {stats['active_satellites']}/{stats['total_satellites']} active")
    print(f"  Graph nodes: {stats['node_count']}")
    print(f"  Graph edges: {stats['edge_count']}")
    print(f"  Build time : {elapsed*1000:.1f} ms")

    # ── Initial routing ───────────────────────────────────────────────────────
    separator("ROUTING: t=0 (initial)")
    for uid in ["user_tokyo", "user_newyork", "user_london", "user_singapore"]:
        print_route(uid, state.routes.get(uid))

    # ── Advance 5 minutes ─────────────────────────────────────────────────────
    separator("ROUTING: t=5 minutes (satellites have moved)")
    engine.step(300)
    state = engine.get_state()
    for uid in ["user_tokyo", "user_newyork", "user_london", "user_singapore"]:
        print_route(uid, state.routes.get(uid))

    # ── Advance 30 minutes ────────────────────────────────────────────────────
    separator("ROUTING: t=30 minutes")
    engine.step(1800)
    state = engine.get_state()
    for uid in ["user_tokyo", "user_newyork", "user_london", "user_singapore"]:
        print_route(uid, state.routes.get(uid))

    # ── Failure injection ─────────────────────────────────────────────────────
    separator("FAILURE INJECTION: Finding Tokyo's route satellite")
    engine.step(0)  # reset to t=0
    state = engine.get_state()
    tokyo_route = state.routes.get("user_tokyo")

    if tokyo_route and len(tokyo_route["path"]) > 1:
        # Fail the first satellite in Tokyo's path
        first_sat = tokyo_route["path"][1]  # second element = first satellite
        print(f"  Tokyo path before failure:")
        print_route("user_tokyo", tokyo_route)

        print(f"\n  💥 Injecting failure: {first_sat}")
        engine.fail_satellite(first_sat)

        state = engine.get_state()
        new_route = state.routes.get("user_tokyo")
        print(f"\n  Tokyo path AFTER failure:")
        print_route("user_tokyo", new_route)

        # Compare latency
        if tokyo_route and new_route:
            delta = new_route["latency_ms"] - tokyo_route["latency_ms"]
            print(f"\n  Latency delta: +{delta:.1f} ms (rerouted successfully)")

        # ── Recovery ──────────────────────────────────────────────────────────
        separator(f"RECOVERY: Restoring {first_sat}")
        engine.recover_satellite(first_sat)
        state = engine.get_state()
        recovered_route = state.routes.get("user_tokyo")
        print(f"  Tokyo path after recovery:")
        print_route("user_tokyo", recovered_route)
    else:
        print("  No route found for Tokyo at t=0")

    separator("DONE ✅")
    print("  Backend API: run `uvicorn app.main:app --reload` in backend/")
    print("  Frontend:    coming next!\n")


if __name__ == "__main__":
    main()
