"""
visualizer.py — Visualization Module
=======================================
Generates all required plots from the experiment results:
1. Bar chart — Average path cost per heuristic per map type
2. Bar chart — Average nodes expanded per heuristic per map type
3. Scatter plot — Optimality ratio vs. runtime tradeoff
4. Line graph — Cost deviation vs. distance category
5. Heatmap — Heuristic × Map Type performance matrix
6. Path visualization — Colored paths on a sample map
7. Map visualization — Each map type with distinct color scheme
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for saving plots
import matplotlib.pyplot as plt
import seaborn as sns

from config import PLOTS_DIR


class Visualizer:
    """
    Generates all analysis plots from experiment results DataFrame.
    All plots are saved to the configured PLOTS_DIR.
    """

    def __init__(self, df=None, csv_path=None):
        """
        Args:
            df:       Pandas DataFrame of experiment results.
            csv_path: Path to CSV file (alternative to df).
        """
        if df is not None:
            self.df = df
        elif csv_path is not None:
            self.df = pd.read_csv(csv_path)
        else:
            raise ValueError("Provide either df or csv_path")

        os.makedirs(PLOTS_DIR, exist_ok=True)

        # Consistent style
        sns.set_theme(style="whitegrid", palette="deep")
        plt.rcParams.update({"figure.dpi": 150, "savefig.bbox": "tight"})

    # ── 1. Average Path Cost Bar Chart ────────────────────────
    def plot_avg_path_cost(self):
        """Grouped bar chart: average path cost per heuristic per map type."""
        fig, ax = plt.subplots(figsize=(14, 7))

        pivot = self.df.groupby(["map_type", "heuristic"])["path_cost"].mean().reset_index()
        pivot_table = pivot.pivot(index="heuristic", columns="map_type", values="path_cost")
        pivot_table = pivot_table[["urban", "suburban", "rural"]]

        pivot_table.plot(kind="bar", ax=ax, width=0.75, edgecolor="black", linewidth=0.5)
        ax.set_title("Average Path Cost per Heuristic per Map Type", fontsize=14, fontweight="bold")
        ax.set_ylabel("Average Path Cost")
        ax.set_xlabel("Heuristic")
        ax.legend(title="Map Type", loc="upper left")
        plt.xticks(rotation=45, ha="right")

        path = os.path.join(PLOTS_DIR, "1_avg_path_cost.png")
        fig.savefig(path)
        plt.close(fig)
        print(f"  Saved: {path}")

    # ── 2. Average Nodes Expanded Bar Chart ───────────────────
    def plot_avg_nodes_expanded(self):
        """Grouped bar chart: average nodes expanded per heuristic per map type."""
        fig, ax = plt.subplots(figsize=(14, 7))

        pivot = self.df.groupby(["map_type", "heuristic"])["nodes_expanded"].mean().reset_index()
        pivot_table = pivot.pivot(index="heuristic", columns="map_type", values="nodes_expanded")
        pivot_table = pivot_table[["urban", "suburban", "rural"]]

        pivot_table.plot(kind="bar", ax=ax, width=0.75, edgecolor="black", linewidth=0.5,
                         color=["#2ecc71", "#3498db", "#e74c3c"])
        ax.set_title("Average Nodes Expanded per Heuristic per Map Type", fontsize=14, fontweight="bold")
        ax.set_ylabel("Average Nodes Expanded")
        ax.set_xlabel("Heuristic")
        ax.legend(title="Map Type", loc="upper left")
        plt.xticks(rotation=45, ha="right")

        path = os.path.join(PLOTS_DIR, "2_avg_nodes_expanded.png")
        fig.savefig(path)
        plt.close(fig)
        print(f"  Saved: {path}")

    # ── 3. Optimality vs. Runtime Scatter ─────────────────────
    def plot_optimality_vs_runtime(self):
        """Scatter plot: optimality ratio vs. runtime tradeoff per heuristic."""
        fig, ax = plt.subplots(figsize=(12, 8))

        # Compute mean optimality ratio and runtime per heuristic
        summary = self.df.groupby("heuristic").agg(
            avg_opt_ratio=("optimality_ratio", "mean"),
            avg_runtime=("runtime_ms", "mean"),
        ).reset_index()

        colors = sns.color_palette("husl", len(summary))
        for idx, row in summary.iterrows():
            ax.scatter(row["avg_runtime"], row["avg_opt_ratio"],
                       s=200, c=[colors[idx]], edgecolors="black", linewidth=1, zorder=5)
            ax.annotate(row["heuristic"], (row["avg_runtime"], row["avg_opt_ratio"]),
                        textcoords="offset points", xytext=(10, 5), fontsize=9)

        ax.set_title("Optimality Ratio vs. Runtime Tradeoff", fontsize=14, fontweight="bold")
        ax.set_xlabel("Average Runtime (ms)")
        ax.set_ylabel("Average Optimality Ratio (1.0 = optimal)")
        ax.axhline(y=1.0, color="gray", linestyle="--", alpha=0.5, label="Optimal (ratio=1.0)")
        ax.legend()

        path = os.path.join(PLOTS_DIR, "3_optimality_vs_runtime.png")
        fig.savefig(path)
        plt.close(fig)
        print(f"  Saved: {path}")

    # ── 4. Cost Deviation by Distance Category ────────────────
    def plot_cost_deviation_by_distance(self):
        """Line graph: path cost deviation from optimal by distance category."""
        fig, ax = plt.subplots(figsize=(14, 7))

        # Cost deviation = optimality_ratio - 1.0
        df_copy = self.df.copy()
        df_copy["cost_deviation"] = df_copy["optimality_ratio"] - 1.0

        summary = df_copy.groupby(["distance_category", "heuristic"])["cost_deviation"].mean().reset_index()

        # Order distance categories
        cat_order = ["nearby", "random", "far"]
        heuristics = summary["heuristic"].unique()

        for h in heuristics:
            h_data = summary[summary["heuristic"] == h]
            h_data = h_data.set_index("distance_category").reindex(cat_order)
            ax.plot(cat_order, h_data["cost_deviation"].values, marker="o", label=h, linewidth=2)

        ax.set_title("Path Cost Deviation from Optimal by Distance Category",
                      fontsize=14, fontweight="bold")
        ax.set_xlabel("Distance Category")
        ax.set_ylabel("Average Cost Deviation (0 = optimal)")
        ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=8)

        path = os.path.join(PLOTS_DIR, "4_cost_deviation_by_distance.png")
        fig.savefig(path)
        plt.close(fig)
        print(f"  Saved: {path}")

    # ── 5. Heatmap — Heuristic × Map Type ────────────────────
    def plot_heatmap(self):
        """Heatmap: heuristic × map type, color = average nodes expanded."""
        fig, ax = plt.subplots(figsize=(10, 8))

        pivot = self.df.groupby(["heuristic", "map_type"])["nodes_expanded"].mean().reset_index()
        heatmap_data = pivot.pivot(index="heuristic", columns="map_type", values="nodes_expanded")
        heatmap_data = heatmap_data[["urban", "suburban", "rural"]]

        sns.heatmap(heatmap_data, annot=True, fmt=".0f", cmap="YlOrRd",
                    linewidths=0.5, ax=ax, cbar_kws={"label": "Avg Nodes Expanded"})
        ax.set_title("Heuristic × Map Type: Average Nodes Expanded", fontsize=14, fontweight="bold")
        ax.set_ylabel("Heuristic")
        ax.set_xlabel("Map Type")

        path = os.path.join(PLOTS_DIR, "5_heatmap.png")
        fig.savefig(path)
        plt.close(fig)
        print(f"  Saved: {path}")

    # ── 6. Path Comparison on Sample Map ──────────────────────
    def plot_path_comparison(self, graph, source, goal, heuristics_dict):
        """
        Draw paths found by each heuristic in different colors on the map.

        Args:
            graph:           Graph dict with positions and adjacency.
            source:          Start node ID.
            goal:            Goal node ID.
            heuristics_dict: {name: heuristic_fn} dictionary.
        """
        from astar_engine import AStarEngine

        fig, ax = plt.subplots(figsize=(14, 14))
        pos = graph["positions"]
        engine = AStarEngine()

        # Draw graph edges in light gray
        for node in graph["adjacency"]:
            for neighbor, _ in graph["adjacency"][node]:
                ax.plot([pos[node][0], pos[neighbor][0]],
                        [pos[node][1], pos[neighbor][1]],
                        color="#e0e0e0", linewidth=0.3, zorder=1)

        # Draw all nodes
        xs = [pos[n][0] for n in pos]
        ys = [pos[n][1] for n in pos]
        ax.scatter(xs, ys, s=5, c="#bdc3c7", zorder=2)

        # Draw paths for each heuristic in different colors
        colors = plt.cm.tab10(np.linspace(0, 1, len(heuristics_dict)))
        for (h_name, h_fn), color in zip(heuristics_dict.items(), colors):
            result = engine.search(graph, source, goal, h_fn)
            if result.path:
                path_x = [pos[n][0] for n in result.path]
                path_y = [pos[n][1] for n in result.path]
                ax.plot(path_x, path_y, color=color, linewidth=2.5, alpha=0.8,
                        label=f"{h_name} (cost={result.total_cost:.1f})", zorder=4)

        # Highlight start and goal
        ax.scatter([pos[source][0]], [pos[source][1]], s=200, c="lime",
                   marker="*", zorder=5, edgecolors="black", label="Start")
        ax.scatter([pos[goal][0]], [pos[goal][1]], s=200, c="red",
                   marker="*", zorder=5, edgecolors="black", label="Goal")

        ax.set_title(f"Path Comparison: {graph['map_type'].title()} Map "
                     f"(Node {source} → Node {goal})", fontsize=14, fontweight="bold")
        ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=8)
        ax.set_aspect("equal")

        path = os.path.join(PLOTS_DIR, f"6_path_comparison_{graph['map_type']}.png")
        fig.savefig(path)
        plt.close(fig)
        print(f"  Saved: {path}")

    # ── 7. Map Visualization ──────────────────────────────────
    def plot_map_visualization(self, graphs):
        """
        Visualize each map type with a different color scheme.

        Args:
            graphs: List of graph dicts (one per map type).
        """
        color_schemes = {
            "urban": {"node": "#2ecc71", "edge": "#27ae60", "bg": "#f0faf0"},
            "suburban": {"node": "#3498db", "edge": "#2980b9", "bg": "#f0f5fa"},
            "rural": {"node": "#e74c3c", "edge": "#c0392b", "bg": "#faf0f0"},
        }

        fig, axes = plt.subplots(1, 3, figsize=(24, 8))

        for ax, graph in zip(axes, graphs):
            mt = graph["map_type"]
            colors = color_schemes.get(mt, {"node": "blue", "edge": "gray", "bg": "white"})
            pos = graph["positions"]

            ax.set_facecolor(colors["bg"])

            # Draw edges
            for node in graph["adjacency"]:
                for neighbor, _ in graph["adjacency"][node]:
                    ax.plot([pos[node][0], pos[neighbor][0]],
                            [pos[node][1], pos[neighbor][1]],
                            color=colors["edge"], linewidth=0.3, alpha=0.5)

            # Draw nodes
            xs = [pos[n][0] for n in pos]
            ys = [pos[n][1] for n in pos]
            ax.scatter(xs, ys, s=8, c=colors["node"], zorder=3, edgecolors="none")

            ax.set_title(f"{mt.title()} Map\n({graph['num_cities']} cities, "
                         f"K={graph['K_neighbors']}, grid={graph['grid_size']})",
                         fontsize=12, fontweight="bold")
            ax.set_aspect("equal")
            ax.set_xlim(-5, graph["grid_size"] + 5)
            ax.set_ylim(-5, graph["grid_size"] + 5)

        plt.suptitle("Road Network Visualization by Map Type", fontsize=16, fontweight="bold", y=1.02)
        plt.tight_layout()

        path = os.path.join(PLOTS_DIR, "7_map_visualization.png")
        fig.savefig(path)
        plt.close(fig)
        print(f"  Saved: {path}")

    # ── Generate All Plots ────────────────────────────────────
    def generate_all_plots(self, sample_graphs=None, sample_heuristics=None):
        """
        Generate all 5 data-driven plots. Optionally generate path comparison
        and map visualization if sample data is provided.

        Args:
            sample_graphs:     List of graph dicts for map visualization.
            sample_heuristics: Dict of {name: fn} for path comparison.
        """
        print("\n📊 Generating plots...")
        self.plot_avg_path_cost()
        self.plot_avg_nodes_expanded()
        self.plot_optimality_vs_runtime()
        self.plot_cost_deviation_by_distance()
        self.plot_heatmap()

        if sample_graphs and sample_heuristics:
            # Path comparison on the first sample graph
            graph = sample_graphs[0]
            nodes = list(graph["positions"].keys())
            import random
            src, dst = random.sample(nodes, 2)
            self.plot_path_comparison(graph, src, dst, sample_heuristics)

            # Map visualization
            self.plot_map_visualization(sample_graphs)

        print("✅ All plots generated!\n")
