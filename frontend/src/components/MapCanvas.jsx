import React, { useRef, useEffect, useState, useCallback } from 'react';
import { HEURISTIC_COLORS, HEURISTIC_LABELS } from './Controls';

const CANVAS_WIDTH  = 900;
const CANVAS_HEIGHT = 520;
const PADDING = 32;

function scaleNodes(nodes, w, h) {
  if (!nodes || nodes.length === 0) return [];
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  nodes.forEach(([x, y]) => {
    if (x < minX) minX = x; if (x > maxX) maxX = x;
    if (y < minY) minY = y; if (y > maxY) maxY = y;
  });
  const rangeX = maxX - minX || 1;
  const rangeY = maxY - minY || 1;
  return nodes.map(([x, y]) => [
    PADDING + ((x - minX) / rangeX) * (w - PADDING * 2),
    PADDING + ((y - minY) / rangeY) * (h - PADDING * 2),
  ]);
}

function drawBase(ctx, scaled, edges, w, h) {
  ctx.clearRect(0, 0, w, h);

  // Background gradient
  const grad = ctx.createLinearGradient(0, 0, w, h);
  grad.addColorStop(0, '#0a0e1a');
  grad.addColorStop(1, '#0d1525');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  // Edges
  ctx.strokeStyle = 'rgba(45,74,122,0.5)';
  ctx.lineWidth = 0.8;
  edges.forEach(([u, v]) => {
    if (u >= scaled.length || v >= scaled.length) return;
    ctx.beginPath();
    ctx.moveTo(scaled[u][0], scaled[u][1]);
    ctx.lineTo(scaled[v][0], scaled[v][1]);
    ctx.stroke();
  });

  // Nodes
  scaled.forEach(([x, y]) => {
    ctx.beginPath();
    ctx.arc(x, y, 2.5, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(148,163,184,0.5)';
    ctx.fill();
  });
}

function drawPath(ctx, scaled, path, color, lineWidth = 2.5, alpha = 1) {
  if (!path || path.length < 2) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  ctx.shadowColor = color;
  ctx.shadowBlur = 6;
  ctx.beginPath();
  ctx.moveTo(scaled[path[0]][0], scaled[path[0]][1]);
  for (let i = 1; i < path.length; i++) {
    if (path[i] >= scaled.length) continue;
    ctx.lineTo(scaled[path[i]][0], scaled[path[i]][1]);
  }
  ctx.stroke();
  ctx.restore();
}

function drawStartGoal(ctx, scaled, start, goal) {
  // Start
  const sx = scaled[start]?.[0], sy = scaled[start]?.[1];
  if (sx !== undefined) {
    ctx.beginPath();
    ctx.arc(sx, sy, 8, 0, Math.PI * 2);
    ctx.fillStyle = '#10b981';
    ctx.shadowColor = '#10b981';
    ctx.shadowBlur = 15;
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.fillStyle = 'white';
    ctx.font = 'bold 9px Inter';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('S', sx, sy);
  }

  // Goal
  const gx = scaled[goal]?.[0], gy = scaled[goal]?.[1];
  if (gx !== undefined) {
    ctx.beginPath();
    ctx.arc(gx, gy, 8, 0, Math.PI * 2);
    ctx.fillStyle = '#ef4444';
    ctx.shadowColor = '#ef4444';
    ctx.shadowBlur = 15;
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.fillStyle = 'white';
    ctx.font = 'bold 9px Inter';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('G', gx, gy);
  }
}

export default function MapCanvas({ data, selectedHeuristics }) {
  const canvasRef = useRef(null);
  const [activeTab, setActiveTab] = useState('all');
  const [frame, setFrame] = useState(0);
  const [animating, setAnimating] = useState(false);
  const animRef = useRef(null);
  const scaledRef = useRef([]);

  const { map_nodes, map_edges, start, goal, results } = data;

  // Scale nodes once
  const scaled = scaleNodes(map_nodes, CANVAS_WIDTH, CANVAS_HEIGHT);
  scaledRef.current = scaled;

  // Get max frames for animation
  const getMaxFrames = useCallback(() => {
    if (!results || results.length === 0) return 0;
    const relevant = activeTab === 'all'
      ? results
      : results.filter(r => r.heuristic === activeTab);
    return Math.max(...relevant.map(r => (r.animation_frames || []).length), 0);
  }, [results, activeTab]);

  const render = useCallback((currentFrame) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const sc = scaledRef.current;

    drawBase(ctx, sc, map_edges, CANVAS_WIDTH, CANVAS_HEIGHT);

    const relevant = activeTab === 'all'
      ? results
      : results.filter(r => r.heuristic === activeTab);

    relevant.forEach(r => {
      const frames = r.animation_frames || [];
      const frameIdx = Math.min(currentFrame, frames.length - 1);
      const pathSlice = frames[frameIdx] || [];
      if (pathSlice.length > 1) {
        drawPath(ctx, sc, pathSlice, HEURISTIC_COLORS[r.heuristic] || '#fff', 2.5);
      }
    });

    drawStartGoal(ctx, sc, start, goal);
  }, [map_edges, results, start, goal, activeTab]);

  // Start animation when data or tab changes
  useEffect(() => {
    setFrame(0);
    setAnimating(true);
    if (animRef.current) clearInterval(animRef.current);
    const maxF = getMaxFrames();
    if (maxF === 0) { render(0); return; }
    let current = 0;
    animRef.current = setInterval(() => {
      current++;
      setFrame(current);
      render(current);
      if (current >= maxF - 1) {
        clearInterval(animRef.current);
        setAnimating(false);
      }
    }, 50);
    return () => clearInterval(animRef.current);
  }, [data, activeTab]); // eslint-disable-line react-hooks/exhaustive-deps

  const uniqueHeuristics = results.map(r => r.heuristic);
  const maxFrames = getMaxFrames();
  const progress = maxFrames > 0 ? (frame / Math.max(maxFrames - 1, 1)) * 100 : 100;

  return (
    <div className="card">
      <div className="card-title"><span className="card-title-icon">🗺️</span> Map Visualization</div>

      {/* Tabs */}
      <div style={{ marginBottom: 12, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <button
          className={`map-tab ${activeTab === 'all' ? 'active-tab' : ''}`}
          onClick={() => setActiveTab('all')}
        >
          All Paths
        </button>
        {uniqueHeuristics.map(h => (
          <button
            key={h}
            className={`map-tab ${activeTab === h ? 'active-tab' : ''}`}
            onClick={() => setActiveTab(h)}
          >
            <span className="map-tab-dot" style={{ background: HEURISTIC_COLORS[h] }} />
            {HEURISTIC_LABELS[h]}
          </button>
        ))}
      </div>

      <div className="map-wrapper">
        <canvas
          ref={canvasRef}
          className="map-canvas"
          width={CANVAS_WIDTH}
          height={CANVAS_HEIGHT}
          style={{ aspectRatio: `${CANVAS_WIDTH}/${CANVAS_HEIGHT}` }}
        />
      </div>

      {/* Animation progress */}
      <div className="animation-controls" style={{ marginTop: 8 }}>
        <span>{animating ? '▶ Animating…' : '✓ Complete'}</span>
        <div className="anim-progress">
          <div className="anim-progress-fill" style={{ width: `${progress}%` }} />
        </div>
        <span>{frame}/{Math.max(maxFrames - 1, 0)} frames</span>
      </div>

      {/* Legend */}
      <div className="legend" style={{ marginTop: 10 }}>
        <div className="legend-item">
          <div style={{
            width: 12, height: 12, borderRadius: '50%',
            background: '#10b981', flexShrink: 0,
          }} />
          <span>Start (S)</span>
        </div>
        <div className="legend-item">
          <div style={{
            width: 12, height: 12, borderRadius: '50%',
            background: '#ef4444', flexShrink: 0,
          }} />
          <span>Goal (G)</span>
        </div>
        {(activeTab === 'all' ? uniqueHeuristics : uniqueHeuristics.filter(h => h === activeTab)).map(h => (
          <div key={h} className="legend-item">
            <div className="legend-line" style={{ background: HEURISTIC_COLORS[h] }} />
            <span>{HEURISTIC_LABELS[h]}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
