import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, Radar, Legend,
} from 'recharts';
import { HEURISTIC_COLORS, HEURISTIC_LABELS } from './Controls';

const AXIS_STYLE = { fontSize: 11, fill: '#94a3b8' };
const TOOLTIP_STYLE = {
  backgroundColor: '#161d2e',
  border: '1px solid #1e2d45',
  borderRadius: 8,
  fontSize: 12,
  color: '#f1f5f9',
};

function truncLabel(h) {
  return HEURISTIC_LABELS[h]?.split(' ')[0] || h;
}

export default function Charts({ results }) {
  if (!results || results.length === 0) return null;

  const barData = results.map(r => ({
    name: truncLabel(r.heuristic),
    heuristic: r.heuristic,
    'Nodes Expanded': r.nodes_expanded,
    'Path Cost': Math.round(r.path_cost * 10) / 10,
    'Runtime (ms)': Math.round(r.runtime_ms * 100) / 100,
  }));

  // Normalize for radar
  const maxExpanded = Math.max(...results.map(r => r.nodes_expanded), 1);
  const maxCost = Math.max(...results.map(r => isFinite(r.path_cost) ? r.path_cost : 0), 1);
  const maxTime = Math.max(...results.map(r => r.runtime_ms), 1);

  const radarData = [
    { metric: 'Efficiency', ...Object.fromEntries(results.map(r => [r.heuristic, +(1 - r.nodes_expanded / maxExpanded).toFixed(3)])) },
    { metric: 'Optimality', ...Object.fromEntries(results.map(r => [r.heuristic, +(isFinite(r.path_cost) ? Math.max(0, 1 - (r.path_cost / maxCost - 1/results.length)) : 0).toFixed(3)])) },
    { metric: 'Speed', ...Object.fromEntries(results.map(r => [r.heuristic, +(1 - r.runtime_ms / maxTime).toFixed(3)])) },
    { metric: 'Path Quality', ...Object.fromEntries(results.map(r => [r.heuristic, +(r.optimality_ratio <= 1.01 ? 1 : Math.max(0, 1 / r.optimality_ratio)).toFixed(3)])) },
  ];

  const CustomBar = (props) => {
    const { x, y, width, height, heuristic } = props;
    return (
      <rect
        x={x} y={y} width={width} height={height}
        fill={HEURISTIC_COLORS[heuristic] || '#3b82f6'}
        rx={3}
        opacity={0.85}
      />
    );
  };

  return (
    <div className="card">
      <div className="card-title"><span className="card-title-icon">📈</span> Performance Charts</div>
      <div className="charts-grid">

        {/* Bar: Nodes Expanded */}
        <div>
          <div className="chart-title">Nodes Expanded (lower = faster)</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={barData} margin={{ top: 4, right: 4, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(45,74,122,0.3)" />
              <XAxis dataKey="name" tick={AXIS_STYLE} axisLine={false} tickLine={false} />
              <YAxis tick={AXIS_STYLE} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: 'rgba(59,130,246,0.05)' }} />
              <Bar dataKey="Nodes Expanded" shape={(props) => {
                const entry = barData[props.index];
                return <CustomBar {...props} heuristic={entry?.heuristic} />;
              }} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Bar: Runtime */}
        <div>
          <div className="chart-title">Runtime in milliseconds</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={barData} margin={{ top: 4, right: 4, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(45,74,122,0.3)" />
              <XAxis dataKey="name" tick={AXIS_STYLE} axisLine={false} tickLine={false} />
              <YAxis tick={AXIS_STYLE} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: 'rgba(59,130,246,0.05)' }} />
              <Bar dataKey="Runtime (ms)" shape={(props) => {
                const entry = barData[props.index];
                return <CustomBar {...props} heuristic={entry?.heuristic} />;
              }} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Bar: Path Cost */}
        <div>
          <div className="chart-title">Path Cost Comparison</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={barData} margin={{ top: 4, right: 4, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(45,74,122,0.3)" />
              <XAxis dataKey="name" tick={AXIS_STYLE} axisLine={false} tickLine={false} />
              <YAxis tick={AXIS_STYLE} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: 'rgba(59,130,246,0.05)' }} />
              <Bar dataKey="Path Cost" shape={(props) => {
                const entry = barData[props.index];
                return <CustomBar {...props} heuristic={entry?.heuristic} />;
              }} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Radar */}
        <div>
          <div className="chart-title">Multi-Dimensional Comparison</div>
          <ResponsiveContainer width="100%" height={200}>
            <RadarChart data={radarData} margin={{ top: 4, right: 30, left: 30, bottom: 4 }}>
              <PolarGrid stroke="rgba(45,74,122,0.4)" />
              <PolarAngleAxis dataKey="metric" tick={{ ...AXIS_STYLE, fontSize: 10 }} />
              {results.map(r => (
                <Radar
                  key={r.heuristic}
                  name={HEURISTIC_LABELS[r.heuristic]}
                  dataKey={r.heuristic}
                  stroke={HEURISTIC_COLORS[r.heuristic]}
                  fill={HEURISTIC_COLORS[r.heuristic]}
                  fillOpacity={0.12}
                  strokeWidth={1.5}
                />
              ))}
              <Legend
                iconSize={8}
                iconType="line"
                wrapperStyle={{ fontSize: 10, color: '#94a3b8' }}
              />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
