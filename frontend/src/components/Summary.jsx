import React from 'react';
import { HEURISTIC_LABELS } from './Controls';

function parseSummaryToBullets(summary) {
  // Split on period+space or newline into separate sentences
  return summary
    .split(/(?<=\.)\s+/)
    .map(s => s.trim())
    .filter(s => s.length > 5);
}

function getKeyStats(results) {
  const finite = results.filter(r => isFinite(r.path_cost) && r.path_cost > 0);
  if (!finite.length) return [];

  const fastest = finite.reduce((a, b) => a.nodes_expanded < b.nodes_expanded ? a : b);
  const slowest = finite.reduce((a, b) => a.nodes_expanded > b.nodes_expanded ? a : b);
  const cheapest = finite.reduce((a, b) => a.path_cost < b.path_cost ? a : b);
  const optimalCount = finite.filter(r => r.optimality_ratio <= 1.001).length;

  const stats = [
    {
      label: 'Fastest Heuristic',
      value: HEURISTIC_LABELS[fastest.heuristic],
      sub: `${fastest.nodes_expanded.toLocaleString()} nodes expanded`,
      icon: '⚡',
      color: 'var(--accent-green)',
    },
    {
      label: 'Lowest Cost',
      value: HEURISTIC_LABELS[cheapest.heuristic],
      sub: `Cost: ${cheapest.path_cost.toFixed(2)}`,
      icon: '🎯',
      color: 'var(--accent-blue)',
    },
    {
      label: 'Optimal Paths',
      value: `${optimalCount} / ${finite.length}`,
      sub: 'heuristics found optimal',
      icon: '✅',
      color: optimalCount === finite.length ? 'var(--accent-green)' : 'var(--accent-orange)',
    },
    {
      label: 'Speedup Factor',
      value: fastest !== slowest ? `${(slowest.nodes_expanded / Math.max(fastest.nodes_expanded, 1)).toFixed(1)}×` : '1.0×',
      sub: `fastest vs slowest`,
      icon: '🚀',
      color: 'var(--accent-purple)',
    },
  ];
  return stats;
}

export default function Summary({ summary, results }) {
  if (!summary && (!results || results.length === 0)) return null;

  const bullets = parseSummaryToBullets(summary || '');
  const keyStats = results ? getKeyStats(results) : [];

  return (
    <div className="card">
      <div className="card-title"><span className="card-title-icon">💬</span> Experiment Summary</div>

      {/* Key stat chips */}
      {keyStats.length > 0 && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
          gap: 12,
          marginBottom: 20,
        }}>
          {keyStats.map((s, i) => (
            <div key={i} style={{
              background: 'var(--bg-secondary)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius-sm)',
              padding: '12px 14px',
              display: 'flex',
              flexDirection: 'column',
              gap: 4,
            }}>
              <div style={{ fontSize: 20 }}>{s.icon}</div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>{s.label}</div>
              <div style={{ fontSize: 16, fontWeight: 700, color: s.color }}>{s.value}</div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{s.sub}</div>
            </div>
          ))}
        </div>
      )}

      {/* Summary text */}
      <div className="summary-box">
        <div className="summary-header">📊 Detailed Analysis</div>
        {bullets.length > 1 ? (
          <ul className="summary-bullets">
            {bullets.map((b, i) => (
              <li key={i} className="summary-bullet">{b}</li>
            ))}
          </ul>
        ) : (
          <p className="summary-text">{summary}</p>
        )}
      </div>
    </div>
  );
}
