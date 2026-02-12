// LabelOS V3 - Create Workspace Flow
// User creates their own workspace/label
// NON-DESTRUCTIVE: Uses existing /api/auth/register endpoint

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  ArrowLeft, Building2, User, Mail, Lock, Eye, EyeOff,
  CheckCircle, AlertCircle, Sparkles
} from 'lucide-react';
import './EntryScreen.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Create states
const CREATE_STATE = {
  FORM: 'form',
  SUCCESS: 'success',
  ERROR: 'error'
};

export const CreateWorkspaceFlow = ({ onBack }) => {
  const navigate = useNavigate();
  const [state, setState] = useState(CREATE_STATE.FORM);
  const [showPassword, setShowPassword] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    password: '',
    companyName: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Password requirements check
  const passwordChecks = {
    length: formData.password.length >= 10,
    uppercase: /[A-Z]/.test(formData.password),
    lowercase: /[a-z]/.test(formData.password),
    number: /[0-9]/.test(formData.password)
  };
  const passwordValid = Object.values(passwordChecks).every(v => v);

  // Handle form submission
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!passwordValid) return;

    setLoading(true);
    setError('');

    try {
      const res = await fetch(`${API_URL}/api/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: formData.name,
          email: formData.email,
          password: formData.password,
          company_name: formData.companyName || `${formData.name}'s Label`
        })
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || 'Erreur lors de la création');
      }

      // Store tokens if returned
      if (data.access_token) {
        localStorage.setItem('labelos_token', data.access_token);
        if (data.refresh_token) {
          localStorage.setItem('labelos_refresh_token', data.refresh_token);
        }
      }

      // Redirect directly to dashboard - the user now has an active workspace
      // Use window.location to force full page reload so AuthProvider picks up new token
      window.location.href = '/';
      return;
    } catch (err) {
      setError(err.message);
      setState(CREATE_STATE.ERROR);
    } finally {
      setLoading(false);
    }
  };

  // Success state
  if (state === CREATE_STATE.SUCCESS) {
    return (
      <div className="entry-screen" data-testid="create-success">
        <div className="entry-container flow-container">
          <div className="flow-success">
            <div className="success-icon create">
              <CheckCircle size={64} />
              <Sparkles size={24} className="sparkle-overlay" />
            </div>
            <h2>Workspace créé !</h2>
            <p>
              Votre label <strong>{formData.companyName || `${formData.name}'s Label`}</strong> est prêt.
            </p>
            
            <div className="flow-actions">
              <button 
                onClick={() => navigate('/onboarding')} 
                className="btn-primary"
                data-testid="create-start-btn"
              >
                Commencer la configuration
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (state === CREATE_STATE.ERROR) {
    return (
      <div className="entry-screen" data-testid="create-error">
        <div className="entry-container flow-container">
          <div className="flow-error">
            <div className="error-icon">
              <AlertCircle size={64} />
            </div>
            <h2>Erreur</h2>
            <p>{error}</p>
            
            <div className="flow-actions">
              <button onClick={() => setState(CREATE_STATE.FORM)} className="btn-secondary">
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

  // Form state
  return (
    <div className="entry-screen" data-testid="create-form">
      <div className="entry-container flow-container">
        <button onClick={onBack} className="back-btn">
          <ArrowLeft size={20} /> Retour
        </button>

        <div className="flow-header">
          <Building2 size={32} />
          <h2>Créer votre label</h2>
          <p>Configurez votre nouveau workspace LabelOS</p>
        </div>

        <form onSubmit={handleSubmit} className="flow-form">
          <div className="form-group">
            <label><Building2 size={16} /> Nom du label</label>
            <input
              type="text"
              value={formData.companyName}
              onChange={(e) => setFormData({ ...formData, companyName: e.target.value })}
              placeholder="Factory Maker Records"
              data-testid="create-company-input"
            />
            <span className="help-text">Laissez vide pour utiliser votre nom</span>
          </div>

          <div className="form-group">
            <label><User size={16} /> Votre nom *</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="Jean Dupont"
              required
              data-testid="create-name-input"
            />
          </div>

          <div className="form-group">
            <label><Mail size={16} /> Email *</label>
            <input
              type="email"
              value={formData.email}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
              placeholder="jean@label.com"
              required
              data-testid="create-email-input"
            />
          </div>

          <div className="form-group">
            <label><Lock size={16} /> Mot de passe *</label>
            <div className="password-input-wrap">
              <input
                type={showPassword ? 'text' : 'password'}
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                placeholder="Minimum 10 caractères"
                required
                data-testid="create-password-input"
              />
              <button 
                type="button" 
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            
            {/* Password requirements */}
            <div className="password-requirements">
              <div className={`req ${passwordChecks.length ? 'valid' : ''}`}>
                <CheckCircle size={14} /> 10 caractères minimum
              </div>
              <div className={`req ${passwordChecks.uppercase ? 'valid' : ''}`}>
                <CheckCircle size={14} /> Une majuscule
              </div>
              <div className={`req ${passwordChecks.lowercase ? 'valid' : ''}`}>
                <CheckCircle size={14} /> Une minuscule
              </div>
              <div className={`req ${passwordChecks.number ? 'valid' : ''}`}>
                <CheckCircle size={14} /> Un chiffre
              </div>
            </div>
          </div>

          <button 
            type="submit" 
            className="btn-primary full-width"
            disabled={loading || !passwordValid || !formData.name || !formData.email}
            data-testid="create-submit-btn"
          >
            {loading ? 'Création en cours...' : 'Créer mon label'}
          </button>
        </form>

        <div className="terms-notice">
          En créant un compte, vous acceptez nos{' '}
          <a href="/terms" target="_blank">Conditions d'utilisation</a> et{' '}
          <a href="/privacy" target="_blank">Politique de confidentialité</a>.
        </div>
      </div>
    </div>
  );
};

export default CreateWorkspaceFlow;
