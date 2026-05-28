"""
backend/main.py — FastAPI Server for A* Pathfinding Web App
=============================================================
Exposes POST /api/run endpoint that generates a map, runs selected
heuristics, and returns paths, stats, animation frames, and a summary.
"""

import random
import sys
import os
import math
from typing import List
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Ensure local modules are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from map_generator import MapGenerator
from astar_engine import AStarEngine
from heuristics import (
    euclidean_heuristic, manhattan_heuristic, chebyshev_heuristic,
    zero_heuristic, weighted_euclidean_heuristic,
    LandmarkHeuristic, MLHeuristic, AdaptiveHeuristic,
)

# ── App Setup ──────────────────────────────────────────────
app = FastAPI(title="A* Pathfinding API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Heuristic name → key mapping ───────────────────────────
HEURISTIC_KEYS = {
    "euclidean": "Euclidean",
    "manhattan": "Manhattan",
    "chebyshev": "Chebyshev",
    "zero": "Zero (UCS)",
    "weighted": "Weighted Euclidean",
    "landmark": "Landmark (ALT)",
    "ml_learned": "ML-Learned",
    "adaptive": "Adaptive",
}

# ── Map type configs ───────────────────────────────────────
MAP_CONFIGS = {
    "urban":    {"grid_size": 100, "K_neighbors": 6, "cost_range": (1.0, 1.5)},
    "suburban": {"grid_size": 200, "K_neighbors": 4, "cost_range": (1.0, 2.0)},
    "rural":    {"grid_size": 400, "K_neighbors": 2, "cost_range": (1.5, 3.0)},
}

# ── Request / Response Models ──────────────────────────────
class RunRequest(BaseModel):
    num_cities: int = 100
    heuristics: List[str] = ["euclidean"]
    map_type: str = "urban"
    distance_category: str = "random"

class RunResponse(BaseModel):
    map_nodes: List[List[float]]
    map_edges: List[List[float]]
    start: int
    goal: int
    results: List[dict]
    summary: str

# ── Main Endpoint ──────────────────────────────────────────
@app.post("/api/run", response_model=RunResponse)
async def run_experiment(req: RunRequest):
    """
    Generate a map and run the selected heuristics on a random
    source-destination pair. Returns nodes, edges, paths, stats,
    animation frames, and a human-readable summary.
    """
    num_cities = max(10, min(700, req.num_cities))
    map_type = req.map_type if req.map_type in MAP_CONFIGS else "urban"
    cfg = MAP_CONFIGS[map_type]

    # Build graph config compatible with MapGenerator
    from config import MAP_CONFIGS as BASE_CFG
    import copy
    graph_cfg = copy.deepcopy(BASE_CFG[map_type])
    graph_cfg["num_cities"] = num_cities

    # Temporarily patch MAP_CONFIGS in map_generator module
    import map_generator as mg_mod
    import config as cfg_mod
    orig_cfg = cfg_mod.MAP_CONFIGS[map_type].copy()
    cfg_mod.MAP_CONFIGS[map_type]["num_cities"] = num_cities

    # Generate map
    seed = random.randint(0, 99999)
    gen = MapGenerator(seed=seed)
    graph = gen.generate(map_type)

    # Restore original config
    cfg_mod.MAP_CONFIGS[map_type]["num_cities"] = orig_cfg["num_cities"]

    pos = graph["positions"]
    adj = graph["adjacency"]
    nodes = list(pos.keys())

    # Pick source and destination based on distance category
    start, goal = _pick_pair(pos, nodes, req.distance_category)

    # Build heuristic functions
    h_fns = _build_heuristics(req.heuristics, graph)

    # Run A* for each heuristic
    engine = AStarEngine()
    results = []
    for h_key, h_fn in h_fns.items():
        result = engine.search(graph, start, goal, h_fn)
        animation_frames = _build_animation_frames(result.path)
        results.append({
            "heuristic": h_key,
            "path": result.path,
            "path_cost": round(result.total_cost, 2),
            "nodes_visited": result.nodes_visited,
            "nodes_expanded": result.nodes_expanded,
            "runtime_ms": round(result.runtime_ms, 2),
            "optimality_ratio": _calc_optimality(result.total_cost, results),
            "animation_frames": animation_frames,
        })

    # Compute optimality ratios against the minimum cost found
    _finalize_optimality(results)

    # Serialize graph for frontend
    map_nodes = [[pos[n][0], pos[n][1]] for n in nodes]
    map_edges = []
    seen_edges = set()
    for u in adj:
        for v, cost in adj[u]:
            key = (min(u, v), max(u, v))
            if key not in seen_edges:
                seen_edges.add(key)
                map_edges.append([u, v, round(cost, 2)])

    summary = generate_summary(results, map_type, num_cities)

    return RunResponse(
        map_nodes=map_nodes,
        map_edges=map_edges,
        start=start,
        goal=goal,
        results=results,
        summary=summary,
    )

@app.get("/api/health")
async def health():
    return {"status": "ok"}

# ── Helper Functions ───────────────────────────────────────

def _pick_pair(pos, nodes, distance_category):
    """Pick a source-destination pair based on distance category."""
    if len(nodes) < 2:
        return nodes[0], nodes[0]

    # Sample candidate pairs
    candidates = []
    sample_size = min(200, len(nodes) * (len(nodes) - 1) // 2)
    seen = set()
    tries = 0
    while len(candidates) < sample_size and tries < sample_size * 3:
        tries += 1
        a, b = random.sample(nodes, 2)
        key = (min(a, b), max(a, b))
        if key in seen:
            continue
        seen.add(key)
        dx = pos[a][0] - pos[b][0]
        dy = pos[a][1] - pos[b][1]
        candidates.append((a, b, math.sqrt(dx*dx + dy*dy)))

    candidates.sort(key=lambda x: x[2])
    n = len(candidates)

    if distance_category == "nearby" and n > 0:
        pick = random.choice(candidates[:max(1, n // 3)])
    elif distance_category == "far" and n > 0:
        pick = random.choice(candidates[max(0, 2 * n // 3):])
    else:
        pick = random.choice(candidates)

    return pick[0], pick[1]


def _build_heuristics(requested, graph):
    """Build and precompute all requested heuristic functions."""
    h_fns = {}
    landmark_obj = None
    ml_obj = None

    for h_key in requested:
        if h_key == "euclidean":
            h_fns[h_key] = euclidean_heuristic
        elif h_key == "manhattan":
            h_fns[h_key] = manhattan_heuristic
        elif h_key == "chebyshev":
            h_fns[h_key] = chebyshev_heuristic
        elif h_key == "zero":
            h_fns[h_key] = zero_heuristic
        elif h_key == "weighted":
            h_fns[h_key] = weighted_euclidean_heuristic
        elif h_key == "landmark":
            if landmark_obj is None:
                landmark_obj = LandmarkHeuristic()
                landmark_obj.precompute(graph)
            h_fns[h_key] = landmark_obj
        elif h_key == "ml_learned":
            if ml_obj is None:
                ml_obj = MLHeuristic()
                ml_obj.train(graph)
            h_fns[h_key] = ml_obj
        elif h_key == "adaptive":
            # Adaptive needs landmark
            if landmark_obj is None:
                landmark_obj = LandmarkHeuristic()
                landmark_obj.precompute(graph)
            adp = AdaptiveHeuristic(landmark_obj)
            adp.precompute(graph)
            h_fns[h_key] = adp

    return h_fns


def _build_animation_frames(path):
    """Build animation frames: each frame adds one more node to the path."""
    return [path[:i+1] for i in range(len(path))]


def _calc_optimality(cost, prev_results):
    """Placeholder — recomputed after all runs."""
    return 1.0


def _finalize_optimality(results):
    """Recompute optimality ratios against minimum finite cost."""
    finite_costs = [r["path_cost"] for r in results if r["path_cost"] != float("inf")]
    if not finite_costs:
        return
    opt_cost = min(finite_costs)
    for r in results:
        if r["path_cost"] == float("inf") or opt_cost == 0:
            r["optimality_ratio"] = float("inf")
        else:
            r["optimality_ratio"] = round(r["path_cost"] / opt_cost, 4)


def generate_summary(results, map_type, num_cities):
    """
    Auto-generate a human-readable summary of experiment results.
    Covers: fastest heuristic, most optimal, best tradeoff, 
    any suboptimal heuristics, and a conclusion.
    """
    if not results:
        return "No results to summarize."

    finite = [r for r in results if r["path_cost"] != float("inf")]
    if not finite:
        return "No heuristic found a valid path."

    # Fastest (fewest nodes expanded)
    fastest = min(finite, key=lambda r: r["nodes_expanded"])
    slowest = max(finite, key=lambda r: r["nodes_expanded"])

    # Most optimal (lowest path cost)
    opt_cost = min(r["path_cost"] for r in finite)
    optimal_hs = [r for r in finite if abs(r["path_cost"] - opt_cost) < 1e-6]
    suboptimal_hs = [r for r in finite if r["path_cost"] > opt_cost + 1e-6]

    # Best tradeoff (lowest expanded among those with opt ratio <= 1.01)
    near_optimal = [r for r in finite if r["optimality_ratio"] <= 1.01]
    best_tradeoff = min(near_optimal, key=lambda r: r["nodes_expanded"]) if near_optimal else fastest

    sentences = []

    # Sentence 1: Speed comparison
    if fastest != slowest:
        speedup = round(slowest["nodes_expanded"] / max(fastest["nodes_expanded"], 1), 1)
        sentences.append(
            f"{fastest['heuristic'].replace('_',' ').title()} was the fastest heuristic, "
            f"expanding only {fastest['nodes_expanded']} nodes compared to "
            f"{slowest['heuristic'].replace('_',' ').title()}'s {slowest['nodes_expanded']} "
            f"— making it {speedup}× more efficient."
        )
    else:
        sentences.append(
            f"All heuristics expanded a similar number of nodes (~{fastest['nodes_expanded']})."
        )

    # Sentence 2: Optimality
    if not suboptimal_hs:
        sentences.append(
            f"All selected heuristics found the optimal path cost of {opt_cost:.1f}."
        )
    else:
        optimal_names = ", ".join(r["heuristic"].replace("_", " ").title() for r in optimal_hs)
        subopt_parts = []
        for r in suboptimal_hs:
            pct = round((r["optimality_ratio"] - 1) * 100, 1)
            subopt_parts.append(
                f"{r['heuristic'].replace('_',' ').title()} ({r['path_cost']:.1f}, {pct}% above optimal)"
            )
        sentences.append(
            f"Optimal path cost {opt_cost:.1f} was found by {optimal_names}; "
            f"suboptimal: {'; '.join(subopt_parts)}."
        )

    # Sentence 3: Best tradeoff
    sentences.append(
        f"For this {map_type} map with {num_cities} cities, "
        f"{best_tradeoff['heuristic'].replace('_',' ').title()} offers the best balance "
        f"of speed and accuracy."
    )

    # Sentence 4: Runtime
    fastest_by_time = min(finite, key=lambda r: r["runtime_ms"])
    sentences.append(
        f"Fastest wall-clock time: {fastest_by_time['heuristic'].replace('_',' ').title()} "
        f"at {fastest_by_time['runtime_ms']:.2f}ms."
    )

    return " ".join(sentences)
