// LabelOS Entry Blueprint - Demo Tunnel
// Route: /demo
// Zero friction demo with pre-filled workspace

import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  Play, Eye, Edit3, ArrowRight, ArrowLeft, 
  RefreshCw, LogOut, CheckCircle, Sparkles,
  Music, Folder, Calendar, DollarSign, Users
} from 'lucide-react';
import './DemoTunnel.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Demo Mode Selection Screen
const DemoModeSelect = ({ onSelect, loading }) => (
  <div className="demo-mode-select" data-testid="demo-mode-select">
    <div className="demo-header">
      <div className="demo-icon">
        <Play size={32} />
      </div>
      <h1>Mode Démo</h1>
      <p>Explorez LabelOS avec des données exemple</p>
    </div>

    <div className="demo-modes">
      <button 
        className="mode-card readonly"
        onClick={() => onSelect('readonly')}
        disabled={loading}
        data-testid="demo-readonly-btn"
      >
        <div className="mode-icon"><Eye size={28} /></div>
        <div className="mode-content">
          <h3>Lecture seule</h3>
          <p>Parcourez l'interface sans modifier les données</p>
          <ul>
            <li><CheckCircle size={14} /> Navigation complète</li>
            <li><CheckCircle size={14} /> Données pré-remplies</li>
            <li><CheckCircle size={14} /> Aucune modification</li>
          </ul>
        </div>
        <ArrowRight size={20} className="mode-arrow" />
      </button>

      <button 
        className="mode-card editable"
        onClick={() => onSelect('editable')}
        disabled={loading}
        data-testid="demo-editable-btn"
      >
        <div className="mode-icon"><Edit3 size={28} /></div>
        <div className="mode-content">
          <h3>Modifiable</h3>
          <p>Testez toutes les fonctionnalités librement</p>
          <ul>
            <li><CheckCircle size={14} /> Créer, modifier, supprimer</li>
            <li><CheckCircle size={14} /> Tester les workflows</li>
            <li><CheckCircle size={14} /> Données réinitialisables</li>
          </ul>
        </div>
        <ArrowRight size={20} className="mode-arrow" />
      </button>
    </div>

    <div className="demo-footer">
      <Link to="/welcome" className="back-link">
        <ArrowLeft size={18} /> Retour
      </Link>
    </div>
  </div>
);

// Demo Loading Screen
const DemoLoading = () => (
  <div className="demo-loading" data-testid="demo-loading">
    <div className="loading-spinner"></div>
    <h2>Préparation de la démo...</h2>
    <p>Création des données exemple</p>
    
    <div className="loading-items">
      <div className="loading-item"><Music size={16} /> Artistes</div>
      <div className="loading-item"><Folder size={16} /> Projets</div>
      <div className="loading-item"><Calendar size={16} /> Planning</div>
      <div className="loading-item"><DollarSign size={16} /> Budgets</div>
      <div className="loading-item"><Users size={16} /> Équipe</div>
    </div>
  </div>
);

// Main Demo Tunnel Component
export const DemoTunnel = () => {
  const navigate = useNavigate();
  const { token, login, isAuthenticated } = useAuth();
  const [stage, setStage] = useState('select'); // select | loading | ready
  const [demoMode, setDemoMode] = useState(null);
  const [error, setError] = useState(null);

  // Handle demo mode selection
  const handleModeSelect = async (mode) => {
    setDemoMode(mode);
    setStage('loading');
    setError(null);

    try {
      // Call backend to create/get demo session
      const res = await fetch(`${API_URL}/api/demo/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({ mode })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Erreur lors du démarrage de la démo');
      }

      const data = await res.json();
      
      // If we got demo credentials, store and redirect
      if (data.demo_token) {
        // Store demo token in localStorage first
        localStorage.setItem('labelos_token', data.demo_token);
        localStorage.setItem('demo_mode', mode);
        localStorage.setItem('demo_workspace_id', data.workspace_id);
        
        // Full page reload to let AuthProvider pick up the token
        window.location.href = '/';
      } else {
        // Redirect to dashboard with demo flag
        navigate('/?demo=true');
      }
    } catch (err) {
      console.error('Demo start failed:', err);
      setError(err.message);
      setStage('select');
    }
  };

  // Check if already in demo
  useEffect(() => {
    const existingDemo = localStorage.getItem('demo_mode');
    if (existingDemo && isAuthenticated) {
      // Already in demo, offer to continue or reset
      setStage('select');
    }
  }, [isAuthenticated]);

  if (error) {
    return (
      <div className="demo-tunnel" data-testid="demo-error">
        <div className="demo-error">
          <h2>Erreur</h2>
          <p>{error}</p>
          <button onClick={() => setStage('select')} className="btn-primary">
            Réessayer
          </button>
          <Link to="/welcome" className="back-link">
            <ArrowLeft size={18} /> Retour à l'accueil
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="demo-tunnel" data-testid="demo-tunnel">
      {stage === 'select' && (
        <DemoModeSelect 
          onSelect={handleModeSelect} 
          loading={stage === 'loading'}
        />
      )}
      {stage === 'loading' && <DemoLoading />}
      
      {/* Background */}
      <div className="demo-bg">
        <div className="bg-gradient-demo"></div>
      </div>
    </div>
  );
};

// Demo Banner Component (shown when in demo mode)
export const DemoBanner = ({ mode, onReset, onExit }) => (
  <div className={`demo-banner ${mode}`} data-testid="demo-banner">
    <div className="banner-content">
      <Sparkles size={18} />
      <span>
        <strong>Mode Démo</strong> 
        {mode === 'readonly' ? ' (lecture seule)' : ' (modifiable)'}
      </span>
    </div>
    <div className="banner-actions">
      {mode === 'editable' && (
        <button onClick={onReset} className="banner-btn reset">
          <RefreshCw size={16} /> Réinitialiser
        </button>
      )}
      <button onClick={onExit} className="banner-btn exit">
        <LogOut size={16} /> Quitter la démo
      </button>
    </div>
  </div>
);

export default DemoTunnel;
