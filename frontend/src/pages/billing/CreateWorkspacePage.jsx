/**
 * LabelOS Create Workspace Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/components/Auth';
import { 
  Building2, ArrowRight, AlertCircle, Loader2, 
  CheckCircle, ArrowLeft, Sparkles
} from 'lucide-react';
import './CreateWorkspacePageRefactored.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export const CreateWorkspacePage = () => {
  const navigate = useNavigate();
  const { token, refreshUser } = useAuth();
  const [labelName, setLabelName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!labelName.trim()) {
      setError('Veuillez entrer un nom pour votre label');
      return;
    }

    if (labelName.trim().length < 3) {
      setError('Le nom doit contenir au moins 3 caractères');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${API_URL}/api/workspaces`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          name: labelName.trim(),
          mode: 'COMMERCIAL'
        })
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Erreur lors de la création du workspace');
      }

      setSuccess(true);
      
      // Refresh user to get new workspace association
      await refreshUser();
      
      // Redirect after animation
      setTimeout(() => {
        navigate('/', { replace: true });
      }, 1500);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Success State
  if (success) {
    return (
      <div className="los-create-workspace" data-testid="create-workspace-success">
        <div className="los-create-workspace__container">
          <div className="los-create-workspace__card">
            <div className="los-create-workspace__success-icon">
              <CheckCircle size={64} />
            </div>
            <h1 className="los-create-workspace__title">Workspace créé !</h1>
            <p className="los-create-workspace__subtitle">
              <strong>{labelName}</strong> est maintenant prêt.
              <br />
              Redirection vers votre tableau de bord...
            </p>
            <div className="los-create-workspace__spinner" aria-hidden="true" />
          </div>
        </div>

        <div className="los-create-workspace__background" aria-hidden="true">
          <div className="los-create-workspace__gradient los-create-workspace__gradient--success" />
        </div>
      </div>
    );
  }

  return (
    <div className="los-create-workspace" data-testid="create-workspace-page">
      <div className="los-create-workspace__container">
        {/* Header */}
        <div className="los-create-workspace__header">
          <Link to="/pricing" className="los-create-workspace__back">
            <ArrowLeft size={18} />
            Retour aux plans
          </Link>
        </div>

        {/* Card */}
        <div className="los-create-workspace__card">
          {/* Brand */}
          <div className="los-create-workspace__brand">
            <div className="los-create-workspace__logo">
              <Building2 size={28} />
            </div>
            <span className="los-create-workspace__logo-text">LabelOS</span>
          </div>

          {/* Content */}
          <div className="los-create-workspace__content">
            <div className="los-create-workspace__icon">
              <Sparkles size={32} />
            </div>
            <h1 className="los-create-workspace__title">Créez votre label</h1>
            <p className="los-create-workspace__subtitle">
              Donnez un nom à votre espace de travail.
              <br />
              Vous pourrez le modifier plus tard.
            </p>
          </div>

          {/* Error */}
          {error && (
            <div className="los-create-workspace__alert" role="alert" data-testid="create-workspace-error">
              <AlertCircle size={16} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="los-create-workspace__form">
            <div className="los-create-workspace__field">
              <label htmlFor="label-name" className="los-create-workspace__label">
                Nom du label
              </label>
              <div className="los-create-workspace__input-wrapper">
                <Building2 size={18} className="los-create-workspace__input-icon" aria-hidden="true" />
                <input
                  id="label-name"
                  type="text"
                  value={labelName}
                  onChange={(e) => setLabelName(e.target.value)}
                  placeholder="Ex: Factory Maker Records"
                  required
                  autoFocus
                  maxLength={100}
                  className="los-create-workspace__input"
                  data-testid="label-name-input"
                />
              </div>
              <p className="los-create-workspace__hint">
                3 à 100 caractères
              </p>
            </div>

            <button
              type="submit"
              className="los-create-workspace__submit"
              disabled={loading || labelName.trim().length < 3}
              data-testid="create-workspace-submit"
            >
              {loading ? (
                <>
                  <Loader2 className="los-create-workspace__btn-spinner" aria-hidden="true" />
                  Création en cours...
                </>
              ) : (
                <>
                  Créer mon workspace
                  <ArrowRight size={18} aria-hidden="true" />
                </>
              )}
            </button>
          </form>

          {/* Features Preview */}
          <div className="los-create-workspace__features">
            <div className="los-create-workspace__feature">
              <CheckCircle size={16} className="los-create-workspace__feature-icon" />
              <span>Gestion complète des artistes</span>
            </div>
            <div className="los-create-workspace__feature">
              <CheckCircle size={16} className="los-create-workspace__feature-icon" />
              <span>Contrats et juridique</span>
            </div>
            <div className="los-create-workspace__feature">
              <CheckCircle size={16} className="los-create-workspace__feature-icon" />
              <span>Suivi financier intégré</span>
            </div>
            <div className="los-create-workspace__feature">
              <CheckCircle size={16} className="los-create-workspace__feature-icon" />
              <span>Export certifié LCX</span>
            </div>
          </div>
        </div>
      </div>

      {/* Background */}
      <div className="los-create-workspace__background" aria-hidden="true">
        <div className="los-create-workspace__gradient" />
        <div className="los-create-workspace__grid" />
      </div>
    </div>
  );
};

export default CreateWorkspacePage;
