"""
astar_engine.py — Core A* Search Engine
=========================================
Heuristic-agnostic A* implementation using a min-heap priority queue.
Also provides Dijkstra's algorithm for ground-truth shortest path computation
(used by landmark and ML heuristics during precomputation).
"""

import heapq
import time
from collections import namedtuple

# Result container for A* search
AStarResult = namedtuple("AStarResult", [
    "path",             # list of node IDs from start to goal
    "total_cost",       # total path cost (g-score of goal)
    "nodes_visited",    # number of unique nodes added to open set
    "nodes_expanded",   # number of nodes popped from open set
    "runtime_ms",       # wall-clock time in milliseconds
])


class AStarEngine:
    """
    A* Search Engine — accepts any heuristic function conforming to
    the interface: heuristic(node, goal, graph) -> float.

    Usage:
        engine = AStarEngine()
        result = engine.search(graph, start, goal, heuristic_fn)
    """

    def search(self, graph, start, goal, heuristic_fn):
        """
        Run A* search from start to goal on the given graph.

        Args:
            graph:        Graph dict with 'positions' and 'adjacency'.
            start:        ID of the start node.
            goal:         ID of the goal node.
            heuristic_fn: Callable(node, goal, graph) -> float.

        Returns:
            AStarResult with path, cost, and performance statistics.
            If no path exists, returns result with empty path and inf cost.
        """
        adjacency = graph["adjacency"]
        t_start = time.perf_counter()

        # g_score[n] = cheapest known cost from start to n
        g_score = {start: 0.0}

        # came_from[n] = predecessor on cheapest path
        came_from = {}

        # Priority queue: (f_score, tie-breaker counter, node)
        counter = 0
        h_start = heuristic_fn(start, goal, graph)
        open_set = [(h_start, counter, start)]

        # Track which nodes have been fully expanded (popped)
        closed_set = set()

        nodes_visited = 1   # start node is visited when added to open set
        nodes_expanded = 0  # incremented when a node is popped

        while open_set:
            f_current, _, current = heapq.heappop(open_set)

            # Skip if already expanded (we may have duplicate entries)
            if current in closed_set:
                continue

            nodes_expanded += 1

            # Goal reached — reconstruct path
            if current == goal:
                path = self._reconstruct_path(came_from, current)
                runtime = (time.perf_counter() - t_start) * 1000.0
                return AStarResult(
                    path=path,
                    total_cost=g_score[goal],
                    nodes_visited=nodes_visited,
                    nodes_expanded=nodes_expanded,
                    runtime_ms=runtime,
                )

            closed_set.add(current)

            # Expand neighbors
            for neighbor, edge_cost in adjacency[current]:
                if neighbor in closed_set:
                    continue

                tentative_g = g_score[current] + edge_cost

                if tentative_g < g_score.get(neighbor, float("inf")):
                    # This is a better path to neighbor
                    g_score[neighbor] = tentative_g
                    came_from[neighbor] = current
                    h = heuristic_fn(neighbor, goal, graph)
                    f = tentative_g + h
                    counter += 1
                    heapq.heappush(open_set, (f, counter, neighbor))
                    nodes_visited += 1

        # No path found
        runtime = (time.perf_counter() - t_start) * 1000.0
        return AStarResult(
            path=[],
            total_cost=float("inf"),
            nodes_visited=nodes_visited,
            nodes_expanded=nodes_expanded,
            runtime_ms=runtime,
        )

    def _reconstruct_path(self, came_from, current):
        """Trace back from goal to start using came_from map."""
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path


def dijkstra(graph, source):
    """
    Dijkstra's single-source shortest path algorithm.
    Used for ground-truth precomputation (landmarks, ML training).

    Args:
        graph:  Graph dict with 'adjacency'.
        source: ID of the source node.

    Returns:
        dist: {node_id: shortest_distance_from_source}
    """
    adjacency = graph["adjacency"]
    dist = {node: float("inf") for node in adjacency}
    dist[source] = 0.0
    visited = set()
    heap = [(0.0, source)]

    while heap:
        d, node = heapq.heappop(heap)

        if node in visited:
            continue
        visited.add(node)

        for neighbor, cost in adjacency[node]:
            new_dist = d + cost
            if new_dist < dist[neighbor]:
                dist[neighbor] = new_dist
                heapq.heappush(heap, (new_dist, neighbor))

    return dist
