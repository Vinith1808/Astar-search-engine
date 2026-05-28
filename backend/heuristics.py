"""
heuristics.py — Heuristic Function Library
=============================================
Implements 8 heuristics for A* search, all sharing the common interface:
    heuristic(node, goal, graph) -> float

Classical:      Euclidean, Manhattan, Chebyshev, Zero, Weighted Euclidean
AI-Enhanced:    Landmark (ALT), ML-Learned, Adaptive
"""

import math
import random
import numpy as np
from astar_engine import dijkstra
from config import HEURISTIC as H_CFG


# ═══════════════════════════════════════════════
# CLASSICAL HEURISTICS
# ═══════════════════════════════════════════════

def euclidean_heuristic(node, goal, graph):
    """
    Euclidean (L2) distance — admissible and consistent.
    Baseline heuristic for comparison.
    """
    pos = graph["positions"]
    dx = pos[node][0] - pos[goal][0]
    dy = pos[node][1] - pos[goal][1]
    return math.sqrt(dx * dx + dy * dy)


def manhattan_heuristic(node, goal, graph):
    """
    Manhattan (L1) distance — not guaranteed admissible on diagonal roads,
    since actual road may be shorter than sum of axis-aligned distances.
    """
    pos = graph["positions"]
    return abs(pos[node][0] - pos[goal][0]) + abs(pos[node][1] - pos[goal][1])


def chebyshev_heuristic(node, goal, graph):
    """
    Chebyshev (L∞) distance — useful for grid-like urban maps.
    h = max(|dx|, |dy|)
    """
    pos = graph["positions"]
    return max(abs(pos[node][0] - pos[goal][0]),
               abs(pos[node][1] - pos[goal][1]))


def zero_heuristic(node, goal, graph):
    """
    Zero heuristic — degenerates A* into Uniform Cost Search (Dijkstra).
    Always returns 0; used as a lower-bound comparison and for computing
    true optimal path costs.
    """
    return 0.0


def weighted_euclidean_heuristic(node, goal, graph):
    """
    Weighted Euclidean — multiplies Euclidean by a factor > 1.
    Makes A* inadmissible but faster (mirrors Weighted A* behavior).
    Factor is configured in config.HEURISTIC['weighted_scale_factor'].
    """
    return euclidean_heuristic(node, goal, graph) * H_CFG["weighted_scale_factor"]


# ═══════════════════════════════════════════════
# AI-ENHANCED HEURISTICS
# ═══════════════════════════════════════════════

class LandmarkHeuristic:
    """
    ALT (A*, Landmarks, Triangle inequality) heuristic.

    Preselects L landmark nodes (via farthest-insertion strategy),
    precomputes shortest distances from each landmark to all nodes,
    and uses the triangle inequality for tight lower bounds:
        h(n, goal) = max over landmarks L of |dist(L, goal) - dist(L, n)|

    This is admissible and often much tighter than Euclidean.
    """

    def __init__(self):
        self.landmark_dists = {}  # {landmark_id: {node_id: dist}}
        self.landmarks = []
        self._precomputed = False

    def precompute(self, graph, num_landmarks=None):
        """
        Precompute shortest distances from all landmarks to all nodes.

        Landmark selection: Farthest-insertion strategy
        - Start with a random node as the first landmark
        - Repeatedly pick the node farthest from all existing landmarks

        Args:
            graph:         Graph dict with 'adjacency' and 'positions'.
            num_landmarks: Number of landmarks to select (default from config).
        """
        if num_landmarks is None:
            num_landmarks = H_CFG["landmark_count"]

        nodes = list(graph["adjacency"].keys())
        num_landmarks = min(num_landmarks, len(nodes))

        # Farthest-insertion landmark selection
        landmarks = [random.choice(nodes)]
        # Distance from each node to its closest landmark (initialized to inf)
        min_dist_to_landmark = {n: float("inf") for n in nodes}

        for _ in range(num_landmarks - 1):
            # Run Dijkstra from the last added landmark
            last_landmark = landmarks[-1]
            dists = dijkstra(graph, last_landmark)
            self.landmark_dists[last_landmark] = dists

            # Update minimum distances
            for n in nodes:
                if dists[n] < min_dist_to_landmark[n]:
                    min_dist_to_landmark[n] = dists[n]

            # Pick the node with maximum min-distance as the next landmark
            next_landmark = max(
                (n for n in nodes if n not in landmarks),
                key=lambda n: min_dist_to_landmark[n]
            )
            landmarks.append(next_landmark)

        # Compute Dijkstra for the last landmark too
        dists = dijkstra(graph, landmarks[-1])
        self.landmark_dists[landmarks[-1]] = dists

        self.landmarks = landmarks
        self._precomputed = True

    def __call__(self, node, goal, graph):
        """
        Compute landmark-based heuristic using triangle inequality.
        h(n, goal) = max over all landmarks L of |dist(L, goal) - dist(L, n)|
        """
        if not self._precomputed:
            raise RuntimeError("Landmarks not precomputed. Call precompute() first.")

        h = 0.0
        for lm in self.landmarks:
            d = self.landmark_dists[lm]
            diff = abs(d.get(goal, float("inf")) - d.get(node, float("inf")))
            if diff > h:
                h = diff
        return h


