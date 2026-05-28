"""
report_generator.py — Auto-Generate Summary Report
=====================================================
Reads experiment results and produces a structured text report with:
- Best optimality ratio per map type
- Fastest heuristic (fewest nodes expanded) per map type
- Best tradeoff (efficiency frontier winner)
- ML vs classical comparison
- Map type impact observations
"""

import os
import pandas as pd
from config import CSV_PATH, REPORT_PATH, RESULTS_DIR


class ReportGenerator:
    """
    Analyzes experiment results and auto-generates a summary report.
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

    def generate_report(self, output_path=None):
        """
        Generate the full report and save to file.

        Args:
            output_path: Override default output path.

        Returns:
            report: The report as a string.
        """
        if output_path is None:
            output_path = REPORT_PATH

        sections = []
        sections.append(self._header())
        sections.append(self._best_optimality())
        sections.append(self._fastest_heuristic())
        sections.append(self._best_tradeoff())
        sections.append(self._ml_vs_classical())
        sections.append(self._map_type_observations())
        sections.append(self._detailed_statistics())

        report = "\n".join(sections)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)

        print(f"\n📝 Report saved to: {output_path}")
        return report

    # ── Report Sections ───────────────────────────────────────

    def _header(self):
        """Report header with summary statistics."""
        n_runs = len(self.df)
        n_maps = self.df["map_id"].nunique() if "map_id" in self.df.columns else "?"
        map_types = ", ".join(self.df["map_type"].unique())
        heuristics = ", ".join(self.df["heuristic"].unique())

        sep = "=" * 70
        dash = "-" * 70
        return (
            f"{sep}\n"
            f"  A* PATHFINDING EXPERIMENT — SUMMARY REPORT\n"
            f"{sep}\n\n"
            f"Total experimental runs:  {n_runs}\n"
            f"Map types tested:         {map_types}\n"
            f"Heuristics compared:      {heuristics}\n"
            f"Maps per scenario:        {n_maps}\n"
            f"\n{dash}"
        )

    def _best_optimality(self):
        """Which heuristic achieved the best optimality ratio per map type."""
        lines = ["\n\n1. BEST OPTIMALITY RATIO PER MAP TYPE\n" + "-" * 40]

        for mt in self.df["map_type"].unique():
            subset = self.df[self.df["map_type"] == mt]
            avg_opt = subset.groupby("heuristic")["optimality_ratio"].mean()
            best_h = avg_opt.idxmin()
            best_val = avg_opt.min()
            lines.append(f"  {mt.upper():12s} → {best_h} (avg ratio = {best_val:.6f})")

        return "\n".join(lines)

    def _fastest_heuristic(self):
        """Which heuristic was fastest (fewest nodes expanded) per map type."""
        lines = ["\n\n2. FASTEST HEURISTIC (FEWEST NODES EXPANDED) PER MAP TYPE\n" + "-" * 40]

        for mt in self.df["map_type"].unique():
            subset = self.df[self.df["map_type"] == mt]
            avg_exp = subset.groupby("heuristic")["nodes_expanded"].mean()
            best_h = avg_exp.idxmin()
            best_val = avg_exp.min()
            lines.append(f"  {mt.upper():12s} → {best_h} (avg nodes expanded = {best_val:.1f})")

        return "\n".join(lines)

    def _best_tradeoff(self):
        """Which heuristic offers best tradeoff (efficiency frontier winner)."""
        lines = ["\n\n3. BEST TRADEOFF (EFFICIENCY FRONTIER WINNER)\n" + "-" * 40]

        summary = self.df.groupby("heuristic").agg(
            avg_opt=("optimality_ratio", "mean"),
            avg_expanded=("nodes_expanded", "mean"),
            avg_runtime=("runtime_ms", "mean"),
        ).reset_index()

        # Score = (1/optimality_ratio) / nodes_expanded → higher is better
        # A heuristic on the efficiency frontier maximizes quality per unit of work
        summary["tradeoff_score"] = (1.0 / summary["avg_opt"]) / (summary["avg_expanded"] + 1)

        best = summary.loc[summary["tradeoff_score"].idxmax()]
        lines.append(f"  Overall winner: {best['heuristic']}")
        lines.append(f"    Avg optimality ratio:  {best['avg_opt']:.6f}")
        lines.append(f"    Avg nodes expanded:    {best['avg_expanded']:.1f}")
        lines.append(f"    Avg runtime:           {best['avg_runtime']:.2f} ms")

        lines.append("\n  Full ranking (best tradeoff → worst):")
        ranked = summary.sort_values("tradeoff_score", ascending=False)
        for _, row in ranked.iterrows():
            lines.append(f"    {row['heuristic']:25s}  opt={row['avg_opt']:.4f}  "
                         f"expanded={row['avg_expanded']:.0f}  runtime={row['avg_runtime']:.2f}ms")

        return "\n".join(lines)

    def _ml_vs_classical(self):
        """Whether the ML heuristic outperformed classical ones."""
        lines = ["\n\n4. ML HEURISTIC VS CLASSICAL ANALYSIS\n" + "-" * 40]

        classical = ["Euclidean", "Manhattan", "Chebyshev", "Zero (UCS)", "Weighted Euclidean"]
        ml_name = "ML-Learned"

        ml_data = self.df[self.df["heuristic"] == ml_name]
        cl_data = self.df[self.df["heuristic"].isin(classical)]

        if ml_data.empty:
            lines.append("  ML heuristic data not found in results.")
            return "\n".join(lines)

        ml_opt = ml_data["optimality_ratio"].mean()
        ml_exp = ml_data["nodes_expanded"].mean()
        ml_rt = ml_data["runtime_ms"].mean()

        lines.append(f"  ML-Learned performance:")
        lines.append(f"    Avg optimality ratio:  {ml_opt:.6f}")
        lines.append(f"    Avg nodes expanded:    {ml_exp:.1f}")
        lines.append(f"    Avg runtime:           {ml_rt:.2f} ms")

        lines.append(f"\n  Comparison with classical heuristics:")
        for h in classical:
            h_data = self.df[self.df["heuristic"] == h]
            if h_data.empty:
                continue
            h_opt = h_data["optimality_ratio"].mean()
            h_exp = h_data["nodes_expanded"].mean()
            status = "✓ ML better" if ml_exp < h_exp else "✗ ML worse"
            opt_status = "✓ ML better" if ml_opt < h_opt else "✗ ML worse"
            lines.append(f"    vs {h:25s}: Expanded: {status}  |  Optimality: {opt_status}")

        # Per map type
        lines.append(f"\n  ML performance by map type:")
        for mt in self.df["map_type"].unique():
            ml_mt = ml_data[ml_data["map_type"] == mt]
            if ml_mt.empty:
                continue
            lines.append(f"    {mt.upper():12s} — opt={ml_mt['optimality_ratio'].mean():.4f}  "
                         f"expanded={ml_mt['nodes_expanded'].mean():.0f}  "
                         f"runtime={ml_mt['runtime_ms'].mean():.2f}ms")

        return "\n".join(lines)

    def _map_type_observations(self):
        """How map type affects each heuristic's behavior."""
        lines = ["\n\n5. MAP TYPE IMPACT OBSERVATIONS\n" + "-" * 40]

        for h in self.df["heuristic"].unique():
            lines.append(f"\n  {h}:")
            h_data = self.df[self.df["heuristic"] == h]

            for mt in ["urban", "suburban", "rural"]:
                mt_data = h_data[h_data["map_type"] == mt]
                if mt_data.empty:
                    continue
                lines.append(
                    f"    {mt:12s} — opt={mt_data['optimality_ratio'].mean():.4f}  "
                    f"expanded={mt_data['nodes_expanded'].mean():.0f}  "
                    f"cost={mt_data['path_cost'].mean():.1f}  "
                    f"runtime={mt_data['runtime_ms'].mean():.2f}ms"
                )

        return "\n".join(lines)

    def _detailed_statistics(self):
        """Detailed statistics table: mean ± std for all metrics."""
        lines = ["\n\n6. DETAILED STATISTICS (MEAN ± STD)\n" + "-" * 70]

        stats = self.df.groupby(["map_type", "heuristic"]).agg(
            cost_mean=("path_cost", "mean"),
            cost_std=("path_cost", "std"),
            opt_mean=("optimality_ratio", "mean"),
            opt_std=("optimality_ratio", "std"),
            exp_mean=("nodes_expanded", "mean"),
            exp_std=("nodes_expanded", "std"),
            rt_mean=("runtime_ms", "mean"),
            rt_std=("runtime_ms", "std"),
        ).reset_index()

        for mt in ["urban", "suburban", "rural"]:
            lines.append(f"\n  {mt.upper()}")
            lines.append(f"  {'Heuristic':25s} {'Path Cost':>18s} {'Opt Ratio':>18s} "
                         f"{'Nodes Expanded':>18s} {'Runtime (ms)':>18s}")
            lines.append("  " + "-" * 100)

            mt_stats = stats[stats["map_type"] == mt]
            for _, row in mt_stats.iterrows():
                lines.append(
                    f"  {row['heuristic']:25s} "
                    f"{row['cost_mean']:8.1f}±{row['cost_std']:7.1f} "
                    f"{row['opt_mean']:8.4f}±{row['opt_std']:7.4f} "
                    f"{row['exp_mean']:8.0f}±{row['exp_std']:7.0f} "
                    f"{row['rt_mean']:8.2f}±{row['rt_std']:7.2f}"
                )

        lines.append("\n" + "=" * 70)
        lines.append("  END OF REPORT")
        lines.append("=" * 70 + "\n")

        return "\n".join(lines)
