// LabelOS V3 - Demo Data Control Component
// Generate/clear demo data from UI
// NON-DESTRUCTIVE: New component

import { useState } from 'react';
import { useAuth } from '../Auth';
import { Sparkles, Trash2, RefreshCw, CheckCircle, AlertCircle } from 'lucide-react';
import './DemoDataControl.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export const DemoDataControl = ({ onDataChange, compact = false }) => {
  const { token } = useAuth();
  const [status, setStatus] = useState(null); // null, 'loading', 'success', 'error'
  const [message, setMessage] = useState('');
  const [hasDemo, setHasDemo] = useState(null);

  // Check demo status
  const checkStatus = async () => {
    try {
      const res = await fetch(`${API_URL}/api/demo/status`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setHasDemo(data.has_demo_data);
        return data.has_demo_data;
      }
    } catch (err) {
      console.error('Failed to check demo status:', err);
    }
    return null;
  };

  // Generate demo data
  const generateDemo = async () => {
    setStatus('loading');
    setMessage('Génération des données...');

    try {
      const res = await fetch(`${API_URL}/api/demo/generate`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      const data = await res.json();

      if (res.ok) {
        setStatus('success');
        setMessage(`Créé: ${data.created?.artists || 0} artistes, ${data.created?.releases || 0} releases, ${data.created?.tasks || 0} tâches`);
        setHasDemo(true);
        if (onDataChange) onDataChange();
      } else {
        throw new Error(data.detail || 'Erreur');
      }
    } catch (err) {
      setStatus('error');
      setMessage(err.message);
    }

    setTimeout(() => setStatus(null), 5000);
  };

  // Clear demo data
  const clearDemo = async () => {
    if (!window.confirm('Supprimer toutes les données de démonstration ?')) return;

    setStatus('loading');
    setMessage('Suppression...');

    try {
      const res = await fetch(`${API_URL}/api/demo/clear`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      const data = await res.json();

      if (res.ok) {
        setStatus('success');
        setMessage('Données démo supprimées');
        setHasDemo(false);
        if (onDataChange) onDataChange();
      } else {
        throw new Error(data.detail || 'Erreur');
      }
    } catch (err) {
      setStatus('error');
      setMessage(err.message);
    }

    setTimeout(() => setStatus(null), 5000);
  };

  if (compact) {
    return (
      <div className="demo-control compact">
        <button 
          onClick={generateDemo} 
          disabled={status === 'loading'}
          className="btn-demo-sm"
        >
          <Sparkles size={14} /> Démo
        </button>
      </div>
    );
  }

  return (
    <div className="demo-control" data-testid="demo-control">
      <div className="demo-header">
        <Sparkles size={20} />
        <h4>Données de démonstration</h4>
      </div>

      <p className="demo-description">
        Générez des données exemple pour explorer LabelOS : artistes, releases, tâches.
      </p>

      <div className="demo-actions">
        <button 
          onClick={generateDemo} 
          disabled={status === 'loading'}
          className="btn-generate"
        >
          {status === 'loading' ? <RefreshCw size={16} className="spin" /> : <Sparkles size={16} />}
          Générer démo
        </button>

        {hasDemo && (
          <button 
            onClick={clearDemo} 
            disabled={status === 'loading'}
            className="btn-clear"
          >
            <Trash2 size={16} /> Supprimer démo
          </button>
        )}
      </div>

      {status && message && (
        <div className={`demo-message ${status}`}>
          {status === 'success' && <CheckCircle size={16} />}
          {status === 'error' && <AlertCircle size={16} />}
          {status === 'loading' && <RefreshCw size={16} className="spin" />}
          <span>{message}</span>
        </div>
      )}
    </div>
  );
};

export default DemoDataControl;
