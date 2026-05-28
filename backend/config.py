"""
config.py — Global Configuration for A* Pathfinding System
===========================================================
Single source of truth for all tunable parameters.
Modify NUM_CITIES to change the city count dynamically;
all map types share the same city count but differ in
spread, connectivity, and road cost.
"""

import os

# ─────────────────────────────────────────────
# USER-CONFIGURABLE: Change this to adjust city count
# ─────────────────────────────────────────────
NUM_CITIES = 700  # Dynamic — change this one value to affect all map types

# ─────────────────────────────────────────────
# MAP CONFIGURATIONS
# ─────────────────────────────────────────────
MAP_CONFIGS = {
    "urban": {
        "num_cities": NUM_CITIES,
        "grid_size": 100,           # small area = cities packed tightly
        "K_neighbors": 6,           # many roads per city
        "cost_range": (1.0, 1.5),   # short, fast roads
    },
    "suburban": {
        "num_cities": NUM_CITIES,
        "grid_size": 200,           # medium spread
        "K_neighbors": 4,           # moderate roads
        "cost_range": (1.0, 2.0),   # medium road costs
    },
    "rural": {
        "num_cities": NUM_CITIES,
        "grid_size": 400,           # huge area = cities far apart
        "K_neighbors": 2,           # very few roads
        "cost_range": (1.5, 3.0),   # long, winding, costly roads
    },
}

# ─────────────────────────────────────────────
# EXPERIMENT SETTINGS
# ─────────────────────────────────────────────
EXPERIMENT = {
    "maps_per_scenario": 50,        # number of random maps per map type
    "runs_per_map": 30,             # source-dest pairs per map
    "map_types": ["urban", "suburban", "rural"],
    "distance_categories": ["nearby", "far", "random"],
}

# ─────────────────────────────────────────────
# HEURISTIC SETTINGS
# ─────────────────────────────────────────────
HEURISTIC = {
    "landmark_count": 10,           # number of ALT landmarks
    "weighted_scale_factor": 1.5,   # multiplier for weighted Euclidean
    "ml_training_samples": 500,     # number of Dijkstra pairs for ML training
}

# ─────────────────────────────────────────────
# OUTPUT PATHS
# ─────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
PLOTS_DIR = os.path.join(RESULTS_DIR, "plots")
CSV_PATH = os.path.join(RESULTS_DIR, "experiment_results.csv")
REPORT_PATH = os.path.join(RESULTS_DIR, "report.txt")
