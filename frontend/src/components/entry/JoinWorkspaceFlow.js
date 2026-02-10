// LabelOS V3 - Join Workspace Flow
// User requests access to an existing workspace
// NON-DESTRUCTIVE: Uses existing /api/enterprise/request-access endpoint

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  ArrowLeft, Search, Building2, Send, CheckCircle, 
  Clock, AlertCircle, User, Mail, MessageSquare 
} from 'lucide-react';
import './EntryScreen.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Join states
const JOIN_STATE = {
  SEARCH: 'search',
  FORM: 'form',
  SUBMITTED: 'submitted',
  ERROR: 'error'
};

export const JoinWorkspaceFlow = ({ onBack }) => {
  const navigate = useNavigate();
  const [state, setState] = useState(JOIN_STATE.SEARCH);
  const [workspaceName, setWorkspaceName] = useState('');
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    message: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  // Handle workspace search
  const handleSearchSubmit = (e) => {
    e.preventDefault();
    if (!workspaceName.trim()) return;
    setState(JOIN_STATE.FORM);
  };

  // Handle join request submission
  const handleSubmitRequest = async (e) => {
    e.preventDefault();
    if (!formData.name.trim() || !formData.email.trim()) return;

    setLoading(true);
    setError('');

    try {
      const res = await fetch(`${API_URL}/api/enterprise/request-access`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: formData.name,
          email: formData.email,
          workspace_name: workspaceName,
          message: formData.message || null
        })
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || 'Erreur lors de la demande');
      }

      setResult(data);
      setState(JOIN_STATE.SUBMITTED);
    } catch (err) {
      setError(err.message);
      setState(JOIN_STATE.ERROR);
    } finally {
      setLoading(false);
    }
  };

  // Submitted state - Request sent successfully
  if (state === JOIN_STATE.SUBMITTED) {
    return (
      <div className="entry-screen" data-testid="join-submitted">
        <div className="entry-container flow-container">
          <div className="flow-success">
            <div className="success-icon">
              <CheckCircle size={64} />
            </div>
            <h2>Demande envoyée</h2>
            <p>
              Votre demande d'accès à <strong>{result?.workspace_name || workspaceName}</strong> a été soumise.
            </p>
            <div className="info-box">
              <Clock size={20} />
              <span>Un administrateur examinera votre demande et vous enverra un lien d'activation si elle est approuvée.</span>
            </div>
            
            <div className="flow-actions">
              <button onClick={onBack} className="btn-secondary">
                Retour à l'accueil
              </button>
              <button onClick={() => navigate('/login')} className="btn-primary">
                Se connecter
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (state === JOIN_STATE.ERROR) {
    return (
      <div className="entry-screen" data-testid="join-error">
        <div className="entry-container flow-container">
          <div className="flow-error">
            <div className="error-icon">
              <AlertCircle size={64} />
            </div>
            <h2>Erreur</h2>
            <p>{error}</p>
            
            <div className="flow-actions">
              <button onClick={() => setState(JOIN_STATE.SEARCH)} className="btn-secondary">
                Réessayer
              </button>
              <button onClick={onBack} className="btn-primary">
                Retour à l'accueil
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Form state - Enter details
  if (state === JOIN_STATE.FORM) {
    return (
      <div className="entry-screen" data-testid="join-form">
        <div className="entry-container flow-container">
          <button onClick={() => setState(JOIN_STATE.SEARCH)} className="back-btn">
            <ArrowLeft size={20} /> Retour
          </button>

          <div className="flow-header">
            <Building2 size={32} />
            <h2>Rejoindre {workspaceName}</h2>
            <p>Complétez vos informations pour demander l'accès</p>
          </div>

          <form onSubmit={handleSubmitRequest} className="flow-form">
            <div className="form-group">
              <label><User size={16} /> Votre nom *</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="Jean Dupont"
                required
                data-testid="join-name-input"
              />
            </div>

            <div className="form-group">
              <label><Mail size={16} /> Votre email *</label>
              <input
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                placeholder="jean@example.com"
                required
                data-testid="join-email-input"
              />
            </div>

            <div className="form-group">
              <label><MessageSquare size={16} /> Message (optionnel)</label>
              <textarea
                value={formData.message}
                onChange={(e) => setFormData({ ...formData, message: e.target.value })}
                placeholder="Pourquoi souhaitez-vous rejoindre ce label ?"
                rows={3}
                data-testid="join-message-input"
              />
            </div>

            <button 
              type="submit" 
              className="btn-primary full-width"
              disabled={loading}
              data-testid="join-submit-btn"
            >
              {loading ? 'Envoi en cours...' : (
                <>
                  <Send size={18} /> Envoyer la demande
                </>
              )}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // Search state - Enter workspace name
  return (
    <div className="entry-screen" data-testid="join-search">
      <div className="entry-container flow-container">
        <button onClick={onBack} className="back-btn">
          <ArrowLeft size={20} /> Retour
        </button>

        <div className="flow-header">
          <Building2 size={32} />
          <h2>Rejoindre un label</h2>
          <p>Entrez le nom du workspace que vous souhaitez rejoindre</p>
        </div>

        <form onSubmit={handleSearchSubmit} className="flow-form">
          <div className="form-group search-group">
            <Search size={20} className="search-icon" />
            <input
              type="text"
              value={workspaceName}
              onChange={(e) => setWorkspaceName(e.target.value)}
              placeholder="Nom du label ou workspace"
              required
              autoFocus
              data-testid="join-workspace-input"
            />
          </div>

          <button 
            type="submit" 
            className="btn-primary full-width"
            disabled={!workspaceName.trim()}
            data-testid="join-search-btn"
          >
            Continuer
          </button>
        </form>

        <div className="help-text">
          <p>Vous ne connaissez pas le nom exact ? Contactez l'administrateur du label.</p>
        </div>
      </div>
    </div>
  );
};

export default JoinWorkspaceFlow;
