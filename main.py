"""
main.py — Entry Point for A* Pathfinding System
==================================================
Orchestrates the full pipeline:
1. Run experiments (generate maps, run heuristics, collect data)
2. Generate all visualizations
3. Auto-generate the summary report

Usage:
    python main.py              # Full experiment (50 maps × 30 pairs)
    python main.py --quick      # Quick test (2 maps × 5 pairs)
    python main.py --medium     # Medium run (10 maps × 15 pairs)
"""

import sys
import os
import time
import random

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import MAP_CONFIGS, RESULTS_DIR, PLOTS_DIR, CSV_PATH
from map_generator import MapGenerator
from astar_engine import AStarEngine
from heuristics import build_all_heuristics
from experiment import ExperimentRunner
from visualizer import Visualizer
from report_generator import ReportGenerator


def print_banner():
    """Print a nice banner at startup."""
    print("\n" + "=" * 70)
    print("  🔍 A* SEARCH PATHFINDING SYSTEM")
    print("  Heuristic Comparison on Simulated Road Networks")
    print("  Inspired by De Leo, Banuelos, Parvez — IEEE IETC 2024")
    print("=" * 70)


def parse_args():
    """Parse command-line arguments for run mode."""
    if "--quick" in sys.argv:
        return {"maps_per_scenario": 2, "runs_per_map": 5, "mode": "QUICK"}
    elif "--medium" in sys.argv:
        return {"maps_per_scenario": 10, "runs_per_map": 15, "mode": "MEDIUM"}
    else:
        return {"maps_per_scenario": 50, "runs_per_map": 30, "mode": "FULL"}


def generate_sample_graphs():
    """Generate one sample graph per map type for visualization."""
    gen = MapGenerator(seed=42)
    graphs = []
    for map_type in ["urban", "suburban", "rural"]:
        graph = gen.generate(map_type)
        graphs.append(graph)
    return graphs


def main():
    """Main execution pipeline."""
    print_banner()

    args = parse_args()
    maps_per = args["maps_per_scenario"]
    runs_per = args["runs_per_map"]
    mode = args["mode"]

    total_expected = 3 * maps_per * runs_per * 8
    print(f"\n📋 Mode: {mode}")
    print(f"   Maps per scenario: {maps_per}")
    print(f"   Runs per map:      {runs_per}")
    print(f"   Expected total runs: {total_expected}")
    print(f"   Output directory:  {RESULTS_DIR}")

    # Create output directories
    os.makedirs(PLOTS_DIR, exist_ok=True)

    # ────────────────────────────────────────────
    # PHASE 1: Run Experiments
    # ────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  PHASE 1: RUNNING EXPERIMENTS")
    print("=" * 70)

    t_start = time.time()
    runner = ExperimentRunner()
    df = runner.run_all(maps_per_scenario=maps_per, runs_per_map=runs_per)
    t_exp = time.time() - t_start

    print(f"\n⏱️  Experiment completed in {t_exp:.1f} seconds")
    print(f"   Total data points: {len(df)}")

    # ────────────────────────────────────────────
    # PHASE 2: Generate Visualizations
    # ────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  PHASE 2: GENERATING VISUALIZATIONS")
    print("=" * 70)

    # Generate sample graphs for map visualization & path comparison
    print("\n  Generating sample graphs for visualization...")
    sample_graphs = generate_sample_graphs()

    # Build sample heuristics on the first graph for path comparison
    print("  Building heuristics for path comparison plot...")
    sample_heuristics = build_all_heuristics(sample_graphs[0])

    viz = Visualizer(df=df)
    viz.generate_all_plots(
        sample_graphs=sample_graphs,
        sample_heuristics=sample_heuristics,
    )

    # ────────────────────────────────────────────
    # PHASE 3: Generate Report
    # ────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  PHASE 3: GENERATING REPORT")
    print("=" * 70)

    reporter = ReportGenerator(df=df)
    report = reporter.generate_report()

    # Print a summary preview
    print("\n" + "-" * 70)
    print("  REPORT PREVIEW (first 40 lines):")
    print("-" * 70)
    for line in report.split("\n")[:40]:
        print(f"  {line}")
    print("  ...")

    # ────────────────────────────────────────────
    # DONE
    # ────────────────────────────────────────────
    t_total = time.time() - t_start
    print("\n" + "=" * 70)
    print(f"  ✅ ALL DONE! Total time: {t_total:.1f} seconds")
    print(f"  📁 Results:  {CSV_PATH}")
    print(f"  📊 Plots:    {PLOTS_DIR}")
    print(f"  📝 Report:   {os.path.join(RESULTS_DIR, 'report.txt')}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
