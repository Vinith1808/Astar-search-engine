"""
experiment.py — Experimentation Framework
============================================
Runs large-scale experiments: generates maps, runs all heuristics on
random source-destination pairs, records statistics, and exports to CSV.
"""

import random
import math
import time
import os
import pandas as pd
import numpy as np

from config import MAP_CONFIGS, EXPERIMENT, RESULTS_DIR, CSV_PATH
from map_generator import MapGenerator
from astar_engine import AStarEngine
from heuristics import build_all_heuristics


class ExperimentRunner:
    """
    Orchestrates the full experimentation pipeline:
    1. Generate maps for each scenario (urban/suburban/rural).
    2. For each map, build all heuristics and run source-dest pairs.
    3. Categorize pairs by distance (nearby/far/random).
    4. Record and export all results to CSV.
    """

    def __init__(self):
        self.engine = AStarEngine()
        self.results = []

    def run_all(self, maps_per_scenario=None, runs_per_map=None, progress_callback=None):
        """
        Execute the full experiment.

        Args:
            maps_per_scenario: Override config value (useful for quick tests).
            runs_per_map:      Override config value.
            progress_callback: Optional callable(message: str) for progress updates.

        Returns:
            DataFrame with all experiment results.
        """
        if maps_per_scenario is None:
            maps_per_scenario = EXPERIMENT["maps_per_scenario"]
        if runs_per_map is None:
            runs_per_map = EXPERIMENT["runs_per_map"]

        map_types = EXPERIMENT["map_types"]
        total_runs = len(map_types) * maps_per_scenario * runs_per_map * 8
        run_count = 0

        self._log(progress_callback,
                  f"Starting experiment: {len(map_types)} map types × "
                  f"{maps_per_scenario} maps × {runs_per_map} pairs × 8 heuristics "
                  f"= {total_runs} total runs")

        for map_type in map_types:
            self._log(progress_callback, f"\n{'='*60}")
            self._log(progress_callback, f"  Map Type: {map_type.upper()}")
            self._log(progress_callback, f"{'='*60}")

            for map_id in range(maps_per_scenario):
                # Generate a new random map
                gen = MapGenerator(seed=map_id * 100 + hash(map_type) % 1000)
                graph = gen.generate(map_type)

                # Build all heuristics (includes precomputation)
                t0 = time.perf_counter()
                heuristics = build_all_heuristics(graph)
                precomp_time = (time.perf_counter() - t0) * 1000
                self._log(progress_callback,
                          f"  Map {map_id+1}/{maps_per_scenario} — "
                          f"precomputation: {precomp_time:.0f}ms")

                # Generate source-destination pairs
                pairs = self._generate_pairs(graph, runs_per_map)

                # Compute true optimal cost using Zero heuristic (UCS)
                optimal_costs = {}
                for pair_id, (src, dst, dist_cat) in enumerate(pairs):
                    result_ucs = self.engine.search(graph, src, dst, heuristics["Zero (UCS)"])
                    optimal_costs[pair_id] = result_ucs.total_cost

                # Run all heuristics on all pairs
                for h_name, h_fn in heuristics.items():
                    for pair_id, (src, dst, dist_cat) in enumerate(pairs):
                        result = self.engine.search(graph, src, dst, h_fn)

                        opt_cost = optimal_costs[pair_id]
                        opt_ratio = (result.total_cost / opt_cost
                                     if opt_cost > 0 and opt_cost != float("inf")
                                     else float("inf"))

                        self.results.append({
                            "map_type": map_type,
                            "map_id": map_id,
                            "pair_id": pair_id,
                            "source": src,
                            "destination": dst,
                            "distance_category": dist_cat,
                            "heuristic": h_name,
                            "path_cost": result.total_cost,
                            "optimal_cost": opt_cost,
                            "optimality_ratio": opt_ratio,
                            "nodes_visited": result.nodes_visited,
                            "nodes_expanded": result.nodes_expanded,
                            "runtime_ms": result.runtime_ms,
                            "path_length": len(result.path),
                        })
                        run_count += 1

                # Progress update per map
                pct = run_count / total_runs * 100
                self._log(progress_callback,
                          f"    Progress: {run_count}/{total_runs} ({pct:.1f}%)")

        # Export to CSV
        df = pd.DataFrame(self.results)
        os.makedirs(RESULTS_DIR, exist_ok=True)
        df.to_csv(CSV_PATH, index=False)
        self._log(progress_callback, f"\nResults exported to {CSV_PATH}")
        self._log(progress_callback, f"Total data points: {len(df)}")

        return df

    def _generate_pairs(self, graph, num_pairs):
        """
        Generate source-destination pairs in three distance categories:
        - Nearby (bottom 33% Euclidean distance)
        - Far (top 33%)
        - Random

        Args:
            graph:     Graph dict.
            num_pairs: Total number of pairs to generate.

        Returns:
            List of (source, destination, distance_category) tuples.
        """
        nodes = list(graph["positions"].keys())
        pos = graph["positions"]

        # Pre-sample a pool of candidate pairs and compute distances
        pool_size = min(num_pairs * 10, len(nodes) * (len(nodes) - 1) // 2)
        candidates = []
        seen = set()

        while len(candidates) < pool_size:
            a, b = random.sample(nodes, 2)
            key = (min(a, b), max(a, b))
            if key in seen:
                continue
            seen.add(key)
            dx = pos[a][0] - pos[b][0]
            dy = pos[a][1] - pos[b][1]
            dist = math.sqrt(dx * dx + dy * dy)
            candidates.append((a, b, dist))

        # Sort by distance and split into thirds
        candidates.sort(key=lambda x: x[2])
        n = len(candidates)
        nearby_pool = candidates[:n // 3]
        far_pool = candidates[2 * n // 3:]
        random_pool = candidates

        # Allocate pairs across categories
        pairs_nearby = num_pairs // 3
        pairs_far = num_pairs // 3
        pairs_random = num_pairs - pairs_nearby - pairs_far

        pairs = []

        # Draw from each category
        for _ in range(pairs_nearby):
            if nearby_pool:
                c = random.choice(nearby_pool)
                pairs.append((c[0], c[1], "nearby"))

        for _ in range(pairs_far):
            if far_pool:
                c = random.choice(far_pool)
                pairs.append((c[0], c[1], "far"))

        for _ in range(pairs_random):
            if random_pool:
                c = random.choice(random_pool)
                pairs.append((c[0], c[1], "random"))

        # Shuffle to avoid ordering bias
        random.shuffle(pairs)
        return pairs

    def _log(self, callback, message):
        """Print progress and optionally call a callback."""
        print(message)
        if callback:
            callback(message)
