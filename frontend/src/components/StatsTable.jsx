import React, { useState } from 'react';
import { HEURISTIC_COLORS, HEURISTIC_LABELS } from './Controls';

function computeWinner(results) {
  // Best tradeoff: lowest nodes_expanded among near-optimal (ratio <= 1.01)
  const finite = results.filter(r => r.path_cost !== Infinity && r.path_cost > 0);
  if (!finite.length) return null;
  const nearOpt = finite.filter(r => r.optimality_ratio <= 1.01);
  const pool = nearOpt.length > 0 ? nearOpt : finite;
  return pool.reduce((best, r) => r.nodes_expanded < best.nodes_expanded ? r : best).heuristic;
}

function highlightClass(value, allValues, best = 'min') {
  const valid = allValues.filter(v => isFinite(v));
  if (!valid.length) return '';
  const minV = Math.min(...valid);
  const maxV = Math.max(...valid);
  if (best === 'min') {
    if (value === minV) return 'cell-best';
    if (value === maxV) return 'cell-worst';
  } else {
    if (value === maxV) return 'cell-best';
    if (value === minV) return 'cell-worst';
  }
  return '';
}

export default function StatsTable({ results }) {
  const [sortKey, setSortKey] = useState('nodes_expanded');
  const [sortAsc, setSortAsc] = useState(true);

  if (!results || results.length === 0) return null;

  const winner = computeWinner(results);

  const toggleSort = (key) => {
    if (sortKey === key) setSortAsc(a => !a);
    else { setSortKey(key); setSortAsc(true); }
  };

  const sorted = [...results].sort((a, b) => {
    const va = a[sortKey] ?? 0;
    const vb = b[sortKey] ?? 0;
    return sortAsc ? va - vb : vb - va;
  });

  const allCosts  = results.map(r => r.path_cost);
  const allNodes  = results.map(r => r.nodes_expanded);
  const allTimes  = results.map(r => r.runtime_ms);
  const allVisit  = results.map(r => r.nodes_visited);

  const SortIcon = ({ col }) => {
    if (sortKey !== col) return <span style={{ opacity: 0.3 }}>↕</span>;
    return <span>{sortAsc ? '↑' : '↓'}</span>;
  };

  return (
    <div className="card">
      <div className="card-title"><span className="card-title-icon">📊</span> Performance Statistics</div>
      <div style={{ overflowX: 'auto' }}>
        <table className="stats-table">
          <thead>
            <tr>
              <th>Heuristic</th>
              <th onClick={() => toggleSort('path_cost')} className={sortKey === 'path_cost' ? 'sorted' : ''}>
                Path Cost <SortIcon col="path_cost" />
              </th>
              <th onClick={() => toggleSort('nodes_expanded')} className={sortKey === 'nodes_expanded' ? 'sorted' : ''}>
                Nodes Expanded <SortIcon col="nodes_expanded" />
              </th>
              <th onClick={() => toggleSort('nodes_visited')} className={sortKey === 'nodes_visited' ? 'sorted' : ''}>
                Nodes Visited <SortIcon col="nodes_visited" />
              </th>
              <th onClick={() => toggleSort('runtime_ms')} className={sortKey === 'runtime_ms' ? 'sorted' : ''}>
                Time (ms) <SortIcon col="runtime_ms" />
              </th>
              <th onClick={() => toggleSort('optimality_ratio')} className={sortKey === 'optimality_ratio' ? 'sorted' : ''}>
                Optimality <SortIcon col="optimality_ratio" />
              </th>
              <th>Path Len</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map(r => {
              const isWinner = r.heuristic === winner;
              return (
                <tr key={r.heuristic} className={isWinner ? 'winner-row' : ''}>
                  <td>
                    <div className="heuristic-cell">
                      <div className="heuristic-color-dot" style={{ background: HEURISTIC_COLORS[r.heuristic] }} />
                      {HEURISTIC_LABELS[r.heuristic] || r.heuristic}
                      {isWinner && <span className="winner-badge">🏆 Best</span>}
                    </div>
                  </td>
                  <td className={highlightClass(r.path_cost, allCosts, 'min')}>
                    {isFinite(r.path_cost) ? r.path_cost.toFixed(2) : '∞'}
                  </td>
                  <td className={highlightClass(r.nodes_expanded, allNodes, 'min')}>
                    {r.nodes_expanded.toLocaleString()}
                  </td>
                  <td className={highlightClass(r.nodes_visited, allVisit, 'min')}>
                    {r.nodes_visited.toLocaleString()}
                  </td>
                  <td className={highlightClass(r.runtime_ms, allTimes, 'min')}>
                    {r.runtime_ms.toFixed(2)}
                  </td>
                  <td className={r.optimality_ratio <= 1.001 ? 'cell-best' : r.optimality_ratio > 1.05 ? 'cell-worst' : ''}>
                    {isFinite(r.optimality_ratio) ? `${(r.optimality_ratio * 100).toFixed(1)}%` : '∞'}
                  </td>
                  <td>{r.path ? r.path.length : 0}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div style={{ marginTop: 10, fontSize: 11, color: 'var(--text-muted)' }}>
        Click column headers to sort • 🟢 Best value in column • 🔴 Worst value
      </div>
    </div>
  );
}
