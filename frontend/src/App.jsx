import React from 'react';
import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom';
import Urban from './pages/Urban';
import Suburban from './pages/Suburban';
import Rural from './pages/Rural';
import './index.css';
import './App.css';

function App() {
  return (
    <Router>
      <div className="app">
        <header className="navbar">
          <div className="navbar-brand">
            <span className="brand-icon">🗺️</span>
            <span className="brand-title">A* Pathfinding Lab</span>
          </div>
          <nav className="navbar-links">
            <NavLink to="/" end className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
              <span className="nav-icon">🏙️</span> Urban
            </NavLink>
            <NavLink to="/suburban" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
              <span className="nav-icon">🏘️</span> Suburban
            </NavLink>
            <NavLink to="/rural" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
              <span className="nav-icon">🌲</span> Rural
            </NavLink>
          </nav>
          <div className="navbar-badge">
            <span className="badge">FastAPI + React</span>
          </div>
        </header>

        <main className="main-content">
          <Routes>
            <Route path="/" element={<Urban />} />
            <Route path="/suburban" element={<Suburban />} />
            <Route path="/rural" element={<Rural />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
