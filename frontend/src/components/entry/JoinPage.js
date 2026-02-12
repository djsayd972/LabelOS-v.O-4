// LabelOS P0 - Join Workspace Page
// Route: /join
// Flow: Enter code -> Lookup -> Confirm -> Join Request

import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  ArrowLeft, Search, Building2, Send, CheckCircle, 
  Clock, AlertCircle, Users, MessageSquare, LogIn
} from 'lucide-react';
import './JoinPage.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const JOIN_STATE = {
  SEARCH: 'search',
  CONFIRM: 'confirm',
  SUBMITTED: 'submitted',
  ERROR: 'error'
};

export const JoinPage = () => {
  const navigate = useNavigate();
  const { isAuthenticated, token, user } = useAuth();
  const [state, setState] = useState(JOIN_STATE.SEARCH);
  const [searchCode, setSearchCode] = useState('');
  const [workspace, setWorkspace] = useState(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Handle workspace lookup
  const handleLookup = async (e) => {
    e.preventDefault();
    if (!searchCode.trim()) return;

    setLoading(true);
    setError('');

    try {
      // Try lookup by code first, then by name
      let res = await fetch(`${API_URL}/api/entry/workspaces/lookup?code=${encodeURIComponent(searchCode.trim())}`, {
        headers: token ? { 'Authorization': `Bearer ${token}` } : {}
      });

      if (!res.ok) {
        // Try by name
        res = await fetch(`${API_URL}/api/entry/workspaces/lookup?name=${encodeURIComponent(searchCode.trim())}`, {
          headers: token ? { 'Authorization': `Bearer ${token}` } : {}
        });
      }

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Workspace non trouvé');
      }

      const data = await res.json();
      setWorkspace(data);
      setState(JOIN_STATE.CONFIRM);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Handle join request
  const handleJoinRequest = async () => {
    if (!isAuthenticated) {
      // Redirect to login with return URL
      navigate(`/login?redirect=/join&workspace=${workspace.workspace_id}`);
      return;
    }

    setLoading(true);
    setError('');

    try {
      const res = await fetch(`${API_URL}/api/entry/workspaces/${workspace.workspace_id}/join-request`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ message: message || null })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Erreur lors de la demande');
      }

      setState(JOIN_STATE.SUBMITTED);
    } catch (err) {
      setError(err.message);
      setState(JOIN_STATE.ERROR);
    } finally {
      setLoading(false);
    }
  };

  // Success state
  if (state === JOIN_STATE.SUBMITTED) {
    return (
      <div className="join-page" data-testid="join-success">
        <div className="join-container">
          <div className="success-state">
            <div className="success-icon">
              <CheckCircle size={64} />
            </div>
            <h2>Demande envoyée !</h2>
            <p>
              Votre demande d'accès à <strong>{workspace?.name}</strong> a été soumise.
            </p>
            <div className="info-box">
              <Clock size={20} />
              <span>Un administrateur examinera votre demande. Vous serez notifié une fois approuvé.</span>
            </div>
            
            <div className="success-actions">
              <button onClick={() => navigate('/requests')} className="btn-primary">
                Voir mes demandes
              </button>
              <button onClick={() => navigate('/welcome')} className="btn-secondary">
                Retour à l'accueil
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
      <div className="join-page" data-testid="join-error">
        <div className="join-container">
          <div className="error-state">
            <div className="error-icon">
              <AlertCircle size={64} />
            </div>
            <h2>Erreur</h2>
            <p>{error}</p>
            
            <div className="error-actions">
              <button onClick={() => setState(JOIN_STATE.SEARCH)} className="btn-primary">
                Réessayer
              </button>
              <button onClick={() => navigate('/welcome')} className="btn-secondary">
                Retour à l'accueil
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Confirm state
  if (state === JOIN_STATE.CONFIRM && workspace) {
    return (
      <div className="join-page" data-testid="join-confirm">
        <div className="join-container">
          <button onClick={() => setState(JOIN_STATE.SEARCH)} className="back-btn">
            <ArrowLeft size={20} /> Retour
          </button>

          <div className="workspace-preview">
            <div className="workspace-icon">
              <Building2 size={32} />
            </div>
            <h2>{workspace.name}</h2>
            <div className="workspace-meta">
              <span className="mode-badge">{workspace.mode}</span>
              <span className="member-count">
                <Users size={14} /> {workspace.member_count} membres
              </span>
            </div>
          </div>

          {isAuthenticated ? (
            <div className="join-form">
              <div className="form-group">
                <label><MessageSquare size={16} /> Message (optionnel)</label>
                <textarea
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Pourquoi souhaitez-vous rejoindre ce label ?"
                  rows={3}
                  data-testid="join-message-input"
                />
              </div>

              <button 
                onClick={handleJoinRequest}
                disabled={loading}
                className="btn-primary full-width"
                data-testid="join-submit-btn"
              >
                {loading ? 'Envoi...' : (
                  <>
                    <Send size={18} /> Demander à rejoindre
                  </>
                )}
              </button>

              {error && <p className="error-message">{error}</p>}
            </div>
          ) : (
            <div className="login-required">
              <p>Connectez-vous pour envoyer votre demande</p>
              <button 
                onClick={() => navigate(`/login?redirect=/join&code=${searchCode}`)}
                className="btn-primary"
                data-testid="join-login-btn"
              >
                <LogIn size={18} /> Se connecter
              </button>
              <Link to="/register" className="register-link">
                Pas de compte ? Créer un compte
              </Link>
            </div>
          )}
        </div>
      </div>
    );
  }

  // Search state (default)
  return (
    <div className="join-page" data-testid="join-search">
      <div className="join-container">
        <button onClick={() => navigate('/welcome')} className="back-btn">
          <ArrowLeft size={20} /> Retour
        </button>

        <div className="join-header">
          <div className="header-icon">
            <Users size={32} />
          </div>
          <h1>Rejoindre un label</h1>
          <p>Entrez le code ou le nom du workspace</p>
        </div>

        <form onSubmit={handleLookup} className="search-form">
          <div className="search-input-wrap">
            <Search size={20} className="search-icon" />
            <input
              type="text"
              value={searchCode}
              onChange={(e) => setSearchCode(e.target.value)}
              placeholder="Code d'invitation ou nom du label"
              required
              autoFocus
              data-testid="join-code-input"
            />
          </div>

          {error && <p className="error-message">{error}</p>}

          <button 
            type="submit" 
            disabled={loading || !searchCode.trim()}
            className="btn-primary full-width"
            data-testid="join-lookup-btn"
          >
            {loading ? 'Recherche...' : 'Rechercher'}
          </button>
        </form>

        <div className="help-text">
          <p>Demandez le code d'invitation à l'administrateur du label.</p>
        </div>
      </div>
    </div>
  );
};

export default JoinPage;
