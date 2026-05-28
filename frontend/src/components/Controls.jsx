import React from 'react';

export const HEURISTIC_COLORS = {
  euclidean:  '#3b82f6',  // blue
  manhattan:  '#f97316',  // orange
  chebyshev:  '#a855f7',  // purple
  zero:       '#94a3b8',  // gray
  weighted:   '#92400e',  // brown
  landmark:   '#10b981',  // green
  ml_learned: '#ef4444',  // red
  adaptive:   '#ec4899',  // pink
};

export const HEURISTIC_LABELS = {
  euclidean:  'Euclidean',
  manhattan:  'Manhattan',
  chebyshev:  'Chebyshev',
  zero:       'Zero (UCS)',
  weighted:   'Weighted',
  landmark:   'Landmark',
  ml_learned: 'ML Learned',
  adaptive:   'Adaptive',
};

const ALL_HEURISTICS = [
  'euclidean', 'manhattan', 'chebyshev',
  'landmark', 'ml_learned', 'adaptive',
  'zero', 'weighted',
];

const DISTANCE_OPTIONS = [
  { value: 'random', label: 'Random' },
  { value: 'nearby', label: 'Nearby' },
  { value: 'far',    label: 'Far Apart' },
];

export default function Controls({
  numCities, setNumCities,
  selectedHeuristics, setSelectedHeuristics,
  distCategory, setDistCategory,
  onRun, loading,
}) {
  const toggleHeuristic = (h) => {
    setSelectedHeuristics(prev =>
      prev.includes(h) ? prev.filter(x => x !== h) : [...prev, h]
    );
  };

  const sliderMin = 50, sliderMax = 700;
  const progress = ((numCities - sliderMin) / (sliderMax - sliderMin)) * 100;

  return (
    <div className="card">
      <div className="card-title"><span className="card-title-icon">⚙️</span> Experiment Controls</div>

      <div className="controls-grid">
        {/* Left: cities slider */}
        <div className="slider-section">
          <div className="slider-label">
            <span>Number of Cities</span>
            <span className="slider-value">{numCities}</span>
          </div>
          <input
            type="range"
            className="slider"
            min={sliderMin}
            max={sliderMax}
            step={10}
            value={numCities}
            onChange={e => setNumCities(Number(e.target.value))}
            style={{ '--progress': `${progress}%` }}
          />
          <div className="slider-range"><span>{sliderMin}</span><span>{sliderMax}</span></div>

          <div style={{ marginTop: 20 }}>
            <div className="card-title" style={{ marginBottom: 8 }}>
              <span className="card-title-icon">📍</span> Distance Category
            </div>
            <div className="distance-select">
              {DISTANCE_OPTIONS.map(opt => (
                <button
                  key={opt.value}
                  className={`dist-btn ${distCategory === opt.value ? 'active' : ''}`}
                  onClick={() => setDistCategory(opt.value)}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <div style={{ marginTop: 24 }}>
            <button
              className="btn btn-primary"
              onClick={onRun}
              disabled={loading || selectedHeuristics.length === 0}
              style={{ width: '100%', justifyContent: 'center', padding: '12px' }}
            >
              {loading
                ? <><div className="spinner" /> Running…</>
                : <><span>▶</span> Run Experiment</>
              }
            </button>
            {selectedHeuristics.length === 0 && (
              <div style={{ marginTop: 8, fontSize: 12, color: 'var(--accent-red)' }}>
                Select at least one heuristic
              </div>
            )}
          </div>
        </div>

        {/* Right: heuristics */}
        <div>
          <div className="card-title"><span className="card-title-icon">🧠</span> Heuristics</div>
          <div className="heuristics-grid">
            {ALL_HEURISTICS.map(h => {
              const checked = selectedHeuristics.includes(h);
              return (
                <div
                  key={h}
                  className={`heuristic-item ${checked ? 'checked' : ''}`}
                  onClick={() => toggleHeuristic(h)}
                >
                  <div className="heuristic-checkbox">
                    {checked && <svg width="10" height="8" viewBox="0 0 10 8" fill="none">
                      <path d="M1 4L3.5 6.5L9 1" stroke="white" strokeWidth="2" strokeLinecap="round"/>
                    </svg>}
                  </div>
                  <div className="heuristic-dot" style={{ background: HEURISTIC_COLORS[h] }} />
                  <span className="heuristic-name">{HEURISTIC_LABELS[h]}</span>
                </div>
              );
            })}
          </div>
          <div style={{ marginTop: 10, fontSize: 11, color: 'var(--text-muted)' }}>
            {selectedHeuristics.length} of {ALL_HEURISTICS.length} selected
          </div>
        </div>
      </div>
    </div>
  );
}
