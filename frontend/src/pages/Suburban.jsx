import React, { useState, useCallback } from 'react';
import axios from 'axios';
import API_BASE from '../config';
import Controls from '../components/Controls';
import MapCanvas from '../components/MapCanvas';
import StatsTable from '../components/StatsTable';
import Charts from '../components/Charts';
import Summary from '../components/Summary';

const DEFAULT_HEURISTICS = ['euclidean', 'chebyshev'];

export default function Suburban() {
  const [numCities, setNumCities] = useState(150);
  const [selectedHeuristics, setSelectedHeuristics] = useState(DEFAULT_HEURISTICS);
  const [distCategory, setDistCategory] = useState('random');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const handleRun = useCallback(async () => {
    if (selectedHeuristics.length === 0) {
      setError('Please select at least one heuristic.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await axios.post(`${API_BASE}/api/run`, {
        num_cities: numCities,
        heuristics: selectedHeuristics,
        map_type: 'suburban',
        distance_category: distCategory,
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to connect to backend.');
    } finally {
      setLoading(false);
    }
  }, [numCities, selectedHeuristics, distCategory]);

  return (
    <div className="page-container">
      <div className="page-header">
        <span className="page-icon">🏘️</span>
        <div>
          <div className="page-title">Suburban Map Experiment</div>
          <div className="page-subtitle">Medium grid (200×200), 4 neighbors, moderate cost variance (1.0–2.0)</div>
        </div>
      </div>

      <Controls
        numCities={numCities} setNumCities={setNumCities}
        selectedHeuristics={selectedHeuristics} setSelectedHeuristics={setSelectedHeuristics}
        distCategory={distCategory} setDistCategory={setDistCategory}
        onRun={handleRun} loading={loading}
      />

      {error && <div className="error-banner">⚠️ {error}</div>}

      {result && (
        <>
          <MapCanvas data={result} selectedHeuristics={selectedHeuristics} />
          <StatsTable results={result.results} />
          <Charts results={result.results} />
          <Summary summary={result.summary} results={result.results} />
        </>
      )}

      {!result && !loading && (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon">🏘️</div>
            <div className="empty-text">Configure your experiment and click <strong>Run Experiment</strong> to begin</div>
          </div>
        </div>
      )}
    </div>
  );
}
