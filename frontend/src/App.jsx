import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import CurvePage from './pages/CurvePage';
import SimpleCurvePage from './pages/SimpleCurvePage';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/curve" element={<CurvePage />} />
        <Route path="/simple-curve" element={<SimpleCurvePage />} />
        <Route path="*" element={<Navigate to="/curve" replace />} />
      </Routes>
    </Router>
  );
}

export default App; 