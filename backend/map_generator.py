"""
map_generator.py — Road Network Graph Generator
=================================================
Generates random road networks for Urban, Suburban, and Rural scenarios.
Each map places cities randomly in a 2D grid, connects via KNN,
ensures strong connectivity, and assigns weighted edge costs.
"""

import random
import math
import numpy as np
from collections import deque
from config import MAP_CONFIGS


class MapGenerator:
    """
    Generates a road-network graph for a given map type.
    
    The graph is represented as a dictionary:
        {
            'positions':  {node_id: (x, y), ...},
            'adjacency':  {node_id: [(neighbor_id, cost), ...], ...},
            'num_cities': int,
            'map_type':   str,
            'grid_size':  int,
            'K_neighbors': int,
        }
    """

    def __init__(self, seed=None):
        """
        Args:
            seed: Optional random seed for reproducibility.
        """
        self.seed = seed

    def generate(self, map_type):
        """
        Generate a complete road-network graph for the given map type.

        Args:
            map_type: One of 'urban', 'suburban', 'rural'.

        Returns:
            graph: Dictionary with positions, adjacency list, and metadata.
        """
        if map_type not in MAP_CONFIGS:
            raise ValueError(f"Unknown map type '{map_type}'. Choose from {list(MAP_CONFIGS.keys())}")

        cfg = MAP_CONFIGS[map_type]
        num_cities = cfg["num_cities"]
        grid_size = cfg["grid_size"]
        K = cfg["K_neighbors"]
        cost_range = cfg["cost_range"]

        # Set seed for this map (allows reproducible but distinct maps)
        if self.seed is not None:
            random.seed(self.seed)
            np.random.seed(self.seed)

        # Step 1: Place cities randomly
        positions = self._place_cities(num_cities, grid_size)

        # Step 2: Connect each city to its K nearest neighbors
        adjacency = self._connect_knn(positions, K)

        # Step 3: Ensure the entire graph is connected
        adjacency = self._ensure_connectivity(positions, adjacency)

        # Step 4: Assign edge costs = euclidean_distance × random multiplier
        adjacency = self._assign_costs(positions, adjacency, cost_range)

        return {
            "positions": positions,
            "adjacency": adjacency,
            "num_cities": num_cities,
            "map_type": map_type,
            "grid_size": grid_size,
            "K_neighbors": K,
        }

    # ── Step 1: Random City Placement ─────────────────────────
    def _place_cities(self, num_cities, grid_size):
        """
        Randomly place cities in a grid_size × grid_size 2D space.

        Returns:
            positions: {node_id: (x, y)} for each city.
        """
        positions = {}
        for i in range(num_cities):
            x = random.uniform(0, grid_size)
            y = random.uniform(0, grid_size)
            positions[i] = (x, y)
        return positions

    # ── Step 2: K-Nearest-Neighbor Connections ────────────────
    def _connect_knn(self, positions, K):
        """
        Connect each city to its K nearest neighbors (undirected edges).
        Uses brute-force distance computation — efficient enough for 700 nodes.

        Returns:
            adjacency: {node_id: set(neighbor_ids)} — costs assigned later.
        """
        num_cities = len(positions)
        ids = list(positions.keys())
        coords = np.array([positions[i] for i in ids])

        # Compute pairwise squared distances
        # Using broadcasting: ||a - b||^2 = ||a||^2 + ||b||^2 - 2 a·b
        sq_norms = np.sum(coords ** 2, axis=1)
        dist_sq = sq_norms[:, None] + sq_norms[None, :] - 2 * coords @ coords.T
        np.fill_diagonal(dist_sq, np.inf)  # exclude self-loops

        adjacency = {i: set() for i in ids}

        for idx in range(num_cities):
            node = ids[idx]
            # Get indices of K nearest neighbors
            nearest_indices = np.argpartition(dist_sq[idx], K)[:K]
            for ni in nearest_indices:
                neighbor = ids[ni]
                # Add undirected edge (both directions)
                adjacency[node].add(neighbor)
                adjacency[neighbor].add(node)

        return adjacency

    # ── Step 3: Ensure Strong Connectivity ────────────────────
    def _ensure_connectivity(self, positions, adjacency):
        """
        Check if the graph is fully connected using BFS.
        If not, find connected components and add minimum bridging edges
        between them (nearest pair of nodes across components).

        Returns:
            adjacency: Updated adjacency with bridging edges added.
        """
        ids = list(positions.keys())
        visited = set()
        components = []

        # Find all connected components via BFS
        for start in ids:
            if start in visited:
                continue
            component = set()
            queue = deque([start])
            while queue:
                node = queue.popleft()
                if node in component:
                    continue
                component.add(node)
                visited.add(node)
                for neighbor in adjacency[node]:
                    if neighbor not in component:
                        queue.append(neighbor)
            components.append(component)

        # If already connected, return as-is
        if len(components) == 1:
            return adjacency

        # Bridge components: connect each component to the next via nearest pair
        for i in range(len(components) - 1):
            comp_a = components[i]
            comp_b = components[i + 1]
            best_dist = float("inf")
            best_pair = None

            for a in comp_a:
                for b in comp_b:
                    dx = positions[a][0] - positions[b][0]
                    dy = positions[a][1] - positions[b][1]
                    d = math.sqrt(dx * dx + dy * dy)
                    if d < best_dist:
                        best_dist = d
                        best_pair = (a, b)

            # Add undirected bridge edge
            a, b = best_pair
            adjacency[a].add(b)
            adjacency[b].add(a)

        return adjacency

    # ── Step 4: Assign Edge Costs ─────────────────────────────
    def _assign_costs(self, positions, adjacency, cost_range):
        """
        Convert adjacency from {node: set(neighbors)} to
        {node: [(neighbor, cost), ...]} where
        cost = euclidean_distance × random.uniform(cost_range[0], cost_range[1]).

        Ensures symmetric costs: cost(a→b) == cost(b→a).

        Returns:
            weighted_adjacency: {node_id: [(neighbor_id, cost), ...]}.
        """
        weighted = {node: [] for node in adjacency}
        assigned = {}  # (min_id, max_id) -> cost for symmetry

        for node in adjacency:
            for neighbor in adjacency[node]:
                edge_key = (min(node, neighbor), max(node, neighbor))
                if edge_key not in assigned:
                    # Compute euclidean distance
                    dx = positions[node][0] - positions[neighbor][0]
                    dy = positions[node][1] - positions[neighbor][1]
                    euclidean = math.sqrt(dx * dx + dy * dy)
                    # Apply random cost multiplier
                    multiplier = random.uniform(cost_range[0], cost_range[1])
                    assigned[edge_key] = euclidean * multiplier
                weighted[node].append((neighbor, assigned[edge_key]))

        return weighted