class MLHeuristic:
    """
    Machine Learning-based heuristic.

    Trains a GradientBoostingRegressor on features derived from node pairs
    to predict the actual shortest path cost. Ground truth is computed
    using Dijkstra from a sample of source nodes.

    Features: [euclidean_dist, manhattan_dist, node_degree_current,
               node_degree_goal, map_density]
    """

    def __init__(self):
        self.model = None
        self._trained = False
        self._map_density = 0.0

    def train(self, graph, num_samples=None):
        """
        Train the ML model on a sample of shortest-path pairs.

        Args:
            graph:       Graph dict.
            num_samples: Number of training pairs (default from config).
        """
        from sklearn.ensemble import GradientBoostingRegressor

        if num_samples is None:
            num_samples = H_CFG["ml_training_samples"]

        nodes = list(graph["adjacency"].keys())
        num_cities = len(nodes)

        # Compute map density: total edges / max possible edges
        total_edges = sum(len(graph["adjacency"][n]) for n in nodes) / 2
        max_edges = num_cities * (num_cities - 1) / 2
        self._map_density = total_edges / max_edges if max_edges > 0 else 0

        # Sample source nodes for Dijkstra and generate training pairs
        num_sources = min(max(10, num_samples // 20), num_cities)
        source_nodes = random.sample(nodes, num_sources)

        X_train = []
        y_train = []
        positions = graph["positions"]

        for src in source_nodes:
            dists = dijkstra(graph, src)
            # Sample destination nodes for this source
            destinations = random.sample(nodes, min(num_samples // num_sources + 1, num_cities))
            for dst in destinations:
                if src == dst or dists[dst] == float("inf"):
                    continue
                features = self._extract_features(src, dst, graph)
                X_train.append(features)
                y_train.append(dists[dst])

                if len(X_train) >= num_samples:
                    break
            if len(X_train) >= num_samples:
                break

        if len(X_train) < 10:
            # Not enough training data; fall back to euclidean
            self._trained = False
            return

        X_train = np.array(X_train)
        y_train = np.array(y_train)

        # Train gradient boosting regressor
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42,
        )
        self.model.fit(X_train, y_train)
        self._trained = True

    def _extract_features(self, node, goal, graph):
        """Extract feature vector for a node-goal pair."""
        pos = graph["positions"]
        dx = pos[node][0] - pos[goal][0]
        dy = pos[node][1] - pos[goal][1]

        euclidean = math.sqrt(dx * dx + dy * dy)
        manhattan = abs(dx) + abs(dy)
        degree_current = len(graph["adjacency"][node])
        degree_goal = len(graph["adjacency"][goal])

        return [euclidean, manhattan, degree_current, degree_goal, self._map_density]

    def __call__(self, node, goal, graph):
        """
        Predict shortest path cost using the trained ML model.
        Falls back to Euclidean if model is not trained.
        """
        if not self._trained or self.model is None:
            return euclidean_heuristic(node, goal, graph)

        features = np.array([self._extract_features(node, goal, graph)])
        prediction = self.model.predict(features)[0]
        # Ensure non-negative heuristic value
        return max(0.0, prediction)


class AdaptiveHeuristic:
    """
    Adaptive heuristic — dynamically blends Euclidean and Landmark
    heuristics based on local graph density (node degree).

    Formula: h = α · euclidean + (1 - α) · landmark
    where α = node_degree / max_degree (high connectivity → favor Euclidean,
    sparse → favor landmark).
    """

    def __init__(self, landmark_heuristic):
        """
        Args:
            landmark_heuristic: A precomputed LandmarkHeuristic instance.
        """
        self.landmark_heuristic = landmark_heuristic
        self._max_degree = 1

    def precompute(self, graph):
        """Compute max degree in the graph for α normalization."""
        self._max_degree = max(
            len(graph["adjacency"][n]) for n in graph["adjacency"]
        )
        if self._max_degree == 0:
            self._max_degree = 1

    def __call__(self, node, goal, graph):
        """
        Compute adaptive blended heuristic.
        α = degree(node) / max_degree → high degree ⇒ more Euclidean
        """
        degree = len(graph["adjacency"][node])
        alpha = degree / self._max_degree

        h_euc = euclidean_heuristic(node, goal, graph)
        h_lm = self.landmark_heuristic(node, goal, graph)

        return alpha * h_euc + (1 - alpha) * h_lm


# ═══════════════════════════════════════════════
# HEURISTIC REGISTRY
# ═══════════════════════════════════════════════

# List of (name, heuristic_fn_or_class) — classes need precomputation
CLASSICAL_HEURISTICS = {
    "Euclidean": euclidean_heuristic,
    "Manhattan": manhattan_heuristic,
    "Chebyshev": chebyshev_heuristic,
    "Zero (UCS)": zero_heuristic,
    "Weighted Euclidean": weighted_euclidean_heuristic,
}


def build_all_heuristics(graph):
    """
    Build and return a dictionary of all 8 heuristics, ready to use.
    AI-enhanced heuristics are precomputed/trained on the given graph.

    Args:
        graph: Graph dict to precompute landmarks and train ML on.

    Returns:
        heuristics: OrderedDict {name: callable(node, goal, graph)}
    """
    from collections import OrderedDict

    heuristics = OrderedDict()

    # Add classical heuristics
    for name, fn in CLASSICAL_HEURISTICS.items():
        heuristics[name] = fn

    # Landmark (ALT) heuristic
    landmark = LandmarkHeuristic()
    landmark.precompute(graph)
    heuristics["Landmark (ALT)"] = landmark

    # ML-Learned heuristic
    ml = MLHeuristic()
    ml.train(graph)
    heuristics["ML-Learned"] = ml

    # Adaptive heuristic (depends on landmark)
    adaptive = AdaptiveHeuristic(landmark)
    adaptive.precompute(graph)
    heuristics["Adaptive"] = adaptive

    return heuristics
